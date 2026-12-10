# RDC 1.0.5 — P1-3 Blender smoke-test correction

The first Blender 5.2.3 run reported 11 passed cases and one failed case, `udim_external_tiles_are_expanded`. The implementation was not at fault.

The fixture contains two TILED images:

- `UDIMAlbedo`: external tiles 1001 and 1002, plus generated tile 1003.
- `PartiallyPackedUDIM`: packed tile 1001 and an external sibling tile 1002.

The original assertion compared the complete `tiled_images()` result against only the two paths belonging to `UDIMAlbedo`. The correct aggregate result contains three paths because the external sibling tile from `PartiallyPackedUDIM` must remain visible.

The corrected diagnostic now:

1. Filters the `udim_external_tiles_are_expanded` assertion to resources named `UDIMAlbedo [tile ...]` and expects exactly its two external paths.
2. Adds `all_tiled_image_fixtures_are_inventoried`, expecting all three external paths across both fixtures.
3. Retains the independent packed-tile assertion.

No runtime/product code was modified. The user must rerun the corrected smoke test in Blender before P1-3 is marked accepted.
