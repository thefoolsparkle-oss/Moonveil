"""Configurable adapter for OpenAI-compatible image-generation endpoints."""

from __future__ import annotations

from typing import Any

import httpx

from app.domain.providers.contracts import CostEstimate, GenerationProvider, ProviderError, ProviderSubmission


class OpenAICompatibleProvider(GenerationProvider):
    """A synchronous URL-result adapter; endpoint paths remain connection data."""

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
        return CostEstimate(float(rate), str(pricing.get("currency", "USD")), "known", {"unit_rate": rate, "multiplier": 1})

    def submit(self, capability: str, inputs: dict, parameters: dict) -> ProviderSubmission:
        if capability != "text_to_image":
            raise ProviderError("unsupported_capability", "OpenAI-compatible adapter currently supports text_to_image only")
        model = self.endpoint_id or self.model_id
        if not model:
            raise ProviderError("invalid_provider_configuration", "model requires provider_model_id or provider_endpoint_id")
        payload: dict[str, Any] = {"model": model, "prompt": inputs["prompt"], "response_format": "url"}
        payload.update({key: value for key, value in parameters.items() if value is not None})
        response = self.client.post(self._path("image_generation_path"), headers=self.headers, json=payload)
        if response.status_code >= 400:
            raise self._to_error(response)
        body = response.json()
        data = body.get("data", [])
        urls = tuple(item["url"] for item in data if isinstance(item, dict) and isinstance(item.get("url"), str))
        if not urls:
            raise ProviderError("provider_schema_error", "image response did not include an output URL")
        return ProviderSubmission(str(body.get("id") or body.get("created") or "image-response"), "succeeded", response.headers.get("x-request-id"), urls, 100, body.get("usage", {}).get("total_cost"))

    def poll(self, task_id: str) -> ProviderSubmission:
        raise ProviderError("unsupported_operation", "OpenAI-compatible image generation completes in submit")

    def cancel(self, task_id: str) -> None:
        raise ProviderError("unsupported_operation", "OpenAI-compatible image generation cannot be cancelled after submission")

    @staticmethod
    def _to_error(response: httpx.Response) -> ProviderError:
        retryable = response.status_code in {408, 429} or response.status_code >= 500
        code = "provider_rate_limited" if response.status_code == 429 else "provider_http_error"
        return ProviderError(code, f"provider request failed with HTTP {response.status_code}", retryable=retryable)
