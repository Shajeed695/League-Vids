"""Compare a full-match plan against draft excerpt expectations, without rendering."""

import argparse
import hashlib
import json
from pathlib import Path

from pipeline import read


def verify(root):
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8-sig").splitlines():
        digest, name = line.split(maxsplit=1)
        with (root / name.lstrip("*")).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch: {name}")


def compare(match, clips, shots, final=False):
    cases = read(Path(__file__).with_name("expectations.json"))[str(match)]
    if set(cases) != {Path(c["file"]).stem for c in clips}:
        raise ValueError("Check match and excerpt names")
    spans = [s["frames"] for s in shots]
    joins = [
        (prev["frames"][1], s["frames"][0], s) for prev, s in zip(shots, shots[1:])
    ]

    def edit(frame):
        return sum(max(0, min(b, frame) - a) for a, b in spans)

    for clip in clips:
        key = Path(clip["file"]).stem
        case = cases[key]
        first = clip["start_frame"]

        def result(a, b, kind, status):
            x, y = round(a * 60), round(b * 60)
            if not first <= x < y <= first + clip["frames"]:
                raise ValueError(f"Expectation outside {key}")
            return dict(
                clip=key,
                check=kind,
                source_frames=[x, y],
                local_frames=[x - first, y - first],
                edit_seconds=round(edit(x) / 60, 3),
                status=status,
            )

        for a, b in case.get("keep", []):
            ok = any(x <= round(a * 60) and y >= round(b * 60) for x, y in spans)
            yield result(a, b, "continuous", "covered" if ok else "review")
        if "entry" in case:
            a, b = case["entry"]
            yield result(
                a,
                b,
                "opening",
                "covered" if a * 60 <= spans[0][0] <= b * 60 else "review",
            )
        for a, b in case.get("plain", []):
            ok = not any(
                a * 60 <= x < y < b * 60 and s.get("transition") for x, y, s in joins
            )
            yield result(a, b, "internal straight cuts", "covered" if ok else "review")
        if final:
            for a, b in case.get("omit", []):
                cut = not any(x < round(b * 60) and y > round(a * 60) for x, y in spans)
                yield result(
                    a, b, "check omitted or muted", "covered" if cut else "review"
                )
        if "popup" in case:
            a, b, item = case["popup"]
            for x, y, s in joins:
                if abs(x - a * 60) <= 1 and abs(y - b * 60) <= 1:
                    ok = (s.get("item") or {}).get("id") == item
                    yield result(a, b, "hidden purchase", "covered" if ok else "review")
        if "no_popup" in case:
            a, b = case["no_popup"]
            if any(a * 60 <= x <= b * 60 and s.get("item") for x, y, s in joins):
                yield result(a, b, "visible purchase", "review")
        if "review" in case:
            a, b = case.get("inspect", [first / 60, (first + clip["frames"]) / 60])
            yield result(a, b, case["review"], "manual")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("match", type=int, choices=(1, 2))
    parser.add_argument("plan", type=Path)
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "Regression" / f"Match #{args.match}"
    verify(root)
    print(
        json.dumps(
            list(
                compare(
                    args.match,
                    read(root / "clips.json"),
                    read(args.plan)["shots"],
                    args.final,
                )
            ),
            indent=2,
        )
    )
