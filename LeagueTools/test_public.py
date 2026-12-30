"""Independent synthetic cuts in source seconds. No local media or detector caches."""

import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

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
        expected = {
            "1": {
                "continuous": 12,
                "opening": 1,
                "internal straight cuts": 2,
                "check omitted or muted": 10,
            },
            "2": {
                "continuous": 23,
                "opening": 1,
                "internal straight cuts": 5,
                "check omitted or muted": 19,
                "hidden purchase": 1,
            },
        }
        for match, count in [("1", 8), ("2", 14)]:
            rows = reports(match, plan(match))
            self.assertEqual([r for r in rows if r["status"] == "review"], [])
            self.assertEqual(
                Counter(r["check"] for r in rows if r["status"] == "covered"),
                expected[match],
            )
            covered = {r["clip"] for r in rows if r["status"] == "covered"}
            manual = {r["clip"] for r in rows if r["status"] == "manual"}
            self.assertEqual(len(covered), count)
            self.assertEqual(covered, manual)
            self.assertEqual(sum(r["status"] == "manual" for r in rows), count)
            cases = read(Path(__file__).with_name("expectations.json"))[match]
            kinds = {
                "keep": "continuous",
                "omit": "check omitted or muted",
                "plain": "internal straight cuts",
            }
            for clip, case in cases.items():
                for key, kind in kinds.items():
                    expected_ranges = [
                        list(map(lambda t: round(t * 60), span))
                        for span in case.get(key, [])
                    ]
                    actual = [
                        r["source_frames"]
                        for r in rows
                        if r["clip"] == clip and r["check"] == kind
                    ]
                    self.assertEqual(actual, expected_ranges, (clip, kind))

    def test_bad_cuts(self):
        for index, change, clip, check in [
            (6, {"frames": [521 * 60, 522 * 60]}, "06-tower-wave", "continuous"),
            (10, {"frames": [649 * 60, 39929]}, "08-reaction", "continuous"),
            (3, {"item": None}, "03-shop", "hidden purchase"),
            (3, {"item": {"id": "wrong"}}, "03-shop", "hidden purchase"),
            (3, {"frames": [15722, 15900]}, "03-shop", "hidden purchase"),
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
        clips = [dict(file="visible.mp4", start_frame=0, frames=600)]
        cases = {"2": {"visible": {"no_popup": [2, 4]}}}
        shots = [dict(frames=[0, 180]), dict(frames=[240, 600])]
        with patch("regression.read", return_value=cases):
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["covered"]
            )
            shots[1]["item"] = {"id": "3047"}
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["review"]
            )
            shots[0]["frames"] = [0, 240]
            shots[1]["frames"] = [360, 600]
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["review"]
            )
            shots[0]["frames"] = [0, 120]
            shots[1].pop("item")
            rows = list(compare(2, clips, shots))
            self.assertEqual([r["status"] for r in rows], ["review"])
            self.assertIn("No retained footage", rows[0]["reason"])

    def test_hidden_purchase_tolerance_and_duplicates(self):
        clips = [dict(file="hidden.mp4", start_frame=0, frames=600)]
        cases = {"2": {"hidden": {"popup": [2.006, 3.994, "1037"]}}}
        with patch("regression.read", return_value=cases):
            for outgoing, incoming, item, expected in [
                (119, 241, "1037", "covered"),
                (121, 239, "1037", "covered"),
                (118, 240, "1037", "review"),
                (120, 242, "1037", "review"),
                (120, 240, None, "review"),
                (120, 240, "wrong", "review"),
            ]:
                shots = [
                    dict(frames=[0, outgoing]),
                    dict(frames=[incoming, 480], item={"id": item} if item else None),
                ]
                with self.subTest(outgoing=outgoing, incoming=incoming, item=item):
                    rows = list(compare(2, clips, shots, final=True))
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(rows[0]["status"], expected)
                    self.assertEqual(rows[0]["source_frames"], [120, 240])
                    self.assertEqual(
                        rows[0]["observed_item"],
                        item
                        if 119 <= outgoing <= 121 and 239 <= incoming <= 241
                        else None,
                    )
            shots = [
                dict(frames=[0, 120]),
                dict(frames=[240, 480], item={"id": "1037"}),
                dict(frames=[500, 550], item={"id": "1037"}),
            ]
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["review"]
            )
            shots[2]["frames"] = [600, 660]
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["covered"]
            )
            cases["2"]["hidden"]["popup"] = [2, 121 / 60, "1037"]
            shots = [
                dict(frames=[0, 120]),
                dict(frames=[120, 480], item={"id": "1037"}),
            ]
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["review"]
            )
            cases["2"]["hidden"]["popup"] = [2, 4, ""]
            with self.assertRaisesRegex(ValueError, "nonempty item ID"):
                list(compare(2, clips, shots))

    def test_rounded_opening_and_plain_join(self):
        clips = [dict(file="clip.mp4", start_frame=0, frames=600)]
        cases = {"2": {"clip": {"entry": [1.006, 1.994], "plain": [[2.006, 4.006]]}}}
        with patch("regression.read", return_value=cases):
            for opening in (60, 120):
                shots = [dict(frames=[opening, 180]), dict(frames=[200, 360])]
                self.assertEqual(
                    [r["status"] for r in compare(2, clips, shots)],
                    ["covered", "covered"],
                )
            shots = [
                dict(frames=[60, 120]),
                dict(frames=[180, 360], transition="focus"),
            ]
            self.assertEqual(
                [r["status"] for r in compare(2, clips, shots)], ["covered", "review"]
            )

    def test_invalid_regression_inputs(self):
        clips = [dict(file="clip.mp4", start_frame=0, frames=600)]
        cases = {"2": {"clip": {"keep": [[1, 2]]}}}
        with patch("regression.read", return_value=cases):
            valid = [dict(frames=[0, 200])]
            for shots in (
                [],
                [{}],
                [dict(frames=[1, 1])],
                [dict(frames=[0, 1.5])],
                [dict(frames=[-1, 10])],
                valid + [dict(frames=[199, 300])],
                valid + [dict(frames=[1, 2])],
            ):
                with self.subTest(shots=shots), self.assertRaises(ValueError):
                    list(compare(2, clips, shots))
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                list(compare(2, clips * 2, valid))
            cases["2"]["clip"]["unexpected"] = []
            with self.assertRaisesRegex(ValueError, "Unknown expectation"):
                list(compare(2, clips, valid))
