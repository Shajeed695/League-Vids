import unittest

from gameplay import BANK, CENTRES, casts, purchase_check
from pacing import suggestions
from planner import detect, plan


class Gameplay(unittest.TestCase):
    def test_unambiguous_templates(self):
        for name, templates in BANK.items():
            for digit, bits in templates:
                self.assertFalse(
                    any(
                        other != digit and (bits ^ ref).bit_count() < 2
                        for other, ref in templates
                    ),
                    (name, digit),
                )

    def test_slow_score_update(self):
        samples = [[1, 0, True]] * 20 + [[0, 0, True]] * 20 + [[1, 0, True]] * 20
        events = detect(samples, {"scores": [(17, [], "0/1/0")], "banners": []}, 0)
        self.assertEqual([t for t, k, _ in events if k == "death"], [10])

    def test_stable_cast(self):
        rows = [dict.fromkeys(CENTRES, (None, True)) for _ in range(12)]
        for i, n in enumerate([90, 90, 89, 89, 88, 88, 87, 87], 4):
            rows[i]["R"] = (n, False)
        rows[4]["F"] = (250, False)
        samples = [[1, 0, True]] * 12
        events = casts(rows, samples, {})
        self.assertEqual([(t, k) for t, k, _ in events], [(2, "R")])
        self.assertIn("95", events[0][2])
        self.assertEqual(casts(rows, samples, {"routine_r": True})[0][1], "routine_R")
        self.assertFalse(casts(rows, [[0, 0, True]] * 12, {}))

    def test_purchase(self):
        rows = [{"gold": 1500}] * 6 + [{"gold": 300}] * 6
        self.assertIn("consistent", purchase_check(rows, 1, 5, 1200))
        self.assertIn("review", purchase_check(rows, 1, 5, 462))
        self.assertIn("unknown", purchase_check(rows, 0, 5, 462))

    def test_protection(self):
        events = [
            (80, "recall", ""),
            (240, "R", ""),
            (255, "trade", ""),
            (340, "flash", ""),
            (410, "feed", ""),
        ]
        cuts, required = plan({"target": 1}, events, [], [[0] * 4] * 1000, 0, 500)
        for spans in (cuts, required):
            self.assertTrue(any(a <= 232 and b >= 260 for a, b in spans))
            self.assertTrue(any(a <= 330 and b >= 348 for a, b in spans))
            self.assertFalse(any(a <= 410 <= b for a, b in spans))

    def test_delayed_remark_and_exact_edge(self):
        events = [
            (80, "recall", ""),
            (240, "kill", ""),
            (350, "kill", ""),
            (360, "level", ""),
        ]
        cuts, _ = plan(
            {"target": 1},
            events,
            [(249, 252, "That was my kill.")],
            [[0] * 4] * 1000,
            0,
            500,
        )
        self.assertTrue(any(a <= 248 and b >= 253 for a, b in cuts))
        self.assertTrue(any(a <= 350 and b >= 361.5 for a, b in cuts))

    def test_audio_tail_and_skip(self):
        events = [
            (80, "recall", ""),
            (240, "R", ""),
            (246, "cs", ""),
            (247, "level", ""),
        ]
        cfg = {"target": 1}
        cuts, _ = plan(cfg, events, [], [[0] * 4] * 1000, 0, 500)
        self.assertTrue(any(a < 240 and b >= 248.5 for a, b in cuts))
        cuts, _ = plan(
            dict(cfg, skip=[[246, 249]]), events, [], [[0] * 4] * 1000, 0, 500
        )
        self.assertFalse(any(a < 247 < b for a, b in cuts))


class Pacing(unittest.TestCase):
    def prompts(self, events=(), speech=(), track=2, verified=True):
        return suggestions(
            [{"frames": [0, 1200]}, {"frames": [1800, 3000]}],
            events,
            speech,
            [[15, 0, 0, 0]] * 100,
            [[1, 0, True]] * 100,
            [[0, 10]],
            track,
            verified,
        )

    def test_death(self):
        events = [(10, "death", ""), (30, "respawn", "")]
        speech = [
            (10, 11, "What?"),
            (12, 13, "Really!"),
            (17, 18, "That damage is absurd."),
            (19, 20, "Another thought"),
        ]
        p = self.prompts(events, speech)
        self.assertEqual(
            [x["kind"] for x in p if x["start"] < 20],
            ["exclamation", "exclamation", "death pause", "reaction"],
        )
        p = self.prompts(events + [(16, "feed", "")], speech)
        self.assertIn("ongoing fight", [x["kind"] for x in p])
        self.assertFalse(any(x["kind"] == "death pause" for x in p))

    def test_travel(self):
        p = self.prompts([(15, "trade", "")])
        self.assertEqual([(r["start"], r["end"]) for r in p], [(31, 49)])
        self.assertFalse(self.prompts(track=1))

    def test_mic(self):
        speech = [(19, 22, "Keep my thought.")]
        p = self.prompts(speech=speech)
        self.assertIn([30, 32, 20], [r.get("bridges") for r in p])
        for rows in (
            self.prompts(speech=speech, verified=False),
            self.prompts(speech=speech + [(30, 31, "Hello")]),
            self.prompts(speech=speech, track=1),
        ):
            self.assertFalse(any("bridges" in r for r in rows))
        self.assertIn(
            [30, 31],
            [r.get("mute") for r in self.prompts(speech=[(29, 31, "Fragment")])],
        )
