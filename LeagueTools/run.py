import os
import subprocess as sp
import sys
from pathlib import Path

from matches import edit_dir

tools = Path(__file__).resolve().parent
root = tools.parent
if len(sys.argv) < 2:
    sys.exit("Drop one OBS recording onto League Edit.cmd")
src = Path(sys.argv[1]).resolve(strict=True)
before = src.stat()
out, digest = edit_dir(src)
print(f"Editing {out.name} in {out}", flush=True)
os.environ["LEAGUE_SOURCE_HASH"] = digest
os.environ["LEAGUE_SOURCE_STAT"] = f"{before.st_size}:{before.st_mtime_ns}:{src}"


def run(script, *args):
    print("Running", script, *args, flush=True)
    sp.run([sys.executable, str(tools / (script + ".py")), str(src), *args], check=True)


run("analyze", "prepare")
for mode in ["speech", "ocr"]:
    if not (out / (("speech" if mode == "speech" else "clock") + ".json")).exists():
        run("analyze", mode)
if not (out / "signals.json").exists():
    run("scan")
run("timeline", *sys.argv[2:])
