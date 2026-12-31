"""Run a memory-intensive analysis stage on already prepared media."""

import argparse
from pathlib import Path

from analyze import clock, models
from pipeline import read

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("task", choices=("speech", "ocr"))
    args = parser.parse_args()
    if args.task == "speech":
        from commentary import transcribe

        transcribe(args.out, models, read(args.out / "settings.json", {}))
    else:
        clock(args.out)
