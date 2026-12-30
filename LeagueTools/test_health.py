"""Health confirmation requires visual evidence and continuous readings."""

import unittest

import numpy as np
from audit import calibration
from gameplay import CENTRES, casts
from hud import health
from hud_geometry import STANDARD
from planner import detect, resets
from regions import observations


def events(values):
    records = observations([[h, 0, 1] for h in values])
    return [(t, k) for t, k, _ in detect(records, {"scores": [], "banners": []}, 0)]


class Health(unittest.TestCase):
    def test_empty_needs_zero_label(self):
        frame = np.zeros((444, 640, 3), np.uint8)
        strip = STANDARD.health.crop(frame)
        for colour in (0, 90, 255):
            strip[:] = colour
            self.assertIsNone(health(frame))
        strip[:] = 0
        strip[:, 80:150] = (0, 180, 0)
        self.assertIsNone(health(frame))
        strip[:, :150] = (0, 180, 0)
        self.assertEqual(health(frame), 0.5)
        strip[:] = 0
        # The sampled strip sees the top and sides of a zero followed by a slash.
        strip[0, 130:134] = 255
        strip[1:, 129] = strip[1:, 134] = 255
        self.assertIsNone(health(frame))
        strip[:, 141] = 255
        self.assertEqual(health(frame), 0)
        strip[:, 131:133] = 255
        self.assertIsNone(health(frame))

    def test_unknown_breaks_empty_intervals_and_damage_history(self):
        prefix = [1] * 20
        self.assertEqual(
            events(prefix + [0] * 6 + [1]), [(10, "death"), (13, "respawn")]
        )
        for gap in ([None] * 6, [0, 0, None, 0, 0, 0]):
            self.assertEqual(events(prefix + gap + [1]), [])
        self.assertEqual(events(prefix + [None, 0.6, 0.4]), [(11, "damage")])

    def test_unknown_is_not_alive_or_regeneration(self):
        rows = [dict.fromkeys(CENTRES, (None, True)) for _ in range(12)]
        for i, n in enumerate((90, 90, 89, 89), 4):
            rows[i]["R"] = (n, False)
        samples = [[None, 0, 1]] * 12
        self.assertFalse(casts(rows, samples, {}))
        channel = [[0.5, (16 - i) / 16, 1] for i in range(16)]
        self.assertEqual(resets(channel + [[1, 0, 1]]), [8])
        self.assertFalse(resets(channel + samples))
        report = calibration(
            [dict(codec_type="video")], {}, samples, [], [], [], [], 1, "test"
        )
        self.assertEqual(report["unknown_health_samples"], 12)
        self.assertEqual(report["gameplay_fraction"], 1)
