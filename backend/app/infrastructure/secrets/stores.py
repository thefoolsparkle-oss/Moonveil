from __future__ import annotations

import os
from datetime import datetime, timezone

from app.domain.providers.secrets import SecretMetadata, SecretStoreError, mask_secret


class InMemorySecretStore:
    """Test-only store. It is intentionally never selected as a production default."""

    def __init__(self):
        self._values: dict[str, tuple[str, str, datetime]] = {}

    def set_secret(self, secret_ref: str, value: str, secret_type: str = "api_key") -> SecretMetadata:
        if not value.strip():
            raise SecretStoreError("secret value is required")
        now = datetime.now(timezone.utc)
        self._values[secret_ref] = (value, secret_type, now)
        return SecretMetadata(secret_ref, secret_type, mask_secret(value), now, now)

    def get_secret(self, secret_ref: str) -> str:
        try:
            return self._values[secret_ref][0]
        except KeyError as exc:
            raise SecretStoreError("secret is not configured") from exc

    def delete_secret(self, secret_ref: str) -> None:
        self._values.pop(secret_ref, None)

    def exists(self, secret_ref: str) -> bool:
        return secret_ref in self._values

    def list_metadata(self) -> list[SecretMetadata]:
        return [SecretMetadata(ref, kind, mask_secret(value), created, created) for ref, (value, kind, created) in self._values.items()]


class EnvironmentSecretStore:
    """Read-only store for server/CI environment variables."""

    def _name(self, secret_ref: str) -> str:
        return secret_ref.removeprefix("env://")

    def set_secret(self, secret_ref: str, value: str, secret_type: str = "api_key") -> SecretMetadata:
        raise SecretStoreError("environment secrets are read-only")

    def get_secret(self, secret_ref: str) -> str:
        value = os.getenv(self._name(secret_ref))
        if not value:
            raise SecretStoreError("secret is not configured")
        return value

    def delete_secret(self, secret_ref: str) -> None:
        raise SecretStoreError("environment secrets are read-only")

    def exists(self, secret_ref: str) -> bool:
        return bool(os.getenv(self._name(secret_ref)))

    def list_metadata(self) -> list[SecretMetadata]:
        return []


class OSKeyringSecretStore:
    """Windows/local development adapter. It never falls back to a file."""

    service_name = "moonveil"

    def _keyring(self):
        try:
            import keyring
        except ImportError as exc:
            raise SecretStoreError("OS keyring backend is unavailable") from exc
        return keyring

    def set_secret(self, secret_ref: str, value: str, secret_type: str = "api_key") -> SecretMetadata:
        if not value.strip():
            raise SecretStoreError("secret value is required")
        try:
            self._keyring().set_password(self.service_name, secret_ref, value)
        except Exception as exc:
            raise SecretStoreError("OS keyring backend is unavailable") from exc
        now = datetime.now(timezone.utc)
        return SecretMetadata(secret_ref, secret_type, mask_secret(value), now, now)

    def get_secret(self, secret_ref: str) -> str:
        try:
            value = self._keyring().get_password(self.service_name, secret_ref)
        except Exception as exc:
            raise SecretStoreError("OS keyring backend is unavailable") from exc
        if not value:
            raise SecretStoreError("secret is not configured")
        return value

    def delete_secret(self, secret_ref: str) -> None:
        try:
            self._keyring().delete_password(self.service_name, secret_ref)
        except Exception as exc:
            raise SecretStoreError("OS keyring backend is unavailable") from exc

    def exists(self, secret_ref: str) -> bool:
        try:
            return bool(self._keyring().get_password(self.service_name, secret_ref))
        except Exception:
            return False

    def list_metadata(self) -> list[SecretMetadata]:
        # Standard keyring APIs intentionally do not enumerate credentials.
        return []


def secret_store_from_environment():
    mode = os.getenv("MOONVEIL_SECRET_STORE", "keyring" if os.name == "nt" else "environment").lower()
    if mode == "environment":
        return EnvironmentSecretStore()
    if mode == "keyring":
        return OSKeyringSecretStore()
    raise SecretStoreError("unsupported secret store mode")
