"""Deterministic, cost-free first-pass Script asset extraction."""
from __future__ import annotations

import re


_ENGLISH_MARKERS = {"character": "character", "scene": "scene", "prop": "prop", "dialogue": "dialogue"}


_MARKERS = {"角色": "character", "人物": "character", "场景": "scene", "道具": "prop", "对白": "dialogue"}


def extract_candidates(content: str) -> list[dict[str, str]]:
    """Parse explicit Chinese screenplay markers; never invent hidden entities."""
    seen: set[tuple[str, str]] = set()
    candidates: list[dict[str, str]] = []
    for line in content.replace("\r\n", "\n").splitlines():
        english_match = re.match(r"^\s*(character|scene|prop|dialogue)\s*[:：]\s*(.+?)\s*$", line, re.IGNORECASE)
        if english_match:
            kind, value = _ENGLISH_MARKERS[english_match.group(1).casefold()], english_match.group(2)
            key = (kind, value.casefold())
            if key not in seen:
                seen.add(key); candidates.append({"kind": kind, "name": value, "description": ""})
            continue
        match = re.match(r"^\s*(角色|人物|场景|道具|对白)\s*[：:]\s*(.+?)\s*$", line)
        if not match:
            continue
        kind, value = _MARKERS[match.group(1)], match.group(2)
        key = (kind, value.casefold())
        if key not in seen:
            seen.add(key); candidates.append({"kind": kind, "name": value, "description": ""})
    return candidates
