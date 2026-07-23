from __future__ import annotations

import json

import httpx

from app.infrastructure.providers.generic_async_video import GenericAsyncVideoProvider
from app.infrastructure.providers.comfyui import ComfyUIProvider
from app.infrastructure.providers.openai_compatible import OpenAICompatibleProvider


def test_openai_compatible_adapter_uses_configured_endpoint_and_url_result():
    def handler(request):
        assert request.url.path == "/v1/images/generations"
        assert request.headers["authorization"] == "Bearer test-only"
        assert json.loads(request.content) == {"model": "configured-image", "prompt": "moon", "response_format": "url", "aspect_ratio": "1:1"}
        return httpx.Response(200, json={"id": "img-1", "data": [{"url": "https://cdn.example.test/image.png"}]})

    provider = OpenAICompatibleProvider(base_url="https://api.example.test", api_key="test-only", configuration={"image_generation_path": "/v1/images/generations", "pricing": {"text_to_image": 0.04}}, model_id="configured-image", endpoint_id=None, client=httpx.Client(base_url="https://api.example.test", transport=httpx.MockTransport(handler)))
    submission = provider.submit("text_to_image", {"prompt": "moon"}, {"aspect_ratio": "1:1", "seed": None})
    assert submission.task_id == "img-1" and submission.output_urls == ("https://cdn.example.test/image.png",)
    assert provider.estimate_cost("text_to_image", {}).amount == 0.04


def test_comfyui_adapter_renders_workflow_and_resolves_history_output():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/prompt":
            assert json.loads(request.content) == {"prompt": {"6": {"inputs": {"text": "moonlit alley", "seed": "7"}}}}
            return httpx.Response(200, json={"prompt_id": "prompt-7"})
        return httpx.Response(200, json={"prompt-7": {"status": {"status_str": "success"}, "outputs": {"9": {"images": [{"filename": "out.png", "subfolder": "", "type": "output"}]}}}})

    provider = ComfyUIProvider(base_url="http://127.0.0.1:8188", api_key=None, configuration={"prompt_submit_path": "/prompt", "history_path_template": "/history/{task_id}", "interrupt_path": "/interrupt", "output_view_path": "/view", "workflow_template": {"6": {"inputs": {"text": "{{prompt}}", "seed": "{{seed}}"}}}}, model_id=None, endpoint_id=None, client=httpx.Client(base_url="http://127.0.0.1:8188", transport=httpx.MockTransport(handler)))
    submitted = provider.submit("text_to_image", {"prompt": "moonlit alley"}, {"seed": 7})
    completed = provider.poll(submitted.task_id)
    assert calls == ["/prompt", "/history/prompt-7"]
    assert completed.provider_status == "succeeded"
    assert completed.output_urls == ("http://127.0.0.1:8188/view?filename=out.png&subfolder=&type=output",)


def test_generic_async_video_adapter_polls_existing_task_without_resubmission():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == "/videos":
            return httpx.Response(200, json={"data": {"task_id": "video-7", "status": "submitted"}})
        return httpx.Response(200, json={"data": {"task_id": "video-7", "status": "succeeded", "video_url": "https://cdn.example.test/video.mp4"}})
    provider = GenericAsyncVideoProvider(base_url="https://video.example.test", api_key="test-only", configuration={"video_submit_path": "/videos", "video_status_path_template": "/videos/{task_id}", "video_cancel_path_template": "/videos/{task_id}/cancel", "pricing": {"text_to_video": 0.1}}, model_id="video-model", endpoint_id=None, client=httpx.Client(base_url="https://video.example.test", transport=httpx.MockTransport(handler)))
    submitted = provider.submit("text_to_video", {"prompt": "moon"}, {"duration": 5})
    completed = provider.poll(submitted.task_id)
    assert calls == ["/videos", "/videos/video-7"]
    assert completed.output_urls == ("https://cdn.example.test/video.mp4",)
