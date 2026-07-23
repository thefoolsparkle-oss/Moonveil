from __future__ import annotations

from fastapi.testclient import TestClient

from app.infrastructure.secrets.stores import InMemorySecretStore
from app.main import create_app


def test_provider_registration_and_model_recommendations_are_read_only(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root, secret_store=InMemorySecretStore())) as client:
        provider = client.post("/providers", json={"id": "test-openai-compatible", "display_name": "Test OpenAI-Compatible", "provider_type": "openai_compatible"})
        assert provider.status_code == 201
        connection = client.post("/provider-connections", json={"provider_definition_id": "test-openai-compatible", "name": "mock", "base_url": "https://api.example.test", "configuration": {"image_generation_path": "/v1/images/generations"}}).json()
        assert client.post(f"/provider-connections/{connection['id']}/credential", json={"secret": "test-only"}).status_code == 204
        model = client.post("/models", json={"id": "configured-image", "provider_id": "test-openai-compatible", "provider_connection_id": connection["id"], "display_name": "Configured Image", "provider_model_id": "image-model", "capabilities": ["text_to_image"], "input_roles": [], "supported_ratios": ["16:9"], "supported_durations": [], "supported_resolutions": [], "max_reference_images": 0, "supports_seed": False, "supports_negative_prompt": False, "supports_start_frame": False, "supports_end_frame": False, "supports_audio": False, "submit_mode": "sync", "status_mode": "none", "cancel_supported": False, "pricing_definition": {"text_to_image": 0.05, "currency": "USD"}})
        assert model.status_code == 201

        recommendations = client.get("/model-recommendations", params={"capability": "text_to_image", "aspect_ratio": "16:9", "configured_only": "true"})
        assert recommendations.status_code == 200
        selected = next(item for item in recommendations.json() if item["model_id"] == "configured-image")
        assert selected["estimated_cost"] == 0.05
        assert "selected_model_id" not in selected

        rejected = client.post("/models", json={"id": "wrong-connection", "provider_id": "fake-provider", "provider_connection_id": connection["id"], "display_name": "Wrong", "capabilities": ["text_to_image"]})
        assert rejected.status_code == 400
