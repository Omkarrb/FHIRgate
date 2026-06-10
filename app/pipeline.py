"""End-to-end ingest pipeline: parse HL7 v2 ADT -> map to ISiK FHIR -> validate -> gate."""

from __future__ import annotations

from dataclasses import asdict

from app.config.settings import get_settings
from app.gate.gate import evaluate
from app.hl7_parser import parse_adt
from app.mapping import map_adt_to_bundle
from app.validation.validator import validate_bundle


def run_pipeline(raw_hl7: str) -> dict:
    settings = get_settings()
    parsed = parse_adt(raw_hl7)
    bundle = map_adt_to_bundle(parsed)

    # Pass only the ISiK package; the validator auto-resolves its declared
    # dependencies (de.basisprofil.r4, hl7.fhir.r4.core, terminology).
    result = validate_bundle(
        bundle,
        fhir_version=settings.fhir_version,
        igs=[settings.isik_package],
        tx=settings.validator_tx,
        validator_url=settings.validator_url,
    )
    if not result.ok:
        return {
            "trigger_event": parsed.trigger_event,
            "validation_ok": False,
            "error": result.error,
            "bundle": bundle,
        }

    verdict = evaluate(result.issues)
    return {
        "trigger_event": parsed.trigger_event,
        "validation_ok": True,
        "verdict": verdict.verdict,
        "counts": {
            "blocking": verdict.blocking,
            "warnings": verdict.warnings,
            "information": verdict.information,
        },
        "issues": [asdict(i) for i in result.issues],
        "bundle": bundle,
    }
