import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from detectors import HUD
from hud_geometry import STANDARD
from pipeline import decisions, detector_key, stage, write
from render import export, ff, probe


class Workflow(unittest.TestCase):
    def test_detector_cache_dependencies(self):
        moved = replace(STANDARD, inventory=STANDARD.inventory.translated(-1, 0))
        tuned = replace(HUD, kda_brightness=HUD.kda_brightness + 1)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            calls = []

            def work():
                calls.append(1)
                write(out / "samples.json", calls)

            for profile, settings, expected in [
                (STANDARD, HUD, 1),
                (replace(STANDARD), replace(HUD), 1),
                (moved, HUD, 2),
                (moved, tuned, 3),
                (moved, tuned, 3),
            ]:
                key = detector_key(profile, settings)
                stage(out, "hud", [key], ["samples.json"], work)
                self.assertEqual(len(calls), expected)

    def test_cache_decisions(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            calls = []

            def work():
                calls.append(1)
                write(out / "part.json", calls)

            for key in [1, 1, 2]:
                stage(out, "stage", [key], ["part.json"], work)
            self.assertEqual(len(calls), 2)
            (out / "part.json").unlink()
            stage(out, "stage", [2], ["part.json"], work)
            self.assertEqual(len(calls), 3)
            entry = dict(action="keep", start=2, end=4, reason="joke")
            write(out / "decisions.json", [entry])
            self.assertEqual(decisions(out, {}, 5)[0]["keep"], [[2, 4]])
            with self.assertRaises(ValueError):
                decisions(out, {"skip": [[1, 3]]}, 5)

    def test_preview_revision(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            src = out / "fixture.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=640x360:r=60:d=3",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo:d=3",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-c:a",
                "aac",
                src,
            )
            shots = [
                dict(frames=[0, 61], item=None),
                dict(frames=[90, 151], item=None, transition="focus"),
            ]

            def render(mode, release=False):
                return export(
                    src, out, shots, {}, None, "libx264", mode=mode, release=release
                )

            for mode, width, count in [("draft", 960, 61), ("review", 1280, 122)]:
                video, audio = probe(render(mode))
                self.assertEqual(
                    (video["width"], int(video["nb_frames"])), (width, count)
                )
                self.assertAlmostEqual(float(audio["duration"]), 122 / 60, places=2)
            shots[1]["frames"][1] += 2
            render("review", True)
            last = json.loads((out / "benchmarks.jsonl").read_text().splitlines()[-1])
            self.assertEqual(last["hits"], dict(video=1, audio=1))
            self.assertFalse(list((out / "render-cache/review").iterdir()))
            self.assertFalse((out / f"{out.name}.mp4").exists())

            shots[1]["frames"][1] -= 2
            cached = next((out / "render-cache/draft").glob("*.wav"))
            cached.write_bytes(cached.read_bytes()[:-8])
            render("draft")
            last = json.loads((out / "benchmarks.jsonl").read_text().splitlines()[-1])
            self.assertEqual(last["hits"], dict(video=2, audio=1))
