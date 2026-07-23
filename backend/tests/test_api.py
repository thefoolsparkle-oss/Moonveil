from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.infrastructure.database import get_session
from app.infrastructure.models import GenerationJob, Project
from app.main import app


def test_api_vertical_slice_and_idempotency(session_factory, storage, runner):
    def override_session():
        with session_factory() as session: yield session
    app.dependency_overrides[get_session] = override_session
    app.state.storage, app.state.runner = storage, runner
    try:
        client = TestClient(app)
        project = client.post("/projects", json={"name": "API project"}).json()
        project_id = project["id"]
        character = client.post(f"/projects/{project_id}/characters", json={"name": "Nora"})
        assert character.status_code == 201
        assert client.post(f"/characters/{character.json()['id']}/looks", json={"name":"Raincoat", "is_default":True}).status_code == 201
        assert client.post(f"/projects/{project_id}/scenes", json={"name":"Roof"}).status_code == 201
        shot = client.post(f"/projects/{project_id}/shots", json={"sequence_number":1, "title":"Arrival"})
        assert shot.status_code == 201
        model = client.get("/models?capability=text_to_image").json()[0]
        payload = {"project_id":project_id, "shot_id":shot.json()["id"], "model_id":model["id"], "capability":"text_to_image", "idempotency_key":"api-idempotency-0001", "prompt":"a rainy rooftop"}
        first = client.post("/generation-jobs", json=payload); second = client.post("/generation-jobs", json=payload)
        assert first.status_code == second.status_code == 201 and first.json()["id"] == second.json()["id"]
        for _ in range(20):
            job = client.get(f"/generation-jobs/{first.json()['id']}").json()
            if job["status"] == "succeeded": break
            time.sleep(0.02)
        assert job["status"] == "succeeded"
        results = client.get(f"/shots/{shot.json()['id']}/generation-results").json()
        retake = client.post(f"/generation-results/{results[0]['id']}/retake", json={"idempotency_key": "api-retake-0001"})
        assert retake.status_code == 201 and retake.json()["id"] != first.json()["id"]
        assets = client.get(f"/projects/{project_id}/assets").json(); assert len(assets) >= 1
        version = client.get(f"/assets/{assets[0]['id']}/versions").json()[0]
        selected = client.put(f"/shots/{shot.json()['id']}/selected-versions", json={"asset_version_ids": [version["id"]]}).json()
        assert selected["selected_asset_version_ids"] == [version["id"]]
        timeline = client.post(f"/projects/{project_id}/timelines", json={"name": "Cut"}).json()
        track = client.post(f"/timelines/{timeline['id']}/tracks", json={"kind": "video", "position": 0}).json()
        clip = client.post(f"/timeline-tracks/{track['id']}/clips", json={"asset_version_id": version["id"], "position_seconds": 0}).json()
        assert clip["asset_version_id"] == version["id"]
        export = client.post(f"/timelines/{timeline['id']}/exports", json={"output_format": "mp4"}).json()
        assert export["status"] == "draft" and export["timeline_id"] == timeline["id"]
        preflight = client.get(f"/exports/{export['id']}/preflight").json()
        assert "ready" in preflight
        if not preflight["ready"]:
            assert client.post(f"/exports/{export['id']}/run").json()["status"] == "blocked"
        video_model = client.get("/models?capability=image_to_video").json()[0]
        video = client.post("/generation-jobs", json={"project_id":project_id,"model_id":video_model["id"],"capability":"image_to_video","idempotency_key":"api-video-0001","prompt":"camera pans","start_frame_asset_version_id":version["id"],"duration":5})
        assert video.status_code == 201
        for _ in range(20):
            video_job = client.get(f"/generation-jobs/{video.json()['id']}").json()
            if video_job["status"] == "succeeded": break
            time.sleep(0.02)
        assert video_job["status"] == "succeeded"
        tts_model = client.get("/models?capability=tts").json()[0]
        tts = client.post("/generation-jobs", json={"project_id": project_id, "model_id": tts_model["id"], "capability": "tts", "idempotency_key": "api-tts-0001", "prompt": "hello"})
        assert tts.status_code == 201
        assert client.get(f"/projects/{project_id}/costs").status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_api_cancels_queued_job_and_retries_failed_job(session_factory, storage, runner):
    with session_factory() as session:
        project = Project(name="Control project"); session.add(project); session.flush()
        queued = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="cancel-api-0001", input_snapshot={"prompt":"wait", "reference_asset_version_ids":[]}, parameter_snapshot={"aspect_ratio":"1:1"})
        failed = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="failed", idempotency_key="retry-api-0001", input_snapshot={"prompt":"retry", "reference_asset_version_ids":[]}, parameter_snapshot={"aspect_ratio":"1:1"})
        session.add_all([queued, failed]); session.commit()
    def override_session():
        with session_factory() as session: yield session
    app.dependency_overrides[get_session] = override_session
    app.state.storage, app.state.runner = storage, runner
    try:
        client = TestClient(app)
        assert client.post(f"/generation-jobs/{queued.id}/cancel").json()["status"] == "cancelled"
        assert client.post(f"/generation-jobs/{failed.id}/retry").json()["status"] in {"queued", "submitting", "submitted", "running", "succeeded"}
    finally:
        app.dependency_overrides.clear()
