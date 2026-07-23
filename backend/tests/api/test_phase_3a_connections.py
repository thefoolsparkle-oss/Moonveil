from __future__ import annotations

from fastapi.testclient import TestClient

from app.infrastructure.secrets.stores import InMemorySecretStore
from app.main import create_app


def test_connection_credential_is_write_only_and_offline_test(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root, secret_store=InMemorySecretStore())) as client:
        provider = client.get("/providers").json()[0]
        created = client.post("/provider-connections", json={"provider_definition_id": provider["id"], "name": "local", "base_url": "https://ark.example.test"})
        assert created.status_code == 201
        connection = created.json()
        saved = client.post(f"/provider-connections/{connection['id']}/credential", json={"secret": "never-return-this"})
        assert saved.status_code == 204 and "never-return-this" not in saved.text
        read = client.get(f"/provider-connections/{connection['id']}").json()
        assert "secret" not in read and read["status"] == "configured"
        tested = client.post(f"/provider-connections/{connection['id']}/test").json()
        assert tested == {"status": "ready_for_live_test", "remote_test_performed": False, "last_error_code": None}
