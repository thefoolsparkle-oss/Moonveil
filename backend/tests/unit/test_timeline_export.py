from __future__ import annotations

from types import SimpleNamespace

from app.application.exporting import ExportRunner, FFmpegExporter
from app.application.services import append_asset_version
from app.infrastructure.media.probe import ProbeResult
from app.infrastructure.models import Asset, ExportJob, Project, Timeline, TimelineClip, TimelineTrack


PNG = b"\x89PNG\r\n\x1a\nsmall-test-image"


class Probe:
    available = True
    executable = "fake-ffprobe"

    def probe_video(self, _path):
        return ProbeResult("video/mp4", 1280, 720, 1.0, "mov,mp4", "h264", "H.264")


def _timeline_with_still(session, storage):
    project = Project(name="Timeline export")
    session.add(project)
    session.flush()
    asset = Asset(project_id=project.id, asset_type="image", name="Still")
    session.add(asset)
    session.flush()
    version = append_asset_version(session, storage, asset, PNG, "image/png")
    timeline = Timeline(project_id=project.id, name="Cut")
    session.add(timeline)
    session.flush()
    track = TimelineTrack(timeline_id=timeline.id, kind="video", position=0)
    session.add(track)
    session.flush()
    clip = TimelineClip(track_id=track.id, asset_version_id=version.id, position_seconds=1, in_seconds=0, out_seconds=2)
    session.add(clip)
    job = ExportJob(project_id=project.id, timeline_id=timeline.id)
    session.add(job)
    session.commit()
    return job


def test_export_plan_includes_gaps_and_never_uses_a_shell(session_factory, storage):
    with session_factory() as session:
        job = _timeline_with_still(session, storage)
        exporter = FFmpegExporter(storage, Probe(), executable="fake-ffmpeg")
        exporter.runtime_status = lambda: (True, None, {"video_encoder": "libx264"})
        plan = exporter.build_plan(session, job)
    assert plan.command[0] == "fake-ffmpeg"
    assert "color=c=black:s=1280x720:r=30" in plan.command
    assert "concat=n=2:v=1:a=0[outv]" in plan.command[plan.command.index("-filter_complex") + 1]
    assert "libx264" in plan.command


def test_export_runner_creates_a_validated_non_overwriting_asset(session_factory, storage, monkeypatch):
    with session_factory() as session:
        job = _timeline_with_still(session, storage)
        job.status = "queued"
        session.commit()
        export_id = job.id
    exporter = FFmpegExporter(storage, Probe(), executable="fake-ffmpeg")
    exporter.runtime_status = lambda: (True, None, {"video_encoder": "libx264"})

    def fake_run(command, **_kwargs):
        destination = command[-1]
        with open(destination, "wb") as output:
            output.write(b"0000ftypisomvalidated-export")
        return SimpleNamespace(stdout="", stderr="")

    monkeypatch.setattr("app.application.exporting.subprocess.run", fake_run)
    ExportRunner(session_factory, exporter).run(export_id)
    with session_factory() as session:
        completed = session.get(ExportJob, export_id)
        assert completed.status == "succeeded"
        assert completed.output_asset_version_id
        assert completed.progress == 100


def test_export_preflight_rejects_stills_without_an_explicit_duration(session_factory, storage):
    with session_factory() as session:
        job = _timeline_with_still(session, storage)
        clip = session.query(TimelineClip).one()
        clip.out_seconds = None
        session.commit()
        exporter = FFmpegExporter(storage, Probe(), executable="fake-ffmpeg")
        exporter.runtime_status = lambda: (True, None, {})
        report = exporter.preflight(session, job)
    assert report["ready"] is False
    assert "out_seconds" in report["reason"]
