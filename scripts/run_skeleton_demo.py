"""Phase 1 walking-skeleton demo.

Parse a sample ADT^A01, map it to ISiK FHIR, validate with the official validator,
and print the readiness verdict. Run:  python scripts/run_skeleton_demo.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.pipeline import run_pipeline  # noqa: E402
from app.validation.validator import DOCKER_IMAGE, docker_available, image_exists  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "samples" / "adt_a01_example.hl7"


def main() -> int:
    if not docker_available():
        print("Docker is not available — start Docker Desktop and retry.")
        return 2
    if not image_exists():
        print(f"Validator image '{DOCKER_IMAGE}' is missing. Build it with:")
        print(f"  docker build -t {DOCKER_IMAGE} ./validator")
        return 2

    print(f"Ingesting {SAMPLE.name} ...\n")
    out = run_pipeline(SAMPLE.read_text(encoding="utf-8"))

    if not out.get("validation_ok"):
        print("Validator error:\n", out.get("error"))
        return 1

    print(f"Trigger event : ADT^{out['trigger_event']}")
    print(f"Gate verdict  : {out['verdict']}")
    print(f"Issue counts  : {out['counts']}\n")
    print("Issues (first 20):")
    for issue in out["issues"][:20]:
        print(f"  [{issue['severity']:<11}] {issue.get('location') or '-'}")
        if issue.get("message"):
            print(f"               {issue['message']}")

    artifacts = ROOT / "artifacts"
    artifacts.mkdir(exist_ok=True)
    (artifacts / "skeleton_result.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nFull result -> {artifacts / 'skeleton_result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
