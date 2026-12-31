"""Independent, read-only checks of the selected source frames, including CSV plans."""

import re

import cv2
import numpy as np
from farm import farm_review
from hud_geometry import STANDARD
from items import choose
from pipeline import write
from planner import cues, lane_start, reset_skip, speech_windows
from regions import observations


def calibration(streams, cfg, samples, rows, trinkets, events, signals, track, patch):
    video = next(x for x in streams if x["codec_type"] == "video")
    audio = [
        {k: s.get(k) for k in ("index", "channels", "sample_rate", "codec_name")}
        for s in streams
        if s["codec_type"] == "audio"
    ]
    samples = observations(samples)
    valid = [i for i, s in enumerate(samples) if s.in_game]
    unknown = [i for i in valid if samples[i].health is None]
    kda_count = sum(s.kda for s in samples)
    fallback = len(valid) - kda_count

    def fraction(data):
        return round(
            sum(bool(data[i]) for i in valid if i < len(data)) / max(1, len(valid)), 3
        )

    checks = []
    if unknown:
        checks.append(
            f"Unreadable health in {len(unknown)} gameplay samples, first at "
            f"{unknown[0] / STANDARD.sample_rate}s. Check damage, deaths and respawns."
        )
    if fallback:
        first = next(i for i in valid if not samples[i].kda)
        checks.append(
            f"Bottom HUD supported {fallback} samples without KDA, first at "
            f"{first / STANDARD.sample_rate}s. Verify missed scores and the game ending."
        )
    if not cfg.get("patch"):
        checks.append("Default catalogue selected. Verify the recorded patch.")
    if fraction(rows) < 0.25:
        checks.append("Low inventory visibility. Verify HUD scale and item patch.")
    if fraction(trinkets) < 0.1:
        checks.append("Trinket rarely recognised. Inspect position and cooldown.")
    if not any(s[2] > 40 for s in signals):
        checks.append("Transcription track appears quiet. Check mic assignment.")
    if not cfg.get("verified_stems") and len(audio) > 1:
        checks.append("Confirm OBS audio roles by ear before using stems.")
    if cfg.get("mix") and len(audio) < 3:
        checks.append("Stem mix requires at least three tracks.")
    if not cfg.get("champion"):
        checks.append("Identify champion from HUD and confirm routine_r.")
    counts = {}
    slot = cfg.get("flash_slot", "D")
    for t, k, detail in events:
        if k in ("flash", "summoner", "R", "routine_R"):
            counts[k] = counts.get(k, 0) + 1
            m = re.match(r"([DF]) ready then (\d+)s", detail)
            if m and m[1] != slot and int(m[2]) >= 250:
                checks.append(f"Possible Flash on {m[1]} at {t}s. Verify flash_slot.")
    if not counts.get("R") and not counts.get("routine_R"):
        checks.append("No R countdown detected. Verify ultimate behaviour manually.")
    if slot and not counts.get("flash"):
        checks.append("No Flash detected. Check D/F slots.")
    return dict(
        video={
            k: video.get(k)
            for k in ("width", "height", "r_frame_rate", "avg_frame_rate")
        },
        audio=audio,
        speech_track=track,
        champion=cfg.get("champion"),
        flash_slot=slot,
        routine_r=cfg.get("routine_r", False),
        casts=counts,
        patch=patch,
        kda_fraction=round(kda_count / max(len(samples), 1), 3),
        gameplay_fraction=round(len(valid) / max(len(samples), 1), 3),
        bottom_hud_fallback_samples=fallback,
        unknown_health_samples=len(unknown),
        inventory_fraction=fraction(rows),
        trinket_fraction=fraction(trinkets),
        checks=checks,
    )


def calibration_tile(frame, geometry=STANDARD):
    tile = geometry.calibration_region.crop(frame).copy()
    region = geometry.calibration_inventory
    cv2.rectangle(
        tile,
        (region.x, region.y),
        (region.right - 1, region.bottom - 1),
        (255, 255, 0),
        1,
    )
    return tile


def hud_sheet(out, samples, geometry=STANDARD, *, analysis=None):
    valid = [i for i, r in enumerate(observations(samples)) if r.in_game and r.alive]
    if not valid:
        return False
    cap = cv2.VideoCapture(str((analysis or out) / "hud.mkv"))
    tiles = []
    try:
        for i in [valid[len(valid) * n // 10] for n in (1, 5, 9)]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = cap.read()
            if not ok:
                raise ValueError(f"Missing calibration HUD frame {i}")
            tile = calibration_tile(f, geometry)
            cv2.putText(
                tile,
                f"{i / geometry.sample_rate}s",
                (8, 17),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
            )
            tiles.append(tile)
    finally:
        cap.release()
    if not cv2.imwrite(str(out / "calibration.jpg"), np.vstack(tiles)):
        raise OSError(out / "calibration.jpg")
    return True


def audit(shots, events, speech, signals, track, cfg, zero, rows, catalog, trinkets):
    spans = [(s["frames"][0] / 60, s["frames"][1] / 60) for s in shots]
    duration = sum(b - a for a, b in spans)
    issues = []

    def flag(kind, a, b, detail):
        elapsed = 0
        for x, y in spans:
            if a < y:
                elapsed += max(0, a - x)
                break
            elapsed += y - x
        issues.append(
            dict(
                kind=kind,
                start=round(max(0, a), 3),
                end=round(b, 3),
                edit=round(elapsed, 3),
                detail=detail,
            )
        )

    def covers(a, b):
        return any(x <= a + 0.009 and y >= b - 0.009 for x, y in spans)

    for t, k, _ in events:
        if k in (
            "kill",
            "death",
            "assist",
            "trade",
            "damage",
            "R",
            "flash",
            "summoner",
        ) and not any(a <= t < b for a, b in spans):
            flag(
                "missing " + k,
                t,
                t + 1,
                "Review omitted gameplay including setup and outcome.",
            )
        if k in ("R", "flash") and any(a <= t < b for a, b in spans):
            lead, tail = (8, 6) if k == "R" else (10, 8)
            if not covers(max(0, t - lead), min(len(signals) / 2, t + tail)):
                flag("partial " + k, t, t + tail, "Check cast setup and result.")
    for a, b, detail in farm_review(events, speech, cfg, zero):
        flag("farm review", a, b, detail)
    checks = list(cues(events, speech, cfg))
    for a, b, k, reason in checks:
        if not covers(a, b):
            flag("cue " + k, a, b, reason + ". Listen through the sound ending.")
    lane = lane_start(cfg, zero)
    resets = [t for t, k, _ in events if t >= lane and k in ("death", "recall")]
    until = max(
        lane + 120,
        cfg.get("reaction_end") or (min(resets) + 9 if resets else spans[-1][1]),
    )
    if spans[0][0] > lane + 0.5 and lane >= 0:
        flag(
            "opening", lane, spans[0][0], "Check the first wave and any earlier action."
        )
    windows = speech_windows(speech)
    for i, (a, b) in enumerate(spans):
        for edge in (a, b):
            if any(x + 0.009 < edge < y - 0.009 for x, y in windows):
                flag(
                    "speech",
                    edge,
                    edge + 1,
                    "Check complete thought, padding and any mic edits.",
                )
        for t, k, _ in events:
            if k in ("cs", "level") and b - 1 < t <= b + 2:
                flag("cut near " + k, b - 1, t + 1, "Verify final hit and game sound.")
        if not i:
            continue
        left = spans[i - 1][1]
        shot = shots[i]
        reset = reset_skip(left, a, events)
        if left < until and a - left > 3 and reset != "death":
            flag(
                "early gap",
                left,
                a,
                "Check two minutes of lane and first post-wave reaction.",
            )
        if shot.get("transition") and not reset:
            flag(
                "transition",
                left,
                a,
                "Transition without return from a confirmed reset.",
            )
        if reset and b - a >= 1 and not shot.get("transition"):
            flag("plain reset", left, a, "Check whether this reset should transition.")
        candidate = shot.get("purchase_candidate") or choose(
            rows, left, a, catalog, trinkets=trinkets
        )
        if candidate and not shot.get("item") and not shot.get("purchase_suppressed"):
            reason = (
                "Too short for animation"
                if b - a < 1.62
                else "Verify exact frames and visibility"
            )
            flag("purchase", left, a, reason + " · " + candidate["name"])
    # Check retained silence even when a CSV or protection windows hide travel from pacing.
    if track == 2:
        for a, b in spans:
            start = None
            for i in range(int(np.ceil(a * 2)), min(int(b * 2), len(signals)) + 1):
                t = i / 2
                if (
                    i < min(int(b * 2), len(signals))
                    and signals[i][2] < 40
                    and not any(x < t + 0.5 and y > t for x, y in windows)
                ):
                    if start is None:
                        start = t
                else:
                    if start is not None and t - start >= 4:
                        flag(
                            "silent stretch",
                            start,
                            t,
                            "Check safety, purpose and early protection before shortening.",
                        )
                    start = None
    return dict(
        duration=round(duration, 3),
        wave_meet=lane_start(cfg, zero),
        duration_review="thorough"
        if duration > 1200
        else "downtime"
        if duration > 1080
        else "normal",
        cues=checks,
        issues=sorted(issues, key=lambda r: r["start"]),
    )


def save_checks(out, profile, report, samples, geometry=STANDARD, *, analysis=None):
    profile["sheet"] = hud_sheet(out, samples, geometry, analysis=analysis)
    write(out / "calibration.json", profile)
    write(out / "audit.json", report)
    print(
        f"Review {len(report['issues'])} audit flags and {len(profile['checks'])} calibration checks in Review.html"
    )
