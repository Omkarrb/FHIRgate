"""On-demand GenAI explanations for a stored validation run's defects."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.explain.explainer import explain_defects
from app.persistence.db import get_session
from app.persistence.models import ValidationRun

router = APIRouter()


@router.post("/runs/{run_id}/explain", tags=["explain"])
def explain_run(run_id: int, session: Session = Depends(get_session)) -> dict:
    """Generate plain-language explanations + fixes for a run's defects and persist them."""
    run = session.get(ValidationRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="validation run not found")

    payload = [
        {"severity": d.severity, "code": d.code, "message": d.message, "location": d.location}
        for d in run.defects
    ]
    explanations = explain_defects(payload)
    for defect, exp in zip(run.defects, explanations, strict=False):
        defect.explanation = exp.explanation
        defect.suggested_fix = exp.suggested_fix
    session.commit()

    return {
        "run_id": run.id,
        "verdict": run.verdict,
        "defects": [
            {
                "severity": d.severity,
                "location": d.location,
                "message": d.message,
                "explanation": d.explanation,
                "suggested_fix": d.suggested_fix,
            }
            for d in run.defects
        ],
    }
