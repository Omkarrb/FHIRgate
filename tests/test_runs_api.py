from app.persistence.store import store_result

FAKE_RESULT = {
    "trigger_event": "A01",
    "verdict": "BLOCKED",
    "counts": {"blocking": 1, "warnings": 1, "information": 0},
    "issues": [
        {"severity": "error", "code": "required", "message": "type required", "location": "Encounter"},
        {"severity": "warning", "code": None, "message": "narrative", "location": "Patient"},
    ],
    "bundle": {"resourceType": "Bundle", "type": "collection", "entry": []},
}


def test_list_and_get_run(client, db_session):
    run = store_result(db_session, "MSH|^~\\&|...", FAKE_RESULT)

    listing = client.get("/api/v1/runs")
    assert listing.status_code == 200
    assert any(item["id"] == run.id for item in listing.json())

    detail = client.get(f"/api/v1/runs/{run.id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["verdict"] == "BLOCKED"
    assert body["counts"]["blocking"] == 1
    assert len(body["defects"]) == 2

    assert client.get("/api/v1/runs/999999").status_code == 404
