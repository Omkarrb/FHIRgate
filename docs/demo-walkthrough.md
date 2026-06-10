# FHIRgate — Demo Walkthrough

A 5-minute path from a raw HL7 v2 message to an explained ISiK readiness verdict.
Everything uses **synthetic** data.

## 0. Prerequisites
- Python 3.12+ and Docker (for the official FHIR validator).
- Build the validator image once: `docker build -t fhirgate-validator ./validator`

## 1. Install & run the API
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload      # http://localhost:8000/docs
```

## 2. Generate synthetic samples
```bash
python scripts/generate_sample_messages.py   # writes data/samples/*.hl7
```

## 3. Ingest a message → readiness verdict
```bash
curl -s -X POST http://localhost:8000/api/v1/ingest \
  -H "Content-Type: text/plain" \
  --data-binary @data/samples/adt_a01_blocked.hl7 | jq
```
Expect **`"verdict": "BLOCKED"`** with ISiK errors (e.g. the `ISiK-enc-5` start-time invariant).
Try `adt_a01_ready.hl7` to see **`GO_WITH_FINDINGS`** instead.

> The verdict comes from the official validator running the gematik
> `de.gematik.isik-basismodul#4.0.3` package — it is gematik's rules, not ours.

## 4. Inspect persisted runs
```bash
curl -s http://localhost:8000/api/v1/runs | jq
curl -s http://localhost:8000/api/v1/runs/1 | jq      # bundle + defects
```

## 5. Explain the defects (AI, optional)
```bash
export ANTHROPIC_API_KEY=sk-ant-...                   # without a key → deterministic fallback
curl -s -X POST http://localhost:8000/api/v1/runs/1/explain | jq
```
Each defect gains a plain-language `explanation` + `suggested_fix`. The LLM **never** changes the verdict.

## 6. Dashboard (optional)
```bash
pip install -r requirements-dashboard.txt
streamlit run dashboard/streamlit_app.py              # pick a sample, see the verdict + explained defects
```

## Also
- Postman collection: `docs/FHIRgate.postman_collection.json`
- Field-level mapping: `docs/MAPPING.md`
