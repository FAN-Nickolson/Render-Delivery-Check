# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI Properties for RDC."""

import bpy  # type: ignore
from bpy.types import PropertyGroup
from bpy.props import (
    StringProperty,
    IntProperty,
    CollectionProperty,
    EnumProperty,
    BoolProperty,
)

from ..core.ids import ModuleName


class RDC_FindingProperty(PropertyGroup):
    """Stores one diagnostic finding for the UI."""
    severity: StringProperty(name="Severity")
    check_id: StringProperty(name="Check ID")
    title: StringProperty(name="Title")
    message: StringProperty(name="Message")
    recommendation: StringProperty(name="Recommendation")
    confidence: StringProperty(name="Confidence")


class RDC_Properties(PropertyGroup):
    """Stores the audit report state."""
    profile: EnumProperty(
        name="Delivery Profile",
        items=[
            (
                'LOCAL_WORKSTATION',
                "Local Workstation",
                "Check for current machine",
            ),
            (
                'NETWORK_RENDER_FARM',
                "Network Render Farm",
                "Check for remote farm",
            ),
            (
                'PORTABLE_PROJECT',
                "Portable Project",
                "Check for portable delivery",
            ),
        ],
        default='LOCAL_WORKSTATION'
    )

    scope_type: EnumProperty(
        name="Audit Scope",
        items=[
            ('FULL', "Full Audit", "Run all checks"),
            (ModuleName.PROJECT.value, "Project", "Run project checks"),
            (
                ModuleName.RENDER_OUTPUT.value,
                "Render Output",
                "Run output checks",
            ),
            (
                ModuleName.SCENE_CAMERA.value,
                "Scene & Camera",
                "Run camera checks",
            ),
            (
                ModuleName.COMPOSITOR.value,
                "Compositor",
                "Run compositor checks",
            ),
            (
                ModuleName.EXTERNAL_DEPENDENCIES.value,
                "External Dependencies",
                "Run external checks",
            ),
            (
                ModuleName.ENVIRONMENT.value,
                "Environment",
                "Run environment checks",
            ),
        ],
        default='FULL'
    )

    # Filters
    filter_errors: BoolProperty(name="Errors", default=True)
    filter_warnings: BoolProperty(name="Warnings", default=True)
    filter_info: BoolProperty(name="Info", default=True)

    # Summary Counters
    passed: IntProperty(default=0)
    errors: IntProperty(default=0)
    warnings: IntProperty(default=0)
    info: IntProperty(default=0)

    # Findings List
    findings: CollectionProperty(type=RDC_FindingProperty)
    active_finding_index: IntProperty(default=0)


def register():
    # Remove the legacy 1.0.0 RNA property during an in-session upgrade.
    # This unregisters the old Scene property definition; it does not write
    # or clear any Scene datablock values.
    if hasattr(bpy.types.Scene, "rdc_props"):
        del bpy.types.Scene.rdc_props

    bpy.utils.register_class(RDC_FindingProperty)
    bpy.utils.register_class(RDC_Properties)

    # WindowManager is session-level UI state and is not serialized into the .blend.
    # RDC must not attach or write audit state to Scene datablocks.
    bpy.types.WindowManager.rdc_props = bpy.props.PointerProperty(
        type=RDC_Properties
    )


def unregister():
    if hasattr(bpy.types.WindowManager, "rdc_props"):
        del bpy.types.WindowManager.rdc_props
    # Also remove the legacy 1.0.0 property definition if still registered.
    if hasattr(bpy.types.Scene, "rdc_props"):
        del bpy.types.Scene.rdc_props
    bpy.utils.unregister_class(RDC_Properties)
    bpy.utils.unregister_class(RDC_FindingProperty)
