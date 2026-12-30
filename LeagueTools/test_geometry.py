"""Labelled synthetic frames for the standard and moved HUD regions."""

import shutil
import subprocess
import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np
from audit import calibration_tile
from hud import measure
from hud_geometry import STANDARD, Rect
from timeline import exact_slots


class FrameCapture:
    def __init__(self, frame):
        self.frame = frame

    def set(self, prop, value):
        pass

    def read(self):
        frame, self.frame = self.frame, None
        return frame is not None, frame

    def release(self):
        pass


def labelled_source():
    """Encode both source axes so an off-by-one would change the crop."""
    y, x = np.indices((1080, 1920), dtype=np.int32)
    return np.stack((x % 251, y % 253, (x + y) % 255), axis=-1).astype(np.uint8)


class GeometryTest(unittest.TestCase):
    def test_default_coordinates_and_transforms(self):
        profile = STANDARD
        self.assertEqual(profile.proxy_size, (640, 444))
        self.assertEqual(profile.inventory_proxy, Rect(441, 235, 136, 65))
        self.assertEqual(profile.inventory, Rect(1081, 983, 136, 65))
        for region in (
            profile.kda,
            profile.health,
            profile.inventory_proxy,
            profile.banner,
        ):
            self.assertEqual(profile.to_proxy(profile.to_source(region)), region)
        source = labelled_source()
        proxy = np.vstack([r.crop(source) for r in profile.stack])
        for region in (
            profile.kda,
            profile.health,
            profile.banner,
            profile.inventory_proxy,
        ):
            observed = region.crop(proxy)
            expected = profile.to_source(region).crop(source)
            self.assertTrue(np.array_equal(observed, expected))
            self.assertTrue(np.array_equal(observed[0, 0], expected[0, 0]))
            self.assertTrue(np.array_equal(observed[-1, -1], expected[-1, -1]))

    def test_moved_inventory_shared_by_both_readers_and_calibration(self):
        frame = labelled_source()
        proxy = np.vstack([r.crop(frame) for r in STANDARD.stack])
        for profile in (STANDARD, replace(STANDARD, inventory=Rect(700, 900, 136, 65))):
            with self.subTest(inventory=profile.inventory):
                expected = profile.inventory.crop(frame)
                with patch("hud.cv2.VideoCapture", return_value=FrameCapture(proxy)):
                    _, _, _, samples = measure("fixture", 100, profile=profile)
                observed = exact_slots(FrameCapture(frame), 0, profile=profile)
                self.assertTrue(np.array_equal(samples[0], expected))
                self.assertTrue(np.array_equal(observed, expected))
                if profile != STANDARD:
                    self.assertFalse(
                        np.array_equal(observed, STANDARD.inventory.crop(frame))
                    )
                tile = calibration_tile(proxy, profile)
                region = profile.calibration_inventory
                self.assertEqual(tile[region.y, region.x].tolist(), [255, 255, 0])
                self.assertEqual(
                    tile[region.bottom - 1, region.right - 1].tolist(), [255, 255, 0]
                )
                self.assertTrue(
                    np.array_equal(tile[region.y + 1, region.x + 1], expected[1, 1])
                )

    def test_invalid_boundaries(self):
        frame = np.zeros((4, 4), dtype=np.uint8)
        self.assertEqual(Rect(3, 3, 1, 1).crop(frame).shape, (1, 1))
        with self.assertRaises(ValueError):
            Rect(3, 3, 2, 1).crop(frame)
        for rectangle in ((-1, 0, 1, 1), (0, 0, 0, 1), (0, 0, 1, 0)):
            with self.assertRaises(ValueError):
                Rect(*rectangle)
        with self.assertRaises(ValueError):
            STANDARD.to_source(Rect(0, 31, 20, 2))
        with self.assertRaises(ValueError):
            STANDARD.to_proxy(Rect(0, 0, 1, 1))
        for changes in (
            {"inventory": Rect(1145, 983, 136, 65)},
            {"kda": Rect(638, 5, 3, 3)},
            {"clock": Rect(550, 30, 30, 5)},
            {"item_slots": (Rect(135, 0, 2, 2),)},
            {"trinket": Rect(0, 64, 26, 26)},
            {"sample_rate": 3},
            {"source_size": (1920, 1079)},
            {"stack": (Rect(1279, 0, 640, 32), *STANDARD.stack[1:])},
            {"stack": (STANDARD.stack[0], STANDARD.stack[1], Rect(640, 800, 640, 112))},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(STANDARD, **changes)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_ffmpeg_default_stack_matches_labelled_crops(self):
        self.assertEqual(
            STANDARD.filter,
            "[0:v]fps=2,scale=1920:1080,split=3[a][b][c];"
            "[a]crop=640:32:1280:0[x];[b]crop=640:300:640:780[y];"
            "[c]crop=640:112:640:50[z];[x][y][z]vstack=3",
        )
        frame = labelled_source()[:, :, 2].copy()
        result = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pixel_format",
                "gray",
                "-video_size",
                "1920x1080",
                "-framerate",
                "2",
                "-i",
                "pipe:0",
                "-filter_complex",
                STANDARD.filter,
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "gray",
                "pipe:1",
            ],
            input=frame.tobytes(),
            stdout=subprocess.PIPE,
            check=True,
        )
        expected = np.vstack([r.crop(frame) for r in STANDARD.stack])
        self.assertEqual(result.stdout, expected.tobytes())
