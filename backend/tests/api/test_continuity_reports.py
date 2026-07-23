from fastapi.testclient import TestClient

from app.infrastructure.database import get_session
from app.main import app


def test_continuity_reports_are_persisted_and_acknowledged_without_mutating_shots(session_factory, storage, runner):
    def override_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.state.storage, app.state.runner = storage, runner
    try:
        client = TestClient(app)
        project = client.post("/projects", json={"name": "Continuity API"}).json()
        first = client.post(f"/projects/{project['id']}/shots", json={"sequence_number": 1, "title": "First", "end_state": "standing"}).json()
        second = client.post(f"/projects/{project['id']}/shots", json={"sequence_number": 2, "title": "Second", "previous_shot_id": first["id"], "start_state": "seated"}).json()
        original_selection = second["selected_asset_version_ids"]
        report = client.post(f"/shots/{second['id']}/continuity-reports")
        assert report.status_code == 201
        assert report.json()["review_status"] == "open"
        assert {item["code"] for item in report.json()["report"]["issues"]} == {"state_transition_mismatch"}
        assert client.get(f"/shots/{second['id']}").json()["selected_asset_version_ids"] == original_selection
        listed = client.get(f"/projects/{project['id']}/continuity-reports")
        assert [item["id"] for item in listed.json()] == [report.json()["id"]]
        acknowledged = client.post(f"/continuity-reports/{report.json()['id']}/acknowledge")
        assert acknowledged.status_code == 200
        assert acknowledged.json()["review_status"] == "acknowledged"
        assert acknowledged.json()["reviewed_at"]
        assert client.post("/shots/missing/continuity-reports").status_code == 404
    finally:
        app.dependency_overrides.clear()
