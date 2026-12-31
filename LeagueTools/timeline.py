"""Build the review report and render a single League MP4."""

import argparse
import csv
import json
import math
import re
import subprocess
import time
from contextlib import ExitStack
from itertools import cycle
from pathlib import Path

import cv2
import numpy as np
from audit import audit, calibration, save_checks
from detectors import BATTLEFIELD, DIGIT, GAMEPLAY, HUD, INVENTORY, SPELL
from gameplay import DIGITS, interpret, purchase_check, scan
from hud import ROOT, extract, proxy
from hud_geometry import STANDARD
from integrity import expected_frames, validate_prepared
from items import DEFAULT_PATCH, choose, inventories, trinket_ids
from matches import register
from pacing import suggestions
from pipeline import code, detector_key, record, stage, version, write
from pipeline import read as optional
from planner import (
    ROUGH_TARGET,
    assess_opening,
    detect,
    game_zero,
    plan,
    reset_skip,
    speech_windows,
)
from regions import observations
from render import export, probe
from revisions import publish, staging
from source_identity import RecordingSession
from validation import preflight, speech_track


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def stamp(t):
    return f"{int(t) // 60:02}:{t % 60:05.2f}"


def exact_slots(cap, frame, profile=STANDARD):
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, img = cap.read()
    if not ok:
        raise ValueError(f"Cannot read inventory at {frame}")
    return profile.inventory.crop(cv2.resize(img, profile.source_size))


def frame_ranges(cuts, duration, label="Timeline"):
    """Check the entire sequence before opening the source or generating a report."""
    ranges = []
    limit = round(duration * 60)
    for index, (a, b) in enumerate(cuts, 1):
        where = f"{label} cut {index} ({a}, {b})"
        if not (
            math.isfinite(a) and math.isfinite(b) and 0 <= a < b <= duration + 0.00005
        ):
            # suggested.csv stores frame times to four decimal places.
            raise ValueError(f"{where}: expected 0 <= start < end within {duration}s")
        first, last = round(a * 60), round(b * 60)
        if not first < last <= limit:
            raise ValueError(
                f"{where}: empty or out of bounds after rounding to 60 fps"
            )
        if ranges and first < ranges[-1][1]:
            raise ValueError(
                f"{where}: duplicate, overlapping or out of order after cut {index - 1}"
            )
        ranges.append((first, last))
    if not ranges:
        raise ValueError(f"{label}: empty edit")
    return ranges


def manual_cuts(path, duration):
    cuts = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f, strict=True)
        fields = rows.fieldnames or []
        if any(fields.count(key) != 1 for key in ("start", "end")):
            raise ValueError(f"{path}: expected one start and one end column")
        for row in rows:
            try:
                cuts.append((float(row["start"]), float(row["end"])))
            except (ValueError, TypeError) as error:
                raise ValueError(
                    f"{path} line {rows.line_num}: expected numeric start and end"
                ) from error
    frame_ranges(cuts, duration, str(path))
    return cuts


def assemble(
    src, cuts, catalog, rows, duration, events=(), trinkets=None, profile=STANDARD
):
    ranges = frame_ranges(cuts, duration)
    cap = cv2.VideoCapture(str(src))
    shots = []
    prev = None
    moves = cycle(("pullback", "focus"))
    try:
        for first, last in ranges:
            major = prev is not None and first - prev > 180
            item = None
            candidate = None
            if (
                prev is not None
                and first > prev
                and choose(rows, prev / 60, first / 60, catalog, trinkets=trinkets)
            ):
                tiles = [
                    exact_slots(cap, prev - 1, profile),
                    exact_slots(cap, first, profile),
                ]
                candidate = choose(
                    rows,
                    prev / 60,
                    first / 60,
                    catalog,
                    inventories(tiles, catalog, profile=profile),
                    trinkets,
                    trinket_ids(tiles, catalog, profile=profile),
                )
                if last - first >= 98:
                    item = candidate
            reset = reset_skip(prev / 60, first / 60, events) if major else None
            move = next(moves) if reset and last - first >= 60 else None
            shots.append(
                dict(
                    frames=[first, last],
                    major=major,
                    item=item,
                    purchase_candidate=candidate,
                    reset=reset,
                    transition=move,
                )
            )
            prev = last
    finally:
        cap.release()
    return shots


def league_terms(line):
    # Keep the original transcription in speech.json for cross-checking.
    for pattern, term in [
        (r"baron nash(?:er|or)", "Baron Nashor"),
        (r"sum(?:moner'?s?|moners) rift", "Summoner's Rift"),
        (r"(?:80|edy|ad) (?:carry|kari)", "AD carry"),
        (r"cas(?:s)?io (?:pia|pea)", "Cassiopeia"),
        (r"fiddle sticks", "Fiddlesticks"),
        (r"profane hydra", "Profane Hydra"),
        (r"voltaic cycle ?sword", "Voltaic Cyclosword"),
    ]:
        line = re.sub(r"\b" + pattern + r"\b", term, line, flags=re.IGNORECASE)
    return line


def report(out, shots, events, speech, sound, protected, zero, *, match_name=None):
    elapsed = 0
    notes = [
        f"# {match_name or out.name} gameplay review",
        "",
        "Times below are source times unless marked edit.",
        "",
    ]
    missing = False
    windows = speech_windows(speech)
    previous = None
    with (out / "suggested.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["start", "end", "edit", "major", "item"])
        for shot in shots:
            a, b = [n / 60 for n in shot["frames"]]
            item = shot["item"]
            name = item["name"] if item else ""
            w.writerow(
                [round(a, 4), round(b, 4), round(elapsed, 4), shot["major"], name]
            )
            notes.append(f"## {stamp(elapsed)} edit • {stamp(a)} to {stamp(b)}")
            if a >= zero:
                notes.append(
                    f"Estimated game clock {stamp(a - zero)} to {stamp(b - zero)}"
                )
            if previous is not None:
                move = shot.get("transition")
                notes.append(
                    f"{shot['reset']} skip • {move}" if move else "Straight cut"
                )
                notes.append(
                    f"Check skipped footage {stamp(previous)} to {stamp(a)} for wave starts, last hits and fights."
                )
            for edge, t in (("in", a), ("out", b)):
                context = [s for x, y, s in speech if x < t + 5 and y > t - 5]
                if context:
                    risk = any(x + 0.009 < t < y - 0.009 for x, y in windows)
                    label = (
                        "Speech boundary at risk" if risk else "Listen for continuation"
                    )
                    when = elapsed if edge == "in" else elapsed + b - a
                    notes.append(
                        f"- {label} ({edge}) at edit {stamp(when)}, source {stamp(max(0, t - 5))} to {stamp(t + 5)} • "
                        + league_terms(" ".join(context))
                    )
            previous = b
            if item:
                if shot.get("gold_check"):
                    notes.append("Gold cross-check • " + shot["gold_check"])
                notes.append(
                    f"Purchase pop-up • {name} • estimated {item['paid']} gold"
                )
                if not sound:
                    notes.append(
                        f"Missing shop sound at {stamp(elapsed + 0.12)} in edit"
                    )
                    missing = True
            notes.extend(
                [
                    "",
                    league_terms(" ".join(t for x, y, t in speech if x < b and y > a)),
                    "",
                ]
            )
            elapsed += b - a
    if missing:
        message = "Missing Sound effects/shop.wav • purchase icons shown silently."
        print(message)
        notes.insert(2, message)
    notes.extend(["## Events to verify", ""])
    for t, k, detail in events:
        retained = any(
            start <= round(t * 60) < stop
            for start, stop in (shot["frames"] for shot in shots)
        )
        notes.append(
            f"- {stamp(t)} {k} • {detail} • {'kept' if retained else 'skipped'}"
        )
    (out / "Review.md").write_text("\n".join(notes) + "\n", encoding="utf8")
    (out / "plan.json").write_text(
        json.dumps(dict(shots=shots, events=events, protected=protected), indent=2)
    )
    print(len(shots), "clips •", round(elapsed, 2), "seconds")


def join_preview(shots, indices):
    result = []
    for i in indices:
        if not 1 <= i < len(shots):
            raise ValueError(f"No join {i}")
        prior, current = shots[i - 1 : i + 1]
        a, b = prior["frames"]
        x, y = current["frames"]
        result.extend(
            [
                dict(frames=[max(a, b - 180), b], item=None),
                dict(current, frames=[x, min(y, x + 180)]),
            ]
        )
    return result


def gameplay_end(samples, duration, override=None):
    valid = [i for i, sample in enumerate(observations(samples)) if sample.in_game]
    if not valid or len(valid) < len(samples) * HUD.min_gameplay_fraction:
        raise ValueError(
            "HUD profile mismatch. Verify HUD scale, KDA and bottom HUD visibility."
        )
    return override or min(duration, valid[-1] / STANDARD.sample_rate + 5.5)


def main(prepare=None, argv=None, *, session=None):
    parser = argparse.ArgumentParser(
        epilog="For repeated operations use run.py SOURCE --session." if prepare else None
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("csv", nargs="?", type=Path)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--mode", choices=["draft", "review", "final"], default="final")
    parser.add_argument("--release-cache", action="store_true")
    parser.add_argument(
        "--joins", nargs="+", type=int, help="Preview selected one-based join numbers"
    )
    args = parser.parse_args(argv)
    if args.joins and (args.mode == "final" or args.plan_only):
        parser.error("--joins needs --mode draft or --mode review and an export")
    started = time.perf_counter()
    with ExitStack() as resources:
        # One-off launches own a fresh handle until the last reader finishes.
        # Interactive commands borrow the handle held across prompts.
        opening = session is None
        if opening:
            try:
                session = resources.enter_context(RecordingSession(args.source))
            except (ValueError, OSError) as error:
                parser.error(f"Cannot identify recording: {error}")
        return _execute(args, parser, prepare, session, opening, started)


def _execute(args, parser, prepare, session, opening, started):
    try:
        src = args.source.resolve(strict=True)
        before = src.stat()
        if src != session.path:
            raise ValueError("Recording path changed during the session.")
        if opening:
            digest, metrics = session.digest, session.open_metrics.copy()
            metrics["method"] = "full"
        else:
            digest, metrics = session.identify(
                final=args.mode == "final" and not args.plan_only
            )
        metrics["hash_seconds"] = metrics.pop("seconds")
        out, digest = register(src, digest, ROOT)
        if prepare:
            out.mkdir(parents=True, exist_ok=True)
            record(out, "identify", started, bytes=before.st_size, **metrics)
        started = time.perf_counter()
        settings = out / "settings.json"
        inputs = [src, settings, out / "decisions.json"]
        if args.csv:
            inputs.append(args.csv)

        def stamps():
            return [version(p) if p.is_file() else None for p in inputs]

        original = stamps()
        streams = probe(src)
        duration, cfg, choices, catalog = preflight(src, out, streams, ROOT)
        cuts = manual_cuts(args.csv, duration) if args.csv else None
    except (ValueError, OSError, csv.Error, subprocess.CalledProcessError) as error:
        parser.error(f"Validation failed before analysis: {error}")
    if prepare:
        record(out, "preflight", started)
        prepare(src, out, digest, cfg, before)
    else:
        validate_prepared(out, streams, speech_track(cfg, streams), deep=True)
    if stamps() != original:
        parser.error("Recording or edit inputs changed during analysis. Run again.")
    session.check()

    def verify_source():
        start = time.perf_counter()
        metrics = session.finish()
        if metrics:
            record(out, "source_recheck", start, hash_seconds=metrics.pop("seconds"), **metrics)

    if not settings.exists():
        config = dict(
            game_zero=None,
            wave_meet=None,
            champion=None,
            cue_ranges=[],
            start=None,
            end=None,
            reaction_end=None,
            target=ROUGH_TARGET,
            keep=[],
            skip=[],
            patch=DEFAULT_PATCH,
            encoder="auto",
        )
        settings.write_text(json.dumps(config, indent=2))
        cfg = {**config, **cfg}
    if not (out / "decisions.json").exists():
        write(out / "decisions.json", [])
    patch = cfg.get("patch", DEFAULT_PATCH)
    zero = cfg.get("game_zero")
    if zero is None:
        zero = game_zero(read(out / "clock.json"))
    hud_path = proxy(src, out)
    stage(
        out,
        "hud",
        [
            zero,
            version(hud_path),
            code("hud"),
            code("opening_score"),
            code("regions"),
            code("gameplay"),
            version(DIGITS),
            detector_key(STANDARD, HUD, DIGIT),
            version(ROOT / "Models/ocr"),
        ],
        ["samples.json", "slots.npy", "counters.json"],
        lambda: extract(hud_path, out, zero),
    )
    samples = observations(read(out / "samples.json"))
    speech = read(out / "speech.json")
    if len(samples) != expected_frames(duration):
        raise ValueError("Incomplete HUD scan")
    counters = read(out / "counters.json")
    events = detect(samples, counters, zero)
    gameplay = []
    if cfg.get("gameplay", True):
        stage(
            out,
            "gameplay",
            [
                version(out / "hud.mkv"),
                version(out / "field.avi"),
                code("gameplay"),
                detector_key(STANDARD, DIGIT, BATTLEFIELD, SPELL, GAMEPLAY),
                version(out / "samples.json"),
                version(DIGITS),
            ],
            ["gameplay.json"],
            lambda: write(
                out / "gameplay.json", scan(out / "hud.mkv", out / "field.avi", samples)
            ),
        )
        gameplay = read(out / "gameplay.json")
        events = sorted(events + interpret(gameplay, samples, cfg))
    end = gameplay_end(samples, duration, cfg.get("end"))
    opening = assess_opening(cfg, samples, counters, events, speech, zero, end)
    signals = read(out / "signals.json")
    if len(signals) != len(samples):
        raise ValueError(
            "Incomplete signals.json. Rerun the launcher to rebuild analysis."
        )
    if cuts is not None:
        protected = []
    else:
        cuts, protected = plan(cfg, events, speech, signals, zero, end, opening=opening)
        frame_ranges(cuts, duration, "Automatic timeline")

    def inventory_pass():
        slots = np.load(out / "slots.npy", mmap_mode="r")
        write(out / "inventory.json", inventories(slots, catalog))
        write(out / "trinkets.json", trinket_ids(slots, catalog))

    stage(
        out,
        "inventory",
        [
            version(out / "slots.npy"),
            code("items"),
            detector_key(STANDARD, INVENTORY),
            patch,
            version(ROOT / "Models/items" / patch),
        ],
        ["inventory.json", "trinkets.json"],
        inventory_pass,
    )
    rows = read(out / "inventory.json")
    trinkets = read(out / "trinkets.json")
    track = optional(out / "speech_track.json", 1)
    profile = calibration(
        streams, cfg, samples, rows, trinkets, events, signals, track, patch
    )
    profile["opening"] = opening
    profile["catalogue"] = dict(
        version=patch, items=len(catalog), path=f"Models/items/{patch}/item.json"
    )
    if not cfg.get("trinkets", True):
        trinkets = None
    shots = assemble(
        src,
        cuts,
        catalog,
        rows,
        duration,
        events,
        trinkets,
    )
    if opening["protect_until"]:
        opening["retained"] = shots[0]["frames"][0] == 0 and shots[0]["frames"][
            1
        ] >= round(opening["protect_until"] * 60)
        if not opening["retained"]:
            profile["checks"].append(
                "Opening evidence extends outside the first shot. Check explicit cuts and speech."
            )
    for prior, shot in zip(shots, shots[1:]):
        if gameplay and shot["item"]:
            shot["gold_check"] = purchase_check(
                gameplay,
                prior["frames"][1] / 60,
                shot["frames"][0] / 60,
                shot["item"]["paid"],
            )
    for shot in shots:
        if any(
            r["action"] == "no_item" and r["start"] <= shot["frames"][0] / 60 < r["end"]
            for r in choices
        ):
            shot["item"] = None
            shot["purchase_suppressed"] = True
    sound = ROOT / "Sound effects" / "shop.wav"
    if not sound.is_file():
        sound = None
    prompts = (
        suggestions(
            shots,
            events,
            speech,
            signals,
            samples,
            protected,
            optional(out / "speech_track.json", 1),
            cfg.get("verified_stems") is True,
            bool(args.csv),
        )
        if cfg.get("pacing", True)
        else []
    )
    from review import package

    with staging(out) as review:
        report(
            review, shots, events, speech, sound, protected, zero, match_name=out.name
        )
        write(review / "pacing.json", prompts)
        save_checks(
            review,
            profile,
            audit(
                shots,
                events,
                speech,
                signals,
                track,
                cfg,
                zero,
                rows,
                catalog,
                trinkets,
            ),
            samples,
            analysis=out,
        )
        package(
            src,
            review,
            shots,
            events,
            speech,
            samples,
            rows,
            choices,
            sound,
            bool(args.csv),
            analysis=out,
            config=cfg,
        )
        verify_source()
        review_revision = publish(out, review, source=src)
    print("Review", review_revision, "•", out / "Review.html")
    if not args.plan_only:
        if args.joins:
            shots = join_preview(shots, args.joins)
        destination = out / f"{out.name} - Join previews" if args.joins else out
        destination.mkdir(exist_ok=True)
        export(
            src,
            destination,
            shots,
            catalog,
            sound,
            cfg.get("encoder", "auto"),
            mode=args.mode,
            mix_config=cfg.get("mix"),
            shop_db=cfg.get("shop_db", 0),
            digest=digest,
            release=args.release_cache,
            review_revision=review_revision,
            evidence=out,
            settings=cfg,
            joins=args.joins,
            verify_source=verify_source,
        )
    return out


if __name__ == "__main__":
    main()
