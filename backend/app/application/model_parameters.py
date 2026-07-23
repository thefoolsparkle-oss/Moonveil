"""Small, deterministic parameter-schema validator for catalog-defined models.

This intentionally supports a safe subset of JSON Schema.  Provider-specific
schemas are data, so validation must not execute arbitrary formats or code.
"""

from __future__ import annotations

from typing import Any

from app.domain.rules import DomainRuleError


def validate_parameter_schema(schema: dict[str, Any], parameters: dict[str, Any]) -> None:
    if not schema:
        return
    if not isinstance(schema, dict):
        raise DomainRuleError("model parameter_schema must be an object")
    properties = schema.get("properties", {})
    required = schema.get("required", [])
    if not isinstance(properties, dict) or not isinstance(required, list) or not all(isinstance(item, str) for item in required):
        raise DomainRuleError("model parameter_schema has an invalid properties or required definition")
    values = {key: value for key, value in parameters.items() if value is not None}
    for key in required:
        if key not in values:
            raise DomainRuleError(f"model requires parameter: {key}")
    if schema.get("additionalProperties") is False:
        unknown = set(values).difference(properties)
        if unknown:
            raise DomainRuleError(f"model does not allow parameter: {sorted(unknown)[0]}")
    for key, value in values.items():
        rule = properties.get(key)
        if rule is None:
            continue
        if not isinstance(rule, dict):
            raise DomainRuleError(f"model parameter_schema rule is invalid for: {key}")
        _validate_value(key, value, rule)


def _validate_value(key: str, value: Any, rule: dict[str, Any]) -> None:
    allowed_types = rule.get("type")
    if allowed_types:
        names = [allowed_types] if isinstance(allowed_types, str) else allowed_types
        if not isinstance(names, list) or not any(_matches_type(value, name) for name in names):
            raise DomainRuleError(f"parameter {key} has an unsupported type")
    if "const" in rule and value != rule["const"]:
        raise DomainRuleError(f"parameter {key} must equal its configured constant")
    if "enum" in rule:
        choices = rule["enum"]
        if not isinstance(choices, list) or value not in choices:
            raise DomainRuleError(f"parameter {key} is not an allowed value")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in rule and value < rule["minimum"]: raise DomainRuleError(f"parameter {key} is below its minimum")
        if "maximum" in rule and value > rule["maximum"]: raise DomainRuleError(f"parameter {key} exceeds its maximum")
    if isinstance(value, str):
        if "minLength" in rule and len(value) < rule["minLength"]: raise DomainRuleError(f"parameter {key} is too short")
        if "maxLength" in rule and len(value) > rule["maxLength"]: raise DomainRuleError(f"parameter {key} is too long")


def _matches_type(value: Any, name: Any) -> bool:
    return (
        (name == "string" and isinstance(value, str))
        or (name == "integer" and isinstance(value, int) and not isinstance(value, bool))
        or (name == "number" and isinstance(value, (int, float)) and not isinstance(value, bool))
        or (name == "boolean" and isinstance(value, bool))
        or (name == "array" and isinstance(value, list))
        or (name == "object" and isinstance(value, dict))
    )
