from __future__ import annotations

from fastapi.testclient import TestClient

from app.infrastructure.fake_provider import ONE_PIXEL_PNG
from app.infrastructure.models import GenerationJob, ModelDefinition
from app.main import create_app


def client_for(session_factory, storage):
    return TestClient(create_app(session_factory, storage.root))


def create_project(client, name="API Project"):
    response = client.post("/projects", json={"name": name})
    assert response.status_code == 201
    return response.json()


def test_health_ready_and_validation_error_envelope(session_factory, storage):
    with client_for(session_factory, storage) as client:
        health = client.get("/health", headers={"X-Request-ID": "request-1"})
        assert health.status_code == 200 and health.headers["X-Request-ID"] == "request-1"
        assert client.get("/ready").status_code == 200
        invalid = client.post("/projects", json={"name": ""})
        assert invalid.status_code == 422
        assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"


def test_project_pagination_not_found_and_stable_business_errors(session_factory, storage):
    with client_for(session_factory, storage) as client:
        create_project(client, "One"); create_project(client, "Two")
        assert len(client.get("/projects?limit=1&offset=0").json()) == 1
        missing = client.get("/projects/missing")
        assert missing.status_code == 404 and missing.json()["error"]["code"] == "NOT_FOUND"
        assert client.get("/projects?limit=101").status_code == 422


def test_upload_validates_signature_size_and_hides_absolute_paths(session_factory, storage):
    with client_for(session_factory, storage) as client:
        project = create_project(client)
        spoofed = client.post(f"/projects/{project['id']}/assets/upload", files={"file": ("image.png", b"not-an-image", "image/png")})
        assert spoofed.status_code == 400
        uploaded = client.post(f"/projects/{project['id']}/assets/upload", files={"file": ("../../character.png", ONE_PIXEL_PNG, "image/png")})
        assert uploaded.status_code == 201
        assert not any(prefix in uploaded.json()["storage_uri"] for prefix in ["E:\\", "C:\\", "/home/"])


def test_job_idempotency_conflict_and_project_input_isolation(session_factory, storage):
    with client_for(session_factory, storage) as client:
        first, second = create_project(client, "First"), create_project(client, "Second")
        model = client.get("/models?capability=text_to_image").json()[0]
        payload = {"project_id": first["id"], "model_id": model["id"], "capability": "text_to_image", "idempotency_key": "same-key-0001", "prompt": "rain"}
        created = client.post("/generation-jobs", json=payload)
        assert created.status_code == 201
        assert client.post("/generation-jobs", json=payload).json()["id"] == created.json()["id"]
        changed = client.post("/generation-jobs", json={**payload, "prompt": "sun"})
        assert changed.status_code == 409 and changed.json()["error"]["code"] == "CONFLICT"
        upload = client.post(f"/projects/{second['id']}/assets/upload", files={"file": ("ref.png", ONE_PIXEL_PNG, "image/png")}).json()
        foreign = client.post("/generation-jobs", json={**payload, "idempotency_key": "foreign-key-0001", "reference_asset_version_ids": [upload["id"]]})
        assert foreign.status_code == 400


def test_disabled_model_and_capability_are_rejected(session_factory, storage):
    with session_factory() as session:
        session.get(ModelDefinition, "fake-image-v1").enabled = False
        session.commit()
    with client_for(session_factory, storage) as client:
        project = create_project(client)
        response = client.post("/generation-jobs", json={"project_id": project["id"], "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "disabled-model-0001", "prompt": "moon"})
        assert response.status_code == 400


def test_cancel_is_idempotent_and_terminal_job_cannot_retry(session_factory, storage):
    with client_for(session_factory, storage) as client:
        project = create_project(client)
        with session_factory() as session:
            job = GenerationJob(project_id=project["id"], provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="cancel-key-0001", input_snapshot={"prompt": "wait", "reference_asset_version_ids": []}, parameter_snapshot={"aspect_ratio": "1:1"})
            session.add(job); session.commit()
        assert client.post(f"/generation-jobs/{job.id}/cancel").status_code == 200
        assert client.post(f"/generation-jobs/{job.id}/cancel").status_code == 200
        assert client.post(f"/generation-jobs/{job.id}/retry").status_code == 400
