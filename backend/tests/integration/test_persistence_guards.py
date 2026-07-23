from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest
from sqlalchemy import func, select

from app.application.services import JobRunner, append_asset_version, create_relation, request_fingerprint, seed_catalog, transition_job
from app.domain.rules import DomainRuleError
from app.infrastructure.fake_provider import FakeProvider, ONE_PIXEL_PNG
from app.infrastructure.models import Asset, Character, CharacterLook, CostRecord, GenerationJob, GenerationResult, Project


def create_project(session, name="Project"):
    project = Project(name=name)
    session.add(project)
    session.commit()
    return project


def test_seed_catalog_is_idempotent(session_factory):
    with session_factory() as session:
        seed_catalog(session)
        assert session.scalar(select(func.count()).select_from(GenerationJob)) == 0
        assert session.scalar(select(func.count()).select_from(__import__("app.infrastructure.models", fromlist=["ProviderDefinition"]).ProviderDefinition)) == 1
        assert session.scalar(select(func.count()).select_from(__import__("app.infrastructure.models", fromlist=["ModelDefinition"]).ModelDefinition)) == 3


def test_default_character_look_is_unique_and_latest_default_wins(session_factory):
    with session_factory() as session:
        project = create_project(session)
        character = Character(project_id=project.id, name="Nora")
        session.add(character)
        session.flush()
        session.add(CharacterLook(character_id=character.id, name="First", is_default=True))
        session.commit()
        session.query(CharacterLook).filter_by(character_id=character.id).update({"is_default": False})
        session.add(CharacterLook(character_id=character.id, name="Second", is_default=True))
        session.commit()
        defaults = session.scalars(select(CharacterLook).where(CharacterLook.character_id == character.id, CharacterLook.is_default.is_(True))).all()
        assert [look.name for look in defaults] == ["Second"]


def test_asset_versions_are_append_only_and_use_distinct_files(session_factory, storage):
    with session_factory() as session:
        project = create_project(session)
        asset = Asset(project_id=project.id, asset_type="image", name="reference")
        session.add(asset)
        session.flush()
        first = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"one", "image/png")
        second = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + b"two", "image/png")
        session.commit()
        assert (first.version_number, second.version_number) == (1, 2)
        assert first.storage_uri != second.storage_uri
        assert storage.get(first.storage_uri).endswith(b"one")


def test_concurrent_asset_versions_receive_distinct_numbers(session_factory, storage):
    with session_factory() as session:
        project = create_project(session)
        asset = Asset(project_id=project.id, asset_type="image", name="concurrent")
        session.add(asset)
        session.commit()
        asset_id = asset.id

    def append(index: int):
        with session_factory() as session:
            asset = session.get(Asset, asset_id)
            version = append_asset_version(session, storage, asset, ONE_PIXEL_PNG + str(index).encode(), "image/png")
            session.commit()
            return version.version_number

    with ThreadPoolExecutor(max_workers=3) as pool:
        numbers = list(pool.map(append, range(3)))
    assert sorted(numbers) == [1, 2, 3]


def test_relations_are_project_scoped_semantic_and_idempotent(session_factory, storage):
    with session_factory() as session:
        first_project, second_project = create_project(session, "A"), create_project(session, "B")
        source_asset = Asset(project_id=first_project.id, asset_type="image", name="source")
        target_asset = Asset(project_id=first_project.id, asset_type="image", name="target")
        foreign_asset = Asset(project_id=second_project.id, asset_type="image", name="foreign")
        session.add_all([source_asset, target_asset, foreign_asset]); session.flush()
        source = append_asset_version(session, storage, source_asset, ONE_PIXEL_PNG, "image/png")
        target = append_asset_version(session, storage, target_asset, ONE_PIXEL_PNG + b"target", "image/png")
        foreign = append_asset_version(session, storage, foreign_asset, ONE_PIXEL_PNG + b"foreign", "image/png")
        relation = create_relation(session, first_project.id, source.id, target.id, "start_frame", metadata={"key": "value"})
        assert create_relation(session, first_project.id, source.id, target.id, "start_frame").id == relation.id
        with pytest.raises(DomainRuleError):
            create_relation(session, first_project.id, source.id, foreign.id, "generated_from")


def test_fake_provider_failure_creates_no_result_or_cost(session_factory, storage):
    with session_factory() as session:
        project = create_project(session)
        job = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="failure-job-0001", input_snapshot={"prompt": "fail", "reference_asset_version_ids": []}, parameter_snapshot={"aspect_ratio": "1:1"})
        session.add(job); session.commit()
    runner = JobRunner(session_factory, storage, FakeProvider(failure_mode="running"))
    assert runner.run_once() is True
    with session_factory() as session:
        job = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == "failure-job-0001"))
        assert job.status == "failed" and job.error_code == "fake_provider_error"
        assert session.scalar(select(func.count()).select_from(GenerationResult)) == 0
        assert session.scalar(select(func.count()).select_from(CostRecord)) == 0


def test_competing_workers_only_create_one_result_and_cost(session_factory, storage):
    with session_factory() as session:
        project = create_project(session)
        job = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="claim-job-0001", input_snapshot={"prompt": "claim", "reference_asset_version_ids": []}, parameter_snapshot={"aspect_ratio": "1:1"})
        session.add(job); session.commit()
    first, second = JobRunner(session_factory, storage), JobRunner(session_factory, storage)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda runner: runner.run_once(), [first, second]))
    with session_factory() as session:
        assert sum(bool(result) for result in results) == 1
        assert session.scalar(select(func.count()).select_from(GenerationResult)) == 1
        assert session.scalar(select(func.count()).select_from(CostRecord)) == 1


def test_concurrent_idempotency_key_is_enforced_by_database(session_factory):
    with session_factory() as session:
        project = create_project(session)
        project_id = project.id
    barrier = Barrier(2)

    def submit():
        with session_factory() as session:
            barrier.wait()
            job = GenerationJob(
                project_id=project_id, provider_id="fake-provider", model_id="fake-image-v1",
                capability="text_to_image", status="queued", idempotency_key="concurrent-key-0001",
                request_fingerprint=request_fingerprint({"prompt": "same"}),
                input_snapshot={"prompt": "same", "reference_asset_version_ids": []},
                parameter_snapshot={"aspect_ratio": "1:1"},
            )
            session.add(job)
            try:
                session.commit()
                return "created"
            except Exception:
                session.rollback()
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: submit(), range(2)))
    with session_factory() as session:
        assert sorted(outcomes) == ["conflict", "created"]
        assert session.scalar(select(func.count()).select_from(GenerationJob).where(GenerationJob.idempotency_key == "concurrent-key-0001")) == 1


def test_cancel_wins_against_an_inflight_fake_provider_before_result_write(session_factory, storage):
    class BlockingProvider(FakeProvider):
        def __init__(self):
            super().__init__()
            self.entered, self.release = Event(), Event()

        def submit(self, capability, inputs, parameters):
            self.entered.set()
            assert self.release.wait(timeout=3)
            return super().submit(capability, inputs, parameters)

    with session_factory() as session:
        project = create_project(session)
        job = GenerationJob(project_id=project.id, provider_id="fake-provider", model_id="fake-image-v1", capability="text_to_image", status="queued", idempotency_key="cancel-race-0001", input_snapshot={"prompt": "cancel", "reference_asset_version_ids": []}, parameter_snapshot={"aspect_ratio": "1:1"})
        session.add(job); session.commit()
        job_id = job.id
    provider = BlockingProvider()
    runner = JobRunner(session_factory, storage, provider)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(runner.run_once)
        assert provider.entered.wait(timeout=3)
        with session_factory() as session:
            stored = session.get(GenerationJob, job_id)
            transition_job(session, stored, "cancelled")
            session.commit()
        provider.release.set()
        assert future.result(timeout=5) is True
    with session_factory() as session:
        assert session.get(GenerationJob, job_id).status == "cancelled"
        assert session.scalar(select(func.count()).select_from(GenerationResult).where(GenerationResult.job_id == job_id)) == 0
        assert session.scalar(select(func.count()).select_from(CostRecord).where(CostRecord.job_id == job_id)) == 0
