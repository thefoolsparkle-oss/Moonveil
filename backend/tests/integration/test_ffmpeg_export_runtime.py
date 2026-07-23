from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from app.infrastructure.media.probe import MediaProbe
from app.application.exporting import ExportRunner, FFmpegExporter
from app.application.services import append_asset_version
from app.infrastructure.models import Asset, AssetVersion, ExportJob, Project, Timeline, TimelineClip, TimelineTrack


@pytest.mark.skipif(not (os.getenv("MOONVEIL_FFMPEG_PATH") and os.getenv("MOONVEIL_FFPROBE_PATH")), reason="explicit H.264 FFmpeg and ffprobe paths are not configured")
def test_h264_runtime_encodes_and_ffprobe_validates_a_local_mp4(tmp_path):
    output = Path(tmp_path) / "runtime-h264.mp4"
    subprocess.run(
        [os.environ["MOONVEIL_FFMPEG_PATH"], "-hide_banner", "-nostdin", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:r=30", "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(output)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    probe = MediaProbe().probe_video(output)
    assert probe.codec_name == "h264"
    assert probe.width == probe.height == 64


@pytest.mark.skipif(not (os.getenv("MOONVEIL_FFMPEG_PATH") and os.getenv("MOONVEIL_FFPROBE_PATH")), reason="explicit H.264 FFmpeg and ffprobe paths are not configured")
def test_timeline_export_runner_creates_a_real_h264_asset(tmp_path, session_factory, storage):
    source = Path(tmp_path) / "source.mp4"
    subprocess.run(
        [os.environ["MOONVEIL_FFMPEG_PATH"], "-hide_banner", "-nostdin", "-y", "-f", "lavfi", "-i", "color=c=navy:s=64x64:r=30", "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)],
        capture_output=True, text=True, timeout=30, check=True,
    )
    with session_factory() as session:
        project = Project(name="Runtime export")
        session.add(project); session.flush()
        asset = Asset(project_id=project.id, asset_type="video", name="Source")
        session.add(asset); session.flush()
        source_version = append_asset_version(session, storage, asset, source.read_bytes(), "video/mp4", {"duration_seconds": 1})
        timeline = Timeline(project_id=project.id, name="Cut")
        session.add(timeline); session.flush()
        track = TimelineTrack(timeline_id=timeline.id, kind="video", position=0)
        session.add(track); session.flush()
        session.add(TimelineClip(track_id=track.id, asset_version_id=source_version.id, position_seconds=0, in_seconds=0, out_seconds=1))
        job = ExportJob(project_id=project.id, timeline_id=timeline.id, status="queued")
        session.add(job); session.commit(); export_id = job.id
    ExportRunner(session_factory, FFmpegExporter(storage, MediaProbe())).run(export_id)
    with session_factory() as session:
        completed = session.get(ExportJob, export_id)
        assert completed.status == "succeeded"
        version = session.get(AssetVersion, completed.output_asset_version_id)
        output = session.get(Asset, version.asset_id)
        assert output.asset_type == "video"
        assert version.metadata_json["codec_name"] == "h264"
        assert storage.exists(version.storage_uri)
