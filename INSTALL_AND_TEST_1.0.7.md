# RDC 1.0.7 — Install and Test

## Install
1. Disable and remove the previously installed RDC development build.
2. Restart Blender.
3. Install `render_delivery_check_1.0.7_P1_5.zip` through Preferences → Get Extensions → Install from Disk.
4. Enable Render Delivery Check.

## Blender runtime smoke test
1. Open a saved test `.blend` that has been reverted to a clean state.
2. Do not execute intermediate Python Console commands.
3. Run the downloaded `blender_p1_5_core_validation_smoke_test.py` as the first console command:

```python
p = r"D:\path\to\blender_p1_5_core_validation_smoke_test.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

Expected result:
- `failed` cases: none (`errors: []`)
- core contract tests: all `pass: true`
- `baseline_dirty: false` and `final_dirty: false`
- `result: PASS`

The test uses Python-only objects and does not create or modify Blender datablocks, scenes, materials, files, or directories. If the baseline is already dirty, the result is INCONCLUSIVE; reopen/revert the saved test file and run the script as the first console command.

## Standard-library regression suite
From the extracted source root:

```shell
python -m unittest discover -s tests -v
```

No third-party test dependencies are required.
