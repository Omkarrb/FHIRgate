"""Read-only investigation endpoints over persisted validation runs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.persistence.db import get_session
from app.persistence.models import Defect, ValidationRun

router = APIRouter()


def _summary(run: ValidationRun) -> dict:
    return {
        "id": run.id,
        "trigger_event": run.message.trigger_event,
        "verdict": run.verdict,
        "counts": {
            "blocking": run.blocking,
            "warnings": run.warnings,
            "information": run.information,
        },
        "created_at": run.created_at.isoformat(),
    }


def _defect(defect: Defect) -> dict:
    return {
        "severity": defect.severity,
        "code": defect.code,
        "message": defect.message,
        "location": defect.location,
        "explanation": defect.explanation,
        "suggested_fix": defect.suggested_fix,
    }


@router.get("/runs", tags=["runs"])
def list_runs(limit: int = 50, session: Session = Depends(get_session)) -> list[dict]:
    """List recent validation runs (most recent first)."""
    runs = session.scalars(
        select(ValidationRun).order_by(ValidationRun.id.desc()).limit(limit)
    ).all()
    return [_summary(run) for run in runs]


@router.get("/runs/{run_id}", tags=["runs"])
def get_run(run_id: int, session: Session = Depends(get_session)) -> dict:
    """Get one validation run with its mapped bundle and defect list."""
    run = session.get(ValidationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="validation run not found")
    return {**_summary(run), "bundle": run.bundle, "defects": [_defect(d) for d in run.defects]}
