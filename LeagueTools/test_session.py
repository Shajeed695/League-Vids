"""Check the interactive command grammar without opening a real match."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import timeline
from run import command


class SessionCommands(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows sharing restrictions")
    def test_one_off_protection_spans_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            src = root / "source.mp4"
            src.write_bytes(b"recording")

            class StopAfterCheck(Exception):
                pass

            def prepare(source, *_):
                with self.assertRaises(PermissionError):
                    source.write_bytes(b"different")
                raise StopAfterCheck

            with (
                patch.object(timeline, "ROOT", root),
                patch.object(timeline, "probe", return_value=[]),
                patch.object(timeline, "preflight", return_value=(10, {}, [], {})),
                self.assertRaises(StopAfterCheck),
            ):
                timeline.main(prepare, [str(src), "--plan-only"])
            self.assertEqual(src.read_bytes(), b"recording")
            src.write_bytes(b"different")

    def test_explicit_actions_and_windows_csv(self):
        self.assertEqual(command("plan"), ["--plan-only"])
        path = r"Edits\Match #2\my cuts.csv"
        self.assertEqual(
            command(f'review "{path}" --joins 1 4'),
            [str(Path(path).absolute()), "--mode", "review", "--joins", "1", "4"],
        )
        self.assertEqual(command("draft"), ["--mode", "draft"])
        self.assertEqual(
            command("final --release-cache"), ["--mode", "final", "--release-cache"]
        )

    def test_invalid_commands_cannot_change_mode_or_trigger_final(self):
        for line in ("export", 'plan ""', 'review "unterminated'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                command(line)
        for line in ("plan --mode final", "final --joins 2", "draft --joins"):
            with self.subTest(line=line), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                command(line)
