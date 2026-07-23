from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = {}
    request_id: str


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class ProjectCreate(BaseModel): name: str = Field(min_length=1, max_length=200); description: str = ""
class ProjectUpdate(BaseModel): name: str | None = None; description: str | None = None; status: str | None = None
class ProjectRead(ReadModel): id: str; name: str; description: str; status: str; created_at: datetime; updated_at: datetime

class CharacterCreate(BaseModel):
    name: str = Field(min_length=1); description: str = ""; locked_traits: list[str] = []; allowed_variations: list[str] = []; forbidden_changes: list[str] = []
class CharacterRead(ReadModel): id: str; project_id: str; name: str; description: str; locked_traits: list; allowed_variations: list; forbidden_changes: list; created_at: datetime; updated_at: datetime
class LookCreate(BaseModel): name: str = Field(min_length=1); description: str = ""; is_default: bool = False
class LookRead(ReadModel): id: str; character_id: str; name: str; description: str; is_default: bool; created_at: datetime; updated_at: datetime

class SceneCreate(BaseModel): name: str = Field(min_length=1); description: str = ""; environment: str = ""; time_of_day: str = ""; weather: str = ""; lighting: str = ""
class SceneRead(ReadModel): id: str; project_id: str; name: str; description: str; environment: str; time_of_day: str; weather: str; lighting: str; created_at: datetime; updated_at: datetime
class PropCreate(BaseModel): name: str = Field(min_length=1); description: str = ""
class PropRead(ReadModel): id: str; project_id: str; name: str; description: str; created_at: datetime; updated_at: datetime

class ShotCreate(BaseModel): sequence_number: int = Field(ge=1); title: str = Field(min_length=1); description: str = ""; duration_seconds: float = Field(default=5, gt=0, le=600); previous_shot_id: str | None = None; summary: str = ""; dialogue: str = ""; action: str = ""; camera: str = ""; movement: str = ""; start_state: str = ""; end_state: str = ""; character_ids: list[str] = Field(default_factory=list); character_look_ids: list[str] = Field(default_factory=list); scene_id: str | None = None; prop_ids: list[str] = Field(default_factory=list)
class ShotUpdate(BaseModel): title: str | None = None; description: str | None = None; duration_seconds: float | None = Field(default=None, gt=0, le=600); status: str | None = None; summary: str | None = None; dialogue: str | None = None; action: str | None = None; camera: str | None = None; movement: str | None = None; start_state: str | None = None; end_state: str | None = None; character_ids: list[str] | None = None; character_look_ids: list[str] | None = None; scene_id: str | None = None; prop_ids: list[str] | None = None
class ShotRead(ReadModel): id: str; project_id: str; sequence_number: int; title: str; description: str; duration_seconds: float; status: str; previous_shot_id: str | None; summary: str; dialogue: str; action: str; camera: str; movement: str; start_state: str; end_state: str; character_ids: list; character_look_ids: list; scene_id: str | None; prop_ids: list; selected_asset_version_ids: list; created_at: datetime; updated_at: datetime
class ShotSelectionUpdate(BaseModel): asset_version_ids: list[str] = Field(max_length=32)
class ShotReadinessRead(BaseModel): shot_id: str; ready: bool; missing: list[str]

class AssetRead(ReadModel): id: str; project_id: str; asset_type: str; name: str; status: str; created_at: datetime; updated_at: datetime
class AssetVersionCreate(BaseModel): content_base64: str; mime_type: str; metadata: dict[str, Any] = {}
class AssetVersionRead(ReadModel): id: str; asset_id: str; version_number: int; storage_uri: str; mime_type: str; width: int | None; height: int | None; duration_seconds: float | None; file_size: int; checksum: str; metadata_json: dict; created_at: datetime
class RelationRead(ReadModel): id: str; project_id: str; source_asset_version_id: str; target_asset_version_id: str; relation_type: str; role: str; metadata_json: dict; created_at: datetime

class CanvasCreate(BaseModel): name: str = Field(min_length=1, max_length=160); document: dict[str, Any] = Field(default_factory=dict)
class CanvasUpdate(BaseModel): name: str | None = Field(default=None, min_length=1, max_length=160); document: dict[str, Any]; expected_revision: int = Field(ge=0)
class CanvasSnapshotCreate(BaseModel): label: str = Field(default="", max_length=160)
class CanvasRead(ReadModel): id: str; project_id: str; name: str; document: dict; revision: int; created_at: datetime; updated_at: datetime
class CanvasSnapshotRead(ReadModel): id: str; canvas_id: str; revision: int; label: str; document: dict; created_at: datetime
class CanvasContextRequest(BaseModel): selected_node_ids: list[str] = Field(default_factory=list, max_length=50)
class CanvasContextRead(BaseModel): project_id: str; canvas_id: str; revision: int; selection: list[dict]; connected_nodes: list[dict]; relations: list[dict]; snapshot: dict
class ScriptCreate(BaseModel): title: str = Field(min_length=1, max_length=200); content: str = Field(min_length=1, max_length=100_000); source_format: str = "markdown"
class ScriptVersionCreate(BaseModel): content: str = Field(min_length=1, max_length=100_000)
class ScriptRead(ReadModel): id: str; project_id: str; title: str; source_format: str; current_version_number: int; created_at: datetime; updated_at: datetime
class ScriptVersionRead(ReadModel): id: str; script_id: str; version_number: int; content: str; created_at: datetime
class ScriptCandidateRead(ReadModel): id: str; project_id: str; script_version_id: str; kind: str; name: str; description: str; status: str; entity_id: str | None; created_at: datetime
class TimelineCreate(BaseModel): name: str = Field(default="Main timeline", min_length=1, max_length=160)
class TimelineRead(ReadModel): id: str; project_id: str; name: str; created_at: datetime; updated_at: datetime
class TimelineTrackCreate(BaseModel): kind: str = Field(min_length=1, max_length=24); position: int = Field(ge=0); name: str = Field(default="", max_length=160)
class TimelineTrackRead(ReadModel): id: str; timeline_id: str; kind: str; position: int; name: str
class TimelineClipCreate(BaseModel): asset_version_id: str; position_seconds: float = Field(ge=0); in_seconds: float = Field(default=0, ge=0); out_seconds: float | None = Field(default=None, gt=0)
class TimelineClipUpdate(BaseModel): position_seconds: float | None = Field(default=None, ge=0); in_seconds: float | None = Field(default=None, ge=0); out_seconds: float | None = Field(default=None, gt=0)
class TimelineClipRead(ReadModel): id: str; track_id: str; asset_version_id: str; position_seconds: float; in_seconds: float; out_seconds: float | None
class ExportJobCreate(BaseModel): output_format: str = "mp4"
class ExportJobRead(ReadModel): id: str; project_id: str; timeline_id: str; status: str; output_format: str; progress: int; error_message: str | None; output_asset_version_id: str | None; runtime_snapshot: dict; created_at: datetime; updated_at: datetime
class ExportPreflightRead(BaseModel): ready: bool; reason: str | None = None; clip_count: int = 0; runtime: dict[str, Any] = Field(default_factory=dict)
class ContinuityReportRead(ReadModel): id: str; project_id: str; shot_id: str; report: dict; context_snapshot: dict; review_status: str; reviewed_at: datetime | None; created_at: datetime; updated_at: datetime
class VersionComparisonRead(BaseModel): base_version_id: str; target_version_id: str; base_version_number: int; target_version_number: int; unified_diff: str
class PromptTemplateCreate(BaseModel): name: str = Field(min_length=1, max_length=160); capability: str = Field(min_length=1, max_length=64); template: str = Field(min_length=1, max_length=20_000); metadata: dict[str, Any] = Field(default_factory=dict)
class PromptVersionCreate(BaseModel): template: str = Field(min_length=1, max_length=20_000); metadata: dict[str, Any] = Field(default_factory=dict)
class PromptTemplateRead(ReadModel): id: str; project_id: str; name: str; capability: str; current_version_number: int; created_at: datetime; updated_at: datetime
class PromptVersionRead(ReadModel): id: str; prompt_template_id: str; version_number: int; template: str; metadata_json: dict; created_at: datetime
class ScriptShotCompileRequest(BaseModel): version_id: str; default_duration_seconds: float = Field(default=5, gt=0, le=600)
class DirectorPlanRequest(BaseModel): project_id: str; canvas_id: str | None = None; selected_node_ids: list[str] = Field(default_factory=list, max_length=50); message: str = Field(min_length=1, max_length=4000)
class AgentRunRead(ReadModel): id: str; project_id: str; canvas_id: str | None; status: str; user_message: str; context_snapshot: dict; plan: dict; result_summary: str | None; created_at: datetime; updated_at: datetime
class AgentStepRead(ReadModel): id: str; agent_run_id: str; sequence_number: int; kind: str; status: str; payload: dict; created_at: datetime
class ToolCallRead(ReadModel): id: str; agent_step_id: str; tool_name: str; input_payload: dict; output_payload: dict; status: str; created_at: datetime

class ProviderRead(ReadModel): id: str; display_name: str; provider_type: str; enabled: bool
class ProviderDefinitionWrite(BaseModel):
    id: str = Field(min_length=1, max_length=80); display_name: str = Field(min_length=1, max_length=160); provider_type: str = Field(min_length=1, max_length=48); enabled: bool = True
class ProviderConnectionCreate(BaseModel):
    provider_definition_id: str; name: str = Field(min_length=1, max_length=160); base_url: str = Field(default="", max_length=500); region: str = Field(default="", max_length=80); configuration: dict[str, Any] = Field(default_factory=dict)
class ProviderConnectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160); base_url: str | None = Field(default=None, max_length=500); region: str | None = Field(default=None, max_length=80); configuration: dict[str, Any] | None = None; status: str | None = None
class ConnectionCredentialWrite(BaseModel): secret: str = Field(min_length=1, max_length=4096, json_schema_extra={"writeOnly": True})
class ProviderConnectionRead(ReadModel):
    id: str; provider_definition_id: str; name: str; status: str; base_url: str; region: str; configuration: dict; last_tested_at: datetime | None; last_test_status: str; last_error_code: str | None; created_at: datetime; updated_at: datetime
class ProviderConnectionTestRead(BaseModel): status: str; remote_test_performed: bool; last_error_code: str | None = None
class ModelRead(ReadModel): id: str; provider_id: str; provider_connection_id: str | None; display_name: str; provider_model_id: str | None; provider_endpoint_id: str | None; capabilities: list; input_roles: list; supported_ratios: list; supported_durations: list; supported_resolutions: list; max_reference_images: int; supports_seed: bool; supports_negative_prompt: bool; supports_start_frame: bool; supports_end_frame: bool; supports_audio: bool; submit_mode: str; status_mode: str; cancel_supported: bool; enabled: bool; parameter_schema: dict; pricing_definition: dict
class ModelDefinitionWrite(BaseModel):
    id: str = Field(min_length=1, max_length=120); provider_id: str; provider_connection_id: str | None = None; display_name: str = Field(min_length=1, max_length=160); provider_model_id: str | None = None; provider_endpoint_id: str | None = None; capabilities: list[str] = Field(min_length=1); input_roles: list[str] = Field(default_factory=list); supported_ratios: list[str] = Field(default_factory=list); supported_durations: list[float] = Field(default_factory=list); supported_resolutions: list[str] = Field(default_factory=list); max_reference_images: int = Field(default=0, ge=0, le=32); supports_seed: bool = False; supports_negative_prompt: bool = False; supports_start_frame: bool = False; supports_end_frame: bool = False; supports_audio: bool = False; submit_mode: str = "async"; status_mode: str = "polling"; cancel_supported: bool = True; enabled: bool = True; parameter_schema: dict[str, Any] = Field(default_factory=dict); pricing_definition: dict[str, Any] = Field(default_factory=dict)

class ModelRecommendationRead(BaseModel):
    model_id: str; provider_id: str; score: int; reasons: list[str]; estimated_cost: float | None; currency: str | None

class JobCreate(BaseModel):
    project_id: str; shot_id: str | None = None; model_id: str; capability: str; idempotency_key: str = Field(min_length=8, max_length=180)
    prompt: str = Field(min_length=1, max_length=4000); aspect_ratio: str = "1:1"; seed: int | None = None
    reference_asset_version_ids: list[str] = Field(default_factory=list, max_length=32); start_frame_asset_version_id: str | None = None; duration: float | None = Field(default=None, gt=0, le=600)
    cost_confirmation_token: str | None = Field(default=None, max_length=2000, json_schema_extra={"writeOnly": True})
class DirectorConfirmRequest(BaseModel): job: JobCreate
class RetakeRequest(BaseModel): idempotency_key: str = Field(min_length=8, max_length=180); prompt: str | None = Field(default=None, min_length=1, max_length=4000); cost_confirmation_token: str | None = Field(default=None, max_length=2000, json_schema_extra={"writeOnly": True})
class CostEstimateRequest(JobCreate): pass
class CostEstimateRead(BaseModel): amount: float | None; currency: str; status: str; requires_confirmation: bool; confirmation_token: str | None = Field(default=None, json_schema_extra={"writeOnly": True}); expires_at: datetime | None = None; pricing_snapshot: dict[str, Any] = Field(default_factory=dict)
class JobRead(ReadModel):
    id: str; project_id: str; shot_id: str | None; provider_id: str; provider_connection_id: str | None; model_id: str; capability: str; status: str; idempotency_key: str; provider_task_id: str | None; provider_request_id: str | None; provider_status: str | None; input_snapshot: dict; parameter_snapshot: dict; estimated_cost: float | None; actual_cost: float | None; cost_estimate_status: str; requires_confirmation: bool; pricing_snapshot: dict; progress: int; error_code: str | None; error_message: str | None; attempt_count: int; created_at: datetime; started_at: datetime | None; completed_at: datetime | None; updated_at: datetime
class GenerationResultRead(ReadModel): id: str; job_id: str; project_id: str; shot_id: str | None; output_asset_version_id: str; provider: str; model: str; input_snapshot: dict; parameter_snapshot: dict; created_at: datetime
class CostRead(ReadModel): id: str; project_id: str; job_id: str; estimated_cost: float; actual_cost: float; currency: str; created_at: datetime
