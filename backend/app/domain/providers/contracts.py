from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class ProviderError(RuntimeError):
    """A provider error that is safe to persist and return to clients."""

    def __init__(self, code: str, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.code, self.retryable = code, retryable


@dataclass(frozen=True)
class CostEstimate:
    amount: float | None
    currency: str = "USD"
    status: str = "unknown"  # known | unknown
    pricing_snapshot: dict | None = None


@dataclass(frozen=True)
class ProviderSubmission:
    task_id: str
    provider_status: str
    request_id: str | None = None
    output_urls: tuple[str, ...] = ()
    progress: int | None = None
    actual_cost: float | None = None


class GenerationProvider(Protocol):
    def estimate_cost(self, capability: str, parameters: dict) -> CostEstimate: ...
    def submit(self, capability: str, inputs: dict, parameters: dict) -> ProviderSubmission: ...
    def poll(self, task_id: str) -> ProviderSubmission: ...
    def cancel(self, task_id: str) -> None: ...


class RemoteMediaStager(Protocol):
    """Optional adapter for providers that require a remotely reachable image URL."""

    @property
    def available(self) -> bool: ...
    def stage(self, content: bytes, mime_type: str) -> str: ...


class UnavailableRemoteMediaStager:
    available = False

    def stage(self, content: bytes, mime_type: str) -> str:
        raise ProviderError("remote_media_staging_unavailable", "image-to-video is disabled until a secure remote media stager is configured")
