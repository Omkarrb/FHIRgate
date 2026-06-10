"""Map parsed HL7 v2 ADT data to ISiK-profiled FHIR R4 resources.

Produces a `collection` Bundle of Patient + Encounter (+ Condition per DG1).
Each resource declares its ISiK profile via `meta.profile`, so the official
validator checks it against the gematik ISiK Basismodul. Mapping decisions and
provenance are documented in ``docs/MAPPING.md``.
"""

from __future__ import annotations

import uuid
from datetime import date

from app.hl7_parser.adt import ParsedAdt, ParsedDiagnosis, ParsedEncounter, ParsedPatient

# Canonical URLs from de.gematik.isik-basismodul#4.0.3 (verified against the package).
ISIK_PATIENT_PROFILE = "https://gematik.de/fhir/isik/StructureDefinition/ISiKPatient"
ISIK_ENCOUNTER_PROFILE = (
    "https://gematik.de/fhir/isik/StructureDefinition/ISiKKontaktGesundheitseinrichtung"
)
ISIK_DIAGNOSE_PROFILE = "https://gematik.de/fhir/isik/StructureDefinition/ISiKDiagnose"

_V2_0203 = "http://terminology.hl7.org/CodeSystem/v2-0203"
_V3_ACTCODE = "http://terminology.hl7.org/CodeSystem/v3-ActCode"
_KONTAKTEBENE = "http://fhir.de/CodeSystem/Kontaktebene"
_FACHABTEILUNG = "http://fhir.de/CodeSystem/dkgev/Fachabteilungsschluessel"
_CONDITION_CLINICAL = "http://terminology.hl7.org/CodeSystem/condition-clinical"
ICD10GM_SYSTEM = "http://fhir.de/CodeSystem/bfarm/icd-10-gm"
# ISiKICD10GMCoding requires Coding.version (the annual ICD-10-GM edition).
ICD10GM_VERSION = "2026"
# The ISiK Kontaktebene slice is pattern-discriminated on this exact code (as in
# gematik's own examples); other levels would not match the required slice.
_KONTAKTEBENE_CODE = "abteilungskontakt"

_GENDER = {"M": "male", "F": "female", "O": "other", "U": "unknown", "A": "other", "N": "other"}
# HL7 v2 PV1-2 patient class -> FHIR v3 ActCode encounter class
_ENCOUNTER_CLASS = {"I": "IMP", "O": "AMB", "E": "EMER", "P": "PRENC", "R": "AMB", "B": "OBSENC"}
# ADT trigger event -> FHIR Encounter.status (demonstrator default)
_STATUS_BY_EVENT = {"A01": "in-progress", "A04": "in-progress", "A08": "in-progress"}


def _format_date(raw: str | None) -> str | None:
    if not raw:
        return None
    d = raw.strip()
    if len(d) >= 8 and d[:8].isdigit():
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    if len(d) >= 6 and d[:6].isdigit():
        return f"{d[:4]}-{d[4:6]}"
    if len(d) >= 4 and d[:4].isdigit():
        return d[:4]
    return None


def _patient_resource(p: ParsedPatient) -> dict:
    resource: dict = {"resourceType": "Patient", "meta": {"profile": [ISIK_PATIENT_PROFILE]}}
    if p.identifier:
        resource["identifier"] = [
            {
                "type": {"coding": [{"system": _V2_0203, "code": "MR"}]},
                "system": "https://fhirgate.example/sid/patient-id",
                "value": p.identifier,
            }
        ]
    if p.family or p.given:
        name: dict = {"use": "official"}
        if p.family:
            name["family"] = p.family
        if p.given:
            name["given"] = [p.given]
        resource["name"] = [name]
    gender = _GENDER.get((p.gender or "").upper())
    if gender:
        resource["gender"] = gender
    birth = _format_date(p.birth_date)
    if birth:
        resource["birthDate"] = birth
    return resource


def _encounter_resource(e: ParsedEncounter, patient_ref: str, status: str) -> dict:
    resource: dict = {
        "resourceType": "Encounter",
        "meta": {"profile": [ISIK_ENCOUNTER_PROFILE]},
        "status": status,
        "class": {
            "system": _V3_ACTCODE,
            "code": _ENCOUNTER_CLASS.get((e.class_code or "").upper(), "IMP"),
        },
        # ISiK requires the (pattern-discriminated) Kontaktebene slice on Encounter.type.
        "type": [{"coding": [{"system": _KONTAKTEBENE, "code": _KONTAKTEBENE_CODE}]}],
        "subject": {"reference": patient_ref},
    }
    if e.identifier:
        resource["identifier"] = [
            {
                "type": {"coding": [{"system": _V2_0203, "code": "VN"}]},
                "system": "https://fhirgate.example/sid/besuchsnummer",
                "value": e.identifier,
            }
        ]
    start = _format_date(e.period_start)
    if start:
        # ISiK-enc-5: in-progress contacts must provide a start time.
        resource["period"] = {"start": start}
    if e.service_code:
        resource["serviceType"] = {"coding": [{"system": _FACHABTEILUNG, "code": e.service_code}]}
    return resource


def _condition_resource(
    d: ParsedDiagnosis, patient_ref: str, encounter_ref: str, default_recorded: str
) -> dict:
    code: dict = {}
    if d.code:
        coding: dict = {"system": ICD10GM_SYSTEM, "version": ICD10GM_VERSION, "code": d.code}
        if d.display:
            coding["display"] = d.display
        code["coding"] = [coding]
    elif d.display:
        code["text"] = d.display
    return {
        "resourceType": "Condition",
        "meta": {"profile": [ISIK_DIAGNOSE_PROFILE]},
        "clinicalStatus": {"coding": [{"system": _CONDITION_CLINICAL, "code": "active"}]},
        "code": code or {"text": "unspecified"},
        "subject": {"reference": patient_ref},
        "encounter": {"reference": encounter_ref},
        "recordedDate": _format_date(d.recorded_date) or default_recorded,
    }


def map_adt_to_bundle(parsed: ParsedAdt) -> dict:
    patient_ref = f"urn:uuid:{uuid.uuid4()}"
    encounter_ref = f"urn:uuid:{uuid.uuid4()}"
    status = _STATUS_BY_EVENT.get(parsed.trigger_event, "in-progress")
    default_recorded = _format_date(parsed.encounter.period_start) or date.today().isoformat()

    entries = [
        {"fullUrl": patient_ref, "resource": _patient_resource(parsed.patient)},
        {
            "fullUrl": encounter_ref,
            "resource": _encounter_resource(parsed.encounter, patient_ref, status),
        },
    ]
    for diagnosis in parsed.diagnoses:
        entries.append(
            {
                "fullUrl": f"urn:uuid:{uuid.uuid4()}",
                "resource": _condition_resource(
                    diagnosis, patient_ref, encounter_ref, default_recorded
                ),
            }
        )
    return {"resourceType": "Bundle", "type": "collection", "entry": entries}
