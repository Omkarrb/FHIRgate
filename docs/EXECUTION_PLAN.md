# FHIRgate — Execution Plan

**Project:** FHIRgate — HL7 v2 → FHIR (ISiK) Mapping & Conformance Validator
**Owner:** Anirudh R. Banahatti
**Created:** 2026-06-09
**Status:** all 7 phases (0–6) complete — see git history.

---

## North Star

> Take the messy legacy language hospitals actually speak (HL7 v2) and **prove** whether its translation into the format Germany now legally requires (ISiK FHIR) is correct — *before* the data is allowed to leave the building.

**Definition of Done:** a clean clone runs with one command, ingests a synthetic HL7 v2 ADT message, maps it to ISiK-profiled FHIR, validates it against the **official gematik ISiK package**, returns a **GO/NO-GO readiness verdict** with a categorized, **AI-explained** defect report, persists it, and shows it in a dashboard — all covered by tests + CI, documented, and recruiter-readable in 30 seconds.

## Why this plan is top-tier (principles)

1. **Walking skeleton first.** The single biggest technical risk is the validator integration, so Phase 1 proves it end-to-end on *one* message before any breadth is built.
2. **Real conformance, not opinion.** Validation uses the official HL7 validator + gematik's published ISiK package. The verdict is gematik's rules, not ours.
3. **Standards-based, documented mapping.** Mapping follows the official HL7 *v2-to-FHIR* Implementation Guide; every field decision is recorded in `MAPPING.md`.
4. **Deterministic gate, AI explains only.** Trust-critical: the LLM never changes a verdict; it only translates defects into plain language and degrades gracefully offline.
5. **Engineering rigor.** Tests, type-checking, linting, and CI from Phase 0 — not bolted on later.
6. **Living continuity.** A dated build log / changelog is maintained for every phase.
7. **Portfolio coherence.** Reuses Heltig's "readiness-gate" pattern so the two projects read as one demonstrated skill.

## Architecture (target)

```
HL7 v2 ADT ─▶ Parser ─▶ Mapper ─▶ ISiK FHIR ─▶ Validator service ─▶ Gate ─▶ Persistence ─▶ API + Dashboard
 (A01/04/08)  (hl7apy)  (v2→FHIR  (Patient/     (official HL7        (GO/    (PostgreSQL)
                         IG rules)  Encounter/    validator +          NO-GO)
                                    Condition)    ISiK package)          │
                                                                          ▼
                                                            Explainer (Claude) annotates each defect
```

## Stack

| Concern | Choice | Proves on CV |
|---|---|---|
| API | FastAPI / Uvicorn | FastAPI, REST API |
| HL7 v2 parsing | hl7apy (fallback python-hl7) | HL7 v2 |
| FHIR build | fhir.resources (Pydantic) | FHIR |
| Conformance | official HL7 validator (Docker) + `de.gematik.isik-basismodul`, `de.basisprofil.r4` | FHIR, validation, Docker |
| Persistence | SQLAlchemy + PostgreSQL (SQLite in tests) | PostgreSQL, DBeaver |
| GenAI | Anthropic SDK (claude-haiku-4-5) + prompt caching | GenAI-assisted |
| Dashboard | Streamlit | data presentation |
| Docs/tests | OpenAPI/Swagger, Postman, pytest | Swagger, Postman, test/validation |

---

## Phases

### Phase 0 — Foundation  *(~½ day)*
**Goal:** repo skeleton runs; conventions in place.
**Tasks:** scaffold (`app/`, `dashboard/`, `docs/`, `tests/`, `scripts/`, `data/samples/`); venv + `requirements.txt`; FastAPI app with `/health`; settings/config + `.env.example`; `docker-compose.yml` (api + db); pytest + first test; ruff + mypy + pre-commit; GitHub Actions CI; `README.md` stub; `.gitignore`; `git init`.
**Deliverable:** `uvicorn app.main:app` serves `/health`; `pytest` green; `docker compose up` brings up api + db.
**Acceptance:** health test passes locally and in CI.

### Phase 1 — Walking skeleton  *(~1 day)* — **critical de-risker**
**Goal:** one `ADT^A01` flows end-to-end to a *real* ISiK verdict.
**Tasks:** parse A01 (hl7apy); minimal map → `ISiKPatient` + `ISiKKontaktGesundheitseinrichtung` (Encounter); stand up the Dockerized **official FHIR validator** with `de.gematik.isik-basismodul` + `de.basisprofil.r4` preloaded, exposed to the API over HTTP (primary: thin wrapper service; fallback: per-request `validator_cli.jar`, or HAPI `$validate`); `POST /ingest` returns GO/NO-GO + raw OperationOutcome; one synthetic A01 fixture.
**Deliverable:** `POST /ingest` (A01) → conformance verdict sourced from the official validator.
**Acceptance:** returns ≥1 **real** ISiK validation result (pass *or* fail) from the validator — not hand-coded.

### Phase 2 — Mapping breadth & correctness  *(~2–3 days)*
**Goal:** all three ADT events → ISiK Patient/Encounter/Condition, standards-based + tested.
**Tasks:** add A04, A08; map `DG1` → `Condition` (`ISiKDiagnose`) with **ICD-10-GM** coding; implement mapping per HL7 *v2-to-FHIR* IG; write `docs/MAPPING.md` (field-level table + provenance + assumptions); FHIR via `fhir.resources`; unit tests per segment→element; `scripts/generate_sample_messages.py` producing **valid** and **intentionally-defective** synthetic messages (à la Heltig's `ready` / `needs_review` / `blocked` fixtures).
**Deliverable:** 3 ADT types mapped; `MAPPING.md`; test suite.
**Acceptance:** tests assert specific mappings (e.g. `PID-5 → Patient.name`, `DG1-3 → Condition.code`, ICD-10-GM system URL) and pass.

### Phase 3 — Conformance engine + readiness gate  *(~2 days)*
**Goal:** structured defects + deterministic gate + persistence.
**Tasks:** parse OperationOutcome → structured `Defect` (severity / location / rule id / message); gate logic — `error → BLOCKED (NO-GO)`, `warning → GO-WITH-FINDINGS`, clean → `READY` (mirrors Heltig's readiness classifier); SQLAlchemy models (`message`, `mapped_resource`, `validation_run`, `defect`, `gate_verdict`) + persistence; PostgreSQL (SQLite in tests); read-only investigation endpoints (list runs, get verdict + defects).
**Deliverable:** real ISiK verdicts with categorized defect reports, stored & queryable.
**Acceptance:** ingest a known-bad message → `BLOCKED` with the expected error defect persisted and retrievable via API.

### Phase 4 — GenAI defect explainer  *(~1 day)*
**Goal:** plain-language explanation + fix suggestion per defect; trust-preserving.
**Tasks:** Anthropic SDK (claude-haiku-4-5) with **prompt caching** of the system/ISiK context; explainer attaches `explanation` + `suggested_fix` to each defect; **guardrails** — LLM never alters the verdict; graceful deterministic fallback when no API key; record cost/cache notes. *(Use the `claude-api` skill when building this.)*
**Deliverable:** each defect carries an AI explanation + suggested fix.
**Acceptance:** explanation present and useful; verdict identical with/without LLM; works offline (degrades, not crashes).

### Phase 5 — Dashboard & API polish  *(~1–2 days)*
**Goal:** clickable end-to-end demo.
**Tasks:** Streamlit dashboard — select/upload a message → see parsed segments, mapped FHIR JSON, GO/NO-GO banner, defect table with AI explanations; OpenAPI metadata polish; Postman collection; sample walkthrough doc.
**Deliverable:** end-to-end demo via dashboard + Swagger.
**Acceptance:** a reviewer runs one synthetic message and sees verdict + explained defects in the UI.

### Phase 6 — Productionization & portfolio polish  *(~1–2 days)*
**Goal:** recruiter-ready.
**Tasks:** full `docker-compose.yml` (api · db · validator · dashboard); `README.md` with **Mermaid** architecture diagram, screenshots/GIF, quick start, and the **ISiK / ePA / EHDS** context + roadmap; CI green + coverage; `LICENSE`; `docs/demo-script.md`; `docs/intended-use.md` (non-diagnostic statement, à la Heltig).
**Deliverable:** polished public repo + 60–90s demo.
**Acceptance:** clean clone → `docker compose up` → run demo script → verdicts; README tells the story in 30s.

---

## Risks & mitigations

| Risk | Mitigation |
|---|---|
| Validator integration is fiddly (JVM, packages) | **Phase 1 walking skeleton** proves it first; fallbacks: per-request CLI, or HAPI `$validate` |
| ISiK / base-profile package version drift | Pin package versions; record the pinned versions |
| HL7 v2 parsing edge cases | Constrain to ADT A01/A04/A08, synthetic data only, document assumptions in MAPPING.md |
| Scope creep (ePA/MIO, more resources) | Strict in/out scope; ePA & EHDS are **roadmap-only** framing |
| LLM trust / hallucination | Deterministic gate; LLM explains only; offline fallback; never edits the verdict |
| Frontend time sink | Streamlit kept minimal; effort goes to mapping + conformance |

## Timeline

~**8–11 working days part-time (~2 weeks)**. Phase 1 is the critical gate — if the validator integration lands cleanly, the rest is steady execution. **Build in parallel with job applications**, not before them.

## Out-of-scope roadmap (README framing only)

Extend the same gate to **ePA MIOs** (KBV medication plan / vaccination record) and the **EHDS Patient Summary (EEHRxF)** — signals awareness of where the regulation is heading, at zero build cost now.
