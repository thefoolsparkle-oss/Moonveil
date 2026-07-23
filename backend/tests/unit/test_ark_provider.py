from __future__ import annotations

import httpx
import pytest

from app.domain.providers.contracts import ProviderError
from app.infrastructure.providers.ark import ArkProvider


def adapter(handler):
    return ArkProvider(base_url="https://ark.example.test", api_key="test-only", configuration={"image_generation_path": "/images", "video_submit_path": "/videos", "video_status_path_template": "/videos/{task_id}", "video_cancel_path_template": "/videos/{task_id}/cancel", "pricing": {"text_to_image": 0.2, "currency": "CNY"}}, model_id="configured-model", endpoint_id=None, client=httpx.Client(base_url="https://ark.example.test", transport=httpx.MockTransport(handler)))


def test_image_submission_uses_configured_endpoint_and_never_exposes_key():
    def handler(request):
        assert request.url.path == "/images"
        assert request.headers["authorization"] == "Bearer test-only"
        return httpx.Response(200, json={"data": [{"url": "https://cdn.example.test/output.png"}]})
    submission = adapter(handler).submit("text_to_image", {"prompt": "moonlit scene"}, {"aspect_ratio": "1:1"})
    assert submission.output_urls == ("https://cdn.example.test/output.png",)
    assert adapter(lambda _: httpx.Response(200)).estimate_cost("text_to_image", {}).amount == 0.2


def test_async_video_polling_reuses_persisted_task_id():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/videos": return httpx.Response(200, json={"data": {"task_id": "task-7", "status": "submitted"}})
        return httpx.Response(200, json={"data": {"task_id": "task-7", "status": "succeeded", "video_url": "https://cdn.example.test/out.mp4"}})
    provider = adapter(handler)
    submitted = provider.submit("image_to_video", {"prompt": "animate", "staged_start_frame_url": "https://stage.example.test/a.png"}, {})
    completed = provider.poll(submitted.task_id)
    assert completed.task_id == "task-7" and completed.output_urls
    assert calls == ["/videos", "/videos/task-7"]


def test_missing_configured_path_is_a_safe_error():
    with pytest.raises(ProviderError, match="requires image_generation_path"):
        ArkProvider(base_url="https://ark.example.test", api_key="test", configuration={}, model_id="x", endpoint_id=None).submit("text_to_image", {"prompt": "x"}, {})
