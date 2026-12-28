import tempfile
import unittest
from pathlib import Path

from matches import edit_dir


class MatchNumbers(unittest.TestCase):
    def test_reuse_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "obs.mp4"
            src.write_bytes(b"first")
            out, digest = edit_dir(src, root)
            self.assertEqual(out, root / "Edits/League/Match #2")
            out.mkdir(parents=True)
            renamed = src.rename(root / "renamed.mp4")
            self.assertEqual(edit_dir(renamed, root), (out, digest))
            out.rmdir()
            src.write_bytes(b"other")
            self.assertEqual(edit_dir(src, root)[0].name, "Match #3")
            self.assertEqual(edit_dir(renamed, root)[0], out)

    def test_reserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Regression/Match #4").mkdir(parents=True)
            for n in (1, 4):
                src = root / f"Match #{n}.mp4"
                src.write_bytes(b"new")
                with self.assertRaises(ValueError):
                    edit_dir(src, root)
            src = root / "Match #5.mp4"
            src.write_bytes(b"first")
            self.assertEqual(edit_dir(src, root)[0].name, "Match #5")
            src.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                edit_dir(src, root)
