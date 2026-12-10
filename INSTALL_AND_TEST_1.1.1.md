# Install and Test — RDC 1.1.1

## Install

1. In Blender 5.2.3 LTS, open **Edit → Preferences → Get Extensions** (or the installed extension management page).
2. Install the release ZIP `render_delivery_check_1.1.1_scene_visibility_wave_f_r2.zip` from disk.
3. Enable **Render Delivery Check**.
4. Reopen the intended `.blend` project before the full smoke test. The test records the initial `bpy.data.is_dirty` value and verifies that the audit preserves it; a pre-existing `True` value is reported but does not by itself invalidate the smoke test.

## Run the Wave F full-registry smoke test

Open Blender's Python Console and execute the script using the actual path where you saved it:

```python
p = r"D:\Path\To\blender_p1_14_scene_visibility_wave_f_smoke_test.py"
exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

The current Wave F r2 test executes all 43 registered checks and specifically probes `RDC-SCENE-008` against the active scene and active View Layer. It does not create datablocks, change visibility flags, write files, render, bake, or invoke `bpy.ops`.

## Expected result

- `result`: `PASS`
- `registered_check_count`: `43`
- `RDC-SCENE-008`: no execution error
- `scene_snapshot_unchanged`: `true`
- `audit_preserves_blend_dirty_state`: `true`
- `dirty_state_assessment`: either `CLEAN_STATE_PRESERVED` or `PREEXISTING_DIRTY_STATE_PRESERVED`
- `final_dirty` must equal `baseline_dirty`

A pre-existing dirty flag is not treated as an automatic inconclusive result. The test fails if the dirty flag changes during the audit. This is a session-state preservation check, not a complete content-integrity proof; the scene, compositor, and resource snapshots provide separate read-only regression evidence. Send the complete JSON console output back for review.

Blender 4.5 LTS and 5.3 are not yet runtime-verified for this build.


## Verified maintainer result

The project maintainer ran this test in Blender 5.2.3 LTS against `RDC_CLEAN_BASELINE_1_1_1.blend` on 2026-12-10. The result was `PASS`: 35/35 smoke-test cases passed, `failed_cases=[]`, `errors=[]`, and `execution_errors=0`. All 43 registered checks were invoked; 39 executed and four compositor checks were skipped because the scene had no active compositor graph. `baseline_dirty=true` and `final_dirty=true`, with `PREEXISTING_DIRTY_STATE_PRESERVED`.

The dirty-flag assertion verifies preservation of the pre-existing session state; it is not a content fingerprint or a standalone proof of project immutability. The test separately compares scene, compositor, and resource snapshots.
