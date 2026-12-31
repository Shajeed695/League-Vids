"""Checks for incomplete analysis and recovery of disposable cache files."""

import json
import os
import shutil
import tempfile
import unittest
import wave
from pathlib import Path

from hud_geometry import STANDARD
from integrity import (
    VOICE_RATE,
    audio_window,
    expected_frames,
    stream_duration,
    validate_prepared,
    validate_video,
    validate_voice,
)
from pipeline import stage, write
from render import ff


def silence(path, seconds):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, VOICE_RATE, 0, "NONE", "NONE"))
        audio.writeframes(bytes(round(seconds * VOICE_RATE) * 2))


class AudioIntegrity(unittest.TestCase):
    def test_expected_frames(self):
        self.assertEqual(expected_frames(0.25), 1)
        self.assertEqual(expected_frames(3.25), 7)
        self.assertEqual(expected_frames(1668.616667), 3337)
        self.assertEqual(
            stream_duration({"duration_ts": 96000, "time_base": "1/48000"}), 2
        )
        with self.assertRaises(ValueError):
            expected_frames(0.1)

    def test_silent_audio_and_final_partial_window(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "voice.wav"
            silence(path, 0.73)
            validate_voice(path, 0.75, 0.73)
            with wave.open(str(path), "rb") as audio:
                self.assertEqual(audio_window(audio, last=False), bytes(VOICE_RATE))
                self.assertEqual(audio_window(audio, last=True), bytes(7360))
            silence(path, 1.5)
            validate_voice(path, 0.75, 1.5)

    def test_truncated_audio_is_not_silence(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "voice.wav"
            silence(path, 1)
            path.write_bytes(path.read_bytes()[:-2])  # Preserve the original header.
            with self.assertRaisesRegex(ValueError, "declared sample count"):
                validate_voice(path, 1, 1)
            with wave.open(str(path), "rb") as audio:
                audio_window(audio, last=False)
                with self.assertRaisesRegex(ValueError, "inside"):
                    audio_window(audio, last=True)
            silence(path, 0.4)
            with self.assertRaisesRegex(ValueError, "expected"):
                validate_voice(path, 1, 1)
            with wave.open(str(path), "rb") as audio:
                with self.assertRaisesRegex(ValueError, "before"):
                    audio_window(audio, last=False)


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class VideoIntegrity(unittest.TestCase):
    def proxy(self, path, size, count, rate=2):
        ff(
            "-f",
            "lavfi",
            "-i",
            f"color=s={size[0]}x{size[1]}:r={rate}",
            "-frames:v",
            count,
            "-c:v",
            "ffv1" if path.suffix == ".mkv" else "mjpeg",
            "-threads",
            "1",
            path,
        )

    def test_prepared_video_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            for name, size in (
                ("scan.avi", STANDARD.overview_size),
                ("field.avi", STANDARD.field_size),
                ("hud.mkv", STANDARD.proxy_size),
            ):
                self.proxy(out / name, size, 3)
            silence(out / "voice.wav", 1.5)
            write(out / "speech_track.json", 1)
            write(out / "hud-filter.json", STANDARD.filter)
            streams = [
                {"codec_type": "video", "duration": "1.5"},
                {"codec_type": "audio", "duration": "1.5"},
            ]
            for deep in (True, False):
                validate_prepared(out, streams, 1, deep=deep)
            self.proxy(out / "field.avi", STANDARD.field_size, 2)
            for deep in (True, False):
                with self.assertRaisesRegex(ValueError, "field.avi.*expected 3 frames"):
                    validate_prepared(out, streams, 1, deep=deep)

    def test_dimensions_rate_and_physical_truncation(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "scan.avi"
            self.proxy(path, (160, 90), 4)
            with self.assertRaisesRegex(ValueError, "320x180"):
                validate_video(path, STANDARD.overview_size, 4, deep=True)
            self.proxy(path, STANDARD.overview_size, 4, rate=3)
            with self.assertRaisesRegex(ValueError, "2 fps"):
                validate_video(path, STANDARD.overview_size, 4, deep=True)
            self.proxy(path, STANDARD.overview_size, 4)
            path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])
            with self.assertRaises(ValueError):
                validate_video(path, STANDARD.overview_size, 4, deep=True)


class Recovery(unittest.TestCase):
    def test_invalid_cache_recovers_once_and_invalid_rebuild_stays_failed(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            part = out / "part.txt"
            work_calls = []
            checks = []
            successful = True

            def work():
                work_calls.append(True)
                part.write_text("good" if successful else "bad!", encoding="utf8")

            def validate(deep):
                checks.append(deep)
                if part.read_text(encoding="utf8") != "good":
                    raise ValueError("damaged cache output")

            def run():
                stage(out, "prepare", [1], ["part.txt"], work, validate=validate)

            def corrupt():
                stat = part.stat()
                part.write_text("bad!", encoding="utf8")
                os.utime(part, ns=(stat.st_atime_ns, stat.st_mtime_ns))

            run()
            run()
            self.assertEqual(len(work_calls), 1)
            self.assertEqual(checks, [True, False])
            corrupt()
            run()
            self.assertEqual(len(work_calls), 2)
            self.assertEqual(checks, [True, False, False, True])
            successful = False
            corrupt()
            with self.assertRaisesRegex(ValueError, "damaged cache"):
                run()
            self.assertEqual(len(work_calls), 3)
            self.assertEqual(checks, [True, False, False, True, False, True])
            self.assertNotIn("prepare", json.loads((out / "cache.json").read_text()))
