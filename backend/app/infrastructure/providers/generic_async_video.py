"""Configuration-driven asynchronous video provider adapter."""

from __future__ import annotations

import base64
from typing import Any

import httpx

from app.domain.providers.contracts import CostEstimate, GenerationProvider, ProviderError, ProviderSubmission


class GenericAsyncVideoProvider(GenerationProvider):
    """Normalizes submit/poll/cancel APIs without embedding a provider brand."""

    def __init__(self, *, base_url: str, api_key: str, configuration: dict[str, Any], model_id: str | None, endpoint_id: str | None, client: httpx.Client | None = None):
        if not base_url.startswith("https://"):
            raise ProviderError("invalid_provider_configuration", "provider base URL must use HTTPS")
        self.base_url = base_url.rstrip("/")
        self.configuration, self.model_id, self.endpoint_id = configuration, model_id, endpoint_id
        self.client = client or httpx.Client(base_url=self.base_url, timeout=30)
        self.headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    def _path(self, key: str) -> str:
        path = self.configuration.get(key)
        if not isinstance(path, str) or not path.startswith("/"):
            raise ProviderError("invalid_provider_configuration", f"connection configuration requires {key}")
        return path

    def estimate_cost(self, capability: str, parameters: dict) -> CostEstimate:
        pricing = self.configuration.get("pricing", {})
        rate = pricing.get(capability) if isinstance(pricing, dict) else None
        if not isinstance(rate, (int, float)):
            return CostEstimate(None, status="unknown", pricing_snapshot={"source": "connection configuration", "capability": capability})
        multiplier = float(parameters.get("duration", 1))
        return CostEstimate(float(rate) * multiplier, str(pricing.get("currency", "USD")), "known", {"unit_rate": rate, "multiplier": multiplier})

    def submit(self, capability: str, inputs: dict, parameters: dict) -> ProviderSubmission:
        if capability not in {"text_to_video", "image_to_video"}:
            raise ProviderError("unsupported_capability", "generic async video adapter supports text_to_video and image_to_video")
        model = self.endpoint_id or self.model_id
        if not model:
            raise ProviderError("invalid_provider_configuration", "model requires provider_model_id or provider_endpoint_id")
        payload: dict[str, Any] = {"model": model, "prompt": inputs["prompt"]}
        payload.update({key: value for key, value in parameters.items() if value is not None})
        if inputs.get("staged_start_frame_url"):
            payload["image_url"] = inputs["staged_start_frame_url"]
        elif inputs.get("temporary_image_bytes"):
            mime = inputs.get("temporary_image_mime_type", "image/png")
            payload["image"] = f"data:{mime};base64,{base64.b64encode(inputs['temporary_image_bytes']).decode('ascii')}"
        response = self.client.post(self._path("video_submit_path"), headers=self.headers, json=payload)
        return self._parse_task_response(response)

    def poll(self, task_id: str) -> ProviderSubmission:
        response = self.client.get(self._path("video_status_path_template").replace("{task_id}", task_id), headers=self.headers)
        return self._parse_task_response(response)

    def cancel(self, task_id: str) -> None:
        response = self.client.post(self._path("video_cancel_path_template").replace("{task_id}", task_id), headers=self.headers)
        if response.status_code >= 400:
            raise self._to_error(response)

    def _parse_task_response(self, response: httpx.Response) -> ProviderSubmission:
        if response.status_code >= 400:
            raise self._to_error(response)
        body = response.json(); data = body.get("data", body)
        if not isinstance(data, dict):
            raise ProviderError("provider_schema_error", "video response must contain an object")
        task_id = data.get("task_id") or data.get("id")
        if not isinstance(task_id, (str, int)):
            raise ProviderError("provider_schema_error", "video response did not include a task identifier")
        urls = data.get("output_urls", [])
        if not isinstance(urls, list): urls = []
        urls = [*urls, *(data.get(key) for key in ("video_url", "url") if isinstance(data.get(key), str))]
        return ProviderSubmission(str(task_id), str(data.get("status", "submitted")).lower(), response.headers.get("x-request-id"), tuple(item for item in urls if isinstance(item, str)), data.get("progress"), data.get("actual_cost"))

    @staticmethod
    def _to_error(response: httpx.Response) -> ProviderError:
        retryable = response.status_code in {408, 429} or response.status_code >= 500
        return ProviderError("provider_rate_limited" if response.status_code == 429 else "provider_http_error", f"provider request failed with HTTP {response.status_code}", retryable=retryable)
