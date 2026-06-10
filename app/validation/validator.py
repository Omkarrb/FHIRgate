"""Run the official HL7 FHIR validator and parse its OperationOutcome.

Two transports, identical result:
  • **Docker** (default, local dev): ``docker run`` the validator image per request.
  • **HTTP** (compose): POST the bundle to the validator service (pass ``validator_url``).

Conformance always comes from gematik's published ISiK rules via the official
validator — FHIRgate never hand-rolls conformance logic.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

DOCKER_IMAGE = "fhirgate-validator"
FHIR_CACHE_VOLUME = "fhirgate_fhircache"


@dataclass
class ValidationIssue:
    severity: str            # fatal | error | warning | information
    code: str | None
    message: str | None
    location: str | None


@dataclass
class ValidationResult:
    ok: bool                       # did the validator run and produce output?
    issues: list[ValidationIssue]
    raw: dict | None               # raw OperationOutcome
    error: str | None = None       # infrastructure error (docker/service failed)


def docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    return subprocess.run(["docker", "info"], capture_output=True).returncode == 0


def image_exists() -> bool:
    return (
        subprocess.run(["docker", "image", "inspect", DOCKER_IMAGE], capture_output=True).returncode
        == 0
    )


def _parse_outcome(outcome: dict) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for issue in outcome.get("issue", []):
        details = issue.get("details") or {}
        message = details.get("text") or issue.get("diagnostics")
        location = None
        if issue.get("expression"):
            location = ", ".join(issue["expression"])
        elif issue.get("location"):
            location = ", ".join(issue["location"])
        issues.append(
            ValidationIssue(
                severity=issue.get("severity", "information"),
                code=issue.get("code"),
                message=message,
                location=location,
            )
        )
    return issues


def validate_bundle(
    bundle: dict,
    *,
    fhir_version: str = "4.0.1",
    igs: list[str] | None = None,
    tx: str = "n/a",
    timeout: int = 600,
    validator_url: str | None = None,
) -> ValidationResult:
    """Validate a FHIR Bundle (and its profiled entries) with the official validator."""
    igs = igs or []
    if validator_url:
        return _validate_http(validator_url, bundle, fhir_version, igs, tx, timeout)
    return _validate_docker(bundle, fhir_version, igs, tx, timeout)


def _validate_http(
    url: str, bundle: dict, fhir_version: str, igs: list[str], tx: str, timeout: int
) -> ValidationResult:
    import httpx

    body = {"bundle": bundle, "igs": igs, "version": fhir_version, "tx": tx}
    try:
        resp = httpx.post(url, json=body, timeout=timeout)
    except httpx.HTTPError as exc:
        return ValidationResult(False, [], None, error=f"validator service unreachable: {exc}")
    if resp.status_code != 200:
        return ValidationResult(
            False, [], None, error=f"validator service error {resp.status_code}: {resp.text[:500]}"
        )
    outcome = resp.json()
    return ValidationResult(True, _parse_outcome(outcome), outcome)


def _validate_docker(
    bundle: dict, fhir_version: str, igs: list[str], tx: str, timeout: int
) -> ValidationResult:
    with tempfile.TemporaryDirectory() as tmp:
        out_path = Path(tmp) / "oo.json"
        (Path(tmp) / "bundle.json").write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
        cmd = [
            "docker", "run", "--rm",
            "-v", f"{tmp}:/work",
            "-v", f"{FHIR_CACHE_VOLUME}:/root/.fhir",
            DOCKER_IMAGE,
            "/work/bundle.json",
            "-version", fhir_version,
            "-tx", tx,
            "-output", "/work/oo.json",
        ]
        for ig in igs:
            cmd += ["-ig", ig]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return ValidationResult(False, [], None, error="validator timed out")
        except FileNotFoundError:
            return ValidationResult(False, [], None, error="docker executable not found")
        if not out_path.exists():
            tail = (proc.stderr or proc.stdout or "")[-1000:]
            return ValidationResult(
                False, [], None,
                error=f"validator produced no output (exit {proc.returncode}). tail:\n{tail}",
            )
        outcome = json.loads(out_path.read_text(encoding="utf-8"))
        return ValidationResult(True, _parse_outcome(outcome), outcome)
