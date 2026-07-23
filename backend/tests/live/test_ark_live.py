"""Deliberately opt-in live smoke-test gate; normal test runs remain offline."""
from __future__ import annotations

import os
import uuid

import pytest
from fastapi.testclient import TestClient


def test_live_provider_gate_is_explicit():
    enabled = (
        os.getenv("MOONVEIL_RUN_LIVE_PROVIDER_TESTS", "false").lower() == "true"
        and os.getenv("MOONVEIL_ENABLE_REAL_PROVIDERS", "false").lower() == "true"
        and bool(os.getenv("MOONVEIL_LIVE_TEST_MAX_COST"))
        and bool(os.getenv("MOONVEIL_LIVE_PROJECT_ID"))
        and bool(os.getenv("MOONVEIL_LIVE_MODEL_ID"))
    )
    if not enabled:
        pytest.skip("live provider test requires explicit runtime, connection and cost guards")
    from app.main import app
    payload = {
        "project_id": os.environ["MOONVEIL_LIVE_PROJECT_ID"],
        "model_id": os.environ["MOONVEIL_LIVE_MODEL_ID"],
        "capability": os.getenv("MOONVEIL_LIVE_CAPABILITY", "text_to_image"),
        "prompt": os.getenv("MOONVEIL_LIVE_PROMPT", "A minimal Moonveil verification image."),
        "idempotency_key": f"live-{uuid.uuid4()}",
    }
    with TestClient(app) as client:
        estimate = client.post("/generation-estimates", json=payload)
        assert estimate.status_code == 200, estimate.text
        preview = estimate.json()
        assert preview["status"] == "known", "live smoke test refuses unknown pricing"
        assert float(preview["amount"]) <= float(os.environ["MOONVEIL_LIVE_TEST_MAX_COST"])
        payload["cost_confirmation_token"] = preview["confirmation_token"]
        created = client.post("/generation-jobs", json=payload)
        assert created.status_code == 201, created.text
