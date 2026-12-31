import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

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

            audio_dir = out / "render-cache/audio"

            def metrics():
                return json.loads(
                    (out / "benchmarks.jsonl").read_text().splitlines()[-1]
                )

            for mode, width, count in [("draft", 960, 61), ("review", 1280, 122)]:
                video, audio = probe(render(mode))
                self.assertEqual(
                    (video["width"], int(video["nb_frames"])), (width, count)
                )
                self.assertAlmostEqual(float(audio["duration"]), 122 / 60, places=2)
                self.assertEqual(
                    metrics()["hits"]["audio"], 0 if mode == "draft" else 2
                )
                self.assertEqual(len(list(audio_dir.glob("*.wav"))), 2)
            original = {p: p.read_bytes() for p in audio_dir.glob("*.wav")}
            self.assertEqual(metrics()["audio_cache"]["cross_mode"], 2)
            self.assertEqual(
                metrics()["audio_cache"]["avoided_duplication_bytes"],
                sum(map(len, original.values())),
            )
            shots[1]["frames"][1] += 4
            render("review")
            self.assertEqual(metrics()["hits"], dict(video=1, audio=1))
            self.assertEqual(len(list(audio_dir.glob("*.wav"))), 3)
            shots[1]["frames"][1] -= 4
            render("review")
            self.assertEqual(set(audio_dir.glob("*.wav")), set(original))
            shots[1]["frames"][1] += 2
            with patch("qc.certify_export", side_effect=RuntimeError("failed QC")):
                with self.assertRaisesRegex(RuntimeError, "failed QC"):
                    render("review", True)
            self.assertTrue(all(p.read_bytes() == data for p, data in original.items()))
            # A failed release must leave the previous review's references
            # intact even after the draft releases its own copy.
            shots[1]["frames"][1] -= 2
            render("draft", True)
            self.assertTrue(all(p.exists() for p in original))
            render("draft")
            shots[1]["frames"][1] += 2
            render("review", True)
            self.assertEqual(set(audio_dir.glob("*.wav")), set(original))
            self.assertFalse(list((out / "render-cache/review").iterdir()))
            self.assertFalse((out / f"{out.name}.mp4").exists())

            shots[1]["frames"][1] -= 2
            cached = next(iter(original))
            data = original[cached]
            for damaged in (data[:-8], data[:-1] + bytes([data[-1] ^ 1])):
                cached.write_bytes(damaged)
                render("draft")
                self.assertEqual(metrics()["hits"], dict(video=2, audio=1))
                self.assertEqual(metrics()["audio_cache"]["repaired"], 1)
                self.assertEqual(cached.read_bytes(), data)
            render("draft", True)
            self.assertFalse(list(audio_dir.glob("*.wav")))

    def test_stem_changes_and_uncertain_references(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            src = out / "stems.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=s=320x180:r=60:d=4",
                "-f",
                "lavfi",
                "-i",
                "sine=sample_rate=48000:duration=4",
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-map",
                "1:a",
                "-map",
                "1:a",
                "-ac",
                2,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                src,
            )
            shots = [dict(frames=[i, i + 60], item=None) for i in (0, 120)]
            audio = out / "render-cache/audio"
            config = {"mic_db": -2}

            def render(mode, expected, release=False):
                export(
                    src,
                    out,
                    shots,
                    {},
                    None,
                    "libx264",
                    mode=mode,
                    mix_config=config,
                    release=release,
                )
                row = json.loads(
                    (out / "benchmarks.jsonl").read_text().splitlines()[-1]
                )
                self.assertEqual(row["hits"]["audio"], expected)
                return row["audio_cache"]

            render("draft", 0)
            render("review", 2)
            protected = set(audio.glob("*.wav"))
            config["bridges"] = [[0.2, 0.6, 1.2]]
            render("review", 1)
            config["mic_db"] = -4
            render("review", 0)
            self.assertEqual(len(list(audio.glob("*.wav"))), 4)
            index = audio / "references.json"
            index.write_text("{}")
            self.assertFalse(render("review", 2, True)["references_reliable"])
            index.unlink(missing_ok=True)
            self.assertFalse(render("review", 2, True)["references_reliable"])
            self.assertTrue(all(p.exists() for p in protected))
