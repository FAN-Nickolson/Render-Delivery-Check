# RDC 1.0.5 — Install and P1-3 resource test

## Install

1. Disable and remove the previous RDC development build in Blender Preferences.
2. Restart Blender.
3. Install `render_delivery_check_1.0.5_P1_3.zip` with **Install from Disk**.
4. Enable Render Delivery Check.
5. Open a saved test `.blend` file. For a clean read-only baseline, reopen it with **File > Revert** before running the test.

## P1-3 Blender smoke test

Run `tools/blender_p1_3_resource_smoke_test.py` from Blender's Python Console as the first command after reopening a clean saved test file. The script uses plain Python fixtures and does not create or modify Blender datablocks, scenes, materials, images, MovieClip datablocks, files, or directories.

The diagnostic includes two tiled-image fixtures: `UDIMAlbedo` and `PartiallyPackedUDIM`. The UDIM expansion assertion is scoped to the first image, while a separate aggregate-inventory assertion verifies that the external sibling tile from the partially packed second image is also retained. This avoids comparing the complete inventory of two images against the expected paths of only one image.

Example (replace the path with the actual location):

```python
p = r"D:\\path\\to\\blender_p1_3_resource_smoke_test.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

Expected result:

- `failed_cases` is empty;
- `errors` is empty;
- all cases have `pass: true`;
- `baseline_dirty` and `final_dirty` are both `false`;
- `result` is `PASS`.

If `baseline_dirty` is true, functional fixture results can still be inspected, but the read-only observation is **INCONCLUSIVE**. Reopen the saved file and run the script as the first console command.

## What the test covers

- `Image.source=SEQUENCE` is kept out of the still-image `RDC-EXT-001` inventory and resolved through the current ImageUser frame path for `RDC-EXT-010`.
- `Image.source=MOVIE` is included in Movie resource availability.
- `Scene.active_clip`, direct compositor clip references and supported object constraints are inventoried without scanning `bpy.data.movieclips` wholesale. A `MovieClip` whose `source` is `SEQUENCE` is returned as `UNVERIFIABLE` by EXT-005; the sequence template is not tested as if it were one concrete file, and the specific unsupported frame-resolution reason is included in the finding message arguments and source context.
- Video Sequencer strips are not treated as MovieClip datablocks; they remain deferred to proposed `RDC-EXT-014` (1.x).
- `<UDIM>` and `<UVTILE>` tile paths are expanded; generated tiles are excluded.
- Per-tile `Image.packed_files` metadata and `tile_number` exclude packed tiles without suppressing external sibling tiles. Incomplete packed tile mapping becomes `UNVERIFIABLE`.
- Missing UDIM tiles are reported by `RDC-EXT-001`; unsupported tile patterns are reported as UNVERIFIABLE rather than guessed.
- Movie paths are checked by `RDC-EXT-005`; current image-sequence frame paths are checked by `RDC-EXT-010`.
- The `.blend` dirty flag remains unchanged when the baseline is clean.

## Explicit limitations

- This increment does not implement full image-sequence frame-range coverage (`RDC-EXT-011`).
- It does not inspect Video Sequencer strip availability (`RDC-EXT-014`, proposed 1.x).
- It does not traverse nested node groups or Geometry Nodes (`RDC-EXT-012`).
- Compatibility of the new resource adapters with Blender 4.5 and 5.3 still requires actual runtime testing.
