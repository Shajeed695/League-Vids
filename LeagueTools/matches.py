"""Permanent local match numbers shared by all editing stages."""

import re
import sqlite3
from contextlib import closing
from pathlib import Path

from source_identity import RecordingSession

ROOT = Path(__file__).resolve().parents[1]


def edit_dir(src, root=ROOT):
    with RecordingSession(src) as session:
        result = register(session.path, session.digest, root)
        session.check()
        return result


def register(src, digest, root=ROOT):
    """Register a recording with a caller-verified full SHA-256 digest."""
    src = Path(src)
    edits = root / "Edits" / "League"
    index = root / "matches.sqlite3"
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
