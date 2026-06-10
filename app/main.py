"""FHIRgate API entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import __version__
from app.api.explain import router as explain_router
from app.api.ingest import router as ingest_router
from app.api.runs import router as runs_router
from app.config.settings import get_settings
from app.persistence.db import init_db

settings = get_settings()

DESCRIPTION = """
**FHIRgate** ingests legacy **HL7 v2 ADT** messages, maps them to ISiK-profiled FHIR R4,
validates conformance against the official gematik **ISiK Basismodul**, and returns a pass/fail
**readiness gate** with AI-explained defects.

⚕️ _Non-diagnostic demonstrator. Synthetic data only. Not certified software._

**Flow:** `POST /api/v1/ingest` → parse → map → validate → gate → persist, then inspect via
`/api/v1/runs` and enrich with `/api/v1/runs/{id}/explain`.
"""

TAGS_METADATA = [
    {"name": "ingest", "description": "Ingest an HL7 v2 ADT message and get its ISiK readiness verdict."},
    {"name": "runs", "description": "Inspect persisted validation runs and their defects."},
    {"name": "explain", "description": "AI-written plain-language explanations + fixes for a run's defects."},
    {"name": "meta", "description": "Liveness and service metadata."},
]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    summary="HL7 v2 → FHIR (ISiK) mapping & conformance validator",
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    contact={"name": "Anirudh R. Banahatti"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
)

app.include_router(ingest_router, prefix=settings.api_v1_prefix)
app.include_router(runs_router, prefix=settings.api_v1_prefix)
app.include_router(explain_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "app": settings.app_name, "version": __version__}
