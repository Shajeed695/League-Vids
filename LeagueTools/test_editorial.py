import subprocess as sp
import tempfile
import unittest
from pathlib import Path

import numpy as np
from commentary import group
from pipeline import read
from render import export, ff
from review import classify
from timeline import join_preview


class Editorial(unittest.TestCase):
    def test_risk(self):
        flags, _ = classify(
            5,
            9,
            {"transition": "focus"},
            [(7, "kill", "1/0/0")],
            [dict(start=4, end=6)],
            [(3, 7)],
        )
        self.assertTrue(any("kill" in s for s in flags))
        self.assertIn("Cut through word", flags)
        self.assertIn("Transition without confirmed reset", flags)
        self.assertFalse(classify(5, 9, {}, [], [], [])[0])
        self.assertEqual(
            group(
                [dict(start=1, end=2, text=" Hi"), dict(start=2, end=3, text=" there.")]
            ),
            [[1, 3, "Hi there."]],
        )

    def test_missing_mic(self):
        import wave

        from pipeline import write
        from quality import mic_checks

        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            write(out / "speech_track.json", 2)
            write(out / "words.json", [dict(start=0.2)])
            samples = np.random.default_rng(42).integers(
                -500, 500, 16000, dtype=np.int16
            )
            with wave.open(str(out / "voice.wav"), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
                w.writeframes(samples.tobytes())
            shots = [dict(frames=[0, 60])]
            self.assertFalse(mic_checks(out, shots, samples, None)[1])
            self.assertIn(
                "Check mic", mic_checks(out, shots, np.zeros(16000), None)[1][0]
            )

    def test_bridge_offset(self):
        from mix import mix_filters

        filters, delta, window = mix_filters({"bridges": [[5, 7, 2]]}, 3, 300, 480)
        self.assertEqual((delta, window), (-3, 6))
        self.assertIn("atrim=start_sample=144000", filters)
        self.assertNotIn("[0:a:0]", filters)
        with self.assertRaises(ValueError):
            mix_filters({"mic_db": 2}, 1, 0, 60)
        with self.assertRaises(ValueError):
            mix_filters({"bridges": [[1, 3, 2], [2, 4, 5]]}, 3, 0, 300)

    def test_reel(self):
        shots = [dict(frames=[0, 600], item=1), dict(frames=[800, 1200], item=2)]
        a, b = join_preview(shots, [1])
        self.assertEqual(a, dict(frames=[420, 600], item=None))
        self.assertEqual(b, dict(frames=[800, 980], item=2))
        self.assertEqual(shots[0]["frames"], [0, 600])
        with self.assertRaises(ValueError):
            join_preview(shots, [0])

    def test_separate_tracks_and_qc(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            src = out / "stems.mp4"
            # Test tones distinguish the stem mix from the combined track.
            args = ["-f", "lavfi", "-i", "color=black:s=640x360:r=60:d=3"]
            for freq in (300, 500, 700):
                args += ["-f", "lavfi", "-i", f"sine=f={freq}:sample_rate=48000:d=3"]
            ff(
                *args,
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-map",
                "2:a",
                "-map",
                "3:a",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                src,
            )
            shots = [dict(frames=[0, 180], item=None)]
            path = export(
                src,
                out,
                shots,
                {},
                None,
                "libx264",
                mix_config={"mute": [[1, 2]], "bridges": [[2, 2.5, 0.25]]},
            )
            raw = sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(path),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-f",
                    "f32le",
                    "-",
                ]
            )
            mono = np.frombuffer(raw, "<f4")
            for i in range(3):
                spec = abs(np.fft.rfft(mono[12000 + 48000 * i : 36000 + 48000 * i]))
                self.assertGreater(spec[350], 100)
                self.assertLess(spec[150], 10)
                self.assertEqual(spec[250] > 100, i != 1)
            qc = read(out / "QC-final.json")
            self.assertTrue(any("black_start" in w for w in qc["warnings"]))
            self.assertEqual(qc["frames"], 180)
