"""Pure scoring functions for independently labelled video samples."""

import math
from decimal import Decimal


def _seconds(value, *, csv=False):
    if isinstance(value, bool) or not (
        isinstance(value, (int, float)) or csv and isinstance(value, str)
    ):
        raise ValueError(f"Invalid source seconds: {value!r}")
    try:
        seconds = float(value)
    except (ValueError, OverflowError) as error:
        raise ValueError(f"Invalid source seconds: {value!r}") from error
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"Invalid source seconds: {value!r}")
    return Decimal(str(seconds))


def score_events(predictions, targets, tolerance):
    """Match one event type in a labelled window, using inclusive tolerance."""
    predicted = sorted(map(_seconds, predictions))
    expected = sorted(map(_seconds, targets))
    tolerance = _seconds(tolerance)

    # With absolute time error and a common tolerance, crossing pairs can be
    # uncrossed without invalidating either match or increasing total error.
    # Each cell holds the best cardinality and negative total error for its suffix.
    scores = [
        [(0, Decimal(0)) for _ in range(len(expected) + 1)]
        for _ in range(len(predicted) + 1)
    ]
    for i in range(len(predicted) - 1, -1, -1):
        for j in range(len(expected) - 1, -1, -1):
            best = max(scores[i + 1][j], scores[i][j + 1])
            error = abs(predicted[i] - expected[j])
            if error <= tolerance:
                count, negative_error = scores[i + 1][j + 1]
                best = max(best, (count + 1, negative_error - error))
            scores[i][j] = best

    matches = []
    false_positives = []
    false_negatives = []
    i = j = 0
    while i < len(predicted) and j < len(expected):
        error = predicted[i] - expected[j]
        count, negative_error = scores[i + 1][j + 1]
        if abs(error) <= tolerance and scores[i][j] == (
            count + 1,
            negative_error - abs(error),
        ):
            matches.append(
                {
                    "predicted": float(predicted[i]),
                    "target": float(expected[j]),
                    "signed_error": float(error),
                    "absolute_error": float(abs(error)),
                }
            )
            i += 1
            j += 1
        elif scores[i][j] == scores[i + 1][j]:
            false_positives.append(float(predicted[i]))
            i += 1
        else:
            false_negatives.append(float(expected[j]))
            j += 1
    false_positives.extend(map(float, predicted[i:]))
    false_negatives.extend(map(float, expected[j:]))
    tp = len(matches)
    return {
        "tp": tp,
        "fp": len(false_positives),
        "fn": len(false_negatives),
        "precision": tp / len(predicted) if predicted else None,
        "recall": tp / len(expected) if expected else None,
        "mae": float(-scores[0][0][1] / tp) if tp else None,
        "matches": matches,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def _label_counter(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        value = int(value)
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid counter label: {value!r}")
    return value


def score_digits(labels, readings):
    """Score both 12-frame sets of exact CS and gold labels.

    A missing observation (None) counts as a miss. Missing labels or frames
    invalidate the benchmark rather than silently changing its denominator.
    """
    counters = ("cs", "gold")
    groups = {"A": [], "B": []}
    seen = set()
    if not isinstance(readings, dict):
        raise ValueError("Digit readings must be keyed by source seconds")
    for label in labels:
        if not isinstance(label, dict) or None in label:
            raise ValueError(f"Malformed digit label: {label!r}")
        if label.get("set") not in ("A", "B"):
            raise ValueError(f"Invalid digit set: {label.get('set')!r}")
        seconds = float(_seconds(label.get("source_seconds"), csv=True))
        if seconds in seen:
            raise ValueError(f"Duplicate digit label at {seconds}")
        seen.add(seconds)
        expected = {name: _label_counter(label.get(name)) for name in counters}
        groups[label["set"]].append((seconds, expected))

    if any(len(group) != 12 for group in groups.values()):
        raise ValueError("Digit scoring requires 12 labels in each of sets A and B")

    sets = {}
    for name, group in groups.items():
        results = {}
        for counter in counters:
            correct = abstentions = 0
            mismatches = []
            for seconds, expected in sorted(group):
                frame = readings.get(seconds)
                if not isinstance(frame, dict) or counter not in frame:
                    raise ValueError(f"Missing {counter} reading at {seconds}")
                observed = frame[counter]
                if observed is not None and (type(observed) is not int or observed < 0):
                    raise ValueError(
                        f"Invalid {counter} reading at {seconds}: {observed!r}"
                    )
                if observed == expected[counter]:
                    correct += 1
                else:
                    abstentions += observed is None
                    mismatches.append(
                        {
                            "source_seconds": seconds,
                            "expected": expected[counter],
                            "observed": observed,
                        }
                    )
            results[counter] = {
                "correct": correct,
                "total": len(group),
                "accuracy": correct / len(group),
                "abstentions": abstentions,
                "mismatches": mismatches,
                "passed": correct >= 11,
            }
        sets[name] = results
    return {
        "sets": sets,
        "passed": all(
            result["passed"] for group in sets.values() for result in group.values()
        ),
    }
