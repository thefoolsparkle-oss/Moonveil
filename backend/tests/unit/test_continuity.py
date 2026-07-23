from types import SimpleNamespace

from app.application.continuity import check_shot_continuity, continuity_snapshot


def test_continuity_report_is_advisory_and_does_not_select_versions():
    previous = SimpleNamespace(scene_id="scene-a", end_state="standing")
    shot = SimpleNamespace(scene_id="scene-b", start_state="seated")
    report = check_shot_continuity(shot, previous)
    assert report["status"] == "advisory"
    assert report["selected_versions_modified"] is False
    assert {item["code"] for item in report["issues"]} == {"state_transition_mismatch"}
    transition = check_shot_continuity(SimpleNamespace(scene_id="scene-b", start_state=""), previous)
    assert {item["code"] for item in transition["issues"]} == {"scene_transition_unexplained"}


def test_continuity_snapshot_is_a_value_copy_of_reviewed_inputs():
    previous = SimpleNamespace(id="previous", sequence_number=1, scene_id="scene-a", start_state="", end_state="standing", character_ids=["character-a"], character_look_ids=[], prop_ids=[], selected_asset_version_ids=["version-a"])
    shot = SimpleNamespace(id="current", sequence_number=2, scene_id="scene-a", start_state="standing", end_state="walking", character_ids=["character-a"], character_look_ids=[], prop_ids=[], selected_asset_version_ids=["version-b"])
    snapshot = continuity_snapshot(shot, previous)
    shot.character_ids.append("mutated")
    assert snapshot["shot"]["character_ids"] == ["character-a"]
