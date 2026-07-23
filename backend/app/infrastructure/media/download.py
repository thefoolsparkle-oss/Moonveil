from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

import httpx

from app.domain.providers.contracts import ProviderError


class SafeMediaDownloader:
    """Downloads an expiring provider URL without ever persisting that URL."""

    def __init__(self, client: httpx.Client | None = None, max_bytes: int = 100 * 1024 * 1024, timeout_seconds: float = 30):
        self.client = client or httpx.Client(follow_redirects=False, timeout=timeout_seconds)
        self.max_bytes = max_bytes

    @staticmethod
    def _assert_safe_url(url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ProviderError("unsafe_output_url", "provider output URL must use public HTTPS")
        try:
            addresses = {entry[4][0] for entry in socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)}
        except socket.gaierror as exc:
            raise ProviderError("output_url_unresolvable", "provider output URL cannot be resolved", retryable=True) from exc
        for address in addresses:
            candidate = ipaddress.ip_address(address)
            if not candidate.is_global:
                raise ProviderError("unsafe_output_url", "provider output URL resolved to a non-public address")

    def download(self, url: str) -> tuple[bytes, str]:
        self._assert_safe_url(url)
        with self.client.stream("GET", url, headers={"Accept": "image/*,video/*"}) as response:
            if response.status_code != 200:
                raise ProviderError("output_download_failed", "provider output download failed", retryable=response.status_code >= 500)
            mime_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
            if mime_type not in {"image/png", "image/jpeg", "image/webp", "video/mp4"}:
                raise ProviderError("unexpected_output_media_type", "provider output has an unsupported media type")
            declared = response.headers.get("content-length")
            if declared and int(declared) > self.max_bytes:
                raise ProviderError("output_too_large", "provider output exceeds the configured size limit")
            chunks, total = [], 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > self.max_bytes:
                    raise ProviderError("output_too_large", "provider output exceeds the configured size limit")
                chunks.append(chunk)
        return b"".join(chunks), mime_type
