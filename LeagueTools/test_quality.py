import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np
from quality import inspect


class Quality(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.video = self.out / "test.mp4"
        self.streams = (
            {
                "codec_name": "h264",
                "width": 640,
                "height": 360,
                "nb_frames": "180",
                "duration": "3",
                "r_frame_rate": "60/1",
            },
            {
                "codec_name": "aac",
                "sample_rate": "48000",
                "channels": 2,
                "duration": "3",
            },
        )
        self.shots = [{"frames": [600, 780], "item": None}]
        self.audio = np.zeros(48000, dtype="<f4")
        self.logs = (
            b"[blackdetect] black_start:0 black_end:3 black_duration:3\n"
            b"[freezedetect] freeze_start:0\n"
            b"[silencedetect] silence_start:0\n"
            b"[silencedetect] silence_end:3 | silence_duration:3\n"
            b"[astats] Peak level dB: -inf\n"
        )

    def inspect(
        self,
        *,
        out=True,
        shots=True,
        catalog=None,
        sound=None,
        mix=None,
        source_tracks=None,
    ):
        with patch("quality.sp.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = self.audio.tobytes()
            run.return_value.stderr = self.logs
            report = inspect(
                self.video,
                self.out if out else None,
                "final",
                self.shots if shots else None,
                catalog,
                sound,
                mix,
                self.streams,
                source_tracks=source_tracks,
            )
        return report, {c["name"]: c for c in report["checks"]}

    def test_silence_and_missing_isolated_evidence(self):
        report, checks = self.inspect(source_tracks=3)
        self.assertEqual("warning", checks["Black frames"]["status"])
        self.assertEqual("warning", checks["Frozen frames"]["status"])
        self.assertEqual("warning", checks["Silence"]["status"])
        evidence = checks["Silence"]["measurements"][0]
        self.assertEqual(
            (0, 3, 10),
            (
                evidence["edit_seconds"],
                evidence["end_edit_seconds"],
                evidence["source_seconds"],
            ),
        )
        self.assertEqual("warning", checks["Audible output"]["status"])
        self.assertEqual("unverified", checks["Isolated microphone"]["status"])
        self.assertEqual("unverified", checks["Pre-encode audio alignment"]["status"])
        self.assertEqual("not applicable", checks["Shop cues"]["status"])
        json.dumps(report, allow_nan=False)
        self.assertEqual([], list(self.out.iterdir()))

    def test_single_track_vs_unknown_timeline(self):
        _, checks = self.inspect(source_tracks=1)
        self.assertEqual("not applicable", checks["Isolated microphone"]["status"])
        _, checks = self.inspect(out=False, shots=False)
        for name in ["Isolated microphone", "Shop cues", "Purchase icons"]:
            self.assertEqual("unverified", checks[name]["status"])

    def test_expected_purchase_without_references(self):
        self.shots[0]["item"] = {"id": "1001"}
        _, checks = self.inspect()
        for name in ["Purchase icons", "Shop cues"]:
            self.assertEqual("unverified", checks[name]["status"])
            self.assertEqual(1, checks[name]["expected"])
            self.assertEqual(0, checks[name]["usable"])

    def test_alignment_with_and_without_usable_reference(self):
        samples = np.random.default_rng(42).integers(
            -10000, 10000, 48000, dtype=np.int16
        )
        self.audio = samples.astype("<f4") / 32768
        self.logs = b"[astats] Peak level dB: -10.0\n"
        mix = self.out / "mix.wav"
        with wave.open(str(mix), "wb") as wav:
            wav.setparams((2, 2, 48000, 0, "NONE", "NONE"))
            wav.writeframes(np.repeat(samples, 6).astype("<i2").tobytes())
        _, checks = self.inspect(mix=mix)
        self.assertEqual("passed", checks["Pre-encode audio alignment"]["status"])
        self.assertEqual(1, checks["Pre-encode audio alignment"]["usable"])
        self.audio[:] = 0
        _, checks = self.inspect(mix=mix)
        self.assertEqual("unverified", checks["Pre-encode audio alignment"]["status"])
        self.assertEqual(0, checks["Pre-encode audio alignment"]["usable"])

    def test_fatal_decode_and_codec(self):
        with patch("quality.sp.run") as run:
            run.return_value.returncode = 1
            run.return_value.stderr = b"corrupt media"
            with self.assertRaisesRegex(RuntimeError, "QC decode failed"):
                inspect(self.video, None, "final", None, None, None, None, self.streams)
        self.streams[1]["codec_name"] = "mp3"
        with self.assertRaisesRegex(RuntimeError, "Unexpected export codecs"):
            inspect(self.video, None, "final", None, None, None, None, self.streams)
        self.assertEqual([], list(self.out.iterdir()))


if __name__ == "__main__":
    unittest.main()
