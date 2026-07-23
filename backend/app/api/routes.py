from __future__ import annotations

import base64
import difflib
import hashlib
import hmac
import json
import threading
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.services import ConflictError, NotFoundError, append_asset_version, get_or_404, request_fingerprint, seed_catalog, transition_job
from app.application.canvas import blank_canvas, canvas_context, validate_canvas_document
from app.application.director import cancel_run, create_plan, retry_run, review_run, transition_run
from app.application.model_router import recommend_models
from app.application.model_parameters import validate_parameter_schema
from app.domain.providers.secrets import SecretStoreError
from app.domain.providers.contracts import ProviderError
from app.domain.rules import JOB_STATUSES, SHOT_STATUSES, DomainRuleError, require_choice
from app.infrastructure.database import get_session
from app.infrastructure.models import AgentRun, AgentStep, Asset, AssetRelation, AssetVersion, CanvasDocument, CanvasSnapshot, Character, CharacterLook, ContinuityReport, CostRecord, ExportJob, GenerationJob, GenerationResult, ModelDefinition, Project, PromptTemplate, PromptVersion, Prop, ProviderConnection, ProviderDefinition, Scene, Script, ScriptAssetCandidate, ScriptVersion, Shot, Timeline, TimelineTrack, TimelineClip, ToolCall
from app.application.script_extraction import extract_candidates
from app.application.continuity import check_shot_continuity, continuity_snapshot
from app.application.backup import export_project_backup, import_project_backup
from app.infrastructure.storage import validate_media_content
from . import schemas as s

router = APIRouter(
    responses={
        400: {"model": s.ErrorEnvelope},
        404: {"model": s.ErrorEnvelope},
        409: {"model": s.ErrorEnvelope},
        422: {"model": s.ErrorEnvelope},
        500: {"model": s.ErrorEnvelope},
    }
)


def fail(exc: Exception):
    if isinstance(exc, (NotFoundError, ConflictError, DomainRuleError, ValueError)):
        raise exc
    raise exc


def paged(query, limit: int, offset: int):
    return query.limit(limit).offset(offset)


def runner_for(request):
    return request.app.state.runner


def schedule(request):
    threading.Thread(target=runner_for(request).run_once, daemon=True).start()


@router.get("/health")
def health(): return {"status": "ok"}
@router.get("/ready")
def ready(request: Request, session: Session = Depends(get_session)):
    session.execute(select(Project.id).limit(1)); return {"status": "ready", "media_probe": "available" if request.app.state.media_probe.available else "unavailable", "real_providers_enabled": request.app.state.real_providers_enabled}

@router.post("/projects", response_model=s.ProjectRead, status_code=201)
def create_project(body: s.ProjectCreate, session: Session = Depends(get_session)):
    record = Project(**body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
@router.get("/projects", response_model=list[s.ProjectRead])
def list_projects(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    return session.scalars(paged(select(Project).order_by(Project.created_at.desc(), Project.id), limit, offset)).all()
@router.get("/projects/{project_id}", response_model=s.ProjectRead)
def get_project(project_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, Project, project_id)
    except Exception as exc: fail(exc)
@router.patch("/projects/{project_id}", response_model=s.ProjectRead)
def patch_project(project_id: str, body: s.ProjectUpdate, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, Project, project_id)
        for key, value in body.model_dump(exclude_none=True).items(): setattr(record, key, value)
        session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)

@router.get("/projects/{project_id}/backup")
def download_project_backup(project_id: str, request: Request, session: Session = Depends(get_session)):
    try:
        payload = export_project_backup(session, request.app.state.storage, project_id)
        return Response(content=payload, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="moonveil-{project_id[:8]}.zip"'})
    except Exception as exc: fail(exc)

@router.post("/backups/import", response_model=s.ProjectRead, status_code=201)
async def upload_project_backup(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    try:
        content = await file.read(100 * 1024 * 1024 + 1)
        if len(content) > 100 * 1024 * 1024: raise DomainRuleError("backup upload exceeds the 100 MiB limit")
        project = import_project_backup(session, request.app.state.storage, content)
        session.commit(); session.refresh(project); return project
    except Exception as exc:
        session.rollback(); fail(exc)

@router.post("/projects/{project_id}/characters", response_model=s.CharacterRead, status_code=201)
def create_character(project_id: str, body: s.CharacterCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); record = Character(project_id=project_id, **body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/characters", response_model=list[s.CharacterRead])
def list_characters(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(Character).where(Character.project_id == project_id).order_by(Character.created_at, Character.id)).all()
    except Exception as exc: fail(exc)
@router.post("/characters/{character_id}/looks", response_model=s.LookRead, status_code=201)
def create_look(character_id: str, body: s.LookCreate, session: Session = Depends(get_session)):
    try:
        character = get_or_404(session, Character, character_id)
        if body.is_default: session.query(CharacterLook).filter_by(character_id=character_id).update({"is_default": False})
        record = CharacterLook(character_id=character.id, **body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/characters/{character_id}/looks", response_model=list[s.LookRead])
def list_looks(character_id: str, session: Session = Depends(get_session)): return session.scalars(select(CharacterLook).where(CharacterLook.character_id == character_id)).all()

@router.post("/projects/{project_id}/scenes", response_model=s.SceneRead, status_code=201)
def create_scene(project_id: str, body: s.SceneCreate, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); record = Scene(project_id=project_id, **body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/scenes", response_model=list[s.SceneRead])
def list_scenes(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(Scene).where(Scene.project_id == project_id).order_by(Scene.created_at, Scene.id)).all()
    except Exception as exc: fail(exc)
@router.post("/projects/{project_id}/props", response_model=s.PropRead, status_code=201)
def create_prop(project_id: str, body: s.PropCreate, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); record = Prop(project_id=project_id, **body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/props", response_model=list[s.PropRead])
def list_props(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(Prop).where(Prop.project_id == project_id).order_by(Prop.created_at, Prop.id)).all()
    except Exception as exc: fail(exc)

@router.post("/projects/{project_id}/shots", response_model=s.ShotRead, status_code=201)
def create_shot(project_id: str, body: s.ShotCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        validate_shot_references(session, project_id, body.model_dump())
        if body.previous_shot_id:
            previous = get_or_404(session, Shot, body.previous_shot_id)
            if previous.project_id != project_id: raise DomainRuleError("previous shot must belong to project")
        record = Shot(project_id=project_id, **body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except IntegrityError: session.rollback(); raise ConflictError("sequence_number already exists in project")
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/shots", response_model=list[s.ShotRead])
def list_shots(project_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(paged(select(Shot).where(Shot.project_id == project_id).order_by(Shot.sequence_number, Shot.id), limit, offset)).all()
    except Exception as exc: fail(exc)
@router.get("/shots/{shot_id}", response_model=s.ShotRead)
def get_shot(shot_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, Shot, shot_id)
    except Exception as exc: fail(exc)
@router.patch("/shots/{shot_id}", response_model=s.ShotRead)
def patch_shot(shot_id: str, body: s.ShotUpdate, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, Shot, shot_id); values = body.model_dump(exclude_none=True)
        validate_shot_references(session, record.project_id, {**{"character_ids": record.character_ids, "character_look_ids": record.character_look_ids, "scene_id": record.scene_id, "prop_ids": record.prop_ids}, **values})
        if "status" in values: require_choice(values["status"], SHOT_STATUSES, "shot status")
        for key, value in values.items(): setattr(record, key, value)
        session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)


def validate_shot_references(session: Session, project_id: str, values: dict) -> None:
    for character_id in values.get("character_ids", []):
        if get_or_404(session, Character, character_id).project_id != project_id: raise DomainRuleError("character must belong to shot project")
    for look_id in values.get("character_look_ids", []):
        look = get_or_404(session, CharacterLook, look_id); character = get_or_404(session, Character, look.character_id)
        if character.project_id != project_id: raise DomainRuleError("character look must belong to shot project")
    if values.get("scene_id") and get_or_404(session, Scene, values["scene_id"]).project_id != project_id: raise DomainRuleError("scene must belong to shot project")
    for prop_id in values.get("prop_ids", []):
        if get_or_404(session, Prop, prop_id).project_id != project_id: raise DomainRuleError("prop must belong to shot project")
@router.get("/shots/{shot_id}/readiness", response_model=s.ShotReadinessRead)
def shot_readiness(shot_id: str, session: Session = Depends(get_session)):
    try:
        shot = get_or_404(session, Shot, shot_id); missing = []
        for field in ("summary", "action", "camera", "start_state", "end_state"):
            if not getattr(shot, field).strip(): missing.append(field)
        if not shot.scene_id: missing.append("scene_id")
        return {"shot_id": shot.id, "ready": not missing, "missing": missing}
    except Exception as exc: fail(exc)
@router.get("/shots/{shot_id}/continuity-report")
def shot_continuity_report(shot_id: str, session: Session = Depends(get_session)):
    try:
        shot = get_or_404(session, Shot, shot_id)
        previous = get_or_404(session, Shot, shot.previous_shot_id) if shot.previous_shot_id else None
        if previous and previous.project_id != shot.project_id: raise DomainRuleError("previous shot must belong to shot project")
        return check_shot_continuity(shot, previous)
    except Exception as exc: fail(exc)
@router.post("/shots/{shot_id}/continuity-reports", response_model=s.ContinuityReportRead, status_code=201)
def create_continuity_report(shot_id: str, session: Session = Depends(get_session)):
    try:
        shot = get_or_404(session, Shot, shot_id)
        previous = get_or_404(session, Shot, shot.previous_shot_id) if shot.previous_shot_id else None
        if previous and previous.project_id != shot.project_id: raise DomainRuleError("previous shot must belong to shot project")
        report = ContinuityReport(project_id=shot.project_id, shot_id=shot.id, report=check_shot_continuity(shot, previous), context_snapshot=continuity_snapshot(shot, previous))
        session.add(report); session.commit(); session.refresh(report); return report
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/continuity-reports", response_model=list[s.ContinuityReportRead])
def list_continuity_reports(project_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        return session.scalars(select(ContinuityReport).where(ContinuityReport.project_id == project_id).order_by(ContinuityReport.created_at.desc(), ContinuityReport.id)).all()
    except Exception as exc: fail(exc)
@router.post("/continuity-reports/{report_id}/acknowledge", response_model=s.ContinuityReportRead)
def acknowledge_continuity_report(report_id: str, session: Session = Depends(get_session)):
    try:
        report = get_or_404(session, ContinuityReport, report_id)
        if report.review_status == "acknowledged": return report
        report.review_status, report.reviewed_at = "acknowledged", datetime.now(timezone.utc)
        session.commit(); session.refresh(report); return report
    except Exception as exc: fail(exc)
@router.get("/shots/{shot_id}/generation-results", response_model=list[s.GenerationResultRead])
def list_shot_generation_results(shot_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Shot, shot_id)
        return session.scalars(select(GenerationResult).where(GenerationResult.shot_id == shot_id).order_by(GenerationResult.created_at.desc(), GenerationResult.id)).all()
    except Exception as exc: fail(exc)
@router.put("/shots/{shot_id}/selected-versions", response_model=s.ShotRead)
def set_shot_selected_versions(shot_id: str, body: s.ShotSelectionUpdate, session: Session = Depends(get_session)):
    try:
        shot = get_or_404(session, Shot, shot_id)
        for version_id in body.asset_version_ids:
            version = get_or_404(session, AssetVersion, version_id); asset = get_or_404(session, Asset, version.asset_id)
            if asset.project_id != shot.project_id: raise DomainRuleError("selected asset version must belong to shot project")
        shot.selected_asset_version_ids = list(dict.fromkeys(body.asset_version_ids)); session.commit(); session.refresh(shot); return shot
    except Exception as exc: fail(exc)

@router.post("/projects/{project_id}/assets/upload", response_model=s.AssetVersionRead, status_code=201)
async def upload_asset(project_id: str, request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
            raise DomainRuleError("only PNG, JPEG and WebP uploads are supported in phase 2")
        content = await file.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024: raise DomainRuleError("uploaded file exceeds the 10 MiB limit")
        validate_media_content(content, file.content_type)
        asset = Asset(project_id=project_id, asset_type="image", name=(file.filename or "upload")[:240])
        session.add(asset); session.flush()
        version = append_asset_version(session, request.app.state.storage, asset, content, file.content_type)
        session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)

@router.get("/projects/{project_id}/assets", response_model=list[s.AssetRead])
def list_assets(project_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(paged(select(Asset).where(Asset.project_id == project_id).order_by(Asset.created_at.desc(), Asset.id), limit, offset)).all()
    except Exception as exc: fail(exc)
@router.get("/assets/{asset_id}", response_model=s.AssetRead)
def get_asset(asset_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, Asset, asset_id)
    except Exception as exc: fail(exc)
@router.get("/assets/{asset_id}/versions", response_model=list[s.AssetVersionRead])
def list_versions(asset_id: str, session: Session = Depends(get_session)): return session.scalars(select(AssetVersion).where(AssetVersion.asset_id == asset_id).order_by(AssetVersion.version_number)).all()

@router.post("/projects/{project_id}/canvases", response_model=s.CanvasRead, status_code=201)
def create_canvas(project_id: str, body: s.CanvasCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        document = body.document or blank_canvas(); validate_canvas_document(session, project_id, document)
        record = CanvasDocument(project_id=project_id, name=body.name, document=document)
        session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/canvases", response_model=list[s.CanvasRead])
def list_canvases(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(CanvasDocument).where(CanvasDocument.project_id == project_id).order_by(CanvasDocument.updated_at.desc())).all()
    except Exception as exc: fail(exc)
@router.get("/canvases/{canvas_id}", response_model=s.CanvasRead)
def get_canvas(canvas_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, CanvasDocument, canvas_id)
    except Exception as exc: fail(exc)
@router.put("/canvases/{canvas_id}", response_model=s.CanvasRead)
def update_canvas(canvas_id: str, body: s.CanvasUpdate, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, CanvasDocument, canvas_id)
        if record.revision != body.expected_revision: raise ConflictError("Canvas revision conflict; refresh before saving")
        validate_canvas_document(session, record.project_id, body.document)
        record.document, record.revision = body.document, record.revision + 1
        if body.name is not None: record.name = body.name
        session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.post("/canvases/{canvas_id}/snapshots", response_model=s.CanvasSnapshotRead, status_code=201)
def snapshot_canvas(canvas_id: str, body: s.CanvasSnapshotCreate, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, CanvasDocument, canvas_id)
        snapshot = CanvasSnapshot(canvas_id=record.id, revision=record.revision, label=body.label, document=record.document)
        session.add(snapshot); session.commit(); session.refresh(snapshot); return snapshot
    except Exception as exc: fail(exc)
@router.get("/canvases/{canvas_id}/snapshots", response_model=list[s.CanvasSnapshotRead])
def list_canvas_snapshots(canvas_id: str, session: Session = Depends(get_session)):
    get_or_404(session, CanvasDocument, canvas_id); return session.scalars(select(CanvasSnapshot).where(CanvasSnapshot.canvas_id == canvas_id).order_by(CanvasSnapshot.revision.desc())).all()
@router.post("/projects/{project_id}/scripts", response_model=s.ScriptRead, status_code=201)
def create_script(project_id: str, body: s.ScriptCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); script = Script(project_id=project_id, title=body.title, source_format=body.source_format, current_version_number=1); session.add(script); session.flush(); session.add(ScriptVersion(script_id=script.id, version_number=1, content=body.content)); session.commit(); session.refresh(script); return script
    except Exception as exc: fail(exc)
@router.post("/projects/{project_id}/timelines", response_model=s.TimelineRead, status_code=201)
def create_timeline(project_id: str, body: s.TimelineCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        if session.scalar(select(Timeline).where(Timeline.project_id == project_id)): raise ConflictError("project already has a timeline")
        timeline = Timeline(project_id=project_id, name=body.name); session.add(timeline); session.commit(); session.refresh(timeline); return timeline
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/timeline", response_model=s.TimelineRead)
def get_timeline(project_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); timeline = session.scalar(select(Timeline).where(Timeline.project_id == project_id))
        if not timeline: raise NotFoundError("Timeline not found")
        return timeline
    except Exception as exc: fail(exc)
@router.post("/timelines/{timeline_id}/tracks", response_model=s.TimelineTrackRead, status_code=201)
def create_timeline_track(timeline_id: str, body: s.TimelineTrackCreate, session: Session = Depends(get_session)):
    try:
        timeline = get_or_404(session, Timeline, timeline_id)
        if body.kind not in {"video", "audio", "subtitle"}: raise DomainRuleError("invalid timeline track kind")
        track = TimelineTrack(timeline_id=timeline.id, **body.model_dump()); session.add(track); session.commit(); session.refresh(track); return track
    except IntegrityError: session.rollback(); raise ConflictError("timeline track position already exists")
    except Exception as exc: fail(exc)
@router.get("/timelines/{timeline_id}/tracks", response_model=list[s.TimelineTrackRead])
def list_timeline_tracks(timeline_id: str, session: Session = Depends(get_session)):
    get_or_404(session, Timeline, timeline_id); return session.scalars(select(TimelineTrack).where(TimelineTrack.timeline_id == timeline_id).order_by(TimelineTrack.position, TimelineTrack.id)).all()
@router.post("/timeline-tracks/{track_id}/clips", response_model=s.TimelineClipRead, status_code=201)
def create_timeline_clip(track_id: str, body: s.TimelineClipCreate, session: Session = Depends(get_session)):
    try:
        track = get_or_404(session, TimelineTrack, track_id); timeline = get_or_404(session, Timeline, track.timeline_id)
        version = get_or_404(session, AssetVersion, body.asset_version_id); asset = get_or_404(session, Asset, version.asset_id)
        if asset.project_id != timeline.project_id: raise DomainRuleError("timeline clip asset version must belong to timeline project")
        if track.kind == "video" and not (version.mime_type.startswith("image/") or version.mime_type.startswith("video/")):
            raise DomainRuleError("video tracks require an image or video asset version")
        if track.kind == "audio" and not version.mime_type.startswith("audio/"):
            raise DomainRuleError("audio tracks require an audio asset version")
        if track.kind == "subtitle":
            raise DomainRuleError("subtitle tracks do not accept binary asset clips")
        if body.out_seconds is not None and body.out_seconds <= body.in_seconds: raise DomainRuleError("clip out_seconds must be greater than in_seconds")
        clip = TimelineClip(track_id=track.id, **body.model_dump()); session.add(clip); session.commit(); session.refresh(clip); return clip
    except Exception as exc: fail(exc)
@router.get("/timeline-tracks/{track_id}/clips", response_model=list[s.TimelineClipRead])
def list_timeline_clips(track_id: str, session: Session = Depends(get_session)):
    get_or_404(session, TimelineTrack, track_id); return session.scalars(select(TimelineClip).where(TimelineClip.track_id == track_id).order_by(TimelineClip.position_seconds, TimelineClip.id)).all()
@router.patch("/timeline-clips/{clip_id}", response_model=s.TimelineClipRead)
def patch_timeline_clip(clip_id: str, body: s.TimelineClipUpdate, session: Session = Depends(get_session)):
    try:
        clip = get_or_404(session, TimelineClip, clip_id); values = body.model_dump(exclude_none=True)
        in_seconds = values.get("in_seconds", clip.in_seconds); out_seconds = values.get("out_seconds", clip.out_seconds)
        if out_seconds is not None and out_seconds <= in_seconds: raise DomainRuleError("clip out_seconds must be greater than in_seconds")
        for key, value in values.items(): setattr(clip, key, value)
        session.commit(); session.refresh(clip); return clip
    except Exception as exc: fail(exc)
@router.post("/timelines/{timeline_id}/exports", response_model=s.ExportJobRead, status_code=201)
def create_export_job(timeline_id: str, body: s.ExportJobCreate, session: Session = Depends(get_session)):
    try:
        timeline = get_or_404(session, Timeline, timeline_id)
        if body.output_format not in {"mp4"}: raise DomainRuleError("unsupported export format")
        job = ExportJob(project_id=timeline.project_id, timeline_id=timeline.id, output_format=body.output_format)
        session.add(job); session.commit(); session.refresh(job); return job
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/exports", response_model=list[s.ExportJobRead])
def list_export_jobs(project_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); return session.scalars(select(ExportJob).where(ExportJob.project_id == project_id).order_by(ExportJob.created_at.desc(), ExportJob.id)).all()
    except Exception as exc: fail(exc)
@router.get("/exports/{export_id}/preflight", response_model=s.ExportPreflightRead)
def export_preflight(export_id: str, request: Request, session: Session = Depends(get_session)):
    job = get_or_404(session, ExportJob, export_id)
    return request.app.state.export_runner.exporter.preflight(session, job)
@router.post("/exports/{export_id}/run", response_model=s.ExportJobRead)
def run_export_job(export_id: str, request: Request, session: Session = Depends(get_session)):
    try:
        job = get_or_404(session, ExportJob, export_id)
        if job.status not in {"draft", "blocked", "failed"}: raise ConflictError("export is already queued or completed")
        preflight = request.app.state.export_runner.exporter.preflight(session, job)
        if not preflight["ready"]:
            job.status, job.progress, job.error_message = "blocked", 0, preflight["reason"]
            session.commit(); session.refresh(job); return job
        job.status, job.progress, job.error_message = "queued", 0, None
        session.commit(); session.refresh(job)
        threading.Thread(target=request.app.state.export_runner.run, args=(job.id,), daemon=True).start()
        return job
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/scripts", response_model=list[s.ScriptRead])
def list_scripts(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(Script).where(Script.project_id == project_id)).all()
    except Exception as exc: fail(exc)
@router.post("/scripts/{script_id}/versions", response_model=s.ScriptVersionRead, status_code=201)
def add_script_version(script_id: str, body: s.ScriptVersionCreate, session: Session = Depends(get_session)):
    try:
        script = get_or_404(session, Script, script_id); script.current_version_number += 1; version = ScriptVersion(script_id=script.id, version_number=script.current_version_number, content=body.content); session.add(version); session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)
@router.get("/scripts/{script_id}/versions", response_model=list[s.ScriptVersionRead])
def list_script_versions(script_id: str, session: Session = Depends(get_session)):
    get_or_404(session, Script, script_id); return session.scalars(select(ScriptVersion).where(ScriptVersion.script_id == script_id).order_by(ScriptVersion.version_number)).all()
@router.post("/projects/{project_id}/scripts/{script_id}/versions/{version_id}/extract-candidates", response_model=list[s.ScriptCandidateRead], status_code=201)
def extract_script_candidates(project_id: str, script_id: str, version_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); script = get_or_404(session, Script, script_id); version = get_or_404(session, ScriptVersion, version_id)
        if script.project_id != project_id or version.script_id != script_id: raise DomainRuleError("script version must belong to the requested project and script")
        for item in extract_candidates(version.content):
            existing = session.scalar(select(ScriptAssetCandidate).where(ScriptAssetCandidate.script_version_id == version.id, ScriptAssetCandidate.kind == item["kind"], ScriptAssetCandidate.name == item["name"]))
            if not existing: session.add(ScriptAssetCandidate(project_id=project_id, script_version_id=version.id, **item))
        session.commit(); return session.scalars(select(ScriptAssetCandidate).where(ScriptAssetCandidate.script_version_id == version.id).order_by(ScriptAssetCandidate.created_at, ScriptAssetCandidate.id)).all()
    except Exception as exc: fail(exc)
@router.post("/script-candidates/{candidate_id}/confirm", response_model=s.ScriptCandidateRead)
def confirm_script_candidate(candidate_id: str, session: Session = Depends(get_session)):
    try:
        candidate = get_or_404(session, ScriptAssetCandidate, candidate_id)
        if candidate.status != "pending": return candidate
        models = {"character": Character, "scene": Scene, "prop": Prop}
        model = models.get(candidate.kind)
        if model:
            entity = next((item for item in session.scalars(select(model).where(model.project_id == candidate.project_id)).all() if item.name.casefold() == candidate.name.casefold()), None)
            if not entity:
                entity = model(project_id=candidate.project_id, name=candidate.name, description=candidate.description); session.add(entity); session.flush()
            candidate.entity_id = entity.id
        candidate.status = "confirmed"; session.commit(); session.refresh(candidate); return candidate
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/script-candidates", response_model=list[s.ScriptCandidateRead])
def list_script_candidates(project_id: str, status: str | None = None, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id)
        query = select(ScriptAssetCandidate).where(ScriptAssetCandidate.project_id == project_id).order_by(ScriptAssetCandidate.created_at, ScriptAssetCandidate.id)
        if status:
            if status not in {"pending", "confirmed", "ignored"}: raise DomainRuleError("invalid candidate status")
            query = query.where(ScriptAssetCandidate.status == status)
        return session.scalars(query).all()
    except Exception as exc: fail(exc)
@router.post("/script-candidates/{candidate_id}/ignore", response_model=s.ScriptCandidateRead)
def ignore_script_candidate(candidate_id: str, session: Session = Depends(get_session)):
    try:
        candidate = get_or_404(session, ScriptAssetCandidate, candidate_id); candidate.status = "ignored"; session.commit(); session.refresh(candidate); return candidate
    except Exception as exc: fail(exc)
@router.get("/scripts/{script_id}/versions/{base_version_id}/compare/{target_version_id}", response_model=s.VersionComparisonRead)
def compare_script_versions(script_id: str, base_version_id: str, target_version_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Script, script_id); base = get_or_404(session, ScriptVersion, base_version_id); target = get_or_404(session, ScriptVersion, target_version_id)
        if base.script_id != script_id or target.script_id != script_id: raise DomainRuleError("script versions must belong to the requested script")
        diff = "".join(difflib.unified_diff(base.content.splitlines(keepends=True), target.content.splitlines(keepends=True), fromfile=f"v{base.version_number}", tofile=f"v{target.version_number}"))
        return {"base_version_id": base.id, "target_version_id": target.id, "base_version_number": base.version_number, "target_version_number": target.version_number, "unified_diff": diff}
    except Exception as exc: fail(exc)
@router.post("/scripts/{script_id}/versions/{version_id}/restore", response_model=s.ScriptVersionRead, status_code=201)
def restore_script_version(script_id: str, version_id: str, session: Session = Depends(get_session)):
    try:
        script = get_or_404(session, Script, script_id); source = get_or_404(session, ScriptVersion, version_id)
        if source.script_id != script.id: raise DomainRuleError("script version must belong to the requested script")
        script.current_version_number += 1; version = ScriptVersion(script_id=script.id, version_number=script.current_version_number, content=source.content)
        session.add(version); session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)
@router.post("/projects/{project_id}/prompt-templates", response_model=s.PromptTemplateRead, status_code=201)
def create_prompt_template(project_id: str, body: s.PromptTemplateCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); prompt = PromptTemplate(project_id=project_id, name=body.name, capability=body.capability, current_version_number=1); session.add(prompt); session.flush(); session.add(PromptVersion(prompt_template_id=prompt.id, version_number=1, template=body.template, metadata_json=body.metadata)); session.commit(); session.refresh(prompt); return prompt
    except Exception as exc: fail(exc)
@router.post("/prompt-templates/{template_id}/versions", response_model=s.PromptVersionRead, status_code=201)
def add_prompt_version(template_id: str, body: s.PromptVersionCreate, session: Session = Depends(get_session)):
    try:
        prompt = get_or_404(session, PromptTemplate, template_id); prompt.current_version_number += 1; version = PromptVersion(prompt_template_id=prompt.id, version_number=prompt.current_version_number, template=body.template, metadata_json=body.metadata); session.add(version); session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)
@router.get("/prompt-templates/{template_id}/versions", response_model=list[s.PromptVersionRead])
def list_prompt_versions(template_id: str, session: Session = Depends(get_session)):
    get_or_404(session, PromptTemplate, template_id); return session.scalars(select(PromptVersion).where(PromptVersion.prompt_template_id == template_id).order_by(PromptVersion.version_number)).all()
@router.get("/prompt-templates/{template_id}/versions/{base_version_id}/compare/{target_version_id}", response_model=s.VersionComparisonRead)
def compare_prompt_versions(template_id: str, base_version_id: str, target_version_id: str, session: Session = Depends(get_session)):
    try:
        get_or_404(session, PromptTemplate, template_id); base = get_or_404(session, PromptVersion, base_version_id); target = get_or_404(session, PromptVersion, target_version_id)
        if base.prompt_template_id != template_id or target.prompt_template_id != template_id: raise DomainRuleError("prompt versions must belong to the requested template")
        diff = "".join(difflib.unified_diff(base.template.splitlines(keepends=True), target.template.splitlines(keepends=True), fromfile=f"v{base.version_number}", tofile=f"v{target.version_number}"))
        return {"base_version_id": base.id, "target_version_id": target.id, "base_version_number": base.version_number, "target_version_number": target.version_number, "unified_diff": diff}
    except Exception as exc: fail(exc)
@router.post("/prompt-templates/{template_id}/versions/{version_id}/restore", response_model=s.PromptVersionRead, status_code=201)
def restore_prompt_version(template_id: str, version_id: str, session: Session = Depends(get_session)):
    try:
        prompt = get_or_404(session, PromptTemplate, template_id); source = get_or_404(session, PromptVersion, version_id)
        if source.prompt_template_id != prompt.id: raise DomainRuleError("prompt version must belong to the requested template")
        prompt.current_version_number += 1; version = PromptVersion(prompt_template_id=prompt.id, version_number=prompt.current_version_number, template=source.template, metadata_json=source.metadata_json)
        session.add(version); session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)
@router.post("/projects/{project_id}/scripts/compile-shots", response_model=list[s.ShotRead], status_code=201)
def compile_script_shots(project_id: str, body: s.ScriptShotCompileRequest, session: Session = Depends(get_session)):
    try:
        get_or_404(session, Project, project_id); version = get_or_404(session, ScriptVersion, body.version_id); script = get_or_404(session, Script, version.script_id)
        if script.project_id != project_id: raise DomainRuleError("script version must belong to project")
        paragraphs = [part.strip() for part in version.content.replace("\r\n", "\n").split("\n\n") if part.strip()]
        existing = session.scalars(select(Shot.sequence_number).where(Shot.project_id == project_id)).all(); start = max(existing, default=0)
        shots = [Shot(project_id=project_id, sequence_number=start + index, title=f"Draft shot {start + index}", description=paragraph, duration_seconds=body.default_duration_seconds, status="draft") for index, paragraph in enumerate(paragraphs, start=1)]
        session.add_all(shots); session.commit(); [session.refresh(shot) for shot in shots]; return shots
    except Exception as exc: fail(exc)
@router.post("/canvases/{canvas_id}/context", response_model=s.CanvasContextRead)
def get_canvas_context(canvas_id: str, body: s.CanvasContextRequest, session: Session = Depends(get_session)):
    try: return canvas_context(session, canvas_id, body.selected_node_ids)
    except Exception as exc: fail(exc)
@router.post("/director/runs", response_model=s.AgentRunRead, status_code=201)
def create_director_run(body: s.DirectorPlanRequest, session: Session = Depends(get_session)):
    try:
        run = create_plan(session, body.project_id, body.canvas_id, body.selected_node_ids, body.message)
        session.commit(); session.refresh(run); return run
    except Exception as exc: fail(exc)
@router.get("/director/runs", response_model=list[s.AgentRunRead])
def list_director_runs(project_id: str, session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(select(AgentRun).where(AgentRun.project_id == project_id).order_by(AgentRun.created_at.desc())).all()
    except Exception as exc: fail(exc)
@router.get("/director/runs/{run_id}", response_model=s.AgentRunRead)
def get_director_run(run_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, AgentRun, run_id)
    except Exception as exc: fail(exc)
@router.get("/director/runs/{run_id}/steps", response_model=list[s.AgentStepRead])
def list_director_steps(run_id: str, session: Session = Depends(get_session)):
    get_or_404(session, AgentRun, run_id); return session.scalars(select(AgentStep).where(AgentStep.agent_run_id == run_id).order_by(AgentStep.sequence_number)).all()
@router.get("/director/runs/{run_id}/tool-calls", response_model=list[s.ToolCallRead])
def list_director_tools(run_id: str, session: Session = Depends(get_session)):
    steps = session.scalars(select(AgentStep.id).where(AgentStep.agent_run_id == run_id)).all(); return session.scalars(select(ToolCall).where(ToolCall.agent_step_id.in_(steps))).all()
@router.post("/director/runs/{run_id}/review", response_model=s.AgentRunRead)
def review_director_run(run_id: str, session: Session = Depends(get_session)):
    try:
        run = review_run(session, get_or_404(session, AgentRun, run_id))
        session.commit(); session.refresh(run); return run
    except Exception as exc: fail(exc)
@router.post("/director/runs/{run_id}/cancel", response_model=s.AgentRunRead)
def cancel_director_run(run_id: str, session: Session = Depends(get_session)):
    try:
        run = cancel_run(session, get_or_404(session, AgentRun, run_id))
        session.commit(); session.refresh(run); return run
    except Exception as exc: fail(exc)
@router.post("/director/runs/{run_id}/retry", response_model=s.AgentRunRead, status_code=201)
def retry_director_run(run_id: str, session: Session = Depends(get_session)):
    try:
        run = retry_run(session, get_or_404(session, AgentRun, run_id))
        session.commit(); session.refresh(run); return run
    except Exception as exc: fail(exc)
@router.post("/assets/{asset_id}/versions", response_model=s.AssetVersionRead, status_code=201)
def add_version(asset_id: str, body: s.AssetVersionCreate, request: Request, session: Session = Depends(get_session)):
    try:
        asset = get_or_404(session, Asset, asset_id)
        version = append_asset_version(session, request.app.state.storage, asset, base64.b64decode(body.content_base64, validate=True), body.mime_type, body.metadata)
        session.commit(); session.refresh(version); return version
    except Exception as exc: fail(exc)
@router.get("/asset-versions/{version_id}/relations", response_model=list[s.RelationRead])
def list_relations(version_id: str, session: Session = Depends(get_session)):
    return session.scalars(select(AssetRelation).where((AssetRelation.source_asset_version_id == version_id) | (AssetRelation.target_asset_version_id == version_id))).all()

@router.get("/providers", response_model=list[s.ProviderRead])
def list_providers(session: Session = Depends(get_session)):
    seed_catalog(session); return session.scalars(select(ProviderDefinition).order_by(ProviderDefinition.id)).all()
@router.post("/providers", response_model=s.ProviderRead, status_code=201)
def create_provider(body: s.ProviderDefinitionWrite, session: Session = Depends(get_session)):
    try:
        if session.get(ProviderDefinition, body.id): raise ConflictError("provider id already exists")
        record = ProviderDefinition(**body.model_dump())
        session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.post("/provider-connections", response_model=s.ProviderConnectionRead, status_code=201)
def create_provider_connection(body: s.ProviderConnectionCreate, session: Session = Depends(get_session)):
    try:
        get_or_404(session, ProviderDefinition, body.provider_definition_id)
        record = ProviderConnection(**body.model_dump())
        session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.get("/provider-connections", response_model=list[s.ProviderConnectionRead])
def list_provider_connections(provider_definition_id: str | None = None, session: Session = Depends(get_session)):
    query = select(ProviderConnection).order_by(ProviderConnection.created_at.desc(), ProviderConnection.id)
    if provider_definition_id: query = query.where(ProviderConnection.provider_definition_id == provider_definition_id)
    return session.scalars(query).all()
@router.get("/provider-connections/{connection_id}", response_model=s.ProviderConnectionRead)
def get_provider_connection(connection_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, ProviderConnection, connection_id)
    except Exception as exc: fail(exc)
@router.patch("/provider-connections/{connection_id}", response_model=s.ProviderConnectionRead)
def patch_provider_connection(connection_id: str, body: s.ProviderConnectionUpdate, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, ProviderConnection, connection_id)
        for key, value in body.model_dump(exclude_none=True).items(): setattr(record, key, value)
        session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.post("/provider-connections/{connection_id}/credential", status_code=204)
def write_connection_credential(connection_id: str, body: s.ConnectionCredentialWrite, request: Request, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, ProviderConnection, connection_id)
        reference = record.secret_ref or f"moonveil/provider-connection/{record.id}"
        request.app.state.secret_store.set_secret(reference, body.secret)
        record.secret_ref, record.status, record.last_test_status, record.last_error_code = reference, "configured", "not_tested", None
        session.commit()
    except SecretStoreError as exc: raise DomainRuleError(str(exc))
    except Exception as exc: fail(exc)
@router.post("/provider-connections/{connection_id}/test", response_model=s.ProviderConnectionTestRead)
def test_provider_connection(connection_id: str, request: Request, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, ProviderConnection, connection_id)
        has_secret = bool(record.secret_ref and request.app.state.secret_store.get_secret(record.secret_ref))
        record.last_tested_at = datetime.now(timezone.utc)
        # Default test is deliberately offline: it proves connection completeness without a billable call.
        record.last_test_status = "ready_for_live_test" if has_secret and record.base_url else "incomplete"
        record.last_error_code = None if record.last_test_status == "ready_for_live_test" else "connection_incomplete"
        record.status = "configured" if has_secret else "unconfigured"
        session.commit()
        return {"status": record.last_test_status, "remote_test_performed": False, "last_error_code": record.last_error_code}
    except SecretStoreError as exc: raise DomainRuleError(str(exc))
    except Exception as exc: fail(exc)
@router.get("/models", response_model=list[s.ModelRead])
def list_models(capability: str | None = Query(default=None), session: Session = Depends(get_session)):
    seed_catalog(session); records = session.scalars(select(ModelDefinition).where(ModelDefinition.enabled.is_(True))).all()
    return [record for record in records if not capability or capability in record.capabilities]
@router.get("/model-recommendations", response_model=list[s.ModelRecommendationRead])
def list_model_recommendations(capability: str = Query(min_length=1), input_roles: list[str] = Query(default=[]), aspect_ratio: str | None = None, duration: float | None = Query(default=None, gt=0, le=600), configured_only: bool = False, session: Session = Depends(get_session)):
    seed_catalog(session)
    return [item.as_dict() for item in recommend_models(session, capability=capability, input_roles=input_roles, aspect_ratio=aspect_ratio, duration=duration, configured_only=configured_only)]
@router.post("/models", response_model=s.ModelRead, status_code=201)
def create_model(body: s.ModelDefinitionWrite, session: Session = Depends(get_session)):
    try:
        get_or_404(session, ProviderDefinition, body.provider_id)
        if body.provider_connection_id:
            connection = get_or_404(session, ProviderConnection, body.provider_connection_id)
            if connection.provider_definition_id != body.provider_id: raise DomainRuleError("model connection must belong to its provider")
        record = ModelDefinition(**body.model_dump()); session.add(record); session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)
@router.patch("/models/{model_id}", response_model=s.ModelRead)
def patch_model(model_id: str, body: s.ModelDefinitionWrite, session: Session = Depends(get_session)):
    try:
        record = get_or_404(session, ModelDefinition, model_id)
        if body.id != model_id: raise DomainRuleError("model id cannot be changed")
        get_or_404(session, ProviderDefinition, body.provider_id)
        if body.provider_connection_id:
            connection = get_or_404(session, ProviderConnection, body.provider_connection_id)
            if connection.provider_definition_id != body.provider_id: raise DomainRuleError("model connection must belong to its provider")
        for key, value in body.model_dump().items(): setattr(record, key, value)
        session.commit(); session.refresh(record); return record
    except Exception as exc: fail(exc)

def job_parameters(body: s.JobCreate) -> dict:
    parameters = {"aspect_ratio": body.aspect_ratio, "seed": body.seed}
    if body.duration is not None: parameters["duration"] = body.duration
    if body.capability == "image_to_video" and "duration" not in parameters: parameters["duration"] = 5
    return parameters


def validate_job(body: s.JobCreate, session: Session) -> ModelDefinition:
    get_or_404(session, Project, body.project_id)
    model = get_or_404(session, ModelDefinition, body.model_id)
    provider = get_or_404(session, ProviderDefinition, model.provider_id)
    if not provider.enabled: raise DomainRuleError("provider is disabled")
    if not model.enabled or body.capability not in model.capabilities: raise DomainRuleError("model does not support requested capability")
    if body.shot_id and get_or_404(session, Shot, body.shot_id).project_id != body.project_id: raise DomainRuleError("shot must belong to project")
    references = body.reference_asset_version_ids + ([body.start_frame_asset_version_id] if body.start_frame_asset_version_id else [])
    for version_id in references:
        version = get_or_404(session, AssetVersion, version_id); asset = get_or_404(session, Asset, version.asset_id)
        if asset.project_id != body.project_id: raise DomainRuleError("input asset version must belong to project")
        if body.capability == "text_to_image" and version_id in body.reference_asset_version_ids and not version.mime_type.startswith("image/"):
            raise DomainRuleError("text_to_image references must be images")
        if version_id == body.start_frame_asset_version_id and not version.mime_type.startswith("image/"):
            raise DomainRuleError("start frame must be an image asset version")
    if body.capability == "image_to_video" and not body.start_frame_asset_version_id: raise DomainRuleError("image_to_video requires a start frame")
    if len(body.reference_asset_version_ids) > model.max_reference_images: raise DomainRuleError("too many reference images for model")
    if body.aspect_ratio not in model.supported_ratios: raise DomainRuleError("unsupported aspect_ratio for model")
    if body.duration is not None and model.supported_durations and body.duration not in model.supported_durations: raise DomainRuleError("unsupported duration for model")
    validate_parameter_schema(model.parameter_schema, job_parameters(body))
    return model

def job_payload(body: s.JobCreate) -> tuple[dict, dict, str]:
    inputs = {"prompt": body.prompt, "reference_asset_version_ids": body.reference_asset_version_ids, "start_frame_asset_version_id": body.start_frame_asset_version_id}
    parameters = job_parameters(body)
    fingerprint = request_fingerprint({"project_id": body.project_id, "shot_id": body.shot_id, "model_id": body.model_id, "capability": body.capability, "inputs": inputs, "parameters": parameters})
    return inputs, parameters, fingerprint

def confirmation_token(request: Request, fingerprint: str, estimate: float | None, expires_at: datetime) -> str:
    payload = json.dumps({"fingerprint": fingerprint, "estimate": estimate, "expires": expires_at.isoformat()}, separators=(",", ":"), sort_keys=True)
    signing_key = request.app.state.confirmation_key.encode("utf-8")
    signature = hmac.new(signing_key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{payload}.{signature}".encode("utf-8")).decode("ascii")

def validate_confirmation(request: Request, token: str | None, fingerprint: str) -> datetime:
    if not token: raise DomainRuleError("real generation requires a current cost confirmation")
    try:
        payload, signature = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8").rsplit(".", 1)
        expected = hmac.new(request.app.state.confirmation_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
        body = json.loads(payload); expires_at = datetime.fromisoformat(body["expires"])
    except Exception as exc: raise DomainRuleError("invalid cost confirmation") from exc
    if not hmac.compare_digest(signature, expected) or body.get("fingerprint") != fingerprint or expires_at <= datetime.now(timezone.utc):
        raise DomainRuleError("expired or mismatched cost confirmation")
    return expires_at

@router.post("/generation-estimates", response_model=s.CostEstimateRead)
def estimate_generation(body: s.CostEstimateRequest, request: Request, session: Session = Depends(get_session)):
    try:
        model = validate_job(body, session); inputs, parameters, fingerprint = job_payload(body)
        if model.provider_id == "fake-provider":
            cost = request.app.state.runner.provider.estimate_cost(body.capability, parameters)
            return {"amount": float(cost), "currency": "USD", "status": "known", "requires_confirmation": False, "pricing_snapshot": {"source": "fake"}}
        temporary = GenerationJob(provider_id=model.provider_id, provider_connection_id=model.provider_connection_id, model_id=model.id, project_id=body.project_id, capability=body.capability, idempotency_key="estimate-" + body.idempotency_key, input_snapshot=inputs, parameter_snapshot=parameters)
        estimate = request.app.state.runner._provider_for(session, temporary).estimate_cost(body.capability, parameters)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
        return {"amount": estimate.amount, "currency": estimate.currency, "status": estimate.status, "requires_confirmation": True, "confirmation_token": confirmation_token(request, fingerprint, estimate.amount, expires_at), "expires_at": expires_at, "pricing_snapshot": estimate.pricing_snapshot or {}}
    except Exception as exc: fail(exc)

@router.post("/generation-jobs", response_model=s.JobRead, status_code=201)
def create_job(body: s.JobCreate, request: Request, session: Session = Depends(get_session)):
    try:
        inputs, parameters, fingerprint = job_payload(body)
        existing = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == body.idempotency_key))
        if existing:
            if existing.request_fingerprint != fingerprint: raise ConflictError("idempotency_key was already used for a different request")
            return existing
        model = validate_job(body, session)
        if model.provider_id == "fake-provider":
            request.app.state.runner.provider.validate_request(body.capability, inputs, parameters)
            cost, cost_status, confirmation_required, pricing = request.app.state.runner.provider.estimate_cost(body.capability, parameters), "known", False, {"source": "fake"}
            expires_at = None
        else:
            expires_at = validate_confirmation(request, body.cost_confirmation_token, fingerprint)
            temporary = GenerationJob(provider_id=model.provider_id, provider_connection_id=model.provider_connection_id, model_id=model.id, project_id=body.project_id, capability=body.capability, idempotency_key="validation-" + body.idempotency_key, input_snapshot=inputs, parameter_snapshot=parameters)
            estimate = request.app.state.runner._provider_for(session, temporary).estimate_cost(body.capability, parameters)
            cost, cost_status, confirmation_required, pricing = estimate.amount, estimate.status, True, estimate.pricing_snapshot or {}
        job = GenerationJob(project_id=body.project_id, shot_id=body.shot_id, provider_id=model.provider_id, provider_connection_id=model.provider_connection_id, model_id=model.id, capability=body.capability, status="draft", idempotency_key=body.idempotency_key, request_fingerprint=fingerprint, input_snapshot=inputs, parameter_snapshot=parameters, estimated_cost=cost, cost_estimate_status=cost_status, requires_confirmation=confirmation_required, pricing_snapshot=pricing, confirmation_token_hash=hashlib.sha256(body.cost_confirmation_token.encode()).hexdigest() if body.cost_confirmation_token else None, confirmation_expires_at=expires_at)
        session.add(job); session.flush(); transition_job(session, job, "queued"); session.commit(); session.refresh(job); schedule(request); return job
    except IntegrityError:
        session.rollback()
        existing = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == body.idempotency_key))
        if existing and existing.request_fingerprint == fingerprint: return existing
        raise ConflictError("idempotency_key conflicts with an existing request")
    except Exception as exc: fail(exc)
@router.post("/generation-results/{result_id}/retake", response_model=s.JobRead, status_code=201)
def retake_generation_result(result_id: str, body: s.RetakeRequest, request: Request, session: Session = Depends(get_session)):
    try:
        result = get_or_404(session, GenerationResult, result_id); source = get_or_404(session, GenerationJob, result.job_id)
        inputs, parameters = source.input_snapshot, source.parameter_snapshot
        job = s.JobCreate(project_id=source.project_id, shot_id=source.shot_id, model_id=source.model_id, capability=source.capability, idempotency_key=body.idempotency_key, prompt=body.prompt or inputs["prompt"], aspect_ratio=parameters.get("aspect_ratio", "1:1"), seed=parameters.get("seed"), reference_asset_version_ids=inputs.get("reference_asset_version_ids", []), start_frame_asset_version_id=inputs.get("start_frame_asset_version_id"), duration=parameters.get("duration"), cost_confirmation_token=body.cost_confirmation_token)
        return create_job(job, request, session)
    except Exception as exc: fail(exc)
@router.get("/generation-jobs", response_model=list[s.JobRead])
def list_jobs(project_id: str | None = None, status: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    if status: require_choice(status, JOB_STATUSES, "job status")
    query = select(GenerationJob).order_by(GenerationJob.created_at.desc(), GenerationJob.id)
    if project_id: query = query.where(GenerationJob.project_id == project_id)
    if status: query = query.where(GenerationJob.status == status)
    return session.scalars(paged(query, limit, offset)).all()
@router.get("/generation-jobs/{job_id}", response_model=s.JobRead)
def get_job(job_id: str, session: Session = Depends(get_session)):
    try: return get_or_404(session, GenerationJob, job_id)
    except Exception as exc: fail(exc)
@router.post("/generation-jobs/{job_id}/cancel", response_model=s.JobRead)
def cancel_job(job_id: str, request: Request, session: Session = Depends(get_session)):
    try:
        job = get_or_404(session, GenerationJob, job_id)
        if job.status == "cancelled": return job
        if job.provider_id != "fake-provider" and job.provider_task_id and job.status in {"submitted", "running"}:
            job.cancellation_requested_at = datetime.now(timezone.utc)
            try:
                # The task id is persisted before polling, so cancellation forwards
                # to the same remote task and never creates a new submission.
                request.app.state.runner._provider_for(session, job).cancel(job.provider_task_id)
            except ProviderError as exc:
                job.error_code, job.error_message = "cancel_pending", str(exc)
                session.commit(); session.refresh(job); return job
        transition_job(session, job, "cancelled"); session.commit(); session.refresh(job); return job
    except Exception as exc: fail(exc)
@router.post("/generation-jobs/{job_id}/retry", response_model=s.JobRead)
def retry_job(job_id: str, request: Request, session: Session = Depends(get_session)):
    try:
        job = get_or_404(session, GenerationJob, job_id); transition_job(session, job, "queued")
        job.error_code = job.error_message = None; job.progress = 0; job.provider_task_id = None; session.commit(); session.refresh(job); schedule(request); return job
    except Exception as exc: fail(exc)
@router.get("/projects/{project_id}/costs", response_model=list[s.CostRead])
def project_costs(project_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    try: get_or_404(session, Project, project_id); return session.scalars(paged(select(CostRecord).where(CostRecord.project_id == project_id).order_by(CostRecord.created_at.desc(), CostRecord.id), limit, offset)).all()
    except Exception as exc: fail(exc)

@router.post("/director/runs/{run_id}/confirm-generation", response_model=s.JobRead, status_code=201)
def confirm_director_generation(run_id: str, body: s.DirectorConfirmRequest, request: Request, session: Session = Depends(get_session)):
    try:
        run = get_or_404(session, AgentRun, run_id)
        if run.status != "awaiting_confirmation": raise DomainRuleError("Director run is not awaiting generation confirmation")
        if body.job.project_id != run.project_id: raise DomainRuleError("Director job project does not match its run")
        job = create_job(body.job, request, session)
        step = session.scalar(select(AgentStep).where(AgentStep.agent_run_id == run.id, AgentStep.kind == "propose_generation"))
        if step:
            step.status = "submitted"
            call = session.scalar(select(ToolCall).where(ToolCall.agent_step_id == step.id))
            if call: call.status, call.output_payload = "succeeded", {"generation_job_id": job.id}
        transition_run(run, "executing", f"Generation job {job.id} submitted after explicit confirmation.")
        session.commit(); session.refresh(job); return job
    except Exception as exc: fail(exc)
