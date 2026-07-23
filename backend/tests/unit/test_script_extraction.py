from app.application.script_extraction import extract_candidates


def test_extract_candidates_is_deterministic_and_deduplicated():
    content = "角色：林月\n场景: 天台\n道具：红伞\n对白：别回头\n角色：林月"
    assert extract_candidates(content) == [
        {"kind": "character", "name": "林月", "description": ""},
        {"kind": "scene", "name": "天台", "description": ""},
        {"kind": "prop", "name": "红伞", "description": ""},
        {"kind": "dialogue", "name": "别回头", "description": ""},
    ]
