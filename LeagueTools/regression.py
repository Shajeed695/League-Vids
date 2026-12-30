"""Compare a full-match plan against draft excerpt expectations, without rendering."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from pipeline import read


def verify(root):
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8-sig").splitlines():
        digest, name = line.split(maxsplit=1)
        with (root / name.lstrip("*")).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch: {name}")


def _validate_clips(cases, clips):
    names = []
    for clip in clips:
        if (
            not isinstance(clip, dict)
            or not isinstance(clip.get("file"), str)
            or not clip["file"]
            or type(clip.get("start_frame")) is not int
            or clip["start_frame"] < 0
            or type(clip.get("frames")) is not int
            or clip["frames"] <= 0
        ):
            raise ValueError("Malformed excerpt: expected file, start_frame and frames")
        names.append(Path(clip["file"]).stem)
    if len(names) != len(set(names)):
        raise ValueError("Duplicate excerpt names")
    if set(cases) != set(names):
        raise ValueError("Check match and excerpt names")
    known = {"keep", "entry", "plain", "omit", "popup", "no_popup", "review", "inspect"}
    for key, case in cases.items():
        unknown = case.keys() - known
        if unknown:
            raise ValueError(
                f"Unknown expectation keys in {key}: {', '.join(sorted(unknown))}"
            )


def _shot_spans(shots):
    if not shots:
        raise ValueError("Plan must contain at least one shot")
    spans = []
    for index, shot in enumerate(shots):
        frames = shot.get("frames") if isinstance(shot, dict) else None
        if (
            not isinstance(frames, (list, tuple))
            or len(frames) != 2
            or any(type(frame) is not int for frame in frames)
            or not 0 <= frames[0] < frames[1]
        ):
            raise ValueError(
                f"Malformed shot {index + 1}: expected increasing integer frames"
            )
        if spans and frames[0] < spans[-1][1]:
            raise ValueError(f"Shot {index + 1} overlaps or is out of order")
        if shot.get("item") is not None and not isinstance(shot["item"], dict):
            raise ValueError(f"Malformed item in shot {index + 1}")
        spans.append(frames)
    return spans


def _hidden_purchase(joins, start, end, item, clip_end):
    if not isinstance(item, str) or not item.strip():
        raise ValueError("Expected purchase icon must have a nonempty item ID")
    matches = [
        (x, y, s)
        for x, y, s in joins
        if x < y and abs(x - start) <= 1 and abs(y - end) <= 1
    ]
    observed = None
    duplicate = False
    if matches:
        _, incoming, shot = min(
            matches, key=lambda j: abs(j[0] - start) + abs(j[1] - end)
        )
        observed = (shot.get("item") or {}).get("id")
        duplicate = any(
            incoming < y < clip_end and (s.get("item") or {}).get("id") == item
            for _, y, s in joins
        )
    if not matches:
        reason = "Expected join missing"
    elif observed is None:
        reason = "Expected purchase icon missing"
    elif observed != item:
        reason = "Unexpected purchase icon"
    elif duplicate:
        reason = "Duplicate purchase icon on a later return in this excerpt"
    else:
        reason = "Expected purchase icon present"
    status = "covered" if matches and observed == item and not duplicate else "review"
    return dict(
        status=status, reason=reason, expected_item=item, observed_item=observed
    )


def _visible_purchase(joins, spans, start, end):
    unexpected = next(
        (s["item"] for x, y, s in joins if start <= x <= end and s.get("item")), None
    )
    if unexpected is not None:
        status, reason = "review", "Unexpected purchase icon in visible purchase window"
    elif not any(x < end and y > start for x, y in spans):
        status, reason = "review", "No retained footage in visible purchase window"
    else:
        status, reason = "covered", "Retained footage without duplicate icon"
    return dict(
        status=status, reason=reason, observed_item=(unexpected or {}).get("id")
    )


def compare(match, clips, shots, final=False):
    cases = read(Path(__file__).with_name("expectations.json"))[str(match)]
    _validate_clips(cases, clips)
    spans = _shot_spans(shots)
    joins = [
        (prev["frames"][1], s["frames"][0], s) for prev, s in zip(shots, shots[1:])
    ]

    def edit(frame):
        return sum(max(0, min(b, frame) - a) for a, b in spans)

    for clip in clips:
        key = Path(clip["file"]).stem
        case = cases[key]
        first = clip["start_frame"]

        def frame_range(a, b):
            if any(type(t) not in (int, float) or not math.isfinite(t) for t in (a, b)):
                raise ValueError(f"Malformed expectation range in {key}")
            x, y = round(a * 60), round(b * 60)
            if not first <= x < y <= first + clip["frames"]:
                raise ValueError(f"Expectation outside {key}")
            return x, y

        def result(a, b, kind, status, **details):
            x, y = frame_range(a, b)
            return dict(
                clip=key,
                check=kind,
                source_frames=[x, y],
                local_frames=[x - first, y - first],
                edit_seconds=round(edit(x) / 60, 3),
                status=status,
                **details,
            )

        for a, b in case.get("keep", []):
            start, end = frame_range(a, b)
            ok = any(x <= start and y >= end for x, y in spans)
            yield result(a, b, "continuous", "covered" if ok else "review")
        if "entry" in case:
            a, b = case["entry"]
            x, y = frame_range(a, b)
            yield result(
                a,
                b,
                "opening",
                "covered" if x <= spans[0][0] <= y else "review",
            )
        for a, b in case.get("plain", []):
            start, end = frame_range(a, b)
            ok = not any(
                start <= x < y < end and s.get("transition") for x, y, s in joins
            )
            yield result(a, b, "internal straight cuts", "covered" if ok else "review")
        if final:
            for a, b in case.get("omit", []):
                start, end = frame_range(a, b)
                cut = not any(x < end and y > start for x, y in spans)
                yield result(
                    a, b, "check omitted or muted", "covered" if cut else "review"
                )
        if "popup" in case:
            a, b, item = case["popup"]
            start, end = frame_range(a, b)
            yield result(
                a,
                b,
                "hidden purchase",
                **_hidden_purchase(joins, start, end, item, first + clip["frames"]),
            )
        if "no_popup" in case:
            a, b = case["no_popup"]
            start, end = frame_range(a, b)
            yield result(
                a, b, "visible purchase", **_visible_purchase(joins, spans, start, end)
            )
        if "review" in case:
            a, b = case.get("inspect", [first / 60, (first + clip["frames"]) / 60])
            yield result(a, b, case["review"], "manual")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("match", type=int, choices=(1, 2))
    parser.add_argument("plan", type=Path)
    parser.add_argument("--final", action="store_true")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status 1 if any check needs review",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "Regression" / f"Match #{args.match}"
    verify(root)
    rows = list(
        compare(
            args.match, read(root / "clips.json"), read(args.plan)["shots"], args.final
        )
    )
    print(json.dumps(rows, indent=2))
    if args.strict and any(row["status"] == "review" for row in rows):
        raise SystemExit(1)
