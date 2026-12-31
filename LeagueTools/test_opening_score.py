"""A recording boundary must not turn existing scores into new events."""

import unittest

from opening_score import analyse, repeated_score
from planner import detect


def counters(scores, reads=None):
    data = dict(scores=[[t, None, s] for t, s in scores], banners=[])
    if reads is not None:
        data["opening_reads"] = reads
    return data


class OpeningScore(unittest.TestCase):
    def test_confirmed_existing_high_score_and_subsequent_changes(self):
        data = counters(
            [(0, "7/2/3"), (10, "8/2/3"), (15, "99/2/3"), (20, "8/3/4")],
            [(0, "7/2/3"), (0.5, "7/2/3")],
        )
        events, info = analyse(data, -360)
        self.assertEqual(info["score"], "7/2/3")
        self.assertEqual(info["score_time"], 0)
        self.assertTrue(info["confirmed"])
        self.assertEqual(
            events,
            [(10, "kill", "8/2/3"), (20, "death", "8/3/4"), (20, "assist", "8/3/4")],
        )

    def test_independent_frames_required(self):
        self.assertIsNone(repeated_score([(0, "3/2/4"), (0, "3/2/4")]))
        self.assertIsNone(repeated_score([(0, "3/2/4"), (0.5, "4/2/4"), (1, "3/2/4")]))
        self.assertEqual(
            repeated_score([(0, "3/2/4"), (0.5, "32/4"), (1, "3/2/4")]),
            (0, "3/2/4"),
        )

    def test_recovery_after_bad_first_reading(self):
        for incorrect in ("4/0/0", "2/0/0", "30/0"):
            with self.subTest(incorrect=incorrect):
                data = counters(
                    [(0, incorrect), (0.5, "4/0/0"), (1, "3/0/0"), (100, "4/0/0")],
                    [(0, incorrect), (1, "3/0/0"), (1.5, "3/0/0")],
                )
                events, info = analyse(data, -360)
                self.assertEqual(info["score"], "3/0/0")
                self.assertEqual(info["score_time"], 1)
                self.assertEqual(events, [(100, "kill", "4/0/0")])

    def test_delayed_retry_does_not_create_past_events(self):
        data = counters(
            [(0, "211/2"), (78.5, "2/1/3"), (84, "2/2/3")],
            [(4, "211/2"), (4.5, "2/1/2"), (5, "211/2"), (6, "2/1/2")],
        )
        events, info = analyse(data, -430)
        self.assertEqual(info["score"], "2/1/2")
        self.assertEqual(info["score_time"], 4.5)
        self.assertEqual(events, [(78.5, "assist", "2/1/3"), (84, "death", "2/2/3")])

    def test_immediate_genuine_kill(self):
        for score, change in (("0/0/0", "1/0/0"), ("0/1/0", "1/1/0")):
            with self.subTest(score=score):
                data = counters([(0, score), (2, change)], [(0, score), (0.5, score)])
                self.assertEqual(analyse(data, -177)[0], [(2, "kill", change)])

    def test_unknown_fresh_baseline_does_not_invent_score_event(self):
        data = counters([(0.5, "1/0/0")], [(0, "0/0/0"), (0.5, "1/0/0")])
        events, info = analyse(data, -360)
        self.assertFalse(events)
        self.assertIsNone(info["score"])
        self.assertFalse(info["confirmed"])

    def test_legacy_safe_baseline_and_noise(self):
        data = counters([(0, "7/2/3"), (100, "8/2/3")])
        events, info = analyse(data, -360)
        self.assertFalse(info["confirmed"])
        self.assertEqual(info["score"], "7/2/3")
        self.assertEqual(events, [(100, "kill", "8/2/3")])
        for incorrect in ("4/0/0", "2/0/0"):
            data = counters(
                [(0, incorrect), (1, "3/0/0"), (2, "3/0/0"), (100, "4/0/0")]
            )
            events, info = analyse(data, -360)
            self.assertEqual(info["score"], "3/0/0")
            self.assertEqual(events, [(100, "kill", "4/0/0")])

    def test_legacy_preserves_glyph_change(self):
        data = dict(
            scores=[
                [0, [], "2/0/0"],
                [1, [70, 0, 0], "3/0/0"],
                [2, [23, 0, 0], "3/0/0"],
            ],
            banners=[],
        )
        self.assertEqual(analyse(data, -360)[0], [(1, "kill", "3/0/0")])

    def test_first_score_cannot_hide_real_health_death(self):
        data = counters([(0, "3/2/4"), (1, "3/2/4")])
        health = [[1, 0, True]] * 8 + [[0, 0, True]] * 10 + [[1, 0, True]] * 8
        self.assertEqual(
            [(t, kind) for t, kind, _ in detect(health, data, -360)],
            [(4, "death"), (9, "respawn")],
        )
