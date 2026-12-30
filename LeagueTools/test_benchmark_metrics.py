"""Synthetic tests for one-to-one events and exact counter observations."""

import unittest

from benchmark_metrics import score_digits, score_events


class EventScores(unittest.TestCase):
    def test_maximum_cardinality_beats_nearest_first(self):
        result = score_events([1.4, 0.1], [1, 2], 1)
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (2, 0, 0))
        self.assertEqual(
            result["matches"],
            [
                {
                    "predicted": 0.1,
                    "target": 1.0,
                    "signed_error": -0.9,
                    "absolute_error": 0.9,
                },
                {
                    "predicted": 1.4,
                    "target": 2.0,
                    "signed_error": -0.6,
                    "absolute_error": 0.6,
                },
            ],
        )
        self.assertEqual(result["mae"], 0.75)
        self.assertEqual(result["precision"], 1)
        self.assertEqual(result["recall"], 1)

    def test_minimum_error_at_equal_cardinality(self):
        result = score_events([2, 7, 9], [1, 10], 4)
        self.assertEqual(result["tp"], 2)
        self.assertEqual(result["false_positives"], [7])
        self.assertEqual([match["predicted"] for match in result["matches"]], [2, 9])
        self.assertEqual(result["mae"], 1)
        self.assertAlmostEqual(result["precision"], 2 / 3)

    def test_inclusive_boundary_and_duplicate_penalties(self):
        result = score_events([1.1, 1.1, 3.1], [1, 3, 3], 0.1)
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (2, 1, 1))
        self.assertEqual(result["false_positives"], [1.1])
        self.assertEqual(result["false_negatives"], [3])
        self.assertEqual(result["mae"], 0.1)
        self.assertEqual(score_events([1.100001], [1], 0.1)["tp"], 0)
        self.assertEqual(score_events([2, 2], [2, 2], 0)["tp"], 2)

    def test_missing_and_undefined_measurements(self):
        cases = [
            ([], [], None, None),
            ([2], [], 0, None),
            ([], [1], None, 0),
            ([5], [1], 0, 0),
        ]
        for predictions, targets, precision, recall in cases:
            with self.subTest(predictions=predictions, targets=targets):
                result = score_events(predictions, targets, 0)
                self.assertEqual(result["tp"], 0)
                self.assertEqual(result["fp"], len(predictions))
                self.assertEqual(result["fn"], len(targets))
                self.assertEqual(result["precision"], precision)
                self.assertEqual(result["recall"], recall)
                self.assertIsNone(result["mae"])

    def test_invalid_times_and_tolerances(self):
        for value in (-1, float("nan"), float("inf"), None, True, "3"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    score_events([value], [], 0)
                with self.assertRaises(ValueError):
                    score_events([], [value], 0)
                with self.assertRaises(ValueError):
                    score_events([], [], value)


class DigitScores(unittest.TestCase):
    def setUp(self):
        self.labels = [
            {
                "set": "A" if i < 12 else "B",
                "source_seconds": str(i / 2),
                "cs": str(i),
                "gold": str(i * 10),
            }
            for i in range(24)
        ]
        self.readings = {i / 2: {"cs": i, "gold": i * 10} for i in range(24)}

    def test_exact_scores_and_independent_thresholds(self):
        self.readings[0]["cs"] = None
        self.readings[6]["gold"] = 119
        result = score_digits(self.labels, self.readings)
        self.assertTrue(result["passed"])
        self.assertEqual(
            result["sets"]["A"]["cs"],
            {
                "correct": 11,
                "total": 12,
                "accuracy": 11 / 12,
                "abstentions": 1,
                "mismatches": [{"source_seconds": 0, "expected": 0, "observed": None}],
                "passed": True,
            },
        )
        self.assertEqual(result["sets"]["B"]["gold"]["correct"], 11)
        self.assertEqual(result["sets"]["B"]["gold"]["abstentions"], 0)
        self.assertEqual(result["sets"]["A"]["gold"]["accuracy"], 1)
        self.readings[6.5]["gold"] = None
        result = score_digits(self.labels, self.readings)
        self.assertFalse(result["sets"]["B"]["gold"]["passed"])
        self.assertFalse(result["passed"])

    def test_invalid_label_values(self):
        for name, value in (
            ("set", "C"),
            ("set", []),
            ("source_seconds", "nan"),
            ("source_seconds", "-1"),
            ("cs", "1.0"),
            ("gold", "-1"),
            ("cs", None),
            ("gold", True),
        ):
            with self.subTest(name=name, value=value):
                labels = [{**self.labels[0], name: value}, *self.labels[1:]]
                with self.assertRaises(ValueError):
                    score_digits(labels, self.readings)

    def test_missing_and_duplicate_labels(self):
        for labels in (
            self.labels[:-1],
            [*self.labels, self.labels[0]],
            [{**self.labels[0], "source_seconds": "6"}, *self.labels[1:]],
            [{**self.labels[0], "set": "B"}, *self.labels[1:]],
        ):
            with self.assertRaises(ValueError):
                score_digits(labels, self.readings)
        del self.labels[0]["cs"]
        with self.assertRaises(ValueError):
            score_digits(self.labels, self.readings)

    def test_missing_or_malformed_readings(self):
        for frame in (
            None,
            {"cs": None},
            {"cs": 0, "gold": "0"},
            {"cs": True, "gold": 0},
        ):
            with self.subTest(frame=frame):
                self.readings[0] = frame
                with self.assertRaises(ValueError):
                    score_digits(self.labels, self.readings)
        del self.readings[0]
        with self.assertRaises(ValueError):
            score_digits(self.labels, self.readings)


if __name__ == "__main__":
    unittest.main()
