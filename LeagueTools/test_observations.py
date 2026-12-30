"""HUD observation JSON compatibility and validation."""

import json
import unittest
from dataclasses import FrozenInstanceError

from regions import AnchorEvidence, HudObservation, in_game, observations, supported


class HudObservations(unittest.TestCase):
    def test_legacy_round_trip_and_typed_properties(self):
        anchors = {"health": True, "level": False, "gold": True}
        rows = [
            [1, 0, 1],
            [0, 0.5, 1],
            [0.4, 1, 0, anchors],
            [0, 0, 0],
            [None, 0, 1],
            [None, 0, 0, {"health": False, "level": True, "gold": True}],
        ]
        records = observations(json.loads(json.dumps(rows)))
        self.assertEqual([record.to_row() for record in records], rows)
        self.assertEqual(
            [record.alive for record in records],
            [True, False, True, False, False, False],
        )
        self.assertEqual(
            [record.in_game for record in records],
            [True, True, True, False, True, True],
        )
        self.assertEqual(
            [record.kda for record in records], [True, True, False, False, True, False]
        )
        self.assertEqual(list(map(in_game, rows)), list(map(in_game, records)))
        self.assertIsNone(records[4].health)
        self.assertEqual(records[1].health, 0.0)
        self.assertTrue(supported(anchors))
        self.assertTrue(supported(records[2].anchors))
        self.assertFalse(supported(AnchorEvidence(True, False, False)))

    def test_immutable_and_normalized(self):
        record = HudObservation.from_row(
            (1, 0, False, {"health": True, "level": True, "gold": False})
        )
        self.assertIs(observations(iter([record]))[0], record)
        self.assertEqual(
            observations([record, [1, 0, True]])[1], HudObservation(1, 0, True)
        )
        with self.assertRaises(FrozenInstanceError):
            record.health = 0
        with self.assertRaises(FrozenInstanceError):
            record.anchors.gold = True
        with self.assertRaises(TypeError):
            record[0]
        row = record.to_row()
        row[3]["gold"] = True
        self.assertFalse(record.anchors.gold)

    def test_malformed_rows_report_index(self):
        malformed = [
            None,
            {},
            "123",
            [0, 0],
            [0, 0, 1, {}, 0],
            [True, 0, 1],
            ["1", 0, 1],
            [-0.01, 0, 1],
            [1.01, 0, 1],
            [float("nan"), 0, 1],
            [float("inf"), 0, 1],
            [1, None, 1],
            [1, True, 1],
            [1, -0.1, 1],
            [1, 1.01, 1],
            [1, float("nan"), 1],
            [1, float("-inf"), 1],
            [1, 0, None],
            [1, 0, 1.0],
            [1, 0, 2],
            [1, 0, "0"],
            [1, 0, 0, None],
            [1, 0, 0, {"health": True, "level": True}],
            [1, 0, 0, {"health": True, "level": True, "gold": False, "extra": True}],
            [1, 0, 0, {"health": 1, "level": True, "gold": False}],
            [1, 0, 0, {"health": True, "level": False, "gold": False}],
            [1, 0, 1, {"health": True, "level": True, "gold": False}],
            [1, 0, 0, {"health": False, "level": True, "gold": True}],
            [0, 0, 0, {"health": True, "level": True, "gold": False}],
            [None, 0, 0, {"health": True, "level": True, "gold": False}],
        ]
        for row in malformed:
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "index 1"):
                observations([[1, 0, 1], row])

    def test_direct_construction_validates_evidence(self):
        with self.assertRaisesRegex(ValueError, "booleans"):
            AnchorEvidence(1, False, True)
        with self.assertRaisesRegex(ValueError, "health reading"):
            HudObservation(0, 0, False, AnchorEvidence(True, True, False))
        with self.assertRaisesRegex(ValueError, "health"):
            HudObservation(-1, 0, True)
        with self.assertRaisesRegex(ValueError, "boolean"):
            HudObservation(0, 0, 1)
