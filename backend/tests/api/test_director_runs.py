from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.main import create_app


def test_director_plan_uses_validated_canvas_context_and_persists_audit(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Director"}).json()
        canvas = client.post(f"/projects/{project['id']}/canvases", json={"name": "Board", "document": {"nodes": [{"id": "note", "type": "NoteNode"}], "edges": []}}).json()
        run = client.post("/director/runs", json={"project_id": project["id"], "canvas_id": canvas["id"], "selected_node_ids": ["note"], "message": "Generate a keyframe"})
        assert run.status_code == 201 and run.json()["status"] == "awaiting_confirmation"
        assert run.json()["plan"]["required_skills"] == ["generate_image"]
        assert run.json()["plan"]["required_tools"] == ["create_generation_job"]
        steps = client.get(f"/director/runs/{run.json()['id']}/steps").json()
        tools = client.get(f"/director/runs/{run.json()['id']}/tool-calls").json()
        assert len(steps) == 2 and len(tools) == 2
        confirmed = client.post(f"/director/runs/{run.json()['id']}/confirm-generation", json={"job": {"project_id": project["id"], "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "director-confirm-0001", "prompt": "A keyframe"}})
        assert confirmed.status_code == 201
        assert client.get(f"/director/runs/{run.json()['id']}").json()["status"] == "executing"
        for _ in range(30):
            if client.get(f"/generation-jobs/{confirmed.json()['id']}").json()["status"] == "succeeded":
                break
            time.sleep(0.02)
        reviewed = client.post(f"/director/runs/{run.json()['id']}/review")
        assert reviewed.status_code == 200 and reviewed.json()["status"] == "succeeded"
        assert any(step["kind"] == "review_generation" for step in client.get(f"/director/runs/{run.json()['id']}/steps").json())
        assert client.post(f"/director/runs/{run.json()['id']}/confirm-generation", json={"job": {"project_id": project["id"], "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "director-confirm-0002", "prompt": "A keyframe"}}).status_code == 400


def test_director_cancel_and_retry_create_a_new_durable_run(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Director cancel"}).json()
        run = client.post("/director/runs", json={"project_id": project["id"], "message": "Generate a keyframe"}).json()
        cancelled = client.post(f"/director/runs/{run['id']}/cancel")
        assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
        assert client.post(f"/director/runs/{run['id']}/cancel").json()["status"] == "cancelled"
        retry = client.post(f"/director/runs/{run['id']}/retry")
        assert retry.status_code == 201 and retry.json()["status"] == "awaiting_confirmation"
        assert retry.json()["plan"]["retry_of_run_id"] == run["id"]
