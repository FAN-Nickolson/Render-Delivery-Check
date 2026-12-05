# Changelog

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
