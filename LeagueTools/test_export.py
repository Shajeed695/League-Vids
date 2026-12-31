"""Short synthetic FFmpeg tests. No recording, music or sound asset is needed."""

import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from render import export, ff, probe
from timeline import assemble


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class ExportTest(unittest.TestCase):
    def test_shop_limiter_preserves_background_level(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            src = out / "tone.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "color=s=640x360:r=60:d=2",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=48000:duration=2",
                "-ac",
                2,
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                src,
            )
            # A silent cue isolates the limiter from the sound being added.
            cue = out / "silent.wav"
            with wave.open(str(cue), "wb") as wav:
                wav.setparams((2, 2, 48000, 0, "NONE", "NONE"))
                wav.writeframes(bytes(48000))
            shots = [dict(frames=[0, 120], item={"id": "test"})]
            catalog = {"test": {"icon": np.full((48, 48, 3), 220, np.uint8)}}
            levels = []
            for sound in (None, cue):
                export(src, out, shots, catalog, sound, "libx264")
                (path,) = (out / "render-cache/final").glob("*.wav")
                with wave.open(str(path), "rb") as wav:
                    self.assertEqual(wav.getnframes(), 96000)
                    pcm = np.frombuffer(wav.readframes(96000), "<i2").astype(float)
                levels.append(np.std(pcm))
            self.assertGreater(levels[0], 100)
            self.assertAlmostEqual(20 * np.log10(levels[1] / levels[0]), 0, delta=0.01)

    def test_mp4_and_transition_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "Match #2"
            out.mkdir()
            src = out / "fixture.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=640x360:r=60:d=10",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo:d=10",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-c:a",
                "aac",
                src,
            )
            shots = assemble(src, [(0, 1), (3, 4), (8, 9)], {}, [[]] * 20, 10)
            self.assertEqual([s["major"] for s in shots], [False, False, True])
            self.assertFalse(any(s["transition"] for s in shots))
            shots = assemble(
                src,
                [(0, 1), (4.5, 5.5), (9, 10)],
                {},
                [[]] * 20,
                10,
                [(1, "recall", ""), (5, "death", ""), (8, "respawn", "")],
            )
            self.assertEqual(
                [s["transition"] for s in shots], [None, "pullback", "focus"]
            )
            # Silent input exercises the optional audio path without adding any sound.
            silence = out / "silence.wav"
            with wave.open(str(silence), "wb") as w:
                w.setparams((1, 2, 44100, 0, "NONE", "NONE"))
                w.writeframes(bytes(44100))
            shots[-1]["item"] = {"id": "test"}
            export(
                src,
                out,
                shots,
                {"test": {"icon": np.full((48, 48, 3), 220, np.uint8)}},
                silence,
                "libx264",
            )
            v, a = probe(out / "Match #2.mp4")[:2]
            self.assertEqual(
                (v["codec_name"], v["nb_frames"], a["codec_name"]),
                ("h264", "180", "aac"),
            )
            self.assertFalse(list(out.glob("*.mlt")))
            export(
                src,
                out,
                shots,
                {"test": {"icon": np.full((48, 48, 3), 220, np.uint8)}},
                silence,
                "libx264",
                shop_db=-3,
            )
            metrics = json.loads(
                (out / "benchmarks.jsonl").read_text().splitlines()[-1]
            )
            self.assertEqual(metrics["hits"], dict(video=3, audio=2))
