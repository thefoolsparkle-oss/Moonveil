from __future__ import annotations

from collections.abc import Iterable

ASSET_TYPES = {"image", "video", "audio", "document", "other"}
RELATION_TYPES = {
    "identity_reference", "costume_reference", "scene_reference", "prop_reference",
    "style_reference", "composition_reference", "pose_reference", "motion_reference",
    "start_frame", "end_frame", "audio_reference", "generated_from", "derived_from",
    "selected_version", "belongs_to_shot",
}
SHOT_STATUSES = {"draft", "preparing", "ready", "generating", "completed", "blocked"}
JOB_STATUSES = {
    "draft", "queued", "submitting", "submitted", "running", "succeeded", "failed",
    "cancelled", "recovering", "expired",
}
TRANSITIONS = {
    "draft": {"queued", "cancelled"},
    "queued": {"submitting", "cancelled"},
    "submitting": {"submitted", "failed", "cancelled"},
    "submitted": {"running", "recovering", "failed", "cancelled"},
    "running": {"succeeded", "failed", "cancelled", "recovering"},
    "failed": {"queued"},
    "recovering": {"queued", "running", "failed", "expired", "cancelled"},
    "succeeded": set(), "cancelled": set(), "expired": set(),
}


class DomainRuleError(ValueError):
    pass


def require_choice(value: str, allowed: Iterable[str], label: str) -> str:
    if value not in set(allowed):
        raise DomainRuleError(f"invalid {label}: {value}")
    return value


def require_transition(current: str, target: str) -> None:
    if target not in TRANSITIONS.get(current, set()):
        raise DomainRuleError(f"illegal GenerationJob transition: {current} -> {target}")
