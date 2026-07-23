from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


class SecretStoreError(RuntimeError):
    pass


@dataclass(frozen=True)
class SecretMetadata:
    secret_ref: str
    secret_type: str
    masked_value: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SecretStore(Protocol):
    def set_secret(self, secret_ref: str, value: str, secret_type: str = "api_key") -> SecretMetadata: ...
    def get_secret(self, secret_ref: str) -> str: ...
    def delete_secret(self, secret_ref: str) -> None: ...
    def exists(self, secret_ref: str) -> bool: ...
    def list_metadata(self) -> list[SecretMetadata]: ...


def mask_secret(value: str) -> str:
    return "****" if len(value) <= 4 else f"****{value[-4:]}"
