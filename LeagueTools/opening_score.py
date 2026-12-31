"""Establish a scoreboard baseline before dating any score changes."""

import re

from detectors import EVENT, HUD


def parse_score(score):
    if isinstance(score, str) and re.fullmatch(
        r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{1,2}", score
    ):
        return tuple(map(int, score.split("/")))
    return None


def repeated_score(readings):
    """Return the first reading corroborated by a distinct sampled frame."""
    candidate = None
    for t, score in readings:
        value = parse_score(score)
        if value is None:
            continue
        if candidate is None or candidate[2] != value:
            candidate = (t, score, value)
        elif t > candidate[0]:
            return candidate[:2]
    return None


def legacy_baseline(scores):
    # A legacy cache contains OCR results from visually stable states, but
    # their times refer to the start of the visual state. An isolated first
    # score is usable as a provisional baseline, with no historical events.
    valid = [(t, delta, s) for t, delta, s in scores if parse_score(s) is not None]
    if not valid:
        return None, False, "No valid scoreboard reading"
    first, _, score = valid[0]
    initial = (first, score)

    # A quick pair of matching readings can discredit an isolated opening
    # OCR result, provided there is no evidence of an actual glyph change.
    # Preserve an observed early change when the older cache supports it.
    early = [
        (t, delta, s) for t, delta, s in valid if t <= first + 2 * HUD.stable_seconds
    ]
    pair = repeated_score((t, s) for t, _, s in early)
    if pair == initial:
        return initial, True, "Repeated cached scoreboard reading"
    if pair and parse_score(score) != (0, 0, 0):
        if not any(
            delta and max(delta) > HUD.kda_difference
            for t, delta, _ in early
            if first < t <= pair[0]
        ):
            return pair, True, "Repeated cached reading corrected the initial OCR"
    return initial, False, "Provisional baseline from cached visual state"


def analyse(counters, zero):
    """Return score events and opening evidence, using recording seconds."""
    scores = counters["scores"]
    if "opening_reads" in counters:
        baseline = repeated_score(counters["opening_reads"])
        confirmed = baseline is not None
        reason = (
            "Repeated reading on distinct frames"
            if confirmed
            else "Opening scoreboard was not independently confirmed"
        )
    else:
        baseline, confirmed, reason = legacy_baseline(scores)

    info = dict(
        score=None,
        score_time=None,
        confirmed=confirmed,
        reason=reason,
        confirmed_at=None,
        attempts=len(counters.get("opening_reads", [])),
    )
    if baseline is None:
        return [], info

    first, score = baseline
    info.update(score=score, score_time=first)
    # The first observed total is historical as far as event timing is
    # concerned. Independent gameplay observations can still date an action.
    previous = parse_score(score)
    established = first
    if "opening_reads" in counters:
        established = next(
            t
            for t, reading in counters["opening_reads"]
            if t > first and parse_score(reading) == previous
        )
        info["confirmed_at"] = established
    events = []
    for t, _, score in scores:
        if t <= established:
            continue
        now = parse_score(score)
        if now is None:
            continue
        change = [x - y for x, y in zip(now, previous)]
        if min(change) < 0 or max(change) > EVENT.max_score_jump:
            continue
        for name, count in zip(("kill", "death", "assist"), change):
            if count:
                events.append((t, name, score))
        previous = now
    return events, info
