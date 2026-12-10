# RDC 1.0.3 — P1-1 UI execution status reporting

**Build:** Render Delivery Check 1.0.3  
**Scope:** P1-1 only — finding INFORMATION display/filter verification and per-check execution status visibility.  
**Baseline:** `render_delivery_check_1.0.2_runtime_state_fix.zip`

## Summary

The 1.0.2 panel already compared findings against the canonical `INFORMATION` severity. That behavior is retained and moved behind a directly unit-testable `finding_is_visible()` helper. The filter label now says “Information” rather than “Info”.

The major P1-1 gap was that the UI dropped `CheckExecution.status` when it converted the report into runtime rows. This made `SKIPPED`, `UNVERIFIABLE`, and `EXECUTION_ERROR` outcomes invisible or indistinguishable from a clean report.

## Changes

- Added immutable `RuntimeExecution` rows to the Python-only runtime state.
- Preserved `PASSED`, `WITH_FINDINGS`, `SKIPPED`, `UNVERIFIABLE`, and `EXECUTION_ERROR` for every requested check.
- Preserved separate counters for `executed`, `passed`, `with_findings`, `skipped`, `unverifiable`, and `execution_errors`.
- Kept finding severity counters (`errors`, `warnings`, `information`) separate from execution status counters.
- Added an execution-status summary and per-check non-passed status list to the UI.
- Displayed execution-error details after redacting common Windows drive, UNC, and POSIX absolute path forms.
- Prevented an empty findings list from being described as a clean report when skipped, unverifiable, or execution-error checks occurred.
- Added regression tests for all five execution statuses, INFORMATION filtering, error-path redaction, counter reset, and panel rendering.
- Added a Blender visual smoke-test script that populates a synthetic report in Python runtime memory for manual inspection in the RDC sidebar.

## Validation performed

- 25 standard-library unit tests: PASS.
- Blender 5.2.3 LTS user visual verification: PASS (synthetic UI report).
- Python compilation for all packaged `.py` files: PASS.
- Blender extension manifest TOML parsing: PASS.
- ZIP CRC/integrity check: PASS.

## Not yet verified

- The user ran the synthetic UI smoke test in Blender 5.2.3 LTS and supplied two screenshots.
- All five execution statuses and the separate severity counters were visible as intended.
- The Information filter was verified in both disabled and enabled states; the INFORMATION finding disappeared and reappeared while the WARNING finding remained visible.
- The smoke test reported the expected counters and successful path redaction for the synthetic execution error.
- Blender 4.5 LTS and 5.3 runtime compatibility remains unverified.
- P1-2 through P1-7 remain open.

## Release position

This is a corrective development build for P1-1, not a final RDC 1.0 release.
