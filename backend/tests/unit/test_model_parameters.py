from __future__ import annotations

import pytest

from app.application.model_parameters import validate_parameter_schema
from app.domain.rules import DomainRuleError


def test_parameter_schema_enforces_required_type_bounds_and_extra_keys():
    schema = {"properties": {"seed": {"type": "integer", "minimum": 1, "maximum": 10}, "aspect_ratio": {"enum": ["16:9"]}}, "required": ["seed"], "additionalProperties": False}
    validate_parameter_schema(schema, {"seed": 4, "aspect_ratio": "16:9"})
    with pytest.raises(DomainRuleError, match="below its minimum"):
        validate_parameter_schema(schema, {"seed": 0, "aspect_ratio": "16:9"})
    with pytest.raises(DomainRuleError, match="requires parameter"):
        validate_parameter_schema(schema, {"aspect_ratio": "16:9"})
    with pytest.raises(DomainRuleError, match="does not allow"):
        validate_parameter_schema(schema, {"seed": 4, "aspect_ratio": "16:9", "duration": 5})
