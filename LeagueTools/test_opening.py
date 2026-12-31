"""Boundary evidence must not invent a reset or take priority over manual edits."""

import unittest

from planner import assess_opening, detect, plan, reset_skip
from review import opening_html


class OpeningTests(unittest.TestCase):
    def setUp(self):
        self.samples = [[1, 0, 1]] * 360
        self.counters = dict(
            opening_reads=[[0, "3/2/4"], [0.5, "3/2/4"]],
            scores=[[0, [], "3/2/4"]],
            banners=[],
        )

    def test_connected_evidence_and_overrides(self):
        events = [(1, "enemy", ""), (2, "Q", ""), (3, "recall", "")]
        speech = [(0, 3, "Wait"), (6, 18, "Here he comes."), (90, 94, "Later.")]
        info = assess_opening(
            {}, self.samples, self.counters, events, speech, -360, 180
        )
        self.assertEqual(info["review"], [0, 19])
        self.assertEqual(info["evidence"], ["Q", "enemy", "speech"])
        self.assertEqual(info["state"], "alive")
        args = events, speech, [[0] * 3] * 360, -360, 180
        cuts, protected = plan({"target": 1}, *args, opening=info)
        self.assertEqual(cuts[0], [0, 19])
        self.assertEqual(protected[0], [0, 19])
        cuts, _ = plan({"start": 2, "skip": [[8, 10]]}, *args, opening=info)
        self.assertEqual(cuts[0], [2, 8])
        self.assertEqual(cuts[1][0], 10)
        html = opening_html(dict(info, retained=True))
        for text in ("06:00", "3/2/4", "Retained", "Review opening", "jump(0)"):
            self.assertIn(text, html)

    def test_delayed_score_while_dead_then_real_death(self):
        self.samples[:20] = [[0, 0, 1]] * 20
        self.samples[60:80] = [[0, 0, 1]] * 20
        self.counters["scores"].extend([[4, [], "3/3/4"], [30, [], "3/4/4"]])
        events = detect(self.samples, self.counters, -360)
        self.assertEqual(
            [(t, k) for t, k, _ in events],
            [(10, "respawn"), (30, "death"), (40, "respawn")],
        )
        self.assertIsNone(reset_skip(4, 12, events))
        self.assertEqual(reset_skip(32, 41, events), "death")
        info = assess_opening({}, self.samples, self.counters, events, [], -360, 180)
        self.assertEqual(info["state"], "already dead")
        self.assertEqual(info["review"], [0, 11])

    def test_unreadable_is_not_dead_and_no_score_is_not_zero(self):
        self.samples[:20] = [[None, 0, 1]] * 20
        counters = dict(opening_reads=[], scores=[], banners=[])
        info = assess_opening({}, self.samples, counters, [], [], -360, 180)
        self.assertEqual(info["state"], "unknown")
        self.assertIsNone(info["score"])
        self.assertIn("unavailable", opening_html(info))
        self.assertEqual(info["protect_until"], 0)
        self.assertEqual(info["review"], [0, 180])

    def test_normal_pre_wave_entry(self):
        counters = dict(opening_reads=[[0, "0/0/0"], [0.5, "0/0/0"]], scores=[])
        info = assess_opening(
            {}, self.samples, counters, [(1, "feed", "")], [], -30, 180
        )
        self.assertFalse(info["late"])
        self.assertIsNone(info["review"])
        self.assertEqual(info["protect_until"], 0)
