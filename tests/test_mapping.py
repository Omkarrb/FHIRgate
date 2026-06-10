from app.hl7_parser import parse_adt
from app.mapping import (
    ICD10GM_SYSTEM,
    ISIK_DIAGNOSE_PROFILE,
    ISIK_ENCOUNTER_PROFILE,
    ISIK_PATIENT_PROFILE,
    map_adt_to_bundle,
)

_KONTAKTEBENE = "http://fhir.de/CodeSystem/Kontaktebene"


def _seg(name: str, fields: dict[int, str]) -> str:
    n = max(fields) if fields else 0
    return "|".join([name] + [fields.get(i, "") for i in range(1, n + 1)])


A01 = "\r".join(
    [
        r"MSH|^~\&|KIS|KH|FHIRGATE|FHIRGATE|20260609101500||ADT^A01|MSG1|P|2.5",
        _seg("PID", {1: "1", 3: "10000001^^^KH^MR", 5: "Mustermann^Erika", 7: "19850312", 8: "F"}),
        _seg("PV1", {1: "1", 2: "I", 3: "STA1", 10: "0100", 19: "V001", 44: "20260609101500"}),
        _seg("DG1", {1: "1", 3: "M17.0^Primaere Gonarthrose^I10", 6: "F"}),
    ]
)


def _resource(bundle, rtype):
    return next(e["resource"] for e in bundle["entry"] if e["resource"]["resourceType"] == rtype)


def test_maps_patient_encounter_condition():
    bundle = map_adt_to_bundle(parse_adt(A01))
    assert bundle["type"] == "collection"

    patient = _resource(bundle, "Patient")
    assert ISIK_PATIENT_PROFILE in patient["meta"]["profile"]
    assert patient["gender"] == "female"
    assert patient["birthDate"] == "1985-03-12"
    assert patient["name"][0]["family"] == "Mustermann"

    encounter = _resource(bundle, "Encounter")
    assert ISIK_ENCOUNTER_PROFILE in encounter["meta"]["profile"]
    assert encounter["class"]["code"] == "IMP"
    systems = [c["system"] for t in encounter["type"] for c in t["coding"]]
    assert _KONTAKTEBENE in systems
    assert encounter["period"]["start"] == "2026-06-09"
    assert encounter["serviceType"]["coding"][0]["code"] == "0100"
    assert encounter["subject"]["reference"].startswith("urn:uuid:")

    condition = _resource(bundle, "Condition")
    assert ISIK_DIAGNOSE_PROFILE in condition["meta"]["profile"]
    assert condition["code"]["coding"][0]["system"] == ICD10GM_SYSTEM
    assert condition["code"]["coding"][0]["code"] == "M17.0"
    assert condition["subject"]["reference"].startswith("urn:uuid:")
