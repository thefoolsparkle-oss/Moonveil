"""Load declarative Moonveil skills without granting them infrastructure access."""
from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

from app.domain.rules import DomainRuleError

REQUIRED_DOMAINS = frozenset({"story", "asset", "storyboard", "image", "video", "audio", "continuity", "editing"})


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    description: str
    version: str
    domain: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    required_capabilities: tuple[str, ...]
    confirmation_policy: str
    estimated_cost_policy: str
    quality_checks: tuple[str, ...]
    fallbacks: tuple[str, ...]


def _parse_list(value: str) -> tuple[str, ...]:
    try:
        parsed = ast.literal_eval(value)
    except (SyntaxError, ValueError):
        if not value.startswith("[") or not value.endswith("]"):
            raise DomainRuleError("Skill metadata list must use bracket syntax")
        parsed = [item.strip().strip("\"'") for item in value[1:-1].split(",") if item.strip()]
    if not isinstance(parsed, list) or not all(isinstance(item, str) and item for item in parsed):
        raise DomainRuleError("Skill metadata list must contain only strings")
    return tuple(parsed)


def load_skill(path: Path) -> SkillDefinition:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise DomainRuleError(f"Skill {path} is missing YAML front matter")
    end = text.find("\n---", 4)
    if end < 0:
        raise DomainRuleError(f"Skill {path} has unclosed YAML front matter")
    raw: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise DomainRuleError(f"Skill {path} has invalid metadata")
        raw[key.strip()] = value.strip()
    required = {"name", "description", "version", "domain", "inputs", "outputs", "allowed_tools", "required_capabilities", "confirmation_policy", "estimated_cost_policy", "quality_checks", "fallbacks"}
    missing = required - raw.keys()
    if missing:
        raise DomainRuleError(f"Skill {path} is missing metadata: {', '.join(sorted(missing))}")
    return SkillDefinition(raw["name"], raw["description"], raw["version"], raw["domain"].lower(), _parse_list(raw["inputs"]), _parse_list(raw["outputs"]), _parse_list(raw["allowed_tools"]), _parse_list(raw["required_capabilities"]), raw["confirmation_policy"], raw["estimated_cost_policy"], _parse_list(raw["quality_checks"]), _parse_list(raw["fallbacks"]))


class SkillRegistry:
    def __init__(self, root: Path):
        self.root = root
        self._skills: dict[str, SkillDefinition] = {}

    def load(self) -> "SkillRegistry":
        discovered: dict[str, SkillDefinition] = {}
        for path in sorted(self.root.glob("*/SKILL.md")):
            skill = load_skill(path)
            if skill.name in discovered:
                raise DomainRuleError(f"Duplicate Skill ID: {skill.name}")
            if skill.domain not in REQUIRED_DOMAINS:
                raise DomainRuleError(f"Unsupported Skill domain: {skill.domain}")
            discovered[skill.name] = skill
        missing_domains = REQUIRED_DOMAINS - {skill.domain for skill in discovered.values()}
        if missing_domains:
            raise DomainRuleError(f"Skill domains missing: {', '.join(sorted(missing_domains))}")
        self._skills = discovered
        return self

    def get(self, name: str) -> SkillDefinition:
        try:
            return self._skills[name]
        except KeyError as exc:
            raise DomainRuleError(f"Unknown Skill: {name}") from exc

    def authorize_tool(self, name: str, tool_name: str) -> SkillDefinition:
        skill = self.get(name)
        if tool_name not in skill.allowed_tools:
            raise DomainRuleError(f"Skill {name} is not authorized to invoke {tool_name}")
        return skill

    def choose(self, message: str) -> SkillDefinition:
        lowered = message.lower()
        if any(word in lowered for word in ("generate", "create", "生成", "制作")):
            return self.get("generate_image")
        if any(word in lowered for word in ("continuity", "连续", "一致性")):
            return self.get("check_character_identity")
        return self.get("create_story_outline")


def default_skill_registry() -> SkillRegistry:
    return SkillRegistry(Path(__file__).resolve().parents[3] / "skills").load()
