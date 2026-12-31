import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import decisions, write
from timeline import assemble, frame_ranges, manual_cuts


class CutValidation(unittest.TestCase):
    def test_frame_order_before_source_access(self):
        with patch("timeline.cv2.VideoCapture") as capture:
            for rows in (
                [],
                [(0, 1), (0, 1)],
                [(0, 1), (0.99, 2)],
                [(2, 3), (0, 1)],
                [(1, 0)],
                [(0, 0.001)],
                [(-0.001, 1)],
                [(0, 3.1)],
                [(0, float("inf"))],
                [(float("nan"), 1)],
            ):
                with self.subTest(rows=rows), self.assertRaises(ValueError):
                    assemble(None, rows, {}, [], 3)
            capture.assert_not_called()

    def test_csv_adjacency_and_suggested_precision(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cuts.csv"
            path.write_text(
                "start,end,note\n0,0.5,a\n0.5,1.0167,b\n", encoding="utf-8-sig"
            )
            cuts = manual_cuts(path, 61 / 60)
            self.assertEqual(frame_ranges(cuts, 61 / 60), [(0, 30), (30, 61)])
            for data in (
                "start,end\n",
                "start,stop\n0,1",
                "start,end,end\n0,1,2",
                "start,end\n0,",
                "start,end\n1",
                "start,end\n0,nan",
            ):
                path.write_text(data)
                with (
                    self.subTest(data=data),
                    self.assertRaisesRegex(ValueError, "cuts.csv"),
                ):
                    manual_cuts(path, 3)

    def test_decisions_do_not_write_during_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            path = out / "decisions.json"
            decisions(out, {}, 3, create=False)
            self.assertFalse(path.exists())
            for entry in (
                None,
                {},
                [1],
                [dict(action="keep", start=False, end=2, reason="x")],
            ):
                write(path, entry)
                with (
                    self.subTest(entry=entry),
                    self.assertRaisesRegex(ValueError, "decisions.json"),
                ):
                    decisions(out, {}, 3, create=False)
