# RDC 1.0.1 — P0 Fix Report

**Build:** Render Delivery Check 1.0.1
**Status:** P0 source fixes implemented; Blender runtime verification pending
**Baseline:** User-provided `render_delivery_check.zip` (1.0.0)

## Scope of this corrective build

This build is limited to the four P0 blockers from the December 3, 2026 build audit. It does not add diagnostic checks or claim that the product is release-ready.

## P0-1 — Read-only UI state

- Moved the RDC property group from `bpy.types.Scene` to `bpy.types.WindowManager`.
- Updated the operator and panel to read UI/report state from `context.window_manager`.
- Removed `UNDO` from the audit operator options.
- Converted `PropertyGroup` properties to annotated declarations used by current Blender APIs.
- This removes the extension's direct write of UI and report data into the active Scene datablock.

**Runtime validation still required:** execute an audit in Blender and compare scene/project state and `bpy.data.is_dirty` before and after.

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
- Manifest product version and report product version are `1.0.1`; manifest `schema_version` correctly remains `1.0.0`.

## Verification performed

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

A Blender-side smoke test is included at `tools/blender_p0_smoke_test.py`. Run it from Blender's Scripting workspace after enabling the 1.0.1 extension. It runs Full Audit and all six module scopes, then compares a read-only snapshot of the scene and `bpy.data.is_dirty`. It prints JSON to the system console and does not save files.

## Still required in Blender

1. Install this ZIP through **Preferences → Get Extensions → Install from Disk**.
2. Confirm that the panel appears in the 3D Viewport sidebar and the profile/scope controls work.
3. Run Full Audit and each of the six individual module scopes.
4. Verify that a scene's `rdc_props` attribute is absent and that no `Scene` property was registered by RDC.
5. Compare `bpy.data.is_dirty`, scene settings, object/material counts and active scene state before and after an audit.
6. Verify compositor activation and output-node detection on Blender 4.5 LTS and 5.2+/5.3.
7. Verify `//` paths using a saved test project and an unsaved project.

No claim of Blender 4.5, 5.2, or 5.3 runtime compatibility is made until those checks pass.
