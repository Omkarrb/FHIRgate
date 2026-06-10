import pytest

from app.hl7_parser import parse_adt
from app.hl7_parser.adt import Hl7ParseError


def _seg(name: str, fields: dict[int, str]) -> str:
    n = max(fields) if fields else 0
    return "|".join([name] + [fields.get(i, "") for i in range(1, n + 1)])


_MSH = r"MSH|^~\&|KIS|KH|FHIRGATE|FHIRGATE|20260609101500||ADT^A01|MSG1|P|2.5"

A01 = "\r".join(
    [
        _MSH,
        "EVN|A01|20260609101500",
        _seg("PID", {1: "1", 3: "10000001^^^KH^MR", 5: "Mustermann^Erika", 7: "19850312", 8: "F"}),
        _seg("PV1", {1: "1", 2: "I", 3: "STA1^101^1", 19: "V00001"}),
    ]
)

A01_FULL = "\r".join(
    [
        _MSH,
        _seg("PID", {1: "1", 3: "10000001^^^KH^MR", 5: "Mustermann^Erika", 7: "19850312", 8: "F"}),
        _seg("PV1", {1: "1", 2: "I", 3: "STA1", 10: "0100", 19: "V00001", 44: "20260609101500"}),
        _seg("DG1", {1: "1", 3: "M17.0^Primaere Gonarthrose^I10", 6: "F"}),
    ]
)


def test_parses_trigger_and_patient():
    parsed = parse_adt(A01)
    assert parsed.trigger_event == "A01"
    assert parsed.patient.identifier == "10000001"
    assert parsed.patient.family == "Mustermann"
    assert parsed.patient.given == "Erika"
    assert parsed.patient.gender == "F"
    assert parsed.patient.birth_date == "19850312"
    assert parsed.encounter.class_code == "I"
    assert parsed.encounter.identifier == "V00001"


def test_parses_diagnoses_and_encounter_extras():
    parsed = parse_adt(A01_FULL)
    assert parsed.encounter.service_code == "0100"
    assert parsed.encounter.period_start == "20260609101500"
    assert len(parsed.diagnoses) == 1
    diagnosis = parsed.diagnoses[0]
    assert diagnosis.code == "M17.0"
    assert diagnosis.coding_system == "I10"
    assert diagnosis.diagnosis_type == "F"


def test_accepts_lf_line_endings():
    parsed = parse_adt(A01.replace("\r", "\n"))
    assert parsed.trigger_event == "A01"


def test_rejects_non_adt_event():
    with pytest.raises(Hl7ParseError):
        parse_adt(r"MSH|^~\&|a|b|c|d|20260609||ORU^R01|1|P|2.5")
