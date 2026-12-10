# Install and Test — RDC 1.1.0

## Install

1. In Blender, open **Edit → Preferences → Get Extensions**.
2. Disable the previously installed Render Delivery Check extension.
3. Choose **Install from Disk** and select `render_delivery_check_1.1.0_output_constraints_wave_e.zip`.
4. Enable Render Delivery Check.
5. Open a saved test `.blend` file.
6. Use **File → Revert** to reload the saved file and establish a clean baseline.
7. In the Python Console, run `bpy.data.is_dirty` and confirm it returns `False`.

## Runtime smoke test

Run this command in Blender's Python Console (adjust the path):

```python
p = r"D:\Path\To\RDC_Blender_P1_13_Output_Constraints_Smoke_Test_1.1.0.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

The smoke test runs all 42 registered checks, validates the active scene's output-format adapter and `RDC-OUT-009`, and checks scene/resource/compositor snapshots before and after the audit. It does not change scene settings, write files, render, bake, or invoke `bpy.ops`.

Expected top-level result: `PASS`. If the baseline is dirty before the audit, reload the saved file with **File → Revert** and rerun. Do not interpret a dirty starting file as evidence that the audit modified it. Execution errors are not acceptable.

## Compatibility

Runtime target: Blender 5.2.3 LTS. Blender 4.5 LTS and Blender 5.3 have not been runtime-verified for this build.
