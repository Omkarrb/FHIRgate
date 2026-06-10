from app.persistence.store import store_result

FAKE_RESULT = {
    "trigger_event": "A01",
    "verdict": "BLOCKED",
    "counts": {"blocking": 1, "warnings": 2, "information": 0},
    "issues": [
        {"severity": "error", "code": "required", "message": "type required", "location": "Encounter"},
        {"severity": "warning", "code": "code-invalid", "message": "cannot validate", "location": "Condition"},
        {"severity": "warning", "code": None, "message": "narrative", "location": "Patient"},
    ],
    "bundle": {"resourceType": "Bundle", "type": "collection", "entry": []},
}


def test_store_result_persists_message_run_and_defects(db_session):
    run = store_result(db_session, "MSH|^~\\&|...", FAKE_RESULT)
    assert run.id is not None
    assert run.verdict == "BLOCKED"
    assert run.blocking == 1
    assert run.warnings == 2
    assert run.message.trigger_event == "A01"
    assert run.bundle["resourceType"] == "Bundle"
    assert len(run.defects) == 3
    assert run.defects[0].severity == "error"
