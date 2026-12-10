# Install and Test — RDC 1.0.12

## Install

1. Disable and remove the previously installed RDC build.
2. Restart Blender.
3. Open **Edit → Preferences → Get Extensions → Install from Disk**.
4. Select `render_delivery_check_1.0.12_wave_c_external.zip` and enable the extension.
5. Reopen a saved, clean `.blend` file. Use **File → Revert** if needed to restore the saved baseline.

## Runtime smoke test — Blender 5.2.3 LTS

Save `tools/blender_p1_11_external_wave_c_smoke_test.py` outside the extension directory. After reopening the clean test project, run it as the first command in Blender's Python Console:

```python
exec(compile(open(r"D:\PATH\TO\blender_p1_11_external_wave_c_smoke_test.py", encoding="utf-8").read(), "RDC_Wave_C_Test", "exec"))
```

The test:

- verifies the 38-check registry (19 MVP + 19 additional 1.0);
- checks all five Wave C check registrations and canonical read-only markers;
- calls the five Wave C resource inventory adapters and validates their typed tuple-or-`None` contracts;
- checks packed-resource count as a non-negative integer or `None` when the inventory cannot be established;
- runs all 38 registered checks through the Core Runner;
- validates execution status, Evidence, Source Context, and English message formatting;
- compares supported resource inventories before and after the audit;
- compares an active-scene snapshot and `bpy.data.is_dirty` before/after the audit.

Expected top-level values:

```text
registered_check_count: 38
registered_mvp_check_count: 19
registered_additional_1_0_count: 19
failed_cases: []
errors: []
baseline_dirty: false
final_dirty: false
scene_snapshot_unchanged: true
result: PASS
```

Resource counts and individual check statuses depend on the currently open project. `UNVERIFIABLE`, `SKIPPED`, or `WITH_FINDINGS` can be valid outcomes. The smoke test must not require a particular external resource to exist.

## Wave C scope and limitations

- Sound files are inventoried from visible Speaker objects and unmuted Sound strips in the supported active-scene Sequencer inventory. Packed sounds are handled by `RDC-EXT-003`.
- External font paths are read from regular, bold, italic, and bold-italic slots on visible Text objects. Packed fonts and empty-path built-in fonts are excluded from external missing-file checks.
- Cache paths include supported CacheFile references on visible modifiers and non-muted constraints; explicitly baked external PointCache references on modifiers, domain settings, particle systems, Dynamic Paint surfaces, and enabled Rigid Body World; and baked Fluid Domain cache directories. Unknown bake/storage states are `UNVERIFIABLE`.
- Volume files are inventoried from visible Volume objects. Packed volumes are excluded. Volume sequences are not expanded in this check.
- Image Sequence frame coverage requires one contiguous `#` token, a readable positive frame duration, and a readable frame offset. Coverage above 10,000 frames or unsupported templates are `UNVERIFIABLE`.
- CacheFile sequences and unsupported simulation graph owners are not expanded. Nested node-group and Geometry Nodes traversal remains deferred.

## Compatibility

This build's smoke test targets Blender 5.2.3 LTS first. Blender 4.5 LTS and Blender 5.3 require separate runtime runs and must remain marked unverified until those tests pass.
