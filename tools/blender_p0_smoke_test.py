# SPDX-License-Identifier: GPL-3.0-or-later
"""Runtime-only UI-state smoke test for RDC 1.0.2.

Run from Blender's Python Console or Scripting workspace after enabling
RDC 1.0.2. The script verifies that reading and writing UI controls and
running audits do not change bpy.data.is_dirty or scene data.
"""

from __future__ import annotations

import json
import sys
import bpy


def _get_runtime_state_accessor():
    """Find the installed extension package under Blender's extension namespace."""
    suffix = "render_delivery_check.ui.runtime_state"
    for module_name, module in tuple(sys.modules.items()):
        if module_name == suffix or module_name.endswith("." + suffix):
            getter = getattr(module, "get_runtime_state", None)
            if callable(getter):
                return getter
    raise RuntimeError(
        "RDC runtime_state module is not loaded. Enable the Render Delivery Check extension first."
    )


MODULE_SCOPES = (
    "project",
    "render_output",
    "scene_camera",
    "compositor",
    "external_dependencies",
    "environment",
)


def _pointer(value):
    if value is None:
        return None
    try:
        return value.as_pointer()
    except Exception:
        return id(value)


def _scene_snapshot(scene):
    render = scene.render
    return {
        "scene_pointer": _pointer(scene),
        "scene_name": scene.name,
        "frame_current": scene.frame_current,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "frame_step": scene.frame_step,
        "camera_pointer": _pointer(scene.camera),
        "render_engine": render.engine,
        "output_filepath": render.filepath,
        "resolution": (render.resolution_x, render.resolution_y, render.resolution_percentage),
        "fps": (render.fps, render.fps_base),
        "use_compositing": getattr(render, "use_compositing", None),
        "view_layers": tuple(layer.name for layer in scene.view_layers),
        "objects": tuple((obj.name, _pointer(obj), obj.type) for obj in scene.objects),
        "materials": tuple((mat.name, _pointer(mat)) for mat in bpy.data.materials),
        "images": tuple((img.name, _pointer(img), img.filepath) for img in bpy.data.images),
    }


def run_smoke_test():
    report = {"blender_version": bpy.app.version_string, "checks": {}, "errors": []}
    context = bpy.context
    scene = context.scene
    wm = context.window_manager

    if scene is None:
        report["errors"].append("No active scene.")
        print(json.dumps(report, indent=2))
        return report

    # The baseline is captured before any RDC UI custom property is read.
    dirty_before = bool(getattr(bpy.data, "is_dirty", False))
    scene_property_registered = hasattr(bpy.types.Scene, "rdc_props")
    legacy_wm_group_registered = hasattr(bpy.types.WindowManager, "rdc_props")

    required = (
        "rdc_profile", "rdc_scope_type", "rdc_filter_errors",
        "rdc_filter_warnings", "rdc_filter_info",
    )
    missing = [name for name in required if not hasattr(bpy.types.WindowManager, name)]
    if missing:
        report["errors"].append(f"Missing runtime UI properties: {missing}")
        print(json.dumps(report, indent=2))
        return report

    state = _get_runtime_state_accessor()()
    old_profile = wm.rdc_profile
    old_scope = wm.rdc_scope_type
    old_filters = (wm.rdc_filter_errors, wm.rdc_filter_warnings, wm.rdc_filter_info)
    dirty_after_reads = bool(getattr(bpy.data, "is_dirty", False))
    snapshot_before = _scene_snapshot(scene)

    report["scene_property_registered"] = scene_property_registered
    report["legacy_window_manager_pointer_group_registered"] = legacy_wm_group_registered
    report["runtime_window_manager_properties_registered"] = True
    report["blend_dirty_before"] = dirty_before
    report["blend_dirty_after_property_reads"] = dirty_after_reads
    if dirty_before != dirty_after_reads:
        report["errors"].append("Reading RDC runtime controls changed bpy.data.is_dirty.")

    for scope_value in (*MODULE_SCOPES, "FULL"):
        try:
            wm.rdc_scope_type = scope_value
            operator_result = bpy.ops.rdc.run_audit("EXEC_DEFAULT")
            report["checks"][scope_value] = {
                "operator_result": sorted(operator_result),
                "errors": state.errors,
                "warnings": state.warnings,
                "information": state.info,
                "passed": state.passed,
            }
            if "FINISHED" not in operator_result:
                report["errors"].append(
                    f"Audit scope {scope_value!r} did not finish: {sorted(operator_result)}"
                )
        except Exception as exc:
            report["errors"].append(
                f"Audit scope {scope_value!r} raised {type(exc).__name__}: {exc}"
            )

    wm.rdc_profile = old_profile
    wm.rdc_scope_type = old_scope
    wm.rdc_filter_errors, wm.rdc_filter_warnings, wm.rdc_filter_info = old_filters

    snapshot_after = _scene_snapshot(scene)
    dirty_after = bool(getattr(bpy.data, "is_dirty", False))

    report["blend_dirty_after"] = dirty_after
    report["scene_snapshot_unchanged"] = snapshot_before == snapshot_after
    report["blend_dirty_unchanged"] = dirty_before == dirty_after
    report["scene_property_registered_after"] = hasattr(bpy.types.Scene, "rdc_props")
    report["legacy_window_manager_pointer_group_registered_after"] = hasattr(
        bpy.types.WindowManager, "rdc_props"
    )

    if scene_property_registered:
        report["errors"].append("Legacy Scene.rdc_props is still registered.")
    if legacy_wm_group_registered:
        report["errors"].append("Legacy WindowManager.rdc_props PointerProperty is still registered.")
    if snapshot_before != snapshot_after:
        report["errors"].append("Scene/data snapshot changed while running RDC audits.")
    if dirty_before != dirty_after:
        report["errors"].append("bpy.data.is_dirty changed while running RDC audits.")

    report["result"] = "PASS" if not report["errors"] else "FAIL"
    print("RDC 1.0.2 RUNTIME-ONLY P0 SMOKE TEST")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


run_smoke_test()
