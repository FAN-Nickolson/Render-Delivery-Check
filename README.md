# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check is a read-only Blender Extension designed to audit `.blend` projects before they are sent to a render farm or another workstation. It identifies missing textures, absolute paths, missing cameras, and other common reasons why a render might fail on a remote machine.

## Features

- **Read-Only Guarantee:** RDC does not modify scene data, objects, materials, or project files. UI controls are backed by Python runtime memory and do not write their values to Blender ID properties.
- **Profile-Aware:** Choose how strict the audit should be:
  - *Local Workstation:* Ideal for local renders.
  - *Network Render Farm:* Flags absolute paths and missing network resources.
  - *Portable Project:* Ensures everything is packed or relative.
- **16 Registered Checks:** Covers Project integrity, Render Output, Scene & Camera, Compositor, External Dependencies, and Environment. The registry is still a subset of the 50-check Revision 3 catalog.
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
2. Use the Python interpreter bundled with the target Blender version for Blender-specific smoke tests.
3. Run the standard-library regression suite: `python -m unittest discover -s tests -v`.
4. Zip the contents of the folder (not the folder itself) and install via "Install from Disk". No third-party Python packages are required by the extension or its unit tests.

## Usage

1. Open your `.blend` project.
2. Press `N` in the 3D Viewport to open the Sidebar.
3. Go to the **RDC** tab.
4. Select your **Delivery Profile**.
5. Choose the **Audit Scope** (Full Audit or specific modules).
6. Click **Run Audit**.
7. Review the findings. Use the filter buttons to hide or show Errors, Warnings, and Info.

## Diagnostic Modules

RDC currently registers a subset of the Revision 3 checks across these modules:

- **Project (`PROJ`):** Saved state, filepath type, local file existence.
- **Render Output (`OUT`):** Output path validity, directory existence.
- **Scene & Camera (`SCENE`):** Active camera presence, render visibility.
- **Compositor (`COMP`):** Node tree state, Composite Output node presence.
- **External Dependencies (`EXT`):** Missing still-image and UDIM tile files, packed-image state, MovieClip/movie-file availability, and the current frame path for supported image sequences.
- **Environment (`ENV`):** Blender version context.

## Compatibility

Target versions for validation:

- Blender 4.5 LTS
- Blender 5.2 LTS
- Blender 5.3

User runtime verification has been completed on Blender 5.2.3 LTS for product
increments 1.0.1 through 1.0.7, including P0 and P1-1 through P1-5 scenarios.
The current 1.0.8 P1-6 increment still requires its own Blender runtime smoke
test. Blender 4.5 LTS and 5.3 have not yet completed installation/runtime
verification. Compatibility is not considered confirmed for a target version
until the current release has passed installation and runtime tests there.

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

In 1.0.4, `RDC-EXT-001` inventories ordinary external `FILE` images referenced
directly by materials assigned to objects in the active scene, the active scene
World node tree, and the compositor tree when compositing is enabled. Objects
explicitly disabled for rendering are excluded. Orphan images and images used
only by other scenes are not inferred as active-scene dependencies.

At the 1.0.4 release boundary, packed, sequence, movie, and tiled image sources
were deliberately outside this check. P1-3 in 1.0.5 adds bounded support for
MovieClip/movie resources, current image-sequence frames, and external UDIM
tiles; see the following section.

Packed-image reporting is registered as `RDC-EXT-003`, matching Revision 3;
`RDC-EXT-002` remains the linked-library check and is not yet implemented.
Nested node groups, Geometry Nodes, linked asset graphs and node-connectivity
analysis are deferred to the complex dependency graph scope. When the same
normalized missing path is referenced from more than one supported context,
RDC emits one finding and preserves the references in `source_context` and
`evidence`.


## Movie, image-sequence and UDIM resource checks (1.0.5)

- `RDC-EXT-005` checks active-scene MovieClip references from `Scene.active_clip`, direct compositor clip properties, supported object constraints, and direct Image datablocks with `source=MOVIE`. MovieClip resources with `source=SEQUENCE` are reported as `UNVERIFIABLE` rather than testing a sequence template as one file.
- `RDC-EXT-010` checks the concrete current frame path resolved by `Image.filepath_from_user(image_user=...)` for supported `Image.source=SEQUENCE` references. It does not claim full sequence frame coverage.
- `RDC-EXT-001` checks external UDIM tile paths using Blender's `<UDIM>` and `<UVTILE>` substitution tokens. Generated and individually packed tiles are excluded; packed-tile metadata is evaluated per tile so external sibling tiles remain checked.
- Video Sequencer strip checks remain deferred to proposed `RDC-EXT-014` (1.x); complete sequence frame coverage remains `RDC-EXT-011` and is not included in this increment.


## Explicit path and filesystem outcomes (1.0.6)

Path resolution and filesystem availability are separate typed observations.
`PathResolver.resolve_detailed()` distinguishes resolved paths, empty paths,
unresolved bases, invalid values, and unsupported absolute-path syntax.
`FilesystemInspector.inspect_path()` distinguishes PRESENT, MISSING,
ACCESS_DENIED, and UNVERIFIABLE. Only explicit not-found results become
missing-resource findings; permission denial and other metadata errors remain
UNVERIFIABLE. RDC does not use `os.access()` to claim writeability and does not
create probe files or directories.

The 1.0.6 P1-4 increment updates `RDC-PROJ-003`, `RDC-OUT-003`, and the
resource availability path used by `RDC-EXT-001`, `RDC-EXT-005`, and
`RDC-EXT-010`. See `P1_4_FIX_REPORT.md` and
`INSTALL_AND_TEST_1.0.6.md` for the exact behavior and Blender smoke test.

### Windows network path classification (1.0.6)

Ambiguous network/share/device failures are reported as `UNVERIFIABLE`, not as confirmed missing resources. Explicit native Windows file-not-found (`winerror=2`) remains `MISSING`; explicit network access-denied codes remain `ACCESS_DENIED`. The native WinError is retained as the filesystem observation's `error_code`.


## Strict Core validation (1.0.7)

The 1.0.7 P1-5 increment makes Core result and context contracts reject
malformed data at construction boundaries. Check IDs must use canonical
`RDC-<MODULE>-NNN` syntax, and retired IDs remain rejected. Findings validate
enums, strings, booleans, and recursively JSON-compatible mapping payloads.
Check outcomes and executions enforce status/findings/error combinations. Audit
scopes validate kind, module and IDs. Audit and report timestamps must be
timezone-aware. Report summaries are derived from executions, immutable, and
any explicitly supplied summary must match the actual executions rather than
being silently overwritten. Policy contexts validate and freeze their tables.

Run the standard-library regression suite with
`python -m unittest discover -s tests -v`. The 1.0.7 Blender smoke test checks
these contracts using Python-only objects and reports the clean-project dirty
state; it does not create or alter Blender datablocks.


## Finding traceability (1.0.8)

Every diagnostic finding now carries versioned `evidence` and `source_context`
payloads (`schema_version: 1`). Evidence must include a non-empty `observation`
that states what was directly observed; check-specific facts retain stable JSON
values. Source context identifies the inspected origin module, owner type/name
when available, property path, and supported scene/compositor references.
Unknown owner identities remain null or absent from reference lists; RDC does
not invent object names or paths.

The Core rejects empty or unversioned evidence and unstructured source context.
Both payloads are recursively frozen before entering an audit report. External
resource findings preserve aggregated references, including compositor
provenance, and identify target dependencies. The N-panel now presents a
compact Evidence & Source section for each finding, including known source
modules, owner/property context, reference details and selected evidence facts,
while avoiding a second display of raw absolute path identities.

Run `python -m unittest discover -s tests -v` for the standard-library suite.
Run `tools/blender_p1_6_traceability_smoke_test.py` inside an installed Blender
session to check payload validation, runtime display data, and clean-project
state.
