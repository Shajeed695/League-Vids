import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import read
from qc import failure, fingerprint, identity, publish, report_path


class QCIdentity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "Match #2"
        self.out.mkdir()
        self.video = self.out / "Match #2.mp4"
        self.video.write_bytes(b"original")
        self.target = report_path(self.video, "final")
        self.report = dict(mode="final", file=fingerprint(self.video))
        publish(self.target, self.report)

    def test_identity_is_content_bound(self):
        self.assertEqual(self.target.name, "QC-final.json")
        self.assertEqual(identity(self.video, self.report), "matched")
        self.video.write_bytes(b"modified")
        self.assertEqual(identity(self.video, self.report), "stale")
        self.assertEqual(identity(self.video, {"frames": 32}), "unverified")
        self.assertNotEqual(report_path(self.out / "master.mp4", "final"), self.target)

    def test_mp4_replace_failure_preserves_previous_pair(self):
        new = self.out / "pending.mp4"
        new.write_bytes(b"new")
        page = self.out / "QC.html"
        original = page.read_bytes()
        with (
            patch.object(Path, "replace", side_effect=PermissionError),
            self.assertRaises(PermissionError),
        ):
            publish(self.target, {"mode": "final"}, pending=new, destination=self.video)
        self.assertEqual(page.read_bytes(), original)
        self.assertEqual(read(self.target), self.report)
        self.assertEqual(identity(self.video, self.report), "matched")

    def test_failure_report_is_separate(self):
        failure(self.video, "final", ValueError("broken <media>"))
        attempt = self.target.with_suffix(".failed.json")
        self.assertEqual(read(attempt)["checks"][0]["status"], "failed")
        self.assertIn(
            "broken &lt;media&gt;",
            attempt.with_suffix(".html").read_text(encoding="utf8"),
        )
        self.assertEqual(read(self.target), self.report)

    def test_report_replace_failure_restores_mp4_and_json(self):
        new = self.out / "pending.mp4"
        new.write_bytes(b"new")
        original = {p: p.read_bytes() for p in self.out.iterdir() if p != new}
        replace = Path.replace

        def fail_on_html(source, target):
            if target == self.target.with_suffix(".html"):
                raise PermissionError("locked report")
            return replace(source, target)

        with (
            patch.object(Path, "replace", fail_on_html),
            self.assertRaises(PermissionError),
        ):
            publish(self.target, {"mode": "final"}, pending=new, destination=self.video)
        self.assertEqual({p: p.read_bytes() for p in self.out.iterdir()}, original)
