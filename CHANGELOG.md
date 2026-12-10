# Changelog

## 1.0.7 — P1-5 Core Validation

- Enforced canonical check IDs (`RDC-<MODULE>-NNN`) and continued to reject retired/tombstoned IDs.
- Added strict enum, string, boolean, optional-field, and JSON-compatible mapping validation to `DiagnosticFinding`.
- Enforced state invariants and status enum validation in `CheckOutcome` and `CheckExecution`.
- Added strict `AuditScope` kind/module/check-ID validation.
- Required timezone-aware timestamps in `AuditContext` and `AuditReport`.
- Added strict report metadata, execution list, and summary validation. A caller-supplied summary must match the actual checks; it is no longer silently replaced.
- Made computed report summaries immutable.
- Validated and froze `ProfilePolicyContext` policy tables; required valid check IDs and correct rule value types.
- Added runner boundary validation for scope/context types and callable registry entries.
- Added 60 regression tests covering Core model and runner contracts.

## 1.0.6 — P1-4 Path Resolution Semantics

- Added explicit path-resolution outcomes: RESOLVED, EMPTY, UNRESOLVED_BASE, INVALID, and UNSUPPORTED_STYLE.
- Added filesystem observations that distinguish PRESENT, MISSING, ACCESS_DENIED, and UNVERIFIABLE.
- Updated Project, Render Output, and External Dependencies checks to avoid reporting inaccessible or otherwise uninspectable paths as confirmed missing.
- Classified ambiguous Windows network-share/device failures as UNVERIFIABLE, even when surfaced through FileNotFoundError; retained native WinError codes in filesystem observations.
- Added explicit findings when a referenced file path resolves to a directory or other non-file object, and when an output parent exists but is not a directory.
- Preserved read-only inspection: metadata is queried using `os.stat`; no write probes, temporary files, or directory creation are used.


## 1.0.1 — P0 corrective build

### Fixed
- Moved all RDC UI configuration and report state from `Scene` to the session-level `WindowManager`, so an audit no longer writes its UI state into the `.blend` scene data.
- Removed the `UNDO` option from the read-only audit operator.
- Changed `PropertyGroup` declarations to Blender's annotated property syntax.
- Aligned all module-scope enum identifiers with the canonical `ModuleName` values.
- Corrected compositor activation detection: Blender 4.5 uses `scene.use_nodes` together with `scene.render.use_compositing`; Blender 5.x uses `scene.compositing_node_group` and `scene.render.use_compositing`.
- Recognized Blender 5.x `NodeGroupOutput` with a Color input as the compositor output, while retaining Blender 4.5 `CompositorNodeComposite` detection.
- Corrected Blender-relative `//` path classification and resolution. Relative paths are not resolved when the project root is unavailable.
- Corrected the Info filter to use the canonical `INFORMATION` severity value.
- Corrected the README license link.

### Verification
- Added 14 standard-library regression tests for the P0 fixes.
- Added `tools/blender_p0_smoke_test.py` for read-only verification inside an installed Blender session.
- Python compile check and Blender Extension Manifest parsing are included in the build verification.
- Real Blender install/runtime verification remains required for Blender 4.5 LTS, 5.2 LTS, and 5.3.


## 1.0.2 — Runtime-only UI state follow-up

### Fixed
- Removed `WindowManager.rdc_props` PointerProperty after Blender 5.2.3 user testing showed that merely reading it changed `bpy.data.is_dirty` on a clean project.
- Removed the UI `PropertyGroup` classes. Profile, scope and filter controls now use scalar RNA properties with custom `get`/`set` callbacks backed by Python runtime memory.
- Moved audit counters and finding rows into a Python runtime-state model.
- Updated the Blender smoke test to capture dirty state before reading any RDC controls and immediately after property reads, then after each audit scope.

### Verification
- 17 standard-library regression tests pass in the build environment.
- Blender runtime verification of the 1.0.2 callback-backed properties is still required.


## 1.0.3 — P1-1 execution status and information UI

### Fixed
- Preserve and display per-check execution statuses in the runtime report model.
- Display execution counters separately from finding severity counters.
- Show SKIPPED, UNVERIFIABLE, and EXECUTION_ERROR checks in the panel instead of making them appear as an empty or clean report.
- Surface sanitized execution-error details while redacting common local absolute path forms.
- Keep the canonical INFORMATION severity in a directly unit-testable filter helper and label the UI filter as “Information”.

### Scope
- This build is limited to P1-1. It does not add diagnostic checks or implement external resource indexing.
- P1-2 through P1-7 remain open.

## 1.0.4 — P1-2 scene-scoped image dependency inventory

### Fixed
- Changed `RDC-EXT-001` image discovery from a global `bpy.data.images` scan to supported direct references in the active scene.
- Inventory now includes direct image references from materials assigned to active-scene objects, the active scene World node tree, and the compositor tree when compositing is enabled.
- Excluded image datablocks that are orphaned or used only by other scenes from the active-scene missing-image check.
- Excluded objects explicitly disabled for rendering from material image inventory.
- Kept packed images out of missing external-file findings; packed-resource reporting remains a separate check.
- Kept sequence, movie and tiled image sources out of `RDC-EXT-001`; dedicated resource coverage remains a separate follow-up.
- Added aggregated source references to resource records, including explicit `compositor` provenance for compositor image nodes.
- Deduplicated missing-image findings by normalized resolved path, preserving all known image datablock names and source references in evidence.

### Scope boundaries
- This is a bounded direct-reference inventory. It does not traverse nested node groups, Geometry Nodes, linked asset graphs, or node connectivity. Deep graph traversal remains deferred to `RDC-EXT-012`.
- Plain unresolved relative paths remain outside this check and are handled by the separate path-verification work.

### Verification
- 35 standard-library regression tests pass.
- Added Blender-runtime synthetic-fixture smoke test; the fixture uses plain Python objects and does not create or modify Blender datablocks.
- Python compilation, manifest parsing and ZIP integrity are included in the validation report.
- Real Blender 5.2.3 runtime verification of the P1-2 smoke test remains required.
- Recorded the pre-existing `RDC-EXT-002` code/catalog mapping discrepancy for the dedicated ID/catalog alignment pass; it is not silently changed in this image-inventory build.


## 1.0.5 — P1-3 movie, image-sequence and UDIM resources

### Added
- Added `RDC-EXT-005` MovieClip availability for active-scene `Scene.active_clip`, direct compositor nodes with a `clip` reference, supported object constraints with a `clip` reference, and direct Image datablocks with `source=MOVIE`.
- Added `RDC-EXT-010` Image Sequence availability for direct active-scene Image datablocks with `source=SEQUENCE`, resolving the concrete current frame through Blender's public `Image.filepath_from_user(image_user=...)` method.
- Added active-scene UDIM `TILED` image tile inventory under `RDC-EXT-001`, expanding documented `<UDIM>` and `<UVTILE>` tokens and excluding generated tiles.
- Added per-tile packed resource handling via `Image.packed_files` and each entry's `tile_number`; a packed tile does not suppress external sibling tiles, and incomplete tile mapping is reported as `UNVERIFIABLE` rather than guessed.
- Added UNVERIFIABLE outcomes for tile patterns that cannot be expanded safely, resource paths that cannot be resolved, and `MovieClip.source=SEQUENCE` resources whose concrete frame path is not resolved by this check. The reason is preserved in finding evidence and source context.
- Preserved deduplicated resource paths and source provenance across scene and compositor references.

### Corrected
- Corrected the packed-resource check ID from `RDC-EXT-002` to `RDC-EXT-003`, matching the Revision 3 catalog. `RDC-EXT-002` is reserved for linked-library availability and is not registered until that check is implemented.

### Scope boundaries
- `RDC-EXT-010` verifies the current ImageUser frame path only. Full configured sequence frame coverage remains the separate `RDC-EXT-011` check and is not implemented in this increment.
- Video Sequencer strip availability remains deferred to proposed `RDC-EXT-014` (1.x); it is not conflated with MovieClip datablocks or Image source=MOVIE.
- Nested node groups and Geometry Nodes remain deferred to `RDC-EXT-012`.

### Verification
- 59 standard-library tests pass.
- Added Blender-runtime smoke coverage for MovieClip references, image sequence current-frame paths, UDIM/UVTILE expansion, generated tile exclusion, missing-resource findings, and read-only state observation.
- Python compile, manifest parsing, message-key coverage, registry/catalog ID sanity, and ZIP integrity checks pass.
- Real Blender runtime testing of this build remains required; Blender 5.2.3 is the first target.


### P1-3 diagnostic correction

- Corrected the Blender resource smoke-test UDIM assertion to scope the expected two paths to the `UDIMAlbedo` fixture.
- Added an aggregate assertion proving that the external sibling tile from `PartiallyPackedUDIM` remains in the inventory.
- No product runtime code or extension manifest version was changed; this is a test-harness correction for the 1.0.5 development build.
