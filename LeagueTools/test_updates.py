"""Editorial regression cases added after Match #2."""

import unittest

from audit import audit, calibration
from farm import farm_review
from items import choose
from planner import detect, plan, reset_skip

from regression import compare


class Planning(unittest.TestCase):
    def test_invade(self):
        events = [(20, "death", ""), (40, "respawn", ""), (230, "recall", "")]
        cuts, _ = plan(
            {"target": 1, "wave_meet": 65},
            events,
            [(232, 247, "Reaction")],
            [[0] * 4] * 900,
            0,
            450,
        )
        self.assertLessEqual(cuts[0][0], 13)
        self.assertGreaterEqual(cuts[0][1], 247)
        self.assertIsNone(reset_skip(22, 30, events))
        self.assertEqual(reset_skip(30, 45, events), "death")
        cuts, _ = plan(
            {"target": 1, "wave_meet": 65},
            events[:2] + [(70, "death", "")],
            [],
            [[0] * 4] * 900,
            0,
            450,
        )
        self.assertGreaterEqual(cuts[0][1], 185)

    def test_announcements(self):
        banners = [
            [250, "Dragon Soul"],
            [300, "Elder Dragon slain"],
            [350, "Baron Nashor spawned"],
            [400, "Void Grubs slain"],
        ]
        events = detect([[1, 0, True]] * 1000, dict(scores=[], banners=banners), 0)
        self.assertEqual([k for _, k, _ in events], ["soul", "elder", "voidgrub"])
        cuts, _ = plan(
            {"target": 1, "cue_ranges": [[210, 218]]},
            [(65, "recall", "")] + events,
            [],
            [[0] * 4] * 1000,
            0,
            500,
        )
        for t, b in [(210, 218), (250, 256), (300, 306), (400, 404)]:
            self.assertTrue(any(a <= t and y >= b for a, y in cuts))


class Fallback(unittest.TestCase):
    def test_priority(self):
        cat = {
            k: dict(name=k, price=p, parts=[], legendary=False)
            for k, p in [
                ("3340", 0),
                ("3364", 0),
                ("2055", 75),
                ("2003", 50),
                ("2031", 150),
                ("boot", 100),
            ]
        }
        ids = ["3340"] * 10 + ["3364"] * 10

        def select(before, after, swap=True, edges=("3340", "3364")):
            return choose(
                [before] * 10 + [after] * 10,
                5,
                6,
                cat,
                [before, after],
                ids if swap else None,
                edges,
            )

        self.assertEqual(select([], ["2003", "boot"])["id"], "boot")
        self.assertEqual(select([], ["2003"])["id"], "3364")
        self.assertEqual(select([], ["2003", "2055"], False)["id"], "2003")
        self.assertIsNone(select([], ["2055"], False))
        self.assertIsNone(select(["2031"], ["2031"], False))
        self.assertIsNone(select([], [], True, ("3364", "3364")))
        self.assertIsNone(select([], [], True, (None, "3364")))


class Audit(unittest.TestCase):
    def test_manual_and_protected(self):
        shots = [dict(frames=[0, 600]), dict(frames=[1200, 1800], transition="focus")]
        events = [(9, "baron", ""), (10.5, "cs", ""), (15, "kill", "")]
        report = audit(
            shots,
            events,
            [(19, 21, "Hold on.")],
            [[0] * 4] * 60,
            2,
            {},
            0,
            [[]] * 60,
            {},
            None,
        )
        kinds = {r["kind"] for r in report["issues"]}
        self.assertTrue(
            {
                "cue baron",
                "cut near cs",
                "missing kill",
                "speech",
                "transition",
                "silent stretch",
            }
            <= kinds
        )
        self.assertEqual(
            next(r["edit"] for r in report["issues"] if r["kind"] == "missing kill"), 10
        )

    def test_profile(self):
        streams = [dict(codec_type="video"), dict(codec_type="audio")]
        profile = calibration(
            streams,
            {},
            [[1, 0, True]],
            [[]],
            [None],
            [(15, "summoner", "F ready then 300s countdown, priority 80")],
            [[0] * 4],
            1,
            "test",
        )
        self.assertTrue(any("Flash on F" in m for m in profile["checks"]))
        self.assertTrue(any("inventory" in m for m in profile["checks"]))


class Farm(unittest.TestCase):
    def test_hold_pressure(self):
        events = [(80, "recall", ""), (220, "cs", ""), (223, "cs", ""), (225, "cs", "")]

        def detail(extra):
            return next(farm_review(events + extra, [], {}, 0))[2]

        self.assertIn("first attack", detail([]))
        self.assertIn("continuous", detail([(221, "R", "")]))
        self.assertIn("continuous", detail([(222, "enemy", "")]))
        self.assertIn("rapid", next(farm_review(events[:-1], [], {}, 0))[2])


class Timelines(unittest.TestCase):
    def test_followups_only_in_final(self):
        from unittest.mock import patch

        clips = [dict(file="death.mp4", start_frame=60000, frames=3600)]
        cases = {"2": {"death": {"omit": [[1051.66, 1053.68]]}}}
        with patch("regression.read", return_value=cases):
            shots = [dict(frames=[60000, 63600])]
            self.assertEqual(list(compare(2, clips, shots)), [])
            self.assertEqual(next(compare(2, clips, shots, True))["status"], "review")
            shots[0]["frames"][1] = round(1051.66 * 60)
            self.assertEqual(next(compare(2, clips, shots, True))["status"], "covered")
