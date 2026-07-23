from __future__ import annotations

import hashlib

import pytest

from app.infrastructure.fake_provider import FAKE_MP4, ONE_PIXEL_PNG
from app.infrastructure.storage import LocalStorageAdapter, validate_media_content


def test_storage_uses_opaque_names_and_never_exposes_absolute_path(tmp_path):
    storage = LocalStorageAdapter(tmp_path / "storage")
    stored = storage.put("project-id", ONE_PIXEL_PNG, "image/png", ".png")
    assert stored.uri.startswith("local://project-id/")
    assert str(tmp_path) not in stored.uri
    assert storage.create_signed_or_local_url(stored.uri).startswith("/media/project-id/")


def test_storage_checksum_is_content_based(tmp_path):
    storage = LocalStorageAdapter(tmp_path / "storage")
    stored = storage.put("project", ONE_PIXEL_PNG, "image/png", ".png")
    assert stored.checksum == hashlib.sha256(ONE_PIXEL_PNG).hexdigest()
    assert storage.get(stored.uri) == ONE_PIXEL_PNG


@pytest.mark.parametrize("uri", ["local://../outside", "local://C:/outside", "https://example.invalid/file"])
def test_storage_rejects_uri_escape_attempts(tmp_path, uri):
    storage = LocalStorageAdapter(tmp_path / "storage")
    with pytest.raises(ValueError):
        storage.exists(uri)


def test_storage_delete_missing_is_idempotent(tmp_path):
    storage = LocalStorageAdapter(tmp_path / "storage")
    storage.delete("local://missing/file.png")


@pytest.mark.parametrize(
    ("content", "mime", "valid"),
    [(ONE_PIXEL_PNG, "image/png", True), (FAKE_MP4, "video/mp4", True), (b"not png", "image/png", False)],
)
def test_media_signature_validation(content, mime, valid):
    if valid:
        validate_media_content(content, mime)
    else:
        with pytest.raises(ValueError):
            validate_media_content(content, mime)
