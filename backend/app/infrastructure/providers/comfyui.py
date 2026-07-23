"""Configurable ComfyUI API adapter with no workflow hard-coded in application code."""

from __future__ import annotations

from copy import deepcopy
from typing import Any
from urllib.parse import urlencode

import httpx

from app.domain.providers.contracts import CostEstimate, GenerationProvider, ProviderError, ProviderSubmission


class ComfyUIProvider(GenerationProvider):
    def __init__(self, *, base_url: str, api_key: str | None, configuration: dict[str, Any], model_id: str | None, endpoint_id: str | None, client: httpx.Client | None = None):
        if not base_url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise ProviderError("invalid_provider_configuration", "ComfyUI base URL must be HTTPS or loopback HTTP")
        self.base_url = base_url.rstrip("/")
        self.configuration, self.model_id, self.endpoint_id = configuration, model_id, endpoint_id
        self.client = client or httpx.Client(base_url=self.base_url, timeout=30)
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"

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
        multiplier = float(parameters.get("duration", 1)) if capability != "text_to_image" else 1
        return CostEstimate(float(rate) * multiplier, str(pricing.get("currency", "USD")), "known", {"unit_rate": rate, "multiplier": multiplier})

    def submit(self, capability: str, inputs: dict, parameters: dict) -> ProviderSubmission:
        template = self.configuration.get("workflow_template")
        if not isinstance(template, dict):
            raise ProviderError("invalid_provider_configuration", "connection configuration requires workflow_template")
        values = {"prompt": inputs.get("prompt", ""), "model": self.endpoint_id or self.model_id or ""}
        values.update({key: value for key, value in parameters.items() if value is not None})
        payload = {"prompt": _render_template(template, values)}
        response = self.client.post(self._path("prompt_submit_path"), headers=self.headers, json=payload)
        if response.status_code >= 400:
            raise self._to_error(response)
        task_id = response.json().get("prompt_id")
        if not isinstance(task_id, str) or not task_id:
            raise ProviderError("provider_schema_error", "ComfyUI response did not include prompt_id")
        return ProviderSubmission(task_id, "submitted", response.headers.get("x-request-id"), progress=0)

    def poll(self, task_id: str) -> ProviderSubmission:
        response = self.client.get(self._path("history_path_template").replace("{task_id}", task_id), headers=self.headers)
        if response.status_code >= 400:
            raise self._to_error(response)
        entry = response.json().get(task_id)
        if not isinstance(entry, dict):
            return ProviderSubmission(task_id, "running", response.headers.get("x-request-id"), progress=50)
        status = entry.get("status", {})
        status_text = str(status.get("status_str", "")).lower() if isinstance(status, dict) else ""
        if status_text in {"error", "failed"}:
            return ProviderSubmission(task_id, "failed", response.headers.get("x-request-id"))
        urls = _output_urls(self.base_url, self._path("output_view_path"), entry)
        return ProviderSubmission(task_id, "succeeded" if urls else "running", response.headers.get("x-request-id"), urls, 100 if urls else 50)

    def cancel(self, task_id: str) -> None:
        response = self.client.post(self._path("interrupt_path"), headers=self.headers, json={"prompt_id": task_id})
        if response.status_code >= 400:
            raise self._to_error(response)

    @staticmethod
    def _to_error(response: httpx.Response) -> ProviderError:
        retryable = response.status_code in {408, 429} or response.status_code >= 500
        code = "provider_rate_limited" if response.status_code == 429 else "provider_http_error"
        return ProviderError(code, f"provider request failed with HTTP {response.status_code}", retryable=retryable)


def _render_template(value: Any, variables: dict[str, Any]) -> Any:
    if isinstance(value, str):
        for key, replacement in variables.items():
            value = value.replace("{{" + key + "}}", str(replacement))
        return value
    if isinstance(value, list):
        return [_render_template(item, variables) for item in value]
    if isinstance(value, dict):
        return {key: _render_template(item, variables) for key, item in deepcopy(value).items()}
    return value


def _output_urls(base_url: str, view_path: str, entry: dict) -> tuple[str, ...]:
    urls: list[str] = []
    outputs = entry.get("outputs", {})
    for node_output in outputs.values() if isinstance(outputs, dict) else []:
        if not isinstance(node_output, dict):
            continue
        for group in ("images", "gifs"):
            for file in node_output.get(group, []):
                if not isinstance(file, dict):
                    continue
                if isinstance(file.get("url"), str):
                    urls.append(file["url"])
                elif isinstance(file.get("filename"), str):
                    query = urlencode({"filename": file["filename"], "subfolder": file.get("subfolder", ""), "type": file.get("type", "output")})
                    urls.append(f"{base_url}{view_path}?{query}")
    return tuple(urls)
