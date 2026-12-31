"""Exercise preparation with a real two-track source and disposable outputs."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from analyze import prepare_media
from pipeline import read, version
from render import ff
from scan import assemble_signals


class SignalAlignment(unittest.TestCase):
    def test_legacy_order_and_rejected_misalignment(self):
        video = [[0, 0, 50.1, 0], [1, 25.12, 61, 1]]
        audio = [[0, 20.5], [1, 0]]
        self.assertEqual(
            assemble_signals(video, audio, 2),
            [[0, 50.1, 20.5, 0], [25.12, 61, 0, 1]],
        )
        for rows in (audio[:1], audio + [[2, 3]], audio[::-1], [audio[0]] * 2):
            with self.subTest(audio=rows), self.assertRaises(ValueError):
                assemble_signals(video, rows, 2)
        with self.assertRaises(ValueError):
            assemble_signals(video[::-1], audio, 2)


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class Preparation(unittest.TestCase):
    def test_switch_and_independent_repairs(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            src = out / "match.mp4"
            # Give FFprobe several HUD frames to establish the Matroska rate.
            ff(
                "-f", "lavfi", "-i", "testsrc2=s=320x180:r=60:d=3",
                "-f", "lavfi", "-i", "sine=440:d=3",
                "-f", "lavfi", "-i", "sine=880:d=3",
                "-map", "0:v", "-map", "1:a", "-map", "2:a", src,
            )
            voice = out / "voice.wav"
            proxies = [out / name for name in ("scan.avi", "field.avi", "hud.mkv")]

            def prepare(track):
                prepare_media(src, out, "same-source", {"speech_track": track})
                self.assertEqual(read(out / "speech_track.json"), track)
                rows = (out / "benchmarks.jsonl").read_text().splitlines()
                return {row["stage"]: row["hit"] for row in map(json.loads, rows[-2:])}

            video_hit = {"prepare_video": True, "prepare_audio": False}
            self.assertEqual(prepare(1), dict(video_hit, prepare_video=False))
            original = voice.read_bytes()
            video = list(map(version, proxies))
            self.assertEqual(prepare(2), video_hit)
            selected = voice.read_bytes()
            self.assertNotEqual(original, selected)
            voice.write_bytes(selected[:-2])
            self.assertEqual(prepare(2), video_hit)
            self.assertEqual(voice.read_bytes(), selected)
            self.assertEqual(list(map(version, proxies)), video)
            audio = version(voice)
            proxies[1].write_bytes(b"truncated")
            self.assertEqual(prepare(2), {"prepare_video": False, "prepare_audio": True})
            self.assertEqual(version(voice), audio)
            self.assertEqual(prepare(2), dict(video_hit, prepare_audio=True))
