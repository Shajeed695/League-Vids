import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from revisions import DIRECTORY, active_revision, publish, revision_path, staging


def fixture(stage, source, count):
    shots = [{"frames": [120 * index, 120 * index + 60]} for index in range(count)]
    joins = [
        dict(join=i, left=2 * i - 1, right=2 * i, edit=i, sheet=f"join-{i:03}.jpg")
        for i in range(1, count)
    ]
    data = {
        "plan.json": dict(shots=shots, protected=[], events=[]),
        "joins.json": dict(joins=joins),
        "calibration.json": dict(sheet=True, checks=[]),
        "audit.json": dict(issues=[], cues=[]),
        "pacing.json": [],
    }
    for name, value in data.items():
        (stage / name).write_text(json.dumps(value), encoding="utf8")
    with (stage / "suggested.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["start", "end", "edit"])
        writer.writerows((2 * index, 2 * index + 1, index) for index in range(count))
    (stage / "Review.md").write_text("# review", encoding="utf8")
    images = [row["sheet"] for row in joins] + ["calibration.jpg"]
    for name in images:
        cv2.imwrite(str(stage / name), np.zeros((10, 10, 3), np.uint8))
    html = (
        f'<!doctype html><h1>Review</h1><video src="{source.resolve().as_uri()}"></video>'
        + "".join(f'<img src="{name}">' for name in images)
        + "<p>League Vids is not endorsed by Riot Games</p>"
    )
    (stage / "Review.html").write_text(html, encoding="utf8")


class ReviewRevisions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.source = self.out / "test.mp4"
        self.source.touch()

    def publish(self, count):
        with staging(self.out) as stage:
            fixture(stage, self.source, count)
            return publish(self.out, stage, source=self.source)

    def test_rotation_links_and_immutable_inputs(self):
        for name in ("settings.json", "decisions.json", "mine.csv", "speech.json"):
            (self.out / name).write_text("untouched", encoding="utf8")
        archive = self.out / "initial proposal"
        archive.mkdir()
        (archive / "Review.html").write_text("baseline", encoding="utf8")
        first = self.publish(3)
        second = self.publish(2)
        third = self.publish(1)
        self.assertEqual(active_revision(self.out), third)
        self.assertFalse(revision_path(self.out, first).exists())
        self.assertTrue(revision_path(self.out, second).is_dir())
        current = revision_path(self.out, third)
        self.assertFalse(list(current.glob("join-*.jpg")))
        entry = (self.out / "Review.html").read_text(encoding="utf8")
        self.assertIn(f'<base href="{DIRECTORY}/{third}/">', entry)
        self.assertIn(f"../{second}/Review.html", entry)
        self.assertIn('href="suggested.csv"', entry)
        self.assertIn("not endorsed by Riot Games", entry)
        self.assertEqual((archive / "Review.html").read_text(), "baseline")
        for name in ("settings.json", "decisions.json", "mine.csv", "speech.json"):
            self.assertEqual((self.out / name).read_text(), "untouched")

    def test_generation_and_activation_failures_keep_original_entry(self):
        first = self.publish(3)
        original = (self.out / "Review.html").read_bytes()
        with self.assertRaises(RuntimeError), staging(self.out) as stage:
            fixture(stage, self.source, 2)
            raise RuntimeError("generation interrupted")
        with staging(self.out) as stage:
            fixture(stage, self.source, 2)
            (stage / "join-001.jpg").unlink()
            with self.assertRaises(ValueError):
                publish(self.out, stage, source=self.source)
        with staging(self.out) as stage:
            fixture(stage, self.source, 2)
            with patch.object(
                Path, "replace", side_effect=OSError("interrupted activation")
            ), self.assertRaises(OSError):
                publish(self.out, stage, source=self.source)
        self.assertEqual((self.out / "Review.html").read_bytes(), original)
        self.assertEqual(active_revision(self.out), first)
        self.assertTrue((revision_path(self.out, first) / "join-002.jpg").is_file())
        next_revision = self.publish(1)
        kept = [path.name for path in (self.out / DIRECTORY).iterdir() if path.is_dir()]
        self.assertCountEqual(kept, [first, next_revision])

    def test_legacy_review_is_retained_as_previous(self):
        fixture(self.out, self.source, 2)
        original_plan = (self.out / "plan.json").read_bytes()
        self.publish(1)
        previous = next(
            path
            for path in (self.out / DIRECTORY).iterdir()
            if path.is_dir() and path.name != active_revision(self.out)
        )
        self.assertEqual((previous / "plan.json").read_bytes(), original_plan)
        self.assertEqual((self.out / "plan.json").read_bytes(), original_plan)

    def test_rotation_preserves_manual_work_in_old_revision(self):
        first = revision_path(self.out, self.publish(2))
        (first / "mine.csv").write_text("manual", encoding="utf8")
        second = revision_path(self.out, self.publish(2))
        (second / "suggested.csv").write_text("adjusted", encoding="utf8")
        self.publish(2)
        self.publish(2)
        self.assertEqual((first / "mine.csv").read_text(), "manual")
        self.assertEqual((second / "suggested.csv").read_text(), "adjusted")
