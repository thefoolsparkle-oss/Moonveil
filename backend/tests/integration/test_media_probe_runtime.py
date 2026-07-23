from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.infrastructure.media.probe import MediaProbe


@pytest.mark.skipif(not os.getenv("MOONVEIL_FFPROBE_PATH"), reason="explicit ffprobe runtime path is not configured")
def test_media_probe_reads_real_mp4_fixture():
    """The verification script supplies a locally generated, non-network fixture."""
    fixture = Path(os.environ["MOONVEIL_MEDIA_PROBE_FIXTURE"])
    result = MediaProbe(executable=os.environ["MOONVEIL_FFPROBE_PATH"]).probe_video(fixture)
    assert result.width == 64 and result.height == 48
    assert result.duration_seconds and result.duration_seconds > 0
    assert result.container and "mov" in result.container
    assert result.codec_name
