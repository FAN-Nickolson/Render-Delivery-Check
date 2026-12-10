# RDC Feature Completion Matrix — Build 1.0.10

**Basis:** Diagnostic Catalog Revision 3 and the 1.0.10 source tree prepared for Wave A.
**Assessment date:** 2026-12-07
**Status:** Implementation inventory; the current 1.0.10 Blender runtime smoke test is pending.

## Summary

| Catalog scope | Catalog entries | Implemented and registered | Remaining |
|---|---:|---:|---:|
| MVP | 19 | 19 | 0 |
| Additional 1.0 | 22 | 11 | 11 |
| Deferred 1.x | 9 | 0 | 9 (deferred by design) |
| **Total** | **50** | **30** | **20** |

The 20 not implemented in this build consist of 11 additional 1.0 checks not yet developed and 9 checks intentionally deferred to 1.x.

## Wave A implementation

| ID | Check | Implementation | Verification state |
|---|---|---|---|
| `RDC-OUT-005` | Output path outside project root | `checks/render_output.py::check_output_outside_project_root` | Automated tests passed; Blender runtime pending |
| `RDC-OUT-006` | Output filename pattern | `checks/render_output.py::check_output_filename_pattern` | Automated tests passed; Blender runtime pending |
| `RDC-OUT-007` | Output frame sequencing settings | `checks/render_output.py::check_output_frame_sequencing` | Automated tests passed; Blender runtime pending |
| `RDC-OUT-008` | Output extension consistency | `checks/render_output.py::check_output_extension_consistency` | Automated tests passed; Blender runtime pending |
| `RDC-SCENE-004` | Scene render engine | `checks/scene_camera.py::check_scene_render_engine` | Automated tests passed; Blender runtime pending |
| `RDC-SCENE-005` | Scene frame range | `checks/scene_camera.py::check_scene_frame_range` | Automated tests passed; Blender runtime pending |
| `RDC-SCENE-006` | View layer availability | `checks/scene_camera.py::check_view_layer_availability` | Automated tests passed; Blender runtime pending |
| `RDC-SCENE-007` | Render resolution sanity | `checks/scene_camera.py::check_render_resolution_sanity` | Automated tests passed; Blender runtime pending |

## Runtime evidence interpretation

- The previous 1.0.9 build was tested by the user in Blender 5.2.3 LTS with all 22 registered checks, 19 MVP IDs, zero execution errors, and an unchanged clean-project state.
- The eight new Wave A checks are not yet user-runtime-tested in build 1.0.10. Their current evidence is standard-library tests, syntax/static checks, and a supplied Blender smoke test.
- Blender 4.5 LTS and 5.3 remain unverified for this build.
- `SKIPPED` and `UNVERIFIABLE` are valid execution outcomes, not missing implementations.

## Full 50-ID matrix

| ID | Check | Scope | Implementation | Registry | Blender runtime status |
|---|---|---:|---|---|---|
| `RDC-PROJ-001` | Project saved state | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-PROJ-002` | Project filepath | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-PROJ-003` | Saved project path availability | 1.0 | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-PROJ-004` | Relative path resolution context | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-PROJ-005` | Project identity context | 1.x | Deferred | N/A | Deferred |
| `RDC-OUT-001` | Output path configured | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-OUT-002` | Output path type | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-OUT-003` | Output directory availability | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-OUT-004` | Output format configuration | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-OUT-005` | Output path outside project root | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-OUT-006` | Output filename pattern | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-OUT-007` | Output frame sequencing settings | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-OUT-008` | Output extension consistency | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-OUT-009` | Format-specific output constraints | 1.x | Deferred | N/A | Deferred |
| `RDC-SCENE-001` | Active scene available | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-SCENE-002` | Active scene render camera | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-SCENE-003` | Camera object validity | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-SCENE-004` | Scene render engine | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-SCENE-005` | Scene frame range | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-SCENE-006` | View layer availability | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-SCENE-007` | Render resolution sanity | 1.0 | Yes | Yes | Pending current 1.0.10 smoke |
| `RDC-SCENE-008` | Render visibility context | 1.x | Deferred | N/A | Deferred |
| `RDC-COMP-001` | Compositor enabled state | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-COMP-002` | Compositor node-tree availability | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-COMP-003` | Composite output node | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-COMP-004` | Render Layers source | 1.0 | No | No | Not run |
| `RDC-COMP-005` | Basic output-chain connectivity | 1.0 | No | No | Not run |
| `RDC-COMP-006` | Composite output node state | 1.0 | No | No | Not run |
| `RDC-COMP-007` | Deep compositor dependency graph | 1.x | Deferred | N/A | Deferred |
| `RDC-EXT-001` | Missing image files | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-002` | Linked library availability | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-003` | Packed resource state | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-004` | Dependency usage classification | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-005` | Movie clip availability | 1.0 | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-006` | Sound resource availability | 1.0 | No | No | Not run |
| `RDC-EXT-007` | Font resource availability | 1.0 | No | No | Not run |
| `RDC-EXT-008` | Cache and simulation resource paths | 1.0 | No | No | Not run |
| `RDC-EXT-009` | Volume resource availability | 1.0 | No | No | Not run |
| `RDC-EXT-010` | Image sequence availability | 1.0 | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-EXT-011` | Image sequence frame coverage | 1.0 | No | No | Not run |
| `RDC-EXT-012` | Complex dependency graph traversal | 1.x | Deferred | N/A | Deferred |
| `RDC-EXT-013` | External script and executable references | 1.x | Deferred | N/A | Deferred |
| `RDC-ENV-001` | Blender version and build | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-ENV-002` | Local render-engine availability | MVP | Yes | Yes | Prior 1.0.9 Blender 5.2.3 runtime; current regression pending |
| `RDC-ENV-003` | OCIO configuration | 1.0 | No | No | Not run |
| `RDC-ENV-004` | Platform context | 1.0 | No | No | Not run |
| `RDC-ENV-005` | Color-management settings context | 1.0 | No | No | Not run |
| `RDC-ENV-006` | Relevant environment variables | 1.x | Deferred | N/A | Deferred |
| `RDC-ENV-007` | External application dependencies | 1.x | Deferred | N/A | Deferred |
| `RDC-ENV-008` | Font environment context | 1.x | Deferred | N/A | Deferred |

## Detailed implemented registry inventory

| ID | Implemented function | Notes |
|---|---|---|
| `RDC-PROJ-001` | `checks/project.py::check_project_saved` | Registered; exercised by full 22-check Blender audit |
| `RDC-PROJ-002` | `checks/project.py::check_project_filepath` | Registered; exercised by full 22-check Blender audit |
| `RDC-PROJ-003` | `checks/project.py::check_saved_project_path` | Registered; exercised by full 22-check Blender audit |
| `RDC-PROJ-004` | `checks/project.py::check_project_relative_path_context` | Registered; exercised by full 22-check Blender audit |
| `RDC-OUT-001` | `checks/render_output.py::check_output_path_defined` | Registered; exercised by full 22-check Blender audit |
| `RDC-OUT-002` | `checks/render_output.py::check_output_path_type` | Registered; exercised by full 22-check Blender audit |
| `RDC-OUT-003` | `checks/render_output.py::check_output_dir_exists` | Registered; exercised by full 22-check Blender audit |
| `RDC-OUT-004` | `checks/render_output.py::check_output_format_configuration` | Registered; exercised by full 22-check Blender audit |
| `RDC-OUT-005` | `checks/render_output.py::check_output_outside_project_root` | Implemented; path comparison is normalized/structural and does not traverse symlink targets. |
| `RDC-OUT-006` | `checks/render_output.py::check_output_filename_pattern` | Implemented; distinguishes directory-only paths and reports explicit hash padding and uses movie-format state when available; unknown numbering semantics are not guessed. |
| `RDC-OUT-007` | `checks/render_output.py::check_output_frame_sequencing` | Implemented; owns frame step/FPS/numbering only. Zero step and unavailable numbering semantics are UNVERIFIABLE. |
| `RDC-OUT-008` | `checks/render_output.py::check_output_extension_consistency` | Implemented; compares explicit suffix with Blender-resolved extension; no explicit suffix is not automatically a mismatch. |
| `RDC-SCENE-001` | `checks/scene_camera.py::check_scene_available` | Registered; exercised by full 22-check Blender audit |
| `RDC-SCENE-002` | `checks/scene_camera.py::check_scene_camera` | Registered; exercised by full 22-check Blender audit |
| `RDC-SCENE-003` | `checks/scene_camera.py::check_camera_validity` | Registered; exercised by full 22-check Blender audit |
| `RDC-SCENE-004` | `checks/scene_camera.py::check_scene_render_engine` | Implemented; reports configured engine only and makes no target-machine availability claim. |
| `RDC-SCENE-005` | `checks/scene_camera.py::check_scene_frame_range` | Implemented; validates frame_start/frame_end only. Frame step remains owned by OUT-007. |
| `RDC-SCENE-006` | `checks/scene_camera.py::check_view_layer_availability` | Implemented; malformed or unreadable inventory is UNVERIFIABLE rather than a false missing-layer error. |
| `RDC-SCENE-007` | `checks/scene_camera.py::check_render_resolution_sanity` | Implemented; checks positive dimensions and percentage without inventing an arbitrary upper limit. |
| `RDC-COMP-001` | `checks/compositor.py::check_compositor_enabled` | Registered; exercised; sample audit status PASSED |
| `RDC-COMP-002` | `checks/compositor.py::check_compositor_tree_availability` | Registered; exercised; sample audit status SKIPPED when compositor context is absent |
| `RDC-COMP-003` | `checks/compositor.py::check_composite_output` | Registered; exercised; sample audit status SKIPPED when compositor context is absent |
| `RDC-EXT-001` | `checks/external_dependencies.py::check_missing_images` | Registered; exercised by full 22-check Blender audit |
| `RDC-EXT-002` | `checks/external_dependencies.py::check_linked_library_availability` | Registered; exercised by full 22-check Blender audit |
| `RDC-EXT-003` | `checks/external_dependencies.py::check_packed_images` | Registered; exercised by full 22-check Blender audit |
| `RDC-EXT-004` | `checks/external_dependencies.py::check_dependency_usage_classification` | Registered; exercised by full 22-check Blender audit |
| `RDC-EXT-005` | `checks/external_dependencies.py::check_movie_clip_availability` | Registered; exercised by full 22-check Blender audit; P1-3 smoke tests passed |
| `RDC-EXT-010` | `checks/external_dependencies.py::check_image_sequence_availability` | Registered; exercised by full 22-check Blender audit; P1-3 smoke tests passed |
| `RDC-ENV-001` | `checks/environment.py::check_blender_version` | Registered; exercised by full 22-check Blender audit |
| `RDC-ENV-002` | `checks/environment.py::check_local_render_engine_availability` | Registered; exercised; conservative UNVERIFIABLE path confirmed |

## Remaining 11 additional 1.0 checks

| Proposed wave | ID | Check |
|---|---|---|
| Wave D — Compositor graph | `RDC-COMP-004` | Render Layers source |
| Wave D — Compositor graph | `RDC-COMP-005` | Basic output-chain connectivity |
| Wave D — Compositor graph | `RDC-COMP-006` | Composite output node state |
| Wave C — External resources | `RDC-EXT-006` | Sound resource availability |
| Wave C — External resources | `RDC-EXT-007` | Font resource availability |
| Wave C — External resources | `RDC-EXT-008` | Cache and simulation resource paths |
| Wave C — External resources | `RDC-EXT-009` | Volume resource availability |
| Wave C — External resources | `RDC-EXT-011` | Image sequence frame coverage |
| Wave B — Environment context | `RDC-ENV-003` | OCIO configuration |
| Wave B — Environment context | `RDC-ENV-004` | Platform context |
| Wave B — Environment context | `RDC-ENV-005` | Color-management settings context |

## Proposed next sequence

1. **Wave B (3 checks):** `RDC-ENV-003` through `RDC-ENV-005`. Keep local configuration evidence separate from target-machine availability.
2. **Wave C (5 checks):** `RDC-EXT-006` through `RDC-EXT-009`, plus `RDC-EXT-011`. Reuse typed path/filesystem outcomes and preserve `UNKNOWN` usage where active dependency cannot be proven.
3. **Wave D (3 checks):** `RDC-COMP-004` through `RDC-COMP-006`. Use bounded traversal; keep nested node groups and external resource ownership outside the compositor checks.

## Release gates

- Every check ID must match the Revision 3 catalog and registry exactly.
- Checks remain profile-independent; profile policy is downstream.
- Read-only markers, status semantics, versioned evidence, and truthful source context are mandatory.
- Positive, negative, and relevant `UNVERIFIABLE` branches require tests.
- Blender runtime tests are required for the current build before acceptance; 4.5 LTS and 5.3 remain separate compatibility gates.

## Limitations

The catalog remains Revision 3 Draft for approval. This matrix records implementation and evidence; it is not release approval and does not certify Blender 4.5 or 5.3 compatibility.
