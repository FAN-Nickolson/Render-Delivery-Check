# Install and Test — Render Delivery Check 1.0.9

## Install

1. Disable and remove the previously installed Render Delivery Check version.
2. Restart Blender.
3. Install `render_delivery_check_1.0.9_P1_7.zip` using **Edit → Preferences → Get Extensions → Install from Disk**.
4. Enable Render Delivery Check.
5. Open a saved test `.blend` file.
6. Use **File → Revert** to restore the saved clean state.
7. Do not run other console commands before the smoke test; the script captures the initial dirty flag as its first Blender data read.

## Run the Blender smoke test

The test file is `tools/blender_p1_7_mvp_completion_smoke_test.py`.

From Blender's Python Console, run it as a single command, replacing the path with the location where the ZIP contents were extracted:

```python
exec(compile(open(r"D:\Path\To\render_delivery_check\tools\blender_p1_7_mvp_completion_smoke_test.py", encoding="utf-8").read(), "RDC_P1_7_MVP_Test", "exec"))
```

## Expected results

- `registered_check_count`: `22`
- `registered_mvp_check_count`: `19`
- `failed_cases`: `[]`
- `errors`: `[]`
- no registered check has `EXECUTION_ERROR`
- every finding has Evidence and Source Context schema version 1
- `scene_snapshot_unchanged`: `true`
- `baseline_dirty`: `false`
- `final_dirty`: `false`
- `result`: `PASS`

`RDC-ENV-002` may return `UNVERIFIABLE` when Blender does not expose a reliable local render-engine registry. This is an accepted conservative outcome; it must not claim that the render engine is unavailable on the target worker.

The smoke test runs all registered checks against the active scene. It does not render, bake, create datablocks, write files, create directories, or probe write permissions.

## Compatibility status

This increment still requires actual runtime testing in Blender 5.2.3 LTS. Blender 4.5 LTS and 5.3 have not been tested for this increment. Target-version compatibility must not be marked confirmed until the current build passes installation and runtime tests on each target version.
