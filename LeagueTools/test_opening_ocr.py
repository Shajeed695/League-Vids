"""Initial KDA retries use distinct visible HUD samples."""

import unittest
from unittest.mock import Mock, patch

import numpy as np
from detectors import HUD
from hud import OpeningReads, measure
from hud_geometry import STANDARD


class OpeningOcrTests(unittest.TestCase):
    def test_malformed_readings_do_not_stop_retries(self):
        recognize = Mock(side_effect=["211/2", "2/1/2", "211/2", "2/1/2"])
        opening = OpeningReads(recognize, STANDARD.sample_rate)
        for t in range(5):
            opening.observe(t / STANDARD.sample_rate, None)
        self.assertEqual(
            opening.reads,
            [[0, "211/2"], [0.5, "2/1/2"], [1, "211/2"], [1.5, "2/1/2"]],
        )
        self.assertTrue(opening.confirmed)
        self.assertEqual(recognize.call_count, 4)

    def test_different_valid_score_restarts_candidate(self):
        recognize = Mock(side_effect=["0/1/0", "1/1/0", "1/1/0"])
        opening = OpeningReads(recognize, STANDARD.sample_rate)
        opening.observe(0, None)
        opening.observe(0, None)
        opening.observe(0.5, None)
        self.assertFalse(opening.confirmed)
        opening.observe(1, None)
        self.assertTrue(opening.confirmed)
        self.assertEqual(opening.reads, [[0, "0/1/0"], [0.5, "1/1/0"], [1, "1/1/0"]])

    def test_retry_cost_after_dense_period(self):
        recognize = Mock(return_value="bad")
        opening = OpeningReads(recognize, STANDARD.sample_rate)
        dense_count = HUD.opening_dense_seconds * STANDARD.sample_rate
        for i in range(dense_count):
            opening.observe(i / STANDARD.sample_rate, None)
        last = (dense_count - 1) / STANDARD.sample_rate
        opening.observe(last + 0.5, None)
        self.assertEqual(recognize.call_count, dense_count)
        opening.observe(last + HUD.opening_retry_seconds, None)
        self.assertEqual(recognize.call_count, dense_count + 1)
        opening.observe(last + HUD.opening_retry_seconds + 0.5, None, changed=True)
        self.assertEqual(recognize.call_count, dense_count + 2)
        self.assertFalse(opening.confirmed)

    def test_hidden_kda_and_ordinary_change_times(self):
        # Four hidden samples, four unchanged visible samples, then three with
        # a genuine increase. The first two visible reads contain OCR noise.
        profile = STANDARD
        frames = [np.zeros((444, 640, 3), np.uint8) for _ in range(11)]
        old = np.zeros((3, 20, 16), np.uint8)
        new = np.full_like(old, 255)
        fields = [None] * 4 + [old] * 4 + [new] * 3
        recognize = Mock(side_effect=["bad", "bad", "0/1/0", "0/1/0"])
        opening = OpeningReads(recognize, profile.sample_rate)
        with (
            patch("hud.cv2.VideoCapture") as capture,
            patch("hud.kda_fields", side_effect=fields),
            patch("hud.health", return_value=1.0),
            patch("hud.recall", return_value=0),
            patch("hud.banner", return_value=0),
            patch("hud.number", return_value=1),
        ):
            capture.return_value.read.side_effect = [
                (True, frame) for frame in frames
            ] + [(False, None)]
            samples, changes, _, _ = measure("fixture", 0, profile, opening=opening)
        self.assertEqual(len(samples), len(frames))
        self.assertEqual(
            opening.reads,
            [[2, "bad"], [2.5, "bad"], [3, "0/1/0"], [3.5, "0/1/0"]],
        )
        self.assertEqual([t for t, _, _ in changes], [2, 4])
        self.assertEqual(changes[0][1], [])
        self.assertEqual(changes[1][1], [255.0, 255.0, 255.0])


if __name__ == "__main__":
    unittest.main()
