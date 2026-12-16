# Render Delivery Check (RDC) 1.1.1

**Know whether your Blender project is ready to render elsewhere.**
*Inspect before you deliver.*

Render Delivery Check (RDC) is a read-only diagnostic extension for inspecting a Blender project before delivery to another workstation or render farm. It reports observable project, output, scene, compositor, dependency, and environment conditions. RDC does not repair projects and cannot guarantee that a project will render successfully on another machine.

## Screenshots

### Interface

![Render Delivery Check interface before an audit](marketing/screenshots/01-interface/01-rdc-interface.png)

*RDC interface before an audit.*

### Audit results

![Render Delivery Check audit summary](marketing/screenshots/02-audit-results/02-audit-summary.png)

*Audit summary from a separate audit example.*

### Finding details

![Detailed RDC diagnostic finding](marketing/screenshots/03-findings/03-diagnostic-finding.png)

**Detailed diagnostic finding**

“A closer look at an RDC finding, showing its diagnostic message and supporting evidence in Blender 5.2.3 LTS.”

The first screenshot shows the RDC interface before an audit. The other two screenshots illustrate the audit summary and an individual diagnostic finding. They are not the historical Wave F validation run described below.

## What RDC checks

Build 1.1.1 registers 43 diagnostic checks from a 50-check catalog. Checks cover saved-project context, render output settings, active scene and camera, compositor configuration, supported external dependencies, and locally observable environment information. Seven catalog checks are deferred to later 1.x work.

The 43 registered checks comprise 19 MVP checks, 22 additional 1.0 checks, and two additional 1.x checks (RDC-OUT-009 and RDC-SCENE-008).

## Diagnostic outcomes and finding severity

RDC reports four standard diagnostic outcomes: **PASSED**, **WITH_FINDINGS**, **UNVERIFIABLE**, and **SKIPPED**. Execution failures are represented separately by **EXECUTION_ERROR** and reported through a dedicated execution-error count. Findings carry separate severities: **INFORMATION**, **WARNING**, and **ERROR**. An unverifiable result means RDC could not establish the relevant condition; it does not mean the condition is safe or unsafe.

## Installation

1. Download the RDC 1.1.1 release archive [render_delivery_check_1.1.1_scene_visibility_wave_f_r2.zip](https://github.com/FAN-Nickolson/Render-Delivery-Check/releases/tag/v1.1.1).
2. In Blender, open **Edit → Preferences → Get Extensions**.
3. Open the drop-down menu in the top-right corner, select **Install from Disk**, and choose the RDC ZIP archive.
4. Ensure the extension is enabled.
5. Open the 3D Viewport Sidebar with **N**, then select the **RDC** tab.

## Compatibility

The extension manifest declares Blender **4.5.0** as its minimum version. Build 1.1.1 was runtime-tested in **Blender 5.2.3 LTS on Windows**. Blender 4.5 LTS and Blender 5.3 have not been runtime-verified for this build.

## Validation

The standard-library unit test suite recorded **381 tests passed**. This is a separate result from the Wave F runtime smoke test.

The project maintainer successfully ran the full-registry **Wave F smoke test** in Blender 5.2.3 LTS:

- Registered checks: **43**
- Executed checks: **39**
- Expected skipped checks: **4**
- Smoke-test cases: **35 passed out of 35**
- Failed cases: **0**
- Execution errors: **0**
- Scene, compositor, and resource-inventory snapshots remained stable.
- The pre-existing Blender session dirty flag was preserved.

The Wave F figures are historical validation results for RDC 1.1.1. They are separate from the audit examples shown above. See the [validation report](VALIDATION_REPORT_1.1.1.json) and [installation and test guide](INSTALL_AND_TEST_1.1.1.md) for the recorded results and reproduction instructions.

## Limitations

RDC observes project state; it does not modify or repair the project, run a render, or prove successful rendering on a delivery target. Availability on a local machine is not proof of availability elsewhere. Some conditions are bounded or unsupported and may be reported as unverifiable. See the [validation report](VALIDATION_REPORT_1.1.1.json) for detailed scope.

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

## Development and testing

The extension uses Blender's Python API and the Python standard library. Run unit tests with:

```bash
python -m unittest discover -s tests -v
```

For the installed Blender runtime check, run `tools/blender_p1_14_scene_visibility_wave_f_smoke_test.py` in Blender's Python Console or with Blender in background mode. The test preserves the pre-existing `bpy.data.is_dirty` state; it does not require that value to be `False`. See `INSTALL_AND_TEST_1.1.1.md`.

## License

GPL-3.0-or-later. See [LICENSE.txt](LICENSE.txt).
