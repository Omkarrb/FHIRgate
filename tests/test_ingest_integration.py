"""Integration tests for the real validator pipeline. Auto-skip without Docker + image."""

from pathlib import Path

import pytest

from app.validation.validator import docker_available, image_exists

pytestmark = pytest.mark.skipif(
    not (docker_available() and image_exists()),
    reason="requires Docker daemon + fhirgate-validator image",
)


def _seg(name: str, fields: dict[int, str]) -> str:
    n = max(fields) if fields else 0
    return "|".join([name] + [fields.get(i, "") for i in range(1, n + 1)])


_MSH = r"MSH|^~\&|KIS|KH|FHIRGATE|FHIRGATE|20260609101500||ADT^A01|MSG|P|2.5"
_PID = _seg("PID", {1: "1", 3: "10000001^^^KH^MR", 5: "Mustermann^Erika", 7: "19850312", 8: "F"})

READY = "\r".join(
    [
        _MSH,
        _PID,
        _seg("PV1", {1: "1", 2: "I", 3: "STA1", 10: "0100", 19: "V001", 44: "20260609101500"}),
        _seg("DG1", {1: "1", 3: "M17.0^Primaere Gonarthrose^I10", 6: "F"}),
    ]
)

BLOCKED = "\r".join(
    [
        _MSH,
        _PID,
        _seg("PV1", {1: "1", 2: "I", 3: "STA1", 19: "V002"}),  # no admit time -> ISiK-enc-5
    ]
)


def test_sample_file_returns_real_verdict():
    from app.pipeline import run_pipeline

    raw = (
        Path(__file__).resolve().parents[1] / "data" / "samples" / "adt_a01_example.hl7"
    ).read_text(encoding="utf-8")
    out = run_pipeline(raw)
    assert out["validation_ok"] is True
    assert out["verdict"] in {"READY", "GO_WITH_FINDINGS", "BLOCKED"}


def test_ready_message_is_go():
    from app.pipeline import run_pipeline

    out = run_pipeline(READY)
    assert out["validation_ok"] is True
    assert out["counts"]["blocking"] == 0
    assert out["verdict"] != "BLOCKED"


def test_blocked_message_is_no_go():
    from app.pipeline import run_pipeline

    out = run_pipeline(BLOCKED)
    assert out["verdict"] == "BLOCKED"
    assert out["counts"]["blocking"] >= 1
