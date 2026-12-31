"""Select continuous source ranges before considering the duration budget."""

import re
from statistics import median

import numpy as np
from detectors import EVENT
from hud_geometry import STANDARD
from opening_score import analyse
from regions import observations


def game_zero(clock):
    offsets = []
    for t, words in clock:
        if words and re.fullmatch(r"\d{1,2}:[0-5]\d", words[0]):
            m, s = map(int, words[0].split(":"))
            offsets.append(t - 60 * m - s)
    if len(offsets) >= EVENT.clock_votes:
        centre = median(offsets)
        if (
            sum(abs(x - centre) < EVENT.clock_tolerance_seconds for x in offsets)
            >= EVENT.clock_votes
        ):
            return centre
    raise ValueError(
        "Game clock unclear. Set game_zero in settings.json (recording seconds)."
    )


def resets(samples):
    # Fit the normal eight-second or Baron four-second countdown, tolerating
    # occlusion by the shop. A cancelled channel should not unlock big cuts.
    samples = observations(samples)
    result = []
    for i, sample in enumerate(samples):
        fill = sample.recall
        if fill < EVENT.recall_start or sample.health is None:
            continue
        for seconds in EVENT.recall_seconds:
            end = i + round(STANDARD.sample_rate * seconds * fill)
            points = [
                (j, x.recall)
                for j, x in enumerate(samples[i:end], i)
                if x.recall
                and abs(x.recall - (end - j) / (seconds * STANDARD.sample_rate))
                < EVENT.recall_tolerance
            ]
            if len(points) < EVENT.recall_samples or points[-1][1] > EVENT.recall_tail:
                continue
            regen = max(
                (
                    x.health
                    for x in samples[end : end + EVENT.regen_samples]
                    if x.health is not None
                ),
                default=0,
            )
            if regen < EVENT.regen_min or regen + EVENT.regen_tolerance < sample.health:
                continue
            if (
                not result
                or end / STANDARD.sample_rate - result[-1]
                > EVENT.recall_spacing_seconds
            ):
                result.append(end / STANDARD.sample_rate)
    return result


def starts_dead(samples):
    return len(samples) >= EVENT.empty_samples and all(
        s.in_game and s.health == 0 for s in samples[: EVENT.empty_samples]
    )


def detect(samples, counters, zero):
    samples = observations(samples)
    events, _ = analyse(counters, zero)
    if starts_dead(samples):
        # A delayed increment on the same death screen is not a new reset.
        alive = next(
            (
                i / STANDARD.sample_rate
                for i, s in enumerate(samples)
                if s.in_game and s.alive
            ),
            float("inf"),
        )
        events = [(t, k, d) for t, k, d in events if k != "death" or t >= alive]
    for t in resets(samples):
        if not any(
            k in ("kill", "death", "assist")
            and t - EVENT.recall_score_seconds <= u <= t + EVENT.recall_score_seconds
            for u, k, _ in events
        ):
            events.append((t, "recall", "channel + health"))
    hp = [s.health for s in samples]
    readable_since = 0
    last = -10
    empty = EVENT.empty_samples
    for i, sample in enumerate(samples):
        h = sample.health
        t = i / STANDARD.sample_rate
        if h is None:
            readable_since = i + 1
            continue
        if t < zero or not sample.in_game:
            continue
        if (
            h == 0
            and i
            and samples[i - 1].alive
            and i + empty <= len(hp)
            and all(s.in_game and s.health == 0 for s in samples[i : i + empty])
        ):
            if not any(
                k == "death" and abs(s - t) < EVENT.death_match_seconds
                for s, k, _ in events
            ):
                events.append((t, "death", "empty health bar"))
        if (
            t > zero + EVENT.respawn_delay_seconds
            and h
            and i >= empty
            and all(s.in_game and s.health == 0 for s in samples[i - empty : i])
        ):
            events.append((t, "respawn", "health restored"))
        if (
            i >= EVENT.damage_samples
            and t - last >= EVENT.damage_spacing_seconds
            and h
            and i > readable_since
            and max(hp[max(readable_since, i - EVENT.damage_samples) : i]) - h
            >= EVENT.damage_fraction
        ):
            events.append((t, "damage", f"{h:.0%} HP"))
            last = t
    for t, s in counters["banners"]:
        if re.search("spawn|summon", s, re.I):
            continue
        found = re.search(
            "elder|soul|turret|tower|dragon|drake|nash|baron|herald|inhib|atakhan|void *grub",
            s,
            re.I,
        )
        if not found:
            continue
        kind = found[0].lower().replace(" ", "")
        if "soul" in s.lower():
            kind = "soul"
        elif "elder" in s.lower():
            kind = "elder"
        if kind == "nash":
            kind = "baron"
        if not any(
            k == kind and abs(u - t) < EVENT.objective_spacing_seconds
            for u, k, _ in events
        ):
            events.append((t, kind, s.strip()))
    # A shop overlay can delay KDA OCR well into the same death screen.
    unique = []
    dead_since = None
    for t, k, detail in sorted(events):
        if k == "respawn":
            dead_since = None
        if k == "death":
            if (
                dead_since is not None
                and t - dead_since < EVENT.delayed_death_seconds
                and all(
                    value == 0
                    for value in hp[
                        int(dead_since * STANDARD.sample_rate) : int(
                            t * STANDARD.sample_rate
                        )
                    ]
                )
            ):
                continue
            dead_since = t
        unique.append((t, k, detail))
    return unique


def merge(spans, gap=0):
    result = []
    for a, b in sorted(spans):
        if b <= a:
            continue
        if result and a <= result[-1][1] + gap:
            result[-1][1] = max(b, result[-1][1])
        else:
            result.append([a, b])
    return result


ROUGH_TARGET = 1200


def speech_windows(speech):
    """Protect the pause too when a thought appears to continue."""
    spans = []
    previous = ""
    for a, b, words in sorted(speech):
        stop = b + 1
        if spans and a - (spans[-1][1] - 1) <= (
            1.3 if previous.endswith((".", "!", "?")) else 3.5
        ):
            spans[-1][1] = max(stop, spans[-1][1])
        else:
            spans.append([a - 0.3, stop])
        previous = words.rstrip()
    return spans


def pad_cuts(cuts, windows, start, end):
    # Only expand retained ranges. Never pull in an unrelated speech block.
    padded = []
    for a, b in cuts:
        if b <= start or a >= end or b <= a:
            continue
        for x, y in windows:
            if x < a < y:
                a = x
            if x < b < y:
                b = y
        padded.append([max(start, a), min(end, b)])
    return merge(padded, 3)


def reset_skip(left, right, events):
    """Require evidence at the outgoing boundary or inside the gap."""
    if right - left <= 3:
        return None
    states = [(t, k) for t, k, _ in events if t <= right and k in ("death", "respawn")]
    if states and max(states)[1] == "death":
        return None
    death = None
    for t, kind, _ in sorted(events):
        if kind == "death":
            death = t
        elif kind == "respawn":
            if (
                death is not None
                and death <= left < t <= right
                and t - death <= 80
                and min(t, right) - left >= 1
            ):
                return "death"
            death = None
        elif kind == "recall" and left - 12 <= t <= right - 1:
            if not any(
                t < u <= left and k in ("damage", "death", "kill", "assist")
                for u, k, _ in events
            ):
                return "recall"
    return None


MANDATORY = {"baron", "elder", "soul"}
CONDITIONAL = {
    "turret",
    "tower",
    "inhib",
    "dragon",
    "drake",
    "herald",
    "atakhan",
    "voidgrub",
}


def cues(events, speech, cfg):
    """Conservative review windows. A missed banner can be marked by ear."""
    aliases = {
        "dragon": "drag|drake",
        "drake": "drag|drake",
        "tower": "tower|turret",
        "turret": "tower|turret",
        "voidgrub": "grub",
    }
    for t, kind, _ in events:
        if kind not in MANDATORY | CONDITIONAL:
            continue
        mentioned = any(
            a <= t + 6 and b >= t - 6 and re.search(aliases.get(kind, kind), text, re.I)
            for a, b, text in speech
        )
        nearby = any(
            abs(u - t) <= 6 and k in {"assist", "kill", "trade", "damage", "R"}
            for u, k, _ in events
        )
        reason = (
            "mandatory"
            if kind in MANDATORY
            else "remark"
            if mentioned
            else "possible participation"
            if nearby
            else "verify camera or involvement"
        )
        # Keep uncertain camera context in the rough cut. Review the actual sound ending.
        yield (
            max(0, t - 2),
            t + (6 if kind in MANDATORY or mentioned or nearby else 4),
            kind,
            reason,
        )
    for a, b in cfg.get("cue_ranges", []):
        if not 0 <= a < b:
            raise ValueError("Invalid cue_ranges interval")
        yield a, b, "manual", "confirmed"


def lane_start(cfg, zero):
    return cfg.get("wave_meet") if cfg.get("wave_meet") is not None else zero + 60


def assess_opening(cfg, samples, counters, events, speech, zero, end):
    """Describe the recording boundary separately from the first in-game reset."""
    samples = observations(samples)
    _, info = analyse(counters, zero)
    if samples and samples[0].in_game and samples[0].alive:
        state = "alive"
    elif starts_dead(samples):
        state = "already dead"
    else:
        state = "unknown"

    # A normal pre-wave recording can begin after game zero. Keep its wave entry.
    historical = info["score"] not in (None, "0/0/0")
    late = lane_start(cfg, zero) <= 0 or (zero < 0 and historical)
    uncertain = not info["confirmed"] or state == "unknown"
    check = late or (zero < 0 and (info["score"] is None or state == "already dead"))
    # Reuse fight context and speech padding. Chain only evidence connected to
    # the recording boundary, never a fixed block of quiet footage.
    spans = []
    kinds = {"damage", "trade", "kill", "death", "assist", "flash", "summoner", "R"}
    if check:
        spans = [(t - 7, t + 5, k) for t, k, _ in events if k in kinds]
        spans.extend(
            (t - 2, t + 2, k)
            for t, k, _ in events
            if k in {"Q", "W", "E", "enemy", "feed"}
        )
        spans.extend((a, b, "speech") for a, b in speech_windows(speech))
    until = 0
    evidence = set()
    for a, b, kind in sorted(spans):
        if a > until:
            break
        if b > 0:
            until = max(until, b)
            evidence.add(kind)
    until = min(end, until)
    # The review window also covers delayed readings and a visible return.
    review_end = max(until, (info["confirmed_at"] or info["score_time"] or 0) + 1)
    if state == "already dead":
        review_end = max(
            review_end, next((t + 1 for t, k, _ in events if k == "respawn"), end)
        )
    if info["score"] is None:
        review_end = end
    return dict(
        **info,
        game_zero=zero,
        state=state,
        late=late,
        evidence=sorted(evidence),
        protect_until=until,
        review=[0, min(end, review_end)] if check or uncertain else None,
    )


def plan(cfg, events, speech, signals, zero, end, *, opening=None):
    fights = {"kill", "death", "assist", "damage", "trade", "R", "flash", "summoner"}
    coverage = {
        "damage": (7, 5),
        "trade": (7, 5),
        "R": (8, 6),
        "flash": (10, 8),
        "summoner": (8, 6),
    }
    lane = lane_start(cfg, zero)
    resets_at = sorted(
        t for t, k, _ in events if k in ("death", "recall") and t >= lane
    )
    start = cfg.get("start")
    if start is None:
        start = max(
            0,
            min(
                [lane]
                + [
                    t - coverage.get(k, (7, 5))[0]
                    for t, k, _ in events
                    if k in fights and zero <= t < lane
                ]
            ),
        )
    opening_end = opening["protect_until"] if opening else 0
    if opening_end and cfg.get("start") is None:
        start = 0
    if not 0 <= start < end <= len(signals) / 2 + 0.5:
        raise ValueError("Check start and end against recording duration")

    def finish(t):
        for a, b, _ in speech:
            if a <= t < b:
                return b + 0.15
        return t

    def begin(t):
        return min([t] + [a - 0.2 for a, b, _ in speech if a < t < b])

    first = min(resets_at, default=end)
    safe = cfg.get("reaction_end") or finish(first + 9)
    if safe < first:
        raise ValueError("reaction_end must follow the first reset")
    protect = [
        [start, max(safe, opening_end, min(lane + 120, end))],
        [end - 16, end],
    ] + cfg.get("keep", [])
    protect.extend([a, b] for a, b, _, _ in cues(events, speech, cfg))
    active = []
    for t, k, _ in events:
        if t < start or t > end:
            continue
        if k in fights:
            lead, tail = coverage.get(k, (14, 8))
            active.append([t - lead, t + tail])
            # Protect the first delayed line independently of the advisory
            # pacing pass. A longer pause may still be shortened in review.
            if k in ("kill", "assist"):
                line = next(
                    ((x, y) for x, y, _ in speech if t < x < t + 24 and y > x), None
                )
                if line and line[0] - t > 3:
                    protect.append([line[0] - 1, line[1] + 1])
            if k == "death":
                respawn = next(
                    (u for u, j, _ in events if u > t and j == "respawn"), t + 30
                )
                for u, j, _ in events:
                    if (
                        j == "feed"
                        and t < u < min(respawn, t + 25)
                        and any(
                            v >= u - 3
                            and v <= u + 3
                            and p in ("enemy", "assist", "kill")
                            for v, p, _ in events
                        )
                    ):
                        active.append([t, u + 4])
        elif k in ("turret", "tower", "inhib"):
            active.append([t - 7, t + 4])
        elif k in (
            "baron",
            "elder",
            "soul",
            "dragon",
            "drake",
            "herald",
            "atakhan",
            "voidgrub",
        ):
            # Follow a pick into the pit and stay until the resulting recall.
            kills = [
                u for u, j, _ in events if j in ("kill", "assist") and 0 < t - u < 48
            ]
            if not kills and k != "baron":
                active.append([t - 7, t + 4])
                continue
            a = min(kills) - 38 if kills else t - 16
            b = next((u + 2 for u in resets_at if t < u < t + 32), t + 6)
            active.append([a, b])
    for a, b in merge(active, 8):
        protect.append([begin(a), finish(b)])
    windows = speech_windows(speech)
    required = merge(pad_cuts(merge(protect), windows, start, end), 4)
    chosen = required.copy()
    # Use spare time for commentary and movement in quieter stretches.
    scores = np.asarray(signals)
    extras = []
    for (_, a), (b, _) in zip(required, required[1:]):
        while b - a >= 10:
            stop = finish(a + 19) if b - a > 30 else b
            stop = min(stop, b)
            region = scores[int(a * 2) : int(stop * 2)]
            talk = sum(max(0, min(stop, y) - max(a, x)) for x, y, _ in speech)
            score = (
                talk / (stop - a)
                + region[:, 0].mean() / 40
                + min(1, region[:, 2].mean() / 1800)
            )
            previous = [
                kind for t, kind, _ in events if t <= a and kind in ("death", "respawn")
            ]
            if previous and previous[-1] == "death":
                score -= 2
            if any(
                a <= t < stop and kind in ("turret", "drake", "herald", "inhib")
                for t, kind, _ in events
            ):
                score += 0.5
            # Spare budget should not buy back empty death screens.
            if not previous or previous[-1] != "death" or talk:
                extras.append((score, a, stop))
            a = stop
    for _, a, b in sorted(extras, reverse=True):
        candidate = merge(chosen + pad_cuts([(a, b)], windows, start, end), 3)
        if sum(y - x for x, y in candidate) <= cfg.get("target", ROUGH_TARGET):
            chosen = candidate
    # Extend existing boundaries only. A last hit cannot prove a wave is over.
    # Include a boundary exactly two seconds ahead of a sampled gain.
    tails = [[t - 2 - 1 / 60, t + 1.5] for t, k, _ in events if k in ("cs", "level")]
    for t in cfg.get("wave_ends", []):
        if not 0 <= t <= end:
            raise ValueError("wave_ends must contain source times within gameplay")
        tails.append([t - 2, t + 1])
    cuts = pad_cuts(chosen, merge(windows + tails), start, end)
    for a, b in cfg.get("skip", []):
        if not 0 <= a < b:
            raise ValueError("Invalid explicit skip")
        cuts = [
            [u, v]
            for x, y in cuts
            for u, v in [(x, min(a, y)), (max(b, x), y)]
            if v > u
        ]
    return cuts, required
