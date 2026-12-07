# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check is a read-only Blender Extension designed to audit `.blend` projects before they are sent to a render farm or another workstation. It identifies missing textures, absolute paths, missing cameras, and other common reasons why a render might fail on a remote machine.

## Features

- **Read-Only Guarantee:** RDC does not modify scene data, objects, materials, or project files. UI controls are backed by Python runtime memory and do not write their values to Blender ID properties.
- **Profile-Aware:** Choose how strict the audit should be:
  - *Local Workstation:* Ideal for local renders.
  - *Network Render Farm:* Flags absolute paths and missing network resources.
  - *Portable Project:* Ensures everything is packed or relative.
- **14 Built-in Checks:** Covers Project integrity, Render Output, Scene & Camera, Compositor, and External Dependencies.
- **Clear UI:** Displays errors, warnings, and info directly in the 3D Viewport sidebar with quick filters.

## Installation

### Via Blender Extensions (Recommended)
1. Download the latest `render_delivery_check.zip` from the Releases page.
2. Open Blender (4.5 LTS or 5.2+).
3. Go to `Edit > Preferences > Get Extensions`.
4. Click the gear icon (or dropdown arrow) in the top right corner and select **Install from Disk**.
5. Select the ZIP file. The panel will appear in the 3D Viewport Sidebar (press `N`).

### From Source (For Developers)
1. Clone this repository.
2. Ensure you have `pytest` installed (`pip install pytest`).
3. Run the regression suite: `python -m unittest discover -s tests -v`.
4. Zip the contents of the folder (not the folder itself) and install via "Install from Disk".

## Usage

1. Open your `.blend` project.
2. Press `N` in the 3D Viewport to open the Sidebar.
3. Go to the **RDC** tab.
4. Select your **Delivery Profile**.
5. Choose the **Audit Scope** (Full Audit or specific modules).
6. Click **Run Audit**.
7. Review the findings. Use the filter buttons to hide or show Errors, Warnings, and Info.

## Diagnostic Modules

RDC currently implements the following MVP checks:

- **Project (`PROJ`):** Saved state, filepath type, local file existence.
- **Render Output (`OUT`):** Output path validity, directory existence.
- **Scene & Camera (`SCENE`):** Active camera presence, render visibility.
- **Compositor (`COMP`):** Node tree state, Composite Output node presence.
- **External Dependencies (`EXT`):** Missing image files, packed image stats.
- **Environment (`ENV`):** Blender version context.

## Compatibility

- Blender 4.5 LTS
- Blender 5.2 LTS
- Blender 5.3+

## License

This project is licensed under the GPL-3.0-or-later License. See the [LICENSE.txt](LICENSE.txt) file for details.

## Runtime-only UI state (1.0.2)

RDC does not attach a `PropertyGroup` or `PointerProperty` to `Scene` or `WindowManager`. Profile, scope and filter controls are scalar `WindowManager` RNA properties with custom getters/setters backed by Python in-memory state. Report counters and findings are held in the extension runtime and reset when the extension is unregistered/reloaded.


## Execution status reporting (1.0.3)

The report UI distinguishes check execution outcomes (PASSED, WITH_FINDINGS,
SKIPPED, UNVERIFIABLE, EXECUTION_ERROR) from finding severity
(ERROR, WARNING, INFORMATION). Checks that could not be verified or that
failed during execution remain visible even when they produce no diagnostic
finding. Execution errors shown in the panel have common absolute path forms
redacted.

## Scene-scoped image dependency inventory (1.0.4)

`RDC-EXT-001` no longer scans every entry in `bpy.data.images`. It inventories
file-backed images referenced directly by materials assigned to objects in the
active scene, the active scene World node tree, and the compositor tree when
compositing is enabled. Objects explicitly disabled for rendering are excluded.

Packed images remain part of the packed-resource check. Sequence, movie and
tiled images are outside this check's current bounded scope. Nested node groups,
Geometry Nodes, linked asset graphs and node-connectivity analysis are deferred
to the complex dependency graph scope. When the same normalized missing path is
referenced from more than one supported context, RDC emits one finding and
preserves the references in `source_context` and `evidence`.
