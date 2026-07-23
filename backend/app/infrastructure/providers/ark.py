from __future__ import annotations

import base64
from typing import Any

import httpx

from app.domain.providers.contracts import CostEstimate, GenerationProvider, ProviderError, ProviderSubmission


class ArkProvider(GenerationProvider):
    """Config-driven Ark adapter for image and asynchronous video generation.

    Endpoint paths and provider model/endpoint identifiers belong to connection and
    model configuration; no commercial model identifier is embedded in code.
    """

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
        rate = pricing.get(capability)
        if not isinstance(rate, (int, float)):
            return CostEstimate(None, status="unknown", pricing_snapshot={"source": "connection configuration", "capability": capability})
        multiplier = float(parameters.get("duration", 1)) if capability != "text_to_image" else 1.0
        return CostEstimate(float(rate) * multiplier, str(pricing.get("currency", "USD")), "known", {"unit_rate": rate, "multiplier": multiplier})

    def submit(self, capability: str, inputs: dict, parameters: dict) -> ProviderSubmission:
        payload: dict[str, Any] = {"model": self.endpoint_id or self.model_id, "prompt": inputs["prompt"]}
        payload.update({key: value for key, value in parameters.items() if value is not None})
        if inputs.get("staged_start_frame_url"):
            payload["image"] = inputs["staged_start_frame_url"]
        elif inputs.get("temporary_image_bytes"):
            mime_type = inputs.get("temporary_image_mime_type", "image/png")
            payload["image"] = f"data:{mime_type};base64,{base64.b64encode(inputs['temporary_image_bytes']).decode('ascii')}"
        if capability == "text_to_image":
            payload.setdefault("response_format", "url")
            response = self.client.post(self._path("image_generation_path"), headers=self.headers, json=payload)
            return self._parse_image_response(response)
        response = self.client.post(self._path("video_submit_path"), headers=self.headers, json=payload)
        return self._parse_task_response(response)

    def poll(self, task_id: str) -> ProviderSubmission:
        path = self._path("video_status_path_template").replace("{task_id}", task_id)
        return self._parse_task_response(self.client.get(path, headers=self.headers))

    def cancel(self, task_id: str) -> None:
        path = self._path("video_cancel_path_template").replace("{task_id}", task_id)
        response = self.client.post(path, headers=self.headers)
        if response.status_code >= 400:
            raise self._to_error(response)

    def _parse_image_response(self, response: httpx.Response) -> ProviderSubmission:
        if response.status_code >= 400:
            raise self._to_error(response)
        body = response.json()
        entries = body.get("data", [])
        urls = tuple(item["url"] for item in entries if isinstance(item, dict) and isinstance(item.get("url"), str))
        if not urls:
            raise ProviderError("provider_schema_error", "image response did not include an output URL")
        return ProviderSubmission(str(body.get("id") or body.get("created") or "image-response"), "succeeded", response.headers.get("x-request-id"), urls, 100, body.get("usage", {}).get("total_cost"))

    def _parse_task_response(self, response: httpx.Response) -> ProviderSubmission:
        if response.status_code >= 400:
            raise self._to_error(response)
        body = response.json()
        data = body.get("data", body)
        task_id = data.get("task_id") or data.get("id")
        if not task_id:
            raise ProviderError("provider_schema_error", "video response did not include a task identifier")
        status = str(data.get("status", "submitted")).lower()
        urls = tuple(value for value in [data.get("video_url"), data.get("url")] if isinstance(value, str))
        return ProviderSubmission(str(task_id), status, response.headers.get("x-request-id"), urls, data.get("progress"), data.get("actual_cost"))

    @staticmethod
    def _to_error(response: httpx.Response) -> ProviderError:
        retryable = response.status_code in {408, 429} or response.status_code >= 500
        code = "provider_rate_limited" if response.status_code == 429 else "provider_http_error"
        return ProviderError(code, f"provider request failed with HTTP {response.status_code}", retryable=retryable)
