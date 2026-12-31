"""Technical checks tied to one MP4. Run with --verify or --recheck on a local file."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from fractions import Fraction
from html import escape
from pathlib import Path
from urllib.parse import quote

from items import DEFAULT_PATCH, ROOT, load_catalog
from pipeline import read, record, signature, version
from quality import check as qc_check
from quality import inspect
from render import probe


def fingerprint(path, destination=None):
    start = time.perf_counter()
    stamp = version(path)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if version(path) != stamp:
        raise RuntimeError("File changed while hashing")
    destination = destination or path
    record(
        destination.parent, "qc_identity", start, file=destination.name, bytes=stamp[0]
    )
    return dict(name=path.name, bytes=stamp[0], sha256=digest)


def identity(path, report):
    """Never trust a name, timestamp or previous verification alone."""
    saved = report.get("file")
    if not isinstance(saved, dict) or not saved.get("sha256"):
        return "unverified"
    if not path.is_file() or saved != fingerprint(path):
        return "stale"
    return "matched"


def report_path(path, mode):
    suffix = "" if mode == "final" else f" - {mode}"
    if path.stem == path.parent.name + suffix:
        return path.parent / f"QC-{mode}.json"
    return path.with_suffix(f".QC-{mode}.json")


def html(report, filename, status):
    def show(value):
        return "—" if value is None else escape(str(value))

    video = report.get("file") or {}
    title = f"{show(report.get('mode'))} · {show(video.get('name'))}"
    rows = []
    for check in report.get("checks", []):
        details = escape(json.dumps(check.get("measurements"), indent=2))
        rows.append(f"""<tr><th>{show(check["name"])}</th>
<td class="{show(check["status"])}">{show(check["status"])}</td>
<td>{show(check.get("usable"))} / {show(check.get("expected"))}</td>
<td>{show(check.get("scope"))}<br>{show(check.get("reason"))}
<details><summary>Measurements</summary><pre>{details}</pre></details></td>
<td>{show(check.get("manual"))}</td></tr>""")
    warnings = "".join(f"<li>{show(w)}</li>" for w in report.get("warnings", []))
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>QC · {title}</title><style>
body{{max-width:76rem;margin:3rem auto;padding:0 1rem;font:16px/1.5 system-ui;color:#203248}}
td,th{{text-align:left;vertical-align:top;padding:.7rem;border-bottom:1px solid #ccd6de}}
table{{border-collapse:collapse}}thead{{background:#edf3f7}}summary{{cursor:pointer}}
.passed,.matched{{color:#006752}}.warning,.unverified{{color:#884500}}
.failed,.stale{{color:#ae1437}}strong,td:nth-child(2){{font-weight:700}}
pre{{white-space:pre-wrap;max-height:18rem;overflow:auto}}p,td{{overflow-wrap:anywhere}}
</style><h1>Technical QC · {title}</h1>
<p><strong class="{status}">File identity at last check · {status}</strong>
 · {show(datetime.now(timezone.utc).isoformat())}<br>
Inspection time · {show(report.get("verified_at"))}<br>
Historical snapshot. Run <code>qc.py --verify</code> against the MP4 before relying on these results.
If stale or unverified, recheck the file.</p>
<p>SHA-256 {show(video.get("sha256"))} · {show(video.get("bytes"))} bytes<br>
{show(report.get("frames"))} frames · {show(report.get("size"))} · {show(report.get("fps"))} fps · {show(report.get("sample_rate"))} Hz<br>
Video {show(report.get("duration"))} s · Audio {show(report.get("audio_duration"))} s<br>
Review revision {show(report.get("review_revision"))} · Join numbers {show(report.get("joins"))}<br>
Timeline {show(report.get("timeline_sha256"))} · {show(report.get("basis"))}<br>
<a href="{quote(filename)}">JSON report and settings</a></p>
<p>{show(report.get("review"))}</p><ul>{warnings}</ul>
<table><thead><tr><th>Check</th><th>Status</th><th>Usable / expected</th>
<th>Scope and evidence</th><th>Manual review</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></html>"""


def publish(
    target, report, *, pending=None, destination=None, status="matched", latest=True
):
    """Stage all bytes first. A failed MP4 replace cannot advance either report."""
    page = html(report, target.name, status)
    contents = {
        target: json.dumps(report, indent=2, allow_nan=False),
        target.with_suffix(".html"): page,
    }
    if latest:
        contents[target.parent / "QC.html"] = page
    install(contents, pending, destination)


def install(contents, pending=None, destination=None):
    """Roll back ordinary publication failures without re-encoding an old MP4."""
    folder = Path(tempfile.mkdtemp(prefix=".qc-", dir=next(iter(contents)).parent))
    replacements = {destination: pending} if pending is not None else {}
    installed = []
    try:
        for path, data in contents.items():
            replacements[path] = folder / path.name
            replacements[path].write_text(data, encoding="utf8")
        backup = folder / "previous"
        backup.mkdir()
        for path in replacements:
            if path.exists():
                try:
                    (backup / path.name).hardlink_to(path)
                except OSError:
                    shutil.copy2(path, backup / path.name)
        for path, staged in replacements.items():
            staged.replace(path)
            installed.append(path)
    except BaseException:
        # Keep the backups if rollback itself is interrupted. After a hard
        # process stop, --verify compares the actual bytes and refreshes HTML.
        for path in reversed(installed):
            old = backup / path.name
            if old.exists():
                old.replace(path)
            else:
                path.unlink(missing_ok=True)
        shutil.rmtree(folder, ignore_errors=True)
        raise
    shutil.rmtree(folder, ignore_errors=True)


def failure(path, mode, error):
    """Keep a failed attempt separate from the last completed inspection."""
    target = report_path(path, mode).with_suffix(".failed.json")
    report = dict(
        mode=mode,
        verified_at=datetime.now(timezone.utc).isoformat(),
        file=dict(name=path.name),
        warnings=[str(error)],
        checks=[
            qc_check(
                "Technical verification",
                "failed",
                str(error),
                "Attempted inspection",
                manual="Check the file and retry QC.",
            )
        ],
    )
    publish(target, report, status="unverified", latest=False)


def evaluate(path, destination, mode, streams, context, evidence, catalog, sound, mix):
    stamp = version(path)
    start = time.perf_counter()
    report = inspect(
        path,
        evidence,
        mode,
        context["shots"],
        catalog,
        sound,
        mix,
        streams,
        context["settings"].get("mix"),
        source_tracks=context["source_tracks"],
    )
    elapsed = time.perf_counter() - start
    file = fingerprint(path, destination)
    file["name"] = destination.name
    if version(path) != stamp:
        raise RuntimeError("MP4 changed during QC")
    report.update(
        context,
        file=file,
        verified_at=datetime.now(timezone.utc).isoformat(),
        qc_seconds=round(elapsed, 3),
    )
    return report


def finish(target, report, **kwargs):
    publish(target, report, **kwargs)
    count = len(report["warnings"])
    print(f"{target.name} • {count} warnings • {target.parent / 'QC.html'}")


def certify_export(
    path,
    destination,
    mode,
    shots,
    catalog,
    sound,
    mix,
    streams,
    *,
    evidence,
    review_revision,
    source_tracks,
    source_sha256,
    joins,
    settings,
):
    start = time.perf_counter()
    context = dict(
        shots=shots,
        timeline_sha256=signature(shots),
        joins=joins,
        settings=settings,
        source_tracks=source_tracks,
        source_sha256=source_sha256,
        review_revision=review_revision,
        basis="Export timeline",
    )
    try:
        report = evaluate(
            path, destination, mode, streams, context, evidence, catalog, sound, mix
        )
    except (RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        failure(destination, mode, error)
        raise
    finish(
        report_path(destination, mode), report, pending=path, destination=destination
    )
    record(
        destination.parent,
        "qc",
        start,
        mode=mode,
        warnings=len(report["warnings"]),
        inspection_seconds=report["qc_seconds"],
    )


def recheck(path, mode, reference=None):
    """No rendering. Only reuse shot assumptions when explicitly requested."""
    before = version(path)
    streams = probe(path)
    if [s["codec_type"] for s in streams] != ["video", "audio"]:
        raise ValueError("Expected one video and one audio stream")
    v, a = streams
    fps = 30 if mode == "draft" else 60
    if (
        Fraction(v["r_frame_rate"]) != fps
        or abs(float(v["duration"]) - float(a["duration"])) > 0.035
        or abs(float(v["duration"]) - int(v["nb_frames"]) / fps) > 0.035
    ):
        raise ValueError("Unexpected frame rate or audio/video duration mismatch")
    context = dict(
        shots=None,
        timeline_sha256=None,
        joins=None,
        settings={},
        source_tracks=None,
        source_sha256=None,
        review_revision=None,
        basis="Standalone file without timeline",
    )
    evidence = path.parent
    catalog = sound = None
    if reference:
        previous = read(reference, {})
        shots = previous.get("shots")
        if (
            not shots
            or previous.get("timeline_sha256") != signature(shots)
            or previous.get("mode") != mode
        ):
            raise ValueError("Expected a matching export timeline and mode")
        if (
            int(v["nb_frames"]) != previous["frames"]
            or [v["width"], v["height"]] != previous["size"]
        ):
            raise ValueError("Frame count or resolution differs from reference")
        context.update({key: previous[key] for key in context})
        context["basis"] = "User-specified timeline reference · " + reference.name
        evidence = reference.parent.parent if context["joins"] else reference.parent
        if read(evidence / "source.json", {}).get("sha256") != context["source_sha256"]:
            # An archived report can provide timeline expectations even if
            # the original microphone evidence is no longer available.
            evidence = None
        if any(s["item"] for s in shots):
            try:
                catalog = load_catalog(context["settings"].get("patch", DEFAULT_PATCH))
            except (OSError, ValueError):
                pass
            cue = ROOT / "Sound effects/shop.wav"
            sound = cue if cue.is_file() else None
    report = evaluate(
        path, path, mode, streams, context, evidence, catalog, sound, None
    )
    if before != version(path):
        raise RuntimeError("File changed during standalone QC")
    finish(report_path(path, mode), report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--verify", type=Path, metavar="MP4")
    action.add_argument("--recheck", type=Path, metavar="MP4")
    parser.add_argument("--mode", choices=("final", "review", "draft"), default="final")
    parser.add_argument(
        "--reference",
        type=Path,
        help="QC JSON for the same cuts, e.g. before mastering",
    )
    args = parser.parse_args()
    path = (args.verify or args.recheck).resolve()
    if path.suffix.lower() != ".mp4" or (args.verify and args.reference):
        parser.error("Supply an MP4. --reference applies only to --recheck.")
    try:
        if args.verify:
            target = report_path(path, args.mode)
            report = read(target, {})
            status = identity(path, report)
            print(f"{target.name} · {status}")
            if report:
                page = html(report, target.name, status)
                install(
                    {target.with_suffix(".html"): page, path.parent / "QC.html": page}
                )
            if status != "matched":
                return 1
        else:
            recheck(
                path, args.mode, args.reference.resolve() if args.reference else None
            )
    except (
        ValueError,
        RuntimeError,
        OSError,
        subprocess.CalledProcessError,
        KeyError,
        TypeError,
        ZeroDivisionError,
    ) as exc:
        if args.recheck and path.is_file():
            failure(path, args.mode, exc)
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
