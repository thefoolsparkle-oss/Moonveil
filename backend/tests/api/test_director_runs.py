from __future__ import annotations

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
        assert client.post(f"/director/runs/{run.json()['id']}/confirm-generation", json={"job": {"project_id": project["id"], "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "director-confirm-0002", "prompt": "A keyframe"}}).status_code == 400
