"""FHIRgate dashboard — drive the API and inspect the ISiK readiness verdict.

Run:  streamlit run dashboard/streamlit_app.py   (the API must be running separately)
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "data" / "samples"

st.set_page_config(page_title="FHIRgate", page_icon="⚕️", layout="wide")
st.title("⚕️ FHIRgate")
st.caption("HL7 v2 ADT → ISiK FHIR conformance readiness gate · non-diagnostic demonstrator")

with st.sidebar:
    st.header("Settings")
    default_base = os.environ.get("API_BASE_URL", "http://localhost:8000")
    base_url = st.text_input("API base URL", value=default_base).rstrip("/")
    st.markdown("Start the API with `uvicorn app.main:app --reload`.")

samples = sorted(p.name for p in SAMPLES.glob("*.hl7")) if SAMPLES.exists() else []
choice = st.selectbox("Sample message", ["(paste your own)", *samples])
default_text = "" if choice == "(paste your own)" else (SAMPLES / choice).read_text(encoding="utf-8")
message = st.text_area("HL7 v2 ADT message", value=default_text, height=200)

_VERDICTS = {
    "READY": (st.success, "✅ READY — GO"),
    "GO_WITH_FINDINGS": (st.warning, "🟡 GO — with advisory findings"),
    "BLOCKED": (st.error, "⛔ BLOCKED — NO-GO"),
}


def _ingest(text: str) -> dict | None:
    try:
        resp = httpx.post(
            f"{base_url}/api/v1/ingest",
            content=text.encode("utf-8"),
            headers={"content-type": "text/plain"},
            timeout=120,
        )
    except httpx.HTTPError as exc:
        st.error(f"Could not reach the API at {base_url}: {exc}")
        return None
    if resp.status_code == 200:
        return resp.json()
    detail = resp.json().get("detail") if "application/json" in resp.headers.get("content-type", "") else resp.text
    st.error(f"API returned {resp.status_code}: {detail}")
    return None


if st.button("Ingest & validate", type="primary", disabled=not message.strip()):
    result = _ingest(message)
    if result is not None:
        st.session_state["result"] = result
        st.session_state.pop("explained", None)

result = st.session_state.get("result")
if result:
    render, label = _VERDICTS.get(result["verdict"], (st.info, result["verdict"]))
    render(f"**{label}**  ·  run #{result.get('run_id')}  ·  ADT^{result['trigger_event']}")

    counts = result["counts"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Errors (blocking)", counts["blocking"])
    c2.metric("Warnings", counts["warnings"])
    c3.metric("Info", counts["information"])

    defects_tab, fhir_tab, raw_tab = st.tabs(["Defects", "Mapped FHIR", "Raw message"])

    with defects_tab:
        if st.button("Explain defects with AI"):
            run_id = result.get("run_id")
            try:
                er = httpx.post(f"{base_url}/api/v1/runs/{run_id}/explain", timeout=120)
                if er.status_code == 200:
                    st.session_state["explained"] = (run_id, er.json()["defects"])
                else:
                    st.error(f"Explain failed: {er.status_code}")
            except httpx.HTTPError as exc:
                st.error(f"Explain request failed: {exc}")

        explained = st.session_state.get("explained")
        if explained and explained[0] == result.get("run_id"):
            rows = explained[1]
        else:
            rows = [
                {
                    "severity": i["severity"],
                    "location": i.get("location"),
                    "message": i.get("message"),
                    "explanation": "",
                    "suggested_fix": "",
                }
                for i in result["issues"]
            ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with fhir_tab:
        st.json(result["bundle"])

    with raw_tab:
        st.code(message or "(empty)", language="text")
