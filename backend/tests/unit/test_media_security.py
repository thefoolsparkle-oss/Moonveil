from __future__ import annotations

import pytest

from app.domain.providers.contracts import ProviderError
from app.infrastructure.media.download import SafeMediaDownloader
from app.infrastructure.media.probe import MediaProbe, MediaProbeUnavailable


def test_downloader_rejects_loopback_without_a_request(monkeypatch):
    monkeypatch.setattr("socket.getaddrinfo", lambda *args, **kwargs: [(None, None, None, None, ("127.0.0.1", 443))])
    with pytest.raises(ProviderError, match="non-public"):
        SafeMediaDownloader._assert_safe_url("https://provider-output.example/file.png")


def test_missing_ffprobe_is_explicit(monkeypatch):
    monkeypatch.setattr("app.infrastructure.media.probe.shutil.which", lambda _: None)
    with pytest.raises(MediaProbeUnavailable):
        MediaProbe().probe_video(__file__)
