import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from matches import edit_dir, register
from source_identity import RecordingSession


class SourceIdentity(unittest.TestCase):
    def setUp(self):
        self.addCleanup((directory := tempfile.TemporaryDirectory()).cleanup)
        self.root = Path(directory.name)
        self.src = self.root / "obs.mp4"
        self.src.write_bytes(b"recording")
        self.expected = hashlib.sha256(b"recording").hexdigest()

    def test_registration_and_untrusted_environment(self):
        with patch.dict(os.environ, {"LEAGUE_SOURCE_HASH": "fake", "LEAGUE_SOURCE_STAT": "fake"}):
            out, digest = edit_dir(self.src, self.root)
        self.assertEqual(digest, self.expected)
        copy = self.root / "copy.mp4"
        copy.write_bytes(self.src.read_bytes())
        self.assertEqual(edit_dir(copy, self.root), (out, digest))
        self.assertEqual(register(copy, digest, self.root), (out, digest))

    def test_full_open_and_final_hash(self):
        with patch("source_identity.hashlib.file_digest", wraps=hashlib.file_digest) as hashed:
            with RecordingSession(self.src) as session:
                self.assertEqual(session.digest, self.expected)
                self.assertEqual(session.open_metrics["method"], "full-open")
                self.assertEqual(session.open_metrics["bytes_hashed"], 9)
                self.assertEqual(hashed.call_count, 1)
                digest, metrics = session.identify(final=True)
                self.assertEqual(digest, self.expected)
                self.assertEqual(metrics["method"], "full-final")
                self.assertEqual(metrics["bytes_hashed"], 9)
                self.assertEqual(hashed.call_count, 2)
        with self.assertRaises(ValueError):
            session.check()

    def test_fallback_rehash_and_change(self):
        with patch.object(RecordingSession, "_try_protect", return_value="test fallback"):
            with RecordingSession(self.src) as session:
                digest, metrics = session.identify()
                self.assertEqual(digest, self.expected)
                self.assertEqual(metrics["method"], "full-fallback")
                self.assertEqual(metrics["bytes_hashed"], 9)
                self.assertEqual(metrics["bytes_avoided"], 0)
                self.assertEqual(metrics["fallback_reason"], "test fallback")
                self.assertEqual(session.finish()["method"], "full-fallback-finish")
                stat = self.src.stat()
                self.src.write_bytes(b"different")
                os.utime(self.src, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                with self.assertRaises(ValueError):
                    session.finish()
                with self.assertRaises(ValueError):
                    session.identify()

    @unittest.skipUnless(os.name == "nt", "Windows sharing restrictions")
    def test_protection_reuse_and_release(self):
        parent = self.root / "folder"
        parent.mkdir()
        src = self.src.rename(parent / self.src.name)
        with RecordingSession(src) as session:
            if session.open_metrics["fallback_reason"]:
                self.skipTest(session.open_metrics["fallback_reason"])
            self.assertEqual(src.read_bytes(), b"recording")
            digest, metrics = session.identify()
            self.assertEqual(digest, self.expected)
            self.assertEqual(metrics["method"], "protected-reuse")
            self.assertEqual(metrics["bytes_hashed"], 0)
            self.assertEqual(metrics["bytes_avoided"], 9)
            with self.assertRaises(OSError):
                src.write_bytes(b"different")
            with self.assertRaises(OSError):
                src.rename(parent / "renamed.mp4")
            with self.assertRaises(OSError):
                parent.rename(self.root / "moved")
            self.assertIsNone(session.finish())
        src.write_bytes(b"different")
        self.assertEqual(parent.rename(self.root / "moved").name, "moved")

    @unittest.skipUnless(os.name == "nt", "Windows sharing restrictions")
    def test_existing_writer(self):
        with self.src.open("r+b"), self.assertRaises(ValueError):
            with RecordingSession(self.src):
                self.fail("Active writer accepted")

    def test_interruption_releases_handle(self):
        with self.assertRaises(KeyboardInterrupt):
            with RecordingSession(self.src):
                raise KeyboardInterrupt
        self.src.write_bytes(b"different")
        with RecordingSession(self.src) as session:
            self.assertEqual(session.digest, hashlib.sha256(b"different").hexdigest())

    def test_session_lifetime(self):
        session = RecordingSession(self.src)
        with session:
            with self.assertRaises(ValueError):
                session.__enter__()
            session._file.close()
            with self.assertRaises(ValueError):
                session.check()
        with self.assertRaises(ValueError):
            session.__enter__()
