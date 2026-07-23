from __future__ import annotations

import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.infrastructure.fake_provider import ONE_PIXEL_PNG
from app.infrastructure.models import CostRecord, GenerationJob, GenerationResult, Project
from app.infrastructure.storage import LocalStorageAdapter
from app.main import create_app


def migrated_session_factory(tmp_path, monkeypatch):
    database_path = tmp_path / "isolated" / "moonveil-e2e.db"
    database_path.parent.mkdir()
    database_url = f"sqlite:///{database_path}"
    monkeypatch.setenv("MOONVEIL_DATABASE_URL", database_url)
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(database_url, connect_args={"check_same_thread": False, "timeout": 10})
    return sessionmaker(bind=engine, expire_on_commit=False), engine


def wait_for_job(client, job_id):
    for _ in range(100):
        job = client.get(f"/generation-jobs/{job_id}").json()
        if job["status"] in {"succeeded", "failed", "cancelled"}:
            return job
        time.sleep(0.02)
    raise AssertionError("job did not reach a terminal state")


def test_full_fake_production_flow(tmp_path, monkeypatch):
    session_factory, engine = migrated_session_factory(tmp_path, monkeypatch)
    storage = LocalStorageAdapter(tmp_path / "isolated" / "media")
    try:
        with TestClient(create_app(session_factory, storage.root)) as client:
            project = client.post("/projects", json={"name": "E2E production"}).json()
            project_id = project["id"]
            character = client.post(f"/projects/{project_id}/characters", json={"name": "Nora", "locked_traits": ["red coat"]}).json()
            assert client.post(f"/characters/{character['id']}/looks", json={"name": "Rain", "is_default": True}).status_code == 201
            assert client.post(f"/projects/{project_id}/scenes", json={"name": "Roof", "environment": "city", "time_of_day": "night", "weather": "rain", "lighting": "neon"}).status_code == 201
            assert client.post(f"/projects/{project_id}/props", json={"name": "Umbrella"}).status_code == 201
            shot = client.post(f"/projects/{project_id}/shots", json={"sequence_number": 1, "title": "Arrival", "description": "Nora arrives", "duration_seconds": 5}).json()
            reference = client.post(f"/projects/{project_id}/assets/upload", files={"file": ("nora.png", ONE_PIXEL_PNG, "image/png")}).json()
            image_model = client.get("/models?capability=text_to_image").json()[0]
            image_job = client.post("/generation-jobs", json={"project_id": project_id, "shot_id": shot["id"], "model_id": image_model["id"], "capability": "text_to_image", "idempotency_key": "e2e-image-0001", "prompt": "Nora in rain", "seed": 7, "reference_asset_version_ids": [reference["id"]]}).json()
            assert wait_for_job(client, image_job["id"])["status"] == "succeeded"
            assets = client.get(f"/projects/{project_id}/assets").json()
            generated_image = next(asset for asset in assets if asset["name"] == "Generated image")
            generated_version = client.get(f"/assets/{generated_image['id']}/versions").json()[0]
            assert client.get(f"/asset-versions/{generated_version['id']}/relations").status_code == 200
            video_model = client.get("/models?capability=image_to_video").json()[0]
            video_job = client.post("/generation-jobs", json={"project_id": project_id, "shot_id": shot["id"], "model_id": video_model["id"], "capability": "image_to_video", "idempotency_key": "e2e-video-0001", "prompt": "camera pans", "start_frame_asset_version_id": generated_version["id"], "duration": 5}).json()
            assert wait_for_job(client, video_job["id"])["status"] == "succeeded"
            with session_factory() as session:
                results = session.scalars(select(GenerationResult).where(GenerationResult.project_id == project_id)).all()
                assert len(results) == 2
                video_result = session.get(GenerationResult, next(result.id for result in results if result.job_id == video_job["id"]))
                video_version = session.get(__import__("app.infrastructure.models", fromlist=["AssetVersion"]).AssetVersion, video_result.output_asset_version_id)
                assert storage.exists(video_version.storage_uri)
                relations = __import__("app.infrastructure.models", fromlist=["AssetRelation"]).AssetRelation
                relation_types = set(session.scalars(select(relations.relation_type).where(relations.target_asset_version_id == video_version.id)).all())
                assert {"start_frame", "generated_from"}.issubset(relation_types)
                assert session.scalar(select(func.count()).select_from(CostRecord).where(CostRecord.project_id == project_id)) == 2
            costs = client.get(f"/projects/{project_id}/costs").json()
            assert len(costs) == 2
            assert all("E:\\" not in str(value) and "C:\\" not in str(value) for value in [reference, generated_version, costs])
    finally:
        engine.dispose()


def test_job_recovery_after_application_restart(tmp_path, monkeypatch):
    session_factory, engine = migrated_session_factory(tmp_path, monkeypatch)
    storage = LocalStorageAdapter(tmp_path / "isolated" / "media")
    try:
        app_a = create_app(session_factory, storage.root)
        with session_factory() as session:
            from app.application.services import seed_catalog
            seed_catalog(session)
            project = Project(name="Restart")
            session.add(project); session.flush()
            job = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="running", idempotency_key="restart-job-0001", input_snapshot={"prompt": "restart", "reference_asset_version_ids": []}, parameter_snapshot={"aspect_ratio": "1:1"}, attempt_count=1)
            session.add(job); session.commit()
            job_id = job.id
        del app_a
        app_b = create_app(session_factory, storage.root)
        with TestClient(app_b):
            assert app_b.state.runner.run_once() is True
        with session_factory() as session:
            job = session.get(GenerationJob, job_id)
            assert job.status == "succeeded" and job.attempt_count == 2
            assert session.scalar(select(func.count()).select_from(GenerationResult).where(GenerationResult.job_id == job_id)) == 1
            assert session.scalar(select(func.count()).select_from(CostRecord).where(CostRecord.job_id == job_id)) == 1
    finally:
        engine.dispose()
