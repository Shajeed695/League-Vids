"""Short synthetic FFmpeg tests. No recording, music or sound asset is needed."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from encoding_profiles import X264_CRF, video_options
from render import export, ff, probe
from timeline import assemble


class EncodingProfileTest(unittest.TestCase):
    def test_amf_and_software_profiles(self):
        for mode, bitrate, peak, crf in (
            ("draft", "4M", "6M", 25),
            ("review", "8M", "12M", 21),
            ("final", "16M", "24M", 18),
        ):
            with self.subTest(mode=mode):
                self.assertEqual(
                    video_options(mode, "h264_amf"),
                    [
                        "-c:v",
                        "h264_amf",
                        "-quality",
                        "balanced",
                        "-b:v",
                        bitrate,
                        "-maxrate",
                        peak,
                    ],
                )
                self.assertEqual(
                    video_options(mode, "libx264"),
                    ["-c:v", "libx264", "-preset", "veryfast", "-crf", crf],
                )


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class ExportTest(unittest.TestCase):
    def test_profile_change_reencodes_only_affected_video(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            src = out / "fixture.mp4"
            ff(
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=640x360:r=60:d=2",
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
            shots = [dict(frames=[0, 120], item=None)]
            cache = out / "render-cache/draft"

            def render(encoder="libx264"):
                result = export(src, out, shots, {}, None, encoder, mode="draft")
                v, a = probe(result)[:2]
                self.assertEqual(
                    (v["width"], v["height"], v["r_frame_rate"], v["nb_frames"]),
                    (960, 540, "30/1", "60"),
                )
                self.assertAlmostEqual(float(a["duration"]), 2, delta=0.035)
                metrics = json.loads(
                    (out / "benchmarks.jsonl").read_text().splitlines()[-1]
                )
                (video,) = cache.glob("*.mov")
                (audio,) = (cache.parent / "audio").glob("*.wav")
                return metrics["hits"], video, audio

            def unavailable_amf(*args, **kwargs):
                if "h264_amf" in args:
                    raise subprocess.CalledProcessError(1, "ffmpeg")
                return ff(*args, **kwargs)

            with patch("render.ff", side_effect=unavailable_amf):
                hits, original_video, original_audio = render("auto")
            self.assertEqual(hits, dict(video=0, audio=0))
            self.assertEqual(
                json.loads((out / "QC-draft.json").read_text(encoding="utf8"))[
                    "settings"
                ]["encoder"],
                "libx264",
            )
            audio_bytes = original_audio.read_bytes()
            audio_mtime = original_audio.stat().st_mtime_ns

            # Another mode's options must have no effect on the draft cache.
            with patch.dict(X264_CRF, review=22):
                hits, video, audio = render()
            self.assertEqual(hits, dict(video=1, audio=1))
            self.assertEqual((video, audio), (original_video, original_audio))

            # Editing the current mode's options replaces only its video.
            with patch.dict(X264_CRF, draft=26):
                hits, video, audio = render()
            self.assertEqual(hits, dict(video=0, audio=1))
            self.assertNotEqual(video, original_video)
            self.assertFalse(original_video.exists())
            self.assertEqual(audio, original_audio)
            self.assertEqual(audio.read_bytes(), audio_bytes)
            self.assertEqual(audio.stat().st_mtime_ns, audio_mtime)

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
                (path,) = (out / "render-cache/audio").glob("*.wav")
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

            # Replacing the cue in place must invalidate only the purchase,
            # even if file size and modification time appear unchanged.
            stamp = silence.stat()
            with silence.open("r+b") as stream:
                stream.seek(-100, 2)
                stream.write(b"\x01")
            os.utime(silence, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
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
