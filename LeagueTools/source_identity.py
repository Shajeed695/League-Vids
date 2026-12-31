"""Verify recording contents and reuse their identity under continuous protection."""

import hashlib
import os
import time
from contextlib import ExitStack
from pathlib import Path

if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class FileInformation(ctypes.Structure):
        _fields_ = [
            ("attributes", wintypes.DWORD),
            ("created", wintypes.FILETIME),
            ("accessed", wintypes.FILETIME),
            ("written", wintypes.FILETIME),
            ("volume", wintypes.DWORD),
            ("size_high", wintypes.DWORD),
            ("size_low", wintypes.DWORD),
            ("links", wintypes.DWORD),
            ("index_high", wintypes.DWORD),
            ("index_low", wintypes.DWORD),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.GetFileInformationByHandle.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(FileInformation),
    ]
    kernel.GetFileInformationByHandle.restype = wintypes.BOOL
    kernel.GetVolumePathNameW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
    ]
    kernel.GetVolumePathNameW.restype = wintypes.BOOL
    kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    kernel.GetDriveTypeW.restype = wintypes.UINT
    kernel.GetVolumeInformationW.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR, wintypes.DWORD,
    ]
    kernel.GetVolumeInformationW.restype = wintypes.BOOL

    def _open_handle(path, access, share, flags=0):
        handle = kernel.CreateFileW(str(path), access, share, None, 3, flags, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def _win_stamp(handle):
        info = FileInformation()
        if not kernel.GetFileInformationByHandle(handle, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (
            info.volume, info.index_high, info.index_low,
            (info.size_high << 32) + info.size_low,
            info.created.dwHighDateTime, info.created.dwLowDateTime,
            info.written.dwHighDateTime, info.written.dwLowDateTime,
        )

    def _local_ntfs(path):
        if path.drive.startswith("\\"):
            return False
        volume = ctypes.create_unicode_buffer(32768)
        if not kernel.GetVolumePathNameW(str(path), volume, len(volume)):
            return False
        # DRIVE_FIXED excludes network mappings and removable media.
        if kernel.GetDriveTypeW(volume.value) != 3:
            return False
        filesystem = ctypes.create_unicode_buffer(256)
        return bool(kernel.GetVolumeInformationW(
            volume.value, None, 0, None, None, None, filesystem, len(filesystem)
        )) and filesystem.value == "NTFS"


def _stat_stamp(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


class RecordingSession:
    """Own the source handle for the entire operation or interactive session."""

    def __init__(self, source):
        self.path = Path(source).resolve(strict=True)
        self._resources = ExitStack()
        self._file = None
        self._fallback = None
        self._valid = False
        self._entered = False

    def __enter__(self):
        if self._entered:
            raise ValueError("Recording sessions cannot be reopened. Create a new session.")
        self._entered = True
        start = time.perf_counter()
        try:
            self._fallback = self._try_protect()
            if self._file is None:
                self._file = self._resources.enter_context(self.path.open("rb", buffering=0))
            self._stamp = self._source_stamp()
            self._size = os.fstat(self._file.fileno()).st_size
            self._valid = True
            self.digest = self._hash()
            self.open_metrics = self._metrics("full-open", start, self._size)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self._valid = False
        self._resources.close()

    def _try_protect(self):
        if os.name != "nt":
            return "Windows file protection unavailable"
        # Request GENERIC_READ and FILE_SHARE_READ only. Existing writers and
        # delete handles conflict with the request, even on fallback volumes.
        try:
            handle = _open_handle(self.path, 0x80000000, 1)
        except OSError as error:
            if error.winerror in (32, 33):
                raise ValueError("Recording in use for writing or replacement. Finish recording first.") from error
            if error.winerror not in (1, 5, 50, 120):
                raise
            return f"Read protection unavailable (Windows error {error.winerror})"
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            kernel.CloseHandle(handle)
            raise
        try:
            self._file = self._resources.enter_context(os.fdopen(fd, "rb", buffering=0))
        except BaseException:
            os.close(fd)
            raise
        if not _local_ntfs(self.path):
            return "Source is outside a supported local NTFS filesystem"
        # Keep ancestors open with FILE_LIST_DIRECTORY, read/write sharing,
        # and no delete sharing. This prevents moving a containing directory.
        for parent in self.path.parents:
            try:
                directory = _open_handle(parent, 1, 3, 0x02000000)
            except OSError as error:
                return f"Directory protection unavailable (Windows error {error.winerror})"
            self._resources.callback(kernel.CloseHandle, directory)
        return None

    def _source_stamp(self):
        if os.name == "nt":
            # The CRT and Python path stat may report different Windows inode
            # representations. Compare native handle information when possible.
            return _win_stamp(msvcrt.get_osfhandle(self._file.fileno()))
        return _stat_stamp(os.fstat(self._file.fileno()))

    def _path_stamp(self):
        if os.name == "nt":
            handle = _open_handle(self.path, 0x80, 7)
            try:
                return _win_stamp(handle)
            finally:
                kernel.CloseHandle(handle)
        return _stat_stamp(self.path.stat())

    def check(self):
        if not self._valid:
            raise ValueError("Recording session is no longer verified. Reopen the recording.")
        try:
            if self._stamp == self._source_stamp() == self._path_stamp():
                return
        except (OSError, ValueError) as error:
            self._valid = False
            raise ValueError("Recording protection or access was lost. Stop and check the source.") from error
        self._valid = False
        raise ValueError("Recording changed during the session. Stop and check the source.")

    def _hash(self):
        self.check()
        try:
            self._file.seek(0)
            digest = hashlib.file_digest(self._file, "sha256").hexdigest()
        except OSError:
            self._valid = False
            raise
        self.check()
        return digest

    def _verify_digest(self):
        if self._hash() != self.digest:
            self._valid = False
            raise ValueError("Recording contents changed. Stop and check the source.")

    def _metrics(self, method, start, hashed):
        return {
            "method": method,
            "seconds": time.perf_counter() - start,
            "bytes_hashed": hashed,
            "bytes_avoided": self._size - hashed,
            "fallback_reason": self._fallback,
        }

    def identify(self, final=False):
        start = time.perf_counter()
        if final or self._fallback:
            self._verify_digest()
            method = "full-final" if final else "full-fallback"
            return self.digest, self._metrics(method, start, self._size)
        self.check()
        return self.digest, self._metrics("protected-reuse", start, 0)

    def finish(self):
        """Recheck the source after a reader completes, hashing in fallback mode."""
        if self._fallback:
            start = time.perf_counter()
            self._verify_digest()
            return self._metrics("full-fallback-finish", start, self._size)
        self.check()
        return None
