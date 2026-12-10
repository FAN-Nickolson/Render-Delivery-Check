# Render Delivery Check (RDC)

**Read-only scene delivery diagnostics for Blender.**

Render Delivery Check is a read-only Blender Extension designed to audit `.blend` projects before they are sent to a render farm or another workstation. It identifies missing textures, absolute paths, missing cameras, and other common reasons why a render might fail on a remote machine.

## Features

- **Read-Only Guarantee:** RDC does not modify scene data, objects, materials, or project files. UI controls are backed by Python runtime memory and do not write their values to Blender ID properties.
- **Profile-Aware:** Choose how strict the audit should be:
  - *Local Workstation:* Ideal for local renders.
  - *Network Render Farm:* Flags absolute paths and missing network resources.
  - *Portable Project:* Ensures everything is packed or relative.
- **22 Registered Checks:** All 19 Revision 3 MVP checks are registered, plus three additional 1.0 checks (`RDC-PROJ-003`, `RDC-EXT-005`, and `RDC-EXT-010`). The full Revision 3 catalog contains 50 checks; the remaining 1.0 and 1.x checks are not all implemented in this increment.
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
7. Review findings, execution statuses, and the Evidence & Source section. Use the filter buttons to hide or show Errors, Warnings, and Information.

## Diagnostic Modules

The 1.0.9 registry contains all 19 MVP checks and three additional 1.0 checks:

- **Project (`PROJ`):** Saved state, filepath form, saved project path availability, and project-root context for Blender-relative paths.
- **Render Output (`OUT`):** Output path configuration/type, directory availability, and core image format settings.
- **Scene & Camera (`SCENE`):** Active scene, assigned camera, camera object type/data, and direct camera render visibility.
- **Compositor (`COMP`):** Enabled state, version-specific node-tree availability, and Composite output presence.
- **External Dependencies (`EXT`):** Missing still-image/UDIM files, linked library availability, packed image state, supported dependency usage classification, MovieClip availability, and current-frame Image Sequence availability.
- **Environment (`ENV`):** Saved-file Blender version/build and locally observable render-engine availability.

The 1.0.9 implementation deliberately keeps its inventory bounded. Nested node groups, Geometry Nodes, Video Sequencer strip availability, full image-sequence frame coverage, and other complex resource graphs are deferred or outside the 19-check MVP scope. A bounded `UNUSED` classification means no supported reference was found in the declared analysis scope; it is not proof that no external workflow uses the resource.

## Compatibility

Target versions for validation:

- Blender 4.5 LTS
- Blender 5.2 LTS
- Blender 5.3

User runtime verification has been completed on Blender 5.2.3 LTS for increments
1.0.1 through 1.0.8, including P0 and P1-1 through P1-6. The current 1.0.9
P1-7 increment requires its own Blender runtime smoke test. Blender 4.5 LTS
and 5.3 have not yet completed installation/runtime verification. Compatibility
is not considered confirmed for a target version until the current release has
passed installation and runtime tests there.

## P1-7 MVP completion (1.0.9)

The 1.0.9 increment registers all 19 MVP IDs defined by Revision 3, plus three
previously implemented 1.0 checks, for 22 registered checks total. The six newly
implemented MVP checks are:

- `RDC-PROJ-004` — project-root availability for Blender-relative path resolution.
- `RDC-OUT-004` — core output image-format settings.
- `RDC-COMP-002` — compositor node-tree availability when compositing is enabled.
- `RDC-EXT-002` — linked-library availability, limited to confirmed active/indirect dependencies.
- `RDC-EXT-004` — bounded resource usage classification (`ACTIVE`, `INDIRECT`, `INACTIVE`, `UNUSED`, `UNKNOWN`).
- `RDC-ENV-002` — locally observable render-engine availability only; target-machine availability is not assessed.

For `RDC-EXT-004`, image references are directly inspected in materials,
World, and enabled Compositor trees across scenes. Linked-library usage is
inspected through supported direct scene datablock relationships. Nested node
groups, Geometry Nodes, linked asset graphs, and other unsupported dependency
relationships are not traversed. Incomplete library scans are classified as
`UNKNOWN`; missing unknown resources are not described as confirmed active
render failures and are not checked on disk as though their active use had been
established.

`RDC-ENV-002` must not use `RenderSettings.engine` enum items as a live
availability registry. Blender 5.2 API documentation exposes a constrained
engine enum surface, while render engines can be registered separately. When
RDC cannot inspect a reliable local registry, the check reports
`UNVERIFIABLE`, not a false missing-engine error. Local engine availability
does not establish availability on another computer.

Run the standard-library regression suite with
`python -m unittest discover -s tests -v`. Run
`tools/blender_p1_7_mvp_completion_smoke_test.py` inside an installed Blender
session to check registry closure, inspection adapters, full 22-check execution,
traceability contracts, and clean-project state.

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

Packed-image reporting is registered as `RDC-EXT-003`, and linked-library
availability is implemented as `RDC-EXT-002` in 1.0.9. Nested node groups,
Geometry Nodes, linked asset graphs and node-connectivity analysis are deferred
to the complex dependency graph scope. When the same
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
