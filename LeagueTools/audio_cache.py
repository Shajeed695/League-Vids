"""Shared, verified PCM segments and successful export references."""

import hashlib
import json
import os
import struct
import sys
import time
import wave

from pipeline import signature, write

MODES = ("draft", "review", "final")
PCM_FORMAT = (2, 2, 48000)

# Bump whenever the PCM extraction, filter recipe or encoder semantics change.
# Visual rendering does not participate in the audio signature.
PCM_RECIPE_VERSION = 1


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def is_key(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def complete_audio(path, samples):
    """Check the exact PCM format, sample count and last physical sample."""
    try:
        with wave.open(str(path), "rb") as wav:
            if wav.getparams()[:4] != (*PCM_FORMAT, samples):
                return False
            wav.setpos(samples - 1)
            return len(wav.readframes(1)) == 4
    except (OSError, EOFError, wave.Error, struct.error, RuntimeError):
        return False


class SharedAudioCache:
    def __init__(self, root, mode):
        self.root = root
        self.folder = root / "audio"
        self.mode = mode
        self.index = self.folder / "references.json"
        self.used = set()
        self.created = set()
        self.published = False
        self.metrics = dict(
            new=0,
            same_mode=0,
            cross_mode=0,
            repaired=0,
            unreferenced=0,
            generation_s=0.0,
            lookup_validation_s=0.0,
            assembly_s=0.0,
        )

    def __enter__(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        # A process-scoped lock prevents one export from deleting another's
        # active segments. An interrupted process releases it automatically.
        self.lock = (self.root / "audio.lock").open("a+b")
        try:
            if os.name == "nt":
                import msvcrt

                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.lock.close()
            raise RuntimeError("Another export is using this render cache") from exc
        try:
            self.load_references()
        except BaseException:
            self.lock.close()
            raise
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type and not self.published and not self.unknown_modes:
                referenced = set().union(*self.references.values())
                for key in self.created - referenced:
                    for suffix in (".sha256", ".wav"):
                        try:
                            (self.folder / (key + suffix)).unlink(missing_ok=True)
                        except OSError as error:
                            print(f"Deferred audio cleanup: {error}", file=sys.stderr)
        finally:
            self.lock.close()

    def load_references(self):
        self.references = {}
        self.unknown_modes = set()
        if not self.index.exists() and not any(
            p.suffix in (".wav", ".sha256") for p in self.folder.iterdir()
        ):
            # Establish empty ownership before generating anything so even a
            # failed first export leaves a trustworthy index for the next run.
            self.write_references(self.references, self.unknown_modes)
            return

        try:
            value = json.loads(self.index.read_text(encoding="utf8"))
            data = value["data"]
            refs = data["modes"]
            unknown = data["unknown_modes"]
            if (
                value["sha256"] != signature(data)
                or data["schema"] != 1
                or not isinstance(refs, dict)
                or not isinstance(unknown, list)
                or any(mode not in MODES for mode in unknown)
                or any(
                    mode not in MODES
                    or mode in unknown
                    or not isinstance(keys, list)
                    or not all(is_key(key) for key in keys)
                    or len(set(keys)) != len(keys)
                    for mode, keys in refs.items()
                )
            ):
                raise ValueError("Invalid audio reference index")
            self.references = {mode: set(keys) for mode, keys in refs.items()}
            self.unknown_modes = set(unknown)
        except (OSError, ValueError, KeyError, TypeError):
            print(
                "Audio references are unreadable. Deferring shared audio cleanup.",
                file=sys.stderr,
            )
            # Ownership for each mode must be re-established by a successful
            # export. Never guess ownership from an existing filename.
            self.unknown_modes = set(MODES)

    def write_references(self, references, unknown_modes):
        data = dict(
            schema=1,
            modes={mode: sorted(keys) for mode, keys in references.items()},
            unknown_modes=sorted(unknown_modes),
        )
        write(self.index, dict(data=data, sha256=signature(data)))

    def get(self, key, samples, tmp, generate):
        """Accept only a structurally complete, checksummed WAV or rebuild it."""
        start = time.perf_counter()
        wav = self.folder / f"{key}.wav"
        check = self.folder / f"{key}.sha256"
        existing = wav.exists() or check.exists()
        referenced = any(key in keys for keys in self.references.values())
        valid = False
        try:
            valid = (
                complete_audio(wav, samples)
                and check.read_text(encoding="ascii").strip() == file_hash(wav)
            )
        except (OSError, UnicodeError):
            pass
        self.metrics["lookup_validation_s"] += time.perf_counter() - start
        if valid:
            if key in self.used or key in self.references.get(self.mode, ()):
                kind = "same_mode"
            elif referenced:
                kind = "cross_mode"
            else:
                kind = "unreferenced"
        else:
            kind = "repaired" if existing or referenced else "new"
            if not existing:
                self.created.add(key)
            pending = tmp / "audio.wav"
            start = time.perf_counter()
            generate(pending)
            self.metrics["generation_s"] += time.perf_counter() - start
            start = time.perf_counter()
            if not complete_audio(pending, samples):
                raise RuntimeError("Incomplete audio for shared PCM segment")
            pending_check = tmp / "audio.sha256"
            pending_check.write_text(file_hash(pending) + "\n", encoding="ascii")
            # Interrupted replacements leave a mismatched pair, which the next
            # lookup rejects. Both files are complete before publishing either.
            pending.replace(wav)
            pending_check.replace(check)
            self.metrics["lookup_validation_s"] += time.perf_counter() - start
        self.metrics[kind] += 1
        self.used.add(key)
        return wav, valid

    def publish(self, release):
        """Commit ownership after QC, then prune only known unused segments."""
        before = set().union(*self.references.values(), self.used)
        references = dict(self.references)
        references[self.mode] = set() if release else self.used.copy()
        unknown_modes = self.unknown_modes - {self.mode}
        self.write_references(references, unknown_modes)
        self.published = True
        self.references = references
        self.unknown_modes = unknown_modes
        if not self.unknown_modes:
            retained = set().union(*self.references.values())
            for key in before - retained:
                (self.folder / f"{key}.sha256").unlink(missing_ok=True)
                (self.folder / f"{key}.wav").unlink(missing_ok=True)

    def statistics(self):
        sizes = {
            p.stem: p.stat().st_size
            for p in self.folder.glob("*.wav")
            if p.is_file() and is_key(p.stem)
        }
        referenced = set().union(*self.references.values())
        avoided = sum(
            sizes.get(key, 0)
            * (sum(key in keys for keys in self.references.values()) - 1)
            for key in referenced
        )
        return dict(
            self.metrics,
            processing_s=sum(
                self.metrics[name]
                for name in ("generation_s", "lookup_validation_s", "assembly_s")
            ),
            unique_bytes=sum(sizes.values()),
            physical_bytes=sum(
                p.stat().st_size for p in self.folder.iterdir() if p.is_file()
            ),
            avoided_duplication_bytes=avoided,
            references_reliable=not self.unknown_modes,
        )
