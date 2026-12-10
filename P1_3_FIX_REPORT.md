# RDC 1.0.5 — P1-3 resource availability and tiled-image support

**Build:** Render Delivery Check 1.0.5  
**Scope:** MovieClip/movie-file resources, Image source=SEQUENCE current-frame availability, and external UDIM tile files.  
**Baseline:** `render_delivery_check_1.0.4_P1_2.zip`

## Summary

This increment adds bounded checks and inventories for three resource cases that were explicitly excluded from the 1.0.4 ordinary `FILE` image inventory:

1. `RDC-EXT-005` checks active-scene MovieClip references.
2. `RDC-EXT-010` checks the current frame path for active-scene Image datablocks whose source is `SEQUENCE`.
3. `RDC-EXT-001` now also checks external UDIM `TILED` image tiles.

The implementation remains scene-scoped and does not scan global MovieClip or Image datablock collections to infer dependencies.

## Ownership and scope decisions

### Movie resources — `RDC-EXT-005`

Supported reference sources:
- `Scene.active_clip`;
- direct compositor nodes exposing a non-null `clip` property, when compositing is enabled and the node is not muted;
- active-scene object constraints exposing a non-null `clip` property;
- direct active-scene Image nodes with `Image.source == "MOVIE"`.

Resources are deduplicated by datablock identity during inventory and by normalized resolved path during availability evaluation. Movie paths that cannot be resolved are `UNVERIFIABLE`, not confirmed missing. A `MovieClip` with `source=SEQUENCE` is not treated as one file: because EXT-005 does not resolve its frame-specific file path, it is explicitly returned as `UNVERIFIABLE` with the unsupported resolution reason preserved in the finding.

Video Sequencer strips are intentionally not included. Revision 3 maps legacy `EXT-005 Video sequence strips` to proposed `RDC-EXT-014` (1.x), distinct from MovieClip datablocks.

### Image sequences — `RDC-EXT-010`

For direct active-scene Image nodes with `Image.source == "SEQUENCE"`, the inspector calls Blender's public `Image.filepath_from_user(image_user=...)` method to obtain the concrete path for the current ImageUser frame. It does not mutate ImageUser settings. If the API is unavailable or the path cannot be derived, the check returns `UNVERIFIABLE`.

This check verifies only the current concrete frame path. Full frame coverage across the configured scene/sequence range is the separate `RDC-EXT-011` catalog item and is not implemented in this increment.

### UDIM tiles — `RDC-EXT-001`

External `Image.source == "TILED"` references are handled by the existing missing-image owner. For each non-generated tile, the inventory expands Blender's documented filename tokens:
- `<UDIM>` to the tile's numeric ID;
- `<UVTILE>` to its `uN_vN` coordinate notation.

Generated tiles and individually packed tiles are excluded. `Image.packed_files` entries are mapped through their `tile_number`, so packing one tile does not suppress checks for external sibling tiles. If packed-tile metadata is incomplete, a tile collection is missing, or the filename template does not contain a supported token, the path is not guessed; the check returns `UNVERIFIABLE`.

## Catalog alignment correction

The previous build incorrectly assigned packed-image reporting to `RDC-EXT-002`. Revision 3 assigns `RDC-EXT-002` to Linked Library Availability and `RDC-EXT-003` to Packed Resource State. This build corrects the check decorator and registry mapping to `RDC-EXT-003`. `RDC-EXT-002` is left unregistered until linked-library availability is implemented.

## Validation performed

- 59 standard-library unit tests: PASS.
- Python source compilation: PASS.
- Blender Extension Manifest TOML parse: PASS.
- English message-key coverage for current checks: PASS.
- Registry IDs are unique and map to the External Dependencies module: PASS.
- ZIP CRC/integrity: PASS.
- Added `tools/blender_p1_3_resource_smoke_test.py` for an installed Blender session.

## Not yet verified

- This increment has not yet been run by the user in Blender 5.2.3.
- Runtime compatibility on Blender 4.5 LTS and 5.3 is not established.
- `RDC-EXT-011` image sequence frame coverage remains unimplemented.
- Video Sequencer strip availability remains deferred to proposed `RDC-EXT-014` (1.x).
- Linked library availability `RDC-EXT-002` is still not registered.

## Release position

This is a corrective development build for P1-3, not a final RDC 1.0 release.

## Official API references used

- Blender 5.2 `Image.filepath_from_user`: https://docs.blender.org/api/5.2/bpy.types.Image.html
- Blender 5.2 `MovieClip` filepath and direct reference API: https://docs.blender.org/api/5.2/bpy.types.MovieClip.html
- Blender 5.2 UDIM tile API: https://docs.blender.org/api/5.2/bpy.types.UDIMTile.html
- Blender 5.2 Image packed tile collection: https://docs.blender.org/api/5.2/bpy.types.Image.html
- Blender 5.2 UDIM token semantics: https://docs.blender.org/manual/en/5.2/modeling/meshes/uv/workflows/udims.html


## Blender smoke-test assertion correction (post 1.0.5 runtime run)

The first user-run Blender smoke test reported one failure in `udim_external_tiles_are_expanded`. Investigation showed that the product inventory correctly returned both UDIM fixtures present in that diagnostic: the two external `UDIMAlbedo` tiles and the un-packed external sibling tile from `PartiallyPackedUDIM`. The assertion incorrectly compared the complete two-image inventory with only the first image's two expected paths.

The product implementation was not changed. The smoke test now filters the focused expansion assertion to `UDIMAlbedo` and adds a separate aggregate assertion for all three expected external tile paths, preserving coverage of the partially packed image. This was a test-harness defect, not a product-code defect. The corrected Blender smoke test must be rerun by the user before P1-3 is accepted.

## Post-correction Blender runtime verification (user-run)

The corrected P1-3 Blender smoke test was run in Blender 5.2.3 LTS on a clean saved project. All 13 cases passed, including the corrected UDIM fixture assertions; `failed_cases` and `errors` were empty, and the read-only observation was `unchanged_clean_baseline` (`baseline_dirty=false`, `final_dirty=false`). The original failed UDIM assertion was a test-harness scope error; the corrected test verifies both the focused two-tile fixture and the aggregate external-tile inventory. P1-3 is accepted for the tested Blender 5.2.3 scenario.
