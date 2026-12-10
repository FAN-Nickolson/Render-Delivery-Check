# RDC 1.0.6 — P1-4 path resolution semantics

**Build:** Render Delivery Check 1.0.6  
**Scope:** P1-4 only — distinguish confirmed missing paths from unresolved paths, explicit metadata-access denial, and other filesystem inspection failures.  
**Baseline:** `render_delivery_check_1.0.5_P1_3_testfix.zip`

## Summary

Previous checks relied on `FilesystemInspector.exists()` and `PathResolver.resolve()` returning booleans or optional strings. That interface collapsed materially different states: a missing file, an access-denied path, an I/O error, an invalid path, and a relative path with no known base could be treated alike or leave no useful evidence.

RDC 1.0.6 adds typed outcomes for path resolution and filesystem metadata inspection. Project, Render Output, and External Dependencies checks now consume those detailed outcomes. Only confirmed not-found results become missing-resource findings. Explicit permission-denial and other inspection failures are `UNVERIFIABLE` and are not reported as confirmed missing.

## New contracts

### Path resolution

`PathResolver.resolve_detailed()` returns a `PathResolution` with one of these states:

- `RESOLVED` — a concrete native path is available;
- `EMPTY` — the input path is empty;
- `UNRESOLVED_BASE` — a Blender-relative path has no saved-project base, or a plain relative path has no defined base;
- `INVALID` — the path value or normalization is invalid;
- `UNSUPPORTED_STYLE` — the input uses an absolute-path syntax that is not native to the current operating system.

The legacy `resolve()` convenience method remains, returning a string only for `RESOLVED`. Checks use the detailed contract and do not infer a base from process CWD.

### Filesystem inspection

`FilesystemInspector.inspect_path()` uses one read-only `os.stat()` observation and returns `FilesystemObservation`:

- `PRESENT` with `object_type` (`file`, `directory`, or `other`);
- `MISSING` only for explicit not-found results (`FileNotFoundError` / `ENOENT`);
- `ACCESS_DENIED` only for explicit permission failures (`PermissionError`, `EACCES`, or `EPERM`);
- `UNVERIFIABLE` for other OS errors or invalid metadata queries.
- On Windows, ambiguous network/share/device errors (including `ERROR_BAD_NETPATH`, `ERROR_NETWORK_UNREACHABLE`, and related native codes) are `UNVERIFIABLE`, even when Python exposes them through a `FileNotFoundError` subclass. The native `winerror` value is preserved as `error_code`. Only Windows `ERROR_FILE_NOT_FOUND` (`winerror=2`) is treated as confirmed `MISSING`; explicit network access-denied (`winerror=5` or `65`) is `ACCESS_DENIED`.

The implementation does not use `os.access()` as a writability guarantee, create probe files, create directories, or write to the project. Metadata permission denial does not imply that write permission is unavailable or available.

## Check behavior changes

- `RDC-PROJ-003`: a confirmed missing `.blend` path is `ERROR`; access denial or an otherwise uninspectable path is `UNVERIFIABLE`; a directory or other non-file target at the saved project path is a confirmed type mismatch (`ERROR`).
- `RDC-OUT-003`: a confirmed missing output directory is `ERROR`; explicit access denial or another metadata error is `UNVERIFIABLE`; an existing non-directory parent is a type mismatch (`ERROR`); unresolved path bases are `UNVERIFIABLE` with the resolution reason recorded.
- `RDC-EXT-001`, `RDC-EXT-005`, and `RDC-EXT-010`: a confirmed missing file is `ERROR`; access denial, generic metadata errors, invalid paths, and unresolved bases are `UNVERIFIABLE`; a path resolving to a directory or other non-file object is a type mismatch (`ERROR`). Deduplication by normalized resolved path remains in place.

The `FilesystemInspector` and `PathResolver` protocols now require the detailed methods. The checks intentionally do not fall back to bool-only `exists()` or Optional-string `resolve()` adapters, because those legacy shapes cannot preserve the distinctions this increment establishes.

## Validation performed

- 85 standard-library unit tests: PASS.
- New P1-4 tests cover resolved/empty/unresolved/invalid path states, explicit file-not-found, explicit permission denial, generic I/O errors, ambiguous Windows network-path failures, native Windows access-denied/not-found codes, wrong filesystem object types, and the corresponding Project, Render Output, and External Dependencies outcomes.
- Existing P0, P1-1, P1-2, and P1-3 regression tests continue to pass after their test doubles were updated to the strict detailed inspection contracts.
- Python compilation, manifest parsing, registry-ID validation, English message-key validation, and ZIP integrity are included in `VALIDATION_REPORT_1.0.6.json`.
- Added `tools/blender_p1_4_path_semantics_smoke_test.py` with 15 in-Blender smoke cases, including the Windows network-path classification path using a scoped `os.stat()` mock.

## Not yet verified

- The 1.0.6 P1-4 smoke test has not yet been run by the user in Blender 5.2.3.
- Permission-denial, generic I/O, and Windows network-path behavior are verified with deterministic mocked `os.stat()` errors in unit/smoke tests; an actual Windows ACL-denied folder or disconnected network share was not created, disconnected, or modified as part of this read-only project.
- Blender 4.5 LTS and 5.3 runtime compatibility are not established by this increment.
- This increment does not claim write-access validation. No write probes are performed, and metadata access is not treated as proof of write access.

## Release position

This is a corrective development build for P1-4, not a final RDC 1.0 release.
