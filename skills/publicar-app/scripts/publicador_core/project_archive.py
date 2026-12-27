# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Copy a received project ZIP into a fresh directory, without executing anything.

The archive is untrusted data: entries are validated, filtered and copied byte for
byte. Dependencies, build output, VCS data and .env files are never copied. Error
messages are fixed strings and never echo archive member names.

Standard library only: the plugin ships a copy of this module (scripts/build_plugin.py).
"""

from __future__ import annotations

import io
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

IntakeErrorCode = Literal[
    "INVALID_ARCHIVE",
    "ARCHIVE_TOO_LARGE",
    "TOO_MANY_ENTRIES",
    "UNSAFE_ARCHIVE",
    "EMPTY_ARCHIVE",
    "UPLOAD_EXPIRED",
    "UNKNOWN_UPLOAD",
    "ALREADY_RECEIVED",
    "STORAGE_UNAVAILABLE",
]

_MESSAGES: dict[IntakeErrorCode, str] = {
    "INVALID_ARCHIVE": "O arquivo enviado não é um ZIP válido.",
    "ARCHIVE_TOO_LARGE": (
        "O projeto excede o tamanho aceito. Envie o ZIP sem node_modules, dist ou .git."
    ),
    "TOO_MANY_ENTRIES": (
        "O ZIP tem arquivos demais. Envie o projeto sem node_modules, dist ou .git."
    ),
    "UNSAFE_ARCHIVE": "O ZIP contém caminhos, links ou compressão não aceitos e foi recusado.",
    "EMPTY_ARCHIVE": "O ZIP não contém arquivos de projeto aproveitáveis.",
    "UPLOAD_EXPIRED": "Este link de envio expirou. Peça um novo link na conversa.",
    "UNKNOWN_UPLOAD": "Envio não encontrado. Peça um novo link na conversa.",
    "ALREADY_RECEIVED": "Este link já recebeu um projeto. Peça um novo link para reenviar.",
    "STORAGE_UNAVAILABLE": (
        "Não foi possível guardar ou recuperar o projeto agora. Tente de novo em instantes."
    ),
}

# Directories that hold dependencies, VCS data or build output: never stored.
_SKIPPED_DIRS = frozenset({"node_modules", ".git", ".next", ".vercel", ".turbo", ".svelte-kit"})
_SKIPPED_TOP_DIRS = frozenset({"dist", "build", "out"})
_NOISE = frozenset({"__MACOSX", ".DS_Store", "Thumbs.db"})
_ENV_TEMPLATES = frozenset({".env.example", ".env.sample", ".env.template"})


class IntakeError(Exception):
    def __init__(self, code: IntakeErrorCode) -> None:
        super().__init__(_MESSAGES[code])
        self.code: IntakeErrorCode = code


@dataclass(frozen=True)
class IntakeLimits:
    max_archive_bytes: int = 20 * 1024 * 1024
    max_entries: int = 30_000
    max_files_kept: int = 5_000
    max_file_bytes: int = 5 * 1024 * 1024
    max_total_bytes: int = 50 * 1024 * 1024
    max_ratio: int = 200
    max_path_chars: int = 400
    max_depth: int = 32
    slot_ttl_seconds: int = 30 * 60
    project_ttl_seconds: int = 2 * 60 * 60
    # With shared archives (ADR 034) the project waits for the approval of the diff.
    archived_project_ttl_seconds: int = 24 * 60 * 60


@dataclass(frozen=True)
class IntakeReceipt:
    upload_id: str
    files_stored: int
    bytes_stored: int
    skipped_dependencies_or_build: int
    discarded_env_files: int
    stripped_top_folder: bool


_WINDOWS_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
_WINDOWS_FORBIDDEN = frozenset('<>:"|?*')


def _portable_part(part: str) -> bool:
    """Reject names Windows would reinterpret (devices, streams, trailing dots)."""
    return not (
        any(ch in _WINDOWS_FORBIDDEN or ord(ch) < 32 for ch in part)
        or part.endswith((".", " "))
        or part.split(".", 1)[0].upper().rstrip(" ") in _WINDOWS_RESERVED
    )


def _member_path(info: zipfile.ZipInfo, limits: IntakeLimits) -> PurePosixPath:
    raw = info.filename
    if "\x00" in raw or len(raw) > limits.max_path_chars:
        raise IntakeError("UNSAFE_ARCHIVE")
    name = raw.replace("\\", "/")
    if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
        raise IntakeError("UNSAFE_ARCHIVE")
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if (
        not parts
        or any(p == ".." for p in parts)
        or len(parts) > limits.max_depth
        or not all(_portable_part(p) for p in parts)
    ):
        raise IntakeError("UNSAFE_ARCHIVE")
    return PurePosixPath(*parts)


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = info.external_attr >> 16
    return stat.S_ISLNK(mode)


def _classify(path: PurePosixPath) -> Literal["keep", "skip", "env", "noise"]:
    if any(part in _NOISE for part in path.parts):
        return "noise"
    if any(part in _SKIPPED_DIRS for part in path.parts[:-1]):
        return "skip"
    name = path.name
    if name == ".env" or (name.startswith(".env.") and name not in _ENV_TEMPLATES):
        return "env"
    return "keep"


def _common_top(paths: list[PurePosixPath]) -> str | None:
    tops = {p.parts[0] for p in paths}
    if len(tops) == 1 and all(len(p.parts) > 1 for p in paths):
        return next(iter(tops))
    return None


def extract_project(data: bytes, destination: Path, limits: IntakeLimits) -> IntakeReceipt:
    """Validate and copy allowed members into an empty destination directory."""
    if len(data) > limits.max_archive_bytes:
        raise IntakeError("ARCHIVE_TOO_LARGE")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
        infos = archive.infolist()
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError, EOFError):
        raise IntakeError("INVALID_ARCHIVE") from None
    if len(infos) > limits.max_entries:
        raise IntakeError("TOO_MANY_ENTRIES")

    kept: list[tuple[zipfile.ZipInfo, PurePosixPath]] = []
    skipped = 0
    env_files = 0
    seen: set[str] = set()
    declared_total = 0
    for info in infos:
        path = _member_path(info, limits)
        if info.is_dir():
            continue
        if _is_symlink(info) or info.flag_bits & 0x1:
            raise IntakeError("UNSAFE_ARCHIVE")
        kind = _classify(path)
        if kind == "noise":
            continue
        if kind == "skip":
            skipped += 1
            continue
        if kind == "env":
            env_files += 1
            continue
        key = str(path).casefold()
        if key in seen:
            raise IntakeError("UNSAFE_ARCHIVE")
        seen.add(key)
        if info.file_size > limits.max_file_bytes:
            raise IntakeError("ARCHIVE_TOO_LARGE")
        if info.file_size > 1024 * 1024 and info.file_size > limits.max_ratio * max(
            info.compress_size, 1
        ):
            raise IntakeError("UNSAFE_ARCHIVE")
        declared_total += info.file_size
        if declared_total > limits.max_total_bytes:
            raise IntakeError("ARCHIVE_TOO_LARGE")
        kept.append((info, path))

    top = _common_top([p for _, p in kept]) if kept else None
    stripped = [(i, PurePosixPath(*p.parts[1:])) for i, p in kept] if top else kept
    final: list[tuple[zipfile.ZipInfo, PurePosixPath]] = []
    for info, path in stripped:
        if path.parts[0] in _SKIPPED_TOP_DIRS:
            skipped += 1
        else:
            final.append((info, path))
    if not final:
        raise IntakeError("EMPTY_ARCHIVE")
    if len(final) > limits.max_files_kept:
        raise IntakeError("TOO_MANY_ENTRIES")

    root = destination.resolve()
    written = 0
    for info, path in final:
        target = root.joinpath(*path.parts)
        if root not in target.resolve().parents:
            raise IntakeError("UNSAFE_ARCHIVE")
        target.parent.mkdir(parents=True, exist_ok=True)
        remaining = limits.max_file_bytes
        try:
            with archive.open(info) as source, target.open("xb") as sink:
                while chunk := source.read(64 * 1024):
                    remaining -= len(chunk)
                    written += len(chunk)
                    if remaining < 0 or written > limits.max_total_bytes:
                        raise IntakeError("ARCHIVE_TOO_LARGE")
                    sink.write(chunk)
        except (zipfile.BadZipFile, OSError, EOFError, RuntimeError, ValueError):
            raise IntakeError("INVALID_ARCHIVE") from None
    return IntakeReceipt(
        upload_id="",
        files_stored=len(final),
        bytes_stored=written,
        skipped_dependencies_or_build=skipped,
        discarded_env_files=env_files,
        stripped_top_folder=top is not None,
    )
