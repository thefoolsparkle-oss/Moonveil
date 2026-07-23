from __future__ import annotations

import pytest

from app.domain.rules import DomainRuleError, require_transition


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("draft", "queued"), ("queued", "submitting"), ("submitting", "submitted"),
        ("submitted", "running"), ("running", "succeeded"), ("running", "failed"),
        ("queued", "cancelled"), ("submitting", "cancelled"), ("submitted", "cancelled"),
        ("running", "cancelled"), ("failed", "queued"), ("submitted", "recovering"),
        ("running", "recovering"), ("recovering", "queued"),
    ],
)
def test_all_required_legal_job_transitions(current: str, target: str):
    require_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("draft", "succeeded"), ("draft", "running"), ("queued", "succeeded"),
        ("succeeded", "running"), ("succeeded", "failed"), ("succeeded", "cancelled"),
        ("cancelled", "running"), ("cancelled", "succeeded"), ("failed", "succeeded"),
        ("expired", "running"),
    ],
)
def test_required_illegal_job_transitions_are_rejected(current: str, target: str):
    with pytest.raises(DomainRuleError):
        require_transition(current, target)
