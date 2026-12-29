import unittest
from collections import Counter

import numpy as np
from items import choose, purchases
from planner import detect, game_zero, plan, resets
from timeline import league_terms


def item(name, price, parts=(), legendary=False):
    return dict(name=name, price=price, parts=list(parts), legendary=legendary)


CAT = {
    "P": item("Pickaxe", 875),
    "B": item("Brutalizer", 1337, ["P"]),
    "T": item("Tiamat", 1200),
    "H": item("Hydra", 3050, ["B", "T"], True),
}


class Purchases(unittest.TestCase):
    def test_upgrade_credit(self):
        costs = {r["id"]: r["paid"] for r in purchases(["P"], ["B", "T"], CAT)}
        self.assertEqual(costs, {"B": 462, "T": 1200})
        self.assertEqual(
            choose([["P"]] * 10 + [["B", "T"]] * 20, 5, 10, CAT)["id"], "T"
        )

    def test_rebought_component(self):
        # If the same Brutalizer was consumed and bought again, the
        # completed legendary still wins over any component.
        self.assertEqual(
            choose([["B", "T"]] * 10 + [["B", "H"]] * 20, 5, 10, CAT)["id"], "H"
        )
        self.assertEqual(purchases(["B", "T"], ["H"], CAT)[0]["paid"], 513)
        self.assertEqual(
            [x["paid"] for x in purchases(["B", "T"], ["H", "B"], CAT)], [513, 1337]
        )

    def test_visible_purchase(self):
        rows = [["P"]] * 10 + [["B"]] * 20
        self.assertIsNone(choose(rows, 5, 10, CAT, edges=[["B"], ["B"]]))
        self.assertIsNone(choose(rows, 5, 10, CAT, edges=[["P"], ["P"]]))
        self.assertEqual(
            choose([["B"]] * 10 + [["B", "T"]] * 20, 5, 10, CAT)["id"], "T"
        )

    def test_slot_moves_and_cooldown(self):
        self.assertIsNone(choose([["B", "T"]] * 10 + [["T", "B"]] * 20, 5, 10, CAT))
        self.assertIsNone(choose([["H"]] * 10 + [[]] * 10 + [["H"]] * 20, 10, 16, CAT))
        self.assertEqual(choose([["B"]] * 10 + [["H"]] * 20, 5, 7, CAT)["id"], "H")


class Events(unittest.TestCase):
    def test_review_vocabulary(self):
        self.assertEqual(
            league_terms("fiddle sticks vs casio pia 80 carry"),
            "Fiddlesticks vs Cassiopeia AD carry",
        )

    def test_health_drop_protected_without_kill(self):
        samples = [[1, 0, 1] for _ in range(1000)]
        samples[700:720] = [[0.35, 0, 1]] * 20
        events = detect(samples, dict(scores=[], banners=[]), 0)
        self.assertIn((350, "damage", "35% HP"), events)
        cuts, _ = plan(
            dict(target=1),
            [(200, "recall", "")] + events,
            [],
            np.zeros((1000, 4)),
            0,
            500,
        )
        self.assertTrue(any(a <= 343 and b >= 355 for a, b in cuts))

    def test_clock(self):
        self.assertEqual(
            game_zero([(210, ["00:50"]), (330, ["02:50"]), (450, ["14:19"])]), 160
        )
        with self.assertRaises(ValueError):
            game_zero([(30, [])])

    def test_channel(self):
        series = [[0.5, 1 - i / 16, 1] for i in range(16)] + [[1, 0, 1]] * 10
        self.assertEqual(resets(series), [8])
        self.assertFalse(resets(series[:9] + series[16:]))

    def test_score_noise(self):
        scores = [
            [2, [], "0/0/0"],
            [4, [], "0/1/0"],
            [5, [], "unreadable"],
            [7, [], "1/1/2"],
            [9, [], "1/1/2"],
        ]
        samples = [[1, 0, 1]] * 40
        samples[8:16] = [[0, 0, 1]] * 8
        events = detect(
            samples,
            dict(
                scores=scores,
                banners=[[4, "Baron has spawned"], [10, "Baron Nashor slain"]],
            ),
            0,
        )
        kinds = Counter(k for _, k, _ in events)
        self.assertEqual(kinds, dict(death=1, assist=1, kill=1, baron=1))

    def test_opening_reaction_and_objective(self):
        events = [
            (231, "recall", ""),
            (450, "kill", ""),
            (474, "baron", ""),
            (486, "recall", ""),
        ]
        cuts, _ = plan(
            dict(target=1),
            events,
            [[233, 250, "reaction"]],
            np.zeros((1200, 4)),
            0,
            600,
        )
        self.assertEqual(cuts[0][0], 60)
        self.assertGreaterEqual(cuts[0][1], 250)
        self.assertTrue(any(a <= 412 and b >= 486 for a, b in cuts))
        early, _ = plan(
            dict(target=1),
            [(40, "damage", "")] + events,
            [],
            np.zeros((1200, 4)),
            0,
            600,
        )
        self.assertEqual(early[0][0], 33)

    def test_no_reset_and_override(self):
        cuts, _ = plan(
            dict(target=1, skip=[[70, 72]]), [], [], np.zeros((600, 4)), 0, 300
        )
        self.assertEqual(cuts, [[60, 70], [72, 300]])


if __name__ == "__main__":
    unittest.main()
