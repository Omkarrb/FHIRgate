"""Plain-language explanations for ISiK validation defects, via Claude.

Trust boundary: the LLM **only** explains defects — it never changes the gate
verdict or a defect's severity. Without an API key (or the anthropic SDK) it
degrades to a deterministic fallback, so the pipeline always runs.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from app.config.settings import get_settings

_SYSTEM = (
    "You are a healthcare interoperability assistant helping a hospital integration engineer "
    "fix FHIR conformance defects reported by the official HL7 validator against the German "
    "ISiK (gematik) profiles. For each defect, explain in 1-2 plain sentences what it means and "
    "why ISiK requires it, then give one concrete, actionable fix. Use correct FHIR/ISiK "
    "terminology, do not invent rules, and never restate or change the severity — only explain "
    "and suggest a fix."
)


@dataclass
class Explanation:
    explanation: str
    suggested_fix: str


def _api_key() -> str | None:
    return get_settings().anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")


def _fallback(defect: dict) -> Explanation:
    location = defect.get("location") or "the resource"
    message = (defect.get("message") or "").strip()
    return Explanation(
        explanation=f"ISiK reported a {defect.get('severity', 'finding')} at {location}: {message}",
        suggested_fix=(
            "Adjust the v2→FHIR mapping so this element satisfies the ISiK constraint above. "
            "(Set ANTHROPIC_API_KEY to enable AI-written explanations.)"
        ),
    )


def _extract_json_array(text: str) -> str:
    start, end = text.find("["), text.rfind("]")
    return text[start : end + 1] if start != -1 and end > start else text


def explain_defects(defects: list[dict]) -> list[Explanation]:
    """Return one Explanation per defect. Falls back deterministically without a key."""
    if not defects:
        return []
    key = _api_key()
    if not key:
        return [_fallback(d) for d in defects]
    try:
        import anthropic
    except ImportError:
        return [_fallback(d) for d in defects]

    settings = get_settings()
    payload = [
        {
            "index": i,
            "severity": d.get("severity"),
            "code": d.get("code"),
            "location": d.get("location"),
            "message": d.get("message"),
        }
        for i, d in enumerate(defects)
    ]
    user = (
        "Explain each of these ISiK validation defects. Return ONLY a JSON array with one object "
        'per defect, each with keys "index" (int), "explanation" (string), "suggested_fix" '
        "(string). Keep each field to 1-2 sentences.\n\n" + json.dumps(payload, ensure_ascii=False)
    )
    try:
        response = anthropic.Anthropic(api_key=key).messages.create(
            model=settings.anthropic_model,
            max_tokens=2048,
            # Stable instructions first so the prefix caches; defects vary per request.
            system=[{"type": "text", "text": _SYSTEM, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(b.text for b in response.content if b.type == "text")
        items = json.loads(_extract_json_array(text))
        by_index = {int(it["index"]): it for it in items}
    except Exception:
        # Any SDK/API/parse failure degrades to the deterministic fallback.
        return [_fallback(d) for d in defects]

    result: list[Explanation] = []
    for i, defect in enumerate(defects):
        item = by_index.get(i)
        if item and item.get("explanation"):
            result.append(Explanation(item.get("explanation", ""), item.get("suggested_fix", "")))
        else:
            result.append(_fallback(defect))
    return result
