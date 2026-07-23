from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def uid() -> str:
    return str(uuid.uuid4())


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Project(Timestamped, Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class Character(Timestamped, Base):
    __tablename__ = "characters"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    locked_traits: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    allowed_variations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    forbidden_changes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)


class CharacterLook(Timestamped, Base):
    __tablename__ = "character_looks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    character_id: Mapped[str] = mapped_column(ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


Index(
    "uq_character_default_look",
    CharacterLook.character_id,
    unique=True,
    sqlite_where=CharacterLook.is_default.is_(True),
    postgresql_where=CharacterLook.is_default.is_(True),
).ddl_if(dialect=("sqlite", "postgresql"))


class Scene(Timestamped, Base):
    __tablename__ = "scenes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    environment: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    time_of_day: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    weather: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    lighting: Mapped[str] = mapped_column(String(160), default="", nullable=False)


class Prop(Timestamped, Base):
    __tablename__ = "props"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Shot(Timestamped, Base):
    __tablename__ = "shots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    previous_shot_id: Mapped[str | None] = mapped_column(ForeignKey("shots.id", ondelete="SET NULL"))
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    dialogue: Mapped[str] = mapped_column(Text, default="", nullable=False)
    action: Mapped[str] = mapped_column(Text, default="", nullable=False)
    camera: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    movement: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    start_state: Mapped[str] = mapped_column(Text, default="", nullable=False)
    end_state: Mapped[str] = mapped_column(Text, default="", nullable=False)
    character_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    character_look_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scene_id: Mapped[str | None] = mapped_column(ForeignKey("scenes.id", ondelete="SET NULL"))
    prop_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    selected_asset_version_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    __table_args__ = (UniqueConstraint("project_id", "sequence_number", name="uq_shot_project_sequence"),)


class Asset(Timestamped, Base):
    __tablename__ = "assets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    asset_type: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    next_version_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Timeline(Timestamped, Base):
    __tablename__ = "timelines"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), default="Main timeline", nullable=False)


class TimelineTrack(Base):
    __tablename__ = "timeline_tracks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    timeline_id: Mapped[str] = mapped_column(ForeignKey("timelines.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    __table_args__ = (UniqueConstraint("timeline_id", "position", name="uq_timeline_track_position"),)


class TimelineClip(Base):
    __tablename__ = "timeline_clips"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    track_id: Mapped[str] = mapped_column(ForeignKey("timeline_tracks.id", ondelete="CASCADE"), nullable=False, index=True)
    asset_version_id: Mapped[str] = mapped_column(ForeignKey("asset_versions.id", ondelete="RESTRICT"), nullable=False)
    position_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    in_seconds: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    out_seconds: Mapped[float | None] = mapped_column(Float)


class ExportJob(Timestamped, Base):
    __tablename__ = "export_jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    timeline_id: Mapped[str] = mapped_column(ForeignKey("timelines.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="draft", nullable=False, index=True)
    output_format: Mapped[str] = mapped_column(String(24), default="mp4", nullable=False)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    output_asset_version_id: Mapped[str | None] = mapped_column(ForeignKey("asset_versions.id", ondelete="SET NULL"))
    runtime_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class ContinuityReport(Timestamped, Base):
    __tablename__ = "continuity_reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    shot_id: Mapped[str] = mapped_column(ForeignKey("shots.id", ondelete="CASCADE"), nullable=False, index=True)
    report: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    context_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    review_status: Mapped[str] = mapped_column(String(24), default="open", nullable=False, index=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AssetVersion(Base):
    __tablename__ = "asset_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_uri: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    duration_seconds: Mapped[float | None] = mapped_column(Float)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("asset_id", "version_number", name="uq_asset_version_number"),)


class AssetRelation(Base):
    __tablename__ = "asset_relations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    source_asset_version_id: Mapped[str] = mapped_column(ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False)
    target_asset_version_id: Mapped[str] = mapped_column(ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False)
    relation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    role: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "project_id", "source_asset_version_id", "target_asset_version_id", "relation_type", "role",
            name="uq_asset_relation_semantic",
        ),
    )


class ProviderDefinition(Timestamped, Base):
    __tablename__ = "provider_definitions"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(48), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CanvasDocument(Timestamped, Base):
    """Visual-only project document; business entities stay in their own tables."""

    __tablename__ = "canvas_documents"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    document: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class CanvasSnapshot(Base):
    __tablename__ = "canvas_snapshots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    canvas_id: Mapped[str] = mapped_column(ForeignKey("canvas_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    document: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("canvas_id", "revision", name="uq_canvas_snapshot_revision"),)


class AgentRun(Timestamped, Base):
    __tablename__ = "agent_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    canvas_id: Mapped[str | None] = mapped_column(ForeignKey("canvas_documents.id", ondelete="SET NULL"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False, index=True)
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    context_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    plan: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    result_summary: Mapped[str | None] = mapped_column(Text)


class AgentStep(Base):
    __tablename__ = "agent_steps"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    agent_run_id: Mapped[str] = mapped_column(ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(48), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("agent_run_id", "sequence_number", name="uq_agent_step_sequence"),)


class ToolCall(Base):
    __tablename__ = "tool_calls"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    agent_step_id: Mapped[str] = mapped_column(ForeignKey("agent_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    tool_name: Mapped[str] = mapped_column(String(120), nullable=False)
    input_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    output_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Script(Timestamped, Base):
    __tablename__ = "scripts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    source_format: Mapped[str] = mapped_column(String(32), default="markdown", nullable=False)
    current_version_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class ScriptVersion(Base):
    __tablename__ = "script_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    script_id: Mapped[str] = mapped_column(ForeignKey("scripts.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("script_id", "version_number", name="uq_script_version_number"),)


class ScriptAssetCandidate(Base):
    __tablename__ = "script_asset_candidates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    script_version_id: Mapped[str] = mapped_column(ForeignKey("script_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("script_version_id", "kind", "name", name="uq_script_candidate"),)


class PromptTemplate(Timestamped, Base):
    __tablename__ = "prompt_templates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    capability: Mapped[str] = mapped_column(String(64), nullable=False)
    current_version_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    __table_args__ = (UniqueConstraint("project_id", "name", name="uq_prompt_template_project_name"),)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    prompt_template_id: Mapped[str] = mapped_column(ForeignKey("prompt_templates.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    template: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("prompt_template_id", "version_number", name="uq_prompt_version_number"),)


class ProviderConnection(Timestamped, Base):
    __tablename__ = "provider_connections"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    provider_definition_id: Mapped[str] = mapped_column(ForeignKey("provider_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="unconfigured", nullable=False, index=True)
    base_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    region: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    secret_ref: Mapped[str | None] = mapped_column(String(200), unique=True)
    configuration: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_test_status: Mapped[str] = mapped_column(String(48), default="not_tested", nullable=False)
    last_error_code: Mapped[str | None] = mapped_column(String(80))


class ModelDefinition(Timestamped, Base):
    __tablename__ = "model_definitions"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    provider_id: Mapped[str] = mapped_column(ForeignKey("provider_definitions.id", ondelete="RESTRICT"), nullable=False, index=True)
    provider_connection_id: Mapped[str | None] = mapped_column(ForeignKey("provider_connections.id", ondelete="SET NULL"), index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    provider_model_id: Mapped[str | None] = mapped_column(String(200))
    provider_endpoint_id: Mapped[str | None] = mapped_column(String(200))
    capabilities: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    input_roles: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    supported_ratios: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    supported_durations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    supported_resolutions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    max_reference_images: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    supports_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_negative_prompt: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_start_frame: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_end_frame: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_audio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    submit_mode: Mapped[str] = mapped_column(String(32), default="async", nullable=False)
    status_mode: Mapped[str] = mapped_column(String(32), default="polling", nullable=False)
    cancel_supported: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    parameter_schema: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    pricing_definition: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class GenerationJob(Timestamped, Base):
    __tablename__ = "generation_jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    shot_id: Mapped[str | None] = mapped_column(ForeignKey("shots.id", ondelete="SET NULL"), index=True)
    provider_id: Mapped[str] = mapped_column(ForeignKey("provider_definitions.id"), nullable=False)
    provider_connection_id: Mapped[str | None] = mapped_column(ForeignKey("provider_connections.id", ondelete="SET NULL"), index=True)
    model_id: Mapped[str] = mapped_column(ForeignKey("model_definitions.id"), nullable=False)
    capability: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    provider_task_id: Mapped[str | None] = mapped_column(String(160), unique=True, index=True)
    provider_request_id: Mapped[str | None] = mapped_column(String(160), index=True)
    provider_status: Mapped[str | None] = mapped_column(String(80))
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    parameter_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    estimated_cost: Mapped[float | None] = mapped_column(Numeric(12, 4))
    actual_cost: Mapped[float | None] = mapped_column(Numeric(12, 4))
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_message: Mapped[str | None] = mapped_column(Text)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    request_fingerprint: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    last_polled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancellation_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cost_estimate_status: Mapped[str] = mapped_column(String(32), default="known", nullable=False)
    requires_confirmation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pricing_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    confirmation_token_hash: Mapped[str | None] = mapped_column(String(64))
    confirmation_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submission_unknown: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    __table_args__ = (CheckConstraint("progress >= 0 AND progress <= 100", name="ck_job_progress_range"),)


class GenerationResult(Base):
    __tablename__ = "generation_results"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    job_id: Mapped[str] = mapped_column(ForeignKey("generation_jobs.id", ondelete="CASCADE"), unique=True, nullable=False)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    shot_id: Mapped[str | None] = mapped_column(ForeignKey("shots.id", ondelete="SET NULL"))
    output_asset_version_id: Mapped[str] = mapped_column(ForeignKey("asset_versions.id", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    input_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    parameter_snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CostRecord(Base):
    __tablename__ = "cost_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False, unique=True)
    estimated_cost: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)
    actual_cost: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


Index("ix_jobs_project_status_created", GenerationJob.project_id, GenerationJob.status, GenerationJob.created_at)
