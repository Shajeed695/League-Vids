import os
import subprocess as sp
import sys
import time
from pathlib import Path

from analyze import prepare_media
from detectors import CLOCK
from hud_geometry import STANDARD
from pipeline import code, detector_key, read, record, stage, version
from scan import scan_signals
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

    def check_source():
        current = src.stat()
        if (current.st_size, current.st_mtime_ns) != (
            before.st_size,
            before.st_mtime_ns,
        ):
            raise ValueError(
                "Recording changed between stages. Stop and check the source."
            )

    check_source()
    durations = prepare_media(src, out, digest, cfg)

    voice = version(out / "voice.wav")
    models = root / "Models"
    stage(
        out,
        "speech",
        [
            voice,
            read(out / "speech_track.json"),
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
    check_source()
    scan_signals(out, *durations)


if __name__ == "__main__":
    start = time.perf_counter()
    out = main(prepare)
    record(
        out,
        "pipeline",
        start,
        bytes=sum(f.stat().st_size for f in out.rglob("*") if f.is_file()),
    )
