# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only runtime smoke test for an installed RDC 1.0.1 extension.

Run this from Blender's Scripting workspace after enabling RDC 1.0.1.
The script does not save files, create datablocks, or change scene settings.
It does change temporary RDC WindowManager state while running audits.
"""

from __future__ import annotations

import json
import bpy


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
        "resolution": (
            render.resolution_x,
            render.resolution_y,
            render.resolution_percentage,
        ),
        "fps": (render.fps, render.fps_base),
        "use_compositing": getattr(render, "use_compositing", None),
        "view_layers": tuple(layer.name for layer in scene.view_layers),
        "objects": tuple(
            (obj.name, _pointer(obj), obj.type)
            for obj in scene.objects
        ),
        "materials": tuple(
            (material.name, _pointer(material))
            for material in bpy.data.materials
        ),
        "images": tuple(
            (image.name, _pointer(image), image.filepath)
            for image in bpy.data.images
        ),
    }


def run_smoke_test():
    report = {
        "blender_version": bpy.app.version_string,
        "checks": {},
        "errors": [],
    }

    context = bpy.context
    scene = context.scene
    window_manager = context.window_manager

    if scene is None:
        report["errors"].append("No active scene.")
        print(json.dumps(report, indent=2))
        return report

    if not hasattr(window_manager, "rdc_props"):
        report["errors"].append(
            "RDC WindowManager properties are not registered. "
            "Enable the RDC extension first."
        )
        print(json.dumps(report, indent=2))
        return report

    props = window_manager.rdc_props
    old_profile = props.profile
    old_scope = props.scope_type

    scene_property_registered = hasattr(bpy.types.Scene, "rdc_props")
    dirty_before = bool(getattr(bpy.data, "is_dirty", False))
    snapshot_before = _scene_snapshot(scene)

    report["scene_property_registered"] = scene_property_registered
    report["window_manager_property_registered"] = True
    report["blend_dirty_before"] = dirty_before

    scopes = list(MODULE_SCOPES) + ["FULL"]
    for scope_value in scopes:
        try:
            props.scope_type = scope_value
            operator_result = bpy.ops.rdc.run_audit("EXEC_DEFAULT")
            report["checks"][scope_value] = {
                "operator_result": sorted(operator_result),
                "errors": props.errors,
                "warnings": props.warnings,
                "information": props.info,
                "passed": props.passed,
            }
            if "FINISHED" not in operator_result:
                report["errors"].append(
                    f"Audit scope {scope_value!r} did not finish: "
                    f"{sorted(operator_result)}"
                )
        except Exception as exc:
            report["errors"].append(
                f"Audit scope {scope_value!r} raised "
                f"{type(exc).__name__}: {exc}"
            )

    # Restore the user's selection controls. The last displayed report remains
    # the Full Audit report because FULL is the final scope in the loop.
    props.profile = old_profile
    props.scope_type = old_scope

    snapshot_after = _scene_snapshot(scene)
    dirty_after = bool(getattr(bpy.data, "is_dirty", False))

    report["blend_dirty_after"] = dirty_after
    report["scene_snapshot_unchanged"] = snapshot_before == snapshot_after
    report["blend_dirty_unchanged"] = dirty_before == dirty_after
    report["scene_property_registered_after"] = hasattr(
        bpy.types.Scene, "rdc_props"
    )

    if scene_property_registered:
        report["errors"].append(
            "Legacy Scene.rdc_props is still registered. "
            "Check that the old extension was disabled before enabling 1.0.1."
        )
    if snapshot_before != snapshot_after:
        report["errors"].append(
            "Scene/data snapshot changed while running RDC audits."
        )
    if dirty_before != dirty_after:
        report["errors"].append(
            "bpy.data.is_dirty changed while running RDC audits."
        )

    report["result"] = "PASS" if not report["errors"] else "FAIL"
    print("RDC 1.0.1 P0 SMOKE TEST")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


run_smoke_test()
