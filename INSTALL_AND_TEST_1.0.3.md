# RDC 1.0.3 — Install and P1-1 UI Test

## Install

1. Disable and remove the previously installed RDC build from Blender Extensions.
2. Restart Blender completely.
3. Install `render_delivery_check_1.0.3_P1_1.zip` using **Install from Disk**.
4. Enable Render Delivery Check.
5. Open a `.blend` file. The UI state is session-only and is reset when the extension is reloaded.

## Visual status test

The package includes `tools/blender_p1_1_ui_status_smoke_test.py`.

Run it from Blender's Python Console after enabling the extension. The script creates a synthetic report only in the RDC Python runtime state; it does not run the real diagnostic checks or modify Blender datablocks.

Example console command (adjust the path to the extracted package):

```python
p = r"D:\\path\\to\\render_delivery_check\\tools\\blender_p1_1_ui_status_smoke_test.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

Then open **3D Viewport → N-panel → RDC**. The panel should show:

- Execution counters: Executed, Passed, With findings, Skipped, Unverifiable, Execution errors.
- Separate finding severity counts: Errors, Warnings, Information.
- Per-check rows for `WITH_FINDINGS`, `SKIPPED`, `UNVERIFIABLE`, and `EXECUTION_ERROR`.
- An execution-error string with common absolute local path forms redacted.
- One Information finding and one Warning finding, both visible by default.

Turn off the **Information** filter. The synthetic Information finding should disappear while the Warning finding remains. Turn it back on to restore the Information row.

The synthetic report remains in the add-on's Python runtime memory until another audit is run or the extension is reloaded. It is not written to the `.blend` file.

## Expected synthetic status counts

- Executed: 5
- Passed: 1
- With findings: 2
- Skipped: 1
- Unverifiable: 1
- Execution errors: 1
- Errors: 0
- Warnings: 1
- Information: 1

## Notes

This is a UI presentation test, not a test of the underlying diagnostic check conditions. Restore a normal audit by clicking **Run Audit** or reloading the extension.
