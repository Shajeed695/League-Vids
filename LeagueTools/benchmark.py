"""Read-only video regression benchmark. No launcher, telemetry or raw edit writes."""

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
from benchmark_metrics import score_digits, score_events
from detectors import BATTLEFIELD
from gameplay import battlefield, hud_read, interpret
from hud import health, kda_fields, recall
from hud_geometry import STANDARD
from pipeline import signature
from planner import assess_opening, detect, game_zero, plan
from regions import AnchorEvidence, HudObservation, supported

from regression import verify

ROOT = Path(__file__).resolve().parents[1] / "Regression"
RATE = STANDARD.sample_rate

# Reviewed anchors from the Match #2 README and Phase 3A validation notes.
# Closed windows in recording seconds. No claims about unlabelled time.
WINDOWS = {
    "damage": (1, [(10, 12, [11])]),
    "flash": (1.5, [(95.5, 98.5, [97])]),
    "summoner": (1.5, [(103.5, 106.5, [105])]),
    "W": (1.5, [(444.5, 447.5, [446])]),
    "E": (1.5, [(445, 448, [446.5])]),
    "Q": (1.5, [(445.5, 448.5, [447])]),
    "R": (1.5, [(463.5, 466.5, [465]), (936, 939, [937.5])]),
    "level": (1, [(402, 404, [403]), (942.5, 944.5, [943.5])]),
    "kill": (1, [(971, 973, [972])]),
    "death": (1, [(104.5, 106.5, [105.5]), (655, 657, [656]), (1045, 1047, [1046])]),
    # An airborne enemy is visible at 610. Visibility doesn't imply a trade.
    "enemy": (1, [(609, 611, [610])]),
    "feed": (0, [(600, 614, [])]),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def checked_inputs(root, required):
    manifest = root / "SHA256SUMS"
    names = {
        line.split(maxsplit=1)[1].lstrip("*")
        for line in manifest.read_text(encoding="utf-8-sig").splitlines()
    }
    if missing := set(required) - names:
        raise ValueError(f"Missing from checksum manifest: {sorted(missing)}")
    verify(root)
    return dict(
        files=len(names),
        manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
    )


def timed(work, repeats):
    """Keep setup and reporting outside the measured operation."""
    times = []
    for index in range(repeats + 1):
        start = time.perf_counter()
        result = work()
        times.append(time.perf_counter() - start)
        if not index:
            first = result
        elif result != first:
            raise ValueError("Benchmark outputs changed between repetitions")
    return first, dict(
        first_s=times[0],
        repeat_s=times[1:],
        median_repeat_s=statistics.median(times[1:]),
    )


def replay(data, end):
    samples = data["samples"]
    cfg = data.get("settings", {})
    zero = game_zero(data["clock"])
    events = detect(samples, data["counters"], zero)
    if "gameplay" in data:
        events = sorted(events + interpret(data["gameplay"], samples, cfg))
    opening = assess_opening(
        cfg, samples, data["counters"], events, data["speech"], zero, end
    )
    cuts, protected = plan(
        cfg, events, data["speech"], data["signals"], zero, end, opening=opening
    )
    return events, cuts, protected


def plan_summary(result):
    events, cuts, protected = result
    return dict(
        events=len(events),
        cuts=len(cuts),
        protected=len(protected),
        duration_s=sum(b - a for a, b in cuts),
        event_hash=signature(events),
        cut_hash=signature(cuts),
        protected_hash=signature(protected),
    )


def validate_indices(indices, length):
    if (
        not isinstance(indices, list)
        or not indices
        or any(type(i) is not int or not 0 <= i < length for i in indices)
        or any(a >= b for a, b in zip(indices, indices[1:]))
    ):
        raise ValueError(
            "Expected increasing, unique, in-range original sample indices"
        )


def paired_frames(root, indices):
    hud = cv2.VideoCapture(str(root / "hud-frames.mkv"))
    field = cv2.VideoCapture(str(root / "field-frames.avi"))
    try:
        for i in indices:
            ok, f = hud.read()
            valid, g = field.read()
            if (
                not ok
                or not valid
                or f.shape[1::-1] != STANDARD.proxy_size
                or g.shape[1::-1] != STANDARD.field_size
            ):
                raise ValueError(f"Missing or mis-sized proxy pair at sample {i}")
            yield i, f, g
        if hud.read()[0] or field.read()[0]:
            raise ValueError("Extra proxy frames beyond index")
    finally:
        hud.release()
        field.release()


def fresh_readings(frames, cached):
    # A portrait at the first frame after a gap may already have been visible.
    # Restart the pixel comparison and restore only the missing onset context.
    result = {}
    previous = last_feed = last_index = None
    for i, f, g in frames:
        boundary = i > 0 and (last_index is None or i != last_index + 1)
        if boundary:
            previous = None
            last_feed = next(
                (
                    j
                    for j in range(
                        i - 1, max(-1, i - BATTLEFIELD.feed_spacing_samples), -1
                    )
                    if cached[j]["feed"]
                ),
                None,
            )
        row = hud_read(f)
        enemy, tile = battlefield(g)
        changed = tile is not None and (
            previous is None or np.abs(previous - tile).mean() > BATTLEFIELD.feed_change
        )
        feed = bool(
            changed
            and (last_feed is None or i - last_feed >= BATTLEFIELD.feed_spacing_samples)
        )
        if boundary and tile is not None:
            feed = cached[i]["feed"]
        if feed:
            last_feed = i
        previous, last_index = tile, i
        row.update(enemy=enemy, feed=feed)
        result[i] = (row, health(f), recall(f), kda_fields(f) is not None)
    return result


def refresh(data, readings):
    """Preserve full chronology and original gameplay support outside fresh evidence."""
    samples, rows = list(data["samples"]), list(data["gameplay"])
    for i, (row, hp, channel, kda) in readings.items():
        evidence = AnchorEvidence(bool(hp), bool(row["level"]), row["gold"] is not None)
        anchors = evidence if not kda and supported(evidence) else None
        samples[i] = HudObservation(hp, channel, kda, anchors).to_row()
        rows[i] = row
    return dict(data, samples=samples, gameplay=rows)


def labelled_events(events, indices):
    indexed = set(indices)
    scores = {}
    for kind, (tolerance, windows) in WINDOWS.items():
        predicted, targets = [], []
        for start, end, labels in windows:
            if not indexed.issuperset(
                range(round(start * RATE), round(end * RATE) + 1)
            ):
                raise ValueError(f"Missing samples for {kind} window {start}-{end}")
            predicted.extend(t for t, k, _ in events if k == kind and start <= t <= end)
            targets.extend(labels)
        scores[kind] = dict(
            tolerance_s=tolerance,
            windows_s=windows,
            **score_events(predicted, targets, tolerance),
        )
    return scores


def peak_bytes():
    """High-water resident memory of this process only, including native decoders."""
    if sys.platform == "win32":
        import ctypes as c

        class Counters(c.Structure):
            _fields_ = [
                ("cb", c.c_uint32),
                ("faults", c.c_uint32),
                ("peak", c.c_size_t),
                ("rest", c.c_size_t * 7),
            ]

        counters = Counters()
        counters.cb = c.sizeof(counters)
        current = c.windll.kernel32.GetCurrentProcess
        current.restype = c.c_void_p
        if c.windll.psapi.GetProcessMemoryInfo(
            c.c_void_p(current()), c.byref(counters), counters.cb
        ):
            return counters.peak
    elif sys.platform in ("darwin", "linux"):
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
            1024 if sys.platform == "linux" else 1
        )
    return None


def historical_runs(path):
    """Keep old full-pipeline costs distinct from current detector timings."""
    runs = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        row = json.loads(line)
        if row["stage"] == "identify":
            run = {"cache_hits": {}}
        if "hit" in row:
            run["cache_hits"][row["stage"]] = row["hit"]
        if row["stage"] == "render":
            run["render"] = {
                k: row[k] for k in ("mode", "clips", "seconds", "hits", "cache_bytes")
            }
            for k in ("audio_cache", "video_bytes_by_mode"):
                if k in row:
                    run["render"][k] = row[k]
        if row["stage"] == "pipeline":
            runs.append(dict(run, elapsed_s=row["seconds"], output_bytes=row["bytes"]))
    return runs


def benchmark(root, repeats):
    report = {
        "schema": 1,
        "utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Ambessa regression fixtures only. No held-out accuracy or current full launcher timings.",
        "environment": dict(
            python=platform.python_version(),
            platform=sys.platform,
            opencv=cv2.__version__,
            numpy=np.__version__,
            threads=cv2.getNumThreads(),
        ),
        "matches": {},
    }
    tools = Path(__file__).parent
    report["code_hash"] = signature(
        {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [*tools.glob("*.py"), tools / "digits.json"]
            if not p.name.startswith("test_")
        }
    )
    inputs = ["samples", "signals", "speech", "counters", "clock"]
    proxies = ["hud-frames.mkv", "field-frames.avi"]
    for n, end in [(1, 1892), (2, 1665.5)]:
        folder = root / f"Match #{n}"
        keys = inputs + (["settings", "gameplay"] if n == 2 else [])
        files = [key + ".json" for key in keys]
        extra = (
            proxies + ["proxy-index.json", "digits.csv", "benchmarks.jsonl"]
            if n == 2
            else []
        )
        manifest = checked_inputs(folder, files + extra)
        data = {key: load(folder / (key + ".json")) for key in keys}
        baseline, timing = timed(lambda: replay(data, end), repeats)
        match = report["matches"][str(n)] = dict(
            manifest=manifest,
            cached_plan=plan_summary(baseline),
            end_s=end,
            cached_replay_timing=timing,
            cached_input_bytes=sum((folder / f).stat().st_size for f in files),
        )
        if n == 1:
            match["accuracy"] = None
            match["limitation"] = (
                "Cached planning only. No paired detector proxies or labelled counter sets."
            )
            continue
        indices = load(folder / "proxy-index.json")
        validate_indices(indices, len(data["samples"]))
        if len(indices) != 647 or len(data["gameplay"]) != len(data["samples"]):
            raise ValueError("Incomplete Match #2 inputs")
        fresh, timing = timed(
            lambda: fresh_readings(paired_frames(folder, indices), data["gameplay"]),
            repeats,
        )
        updated = refresh(data, fresh)
        result = replay(updated, end)
        match["paired_proxies"] = dict(
            frames=len(indices),
            input_bytes=sum((folder / f).stat().st_size for f in proxies),
            timing=timing,
            pairs_per_second=len(indices) / timing["median_repeat_s"],
            refreshed_plan=plan_summary(result),
            same_plan_as_cache=result == baseline,
            feed_context_s=[
                i / RATE
                for j, i in enumerate(indices)
                if i and (j == 0 or i != indices[j - 1] + 1)
            ],
            health_unknown=sum(hp is None for _, hp, _, _ in fresh.values()),
            health_differences_s=[
                i / RATE
                for i in indices
                if updated["samples"][i][0] != data["samples"][i][0]
            ],
            cached_row_differences_s=[
                i / RATE
                for i in indices
                if signature(updated["gameplay"][i]) != signature(data["gameplay"][i])
            ],
        )
        with (folder / "digits.csv").open(encoding="utf-8-sig", newline="") as stream:
            digits = score_digits(
                csv.DictReader(stream), {i / RATE: fresh[i][0] for i in indices}
            )
        match["accuracy"] = dict(
            digits=digits,
            events=labelled_events(result[0], indices),
            provenance="Fresh readings scored against existing digit labels. Events use fresh indexed readings with cached gaps and score OCR. Only listed windows scored.",
        )
        match["historical_pipeline_only"] = historical_runs(folder / "benchmarks.jsonl")
    report["process_peak_bytes"] = peak_bytes()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--save",
        action="store_true",
        help="Write a new private report under Regression/Benchmarks",
    )
    parser.add_argument(
        "--repeats", type=int, default=2, help="Additional timed runs after the first"
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    report = benchmark(ROOT, args.repeats)
    payload = json.dumps(report, indent=2, allow_nan=False)
    if args.save:
        folder = ROOT / "Benchmarks"
        folder.mkdir(exist_ok=True)
        path = folder / datetime.now(timezone.utc).strftime(
            "video-%Y%m%d-%H%M%S-%f.json"
        )
        with path.open("x", encoding="utf8") as stream:
            stream.write(payload + "\n")
        print(path)
    else:
        print(payload)


if __name__ == "__main__":
    main()
