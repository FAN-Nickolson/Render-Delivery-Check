# Changelog

## 1.1.1 — Scene Visibility Wave F

### Added
- Implemented and registered `RDC-SCENE-008` for active-scene render visibility context.
- Added a bounded read-only snapshot of scene objects, active View Layer membership, nested LayerCollection exclusions, and inherited Collection render visibility.
- Correctly handles objects linked through multiple collection paths: an object remains included when at least one path is render-enabled.
- Added Wave F tests for direct object hiding, collection inheritance, alternate paths, malformed adapter data, and traversal limits.
- Expanded the registry to 43 checks: 19 MVP, 22 additional 1.0, and two additional 1.x checks. Seven 1.x catalog entries remain deferred.

### Read-only boundaries
- Uses active View Layer membership as the safe local observation; evaluated Dependency Graph membership and target-machine visibility remain explicitly unassessed. It does not request depsgraph evaluation, switch active View Layers, change visibility flags, or modify scene data.
- An incomplete or over-limit hierarchy is reported as UNVERIFIABLE.

### Verification
- Standard-library unit tests: **381 passed**.
- Full-registry Blender 5.2.3 LTS Wave F smoke test: **PASS** (35 smoke-test cases passed; zero failed cases; zero execution errors).
- All 43 registered checks were invoked; 39 executed and four were correctly skipped because the test scene had no active compositor graph.
- Scene, compositor, and resource-inventory snapshots remained stable. The pre-existing `bpy.data.is_dirty` state was preserved.
- Blender 4.5 LTS and Blender 5.3 remain unverified for build 1.1.1.

## 1.1.0 — Output Constraints Wave E

### Added
- Implemented and registered `RDC-OUT-009` for format-specific output constraints.
- Expanded the read-only output settings adapter to capture `media_type`, format enum identifiers, and FFmpeg container, codec, and stream settings exposed by the active Blender build.
- Added diagnostics for media-type/file-format conflicts, inverted positive FFmpeg bitrate bounds, unrecognized runtime enum identifiers, and configurations with both FFmpeg streams disabled.
- Preserved audio-only and video-only output as valid configurations; no container/codec compatibility or codec-specific CRF rules are guessed.
- Added Wave E unit tests and a 42-check Blender runtime smoke test.

### Verification
- 369 standard-library unit tests pass in the build environment.
- Blender 5.2.3 LTS runtime smoke test is pending user execution. Blender 4.5 LTS and Blender 5.3 remain unverified for build 1.1.0.

## 1.0.14 — Blender 5.x compositor-state correction

### Corrected
- Separated the render compositor-stage switch from compositor node-group availability.
- `RDC-COMP-001` reports the render-stage switch; `RDC-COMP-002` detects a missing assigned node group when the render stage is enabled.
- Wave D graph checks remain skipped when no compositor graph is assigned, avoiding duplicate missing-tree findings.
- Preserved Blender 4.5 legacy `use_nodes` behavior while ignoring deprecated `Scene.use_nodes` on Blender 5.x.

### Verification
- Added synthetic positive and negative Wave D graph fixtures to the Blender smoke test without creating or modifying Blender datablocks.
- 355 standard-library unit tests pass.
- Full Blender 5.2.3 LTS runtime smoke test remains pending user execution.

## 1.0.13 — P1-12 Compositor Wave D

### Added
- Implemented and registered `RDC-COMP-004` Render Layers source inspection. Absence is an informational observation because non-Render-Layers source workflows may be intentional.
- Implemented and registered `RDC-COMP-005` basic output-chain connectivity using bounded upstream traversal (256 nodes / 64 levels), reporting disconnected Composite inputs and muted upstream nodes.
- Implemented and registered `RDC-COMP-006` Composite output node state inspection for mute and exposed active-output state.
- Added a version-aware read-only compositor graph snapshot adapter. Nested node groups remain outside Wave D scope.
- Expanded the registry to 41 checks: 19 MVP and 22 additional 1.0 checks. All 50 Revision 3 catalog entries are now accounted for: 41 implemented 1.0 checks and 9 deferred 1.x checks.

### Read-only and ownership boundaries
- Compositor checks inspect direct active-tree nodes and links only. They do not mutate nodes, links, mute flags, scene settings, or project files.
- External resource availability remains owned by `RDC-EXT-*`; Wave D does not duplicate missing-file findings.
- `RDC-COMP-007` deep compositor dependency graph remains deferred to 1.x.

### Verification
- 352 standard-library unit tests pass in the build environment.
- Blender Python compile, manifest/catalog/registry reconciliation, traceability and localization checks, static read-only scan, and ZIP CRC validation are included in the build validation report.
- Full 41-check Blender runtime smoke test is pending user execution in Blender 5.2.3 LTS. Blender 4.5 LTS and Blender 5.3 remain unverified.


## 1.0.12 — Feature Completion Wave C (External Dependencies)

### Added
- Implemented `RDC-EXT-006` for external Sound resources referenced by visible Speaker objects and active Sound strips in the supported active-scene sequencer inventory.
- Implemented `RDC-EXT-007` for external fonts assigned to visible Text objects through regular, bold, italic, and bold-italic font slots.
- Implemented `RDC-EXT-008` for selected CacheFile, explicitly baked PointCache, Dynamic Paint, particle, Rigid Body World, and Fluid Domain cache paths.
- Implemented `RDC-EXT-009` for external Volume resources assigned to visible Volume objects.
- Implemented `RDC-EXT-011` for bounded Image Sequence frame coverage from a single explicit `#` token and supported ImageUser metadata.
- Registered all five Wave C checks. The registry now contains 38 checks: 19 MVP plus 19 additional 1.0 checks.
- Added a Blender Wave C smoke test that verifies adapter contracts, full-registry execution, read-only state, Evidence/Source Context, and localization.

### Corrected and bounded
- Sound dependencies are inventoried from supported Speaker object and Sound strip references, deduplicated by Sound datablock, and packed resources remain owned by `RDC-EXT-003`.
- `CacheFile.is_sequence`, unknown cache bake/storage state, and unsupported path templates are not checked as though they were one file; they remain `UNVERIFIABLE`.
- Baked Fluid Domain cache directories, active Dynamic Paint surface caches, explicitly baked particle caches, and the enabled Rigid Body World cache are included where their public API state is observable.
- Volume sequences are not expanded in Wave C; unresolved sequences remain `UNVERIFIABLE` rather than being tested as a single file.
- Image Sequence coverage is limited to a single contiguous `#` token and bounded frame duration; the adapter does not change ImageUser or scene frame state.
- Unknown filesystem object type for a present cache path remains `UNVERIFIABLE`, not an assumed file or directory.

### Verification
- 334 standard-library unit tests pass, including 35 Wave C resource regressions.
- All 55 Python source files compile.
- Registry/catalog reconciliation confirms 38 registered checks: 19 MVP and 19 additional 1.0; 3 additional 1.0 checks remain (Compositor Wave D), and 9 checks remain deferred to 1.x.
- All production finding constructors include versioned Evidence and Source Context; all literal message/recommendation keys are covered by `MESSAGES_EN`.
- Static read-only scan found no `bpy.ops`, file deletion, directory creation, file-write calls, subprocess/network calls, or Cyrillic text in production Python modules.
- Final ZIP CRC and tests/compile from the extracted archive pass.
- Blender runtime verification for the 1.0.12 Wave C checks is pending user execution in Blender 5.2.3 LTS. Blender 4.5 LTS and 5.3 remain unverified for this build.


## 1.0.11 — Feature Completion Wave B (Environment)

### Added
- Implemented `RDC-ENV-003` OCIO configuration context using only the documented `BLENDER_OCIO` and `OCIO` variables plus locally exposed Blender loaded-configuration metadata.
- Implemented `RDC-ENV-004` local platform context for operating system, OS release, machine architecture, and Blender build platform where available.
- Implemented `RDC-ENV-005` color-management settings context for display device, view transform, look, exposure, gamma, and optional curve-mapping state.
- Registered all three Wave B checks. The registry now contains 33 checks: 19 MVP plus 14 additional 1.0 checks.
- Added a 1.0.11 feature-completion matrix covering all 50 Revision 3 catalog IDs.
- Added a Blender Wave B smoke test that executes the full 33-check registry, verifies traceability/localization, and observes read-only state.

### Corrected and hardened
- Added a single `core.version.PRODUCT_VERSION` source of truth and updated the audit operator so reports carry the installed product version rather than a stale constant.
- Added safe feature detection for optional OCIO RNA metadata. Blender versions without loaded-configuration metadata report the source as `UNVERIFIABLE` rather than assuming a bundled config.
- Treated OCIO environment variables as override candidates unless the active loaded source is exposed; raw OCIO paths are not included in diagnostic evidence or source context.
- Limited platform reporting to local OS/build context and excluded hostname and user identity.
- Limited color identifier recognition to enum values exposed by the current Blender process; missing enum introspection is unknown, not an unrecognized identifier. Non-string OCIO override identifiers and numeric overflow during exposure/gamma validation are reported as UNVERIFIABLE instead of execution errors.
- Preserved `target_*_availability = not_assessed` for all Wave B findings. Local observations do not imply render-farm availability.

### Verification
- 297 standard-library unit tests pass (including 38 Environment Wave B regressions).
- Python compile check, registry/catalog reconciliation, traceability constructor audit, localization coverage, static read-only scan, and manifest checks pass.
- Final ZIP integrity and extracted-archive tests are recorded in `VALIDATION_REPORT_1.0.11.json`.
- Blender runtime verification for 1.0.11 remains pending. The supplied smoke test targets Blender 5.2.3 LTS first; Blender 4.5 LTS and 5.3 remain unverified.


## 1.0.10 — Feature Completion Wave A

### Added
- Implemented `RDC-OUT-005` through `RDC-OUT-008`: output-directory comparison against the saved project root, filename-pattern observation, frame-step/FPS/numbering semantics, and output-extension consistency.
- Implemented `RDC-SCENE-004` through `RDC-SCENE-007`: configured render-engine reporting, frame start/end validation, view-layer inventory availability, and basic resolution sanity.
- Completed Wave A registration. The registry now contains all 19 MVP checks and 11 additional 1.0 checks (30 total); 11 additional 1.0 checks remain.
- Added a 1.0.10 feature-completion matrix covering all 50 Revision 3 catalog IDs.
- Updated the MVP registry smoke test to verify the current 30-check registry and added a full Wave A Blender smoke test.

### Corrected and hardened
- Kept `RDC-SCENE-005` ownership limited to frame start/end. `RDC-OUT-007` owns frame step, FPS/FPS base, frame numbering, and sequence semantics.
- `RDC-OUT-007` reports zero frame step and unavailable movie/numbering semantics as `UNVERIFIABLE`; it does not guess. Non-finite effective FPS is also `UNVERIFIABLE`.
- Added explicit explanatory message arguments for invalid or unavailable sequence settings.
- `RDC-SCENE-006` now reports malformed view-layer inventories as `UNVERIFIABLE` instead of treating them as an empty inventory.
- Added all missing English message keys for Wave A and regression tests that format finding titles, messages, and recommendations across positive, negative, and unverifiable branches.
- Removed stale 1.0.9 registry expectations from the prior MVP completion smoke test.

### Verification
- 259 standard-library unit tests pass in the build environment.
- Python compile, manifest parsing, registry/catalog reconciliation, traceability constructor audit, localization-key audit, static read-only scan, and ZIP CRC checks are included in the validation report.
- The extracted ZIP is re-tested with the standard-library suite before delivery.
- Current 1.0.10 Blender runtime smoke test remains pending. The 1.0.9 user runtime result covers the previous 22-check build only; the eight new Wave A checks still require user-side runtime verification in Blender 5.2.3 LTS.
- Blender 4.5 LTS and 5.3 remain unverified for build 1.0.10.


## 1.0.9 — P1-7 MVP registry completion

### Added
- Implemented `RDC-PROJ-004` project-relative path resolution context, `RDC-OUT-004` core image output format settings, and `RDC-COMP-002` compositor node-tree availability.
- Implemented `RDC-EXT-002` linked-library availability and `RDC-EXT-004` bounded resource usage classification using `ACTIVE`, `INDIRECT`, `INACTIVE`, `UNUSED`, and `UNKNOWN` semantics.
- Implemented `RDC-ENV-002` local render-engine availability without inferring target-worker availability.
- Completed registration of all 19 Revision 3 MVP checks. The registry contains 22 checks total: 19 MVP checks plus the three existing 1.0 checks `RDC-PROJ-003`, `RDC-EXT-005`, and `RDC-EXT-010`.
- Expanded `RDC-SCENE-003` to validate camera object type, Camera data assignment, and direct `hide_render` state as required by Revision 3.

### Corrected
- Preserved the legacy WARNING default for missing compositor node-tree availability (`RDC-COMP-002`); `RDC-COMP-003` remains the owner of the missing required Composite output ERROR.
- Removed the `RenderSettings.engine` enum fallback as a local render-engine availability source. Blender 5.2's exposed property enum is not a reliable live registry of registered render engines; when `bpy.app.render_engines` cannot be read or validated, `RDC-ENV-002` reports UNVERIFIABLE instead of a false unavailable-engine ERROR.
- Hardened dependency inventory adapters so Blender RNA read failures return an unavailable/incomplete inventory. They no longer expose a partial list as though it were complete or classify uncertain resources as UNUSED.
- Preserved UNKNOWN usage for linked libraries whose direct supported scene relationship scan is incomplete; EXT-002 does not query their paths as if active usage were confirmed.

### Verification
- 218 standard-library tests pass in the build environment.
- Blender smoke test supplied to execute all 22 registered checks against the current scene and validate all 19 MVP registrations, adapter outputs, traceability, scene immutability, and clean-project state.
- Actual Blender 5.2.3 LTS smoke-test execution remains pending. Blender 4.5 LTS and 5.3 remain unverified for this increment.

## 1.0.8 — P1-6 Evidence and Source Context

- Introduced versioned traceability payloads (`schema_version=1`) for every finding's evidence and source context.
- Required a non-empty evidence observation and a structured inspection-origin context when constructing `DiagnosticFinding`; malformed, unversioned, or incomplete traceability data is rejected.
- Standardized source context fields for origin module, owner type/name, inspected property path, and supported scene/compositor references. Unavailable owner identities remain `None` rather than being fabricated.
- Added explicit evidence observations and property-level provenance to Project, Render Output, Scene & Camera, Compositor, Environment, and External Dependencies findings.
- External dependency findings now preserve the aggregated scene/compositor references, resource kinds, path-availability facts, and `target_dependency=True`. Compositor provenance remains identifiable when a resource is shared across contexts.
- Preserved evidence and source context in the in-memory UI report and display them in an Evidence & Source section. Raw absolute path identities are not repeated in the evidence panel.
- Added P1-6 schema, provenance, production-finding coverage, and UI runtime tests.
- Removed a generic `Active Scene` placeholder from Compositor source references; an unknown scene identity now remains absent rather than being presented as a real owner name.
- Added source-module aggregation and reference-detail lines to the runtime Evidence & Source panel.

### Verification
- 178 standard-library unit tests pass in the build environment.
- Blender runtime smoke test supplied for evidence/source-context validation and dirty-state observation.
- Actual Blender installation/runtime test remains required for 1.0.8.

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

## 1.0.12 — External Dependencies Wave C

### Added
- Added `RDC-EXT-006` Sound resource availability for external Sound datablocks referenced by visible Speaker objects and unmuted Sound strips in the supported active-scene Sequencer inventory.
- Added `RDC-EXT-007` Font resource availability for external font slots assigned to visible Text objects.
- Added `RDC-EXT-008` Cache and simulation resource paths for supported CacheFile references, explicitly baked external PointCache entries, active Dynamic Paint surfaces, particle caches, enabled Rigid Body World cache, and baked Fluid Domain cache directories.
- Added `RDC-EXT-009` Volume resource availability for external Volume datablocks assigned to visible Volume objects.
- Added `RDC-EXT-011` Image Sequence frame coverage for one explicit contiguous `#` filename token with readable ImageUser duration/offset and a 10,000-frame limit.
- Expanded `RDC-EXT-003` packed-resource inventory coverage to supported Images (including packed UDIM tiles), Sounds, Fonts, Volumes, and Libraries.
- Added a Wave C Blender runtime smoke test that validates all 38 registered checks, typed resource inventories, traceability, message formatting, scene immutability, and clean-project state.

### Corrected and bounded
- Packed resources remain owned by `RDC-EXT-003`; individual Sound, Font, and Volume availability checks do not report packed resources as missing external files.
- Sound strips are included only as audio dependencies for `RDC-EXT-006`; video strip resource completeness remains outside this Wave C scope.
- CacheFile and Volume sequences are not expanded as single files. Unknown cache bake/storage state, unreadable inventory, and unsupported sequence patterns produce `UNVERIFIABLE` rather than guessed missing-file findings.
- Nested node-group and Geometry Nodes dependency traversal remains deferred to the documented 1.x graph-traversal scope.
- Image Sequence coverage is intentionally limited to one contiguous `#` token and a bounded range. Unsupported numbering conventions are `UNVERIFIABLE`.
- The 1.0.12 feature-completion matrix records 38 implemented/registered checks (19 MVP + 19 additional 1.0), three remaining additional 1.0 Compositor checks, and nine deferred 1.x checks.

### Verification
- Standard-library unit test suite: see `VALIDATION_REPORT_1.0.12.json`.
- Python source compilation, message-key coverage, traceability constructor audit, read-only static scan, ZIP CRC, and tests from extracted ZIP are recorded in the validation report.
- Blender runtime verification for the combined 1.0.12 build is pending user execution of `tools/blender_p1_11_external_wave_c_smoke_test.py` in Blender 5.2.3 LTS.
- Blender 4.5 LTS and Blender 5.3 remain unverified for build 1.0.12.
