# RDC 1.0.4 — P1-2 scene-scoped image dependency inventory

**Build:** Render Delivery Check 1.0.4  
**Scope:** P1-2 only — reduce false missing-image findings by inventorying supported image references from the active scene rather than scanning every image datablock.  
**Baseline:** `render_delivery_check_1.0.3_P1_1.zip`

## Summary

The previous `BlenderInspector.used_images()` implementation iterated all of
`bpy.data.images`. That included orphaned images and images referenced only by
other scenes, which could create missing-resource findings unrelated to the
active scene.

The 1.0.4 implementation now inventories direct image references in three
bounded active-scene contexts:

1. Material node trees assigned to objects in the active scene, except objects
   explicitly disabled for rendering.
2. The active scene World node tree when World nodes are enabled.
3. The active scene compositor tree when compositing is enabled.

The implementation preserves source references for each image and aggregates
multiple references to the same Image datablock. `RDC-EXT-001` also deduplicates
missing files by normalized resolved path, so multiple Image datablocks that
refer to the same missing file produce one finding.

## Changes

- Added immutable `ResourceReference` records to the read-only inspection model.
- Extended `ResourceId` with a tuple of source references.
- Removed the global `bpy.data.images` scan from `used_images()`.
- Added direct material, World and enabled-Compositor image discovery.
- Excluded render-hidden objects, packed images, non-`FILE` image sources and
  images with empty file paths from `RDC-EXT-001` inventory.
- Preserved compositor provenance in `DiagnosticFinding.source_context` with
  `module="compositor"` when a missing image is referenced by compositor nodes.
- Added image datablock names, source-reference count and normalized resolved
  path identity to finding evidence.
- Deduplicated by normalized resolved path and aggregated source references.

## Explicit scope boundaries

This P1-2 change does not claim complete dependency graph coverage.

- Nested node groups and Geometry Nodes are not traversed. The diagnostic
  catalog defers complex dependency graph traversal to `RDC-EXT-012`.
- Node connectivity/reachability is not evaluated; direct image node references
  in supported active-scene trees are inventoried.
- Image sources `SEQUENCE`, `MOVIE`, `TILED`, `GENERATED` and `VIEWER` are not
  included in this file-backed `FILE` inventory. Sequence/movie/tiled coverage
  is handled by later dedicated checks.
- Packed images are excluded from missing external-file findings and remain
  handled by the separate packed-resource check.
- Plain relative path resolution and unresolved-resource status are not changed
  here; those belong to the separate P1-4 path-semantics work.
- View-layer collection exclusion and linked asset graph analysis are not
  traversed by this bounded inventory.

## Validation performed

- 35 standard-library unit tests: PASS.
- New P1-2 tests cover orphaned/other-scene exclusion, packed and unsupported
  source exclusion, World and enabled-Compositor references, disabled
  compositor exclusion, explicit render-hidden object exclusion, shared image
  aggregation, bounded nested-group behavior, and missing-path deduplication.
- Python compilation, manifest TOML parsing and ZIP integrity checks are
  included in `VALIDATION_REPORT_1.0.4.json`.
- A Blender-runtime synthetic-fixture test is included at
  `tools/blender_p1_2_image_inventory_smoke_test.py`.

## Not yet verified

- The new P1-2 smoke test has not yet been run by the user in Blender 5.2.3 LTS.
- Runtime compatibility on Blender 4.5 LTS and 5.3 is not established by this
  build-only test suite.
- The real active-scene contents in the user's production `.blend` have not
  been inspected by this report.

## Release position

This is a corrective development build for P1-2, not a final RDC 1.0 release.

## Separate pre-existing catalog alignment issue

The current code maps `RDC-EXT-002` to packed-image reporting, while the
Revision 3 diagnostic catalog assigns `RDC-EXT-002` to linked-library
availability and `RDC-EXT-003` to packed-resource state. This mismatch predates
P1-2 and is not silently changed in this build because changing stable check IDs
requires a deliberate catalog/registry migration. It remains an open
specification-alignment item for the later catalog/remaining-MVP pass.


## Follow-up resolution in 1.0.5

The registry mismatch described above was corrected in 1.0.5: packed-image reporting is now registered as `RDC-EXT-003`, while `RDC-EXT-002` remains reserved for linked-library availability. This section is retained as historical context for the 1.0.4 build.

## Post-release Blender runtime verification (user-run)

The P1-2 Blender smoke test was subsequently run in Blender 5.2.3 LTS on a clean saved project. All 10 functional cases passed, `failed_cases` and `errors` were empty, and the read-only observation was `unchanged_clean_baseline` (`baseline_dirty=false`, `final_dirty=false`). P1-2 is accepted for the tested Blender 5.2.3 scenario.
