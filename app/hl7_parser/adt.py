"""Parse HL7 v2 ADT messages (A01/A04/A08) into a small typed structure.

We use python-hl7 for tokenisation of PID/PV1/DG1 and split composite fields on
the component separator ('^') ourselves to keep component access explicit. The
MSH message type is read from the raw segment because python-hl7 treats
MSH-1/MSH-2 specially. Only the fields needed for the ISiK mapping are extracted.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import hl7

SUPPORTED_EVENTS = {"A01", "A04", "A08"}


@dataclass
class ParsedPatient:
    identifier: str | None = None
    family: str | None = None
    given: str | None = None
    gender: str | None = None      # HL7 PID-8 raw (M/F/O/U/...)
    birth_date: str | None = None  # HL7 PID-7 raw (YYYYMMDD)


@dataclass
class ParsedDiagnosis:
    code: str | None = None            # DG1-3.1 (e.g. ICD-10-GM code)
    display: str | None = None         # DG1-3.2, fallback DG1-4
    coding_system: str | None = None   # DG1-3.3 raw (source coding system name)
    recorded_date: str | None = None   # DG1-5 (diagnosis date/time)
    diagnosis_type: str | None = None  # DG1-6 (A=admitting/W=working/F=final)


@dataclass
class ParsedEncounter:
    identifier: str | None = None    # PV1-19 visit number
    class_code: str | None = None    # PV1-2 patient class (I/O/E/...)
    service_code: str | None = None  # PV1-10 hospital service
    period_start: str | None = None  # PV1-44 admit date/time (raw DTM)


@dataclass
class ParsedAdt:
    trigger_event: str
    patient: ParsedPatient
    encounter: ParsedEncounter
    diagnoses: list[ParsedDiagnosis] = field(default_factory=list)


class Hl7ParseError(ValueError):
    """Raised when the message is not a parseable, supported ADT message."""


def _normalise(raw: str) -> str:
    # HL7 segments are CR-separated; tolerate LF / CRLF input.
    return raw.replace("\r\n", "\r").replace("\n", "\r").strip()


def _raw_segment(text: str, name: str) -> str | None:
    for line in text.split("\r"):
        if line.startswith(name + "|"):
            return line
    return None


def _msh_message_type(text: str) -> str | None:
    msh = _raw_segment(text, "MSH")
    if not msh:
        return None
    fields = msh.split("|")
    # MSH-1 is the field separator itself, so MSH-9 lands at split index 8.
    return fields[8] if len(fields) > 8 else None


def _seg_field(seg: hl7.Segment, index: int) -> str | None:
    if index >= len(seg):
        return None
    value = str(seg[index]).strip()
    return value or None


def _field(message: hl7.Message, segment: str, index: int) -> str | None:
    try:
        seg = message.segment(segment)
    except KeyError:
        return None
    return _seg_field(seg, index)


def _segments(message: hl7.Message, name: str) -> list[hl7.Segment]:
    try:
        return list(message.segments(name))
    except KeyError:
        return []


def _component(value: str | None, n: int) -> str | None:
    if not value:
        return None
    parts = value.split("^")
    if n < len(parts):
        return parts[n].strip() or None
    return None


def parse_adt(raw: str) -> ParsedAdt:
    text = _normalise(raw)
    if not text.startswith("MSH"):
        raise Hl7ParseError("message does not start with an MSH segment")

    trigger = _component(_msh_message_type(text), 1) or ""
    if trigger not in SUPPORTED_EVENTS:
        raise Hl7ParseError(
            f"unsupported or missing ADT trigger event: {trigger or '(none)'}"
        )

    try:
        message = hl7.parse(text)
    except Exception as exc:  # noqa: BLE001 - surface any parse failure uniformly
        raise Hl7ParseError(f"could not parse HL7 message: {exc}") from exc

    pid3 = _field(message, "PID", 3)
    pid5 = _field(message, "PID", 5)
    patient = ParsedPatient(
        identifier=_component(pid3, 0),
        family=_component(pid5, 0),
        given=_component(pid5, 1),
        gender=_field(message, "PID", 8),
        birth_date=_field(message, "PID", 7),
    )
    encounter = ParsedEncounter(
        class_code=_field(message, "PV1", 2),
        service_code=_component(_field(message, "PV1", 10), 0),
        identifier=_component(_field(message, "PV1", 19), 0),
        period_start=_field(message, "PV1", 44),
    )
    diagnoses = []
    for seg in _segments(message, "DG1"):
        dg1_3 = _seg_field(seg, 3)
        diagnoses.append(
            ParsedDiagnosis(
                code=_component(dg1_3, 0),
                display=_component(dg1_3, 1) or _seg_field(seg, 4),
                coding_system=_component(dg1_3, 2),
                recorded_date=_seg_field(seg, 5),
                diagnosis_type=_seg_field(seg, 6),
            )
        )
    return ParsedAdt(
        trigger_event=trigger, patient=patient, encounter=encounter, diagnoses=diagnoses
    )
