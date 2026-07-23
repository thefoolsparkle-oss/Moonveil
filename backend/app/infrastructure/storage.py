from __future__ import annotations

import hashlib
import mimetypes
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StoredFile:
    uri: str
    checksum: str
    file_size: int
    mime_type: str


class LocalStorageAdapter:
    """Filesystem adapter; only opaque UUID names are ever written to disk."""

    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, project_id: str, content: bytes, mime_type: str, suffix: str = "") -> StoredFile:
        if not mime_type or "/" not in mime_type:
            raise ValueError("a valid MIME type is required")
        if not content:
            raise ValueError("cannot store an empty file")
        safe_suffix = "".join(ch for ch in suffix if ch.isalnum() or ch == ".")[:12]
        relative = Path(project_id) / f"{uuid.uuid4().hex}{safe_suffix}"
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return StoredFile(
            uri=f"local://{relative.as_posix()}",
            checksum=hashlib.sha256(content).hexdigest(),
            file_size=len(content),
            mime_type=mime_type,
        )

    def allocate_path(self, project_id: str, suffix: str) -> tuple[Path, str]:
        """Reserve a non-user-controlled local path for a streaming producer."""
        safe_suffix = "".join(ch for ch in suffix if ch.isalnum() or ch == ".")[:12]
        relative = Path(project_id) / f"{uuid.uuid4().hex}{safe_suffix}"
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        return target, f"local://{relative.as_posix()}"

    def describe_file(self, uri: str, mime_type: str) -> StoredFile:
        """Record a file written through ``allocate_path`` without copying it."""
        path = self._path(uri)
        if not path.is_file() or path.stat().st_size <= 0:
            raise ValueError("stored file is missing or empty")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return StoredFile(uri=uri, checksum=digest.hexdigest(), file_size=path.stat().st_size, mime_type=mime_type)

    def get(self, uri: str) -> bytes:
        return self._path(uri).read_bytes()

    def delete(self, uri: str) -> None:
        path = self._path(uri)
        if path.exists():
            path.unlink()

    def exists(self, uri: str) -> bool:
        return self._path(uri).exists()

    def create_signed_or_local_url(self, uri: str) -> str:
        return "/media/" + uri.removeprefix("local://")

    def _path(self, uri: str) -> Path:
        if not uri.startswith("local://"):
            raise ValueError("unsupported storage URI")
        candidate = (self.root / uri.removeprefix("local://")).resolve()
        if self.root.resolve() not in candidate.parents:
            raise ValueError("invalid storage URI")
        return candidate


def suffix_for_mime(mime_type: str) -> str:
    return mimetypes.guess_extension(mime_type) or ""


def validate_media_content(content: bytes, mime_type: str) -> None:
    """Reject obvious MIME spoofing without parsing arbitrary media files."""
    signatures = {
        "image/png": lambda value: value.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/jpeg": lambda value: value.startswith(b"\xff\xd8\xff"),
        "image/webp": lambda value: value.startswith(b"RIFF") and value[8:12] == b"WEBP",
        "video/mp4": lambda value: len(value) >= 12 and value[4:8] == b"ftyp",
        "audio/wav": lambda value: len(value) >= 12 and value.startswith(b"RIFF") and value[8:12] == b"WAVE",
    }
    if mime_type not in signatures:
        raise ValueError("unsupported media MIME type")
    if not content:
        raise ValueError("media file is empty")
    if not signatures[mime_type](content):
        raise ValueError("media content does not match declared MIME type")
