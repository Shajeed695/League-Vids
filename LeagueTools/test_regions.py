"""Scoreboard occlusion must not silence the rest of a readable HUD."""

import json
import unittest
from unittest.mock import patch

import numpy as np
from audit import calibration
from gameplay import BANK, CENTRES, interpret
from hud import measure
from hud_geometry import STANDARD
from planner import detect
from regions import in_game
from timeline import gameplay_end


def read_sample(frame, offset=0):
    with patch("hud.cv2.VideoCapture") as capture:
        capture.return_value.read.side_effect = [(True, frame), (False, None)]
        samples, scores, banners, _ = measure("fixture", offset)
    return json.loads(json.dumps(samples[0])), scores, banners


class RegionValidity(unittest.TestCase):
    def test_independent_anchors_and_banner(self):
        frame = np.zeros((444, 640, 3), np.uint8)
        STANDARD.banner.crop(frame)[:] = (0, 180, 210)
        STANDARD.health.crop(frame)[:] = (0, 180, 0)
        single, _, banners = read_sample(frame)
        self.assertFalse(in_game(single))
        self.assertFalse(banners)
        bits = BANK["level"][0][1]
        level = STANDARD.level.crop(frame)[:, :, 1]
        level[:] = (
            np.array(list(f"{bits:0112b}"), dtype=np.uint8).reshape(level.shape) * 255
        )
        sample, scores, banners = read_sample(frame)
        self.assertEqual(sample[:3], [1, 0, 0])
        self.assertEqual(sample[3], dict(health=True, level=True, gold=False))
        self.assertTrue(in_game(sample))
        self.assertFalse(scores)
        self.assertEqual([t for t, _ in banners], [0])
        self.assertFalse(in_game(read_sample(frame, 10)[0]))
        with patch("hud.number", side_effect=[None, 0]):
            self.assertTrue(in_game(read_sample(frame)[0]))

    def test_events_with_and_without_scoreboard(self):
        rows = [dict.fromkeys(CENTRES, (None, True)) for _ in range(12)]
        for i, row in enumerate(rows):
            row.update(cs=None, level=1 + int(i >= 4), enemy=i in (4, 5, 6), feed=False)
        for i, n in enumerate((8, 8, 7, 7, 6, 6), 4):
            rows[i]["Q"] = (n, False)
        full = [[1 if i < 4 else 0.8, 0, 1] for i in range(12)]
        masked = [[s[0], 0, 0, dict(health=True, level=True, gold=False)] for s in full]
        counters = dict(scores=[], banners=[])
        expected = interpret(rows, full, {}) + detect(full, counters, 0)
        self.assertTrue(
            {"level", "trade", "Q", "damage"} <= {k for _, k, _ in expected}
        )
        self.assertEqual(
            interpret(rows, masked, {}) + detect(masked, counters, 0), expected
        )
        self.assertFalse(any(k == "cs" for _, k, _ in expected))
        blank = [[0, 0, 0]] * 8
        self.assertEqual(
            detect(full + blank + full[:2], counters, 0), detect(full, counters, 0)
        )
        self.assertFalse(in_game([1, 0, 0]))

    def test_visibility_and_end(self):
        bottom = [1, 0, 0, dict(health=True, level=False, gold=True)]
        samples = [bottom] * 7 + [[0, 0, 0]] * 13
        self.assertEqual(gameplay_end(samples, 10), 8.5)
        self.assertEqual(gameplay_end(samples, 10, 9), 9)
        report = calibration(
            [dict(codec_type="video")], {}, samples, [], [], [], [], 1, "test"
        )
        self.assertEqual(report["kda_fraction"], 0)
        self.assertEqual(report["gameplay_fraction"], 0.35)
        self.assertEqual(report["bottom_hud_fallback_samples"], 7)
        with self.assertRaises(ValueError):
            gameplay_end(samples[1:], 10)
