# P1-5 Fix Report — Strict Core Validation

**Product:** Render Delivery Check 1.0.7  
**Status:** Draft build; automated tests pass, Blender runtime smoke test pending  
**Scope:** Core contracts and validation only. No new diagnostic checks added.

## Changes

### DiagnosticFinding
- Canonical `check_id` validation.
- Strict `Severity`, `Confidence`, and boolean validation.
- Required non-empty title/message keys; optional string fields validated.
- `message_args`, `source_context`, and `evidence` must be mappings.
- Nested mappings are frozen recursively; keys must be non-empty strings.
- NaN, Infinity and non-JSON-compatible values are rejected.

### CheckOutcome and CheckExecution
- Status must be an `ExecutionStatus` enum.
- Findings must contain only `DiagnosticFinding` instances.
- Execution findings must belong to the matching check ID.
- Enforced valid combinations for PASSED, WITH_FINDINGS, SKIPPED, UNVERIFIABLE and EXECUTION_ERROR.
- `execution_error` must be a non-empty string and is allowed only for EXECUTION_ERROR.

### AuditScope and check IDs
- Scope kind must be `ScopeKind`; module must be `ModuleName` or None as appropriate.
- Requested check IDs must be unique and canonical.
- Check IDs must match `RDC-(PROJ|OUT|SCENE|COMP|EXT|ENV)-NNN`.
- Tombstoned IDs remain rejected.

### AuditReport and contexts
- `AuditReport.timestamp` and `AuditContext.started_at` must be timezone-aware datetimes.
- Report identifiers and version strings are validated.
- Checks must be `CheckExecution` items and match the requested scope exactly.
- Summary counters must have the exact expected keys and non-negative integer values (booleans are not accepted as integers).
- An explicitly supplied summary must match actual execution results. It is no longer silently replaced.
- Computed summary is exposed as an immutable mapping.
- `CheckContext` and `ProfilePolicyContext` validate required values; policy tables are validated and frozen.

### Runner boundary
- Runner rejects non-`AuditScope`, `AuditContext`, or `ProfilePolicyContext` inputs before execution.
- Registry entries must be callable in addition to carrying the required check ID and read-only marker.
- Invalid check return values are converted into `EXECUTION_ERROR` through the existing runner boundary.

## Compatibility note
`ResourceReference.module` records source provenance (`scene` or `compositor`), not the diagnostic module derived from a check ID. It is deliberately validated against those provenance values, rather than `ModuleName`.

## Validation
- Standard-library unit tests: **148 passed**.
- Python compilation: all package, test and smoke-test files compile.
- Blender smoke test: supplied; not yet run against an installed Blender runtime for 1.0.7.
- No change to the read-only policy or inspection behavior is intended.

## Remaining boundary
These checks validate application-level data contracts. They do not constitute a security sandbox or replace Blender runtime read-only integrity tests, API whitelist checks, AST policy checks, or Blender-version compatibility testing.
