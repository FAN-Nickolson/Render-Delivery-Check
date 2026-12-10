# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check audits `.blend` projects before they are sent to another workstation or render farm. It reports observable project, output, scene, compositor, dependency, and environment conditions. RDC does not modify the project or attempt repairs.

## Current build: 1.1.1

The Revision 3 catalog contains **50 checks**. Build 1.1.1 registers **43 checks**: 19 MVP, 22 additional 1.0, and two additional 1.x checks (`RDC-OUT-009` and `RDC-SCENE-008`). Seven checks remain deferred to later 1.x work.

## Runtime validation — Blender 5.2.3 LTS

The 1.1.1 full-registry Wave F smoke test was executed successfully by the project maintainer in Blender 5.2.3 LTS.

- Result: **PASS**
- Registered checks: **43**; executions: **39**; skipped: **4** (expected for unavailable compositor graph paths)
- Smoke-test cases: **35 passed**, **0 failed**
- Execution errors: **0**
- Scene, compositor, and resource-inventory snapshots remained stable.
- The pre-existing Blender session dirty flag was preserved (`true` before and after the audit).

See `VALIDATION_REPORT_1.1.1.json` and `INSTALL_AND_TEST_1.1.1.md` for the recorded result and reproduction instructions.

## Read-only design

- UI state is held in Python runtime memory through custom RNA getters/setters; RDC does not attach a persistent `PropertyGroup` or `PointerProperty` to Scene or WindowManager.
- Audit execution does not write to Blender datablocks or project files.
- No repair operations, render/bake operators, subprocesses, network calls, temporary files, directory creation, or write probes are used.
- Filesystem existence, metadata access, path resolution, and target-machine availability are separate observations.
- Checks collect evidence and default severity without receiving the selected profile. Profile policy is applied downstream.

## Profiles

- **Local Workstation**
- **Network Render Farm**
- **Portable Project**

Local evidence is never treated as proof that a resource, engine, OCIO configuration, GPU, or backend is available on an unknown target worker.

## Implemented diagnostic modules

- **Project (`PROJ`):** saved state, filepath form, saved project path availability, and Blender-relative project-root context.
- **Render Output (`OUT`):** output path configuration/type, output directory availability, core image format settings, format-specific media/format constraints, FFmpeg stream settings, output location relative to project root, filename pattern, frame step/FPS/numbering semantics, and extension consistency.
- **Scene & Camera (`SCENE`):** active scene, active camera, camera object/data/direct render visibility, configured render engine, frame range, view-layer inventory, and resolution sanity.
- **Compositor (`COMP`):** enabled state, version-specific node-tree availability, Composite output presence, Render Layers source inspection, bounded output-chain connectivity, and Composite output node state.
- **External Dependencies (`EXT`):** active-scene image files/UDIM tiles, linked libraries, packed resource state, bounded resource usage classification, MovieClip availability, current-frame Image Sequence availability, Sound files, font files, selected cache/simulation paths, Volume files, and bounded Image Sequence frame coverage.
- **Environment (`ENV`):** saved-file Blender version/build, conservatively observable local render-engine availability, OCIO configuration context, local platform context, and color-management settings context.

## Compositor Wave D scope

- `RDC-COMP-004` inspects direct Render Layers source nodes in the active compositor tree. Absence is informational because other source types may be intentional. Nested groups are not traversed.
- `RDC-COMP-005` performs a bounded upstream traversal from active Composite outputs (maximum 256 visited nodes and 64 levels). Disconnected output inputs and muted upstream nodes are warnings; unreadable or over-limit graphs are `UNVERIFIABLE`.
- `RDC-COMP-006` inspects legacy Composite mute state and Blender 5.x NodeGroupOutput active-output state where exposed. Unknown state is not guessed.
- The compositor checks do not duplicate external-file findings owned by `RDC-EXT-*`, and do not modify compositor nodes, links, or scene settings. `RDC-COMP-007` remains deferred to 1.x.

## Output Constraints Wave E scope

- `RDC-OUT-009` reads the active media type, file format, current Blender RNA enum identifiers, and FFmpeg container/codec settings where video output is selected.
- It detects media-type/file-format conflicts, FFmpeg minimum bitrate greater than maximum bitrate (when both are positive), and an FFmpeg configuration with both video and audio streams disabled.
- It recognizes audio-only and video-only FFmpeg output as valid configurations. It does not guess container/codec compatibility, codec-specific CRF ranges, or format-specific color-depth compatibility.
- It does not render, encode, write files, or modify output settings.

## External Dependencies Wave C scope

- `RDC-EXT-006` inventories external Sound datablocks referenced by visible Speaker objects and unmuted Sound strips in the active scene's supported Sequencer strip inventory. Packed sounds are handled by `RDC-EXT-003`. Video strips are not checked for audio/video resource completeness by this check.
- `RDC-EXT-007` inventories external font datablocks used by visible Text objects through regular, bold, italic, and bold-italic font slots. Empty-path built-in fonts and packed fonts are not treated as external files.
- `RDC-EXT-008` inspects supported CacheFile references on visible modifiers and non-muted constraints, explicitly baked external PointCache entries, active Dynamic Paint surface caches, particle caches, enabled Rigid Body World point cache, and baked Fluid Domain cache directories. Cache sequences, unknown bake/storage states, nested graphs, and unsupported simulation owners are not guessed; they become `UNVERIFIABLE` or remain out of scope.
- `RDC-EXT-009` inventories external Volume datablocks assigned to visible Volume objects. Packed volumes are excluded. Volume sequences are not expanded and remain `UNVERIFIABLE` within this check.
- `RDC-EXT-011` expands one explicit contiguous `#` filename token using a readable ImageUser duration and frame offset, with a maximum of 10,000 frames. Unsupported templates, missing metadata, and excessive ranges are `UNVERIFIABLE` rather than guessed.
- Inventory is derived from supported active-scene references, not from every datablock in `bpy.data`. Duplicate datablocks/files are consolidated while preserving source references.

## Wave A semantics

- `RDC-OUT-005` compares normalized output-directory and project-root path structure. It does not traverse symlink targets or test write access.
- `RDC-OUT-006` reports filename components and explicit frame-padding markers. Without `#`, it distinguishes movie containers from image-sequence output when `is_movie_format` is available; otherwise numbering semantics remain unknown. Paths ending with a separator have no filename component.
- `RDC-OUT-007` owns frame step, FPS, FPS base, and numbering semantics. `RDC-SCENE-005` alone owns frame start/end validation.
- `RDC-OUT-008` compares an explicit filename suffix with Blender's resolved output extension. No explicit suffix is not automatically a mismatch.
- `RDC-SCENE-004` reports the configured engine only; it does not claim local or target-machine support.
- `RDC-SCENE-006` inspects view-layer inventory. Malformed/unreadable inventory is `UNVERIFIABLE`.
- `RDC-SCENE-007` checks non-positive resolution dimensions/percentage and does not invent an upper limit.

## Wave B semantics

- `RDC-ENV-003` inspects documented OCIO override variables and locally exposed configuration metadata. Raw OCIO paths are not persisted in findings; local presence does not prove target availability.
- `RDC-ENV-004` reports local OS, release, architecture, and Blender build platform where exposed. It does not collect hostname/user identity or infer target-worker compatibility.
- `RDC-ENV-005` reports configured display device, view transform, look, exposure, gamma, and optional curve-mapping state. Enum recognition uses only current-process public RNA metadata. Missing introspection is unknown/`UNVERIFIABLE`, not an unrecognized identifier.

## Installation

1. Download the ZIP package.
2. In Blender, open **Edit → Preferences → Get Extensions → Install from Disk**.
3. Select the RDC ZIP and enable the extension.
4. Open the 3D Viewport Sidebar with `N` and select the **RDC** tab.

## Development and testing

The extension uses Blender's Python API and the Python standard library. Run unit tests with:

```bash
python -m unittest discover -s tests -v
```

For the installed Blender runtime check, run `tools/blender_p1_14_scene_visibility_wave_f_smoke_test.py` in Blender's Python Console or with Blender in background mode. The test preserves the pre-existing `bpy.data.is_dirty` state; it does not require that value to be `False`. See `INSTALL_AND_TEST_1.1.1.md`.

## Compatibility

The extension manifest declares Blender 4.5.0 as its minimum version. Build 1.1.1 has been runtime-tested in Blender 5.2.3 LTS. Blender 4.5 LTS and Blender 5.3 have not been runtime-verified for this build; compatibility on those versions should not be claimed until tested.

## License

GPL-3.0-or-later. See `LICENSE.txt`.
