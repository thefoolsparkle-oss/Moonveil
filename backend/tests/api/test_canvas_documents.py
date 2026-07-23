from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_canvas_persists_visual_state_and_rejects_cross_project_entity(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        first = client.post("/projects", json={"name": "First"}).json()
        second = client.post("/projects", json={"name": "Second"}).json()
        character = client.post(f"/projects/{second['id']}/characters", json={"name": "Elsewhere"}).json()
        created = client.post(f"/projects/{first['id']}/canvases", json={"name": "Board"})
        assert created.status_code == 201
        canvas = created.json()
        invalid_document = {"nodes": [{"id": "character-1", "type": "CharacterNode", "entity_id": character["id"]}], "edges": []}
        rejected = client.put(f"/canvases/{canvas['id']}", json={"document": invalid_document, "expected_revision": 0})
        assert rejected.status_code == 400
        document = {"nodes": [{"id": "note-1", "type": "NoteNode", "position": {"x": 12, "y": 20}}], "edges": [], "viewport": {"x": 1, "y": 2, "zoom": 1.2}, "ui_state": {"selected": ["note-1"]}}
        updated = client.put(f"/canvases/{canvas['id']}", json={"document": document, "expected_revision": 0})
        assert updated.status_code == 200 and updated.json()["revision"] == 1
        snapshot = client.post(f"/canvases/{canvas['id']}/snapshots", json={"label": "before edit"})
        assert snapshot.status_code == 201 and snapshot.json()["document"] == document
        context = client.post(f"/canvases/{canvas['id']}/context", json={"selected_node_ids": ["note-1"]})
        assert context.status_code == 200 and context.json()["selection"][0]["node_id"] == "note-1"
        stale = client.put(f"/canvases/{canvas['id']}", json={"document": document, "expected_revision": 0})
        assert stale.status_code == 409


def test_canvas_rejects_invalid_semantic_edges(session_factory, storage):
    with TestClient(create_app(session_factory, storage.root)) as client:
        project = client.post("/projects", json={"name": "Canvas"}).json()
        document = {"nodes": [{"id": "a", "type": "NoteNode"}, {"id": "b", "type": "NoteNode"}], "edges": [{"source": "a", "target": "b", "semantic_type": "not-a-relation"}]}
        response = client.post(f"/projects/{project['id']}/canvases", json={"name": "Invalid", "document": document})
        assert response.status_code == 400
