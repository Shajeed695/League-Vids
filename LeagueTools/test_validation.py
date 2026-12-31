import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from validation import check_audio, check_settings, check_video, preflight, speech_track


def streams(tracks=4):
    return [
        dict(
            codec_type="video",
            width=1920,
            height=1080,
            r_frame_rate="60/1",
            avg_frame_rate="60/1",
            duration="10.000000",
            start_time="0.000000",
        ),
        *[
            dict(codec_type="audio", duration="9.990000", start_time="0.000000")
            for _ in range(tracks)
        ],
    ]


class Validation(unittest.TestCase):
    def test_documented_settings_and_late_start(self):
        cfg = dict(
            game_zero=-300,
            wave_meet=-240,
            start=0,
            end=9.5,
            target=1200,
            reaction_end=None,
            cue_ranges=[[2, 3]],
            keep=[[1, 2]],
            skip=[[3, 4]],
            wave_ends=[5],
            vocabulary=["Ambessa"],
            verified_stems=True,
            flash_slot=None,
            speech_track=2,
            shop_db=-3,
            mix=dict(mic_db=3, game_db=-2, mute=[[5, 7]], bridges=[[1, 2, 8]]),
        )
        check_settings(cfg, 10, streams())
        check_audio(cfg, streams(), 10, 0)
        self.assertEqual(speech_track({}, streams(1)), 1)
        self.assertEqual(speech_track({}, streams(4)), 2)

    def test_invalid_types_times_and_mix(self):
        for cfg in (
            [],
            {"gameplay": "false"},
            {"start": True},
            {"start": float("nan")},
            {"target": 0},
            {"start": 3, "end": 2},
            {"cue_ranges": [[1, 11]]},
            {"keep": [[2, 1]]},
            {"skip": [1, 2]},
            {"vocabulary": [2]},
            {"wave_ends": [9], "end": 8},
            {"speech_track": 5},
            {"speech_track": True},
            {"mix": []},
            {"mix": {"mic_db": 19}},
            {"shop_db": float("inf")},
            {"mix": {"bridges": [[1, 3, 2], [2, 4, 4]]}},
            {"mix": {"bridges": [[2, 4, 9]]}},
            {"mix": {"mute": [[-1, 1]]}},
            {"encoder": "unknown"},
            {"patch": "../other"},
            {"flash_slot": "Q"},
        ):
            with self.subTest(cfg=cfg), self.assertRaises(ValueError):
                check_settings(cfg, 10, streams())
        with self.assertRaisesRegex(ValueError, "track 3"):
            check_settings({"mix": {"game_db": 1}}, 10, streams(2))

    def test_unknown_setting_and_complete_audio_warning(self):
        output = io.StringIO()
        media = streams()
        media[1]["duration"] = "11"
        media[3]["duration"] = "2"  # Unused by the default render.
        with redirect_stderr(output):
            check_settings({"new_setting": 42}, 10, media)
            check_audio({}, media, 10, 0)
        self.assertIn("new_setting", output.getvalue())
        self.assertIn("longer than video", output.getvalue())

    def test_required_audio_coverage(self):
        for change in ({"duration": "3"}, {"start_time": "1"}, {"duration": "N/A"}):
            media = streams()
            media[2].update(change)
            with (
                self.subTest(change=change),
                self.assertRaisesRegex(ValueError, "audio track 2"),
            ):
                check_audio({}, media, 10, 0)
        media = streams()
        media[3]["duration"] = "3"
        with self.assertRaisesRegex(ValueError, "audio track 3"):
            check_audio({"mix": {"game_db": 2}}, media, 10, 0)

    def test_video_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "source.mp4"
            with self.assertRaisesRegex(ValueError, "not a file"):
                check_video(src, streams())
            src.write_bytes(b"source")
            self.assertEqual(check_video(src, streams()), (10, 0))
            for change in (
                {"height": 720},
                {"r_frame_rate": "30/1"},
                {"avg_frame_rate": "30/1"},
                {"duration": "0"},
            ):
                media = streams()
                media[0].update(change)
                with self.subTest(change=change), self.assertRaises(ValueError):
                    check_video(src, media)

    def test_preflight_keeps_settings_and_decisions_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "edit"
            out.mkdir()
            src = root / "source.mp4"
            src.write_bytes(b"source")
            settings = out / "settings.json"
            settings.write_text(json.dumps({"second_pass": False}))
            original = settings.read_bytes()
            with self.assertRaisesRegex(ValueError, "model file"):
                preflight(src, out, streams(), root)
            self.assertFalse((out / "decisions.json").exists())
            choice = {"action": "keep", "start": 1, "end": 3, "reason": "speech"}
            decisions_path = out / "decisions.json"
            decisions_path.write_text(json.dumps([choice]))
            choice_bytes = decisions_path.read_bytes()
            with (
                patch("validation.check_models"),
                patch("validation.load_catalog") as catalog,
            ):
                catalog.return_value = {
                    "1001": {"icon": type("Icon", (), {"size": 1})()}
                }
                duration, cfg, choices, items = preflight(src, out, streams(), root)
                self.assertEqual(duration, 10)
                self.assertEqual(cfg["keep"], [[1, 3]])
                self.assertEqual(choices, [choice])
                self.assertIn("1001", items)
                catalog.assert_called_once()
            self.assertEqual(settings.read_bytes(), original)
            self.assertEqual(decisions_path.read_bytes(), choice_bytes)


if __name__ == "__main__":
    unittest.main()
