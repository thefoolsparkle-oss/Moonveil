from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class MediaProbeUnavailable(RuntimeError):
    pass


class MediaProbeError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProbeResult:
    mime_type: str
    width: int | None
    height: int | None
    duration_seconds: float | None
    container: str | None
    codec_name: str | None
    codec_long_name: str | None


class MediaProbe:
    """Uses ffprobe as the final validator for persisted provider videos."""

    def __init__(self, executable: str | None = None, timeout_seconds: float = 15):
        self.executable = executable or os.getenv("MOONVEIL_FFPROBE_PATH") or shutil.which("ffprobe")
        self.timeout_seconds = timeout_seconds

    @property
    def available(self) -> bool:
        return bool(self.executable)

    def probe_video(self, path: Path, expected_mime: str = "video/mp4") -> ProbeResult:
        if not self.executable:
            raise MediaProbeUnavailable("ffprobe is unavailable; video output cannot be validated")
        try:
            completed = subprocess.run(
                [self.executable, "-v", "error", "-show_entries", "format=duration,format_name:stream=codec_type,width,height,codec_name,codec_long_name", "-of", "json", str(path)],
                capture_output=True, text=True, timeout=self.timeout_seconds, check=True,
            )
            payload = json.loads(completed.stdout)
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
            raise MediaProbeError("ffprobe could not validate provider media") from exc
        stream = next((item for item in payload.get("streams", []) if item.get("codec_type") == "video"), None)
        if not stream:
            raise MediaProbeError("provider output contains no video stream")
        try:
            duration = float(payload.get("format", {}).get("duration"))
        except (TypeError, ValueError):
            duration = None
        if duration is not None and duration <= 0:
            raise MediaProbeError("provider output has invalid duration")
        return ProbeResult(
            expected_mime,
            stream.get("width"),
            stream.get("height"),
            duration,
            payload.get("format", {}).get("format_name"),
            stream.get("codec_name"),
            stream.get("codec_long_name"),
        )
