"""Permanent local match numbers shared by all editing stages."""

import hashlib
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def edit_dir(src, root=ROOT):
    src = Path(src).resolve(strict=True)
    edits = root / "Edits" / "League"
    index = root / "matches.sqlite3"
    stat = src.stat()
    signature = f"{stat.st_size}:{stat.st_mtime_ns}:{src}"
    # Child processes of run.py can reuse the parent's hash for this exact input.
    if os.environ.get("LEAGUE_SOURCE_STAT", signature) != signature:
        raise ValueError("Recording changed between stages. Stop and check the source.")
    digest = (
        os.environ.get("LEAGUE_SOURCE_HASH")
        if "LEAGUE_SOURCE_STAT" in os.environ
        else None
    )
    if not digest:
        with src.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if (
            src.stat().st_mtime_ns != stat.st_mtime_ns
            or src.stat().st_size != stat.st_size
        ):
            raise ValueError(
                "Recording changed during identification. Finish recording first."
            )
    named = re.fullmatch(r"Match #(\d+)", src.stem, re.I)
    requested = int(named[1]) if named else None
    with closing(sqlite3.connect(index)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS matches (id INTEGER PRIMARY KEY, digest TEXT UNIQUE, filename TEXT)"
        )
        db.execute("INSERT OR IGNORE INTO matches VALUES (1,NULL,'Ambessa')")
        for parent in (edits, root / "Regression"):
            for folder in parent.glob("Match #*"):
                match = re.fullmatch(r"Match #(\d+)", folder.name, re.I)
                if match and folder.is_dir():
                    db.execute(
                        "INSERT OR IGNORE INTO matches VALUES (?,NULL,NULL)",
                        (int(match[1]),),
                    )
        row = db.execute("SELECT id FROM matches WHERE digest=?", (digest,)).fetchone()
        if row:
            number = row[0]
            if requested is not None and requested != number:
                raise ValueError(
                    f"Recording already registered as Match #{number}. Check its filename."
                )
        else:
            number = db.execute("SELECT MAX(id)+1 FROM matches").fetchone()[0]
            if requested is not None:
                if (
                    requested < 1
                    or db.execute(
                        "SELECT 1 FROM matches WHERE id=?", (requested,)
                    ).fetchone()
                ):
                    raise ValueError(
                        "Match number reserved. Check the recording or use its OBS filename."
                    )
                number = requested
            db.execute("INSERT INTO matches VALUES (?,?,?)", (number, digest, src.name))
    return edits / f"Match #{number}", digest
