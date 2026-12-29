"""Suggest places to inspect at full speed. Never infer attacks from CS alone."""

from planner import lane_start


def farm_review(events, speech, cfg, zero):
    lane = lane_start(cfg, zero)
    first = min(
        (t for t, k, _ in events if k in ("recall", "death") and t >= lane),
        default=float("inf"),
    )
    unlock = max(lane + 120, cfg.get("reaction_end") or first + 9)
    runs = []
    for t in sorted(t for t, k, _ in events if k == "cs"):
        if not runs or t - runs[-1][-1] > 4:
            runs.append([])
        runs[-1].append(t)
    for run in runs:
        if len(run) < 2:
            continue
        a, b = max(0, run[0] - 3), run[-1] + 1.5
        risks = {
            k
            for t, k, _ in events
            if a - 3 <= t <= b + 3
            and k
            in {
                "R",
                "flash",
                "enemy",
                "damage",
                "death",
                "kill",
                "trade",
                "assist",
                "feed",
                "summoner",
            }
        }
        if a < unlock:
            risks.add("early lane")
        if any(x < b and y > a for x, y, _ in speech):
            risks.add("commentary")
        if run[-1] - run[0] <= 3:
            risks.add("rapid gains")
        hits = ", ".join(str(t) for t in run)
        detail = (
            "Keep continuous for review · " + ", ".join(sorted(risks))
            if risks
            else "Check first attack and each remaining killing hit. Skip waits only after confirming safety."
        )
        yield (
            a,
            b,
            f"{detail} CS changes at {hits}. Verify missed last hits, sound and follow-up tower hits.",
        )
    for t, k, _ in events:
        if k in ("tower", "turret"):
            yield (
                max(0, t - 12),
                t + 4,
                "Check local tower contact, second and last hits, destruction and announcement. A remote banner alone cannot establish participation.",
            )
