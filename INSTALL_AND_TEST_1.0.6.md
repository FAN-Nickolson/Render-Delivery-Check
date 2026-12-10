# RDC 1.0.6 — Install and P1-4 path semantics test

## Install

1. Disable and remove the previous development build of Render Delivery Check.
2. Restart Blender.
3. Install `render_delivery_check_1.0.6_P1_4.zip` with **Edit → Preferences → Get Extensions → Install from Disk**.
4. Enable Render Delivery Check.
5. Open a saved test `.blend` file, then use **File → Revert** to begin with a clean baseline.

## Unit tests

From the extracted source tree:

```bash
python -m unittest discover -s tests -v
```

The expected result for this build is 85 passing tests.

## Blender runtime smoke test

Save `tools/blender_p1_4_path_semantics_smoke_test.py` somewhere accessible to Blender. In the Blender Python Console, run it as the first command after reverting the saved test project:

```python
p = r"C:\path\to\blender_p1_4_path_semantics_smoke_test.py"; exec(compile(open(p, encoding="utf-8").read(), p, "exec"))
```

Expected report fields:

- `baseline_dirty: false`
- `final_dirty: false`
- `failed_cases: []`
- `errors: []`
- `result: PASS`

The Blender smoke script contains 15 cases. It uses plain Python fixtures for synthetic missing, permission-denied, generic I/O, and Windows network-path observations. It verifies that ambiguous Windows network/share errors are `UNVERIFIABLE`, not confirmed missing, and that the native WinError code is retained. It does not create files, directories, Blender datablocks, or change Scene settings. It also checks that the currently opened saved `.blend` is observed as a regular file.

## Scope notes

- `MISSING` means an explicit not-found result.
- `ACCESS_DENIED` means the OS explicitly denied metadata inspection. This is not a statement about write access.
- `UNVERIFIABLE` covers unresolved bases, invalid/unsupported path syntax, and other filesystem inspection errors.
- No `os.access()` writeability claim, temporary probe file, directory creation, or write operation is used.

Runtime testing on Blender 4.5 LTS and 5.3 remains separate from the current Blender 5.2.3 validation.
