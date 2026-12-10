# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check audits `.blend` projects before they are sent to another workstation or render farm. It reports observable project, output, scene, compositor, dependency, and environment conditions. RDC does not modify the project or attempt repairs.

## Current build: 1.0.10

The registry contains **30 checks**: all 19 MVP checks and 11 additional 1.0 checks. Wave A adds eight checks for Render Output and Scene & Camera. Eleven additional 1.0 checks remain, and nine 1.x checks remain deferred by the Revision 3 catalog.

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
- **Environment (`ENV`):** saved-file Blender version/build and conservatively observable local render-engine availability.

## Wave A semantics

- `RDC-OUT-005` compares normalized output-directory and project-root path structure. It does not traverse symlink targets and does not test write access.
- `RDC-OUT-006` reports filename components and explicit frame-padding markers. Without `#`, it distinguishes movie containers from image-sequence output when `is_movie_format` is available; otherwise numbering semantics remain unknown. Paths ending with a separator have no filename component.
- `RDC-OUT-007` owns frame step, FPS, FPS base, and numbering semantics. `RDC-SCENE-005` alone owns frame start/end validation. Zero frame step or unreadable numbering semantics are reported as `UNVERIFIABLE`, not guessed.
- `RDC-OUT-008` compares an explicit filename suffix with Blender's resolved output extension. No explicit suffix is not automatically a mismatch.
- `RDC-SCENE-004` reports the configured engine only; it does not claim local or target-machine support.
- `RDC-SCENE-006` inspects view-layer inventory. Malformed/unreadable inventory is `UNVERIFIABLE`.
- `RDC-SCENE-007` checks non-positive resolution dimensions/percentage and does not invent an upper limit.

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

For the installed Blender runtime check, run `tools/blender_p1_8_feature_wave_a_smoke_test.py` as the first command in the Python Console after reopening a saved, clean `.blend` file. See `INSTALL_AND_TEST_1.0.10.md`.

## Compatibility

Target versions are Blender 4.5 LTS, 5.2 LTS, and 5.3. The preceding 1.0.9 build was tested by the user on Blender 5.2.3 LTS. The eight Wave A checks in 1.0.10 have passed automated tests but are pending user-side Blender runtime testing. Blender 4.5 LTS and 5.3 remain unverified for this build. Compatibility must not be claimed until the current build passes runtime testing on each target version.

## License

GPL-3.0-or-later. See `LICENSE.txt`.
