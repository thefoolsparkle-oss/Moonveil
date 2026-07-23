from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_script_and_prompt_versions_are_append_only(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Studio"}).json()
        script = client.post(f"/projects/{project['id']}/scripts", json={"title": "Episode 1", "content": "First shot."}).json()
        version = client.post(f"/scripts/{script['id']}/versions", json={"content": "First shot.\n\nSecond shot."}).json()
        assert version["version_number"] == 2
        script_versions = client.get(f"/scripts/{script['id']}/versions").json()
        assert len(script_versions) == 2
        comparison = client.get(f"/scripts/{script['id']}/versions/{script_versions[0]['id']}/compare/{version['id']}").json()
        assert "+Second shot." in comparison["unified_diff"]
        restored = client.post(f"/scripts/{script['id']}/versions/{version['id']}/restore").json()
        assert restored["version_number"] == 3 and restored["content"] == version["content"]
        prompt = client.post(f"/projects/{project['id']}/prompt-templates", json={"name": "Keyframe", "capability": "text_to_image", "template": "{{shot}}"}).json()
        prompt_version = client.post(f"/prompt-templates/{prompt['id']}/versions", json={"template": "cinematic {{shot}}"}).json()
        assert prompt_version["version_number"] == 2
        prompt_first = client.get(f"/prompt-templates/{prompt['id']}/versions").json()[0]
        prompt_comparison = client.get(f"/prompt-templates/{prompt['id']}/versions/{prompt_first['id']}/compare/{prompt_version['id']}").json()
        assert "+cinematic {{shot}}" in prompt_comparison["unified_diff"]
        assert client.post(f"/prompt-templates/{prompt['id']}/versions/{prompt_first['id']}/restore").json()["version_number"] == 3
        marked = client.post(f"/scripts/{script['id']}/versions", json={"content": "角色：林月\n场景：天台\n道具：红伞\n对白：别回头"}).json()
        candidates = client.post(f"/projects/{project['id']}/scripts/{script['id']}/versions/{marked['id']}/extract-candidates").json()
        by_kind = {item["kind"]: item for item in candidates}
        assert set(by_kind) == {"character", "scene", "prop", "dialogue"}
        character = client.post(f"/script-candidates/{by_kind['character']['id']}/confirm").json()
        assert character["status"] == "confirmed" and character["entity_id"]
        assert client.post(f"/script-candidates/{by_kind['scene']['id']}/ignore").json()["status"] == "ignored"
        assert len(client.post(f"/projects/{project['id']}/scripts/{script['id']}/versions/{marked['id']}/extract-candidates").json()) == 4
        assert len(client.get(f"/projects/{project['id']}/script-candidates", params={"status": "pending"}).json()) == 2
        shots = client.post(f"/projects/{project['id']}/scripts/compile-shots", json={"version_id": version["id"]}).json()
        assert len(shots) == 2 and shots[0]["sequence_number"] == 1
        readiness = client.get(f"/shots/{shots[0]['id']}/readiness").json()
        assert readiness["ready"] is False and "summary" in readiness["missing"]
