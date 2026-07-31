from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.main import create_app


def _wait(client: TestClient, job_id: str) -> None:
    for _ in range(40):
        if client.get(f"/generation-jobs/{job_id}").json()["status"] == "succeeded":
            return
        time.sleep(0.02)
    raise AssertionError("fake job did not finish")


def test_project_backup_restores_media_and_timeline(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Backup source", "description": "portable"}).json()
        project_id = project["id"]
        character = client.post(f"/projects/{project_id}/characters", json={"name": "Nova"}).json()
        scene = client.post(f"/projects/{project_id}/scenes", json={"name": "Observatory"}).json()
        first_shot = client.post(f"/projects/{project_id}/shots", json={"sequence_number": 1, "title": "Opening", "character_ids": [character["id"]], "scene_id": scene["id"]}).json()
        client.post(f"/projects/{project_id}/shots", json={"sequence_number": 2, "title": "Follow-up", "previous_shot_id": first_shot["id"]})
        client.post(f"/projects/{project_id}/canvases", json={"name": "Board", "document": {"nodes": [], "edges": []}})
        image = client.post("/generation-jobs", json={"project_id": project_id, "model_id": "fake-image-v1", "capability": "text_to_image", "idempotency_key": "backup-image-1", "prompt": "night sky"}).json()
        _wait(client, image["id"])
        asset = client.get(f"/projects/{project_id}/assets").json()[0]
        version = client.get(f"/assets/{asset['id']}/versions").json()[0]
        timeline = client.post(f"/projects/{project_id}/timelines", json={"name": "Cut"}).json()
        track = client.post(f"/timelines/{timeline['id']}/tracks", json={"kind": "video", "position": 0}).json()
        assert client.post(f"/timeline-tracks/{track['id']}/clips", json={"asset_version_id": version["id"], "position_seconds": 0, "out_seconds": 1}).status_code == 201

        backup = client.get(f"/projects/{project_id}/backup")
        assert backup.status_code == 200 and backup.headers["content-type"].startswith("application/zip")
        restored = client.post("/backups/import", files={"file": ("moonveil.zip", backup.content, "application/zip")})
        assert restored.status_code == 201
        restored_id = restored.json()["id"]
        assert restored_id != project_id
        restored_assets = client.get(f"/projects/{restored_id}/assets").json()
        restored_version = client.get(f"/assets/{restored_assets[0]['id']}/versions").json()[0]
        assert client.get(f"/media/{restored_version['storage_uri'].removeprefix('local://')}").status_code == 200
        restored_timeline = client.get(f"/projects/{restored_id}/timeline").json()
        restored_tracks = client.get(f"/timelines/{restored_timeline['id']}/tracks").json()
        assert len(client.get(f"/timeline-tracks/{restored_tracks[0]['id']}/clips").json()) == 1
        restored_shots = client.get(f"/projects/{restored_id}/shots").json()
        assert restored_shots[1]["previous_shot_id"] == restored_shots[0]["id"]
