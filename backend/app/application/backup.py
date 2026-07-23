"""Portable, project-scoped backup bundles without credentials or live job state."""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import (
    Asset, AssetRelation, AssetVersion, CanvasDocument, CanvasSnapshot, Character,
    CharacterLook, Project, Prop, Scene, Script, ScriptAssetCandidate, ScriptVersion,
    Shot, Timeline, TimelineClip, TimelineTrack,
)
from app.infrastructure.storage import LocalStorageAdapter, suffix_for_mime


FORMAT = "moonveil-project-backup"
VERSION = 1
MAX_ENTRIES = 2_000
MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024


def _rows(session: Session, model, project_id: str) -> list[Any]:
    return session.scalars(select(model).where(model.project_id == project_id)).all()


def _pick(record: Any, *fields: str) -> dict[str, Any]:
    return {field: getattr(record, field) for field in fields}


def export_project_backup(session: Session, storage: LocalStorageAdapter, project_id: str) -> bytes:
    project = session.get(Project, project_id)
    if not project:
        raise LookupError("Project not found")
    characters = _rows(session, Character, project_id)
    character_ids = [item.id for item in characters]
    looks = session.scalars(select(CharacterLook).where(CharacterLook.character_id.in_(character_ids))).all() if character_ids else []
    assets = _rows(session, Asset, project_id)
    asset_ids = [item.id for item in assets]
    versions = session.scalars(select(AssetVersion).where(AssetVersion.asset_id.in_(asset_ids))).all() if asset_ids else []
    version_ids = [item.id for item in versions]
    timeline = session.scalar(select(Timeline).where(Timeline.project_id == project_id))
    tracks = session.scalars(select(TimelineTrack).where(TimelineTrack.timeline_id == timeline.id)).all() if timeline else []
    track_ids = [item.id for item in tracks]
    clips = session.scalars(select(TimelineClip).where(TimelineClip.track_id.in_(track_ids))).all() if track_ids else []
    scripts = _rows(session, Script, project_id)
    script_ids = [item.id for item in scripts]
    script_versions = session.scalars(select(ScriptVersion).where(ScriptVersion.script_id.in_(script_ids))).all() if script_ids else []
    script_version_ids = [item.id for item in script_versions]
    manifest = {
        "format": FORMAT, "version": VERSION,
        "project": _pick(project, "name", "description", "status"),
        "characters": [_pick(item, "id", "name", "description", "locked_traits", "allowed_variations", "forbidden_changes") for item in characters],
        "looks": [_pick(item, "id", "character_id", "name", "description", "is_default") for item in looks],
        "scenes": [_pick(item, "id", "name", "description", "environment", "time_of_day", "weather", "lighting") for item in _rows(session, Scene, project_id)],
        "props": [_pick(item, "id", "name", "description") for item in _rows(session, Prop, project_id)],
        "shots": [_pick(item, "id", "sequence_number", "title", "description", "duration_seconds", "status", "previous_shot_id", "summary", "dialogue", "action", "camera", "movement", "start_state", "end_state", "character_ids", "character_look_ids", "scene_id", "prop_ids", "selected_asset_version_ids") for item in _rows(session, Shot, project_id)],
        "canvases": [_pick(item, "id", "name", "document", "revision") for item in _rows(session, CanvasDocument, project_id)],
        "scripts": [_pick(item, "id", "title", "source_format", "current_version_number") for item in scripts],
        "script_versions": [_pick(item, "id", "script_id", "version_number", "content") for item in script_versions],
        "script_candidates": [_pick(item, "id", "script_version_id", "kind", "name", "description", "status", "entity_id") for item in session.scalars(select(ScriptAssetCandidate).where(ScriptAssetCandidate.script_version_id.in_(script_version_ids))).all()] if script_version_ids else [],
        "assets": [_pick(item, "id", "asset_type", "name", "status") for item in assets],
        "asset_versions": [_pick(item, "id", "asset_id", "version_number", "mime_type", "width", "height", "duration_seconds", "file_size", "checksum", "metadata_json") | {"content_path": f"assets/{item.id}.bin"} for item in versions],
        "relations": [_pick(item, "source_asset_version_id", "target_asset_version_id", "relation_type", "role", "metadata_json") for item in _rows(session, AssetRelation, project_id) if item.source_asset_version_id in version_ids and item.target_asset_version_id in version_ids],
        "timeline": _pick(timeline, "name") if timeline else None,
        "tracks": [_pick(item, "id", "kind", "position", "name") for item in tracks],
        "clips": [_pick(item, "track_id", "asset_version_id", "position_seconds", "in_seconds", "out_seconds") for item in clips],
    }
    canvas_ids = [item["id"] for item in manifest["canvases"]]
    manifest["canvas_snapshots"] = [_pick(item, "canvas_id", "revision", "label", "document") for item in session.scalars(select(CanvasSnapshot).where(CanvasSnapshot.canvas_id.in_(canvas_ids))).all()] if canvas_ids else []
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, separators=(",", ":")))
        for version in versions:
            content = storage.get(version.storage_uri)
            if hashlib.sha256(content).hexdigest() != version.checksum:
                raise ValueError(f"asset checksum mismatch: {version.id}")
            archive.writestr(f"assets/{version.id}.bin", content)
    return payload.getvalue()


def _open_manifest(content: bytes) -> tuple[zipfile.ZipFile, dict[str, Any]]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
        entries = archive.infolist()
        if len(entries) > MAX_ENTRIES or sum(item.file_size for item in entries) > MAX_UNCOMPRESSED_BYTES:
            raise ValueError("backup archive exceeds safety limits")
        if "manifest.json" not in archive.namelist():
            raise ValueError("backup manifest is missing")
        manifest = json.loads(archive.read("manifest.json"))
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        raise ValueError("invalid Moonveil backup archive") from exc
    if manifest.get("format") != FORMAT or manifest.get("version") != VERSION or not isinstance(manifest.get("project"), dict):
        raise ValueError("unsupported Moonveil backup format")
    return archive, manifest


def _mapped(value: Any, ids: dict[str, str]) -> Any:
    if isinstance(value, str):
        return ids.get(value, value)
    if isinstance(value, list):
        return [_mapped(item, ids) for item in value]
    if isinstance(value, dict):
        return {key: _mapped(item, ids) for key, item in value.items()}
    return value


def import_project_backup(session: Session, storage: LocalStorageAdapter, content: bytes) -> Project:
    archive, manifest = _open_manifest(content)
    written_uris: list[str] = []
    ids: dict[str, str] = {}
    try:
        source_project = manifest["project"]
        project = Project(name=str(source_project.get("name", "Restored project"))[:200], description=str(source_project.get("description", "")), status=str(source_project.get("status", "active")))
        session.add(project); session.flush()
        def add(items: list[dict[str, Any]], model, fields: tuple[str, ...], foreign: dict[str, str] | None = None):
            created = []
            for item in items:
                values = {field: item.get(field) for field in fields}
                if foreign:
                    values.update({column: project.id if old == "_project" else ids.get(item.get(old), item.get(old)) for column, old in foreign.items()})
                record = model(**values); session.add(record); session.flush(); ids[str(item["id"])] = record.id; created.append((item, record))
            return created
        characters = add(manifest.get("characters", []), Character, ("name", "description", "locked_traits", "allowed_variations", "forbidden_changes"), {"project_id": "_project"})
        for _, record in characters: record.project_id = project.id
        add(manifest.get("looks", []), CharacterLook, ("name", "description", "is_default"), {"character_id": "character_id"})
        scenes = add(manifest.get("scenes", []), Scene, ("name", "description", "environment", "time_of_day", "weather", "lighting"), {"project_id": "_project"})
        props = add(manifest.get("props", []), Prop, ("name", "description"), {"project_id": "_project"})
        for group in (scenes, props):
            for _, record in group: record.project_id = project.id
        scripts = add(manifest.get("scripts", []), Script, ("title", "source_format", "current_version_number"), {"project_id": "_project"})
        for _, record in scripts: record.project_id = project.id
        add(manifest.get("script_versions", []), ScriptVersion, ("version_number", "content"), {"script_id": "script_id"})
        assets = add(manifest.get("assets", []), Asset, ("asset_type", "name", "status"), {"project_id": "_project"})
        for _, record in assets: record.project_id = project.id
        for item in manifest.get("asset_versions", []):
            path = str(item.get("content_path", ""))
            if not path.startswith("assets/") or path not in archive.namelist(): raise ValueError("backup asset content is missing")
            raw = archive.read(path)
            if len(raw) != item.get("file_size") or hashlib.sha256(raw).hexdigest() != item.get("checksum"): raise ValueError("backup asset checksum mismatch")
            asset_id = ids.get(str(item.get("asset_id")))
            if not asset_id: raise ValueError("backup references an unknown asset")
            stored = storage.put(project.id, raw, str(item.get("mime_type")), suffix_for_mime(str(item.get("mime_type")))); written_uris.append(stored.uri)
            record = AssetVersion(asset_id=asset_id, version_number=int(item.get("version_number")), storage_uri=stored.uri, mime_type=stored.mime_type, width=item.get("width"), height=item.get("height"), duration_seconds=item.get("duration_seconds"), file_size=stored.file_size, checksum=stored.checksum, metadata_json=item.get("metadata_json") or {})
            session.add(record); session.flush(); ids[str(item["id"])] = record.id
        for _, asset in assets:
            asset.next_version_number = max((int(item.get("version_number", 0)) for item in manifest.get("asset_versions", []) if ids.get(str(item.get("asset_id"))) == asset.id), default=0)
        canvases = add(manifest.get("canvases", []), CanvasDocument, ("name", "document", "revision"), {"project_id": "_project"})
        for _, record in canvases: record.project_id = project.id
        for item, record in canvases: record.document = _mapped(item.get("document", {}), ids)
        for item in manifest.get("canvas_snapshots", []):
            canvas_id = ids.get(str(item.get("canvas_id")))
            if canvas_id: session.add(CanvasSnapshot(canvas_id=canvas_id, revision=int(item.get("revision", 0)), label=str(item.get("label", "")), document=_mapped(item.get("document", {}), ids)))
        for item in manifest.get("script_candidates", []):
            version_id = ids.get(str(item.get("script_version_id")))
            if version_id: session.add(ScriptAssetCandidate(project_id=project.id, script_version_id=version_id, kind=str(item.get("kind")), name=str(item.get("name")), description=str(item.get("description", "")), status=str(item.get("status", "pending")), entity_id=ids.get(str(item.get("entity_id"))) if item.get("entity_id") else None))
        for item in manifest.get("shots", []):
            shot = Shot(project_id=project.id, sequence_number=int(item.get("sequence_number")), title=str(item.get("title")), description=str(item.get("description", "")), duration_seconds=float(item.get("duration_seconds", 5)), status=str(item.get("status", "draft")), previous_shot_id=None, summary=str(item.get("summary", "")), dialogue=str(item.get("dialogue", "")), action=str(item.get("action", "")), camera=str(item.get("camera", "")), movement=str(item.get("movement", "")), start_state=str(item.get("start_state", "")), end_state=str(item.get("end_state", "")), character_ids=_mapped(item.get("character_ids", []), ids), character_look_ids=_mapped(item.get("character_look_ids", []), ids), scene_id=ids.get(str(item.get("scene_id"))) if item.get("scene_id") else None, prop_ids=_mapped(item.get("prop_ids", []), ids), selected_asset_version_ids=_mapped(item.get("selected_asset_version_ids", []), ids)); session.add(shot); session.flush(); ids[str(item["id"])] = shot.id
        for item in manifest.get("shots", []):
            if item.get("previous_shot_id"):
                session.get(Shot, ids[str(item["id"])]).previous_shot_id = ids.get(str(item["previous_shot_id"]))
        for item in manifest.get("relations", []):
            source, target = ids.get(str(item.get("source_asset_version_id"))), ids.get(str(item.get("target_asset_version_id")))
            if source and target: session.add(AssetRelation(project_id=project.id, source_asset_version_id=source, target_asset_version_id=target, relation_type=str(item.get("relation_type")), role=str(item.get("role", "")), metadata_json=item.get("metadata_json") or {}))
        if isinstance(manifest.get("timeline"), dict):
            timeline = Timeline(project_id=project.id, name=str(manifest["timeline"].get("name", "Main timeline"))); session.add(timeline); session.flush()
            for item in manifest.get("tracks", []):
                track = TimelineTrack(timeline_id=timeline.id, kind=str(item.get("kind")), position=int(item.get("position")), name=str(item.get("name", ""))); session.add(track); session.flush(); ids[str(item["id"])] = track.id
            for item in manifest.get("clips", []):
                track_id, version_id = ids.get(str(item.get("track_id"))), ids.get(str(item.get("asset_version_id")))
                if track_id and version_id: session.add(TimelineClip(track_id=track_id, asset_version_id=version_id, position_seconds=float(item.get("position_seconds", 0)), in_seconds=float(item.get("in_seconds", 0)), out_seconds=item.get("out_seconds")))
        session.flush()
        return project
    except Exception:
        for uri in written_uris: storage.delete(uri)
        raise
    finally:
        archive.close()
