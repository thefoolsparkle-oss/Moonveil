from __future__ import annotations

import hashlib
import json
import time
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.rules import RELATION_TYPES, DomainRuleError, require_choice, require_transition
from app.infrastructure.fake_provider import FakeProvider
from app.infrastructure.observability import log_event
from app.infrastructure.models import (
    Asset, AssetRelation, AssetVersion, CostRecord, GenerationJob, GenerationResult,
    ModelDefinition, ProviderDefinition,
)
from app.infrastructure.storage import LocalStorageAdapter, suffix_for_mime, validate_media_content
from app.domain.providers.contracts import ProviderError
from app.infrastructure.media.download import SafeMediaDownloader
from app.infrastructure.media.probe import MediaProbe, MediaProbeUnavailable
from app.infrastructure.models import ProviderConnection
from app.infrastructure.providers.ark import ArkProvider
from app.infrastructure.providers.comfyui import ComfyUIProvider
from app.infrastructure.providers.openai_compatible import OpenAICompatibleProvider
from app.infrastructure.providers.generic_async_video import GenericAsyncVideoProvider
from app.application.canvas import write_generation_result_to_canvases


class NotFoundError(LookupError):
    pass


class ConflictError(DomainRuleError):
    pass


def get_or_404(session: Session, model, record_id: str):
    record = session.get(model, record_id)
    if not record:
        raise NotFoundError(f"{model.__name__} not found")
    return record


def seed_catalog(session: Session) -> None:
    if session.get(ProviderDefinition, "fake-provider"):
        return
    session.add(ProviderDefinition(id="fake-provider", display_name="Fake Provider", provider_type="fake", enabled=True))
    session.flush()
    session.add_all([
        ModelDefinition(id="fake-image-v1", provider_id="fake-provider", display_name="Fake Image Model", capabilities=["text_to_image"], input_roles=["reference_asset_version"], supported_ratios=["1:1", "16:9", "9:16"], supported_durations=[], supported_resolutions=["1x1"], max_reference_images=8, supports_seed=True, supports_negative_prompt=False, supports_start_frame=False, supports_end_frame=False, supports_audio=False, submit_mode="async", status_mode="polling", cancel_supported=True, enabled=True),
        ModelDefinition(id="fake-video-v1", provider_id="fake-provider", display_name="Fake Video Model", capabilities=["image_to_video"], input_roles=["start_frame"], supported_ratios=["1:1", "16:9", "9:16"], supported_durations=[1, 5, 10, 30], supported_resolutions=["placeholder"], max_reference_images=1, supports_seed=True, supports_negative_prompt=False, supports_start_frame=True, supports_end_frame=False, supports_audio=False, submit_mode="async", status_mode="polling", cancel_supported=True, enabled=True),
        ModelDefinition(id="fake-tts-v1", provider_id="fake-provider", display_name="Fake TTS Model", capabilities=["tts"], input_roles=[], supported_ratios=["1:1"], supported_durations=[], supported_resolutions=[], max_reference_images=0, supports_seed=False, supports_negative_prompt=False, supports_start_frame=False, supports_end_frame=False, supports_audio=True, submit_mode="async", status_mode="polling", cancel_supported=True, enabled=True),
    ])
    session.commit()


def append_asset_version(session: Session, storage: LocalStorageAdapter, asset: Asset, content: bytes, mime_type: str, metadata: dict | None = None) -> AssetVersion:
    validate_media_content(content, mime_type)
    next_number = session.execute(
        update(Asset)
        .where(Asset.id == asset.id)
        .values(next_version_number=Asset.next_version_number + 1)
        .returning(Asset.next_version_number)
    ).scalar_one()
    stored = storage.put(asset.project_id, content, mime_type, suffix_for_mime(mime_type))
    details = metadata or {}
    version = AssetVersion(asset_id=asset.id, version_number=next_number, storage_uri=stored.uri, mime_type=stored.mime_type, width=details.get("width"), height=details.get("height"), duration_seconds=details.get("duration_seconds"), file_size=stored.file_size, checksum=stored.checksum, metadata_json=details)
    session.add(version)
    session.flush()
    return version


def create_relation(session: Session, project_id: str, source_version_id: str, target_version_id: str, relation_type: str, role: str = "", metadata: dict | None = None) -> AssetRelation:
    require_choice(relation_type, RELATION_TYPES, "relation_type")
    if source_version_id == target_version_id:
        raise DomainRuleError("an AssetRelation cannot point to the same version")
    versions = {version.id: version for version in session.scalars(select(AssetVersion).where(AssetVersion.id.in_([source_version_id, target_version_id])))}
    if len(versions) != 2:
        raise NotFoundError("asset version not found")
    assets = {asset.id: asset for asset in session.scalars(select(Asset).where(Asset.id.in_([versions[source_version_id].asset_id, versions[target_version_id].asset_id])))}
    if any(assets[version.asset_id].project_id != project_id for version in versions.values()):
        raise DomainRuleError("asset relation versions must belong to the project")
    source = versions[source_version_id]
    if relation_type in {"start_frame", "end_frame"} and not source.mime_type.startswith("image/"):
        raise DomainRuleError(f"{relation_type} source must be an image asset version")
    if relation_type == "audio_reference" and not source.mime_type.startswith("audio/"):
        raise DomainRuleError("audio_reference source must be an audio asset version")
    if relation_type == "motion_reference" and not source.mime_type.startswith("video/"):
        raise DomainRuleError("motion_reference source must be a video asset version")
    if relation_type == "belongs_to_shot":
        raise DomainRuleError("belongs_to_shot requires an explicit shot relation and is not an AssetVersion relation")
    existing = session.scalar(
        select(AssetRelation).where(
            AssetRelation.project_id == project_id,
            AssetRelation.source_asset_version_id == source_version_id,
            AssetRelation.target_asset_version_id == target_version_id,
            AssetRelation.relation_type == relation_type,
            AssetRelation.role == role,
        )
    )
    if existing:
        return existing
    relation = AssetRelation(project_id=project_id, source_asset_version_id=source_version_id, target_asset_version_id=target_version_id, relation_type=relation_type, role=role, metadata_json=metadata or {})
    session.add(relation)
    session.flush()
    return relation


def transition_job(session: Session, job: GenerationJob, target: str) -> GenerationJob:
    require_transition(job.status, target)
    job.status = target
    if target == "running" and not job.started_at:
        job.started_at = datetime.now(timezone.utc)
    if target in {"succeeded", "failed", "cancelled", "expired"}:
        job.completed_at = datetime.now(timezone.utc)
    session.flush()
    return job


def request_fingerprint(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class JobRunner:
    """A replaceable polling executor. Queue state lives only in the database."""

    def __init__(self, session_factory, storage: LocalStorageAdapter, provider: FakeProvider | None = None, *, secret_store=None, real_providers_enabled: bool = False, media_probe: MediaProbe | None = None, downloader: SafeMediaDownloader | None = None):
        self.session_factory, self.storage, self.provider = session_factory, storage, provider or FakeProvider()
        self.secret_store, self.real_providers_enabled = secret_store, real_providers_enabled
        self.media_probe, self.downloader = media_probe or MediaProbe(), downloader or SafeMediaDownloader()

    max_recovery_attempts = 3

    def recover(self) -> int:
        with self.session_factory() as session:
            jobs = session.scalars(select(GenerationJob).where(GenerationJob.status.in_(["submitted", "running", "recovering"]))).all()
            for job in jobs:
                if job.attempt_count >= self.max_recovery_attempts:
                    if job.status != "recovering":
                        transition_job(session, job, "recovering")
                    transition_job(session, job, "failed")
                    job.error_code = "recovery_attempts_exhausted"
                    job.error_message = "maximum recovery attempts reached"
                    continue
                if job.status != "recovering":
                    transition_job(session, job, "recovering")
                transition_job(session, job, "queued")
            session.commit()
            return len(jobs)

    def _claim_next_job(self) -> str | None:
        """Compare-and-set claim: competing workers cannot run the same row."""
        with self.session_factory() as session:
            job_id = session.scalar(
                select(GenerationJob.id)
                .where(GenerationJob.status.in_(["queued", "submitted", "running"]))
                .order_by(GenerationJob.created_at, GenerationJob.id)
                .limit(1)
            )
            if not job_id:
                return None
            current = session.get(GenerationJob, job_id)
            if current and current.status in {"submitted", "running"}:
                return job_id
            claimed = session.execute(
                update(GenerationJob)
                .where(GenerationJob.id == job_id, GenerationJob.status == "queued")
                .values(
                    status="submitting",
                    attempt_count=GenerationJob.attempt_count + 1,
                    started_at=datetime.now(timezone.utc),
                )
            )
            session.commit()
            return job_id if claimed.rowcount == 1 else None

    def _provider_for(self, session: Session, job: GenerationJob):
        if job.provider_id == "fake-provider":
            return self.provider
        if not self.real_providers_enabled:
            raise ProviderError("real_providers_disabled", "real providers are disabled by server policy")
        model = get_or_404(session, ModelDefinition, job.model_id)
        connection = get_or_404(session, ProviderConnection, job.provider_connection_id or model.provider_connection_id or "")
        if connection.status != "configured":
            raise ProviderError("provider_connection_unconfigured", "provider connection is not configured")
        provider_definition = get_or_404(session, ProviderDefinition, job.provider_id)
        provider_type = provider_definition.provider_type
        if provider_type == "comfyui":
            secret = self.secret_store.get_secret(connection.secret_ref) if connection.secret_ref and self.secret_store else None
            return ComfyUIProvider(base_url=connection.base_url, api_key=secret, configuration=connection.configuration, model_id=model.provider_model_id, endpoint_id=model.provider_endpoint_id)
        if not connection.secret_ref or not self.secret_store:
            raise ProviderError("provider_connection_unconfigured", "provider connection is not configured")
        secret = self.secret_store.get_secret(connection.secret_ref)
        if provider_type == "ark":
            return ArkProvider(base_url=connection.base_url, api_key=secret, configuration=connection.configuration, model_id=model.provider_model_id, endpoint_id=model.provider_endpoint_id)
        if provider_type == "openai_compatible":
            return OpenAICompatibleProvider(base_url=connection.base_url, api_key=secret, configuration=connection.configuration, model_id=model.provider_model_id, endpoint_id=model.provider_endpoint_id)
        if provider_type == "generic_async_video":
            return GenericAsyncVideoProvider(base_url=connection.base_url, api_key=secret, configuration=connection.configuration, model_id=model.provider_model_id, endpoint_id=model.provider_endpoint_id)
        raise ProviderError("unsupported_provider", "no runtime adapter is registered for this provider")

    def _materialize_real_output(self, session: Session, job: GenerationJob, output_url: str) -> None:
        content, mime_type = self.downloader.download(output_url)
        validate_media_content(content, mime_type)
        metadata: dict = {}
        if mime_type.startswith("video/"):
            if not self.media_probe.available:
                raise MediaProbeUnavailable("ffprobe is unavailable; refusing to persist unvalidated video")
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temporary:
                temporary.write(content); temporary_path = Path(temporary.name)
            try:
                probe = self.media_probe.probe_video(temporary_path, mime_type)
                metadata = {"width": probe.width, "height": probe.height, "duration_seconds": probe.duration_seconds, "container": probe.container, "codec_name": probe.codec_name, "codec_long_name": probe.codec_long_name, "validated_by": "ffprobe"}
            finally:
                temporary_path.unlink(missing_ok=True)
        else:
            metadata = {"validated_by": "signature"}
        asset = Asset(project_id=job.project_id, asset_type="image" if mime_type.startswith("image/") else "video", name="Generated provider output")
        session.add(asset); session.flush()
        output = append_asset_version(session, self.storage, asset, content, mime_type, metadata)
        for reference_id in job.input_snapshot.get("reference_asset_version_ids", []):
            create_relation(session, job.project_id, reference_id, output.id, "generated_from")
        if start_frame := job.input_snapshot.get("start_frame_asset_version_id"):
            create_relation(session, job.project_id, start_frame, output.id, "start_frame")
            create_relation(session, job.project_id, start_frame, output.id, "generated_from")
        session.add(GenerationResult(job_id=job.id, project_id=job.project_id, shot_id=job.shot_id, output_asset_version_id=output.id, provider=job.provider_id, model=job.model_id, input_snapshot=job.input_snapshot, parameter_snapshot=job.parameter_snapshot))
        write_generation_result_to_canvases(session, job.project_id, output, job.input_snapshot)

    def _run_real(self, session: Session, job: GenerationJob) -> None:
        provider = self._provider_for(session, job)
        if job.status == "submitting":
            submission = provider.submit(job.capability, job.input_snapshot, job.parameter_snapshot)
            job.provider_task_id, job.provider_request_id, job.provider_status = submission.task_id, submission.request_id, submission.provider_status
            if submission.provider_status in {"succeeded", "completed"} and submission.output_urls:
                self._materialize_real_output(session, job, submission.output_urls[0])
                job.actual_cost, job.progress = submission.actual_cost, 100
                transition_job(session, job, "succeeded")
            else:
                transition_job(session, job, "submitted"); transition_job(session, job, "running")
                job.progress = submission.progress or 0
            return
        if job.status not in {"submitted", "running"} or not job.provider_task_id:
            return
        submission = provider.poll(job.provider_task_id)
        job.provider_request_id, job.provider_status, job.last_polled_at = submission.request_id, submission.provider_status, datetime.now(timezone.utc)
        if submission.provider_status in {"failed", "cancelled", "expired"}:
            transition_job(session, job, "cancelled" if submission.provider_status == "cancelled" else "failed")
            job.error_code = f"provider_{submission.provider_status}"
        elif submission.provider_status in {"succeeded", "completed"} and submission.output_urls:
            self._materialize_real_output(session, job, submission.output_urls[0])
            job.actual_cost, job.progress = submission.actual_cost, 100
            transition_job(session, job, "succeeded")
        else:
            job.progress = submission.progress or job.progress

    def run_once(self) -> bool:
        job_id = self._claim_next_job()
        if not job_id:
            return False
        started = time.perf_counter()
        with self.session_factory() as session:
            job = session.get(GenerationJob, job_id)
            if not job or job.status not in {"submitting", "submitted", "running"}:
                return True
            try:
                log_event(
                    "generation_job_started",
                    request_id=job.idempotency_key,
                    project_id=job.project_id,
                    job_id=job.id,
                    provider_id=job.provider_id,
                    model_id=job.model_id,
                    capability=job.capability,
                    status="submitting",
                    elapsed_ms=0,
                )
                if job.provider_id != "fake-provider":
                    self._run_real(session, job)
                    session.commit()
                    return True
                submission = self.provider.submit(job.capability, job.input_snapshot, job.parameter_snapshot)
                # Provider submission is outside the database transaction. Re-read
                # after it returns so a concurrent cancellation wins before any
                # result, version or cost record is materialized.
                session.rollback()
                job = session.get(GenerationJob, job_id)
                if not job or job.status != "submitting":
                    return True
                job.provider_task_id, job.estimated_cost = submission.provider_task_id, submission.estimated_cost
                transition_job(session, job, "submitted")
                transition_job(session, job, "running")
                job.progress = 50
                result_bytes, mime_type, metadata = self.provider.normalize_result(job.capability)
                asset_type = "image" if job.capability == "text_to_image" else "audio" if job.capability == "tts" else "video"
                asset = Asset(project_id=job.project_id, asset_type=asset_type, name=f"Generated {asset_type}")
                session.add(asset); session.flush()
                output = append_asset_version(session, self.storage, asset, result_bytes, mime_type, metadata)
                for reference_id in job.input_snapshot.get("reference_asset_version_ids", []):
                    create_relation(session, job.project_id, reference_id, output.id, "generated_from")
                start_frame = job.input_snapshot.get("start_frame_asset_version_id")
                if start_frame:
                    create_relation(session, job.project_id, start_frame, output.id, "start_frame")
                    create_relation(session, job.project_id, start_frame, output.id, "generated_from")
                session.add(GenerationResult(job_id=job.id, project_id=job.project_id, shot_id=job.shot_id, output_asset_version_id=output.id, provider=job.provider_id, model=job.model_id, input_snapshot=job.input_snapshot, parameter_snapshot=job.parameter_snapshot))
                write_generation_result_to_canvases(session, job.project_id, output, job.input_snapshot)
                job.actual_cost, job.progress = job.estimated_cost, 100
                session.add(CostRecord(project_id=job.project_id, job_id=job.id, estimated_cost=job.estimated_cost, actual_cost=job.actual_cost))
                transition_job(session, job, "succeeded")
                session.commit()
                log_event(
                    "generation_job_succeeded",
                    request_id=job.idempotency_key,
                    project_id=job.project_id,
                    job_id=job.id,
                    provider_id=job.provider_id,
                    model_id=job.model_id,
                    capability=job.capability,
                    status="succeeded",
                    elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
                )
            except Exception as exc:
                session.rollback()
                failed = session.get(GenerationJob, job.id)
                if failed and failed.status not in {"cancelled", "succeeded"}:
                    if failed.status in {"submitting", "submitted", "running"}:
                        transition_job(session, failed, "failed")
                    failed.error_code, failed.error_message = (exc.code if isinstance(exc, ProviderError) else "fake_provider_error"), str(exc)
                    session.commit()
                    log_event(
                        "generation_job_failed",
                        request_id=failed.idempotency_key,
                        project_id=failed.project_id,
                        job_id=failed.id,
                        provider_id=failed.provider_id,
                        model_id=failed.model_id,
                        capability=failed.capability,
                        error_code=failed.error_code,
                        error_message=failed.error_message,
                        status="failed",
                        elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
                    )
            return True
