"""Deterministic readiness gate.

Minimal in Phase 1; expanded (rule ids, per-resource breakdown, persistence) in
Phase 3. The gate is intentionally simple and deterministic — it only counts the
severities the official validator reports and maps them to a GO/NO-GO verdict.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.validation.validator import ValidationIssue

BLOCKING_SEVERITIES = {"fatal", "error"}

READY = "READY"
GO_WITH_FINDINGS = "GO_WITH_FINDINGS"
BLOCKED = "BLOCKED"


@dataclass
class GateVerdict:
    verdict: str       # READY | GO_WITH_FINDINGS | BLOCKED
    blocking: int
    warnings: int
    information: int

    @property
    def is_go(self) -> bool:
        return self.verdict != BLOCKED


def evaluate(issues: Iterable[ValidationIssue]) -> GateVerdict:
    issues = list(issues)
    blocking = sum(1 for i in issues if i.severity in BLOCKING_SEVERITIES)
    warnings = sum(1 for i in issues if i.severity == "warning")
    information = sum(1 for i in issues if i.severity == "information")
    if blocking:
        verdict = BLOCKED
    elif warnings:
        verdict = GO_WITH_FINDINGS
    else:
        verdict = READY
    return GateVerdict(verdict, blocking, warnings, information)
