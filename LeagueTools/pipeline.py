"""Local cache signatures, per-stage measurements and durable edit decisions."""

import hashlib
import json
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


def stage(out, name, inputs, outputs, work):
    start = time.perf_counter()
    path = out / "cache.json"
    state = read(path, {})
    key = signature(inputs)
    files = [out / p for p in outputs]

    def stamps():
        return {p.name: version(p) for p in files if p.is_file()}

    hit = (
        name in state and state[name] == [key, stamps()] and len(stamps()) == len(files)
    )
    if not hit:
        # An interrupted update must not leave an old success marker.
        if name in state:
            state.pop(name)
            write(path, state)
        work()
        if len(stamps()) != len(files):
            raise RuntimeError(f"Incomplete {name} stage")
        state[name] = [key, stamps()]
        write(path, state)
    record(out, name, start, hit=hit, bytes=sum(p.stat().st_size for p in files))
    return key


def decisions(out, cfg, duration):
    path = out / "decisions.json"
    if not path.exists():
        write(path, [])
    entries = read(path)
    cfg = dict(cfg)
    for kind in ("keep", "skip"):
        cfg[kind] = list(cfg.get(kind, []))
    for row in entries:
        kind = row["action"]
        a, b = row["start"], row["end"]
        if (
            kind not in ("keep", "skip", "no_item", "note")
            or not 0 <= a < b <= duration
            or not row["reason"].strip()
        ):
            raise ValueError(f"Invalid decision {row}")
        if kind in ("keep", "skip"):
            cfg[kind].append([a, b])
    if any(max(a, x) < min(b, y) for a, b in cfg["keep"] for x, y in cfg["skip"]):
        raise ValueError("Resolve overlapping keep and skip decisions")
    return cfg, entries
