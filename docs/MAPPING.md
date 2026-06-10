# HL7 v2 ADT → ISiK FHIR — Mapping

**Scope:** ADT `A01`/`A04`/`A08` → ISiK-profiled FHIR R4 (`Patient`, `Encounter`, `Condition`).
Validated against **`de.gematik.isik-basismodul#4.0.3`**. The mapping follows the spirit of the
official HL7 *v2-to-FHIR* Implementation Guide; per-field decisions are documented below.

> **Terminology note.** Validation runs with `-tx n/a` (no terminology server) because SNOMED CT
> and other large code systems are licence-gated in Germany. Coded elements therefore surface as
> **non-blocking warnings** (“unable to validate code”) rather than errors — by design.

## Patient → `ISiKPatient`
| HL7 v2 | FHIR element | Notes |
|---|---|---|
| PID-3.1 | `Patient.identifier[].value` | identifier `type = MR` (v2-0203) |
| PID-5.1 | `Patient.name.family` | `use = official` |
| PID-5.2 | `Patient.name.given` | |
| PID-7 | `Patient.birthDate` | `YYYYMMDD` → `YYYY-MM-DD` |
| PID-8 | `Patient.gender` | M/F/O/U → male/female/other/unknown |

## Encounter → `ISiKKontaktGesundheitseinrichtung`
| HL7 v2 | FHIR element | Notes |
|---|---|---|
| MSH-9.2 (trigger) | `Encounter.status` | A01/A04/A08 → `in-progress` (demo default) |
| PV1-2 | `Encounter.class` | I→IMP, O→AMB, E→EMER (v3-ActCode) |
| *(fixed)* | `Encounter.type[]` Kontaktebene | `abteilungskontakt` — **required ISiK slice**, pattern-discriminated (`http://fhir.de/CodeSystem/Kontaktebene`) |
| PV1-10 | `Encounter.serviceType` | Fachabteilungsschlüssel |
| PV1-19.1 | `Encounter.identifier[].value` | identifier `type = VN` (visit number) |
| PV1-44 | `Encounter.period.start` | **required for in-progress** (invariant `ISiK-enc-5`) |
| *(patient)* | `Encounter.subject` | reference to the mapped Patient |

## Condition (one per `DG1`) → `ISiKDiagnose`
| HL7 v2 | FHIR element | Notes |
|---|---|---|
| DG1-3.1 | `Condition.code.coding.code` | system = **ICD-10-GM** (`http://fhir.de/CodeSystem/bfarm/icd-10-gm`) |
| DG1-3.2 / DG1-4 | `Condition.code.coding.display` | |
| *(fixed)* | `Condition.code.coding.version` | ICD-10-GM edition (e.g. `2026`) — required by `ISiKICD10GMCoding` |
| DG1-5 / fallback | `Condition.recordedDate` | required by ISiKDiagnose (falls back to the admit date) |
| *(fixed)* | `Condition.clinicalStatus` | `active` |
| *(patient)* | `Condition.subject` | |
| *(encounter)* | `Condition.encounter` | |

## Outcome tiers (what the gate returns)
- **BLOCKED** — one or more ISiK *errors* (e.g. in-progress Encounter without `period.start`).
- **GO_WITH_FINDINGS** — no errors, but warnings (relaxed terminology, narrative best-practice).
- **READY** — no findings at all (rare while terminology is relaxed).

## Known limitations (demonstrator)
- `Encounter.type` Kontaktebene fixed to `abteilungskontakt` (the pattern-discriminated slice value gematik's examples use); a real mapping would derive the level from PV1.
- `Encounter.status` fixed to `in-progress`; discharge (A03) and transfer (A02) events are out of scope.
- ICD-10-GM codes are not value-set-validated (terminology relaxed; BfArM code system is licence-gated).
- One Encounter per message; patient-merge (A40) and other triggers are out of scope.
