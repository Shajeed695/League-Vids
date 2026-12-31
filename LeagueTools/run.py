import os
import subprocess as sp
import sys
import time
from pathlib import Path

from detectors import CLOCK, OVERVIEW
from hud_geometry import STANDARD
from pipeline import code, detector_key, record, stage, version
from timeline import main

tools = Path(__file__).resolve().parent
root = tools.parent


def prepare(src, out, digest, cfg, before):
    print(f"Editing {out.name} in {out}", flush=True)
    os.environ["LEAGUE_SOURCE_HASH"] = digest
    os.environ["LEAGUE_SOURCE_STAT"] = f"{before.st_size}:{before.st_mtime_ns}:{src}"

    def run(script, *args):
        print("Running", script, *args, flush=True)
        sp.run(
            [sys.executable, str(tools / (script + ".py")), str(src), *args], check=True
        )

    run("analyze", "prepare")

    voice = version(out / "voice.wav")
    models = root / "Models"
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
        [
            voice,
            version(out / "scan.avi"),
            code("scan"),
            detector_key(STANDARD, OVERVIEW),
        ],
        ["signals.json"],
        lambda: run("scan"),
    )


if __name__ == "__main__":
    start = time.perf_counter()
    out = main(prepare)
    record(
        out,
        "pipeline",
        start,
        bytes=sum(f.stat().st_size for f in out.rglob("*") if f.is_file()),
    )
