"""Deterministic advisory continuity checks; never mutate selections."""
from __future__ import annotations


def continuity_snapshot(shot, previous_shot) -> dict:
    """Preserve the reviewed inputs without making a second source of truth."""
    def serialize(item):
        if not item:
            return None
        return {
            "shot_id": item.id,
            "sequence_number": item.sequence_number,
            "scene_id": item.scene_id,
            "start_state": item.start_state,
            "end_state": item.end_state,
            "character_ids": list(item.character_ids),
            "character_look_ids": list(item.character_look_ids),
            "prop_ids": list(item.prop_ids),
            "selected_asset_version_ids": list(item.selected_asset_version_ids),
        }
    return {"shot": serialize(shot), "previous_shot": serialize(previous_shot)}


def check_shot_continuity(shot, previous_shot) -> dict:
    issues: list[dict[str, str]] = []
    if previous_shot and shot.scene_id and previous_shot.scene_id and shot.scene_id != previous_shot.scene_id and not shot.start_state:
        issues.append({"code": "scene_transition_unexplained", "message": "scene changes without a declared start state"})
    if previous_shot and previous_shot.end_state and shot.start_state and previous_shot.end_state != shot.start_state:
        issues.append({"code": "state_transition_mismatch", "message": "start state does not match previous shot end state"})
    return {"status": "advisory", "issues": issues, "selected_versions_modified": False}
