from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.application.services import append_asset_version, create_relation, transition_job
from app.domain.rules import DomainRuleError, require_transition
from app.infrastructure.fake_provider import FakeProvider, ONE_PIXEL_PNG
from app.infrastructure.models import Asset, GenerationJob, Project


def project(session):
    record = Project(name="Test project")
    session.add(record); session.commit()
    return record


def test_job_state_machine_accepts_and_rejects(session_factory):
    with session_factory() as session:
        p = project(session)
        job = GenerationJob(project_id=p.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", idempotency_key="state-machine-0001")
        session.add(job); session.flush()
        transition_job(session, job, "queued")
        transition_job(session, job, "submitting")
        transition_job(session, job, "submitted")
        transition_job(session, job, "running")
        transition_job(session, job, "succeeded")
        assert job.completed_at is not None
        with pytest.raises(DomainRuleError): transition_job(session, job, "queued")
    with pytest.raises(DomainRuleError): require_transition("draft", "succeeded")


def test_asset_versions_increment_and_storage_checksum(session_factory, storage):
    with session_factory() as session:
        p = project(session); asset = Asset(project_id=p.id, asset_type="image", name="reference")
        session.add(asset); session.flush()
        first = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"first", "image/png")
        second = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"second", "image/png")
        session.commit()
        assert (first.version_number, second.version_number) == (1, 2)
        assert first.checksum != second.checksum and storage.exists(first.storage_uri)


def test_relation_validates_type_project_and_self_reference(session_factory, storage):
    with session_factory() as session:
        p = project(session); asset = Asset(project_id=p.id, asset_type="image", name="a")
        session.add(asset); session.flush()
        one = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"one", "image/png")
        two = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"two", "image/png")
        relation = create_relation(session, p.id, one.id, two.id, "derived_from")
        assert relation.relation_type == "derived_from"
        with pytest.raises(DomainRuleError): create_relation(session, p.id, one.id, two.id, "not-a-relation")
        with pytest.raises(DomainRuleError): create_relation(session, p.id, one.id, one.id, "derived_from")


def test_fake_provider_validation_and_cost():
    provider = FakeProvider()
    provider.validate_request("text_to_image", {"prompt": "moon"}, {"aspect_ratio": "16:9"})
    assert provider.estimate_cost("text_to_image", {}) == 0.01
    assert provider.estimate_cost("image_to_video", {"duration": 5}) == 0.1
    with pytest.raises(ValueError): provider.validate_request("image_to_video", {"prompt": "moon"}, {"duration": 5})


def test_runner_creates_immutable_result_and_lineage(session_factory, storage, runner):
    with session_factory() as session:
        p = project(session)
        source_asset = Asset(project_id=p.id, asset_type="image", name="reference")
        session.add(source_asset); session.flush()
        source = append_asset_version(session, storage, source_asset, ONE_PIXEL_PNG + b"source", "image/png")
        image_job = GenerationJob(project_id=p.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="runner-image-0001", input_snapshot={"prompt":"moon", "reference_asset_version_ids":[source.id]}, parameter_snapshot={"aspect_ratio":"1:1"})
        session.add(image_job); session.commit()
    assert runner.run_once() is True
    with session_factory() as session:
        image_job = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == "runner-image-0001"))
        assert image_job.status == "succeeded" and image_job.actual_cost == Decimal("0.0100")
        output_id = image_job.id
        result = session.execute(select(__import__("app.infrastructure.models", fromlist=["GenerationResult"]).GenerationResult).where(__import__("app.infrastructure.models", fromlist=["GenerationResult"]).GenerationResult.job_id == output_id)).scalar_one()
        video_job = GenerationJob(project_id=image_job.project_id, provider_id="fake-provider", model_id="fake-video-v1", capability="image_to_video", status="queued", idempotency_key="runner-video-0001", input_snapshot={"prompt":"move", "reference_asset_version_ids":[], "start_frame_asset_version_id":result.output_asset_version_id}, parameter_snapshot={"aspect_ratio":"1:1", "duration":5})
        session.add(video_job); session.commit()
    assert runner.run_once() is True
    with session_factory() as session:
        video = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == "runner-video-0001"))
        assert video.status == "succeeded"


def test_recovery_requeues_persisted_running_job(session_factory, runner):
    with session_factory() as session:
        p = project(session)
        job = GenerationJob(project_id=p.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="running", idempotency_key="recovery-job-0001")
        session.add(job); session.commit()
    assert runner.recover() == 1
    with session_factory() as session:
        assert session.scalar(select(GenerationJob.status).where(GenerationJob.idempotency_key == "recovery-job-0001")) == "queued"
