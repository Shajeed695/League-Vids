"""Local cache signatures, per-stage measurements and durable edit decisions."""

import hashlib
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def signature(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def version(path):
    if path.is_dir():
        return [(p.name, version(p)) for p in sorted(path.iterdir()) if p.is_file()]
    stat = path.stat()
    return [stat.st_size, stat.st_mtime_ns]


def code(name):
    return hashlib.sha256((TOOLS / f"{name}.py").read_bytes()).hexdigest()


def detector_key(profile, *settings):
    """Track coordinate transforms and the values consumed by this stage."""
    return signature(code("hud_geometry"), asdict(profile), *map(asdict, settings))


def write(path, value):
    pending = path.with_suffix(path.suffix + ".partial")
    pending.write_text(json.dumps(value, indent=2), encoding="utf8")
    pending.replace(path)


def read(path, default=None):
    return (
        json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default
    )


def record(out, stage, start, **details):
    row = dict(
        time=time.time(),
        stage=stage,
        seconds=round(time.perf_counter() - start, 3),
        **details,
    )
    with (out / "benchmarks.jsonl").open("a", encoding="utf8") as log:
        print(json.dumps(row), file=log)


def stage(out, name, inputs, outputs, work, *, validate=None):
    start = time.perf_counter()
    path = out / "cache.json"
    try:
        state = read(path, {})
        if not isinstance(state, dict):
            raise ValueError("expected a stage index")
    except ValueError as error:
        print(f"Rebuilding unreadable cache.json: {error}", file=sys.stderr)
        state = {}
    key = signature(inputs)
    files = [out / p for p in outputs]

    def stamps():
        return {p.name: version(p) for p in files if p.is_file()}

    hit = (
        name in state and state[name] == [key, stamps()] and len(stamps()) == len(files)
    )
    if hit and validate is not None:
        try:
            validate(deep=False)
        except ValueError as exc:
            print(f"Rebuilding cached {name} stage: {exc}", file=sys.stderr)
            hit = False
    if not hit:
        # An interrupted update must not leave an old success marker.
        if name in state:
            state.pop(name)
            write(path, state)
        work()
        if len(stamps()) != len(files):
            raise RuntimeError(f"Incomplete {name} stage")
        if validate is not None:
            validate(deep=True)
        state[name] = [key, stamps()]
        write(path, state)
    record(out, name, start, hit=hit, bytes=sum(p.stat().st_size for p in files))
    return key


def decisions(out, cfg, duration, *, create=True):
    path = out / "decisions.json"
    if create and not path.exists():
        write(path, [])
    entries = read(path, [])
    if not isinstance(entries, list):
        raise ValueError("decisions.json must contain a list of decisions")
    cfg = dict(cfg)
    for kind in ("keep", "skip"):
        cfg[kind] = list(cfg.get(kind, []))
    for index, row in enumerate(entries, 1):
        if not isinstance(row, dict):
            raise ValueError(f"decisions.json entry {index} must be an object")
        kind = row.get("action")
        a, b = row.get("start"), row.get("end")
        if (
            kind not in ("keep", "skip", "no_item", "note")
            or type(a) not in (int, float)
            or type(b) not in (int, float)
            or not 0 <= a < b <= duration
            or not isinstance(row.get("reason"), str)
            or not row["reason"].strip()
        ):
            raise ValueError(
                f"decisions.json entry {index}: check action, source range and reason"
            )
        if kind in ("keep", "skip"):
            cfg[kind].append([a, b])
    if any(max(a, x) < min(b, y) for a, b in cfg["keep"] for x, y in cfg["skip"]):
        raise ValueError("Resolve overlapping keep and skip decisions")
    return cfg, entries
