# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check audits `.blend` projects before they are sent to another workstation or render farm. It reports observable project, output, scene, compositor, dependency, and environment conditions. RDC does not modify the project or attempt repairs.

## Current build: 1.0.11

The registry contains **33 checks**: all 19 MVP checks and 14 additional 1.0 checks. Wave A added eight Render Output and Scene & Camera checks. Wave B adds three Environment checks. Eight additional 1.0 checks remain, and nine 1.x checks remain deferred by the Revision 3 catalog.

### Read-only design

- UI state is held in Python runtime memory through custom RNA getters/setters; RDC does not attach a persistent `PropertyGroup` or `PointerProperty` to Scene or WindowManager.
- Audit execution does not write to Blender datablocks or project files.
- No repair operations, render/bake operators, subprocesses, network calls, temporary files, or write probes are used.
- Filesystem existence, metadata access, path resolution, and target-machine availability are kept as distinct observations.

### Profiles

- **Local Workstation**
- **Network Render Farm**
- **Portable Project**

Checks produce evidence and default severity without receiving profile context. Profile policy is applied downstream.

## Implemented diagnostic modules

- **Project (`PROJ`):** saved state, filepath form, saved project path availability, and project-root context for Blender-relative paths.
- **Render Output (`OUT`):** output path configuration/type, output directory availability, core image format settings, output location relative to project root, filename pattern, frame step/FPS/numbering semantics, and extension consistency.
- **Scene & Camera (`SCENE`):** active scene, active camera, camera object/data/direct render visibility, configured render engine, frame start/end range, view-layer inventory, and basic resolution sanity.
- **Compositor (`COMP`):** enabled state, version-specific node-tree availability, and Composite output presence.
- **External Dependencies (`EXT`):** active-scene image files/UDIM tiles, linked libraries, packed image state, bounded resource usage classification, MovieClip/movie availability, and current-frame Image Sequence availability.
- **Environment (`ENV`):** saved-file Blender version/build, conservatively observable local render-engine availability, OCIO configuration context, local platform context, and color-management settings context.

## Wave A semantics

- `RDC-OUT-005` compares normalized output-directory and project-root path structure. It does not traverse symlink targets and does not test write access.
- `RDC-OUT-006` reports filename components and explicit frame-padding markers. Without `#`, it distinguishes movie containers from image-sequence output when `is_movie_format` is available; otherwise numbering semantics remain unknown. Paths ending with a separator have no filename component.
- `RDC-OUT-007` owns frame step, FPS, FPS base, and numbering semantics. `RDC-SCENE-005` alone owns frame start/end validation. Zero frame step or unreadable numbering semantics are reported as `UNVERIFIABLE`, not guessed.
- `RDC-OUT-008` compares an explicit filename suffix with Blender's resolved output extension. No explicit suffix is not automatically a mismatch.
- `RDC-SCENE-004` reports the configured engine only; it does not claim local or target-machine support.
- `RDC-SCENE-006` inspects view-layer inventory. Malformed/unreadable inventory is `UNVERIFIABLE`.
- `RDC-SCENE-007` checks non-positive resolution dimensions/percentage and does not invent an upper limit.

## Wave B semantics

- `RDC-ENV-003` inspects only the documented `BLENDER_OCIO` and `OCIO` override variables and locally exposed OCIO configuration metadata. Environment variables are treated as override candidates unless Blender exposes the loaded configuration source. The code does not persist raw OCIO paths in findings. A locally present path does not prove target availability.
- Blender documents `BLENDER_OCIO` as the Blender-specific override and `OCIO` as the shared OpenColorIO override. If the active configuration source is not exposed by the running Blender API, RDC reports the source as `UNVERIFIABLE` rather than assuming the bundled configuration. On Blender versions exposing `bpy.data.colorspace` load metadata, RDC may report the locally loaded source and load/fallback status.
- `RDC-ENV-004` reports local OS, release, machine architecture, and Blender build platform where exposed. It does not collect hostname/user identity or infer target-worker compatibility.
- `RDC-ENV-005` reports configured display device, view transform, look, exposure, gamma, and optional curve-mapping state. Enum recognition uses only the current Blender process's public RNA enum metadata. Missing introspection is unknown/`UNVERIFIABLE`, not an unrecognized identifier. Local recognition does not prove target compatibility.

## Installation

1. Download the ZIP package.
2. In Blender, open **Edit → Preferences → Get Extensions → Install from Disk**.
3. Select the RDC ZIP and enable the extension.
4. Open the 3D Viewport Sidebar with `N` and select the **RDC** tab.

## Development and testing

The extension uses only Blender's Python API and the Python standard library. Run unit tests with:

```bash
python -m unittest discover -s tests -v
```

For the installed Blender runtime check, run `tools/blender_p1_9_environment_wave_b_smoke_test.py` as the first command in the Python Console after reopening a saved, clean `.blend` file. See `INSTALL_AND_TEST_1.0.11.md`.

## Compatibility

Target versions are Blender 4.5 LTS, 5.2 LTS, and 5.3. The user has verified the previous 1.0.10 Wave A build in Blender 5.2.3 LTS. The 1.0.11 Environment Wave B checks require the supplied runtime smoke test before being marked runtime-verified. Blender 4.5 LTS and Blender 5.3 remain unverified for this build. Compatibility must not be claimed until the current build passes runtime testing on each target version.

## License

GPL-3.0-or-later. See `LICENSE.txt`.
