import os
import subprocess as sp
import sys
import time
from pathlib import Path

from detectors import CLOCK, OVERVIEW
from hud_geometry import STANDARD
from matches import edit_dir
from pipeline import code, detector_key, read, record, stage, version

tools = Path(__file__).resolve().parent
root = tools.parent
if len(sys.argv) < 2:
    sys.exit("Drop one OBS recording onto League Edit.cmd")
src = Path(sys.argv[1]).resolve(strict=True)
start = time.perf_counter()
before = src.stat()
out, digest = edit_dir(src)
print(f"Editing {out.name} in {out}", flush=True)
os.environ["LEAGUE_SOURCE_HASH"] = digest
os.environ["LEAGUE_SOURCE_STAT"] = f"{before.st_size}:{before.st_mtime_ns}:{src}"


def run(script, *args):
    print("Running", script, *args, flush=True)
    sp.run([sys.executable, str(tools / (script + ".py")), str(src), *args], check=True)


out.mkdir(parents=True, exist_ok=True)
record(out, "identify", start, bytes=before.st_size)
run("analyze", "prepare")
cfg = read(out / "settings.json", {})
voice = version(out / "voice.wav")
models = root / "Models"
if cfg.get("second_pass", True) and not (models / "base.en/model.bin").exists():
    sys.exit(
        "Install Models/base.en as described in League Tools Guide.md or set second_pass to false."
    )
stage(
    out,
    "speech",
    [
        voice,
        code("commentary"),
        version(models / "tiny.en"),
        cfg.get("vocabulary", []),
        version(models / "base.en") if cfg.get("second_pass", True) else None,
    ],
    ["speech.json", "words.json", "retries.json"],
    lambda: run("analyze", "speech"),
)
stage(
    out,
    "clock",
    [
        version(out / "hud.mkv"),
        code("analyze"),
        detector_key(STANDARD, CLOCK),
        version(models / "ocr"),
    ],
    ["clock.json"],
    lambda: run("analyze", "ocr"),
)
stage(
    out,
    "signals",
    [voice, version(out / "scan.avi"), code("scan"), detector_key(STANDARD, OVERVIEW)],
    ["signals.json"],
    lambda: run("scan"),
)
run("timeline", *sys.argv[2:])
record(
    out,
    "pipeline",
    start,
    bytes=sum(f.stat().st_size for f in out.rglob("*") if f.is_file()),
)
