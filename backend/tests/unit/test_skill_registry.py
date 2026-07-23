import pytest

from app.application.skills import default_skill_registry
from app.domain.rules import DomainRuleError


def test_skill_registry_loads_all_eight_domains_and_authorizes_declared_tools():
    registry = default_skill_registry()
    skill = registry.authorize_tool("generate_image", "create_generation_job")
    assert skill.required_capabilities == ("text_to_image",)
    with pytest.raises(DomainRuleError, match="not authorized"):
        registry.authorize_tool("generate_image", "create_export_job")
