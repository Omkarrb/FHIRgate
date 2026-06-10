"""Generate synthetic HL7 v2 ADT sample messages (valid + intentionally defective).

All data is synthetic. Run:  python scripts/generate_sample_messages.py
Writes .hl7 files into data/samples/.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "samples"
CR = "\r"


def segment(name: str, fields: dict[int, str]) -> str:
    """Build an HL7 segment, placing values at their 1-based field positions."""
    n = max(fields) if fields else 0
    return "|".join([name] + [fields.get(i, "") for i in range(1, n + 1)])


def msh(event: str, control_id: str) -> str:
    return (
        f"MSH|^~\\&|KIS|KH-MAGDEBURG|FHIRGATE|FHIRGATE|20260609101500||"
        f"ADT^{event}|{control_id}|P|2.5"
    )


def _pid() -> str:
    return segment(
        "PID",
        {
            1: "1",
            3: "10000001^^^KH-MAGDEBURG^MR",
            5: "Mustermann^Erika^^^Frau",
            7: "19850312",
            8: "F",
            11: "Teststrasse 1^^Magdeburg^^39104^DE",
        },
    )


def _dg1() -> str:
    return segment(
        "DG1",
        {1: "1", 3: "M17.0^Primaere Gonarthrose^I10", 4: "Primaere Gonarthrose", 6: "F"},
    )


def message(segments: list[str]) -> str:
    return CR.join(segments) + CR


SAMPLES: dict[str, str] = {
    # Fully mapped: Encounter has type + period + serviceType, plus a coded diagnosis.
    # Expected verdict: GO_WITH_FINDINGS (no errors; warnings from relaxed terminology).
    "adt_a01_ready.hl7": message(
        [
            msh("A01", "MSG-READY"),
            segment("EVN", {1: "A01", 2: "20260609101500"}),
            _pid(),
            segment(
                "PV1",
                {1: "1", 2: "I", 3: "STA1^101^1^KH-MAGDEBURG", 10: "0100",
                 19: "V00001^^^KH-MAGDEBURG", 44: "20260609101500"},
            ),
            _dg1(),
        ]
    ),
    # Intentionally defective: in-progress Encounter with NO admit time (PV1-44 missing).
    # Expected verdict: BLOCKED (ISiK-enc-5 / Encounter.period required).
    "adt_a01_blocked.hl7": message(
        [
            msh("A01", "MSG-BLOCKED"),
            segment("EVN", {1: "A01", 2: "20260609101500"}),
            _pid(),
            segment("PV1", {1: "1", 2: "I", 3: "STA1^101^1^KH-MAGDEBURG",
                            19: "V00002^^^KH-MAGDEBURG"}),
        ]
    ),
    # Update event carrying a diagnosis. Expected verdict: GO_WITH_FINDINGS.
    "adt_a08_update.hl7": message(
        [
            msh("A08", "MSG-A08"),
            segment("EVN", {1: "A08", 2: "20260609120000"}),
            _pid(),
            segment(
                "PV1",
                {1: "1", 2: "I", 3: "STA1^101^1^KH-MAGDEBURG", 10: "0100",
                 19: "V00001^^^KH-MAGDEBURG", 44: "20260609101500"},
            ),
            _dg1(),
        ]
    ),
}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in SAMPLES.items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"wrote {OUT / name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
