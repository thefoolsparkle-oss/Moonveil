from __future__ import annotations

import json

from app.main import app


def test_openapi_and_frontend_contract_contain_no_provider_secret_fields():
    contract = json.dumps(app.openapi()).lower()
    assert "api_key" not in contract
    assert "provider_secret" not in contract
    assert "authorization" not in contract
