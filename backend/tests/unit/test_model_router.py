from __future__ import annotations

from app.application.model_router import recommend_models
from app.infrastructure.models import ModelDefinition, ProviderConnection, ProviderDefinition


def test_router_filters_by_catalog_metadata_without_selecting_a_model(session_factory):
    with session_factory() as session:
        session.add(ProviderDefinition(id="generic-openai-compatible", display_name="Generic OpenAI-Compatible", provider_type="openai_compatible", enabled=True))
        session.flush()
        connection = ProviderConnection(provider_definition_id="generic-openai-compatible", name="configured", status="configured", base_url="https://api.example.test", secret_ref="test/secret")
        session.add(connection)
        session.flush()
        session.add_all([
            ModelDefinition(id="configured-image", provider_id="generic-openai-compatible", provider_connection_id=connection.id, display_name="Configured", capabilities=["text_to_image"], input_roles=["reference_asset_version"], supported_ratios=["16:9"], supported_durations=[], supported_resolutions=[], max_reference_images=1, supports_seed=False, supports_negative_prompt=False, supports_start_frame=False, supports_end_frame=False, supports_audio=False, submit_mode="sync", status_mode="none", cancel_supported=False, enabled=True, pricing_definition={"text_to_image": 0.2, "currency": "USD"}),
            ModelDefinition(id="wrong-ratio", provider_id="fake-provider", display_name="Wrong ratio", capabilities=["text_to_image"], input_roles=["reference_asset_version"], supported_ratios=["1:1"], supported_durations=[], supported_resolutions=[], max_reference_images=1, supports_seed=False, supports_negative_prompt=False, supports_start_frame=False, supports_end_frame=False, supports_audio=False, submit_mode="sync", status_mode="none", cancel_supported=False, enabled=True),
        ])
        session.commit()
        candidates = recommend_models(session, capability="text_to_image", input_roles=["reference_asset_version"], aspect_ratio="16:9", configured_only=True)
    assert candidates[0].model_id == "configured-image"
    assert "wrong-ratio" not in [item.model_id for item in candidates]
    assert candidates[0].estimated_cost == 0.2
