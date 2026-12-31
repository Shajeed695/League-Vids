import argparse
import shlex
import subprocess as sp
import sys
import time
from pathlib import Path

from analyze import prepare_media
from detectors import CLOCK
from hud_geometry import STANDARD
from matches import register
from pipeline import code, detector_key, read, record, stage, version
from scan import scan_signals
from source_identity import RecordingSession
from timeline import main

tools = Path(__file__).resolve().parent
root = tools.parent


def prepare(src, out, digest, cfg, before):
    print(f"Editing {out.name} in {out}", flush=True)

    def worker(task):
        # These children only consume prepared files. They never register a
        # source or inherit a reusable identity from a previous operation.
        print("Running", task, flush=True)
        sp.run(
            [sys.executable, str(tools / "analysis_worker.py"), str(out), task],
            check=True,
            stdin=sp.DEVNULL,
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
        lambda: worker("speech"),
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
        lambda: worker("ocr"),
    )
    check_source()
    scan_signals(out, *durations)


def operation(argv, session=None):
    start = time.perf_counter()
    out = main(prepare, argv, session=session)
    record(
        out,
        "pipeline",
        start,
        bytes=sum(f.stat().st_size for f in out.rglob("*") if f.is_file()),
    )


HELP = """Commands: plan, draft, review, final, help, exit
Append a quoted CSV path for manual cuts. For example:
  plan "my cuts.csv"
  review "my cuts.csv" --joins 1 3
Omit the CSV for automatic cuts. Each export replaces its previous output."""


def command(line):
    # Non-POSIX mode keeps backslashes in unquoted Windows paths.
    words = shlex.split(line, posix=False)
    name = words[0].lower()
    if name not in ("plan", "draft", "review", "final"):
        raise ValueError("Unknown command. Type help for examples.")
    parser = argparse.ArgumentParser(prog=name, allow_abbrev=False)
    parser.add_argument("csv", nargs="?")
    if name in ("draft", "review"):
        parser.add_argument("--joins", nargs="+", type=int)
    if name != "plan":
        parser.add_argument("--release-cache", action="store_true")
    args = parser.parse_args(words[1:])
    options = ["--plan-only"] if name == "plan" else ["--mode", name]
    if args.csv:
        path = args.csv
        if path.startswith(('"', "'")):
            path = path[1:-1]
        if not path:
            raise ValueError("Provide a CSV path or omit it for automatic cuts.")
        options.insert(0, str(Path(path).absolute()))
    if getattr(args, "joins", None):
        options.extend(["--joins", *map(str, args.joins)])
    if getattr(args, "release_cache", False):
        options.append("--release-cache")
    return options


def interactive(source):
    start = time.perf_counter()
    with RecordingSession(source) as session:
        out, _ = register(session.path, session.digest)
        out.mkdir(parents=True, exist_ok=True)
        metrics = session.open_metrics.copy()
        record(out, "session_open", start, hash_seconds=metrics.pop("seconds"), **metrics)
        print(f"Opened {out.name} in {out}")
        if metrics["fallback_reason"]:
            print("Full verification per command:", metrics["fallback_reason"])
        else:
            print("Recording protected until exit. Finish the session before moving it.")
        print(HELP)
        while True:
            try:
                line = input("edit> ").strip()
            except EOFError:
                return
            if not line:
                continue
            if line.lower() in ("exit", "quit"):
                return
            if line.lower() == "help":
                print(HELP)
                continue
            try:
                options = command(line)
            except ValueError as error:
                print(error, file=sys.stderr)
                continue
            except SystemExit:
                continue
            operation([str(session.path), *options], session)


if __name__ == "__main__":
    if "--session" in sys.argv[1:]:
        parser = argparse.ArgumentParser(description="Open an interactive editing session.")
        parser.add_argument("source", type=Path)
        parser.add_argument("--session", action="store_true")
        try:
            interactive(parser.parse_args().source)
        except KeyboardInterrupt:
            sys.exit(130)
        except (OSError, ValueError) as error:
            sys.exit(f"Session stopped: {error}")
    else:
        operation(sys.argv[1:])
