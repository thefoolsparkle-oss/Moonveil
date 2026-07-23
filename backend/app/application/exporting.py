"""Durable, local FFmpeg exports for the non-destructive timeline model."""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select, update

from app.infrastructure.media.probe import MediaProbe
from app.infrastructure.models import Asset, AssetVersion, ExportJob, TimelineClip, TimelineTrack
from app.infrastructure.storage import LocalStorageAdapter


class ExportConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class ExportInput:
    path: Path
    mime_type: str
    duration_seconds: float
    position_seconds: float
    in_seconds: float


@dataclass(frozen=True)
class ExportPlan:
    inputs: list[ExportInput]
    command: list[str]
    runtime: dict


class FFmpegExporter:
    """Constructs commands as argv; it never invokes a shell."""

    def __init__(self, storage: LocalStorageAdapter, media_probe: MediaProbe | None = None, executable: str | None = None):
        self.storage = storage
        self.media_probe = media_probe or MediaProbe()
        self.executable = executable or os.getenv("MOONVEIL_FFMPEG_PATH") or shutil.which("ffmpeg")

    def runtime_status(self) -> tuple[bool, str | None, dict]:
        if not self.executable:
            return False, "FFmpeg encoder runtime is not configured", {}
        if not self.media_probe.available:
            return False, "ffprobe runtime is not configured; export output cannot be validated", {"ffmpeg_path": self.executable}
        try:
            version = subprocess.run([self.executable, "-version"], capture_output=True, text=True, timeout=10, check=True)
            encoders = subprocess.run([self.executable, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10, check=True)
        except (OSError, subprocess.SubprocessError):
            return False, "FFmpeg encoder runtime is unavailable", {"ffmpeg_path": self.executable}
        if "libx264" not in f"{encoders.stdout}\n{encoders.stderr}":
            return False, "FFmpeg runtime lacks the required libx264 encoder", {"ffmpeg_path": self.executable}
        first_line = next((line for line in version.stdout.splitlines() if line.strip()), "")
        return True, None, {"ffmpeg_path": self.executable, "ffprobe_path": self.media_probe.executable, "version": first_line[:240], "video_encoder": "libx264"}

    def build_plan(self, session, job: ExportJob) -> ExportPlan:
        rows = session.execute(
            select(TimelineClip, TimelineTrack, AssetVersion)
            .join(TimelineTrack, TimelineClip.track_id == TimelineTrack.id)
            .join(AssetVersion, TimelineClip.asset_version_id == AssetVersion.id)
            .where(TimelineTrack.timeline_id == job.timeline_id, TimelineTrack.kind == "video")
            .order_by(TimelineClip.position_seconds, TimelineClip.id)
        ).all()
        if not rows:
            raise ExportConfigurationError("timeline has no video clips")
        inputs: list[ExportInput] = []
        previous_end = 0.0
        for clip, _track, version in rows:
            if version.mime_type not in {"video/mp4", "image/png", "image/jpeg", "image/webp"}:
                raise ExportConfigurationError("timeline export supports MP4 videos and PNG, JPEG, or WebP stills")
            available = version.duration_seconds
            end = clip.out_seconds if clip.out_seconds is not None else available
            if end is None:
                raise ExportConfigurationError("clip requires out_seconds when its source duration is unknown")
            duration = end - clip.in_seconds
            if duration <= 0:
                raise ExportConfigurationError("clip out_seconds must be greater than in_seconds")
            if clip.position_seconds < previous_end:
                raise ExportConfigurationError("overlapping video clips are not supported by the v1 exporter")
            if version.mime_type.startswith("image/") and clip.out_seconds is None:
                raise ExportConfigurationError("still-image clips require out_seconds")
            path = self.storage._path(version.storage_uri)
            if not path.is_file():
                raise ExportConfigurationError("timeline source media is unavailable")
            inputs.append(ExportInput(path, version.mime_type, duration, clip.position_seconds, clip.in_seconds))
            previous_end = clip.position_seconds + duration
        ready, reason, runtime = self.runtime_status()
        if not ready:
            raise ExportConfigurationError(reason or "FFmpeg runtime is unavailable")
        output_path, _uri = self.storage.allocate_path(job.project_id, ".mp4")
        command = [self.executable, "-hide_banner", "-nostdin", "-y"]
        labels: list[str] = []
        cursor = 0.0
        for index, item in enumerate(inputs):
            gap = item.position_seconds - cursor
            if gap > 0:
                command.extend(["-f", "lavfi", "-t", f"{gap:.6f}", "-i", "color=c=black:s=1280x720:r=30"])
                labels.append(f"{len(labels)}:v")
            if item.mime_type.startswith("image/"):
                command.extend(["-loop", "1", "-framerate", "30", "-t", f"{item.duration_seconds:.6f}", "-i", str(item.path)])
            else:
                command.extend(["-ss", f"{item.in_seconds:.6f}", "-t", f"{item.duration_seconds:.6f}", "-i", str(item.path)])
            labels.append(f"{len(labels)}:v")
            cursor = item.position_seconds + item.duration_seconds
        filters = [f"[{label}]setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1[v{index}]" for index, label in enumerate(labels)]
        filters.append("".join(f"[v{index}]" for index in range(len(labels))) + f"concat=n={len(labels)}:v=1:a=0[outv]")
        command.extend(["-filter_complex", ";".join(filters), "-map", "[outv]", "-t", f"{cursor:.6f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path)])
        return ExportPlan(inputs, command, runtime)

    def preflight(self, session, job: ExportJob) -> dict:
        try:
            plan = self.build_plan(session, job)
            return {"ready": True, "reason": None, "clip_count": len(plan.inputs), "runtime": plan.runtime}
        except ExportConfigurationError as exc:
            return {"ready": False, "reason": str(exc), "clip_count": 0, "runtime": {}}


class ExportRunner:
    """Runs one claimed export at a time through the FFmpeg boundary."""

    def __init__(self, session_factory, exporter: FFmpegExporter):
        self.session_factory = session_factory
        self.exporter = exporter

    def run(self, export_id: str) -> None:
        with self.session_factory() as session:
            job = session.get(ExportJob, export_id)
            if not job or job.status != "queued":
                return
            claimed = session.execute(update(ExportJob).where(ExportJob.id == export_id, ExportJob.status == "queued").values(status="running", progress=5, error_message=None))
            if claimed.rowcount != 1:
                session.rollback()
                return
            session.commit()
        with self.session_factory() as session:
            job = session.get(ExportJob, export_id)
            if not job or job.status != "running":
                return
            try:
                plan = self.exporter.build_plan(session, job)
                job.runtime_snapshot = plan.runtime
                session.commit()
                subprocess.run(plan.command, capture_output=True, text=True, timeout=900, check=True)
                output_uri = plan.command[-1]
                stored = self.exporter.storage.describe_file(f"local://{Path(output_uri).relative_to(self.exporter.storage.root).as_posix()}", "video/mp4")
                probe = self.exporter.media_probe.probe_video(Path(output_uri))
                asset = Asset(project_id=job.project_id, asset_type="video", name="Timeline export")
                session.add(asset)
                session.flush()
                asset.next_version_number = 1
                version = AssetVersion(asset_id=asset.id, version_number=1, storage_uri=stored.uri, mime_type="video/mp4", width=probe.width, height=probe.height, duration_seconds=probe.duration_seconds, file_size=stored.file_size, checksum=stored.checksum, metadata_json={"container": probe.container, "codec_name": probe.codec_name, "export_job_id": job.id, "validated_by": "ffprobe"})
                session.add(version)
                session.flush()
                job.output_asset_version_id, job.status, job.progress, job.error_message = version.id, "succeeded", 100, None
                session.commit()
            except ExportConfigurationError as exc:
                job.status, job.progress, job.error_message = "blocked", 0, str(exc)
                session.commit()
            except Exception as exc:
                job.status, job.progress, job.error_message = "failed", 0, str(exc)[:2000]
                session.commit()
