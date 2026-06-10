import app.explain.explainer as explainer
from app.explain.explainer import Explanation, explain_defects
from app.persistence.store import store_result

FAKE_RESULT = {
    "trigger_event": "A01",
    "verdict": "BLOCKED",
    "counts": {"blocking": 1, "warnings": 0, "information": 0},
    "issues": [
        {"severity": "error", "code": "required", "message": "type required", "location": "Encounter"},
    ],
    "bundle": {"resourceType": "Bundle", "type": "collection", "entry": []},
}


def test_explain_returns_empty_for_no_defects():
    assert explain_defects([]) == []


def test_explain_falls_back_without_key(monkeypatch):
    monkeypatch.setattr(explainer, "_api_key", lambda: None)
    out = explain_defects([{"severity": "error", "code": "x", "message": "m", "location": "Encounter"}])
    assert len(out) == 1
    assert isinstance(out[0], Explanation)
    assert "Encounter" in out[0].explanation
    assert out[0].suggested_fix


def test_explain_endpoint_persists_explanations(client, db_session, monkeypatch):
    monkeypatch.setattr(explainer, "_api_key", lambda: None)
    run = store_result(db_session, "MSH|^~\\&|...", FAKE_RESULT)

    resp = client.post(f"/api/v1/runs/{run.id}/explain")
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == "BLOCKED"
    assert len(body["defects"]) == 1
    assert body["defects"][0]["explanation"]
    assert body["defects"][0]["suggested_fix"]

    # Explanations are persisted on the run's defects.
    detail = client.get(f"/api/v1/runs/{run.id}")
    assert detail.json()["defects"][0]["explanation"]


def test_explain_endpoint_404_for_missing_run(client):
    assert client.post("/api/v1/runs/999999/explain").status_code == 404
