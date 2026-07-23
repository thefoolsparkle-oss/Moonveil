from __future__ import annotations

import base64
import uuid
from dataclasses import dataclass


ONE_PIXEL_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScL3VwAAAABJRU5ErkJggg=="
)
# A deterministic ISO-BMFF header is sufficient for the local phase-2 test
# medium: it is stored and served as an MP4-shaped binary without any network
# fetch or codec dependency.
FAKE_MP4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isomiso2mp41"
FAKE_WAV = b"RIFF$\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00D\xac\x00\x00\x88X\x01\x00\x02\x00\x10\x00data\x00\x00\x00\x00"


@dataclass(frozen=True)
class FakeSubmission:
    provider_task_id: str
    estimated_cost: float


class FakeProvider:
    provider_id = "fake-provider"

    def __init__(self, failure_mode: str | None = None):
        self.failure_mode = failure_mode

    def validate_request(self, capability: str, inputs: dict, parameters: dict) -> None:
        prompt = str(inputs.get("prompt", "")).strip()
        if capability not in {"text_to_image", "image_to_video", "tts"}:
            raise ValueError("FakeProvider does not support this capability")
        if not prompt:
            raise ValueError("prompt is required")
        if capability == "text_to_image":
            ratio = parameters.get("aspect_ratio", "1:1")
            if ratio not in {"1:1", "16:9", "9:16"}:
                raise ValueError("unsupported aspect_ratio")
        if capability == "image_to_video":
            if not inputs.get("start_frame_asset_version_id"):
                raise ValueError("start_frame_asset_version_id is required")
            duration = parameters.get("duration", 0)
            if not isinstance(duration, (int, float)) or not 1 <= duration <= 30:
                raise ValueError("duration must be between 1 and 30 seconds")

    def estimate_cost(self, capability: str, parameters: dict) -> float:
        return 0.01 if capability in {"text_to_image", "tts"} else round(0.02 * float(parameters["duration"]), 4)

    def submit(self, capability: str, inputs: dict, parameters: dict) -> FakeSubmission:
        self.validate_request(capability, inputs, parameters)
        if self.failure_mode == "submit":
            raise RuntimeError("fake submission failure")
        return FakeSubmission(f"fake-{uuid.uuid4().hex}", self.estimate_cost(capability, parameters))

    def get_status(self, _provider_task_id: str) -> dict:
        return {"status": "succeeded", "progress": 100}

    def cancel(self, _provider_task_id: str) -> bool:
        return True

    def normalize_result(self, capability: str) -> tuple[bytes, str, dict]:
        if self.failure_mode in {"running", "timeout"}:
            raise RuntimeError(f"fake {self.failure_mode} failure")
        if capability == "text_to_image":
            return ONE_PIXEL_PNG, "image/png", {"width": 1, "height": 1, "fake": True}
        if capability == "tts":
            return FAKE_WAV, "audio/wav", {"duration_seconds": 0, "fake": True}
        return FAKE_MP4, "video/mp4", {"duration_seconds": 5, "fake": True}
