"""Ingest endpoint: POST a raw HL7 v2 ADT message, get back an ISiK readiness verdict."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app.hl7_parser.adt import Hl7ParseError
from app.persistence.db import get_session
from app.persistence.store import store_result
from app.pipeline import run_pipeline

router = APIRouter()


@router.post("/ingest", tags=["ingest"])
def ingest(
    message: str = Body(..., media_type="text/plain"),
    session: Session = Depends(get_session),
) -> dict:
    """Ingest one HL7 v2 ADT message, validate against ISiK, persist it, and return the verdict."""
    try:
        result = run_pipeline(message)
    except Hl7ParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not result.get("validation_ok"):
        # Validator infrastructure problem (e.g. Docker daemon or image missing).
        raise HTTPException(status_code=503, detail=result.get("error"))
    run = store_result(session, message, result)
    return {"run_id": run.id, **result}
