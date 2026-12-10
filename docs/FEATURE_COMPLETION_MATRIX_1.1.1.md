# RDC Feature Completion Matrix — Build 1.1.1

Catalog revision: **3**

| Metric | Count |
|---|---:|
| Catalog entries | 50 |
| MVP | 19 |
| Additional 1.0 | 22 |
| Additional 1.x implemented | 2 |
| Deferred 1.x | 7 |
| Implemented and registered | 43 |
| Remaining additional 1.0 | 0 |

## Current status

- Build 1.1.1 registers 43 checks: 19 MVP, 22 additional 1.0, and two additional 1.x checks. Seven checks remain deferred to later 1.x work.
- Wave D adds RDC-COMP-004 Render Layers source, RDC-COMP-005 Basic output-chain connectivity, and RDC-COMP-006 Composite output node state.
- The full 1.1.1 registry smoke test passed in Blender 5.2.3 LTS: 43 checks invoked, 39 executed, four expected skips, zero execution errors, and all 35 smoke-test cases passed.
- The Wave F visibility check and Wave E output-constraints check were exercised in the full runtime audit. Wave D graph-specific checks were correctly skipped because the test scene had no active compositor graph; the separate targeted compositor probe passed in Blender 5.2.3 LTS.
- Blender 4.5 LTS and Blender 5.3 remain unverified for build 1.1.1.

## Check-by-check inventory

| ID | Check | Scope | Implementation | Registry | Runtime |
|---|---|---|---|---|---|
| `RDC-PROJ-001` | Project saved state | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-PROJ-002` | Project filepath | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-PROJ-003` | Saved project path availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-PROJ-004` | Relative path resolution context | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-PROJ-005` | Project identity context | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-OUT-001` | Output path configured | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-002` | Output path type | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-003` | Output directory availability | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-004` | Output format configuration | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-005` | Output path outside project root | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-006` | Output filename pattern | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-007` | Output frame sequencing settings | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-008` | Output extension consistency | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-OUT-009` | Format-specific output constraints | 1.x | IMPLEMENTED_AND_REGISTERED | YES | Runtime exercised in the full 1.1.1 smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. |
| `RDC-SCENE-001` | Active scene available | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-002` | Active scene render camera | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-003` | Camera object validity | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-004` | Scene render engine | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-005` | Scene frame range | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-006` | View layer availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-007` | Render resolution sanity | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-SCENE-008` | Render visibility context | 1.x | IMPLEMENTED_AND_REGISTERED | YES | Runtime smoke test passed in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. |
| `RDC-COMP-001` | Compositor enabled state | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-COMP-002` | Compositor node-tree availability | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-COMP-003` | Composite output node | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-COMP-004` | Render Layers source | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Full audit correctly skipped graph-dependent execution when no active compositor graph was present; separate targeted compositor probe passed in Blender 5.2.3 LTS. |
| `RDC-COMP-005` | Basic output-chain connectivity | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Full audit correctly skipped graph-dependent execution when no active compositor graph was present; separate targeted compositor probe passed in Blender 5.2.3 LTS. |
| `RDC-COMP-006` | Composite output node state | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Full audit correctly skipped graph-dependent execution when no active compositor graph was present; separate targeted compositor probe passed in Blender 5.2.3 LTS. |
| `RDC-COMP-007` | Deep compositor dependency graph | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-EXT-001` | Missing image files | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-002` | Linked library availability | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-003` | Packed resource state | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-004` | Dependency usage classification | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-005` | Movie clip availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-006` | Sound resource availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-007` | Font resource availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-008` | Cache and simulation resource paths | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-009` | Volume resource availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-010` | Image sequence availability | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-011` | Image sequence frame coverage | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-EXT-012` | Complex dependency graph traversal | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-EXT-013` | External script and executable references | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-ENV-001` | Blender version and build | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-ENV-002` | Local render-engine availability | MVP | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-ENV-003` | OCIO configuration | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-ENV-004` | Platform context | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-ENV-005` | Color-management settings context | 1.0 | IMPLEMENTED_AND_REGISTERED | YES | Included in the full 1.1.1 runtime smoke test in Blender 5.2.3 LTS; see `VALIDATION_REPORT_1.1.1.json`. Individual findings are scene-dependent. |
| `RDC-ENV-006` | Relevant environment variables | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-ENV-007` | External application dependencies | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |
| `RDC-ENV-008` | Font environment context | 1.x | DEFERRED_1.x | NO (by design) | Deferred; not registered or runtime-tested. |

## Wave D implementation boundaries

### `RDC-COMP-004` — Render Layers source

- Inspects direct Render Layers nodes in the active compositor tree. If absent, reports INFORMATION because other source types may be intentional.
- Does not traverse nested node groups.

### `RDC-COMP-005` — Basic output-chain connectivity

- Starts from active Composite output nodes and traverses upstream direct links only.
- Traversal is capped at 256 visited nodes and 64 levels. Disconnected output inputs and muted upstream nodes are WARNING findings.
- If the graph cannot be read or exceeds bounds, the check is UNVERIFIABLE.

### `RDC-COMP-006` — Composite output node state

- Inspects mute state on legacy Composite outputs and active-output state on Blender 5.x NodeGroupOutput nodes where exposed.
- Reports muted or inactive outputs as WARNING. Unavailable state is UNVERIFIABLE.

## Ownership and read-only boundaries

- External resources referenced by compositor nodes remain owned by `RDC-EXT-*`; no duplicate missing-file findings are produced by the Compositor module.
- The checks do not modify nodes, links, mute flags, scene settings, or project files.
- `RDC-COMP-007` Deep compositor dependency graph remains deferred to 1.x.

## Compatibility

The 1.1.1 build has automated coverage for Wave F adapter semantics, including alternate collection paths, inherited exclusion, and bounded inventory. The full-registry runtime smoke test passed in Blender 5.2.3 LTS. Blender 4.5 LTS and 5.3 remain unverified.
