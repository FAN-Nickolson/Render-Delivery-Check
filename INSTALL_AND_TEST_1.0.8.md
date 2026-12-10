# Install and Test — Render Delivery Check 1.0.8

## Purpose

This build contains the P1-6 finding evidence and source-context contracts. The Blender smoke test checks payload validation and runtime UI projection using synthetic Python report data. It does not create or modify Blender datablocks, render, bake, or write project files.

## Install

1. Disable and remove the previous RDC development build from Blender Preferences > Get Extensions.
2. Restart Blender completely.
3. Install `render_delivery_check_1.0.8_P1_6.zip` using Install from Disk.
4. Enable Render Delivery Check.
5. Open a saved clean test `.blend` file.
6. Use File > Revert to restore its saved state.

## Run the smoke test

Save `tools/blender_p1_6_traceability_smoke_test.py` outside the `.blend` file. Run it as the first Python Console command after File > Revert, substituting the actual path:

```python
exec(compile(open(r"D:\PATH\TO\blender_p1_6_traceability_smoke_test.py", encoding="utf-8").read(), "RDC_P1_6_Test", "exec"))
```

## Expected result

- Every named case has `pass: true`.
- `failed_cases` is an empty list.
- `errors` is an empty list.
- `baseline_dirty` is `false`.
- `final_dirty` is `false`.
- `read_only_observation` is `unchanged_clean_baseline`.
- `result` is `PASS`.

The test checks:

- versioned evidence and non-empty observation;
- versioned source context and source module markers;
- preservation of both scene and compositor references;
- display of aggregated source modules and resource-specific reference details;
- `target_dependency` propagation;
- runtime UI model preservation of evidence/source details;
- absence of raw absolute path identity from the evidence-panel lines;
- rejection of unversioned evidence and unstructured source context.

## Manual UI inspection

After the script returns, open 3D Viewport > N-panel > RDC. Run a normal audit that produces at least one finding. Expand its `Evidence & Source` section and confirm that the observed condition, source modules, owner, property path and known resource-reference details are readable. The synthetic smoke test validates the runtime UI model; it does not replace visual inspection of the N-panel.

## Compatibility status

The current 1.0.8 increment has not yet been runtime-tested by the user in Blender. Earlier product increments through 1.0.7 were tested on Blender 5.2.3 LTS. Blender 4.5 LTS and 5.3 remain unverified.
