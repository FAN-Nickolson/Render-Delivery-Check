# RDC 1.0.2 — P0 Follow-up Report

**Build:** Render Delivery Check 1.0.2
**Status:** Runtime-only UI state redesign implemented in source; Blender runtime verification pending
**Baseline:** User-provided `render_delivery_check.zip` (1.0.0)

## Scope of this corrective build

This follow-up corrects the P0-1 regression discovered during user testing of 1.0.1. It does not add diagnostic checks or claim that the product is release-ready.

## 1.0.1 approach (superseded)

- 1.0.1 moved the RDC property group from `bpy.types.Scene` to `bpy.types.WindowManager`.
- Updated the operator and panel to read UI/report state from `context.window_manager`.
- Removed `UNDO` from the audit operator options.
- Converted `PropertyGroup` properties to annotated declarations used by current Blender APIs.
- This removed the extension's direct write of UI and report data into the active Scene datablock, but did not prevent `bpy.data.is_dirty` from changing when the WindowManager PointerProperty group was first accessed.

**Runtime validation result:** user testing on Blender 5.2.3 showed that reading `window_manager.rdc_props` changes a clean project from `bpy.data.is_dirty == False` to `True`. The 1.0.1 approach is therefore superseded by 1.0.2.

## P0-2 — Compositor API compatibility

- Blender 4.5 path: uses `scene.use_nodes`, `scene.node_tree`, and `scene.render.use_compositing`.
- Blender 5.x path: uses `scene.compositing_node_group` and `scene.render.use_compositing`; it does not infer activation from deprecated `scene.use_nodes`.
- Blender 4.5 final output: recognizes `CompositorNodeComposite`.
- Blender 5.x final output: recognizes an active `NodeGroupOutput` whose first input is a Color socket.

## P0-3 — Module-scope selection

- Scope enum identifiers now use the canonical `ModuleName.value` strings.
- All six module values are covered by regression tests and map back to the expected enum member.

## P0-4 — Blender-relative paths

- `//...` paths are classified as Blender-relative, never as OS-absolute.
- When a saved project root is known, `//...` resolves against that root.
- When no project root is known, `//...` returns unresolved (`None`) rather than being resolved against the process working directory.
- Plain relative OS paths are likewise left unresolved rather than guessed.
- Absolute OS paths continue to normalize and resolve.

## Other directly related corrections

- The Information filter now uses the canonical `INFORMATION` severity identifier.
- README now links to the actual `LICENSE.txt` filename.
- In 1.0.1, the manifest schema version was retained as `1.0.0`; the current 1.0.2 package keeps this unchanged.

## Historical 1.0.1 verification (superseded for P0-1)

The 1.0.1 source checks were historical only; the Blender 5.2.3 runtime finding above invalidated the 1.0.1 WindowManager PointerProperty approach.

| Check | Result |
|---|---|
| Standard-library regression tests | **14 passed** |
| Python compileall | **Passed** |
| Blender manifest TOML parse | **Passed** |
| Module scope enum mapping | **6 of 6 passed** |
| Compositor compatibility fixtures | **Passed** |
| Path resolution fixtures | **Passed** |
| UI registration stub: WindowManager vs Scene | **Passed** |
| Static search for `bpy.ops`, file delete/write patterns, subprocess and network calls | **No matches** |
| ZIP integrity after packaging | **Passed** |

The regression tests use standard-library `unittest` and a minimal `bpy` stub for the UI registration contract. They are not a substitute for tests inside Blender.

A Blender-side smoke test is included at `tools/blender_p0_smoke_test.py`. Run it from Blender's Python Console or Scripting workspace after enabling the 1.0.2 extension. It runs Full Audit and all six module scopes, then compares a read-only snapshot of the scene and `bpy.data.is_dirty`. It prints JSON to the system console and does not save files.

## 1.0.2 source verification

| Check | Result |
|---|---|
| Standard-library regression tests | **17 passed** |
| Python compileall | **Passed** |
| Manifest TOML parse | **Passed** |
| UI properties use custom get/set callbacks | **Passed in source tests** |
| `PointerProperty` / `PropertyGroup` UI storage removed | **Passed in source inspection** |

These checks run outside Blender with a minimal `bpy` stub. They do not establish that Blender 5.2.3 leaves `bpy.data.is_dirty` unchanged; the 1.0.2 smoke test must establish that.

## Still required in Blender

1. Install this ZIP through **Preferences → Get Extensions → Install from Disk**.
2. Confirm that the panel appears in the 3D Viewport sidebar and the profile/scope controls work.
3. Run Full Audit and each of the six individual module scopes.
4. Verify that a scene's `rdc_props` attribute is absent and that no `Scene` property was registered by RDC.
5. Compare `bpy.data.is_dirty`, scene settings, object/material counts and active scene state before and after an audit.
6. Verify compositor activation and output-node detection on Blender 4.5 LTS and 5.2+/5.3.
7. Verify `//` paths using a saved test project and an unsaved project.

No claim of Blender 4.5, 5.2, or 5.3 runtime compatibility is made until those checks pass.


## P0-1 — 1.0.2 runtime-only redesign

User testing on Blender 5.2.3 established this sequence on a saved clean test project:

- With RDC enabled and no audit run: `bpy.data.is_dirty == False`.
- After `props = bpy.context.window_manager.rdc_props`: `bpy.data.is_dirty == True`.
- This occurred before changing any member of the PropertyGroup.

The 1.0.1 WindowManager PointerProperty was therefore not sufficiently side-effect-free.

Version 1.0.2 removes `RDC_Properties`, `RDC_FindingProperty`, and the `WindowManager.rdc_props` PointerProperty. Profile, scope, and filter controls are individual scalar RNA properties with custom `get`/`set` callbacks. Blender's property API states that custom `get`/`set` callbacks bypass the default ID-property storage and are responsible for the value storage; RDC callbacks store values only in the Python runtime state. Report counters and finding rows also live in that runtime state.

**Validation still required:** run `tools/blender_p0_smoke_test.py` in Blender 5.2.3 and confirm `blend_dirty_before`, `blend_dirty_after_property_reads`, and `blend_dirty_after` all remain `false`. The source-level tests do not prove this Blender runtime behavior.
