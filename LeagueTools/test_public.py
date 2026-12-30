"""Independent synthetic cuts in source seconds. No local media or detector caches."""

import unittest
from pathlib import Path

from check_public import PUBLIC
from pipeline import read
from regression import compare

# Each row is one continuous shot. The Pickaxe return is for testing only.
CUTS = {
    "1": [
        (220, 228),
        (315.266667, 345.016667),
        (347.683333, 379.283333),
        (628.733333, 641.733333),
        (747.666667, 776.42),
        (864.85, 872.85),
        (878.16, 880.04),
        (923.816667, 941.183333),
        (1339.65, 1378.65),
        (1394.05, 1396.95),
        (1400.65, 1410.36),
    ],
    "2": [
        (7.5, 18),
        (86, 110),
        (238, 241.1),
        (262, 265),
        (395, 405),
        (443, 474),
        (521, 524),
        (526, 527.3),
        (528, 529.5),
        (599, 616),
        (649, 665.5),
        (717.5, 723.35),
        (723.6, 724.7),
        (725.3, 726.4),
        (726.8, 728.1),
        (729.3, 732.2),
        (736, 737.5),
        (740, 744.3),
        (745.85, 751),
        (932, 945.7),
        (966, 976),
        (979.8, 984.4),
        (1035, 1051.7),
        (1374.5, 1402),
    ],
}


def plan(match):
    shots = [dict(frames=[round(a * 60), round(b * 60)]) for a, b in CUTS[match]]
    if match == "2":
        shots[3]["item"] = {"id": "1037"}
    return shots


def reports(match, shots):
    cases = read(Path(__file__).with_name("expectations.json"))[match]
    # Broad artificial envelopes exercise the public rules independently of clips.json.
    clips = [dict(file=name + ".mp4", start_frame=0, frames=90000) for name in cases]
    return list(compare(match, clips, shots, final=True))


class PublicRegression(unittest.TestCase):
    def test_confirmed_and_replay(self):
        for match, count in [("1", 8), ("2", 14)]:
            rows = reports(match, plan(match))
            self.assertEqual([r for r in rows if r["status"] == "review"], [])
            covered = {r["clip"] for r in rows if r["status"] == "covered"}
            manual = {r["clip"] for r in rows if r["status"] == "manual"}
            self.assertEqual(len(covered), count)
            self.assertEqual(covered, manual)
            if match == "2":
                self.assertIn("hidden purchase", [r["check"] for r in rows])

    def test_bad_cuts(self):
        for index, change, clip, check in [
            (6, {"frames": [521 * 60, 522 * 60]}, "06-tower-wave", "continuous"),
            (10, {"frames": [649 * 60, 39929]}, "08-reaction", "continuous"),
            (3, {"item": None}, "03-shop", "hidden purchase"),
            (7, {"transition": "focus"}, "06-tower-wave", "internal straight cuts"),
            (
                23,
                {"frames": [82470, 84181]},
                "13-visible-shop",
                "check omitted or muted",
            ),
        ]:
            with self.subTest(clip=clip, check=check):
                shots = plan("2")
                shots[index].update(change)
                self.assertIn(
                    (clip, check),
                    [
                        (r["clip"], r["check"])
                        for r in reports("2", shots)
                        if r["status"] == "review"
                    ],
                )

    def test_private_paths(self):
        for path in [
            "Regression/Match #1/README.md",
            "Edits/decisions.json",
            "LeagueTools/speech.json",
            "hud.png",
            "battlefield.npy",
            "game.mp4",
            "mic.wav",
            "Models/cache.bin",
            "transcript.txt",
            "Review.md",
        ]:
            self.assertIsNone(PUBLIC.fullmatch(path))

    def test_duplicate_visible_icon(self):
        from unittest.mock import patch

        clips = [dict(file="visible.mp4", start_frame=0, frames=600)]
        cases = {"2": {"visible": {"no_popup": [2, 4]}}}
        shots = [dict(frames=[0, 180]), dict(frames=[240, 600])]
        with patch("regression.read", return_value=cases):
            self.assertEqual(list(compare(2, clips, shots)), [])
            shots[1]["item"] = {"id": "3047"}
            self.assertEqual(next(compare(2, clips, shots))["status"], "review")
