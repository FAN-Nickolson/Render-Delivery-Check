# Install and Test — RDC 1.0.11

## Build scope

RDC 1.0.11 adds Environment Wave B:

- `RDC-ENV-003` — OCIO configuration context.
- `RDC-ENV-004` — local platform context.
- `RDC-ENV-005` — color-management settings context.

The registry contains 33 checks: 19 MVP and 14 additional 1.0 checks. This build has passed the standard-library unit suite and static/package checks. Blender runtime verification for the 1.0.11 build is pending.

## Install

1. Disable and remove the previously installed RDC version.
2. Restart Blender.
3. Open **Edit → Preferences → Get Extensions → Install from Disk**.
4. Select `render_delivery_check_1.0.11_wave_b_environment.zip` and enable the extension.
5. Open a previously saved clean test `.blend` file.
6. Use **File → Revert** to restore the clean saved state.
7. Do not run preliminary console commands. Run the smoke test as the first Python Console command.

## Blender runtime smoke test

Copy `tools/blender_p1_9_environment_wave_b_smoke_test.py` to a convenient location and run it in Blender's Python Console:

```python
exec(compile(open(r"C:\Path\To\blender_p1_9_environment_wave_b_smoke_test.py", encoding="utf-8").read(), "RDC_P1_9_Environment_Wave_B", "exec"))
```

Replace the example path with the actual path to the script.

Expected high-level results:

- 33 registered checks: 19 MVP plus 14 additional 1.0.
- All 33 checks receive executions in Full Audit.
- No `EXECUTION_ERROR` results.
- Every finding has versioned Evidence and Source Context.
- Runtime message and recommendation keys exist and format.
- `scene_snapshot_unchanged` is true.
- `baseline_dirty` and `final_dirty` are false.
- `result` is `PASS`.

`RDC-ENV-003` may legitimately be `UNVERIFIABLE` when the active OCIO source is not exposed by the running Blender API. `RDC-ENV-004` is a local context report only. `RDC-ENV-005` may be `UNVERIFIABLE` if local enum introspection is unavailable. None of these checks may claim target-machine availability.

## Manual UI check

After the smoke test:

1. Run **Full Audit** in the RDC panel.
2. Confirm the Environment group shows the three new checks.
3. Expand their findings and inspect Evidence & Source.
4. Confirm OCIO raw configuration paths are not repeated in Evidence or Source Context.
5. Confirm platform findings describe the local OS/build only.
6. Confirm color-management enum recognition is described as local recognition, not target compatibility.

## Compatibility status

The user's previous runtime tests cover RDC 1.0.10 and earlier on Blender 5.2.3 LTS. RDC 1.0.11 must pass this smoke test before its new Environment checks are considered runtime-verified. Blender 4.5 LTS and Blender 5.3 remain unverified for the current build.
