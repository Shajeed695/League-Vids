"""Generate listening and pacing prompts in source seconds. Never edit the mix."""

import re
from math import ceil

from planner import merge, speech_windows
from regions import observations

FIGHT = {
    "kill",
    "death",
    "assist",
    "damage",
    "trade",
    "enemy",
    "feed",
    "R",
    "flash",
    "summoner",
}


def exclamation(text):
    words = re.findall("[a-z']+", text.lower())
    return len(words) == 1 or words in (
        ["oh", "my", "what"],
        ["oh", "what"],
        ["oh", "really"],
    )


def suggestions(
    shots,
    events,
    speech,
    signals,
    samples,
    protected,
    track,
    verified=False,
    manual=False,
):
    samples = observations(samples)
    result = []
    clips = [(s["frames"][0] / 60, s["frames"][1] / 60) for s in shots]
    windows = speech_windows(speech)
    mic = track == 2

    def add(kind, a, b, detail, **extra):
        edit = 0
        for x, y in clips:
            if x <= a < y:
                edit = round(edit + a - x, 3)
                break
            edit += y - x
        else:
            edit = None
        result.append(
            dict(
                kind=kind,
                start=round(max(0, a), 3),
                end=round(min(len(signals) / 2, b), 3),
                edit=edit,
                detail=detail,
                **extra,
            )
        )

    def quiet(a, b):
        segment = signals[ceil(a * 2) : int(b * 2)]
        return mic and len(segment) > 0 and all(s[2] < 40 for s in segment)

    for (a, left), (right, b) in zip(clips, clips[1:]):
        for t, k, _ in events:
            if k in ("cs", "level") and (
                left - 1.25 < t <= left + 3 or right - 2 < t < right + 1
            ):
                add(
                    "boundary",
                    t - 2,
                    t + 2,
                    f"Check {k} near {left:.2f} to {right:.2f}. Verify first damage, last hit and sound tail.",
                )
        for x, y, text in speech:
            if x < right < y:
                edit = {}
                if (
                    mic
                    and verified
                    and y <= b
                    and not any(right < u < y for u, _, _ in speech)
                ):
                    edit = {"mute": [right, y]}
                add(
                    "entry",
                    right,
                    y,
                    "Listen before muting an unimportant fragment. Otherwise move the join. "
                    + text,
                    **edit,
                )
            if x < left < y:
                stop = right + (y - left)
                edit = {}
                if (
                    mic
                    and verified
                    and y <= right
                    and stop <= b
                    and quiet(right, stop)
                    and not any(u < stop and v > right for u, v, _ in speech)
                    and not any(
                        u < y and v > left for u, v in clips if (u, v) != (a, left)
                    )
                ):
                    edit = {"bridges": [right, round(stop, 4), left]}
                add(
                    "exit",
                    left,
                    y,
                    "Preserve the thought. Check the next shot for overlap before bridging. "
                    + text,
                    **edit,
                )

    for t, k, _ in events:
        if k == "death":
            stop = next(
                (u for u, j, _ in events if u > t and j in ("respawn", "death")),
                min(t + 45, len(signals) / 2),
            )
            ongoing = any(t + 1 < u < stop and j in FIGHT for u, j, _ in events)
            cursor = t
            for x, y, text in speech:
                if y <= t - 0.5 or x >= stop or y <= x:
                    continue
                if x - cursor > 3 and quiet(cursor + 0.5, x - 0.5) and not ongoing:
                    add(
                        "death pause",
                        cursor + 0.5,
                        x - 0.5,
                        "Check silence and keep both reaction beats.",
                    )
                if exclamation(text):
                    add("exclamation", x, y, text)
                    cursor = max(cursor, y)
                    continue
                add(
                    "ongoing fight" if ongoing else "reaction",
                    x,
                    y + 1,
                    (
                        "Hold for combat review. "
                        if ongoing
                        else "Check first complete reaction before leaving death screen. "
                    )
                    + text,
                )
                break
            else:
                # No complete line detected. Silence and safety still need listening.
                leave = cursor + (1 if cursor > t else 1.5)
                if ongoing:
                    add("ongoing fight", t, stop, "Stay until the outcome is clear.")
                elif leave < stop:
                    add(
                        "death exit",
                        leave,
                        stop,
                        "Check for missed or late reactions and ongoing play before trimming. Applies in early lane too.",
                    )
        if k in ("kill", "assist"):
            remark = next(
                ((x, y, text) for x, y, text in speech if t < x < t + 24), None
            )
            if remark and remark[0] - t > 3:
                x, y, text = remark
                add(
                    "delayed remark",
                    x - 1,
                    y + 1,
                    f"After {k} at {t:.2f}. Confirm safety before shortening the gap. "
                    + text,
                )
    # Suggest only sustained quiet movement inside retained, unprotected footage.
    if mic and not manual and protected:
        blocked = merge(
            list(protected) + windows + [[t - 3, t + 3] for t, _, _ in events]
        )
        for a, b in clips:
            run = None
            for i in range(
                ceil(a * 2), min(int(b * 2), len(signals), len(samples)) + 1
            ):
                t = i / 2
                if (
                    i < min(int(b * 2), len(signals), len(samples))
                    and samples[i].alive
                    and samples[i].in_game
                    and not samples[i].recall
                    and signals[i][2] < 40
                    and 3 < signals[i][0] < 45
                    and not signals[i][3]
                    and not any(x < t + 0.5 and y > t for x, y in blocked)
                ):
                    if run is None:
                        run = t
                else:
                    if run is not None and t - run >= 4:
                        add(
                            "travel",
                            run + 1,
                            t - 1,
                            "Silent motion. "
                            + (
                                "Usually shorten. "
                                if t - run <= 8
                                else "Prioritise shortening. "
                            )
                            + "Verify destination, threats and farm before a straight cut.",
                        )
                    run = None
    return sorted(result, key=lambda r: r["start"])
