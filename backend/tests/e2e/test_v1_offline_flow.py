from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.main import create_app


def _wait_for_job(client: TestClient, job_id: str) -> dict:
    for _ in range(40):
        job = client.get(f"/generation-jobs/{job_id}").json()
        if job["status"] in {"succeeded", "failed", "cancelled"}:
            return job
        time.sleep(0.02)
    raise AssertionError("generation job did not reach a terminal state")


def test_v1_offline_project_flow(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Offline v1"}).json()
        project_id = project["id"]
        script = client.post(f"/projects/{project_id}/scripts", json={"title": "Opening", "content": "CHARACTER: Nova\nSCENE: Observatory\nPROP: Compass\n\nNova opens the compass."}).json()
        version = client.get(f"/scripts/{script['id']}/versions").json()[0]
        candidates = client.post(f"/projects/{project_id}/scripts/{script['id']}/versions/{version['id']}/extract-candidates").json()
        assert candidates
        entity_candidates = [item for item in candidates if item["kind"] in {"character", "scene", "prop"}]
        assert entity_candidates and all(client.post(f"/script-candidates/{item['id']}/confirm").status_code == 200 for item in entity_candidates)
        shots = client.post(f"/projects/{project_id}/scripts/compile-shots", json={"version_id": version["id"]}).json()
        assert shots
        canvas = client.post(f"/projects/{project_id}/canvases", json={"name": "Board", "document": {"nodes": [{"id": "note", "type": "NoteNode", "label": "Opening"}], "edges": []}}).json()
        image = client.post("/generation-jobs", json={"project_id": project_id, "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "offline-v1-image", "prompt": "observatory at night"}).json()
        assert _wait_for_job(client, image["id"])["status"] == "succeeded"
        narration = client.post("/generation-jobs", json={"project_id": project_id, "model_id": "fake-tts-v1", "capability": "tts", "idempotency_key": "offline-v1-tts", "prompt": "Nova enters the observatory."}).json()
        assert _wait_for_job(client, narration["id"])["status"] == "succeeded"
        director = client.post("/director/runs", json={"project_id": project_id, "canvas_id": canvas["id"], "selected_node_ids": ["note"], "message": "Generate a keyframe"}).json()
        directed = client.post(f"/director/runs/{director['id']}/confirm-generation", json={"job": {"project_id": project_id, "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "offline-v1-director", "prompt": "keyframe"}}).json()
        assert _wait_for_job(client, directed["id"])["status"] == "succeeded"
        assert client.post(f"/director/runs/{director['id']}/review").json()["status"] == "succeeded"
        report = client.post(f"/shots/{shots[0]['id']}/continuity-reports")
        assert report.status_code == 201 and report.json()["report"]["selected_versions_modified"] is False
        asset = client.get(f"/projects/{project_id}/assets").json()[0]
        asset_version = client.get(f"/assets/{asset['id']}/versions").json()[0]
        timeline = client.post(f"/projects/{project_id}/timelines", json={"name": "Cut"}).json()
        track = client.post(f"/timelines/{timeline['id']}/tracks", json={"kind": "video", "position": 0}).json()
        assert client.post(f"/timeline-tracks/{track['id']}/clips", json={"asset_version_id": asset_version["id"], "position_seconds": 0, "out_seconds": 1}).status_code == 201
        audio_asset = next(item for item in client.get(f"/projects/{project_id}/assets").json() if item["asset_type"] == "audio")
        audio_version = client.get(f"/assets/{audio_asset['id']}/versions").json()[0]
        audio_track = client.post(f"/timelines/{timeline['id']}/tracks", json={"kind": "audio", "position": 1}).json()
        assert client.post(f"/timeline-tracks/{audio_track['id']}/clips", json={"asset_version_id": audio_version["id"], "position_seconds": 0, "out_seconds": 1}).status_code == 201
        assert client.post(f"/timeline-tracks/{audio_track['id']}/clips", json={"asset_version_id": asset_version["id"], "position_seconds": 1, "out_seconds": 2}).status_code == 400
        export = client.post(f"/timelines/{timeline['id']}/exports", json={"output_format": "mp4"}).json()
        assert "ready" in client.get(f"/exports/{export['id']}/preflight").json()
