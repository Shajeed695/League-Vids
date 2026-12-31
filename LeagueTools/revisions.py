"""Publish complete review revisions through a single atomic HTML entry point."""

import csv
import hashlib
import json
import re
import shutil
import tempfile
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path
from uuid import uuid4

import cv2

DIRECTORY = "review-revisions"
FILES = (
    "Review.html",
    "Review.md",
    "plan.json",
    "suggested.csv",
    "joins.json",
    "calibration.json",
    "audit.json",
    "pacing.json",
)
ID = re.compile(r"[0-9a-f]{32}\Z")
MARKER = re.compile(r'<meta name="review-revision" content="([0-9a-f]{32})">')


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.links = []
        self.videos = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            self.images.append(attrs.get("src"))
        elif tag == "a":
            self.links.append(attrs.get("href"))
        elif tag == "video":
            self.videos.append(attrs.get("src"))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def image_names(directory):
    calibration = read_json(directory / "calibration.json")
    joins = read_json(directory / "joins.json")["joins"]
    images = [f"join-{index:03}.jpg" for index in range(1, len(joins) + 1)]
    if [row["sheet"] for row in joins] != images:
        raise ValueError("Missing, repeated or unordered join sheet references")
    if calibration["sheet"]:
        images.append("calibration.jpg")
    return images


def validate(directory, *, source=None):
    """Validate every artifact and cross-check the plan, CSV and join references."""
    for name in FILES:
        if not (directory / name).is_file() or not (directory / name).stat().st_size:
            raise ValueError(f"Missing or empty review artifact: {name}")
    plan = read_json(directory / "plan.json")
    shots = plan["shots"]
    if (
        not shots
        or not isinstance(plan["events"], list)
        or not isinstance(plan["protected"], list)
    ):
        raise ValueError("Incomplete review plan")
    with (directory / "suggested.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file, strict=True))
    if len(rows) != len(shots):
        raise ValueError("Review CSV and plan have different shot counts")
    joins = read_json(directory / "joins.json")["joins"]
    if len(joins) != len(shots) - 1:
        raise ValueError("Review joins do not cover every planned boundary")
    elapsed = 0
    previous = None
    for index, (shot, row) in enumerate(zip(shots, rows)):
        first, last = shot["frames"]
        if not (0 <= first < last) or (previous is not None and previous > first):
            raise ValueError("Invalid review shot order")
        if any(
            round(float(row[key]) * 60) != frame
            for key, frame in (("start", first), ("end", last), ("edit", elapsed))
        ):
            raise ValueError("Review CSV disagrees with plan frames")
        if index:
            join = joins[index - 1]
            if join["join"] != index or any(
                round(join[key] * 60) != frame
                for key, frame in (
                    ("left", previous),
                    ("right", first),
                    ("edit", elapsed),
                )
            ):
                raise ValueError("Review join disagrees with plan frames")
        previous = last
        elapsed += last - first
    calibration = read_json(directory / "calibration.json")
    audit = read_json(directory / "audit.json")
    if (
        not isinstance(calibration["sheet"], bool)
        or not isinstance(calibration["checks"], list)
        or not isinstance(audit["issues"], list)
        or not isinstance(audit["cues"], list)
        or not isinstance(read_json(directory / "pacing.json"), list)
    ):
        raise ValueError("Incomplete calibration, audit or pacing reports")
    images = image_names(directory)
    for name in images:
        if cv2.imread(str(directory / name)) is None:
            raise ValueError(f"Unreadable review image: {name}")
    if {path.name for path in directory.glob("*.jpg")} != set(images):
        raise ValueError("Review directory contains unexpected images")
    html = (directory / "Review.html").read_text(encoding="utf8")
    if "<!doctype html>" not in html or "</h1>" not in html:
        raise ValueError("Missing review HTML structure")
    refs = References()
    refs.feed(html)
    if len(refs.images) != len(images) or set(refs.images) != set(images):
        raise ValueError("Review HTML image references disagree with reports")
    if any(link not in FILES for link in refs.links):
        raise ValueError("Unexpected review HTML link")
    if (
        len(refs.videos) != 1
        or not refs.videos[0]
        or not refs.videos[0].startswith("file:")
    ):
        raise ValueError("Missing original source video link")
    if source is not None and refs.videos[0] != source.resolve().as_uri():
        raise ValueError("Review links to the wrong source recording")
    if "not endorsed by Riot Games" not in html:
        raise ValueError("Missing Riot Games disclaimer")
    return sorted([*FILES, *images])


def manifest(directory, revision, *, source=None):
    files = validate(directory, source=source)
    value = {
        "revision": revision,
        "files": {
            name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in files
        },
    }
    (directory / "revision.json").write_text(
        json.dumps(value, indent=2), encoding="utf8"
    )


def revision_path(out, revision):
    if not ID.fullmatch(revision):
        raise ValueError("Invalid review revision identifier")
    return out / DIRECTORY / revision


def active_revision(out):
    entry = out / "Review.html"
    if entry.is_file():
        match = MARKER.search(entry.read_text(encoding="utf8"))
        if match:
            return match[1]
    return None


@contextmanager
def staging(out):
    parent = out / DIRECTORY
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pending-", dir=parent) as directory:
        yield Path(directory)


@contextmanager
def publication_lock(out):
    """The OS releases this lock if a publishing process terminates."""
    with (out / DIRECTORY / ".publish.lock").open("a+b") as lock:
        import os

        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)


def legacy_revision(out):
    """Import a complete old flat review without touching its existing files."""
    if not all((out / name).is_file() for name in FILES):
        return None
    with staging(out) as stage:
        try:
            for name in (*FILES, *image_names(out)):
                shutil.copyfile(out / name, stage / name)
            revision = uuid4().hex
            manifest(stage, revision)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return None
        stage.rename(revision_path(out, revision))
    return revision


def retire(folder):
    """Leave user additions and modified revisions alone, even inside rotation."""
    try:
        saved = read_json(folder / "revision.json")
        files = saved["files"]
        if saved["revision"] != folder.name or not isinstance(files, dict):
            return
        if {p.name for p in folder.iterdir()} != {*files, "revision.json"}:
            return
        for name, digest in files.items():
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                return
        shutil.rmtree(folder)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Could not retire old review {folder.name}: {error}")


def publish(out, stage, *, source=None):
    """The entry point is the commit marker. No active revision is modified."""
    revision = uuid4().hex
    # Add artifact links to the canonical revision before validating it.
    path = stage / "Review.html"
    html = path.read_text(encoding="utf8")
    links = " · ".join(
        f'<a href="{name}">{name}</a>' for name in FILES if name != "Review.html"
    )
    html = html.replace(
        "</h1>", f"</h1><p>Review revision {revision}</p><nav>{links}</nav>", 1
    )
    path.write_text(html, encoding="utf8")
    manifest(stage, revision, source=source)
    with publication_lock(out):
        previous = active_revision(out) or legacy_revision(out)
        if (
            previous is not None
            and not (revision_path(out, previous) / "Review.html").is_file()
        ):
            raise ValueError("Active review revision is missing")
        stage.rename(revision_path(out, revision))
        # Relative references now resolve inside the immutable new revision.
        header = (
            f'<meta name="review-revision" content="{revision}">'
            f'<base href="{DIRECTORY}/{revision}/">'
        )
        entry = html.replace("<!doctype html>", "<!doctype html>" + header, 1)
        if previous:
            previous_link = f'<p><a href="../{previous}/Review.html">Previous successful review</a></p>'
            entry = entry.replace("</nav>", "</nav>" + previous_link, 1)
        pending = out / f".review-{revision}.html"
        try:
            pending.write_text(entry, encoding="utf8")
            pending.replace(out / "Review.html")
        finally:
            pending.unlink(missing_ok=True)
        # Rotation starts only after the entry has switched. Never visit an archive
        # or remove a directory that wasn't created as a managed revision.
        for folder in (out / DIRECTORY).iterdir():
            if (
                ID.fullmatch(folder.name)
                and folder.name not in (revision, previous)
                and folder.is_dir()
                and not folder.is_symlink()
                and (folder / "revision.json").is_file()
            ):
                retire(folder)
    return revision
