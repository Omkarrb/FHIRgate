"""Persist a pipeline result (message + validation run + defects)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.persistence.models import Defect, Message, ValidationRun


def store_result(session: Session, raw_hl7: str, result: dict) -> ValidationRun:
    """Store an ingest result and return the persisted ValidationRun."""
    message = Message(trigger_event=result.get("trigger_event"), raw=raw_hl7)
    counts = result.get("counts", {})
    run = ValidationRun(
        message=message,
        verdict=result.get("verdict", "UNKNOWN"),
        blocking=counts.get("blocking", 0),
        warnings=counts.get("warnings", 0),
        information=counts.get("information", 0),
        bundle=result.get("bundle", {}),
    )
    for issue in result.get("issues", []):
        run.defects.append(
            Defect(
                severity=issue.get("severity", "information"),
                code=issue.get("code"),
                message=issue.get("message"),
                location=issue.get("location"),
            )
        )
    session.add(message)
    session.add(run)
    session.commit()
    session.refresh(run)
    return run
