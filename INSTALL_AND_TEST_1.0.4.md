# RDC 1.0.4 — Install and P1-2 image inventory test

## Install

1. Disable and remove the previous RDC development build in Blender Preferences.
2. Restart Blender.
3. Install `render_delivery_check_1.0.4_P1_2.zip` with **Install from Disk**.
4. Enable Render Delivery Check.
5. Open a saved test `.blend` file. For a clean read-only baseline, reopen the
   file with **File > Revert** before running the test.

## P1-2 Blender smoke test

Run `tools/blender_p1_2_image_inventory_smoke_test.py` from Blender's Python
Console. The script uses plain Python fixture objects and does not create or
modify Blender datablocks, materials, images, scenes or files.

Example (replace the path with the actual location):

```python
p = r"D:\path\to\blender_p1_2_image_inventory_smoke_test.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

Expected result:

- `failed_cases` is empty;
- `errors` is empty;
- all cases have `pass: true`;
- `result` is `PASS` when `baseline_dirty` is false.

If `baseline_dirty` is true, the structural inventory cases can still be read,
but the read-only observation is **INCONCLUSIVE**. Reopen the saved file and
run the script as the first console command.

## What the test covers

- Orphaned images are not included.
- Only ordinary external `FILE` images are included in `RDC-EXT-001`.
- Packed, sequence and tiled image sources are excluded from this bounded check.
- Direct references from scene object materials, World and enabled Compositor
  are collected.
- A disabled compositor contributes no active-scene image references.
- Nested node groups remain outside the P1-2 scope.
- One normalized missing path produces one finding with aggregated contexts.
- Compositor references are retained in finding source context.
- The `.blend` dirty flag remains unchanged when the baseline is clean.
