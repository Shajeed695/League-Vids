import unittest

import numpy as np
from planner import ROUGH_TARGET, pad_cuts, plan, reset_skip, speech_windows


class ReviewCuts(unittest.TestCase):
    def test_continuation_and_padding(self):
        words = [
            (640, 645.3, "but like"),
            (648.22, 650.2, "Zilean."),
            (650.58, 651.24, "My bad."),
        ]
        blocks = speech_windows(words)
        self.assertEqual(pad_cuts([[600, 646]], blocks, 0, 700), [[600, 652.24]])
        self.assertEqual(pad_cuts([[649, 680]], blocks, 0, 700), [[639.7, 680]])
        self.assertEqual(
            pad_cuts([[600, 645], [651, 680]], blocks, 0, 700), [[600, 680]]
        )

    def test_clear_pause(self):
        blocks = speech_windows([(1, 2, "Done."), (5, 6, "Next.")])
        self.assertEqual(pad_cuts([[0, 2.5]], blocks, 0, 9), [[0, 3]])

    def test_reset_evidence(self):
        events = [(10, "death", ""), (35, "respawn", ""), (70, "recall", "")]
        self.assertEqual(reset_skip(19, 25, events), "death")
        self.assertEqual(reset_skip(19, 40, events), "death")
        self.assertEqual(reset_skip(77, 99, events), "recall")
        self.assertEqual(reset_skip(60, 75, events), "recall")
        for left, right in [(35, 59), (19, 22), (89, 150), (2, 9)]:
            self.assertIsNone(reset_skip(left, right, events))
        self.assertIsNone(reset_skip(77, 99, events + [(75, "damage", "")]))
        self.assertIsNone(reset_skip(19, 45, events[:1]))

    def test_budget_and_explicit_skip(self):
        events = [(200, "recall", ""), (350, "tower", "")]
        signals = np.zeros((3000, 4))
        self.assertEqual(ROUGH_TARGET, 1200)
        cuts, _ = plan({}, events, [], signals, 0, 1500)
        self.assertTrue(1150 < sum(b - a for a, b in cuts) <= 1200)
        cuts, _ = plan(
            dict(target=1, skip=[[345, 347]]),
            events,
            [(340, 352, "Look!")],
            signals,
            0,
            1500,
        )
        self.assertIn([339.7, 345], cuts)
        self.assertIn([347, 354], cuts)
        self.assertLess(sum(b - a for a, b in cuts), 300)

    def test_manual_join_warning(self):
        import tempfile
        from pathlib import Path

        from timeline import report

        shots = [
            dict(frames=[0, 600], major=False, item=None),
            dict(frames=[1200, 1800], major=True, item=None),
        ]
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            report(
                out,
                shots,
                [],
                [(9, 11, "First thought."), (19, 21, "Next thought.")],
                None,
                [],
                0,
            )
            notes = (out / "Review.md").read_text(encoding="utf8")
            self.assertEqual(notes.count("Speech boundary at risk"), 2)
            self.assertIn("edit 00:10.00, source 00:15.00 to 00:25.00", notes)
            self.assertIn("Straight cut", notes)
