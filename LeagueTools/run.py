import subprocess as sp
import sys
from pathlib import Path

tools = Path(__file__).resolve().parent
root = tools.parent
if len(sys.argv) < 2:
    sys.exit("Drop one OBS recording onto League Edit.cmd")
src = Path(sys.argv[1]).resolve(strict=True)
out = root / "Edits" / "League" / src.stem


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
