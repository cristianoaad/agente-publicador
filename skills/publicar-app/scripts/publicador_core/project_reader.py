# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Bounded, read-only snapshots of explicitly authorized project directories.

The fingerprint describes the permitted scan, not every file in the project.
Sensitive files are recorded by relative name only; their contents are never read.
This reader is a defense in depth boundary, not an operating-system sandbox.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import BinaryIO

_TEXT_SUFFIXES = frozenset(
    {".json", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".html", ".css", ".yaml", ".yml"}
)
_LOCK_NAMES = frozenset({"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock"})
_IGNORED_DIRECTORIES = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        ".next",
        "out",
        "dist",
        "build",
        "coverage",
        ".venv",
        "venv",
        ".tools",
        ".cache",
        ".turbo",
        ".vercel",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".ssh",
        ".aws",
        ".azure",
        ".gcloud",
        ".codex",
        ".claude",
    }
)
_SENSITIVE_NAMES = frozenset(
    {
        ".npmrc",
        ".netrc",
        "_netrc",
        ".pypirc",
        ".git-credentials",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
        "credentials.json",
        "secrets.json",
        "token.json",
        "tokens.json",
        "service-account.json",
        "service_account.json",
    }
)
_SENSITIVE_SUFFIXES = frozenset(
    {".pem", ".key", ".p12", ".pfx", ".crt", ".cer", ".der", ".jks", ".keystore", ".kdbx"}
)
_SAFE_ERRORS = {
    "PROJECT_NOT_FOUND": "The selected project directory does not exist.",
    "PATH_NOT_ALLOWED": "The selected path is not permitted by the reader policy.",
    "IO_ERROR": "The project could not be read safely.",
}


@dataclass(frozen=True)
class ReaderLimits:
    max_files: int = 1000
    max_entries: int = 10000
    max_file_bytes: int = 524288
    max_total_bytes: int = 8388608
    max_depth: int = 32

    def __post_init__(self) -> None:
        for value in (self.max_files, self.max_entries, self.max_file_bytes, self.max_total_bytes):
            if type(value) is not int or value <= 0:
                raise ValueError("Reader limits must be positive integers.")
        if type(self.max_depth) is not int or self.max_depth < 0:
            raise ValueError("Reader depth must be a non-negative integer.")


@dataclass(frozen=True)
class ProjectSnapshot:
    files: dict[str, str]
    observed_paths: tuple[str, ...]
    skipped: dict[str, int]
    complete: bool
    fingerprint: str
    bytes_read: int


class ReaderError(Exception):
    """A public error with a fixed message, never a raw OS error or path."""

    def __init__(self, code: str) -> None:
        self.code = code if code in _SAFE_ERRORS else "IO_ERROR"
        super().__init__(_SAFE_ERRORS[self.code])


@dataclass
class _Scan:
    files: dict[str, str] = field(default_factory=dict)
    observed: list[str] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)
    complete: bool = True
    entries: int = 0
    bytes_read: int = 0
    stop: bool = False

    def skip(self, reason: str, *, incomplete: bool = False) -> None:
        self.skipped[reason] = self.skipped.get(reason, 0) + 1
        if incomplete:
            self.complete = False


def _is_link(metadata: os.stat_result) -> bool:
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def _identity(metadata: os.stat_result) -> tuple[int, int, int, int, int]:
    # Python 3.12's Windows stat/fstat disagree about deprecated st_ctime semantics.
    # Birth time is consistent across the two APIs; mtime still detects writes.
    change_marker = (
        getattr(metadata, "st_birthtime_ns", 0) if os.name == "nt" else metadata.st_ctime_ns
    )
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_size,
        metadata.st_mtime_ns,
        change_marker,
    )


def _validate_path_text(value: str) -> None:
    if not value or "\x00" in value or value.startswith(("\\\\", "//")):
        raise ReaderError("PATH_NOT_ALLOWED")
    if ".." in value.replace("\\", "/").split("/"):
        raise ReaderError("PATH_NOT_ALLOWED")
    # A single drive delimiter is allowed only on Windows, never an ADS suffix.
    remainder = value
    if os.name == "nt" and len(value) > 1 and value[0].isalpha() and value[1] == ":":
        if len(value) < 3 or value[2] not in "\\/":
            raise ReaderError("PATH_NOT_ALLOWED")
        remainder = value[2:]
    if ":" in remainder:
        raise ReaderError("PATH_NOT_ALLOWED")
    if any(ord(character) < 32 for character in value):
        raise ReaderError("PATH_NOT_ALLOWED")
    if os.name == "nt" and PureWindowsPath(value).root and not Path(value).is_absolute():
        raise ReaderError("PATH_NOT_ALLOWED")
    if os.name == "nt":
        for component in remainder.replace("\\", "/").split("/"):
            if component and component != "." and _unsafe_windows_name(component):
                raise ReaderError("PATH_NOT_ALLOWED")


def _unsafe_windows_name(name: str) -> bool:
    stem = name.split(".", 1)[0].upper()
    reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    reserved.update(f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10))
    return (
        name.endswith((" ", "."))
        or any(character in name for character in '<>"|?*:')
        or stem in reserved
    )


def _check_chain(path: Path, *, missing_code: str = "IO_ERROR") -> None:
    """Check every existing component without resolving any link."""
    for component in (*reversed(path.parents), path):
        try:
            metadata = component.lstat()
        except FileNotFoundError:
            raise ReaderError(missing_code) from None
        except OSError:
            raise ReaderError("IO_ERROR") from None
        if _is_link(metadata):
            raise ReaderError("PATH_NOT_ALLOWED")


def _is_sensitive(name: str) -> bool:
    lowered = name.lower()
    return (
        lowered.startswith(".env")
        or lowered in _SENSITIVE_NAMES
        or Path(lowered).suffix in _SENSITIVE_SUFFIXES
        or lowered.endswith(("-credentials.json", "_credentials.json"))
        or lowered.startswith(("service-account", "service_account"))
    )


def _windows_handle_path(handle: int) -> Path:
    """Use native volume paths; DOS drive lookup may require excess privileges."""
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    resolve = kernel.GetFinalPathNameByHandleW
    resolve.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    resolve.restype = wintypes.DWORD
    volume_name_nt = 2
    length = resolve(handle, None, 0, volume_name_nt)
    if not length or length > 32768:
        raise ReaderError("IO_ERROR")
    buffer = ctypes.create_unicode_buffer(length + 1)
    written = resolve(handle, buffer, len(buffer), volume_name_nt)
    if not written or written >= len(buffer):
        raise ReaderError("IO_ERROR")
    result = buffer.value
    if result.lower().startswith(("\\device\\mup\\", "\\device\\lanmanredirector\\")):
        raise ReaderError("PATH_NOT_ALLOWED")
    return Path(result)


def _windows_directory_path(directory: Path) -> Path:
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    # Read metadata only; open the directory itself rather than following a reparse point.
    handle = create(str(directory), 0x80, 7, None, 3, 0x02000000 | 0x00200000, None)
    if handle is None or handle == ctypes.c_void_p(-1).value:
        raise ReaderError("IO_ERROR")
    try:
        return _windows_handle_path(handle)
    finally:
        close(handle)


def _windows_file_path(stream: BinaryIO) -> Path:
    import msvcrt

    return _windows_handle_path(msvcrt.get_osfhandle(stream.fileno()))


class ProjectReader:
    def __init__(self, allowed_root: Path, limits: ReaderLimits | None = None) -> None:
        _validate_path_text(str(allowed_root))
        self.allowed_root = Path(os.path.abspath(allowed_root))
        self.limits = limits or ReaderLimits()
        _check_chain(self.allowed_root, missing_code="PROJECT_NOT_FOUND")
        if not self.allowed_root.is_dir():
            raise ReaderError("PATH_NOT_ALLOWED")
        self._native_root = _windows_directory_path(self.allowed_root) if os.name == "nt" else None

    def read(self, project_path: str) -> ProjectSnapshot:
        _validate_path_text(project_path)
        candidate = Path(project_path)
        project = Path(
            os.path.abspath(candidate if candidate.is_absolute() else self.allowed_root / candidate)
        )
        self._require_inside(project)
        _check_chain(project, missing_code="PROJECT_NOT_FOUND")
        if not project.is_dir():
            raise ReaderError("PATH_NOT_ALLOWED")
        scan = _Scan()
        self._walk(project, project, 0, scan)
        _check_chain(project)
        observed = tuple(sorted(scan.observed))
        files = dict(sorted(scan.files.items()))
        skipped = dict(sorted(scan.skipped.items()))
        encoded = json.dumps(
            {
                "version": 1,
                "files": files,
                "observed": observed,
                "skipped": skipped,
                "complete": scan.complete,
                "bytes_read": scan.bytes_read,
            },
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return ProjectSnapshot(
            files=files,
            observed_paths=observed,
            skipped=skipped,
            complete=scan.complete,
            fingerprint=hashlib.sha256(encoded).hexdigest(),
            bytes_read=scan.bytes_read,
        )

    def _require_inside(self, path: Path) -> None:
        try:
            path.relative_to(self.allowed_root)
        except ValueError:
            raise ReaderError("PATH_NOT_ALLOWED") from None

    def _walk(self, directory: Path, project: Path, depth: int, scan: _Scan) -> None:
        try:
            _check_chain(directory)
            entries: list[os.DirEntry[str]] = []
            remaining = self.limits.max_entries - scan.entries
            with os.scandir(directory) as iterator:
                for entry in iterator:
                    if len(entries) >= remaining:
                        # Do not return an arbitrary subset from an over-limit directory.
                        scan.skip("entry_count_limit", incomplete=True)
                        scan.stop = True
                        return
                    entries.append(entry)
            scan.entries += len(entries)
        except (OSError, ReaderError):
            if directory == project:
                raise ReaderError("IO_ERROR") from None
            scan.skip("unreadable_directory", incomplete=True)
            return
        for entry in sorted(entries, key=lambda item: item.name):
            if scan.stop:
                return
            path = directory / entry.name
            relative = path.relative_to(project).as_posix()
            if (
                ":" in entry.name
                or "\\" in entry.name
                or any(ord(character) < 32 for character in entry.name)
                or (os.name == "nt" and _unsafe_windows_name(entry.name))
            ):
                scan.skip("disallowed_name", incomplete=True)
                continue
            try:
                metadata = path.lstat()
            except OSError:
                scan.skip("unreadable_entry", incomplete=True)
                continue
            if _is_link(metadata):
                scan.skip("linked_entry", incomplete=True)
                continue
            if stat.S_ISDIR(metadata.st_mode):
                scan.observed.append(relative + "/")
                if _is_sensitive(entry.name):
                    scan.skip("sensitive_directory")
                elif entry.name.lower() in _IGNORED_DIRECTORIES:
                    scan.skip("ignored_directory")
                elif depth >= self.limits.max_depth:
                    scan.skip("depth_limit", incomplete=True)
                else:
                    self._walk(path, project, depth + 1, scan)
            elif stat.S_ISREG(metadata.st_mode):
                scan.observed.append(relative)
                if metadata.st_nlink > 1:
                    scan.skip("linked_entry", incomplete=True)
                elif _is_sensitive(entry.name):
                    scan.skip("sensitive_file")
                elif path.suffix.lower() not in _TEXT_SUFFIXES and entry.name not in _LOCK_NAMES:
                    scan.skip("unsupported_extension")
                elif len(scan.files) >= self.limits.max_files:
                    scan.skip("file_count_limit", incomplete=True)
                else:
                    self._read_file(path, relative, metadata, scan)
            else:
                scan.skip("non_regular_file", incomplete=True)

    def _read_file(self, path: Path, relative: str, before: os.stat_result, scan: _Scan) -> None:
        if before.st_size > self.limits.max_file_bytes:
            scan.skip("file_size_limit", incomplete=True)
            return
        if before.st_size > self.limits.max_total_bytes - scan.bytes_read:
            scan.skip("total_bytes_limit", incomplete=True)
            return
        try:
            _check_chain(path)
            with path.open("rb") as stream:
                opened = os.fstat(stream.fileno())
                if (
                    not stat.S_ISREG(opened.st_mode)
                    or opened.st_nlink > 1
                    or _identity(opened) != _identity(before)
                ):
                    scan.skip("changed_file", incomplete=True)
                    return
                if self._native_root is not None:
                    try:
                        _windows_file_path(stream).relative_to(self._native_root)
                    except ValueError:
                        raise ReaderError("PATH_NOT_ALLOWED") from None
                # Read only the size already authorized; growth is detected by fstat.
                content = stream.read(before.st_size)
                scan.bytes_read += len(content)
                after = os.fstat(stream.fileno())
            _check_chain(path)
            current = path.lstat()
            if (
                len(content) != before.st_size
                or _identity(before) != _identity(after)
                or _identity(before) != _identity(current)
                or current.st_nlink > 1
            ):
                scan.skip("changed_file", incomplete=True)
                return
            try:
                decoded = content.decode("utf-8-sig")
            except UnicodeDecodeError:
                scan.skip("invalid_text", incomplete=True)
                return
            if "\x00" in decoded:
                scan.skip("invalid_text", incomplete=True)
                return
            scan.files[relative] = decoded
        except (OSError, ReaderError):
            scan.skip("unreadable_file", incomplete=True)
