"""Public checks for the private fixture benchmark using synthetic inputs only."""

import unittest
from unittest.mock import patch

import numpy as np
from benchmark import fresh_readings, labelled_events, refresh, timed, validate_indices


class Benchmark(unittest.TestCase):
    def test_indices_use_recording_time(self):
        validate_indices([2, 3, 100], 101)
        for invalid in ([], [2, 2], [1, 0], [True], [-1], [3], [1.5]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_indices(invalid, 3)

    def test_scoring_scope(self):
        events = [
            (97, "flash", ""),
            (200, "flash", ""),
            (600, "feed", ""),
            (610, "enemy", ""),
        ]
        scores = labelled_events(events, range(2100))
        self.assertEqual(scores["enemy"]["tp"], 1)
        self.assertEqual(scores["flash"]["tp"], 1)
        self.assertEqual(scores["flash"]["fp"], 0)
        self.assertEqual(scores["feed"]["false_positives"], [600])
        self.assertIsNone(scores["feed"]["recall"])
        self.assertEqual(scores["death"]["fn"], 3)
        with self.assertRaises(ValueError):
            labelled_events(events, [194])

    def test_feed_history_and_original_indices(self):
        tile = np.ones((6, 6))
        with (
            patch("benchmark.hud_read", side_effect=lambda f: dict(level=1, gold=0)),
            patch("benchmark.battlefield", return_value=(False, tile)),
            patch("benchmark.health", return_value=None),
            patch("benchmark.recall", return_value=0),
            patch("benchmark.kda_fields", return_value=None),
        ):
            fresh = fresh_readings(
                [(i, None, None) for i in (0, 1, 3)], [{"feed": False}] * 4
            )
        data = dict(samples=[[1, 0, 1]] * 4, gameplay=[{}] * 4)
        updated = refresh(data, fresh)
        self.assertEqual(
            [r.get("feed") for r in updated["gameplay"]], [True, False, None, False]
        )
        self.assertEqual(updated["samples"][2], [1, 0, 1])
        self.assertEqual(
            updated["samples"][3],
            [None, 0, 0, dict(health=False, level=True, gold=True)],
        )
        self.assertEqual(data, dict(samples=[[1, 0, 1]] * 4, gameplay=[{}] * 4))

    def test_repeats_cannot_change_outputs(self):
        with self.assertRaises(ValueError):
            timed(iter([1, 2]).__next__, 1)
