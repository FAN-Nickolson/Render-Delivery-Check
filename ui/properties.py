# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Non-persistent RNA controls backed by Python runtime memory.

The properties defined here use custom get/set callbacks, so Blender does
not use its default ID-property storage for them. Report rows and counters
live in ui.runtime_state and are never stored on Scene/WindowManager.
"""

import bpy  # type: ignore

from ..core.ids import ModuleName
from .runtime_state import get_runtime_state, reset_runtime_state


PROFILE_ITEMS = (
    ("LOCAL_WORKSTATION", "Local Workstation", "Check for current machine", 0),
    ("NETWORK_RENDER_FARM", "Network Render Farm", "Check for remote farm", 1),
    ("PORTABLE_PROJECT", "Portable Project", "Check for portable delivery", 2),
)

SCOPE_ITEMS = (
    ("FULL", "Full Audit", "Run all checks", 0),
    (ModuleName.PROJECT.value, "Project", "Run project checks", 1),
    (ModuleName.RENDER_OUTPUT.value, "Render Output", "Run output checks", 2),
    (ModuleName.SCENE_CAMERA.value, "Scene & Camera", "Run camera checks", 3),
    (ModuleName.COMPOSITOR.value, "Compositor", "Run compositor checks", 4),
    (ModuleName.EXTERNAL_DEPENDENCIES.value, "External Dependencies", "Run external checks", 5),
    (ModuleName.ENVIRONMENT.value, "Environment", "Run environment checks", 6),
)

_PROFILE_BY_NUMBER = {item[3]: item[0] for item in PROFILE_ITEMS}
_PROFILE_NUMBER_BY_ID = {item[0]: item[3] for item in PROFILE_ITEMS}
_SCOPE_BY_NUMBER = {item[3]: item[0] for item in SCOPE_ITEMS}
_SCOPE_NUMBER_BY_ID = {item[0]: item[3] for item in SCOPE_ITEMS}


# These individual scalar properties replace the WindowManager PointerProperty.
# Custom get/set callbacks bypass Blender's IDProperty-backed default storage.
WINDOW_MANAGER_PROPERTIES = (
    "rdc_profile",
    "rdc_scope_type",
    "rdc_filter_errors",
    "rdc_filter_warnings",
    "rdc_filter_info",
)


def _get_profile(_self):
    return _PROFILE_NUMBER_BY_ID.get(get_runtime_state().profile, 0)


def _set_profile(_self, value):
    get_runtime_state().profile = _PROFILE_BY_NUMBER.get(
        int(value), "LOCAL_WORKSTATION"
    )


def _get_scope_type(_self):
    return _SCOPE_NUMBER_BY_ID.get(get_runtime_state().scope_type, 0)


def _set_scope_type(_self, value):
    get_runtime_state().scope_type = _SCOPE_BY_NUMBER.get(int(value), "FULL")


def _make_bool_getter(field_name):
    def getter(_self):
        return bool(getattr(get_runtime_state(), field_name))
    return getter


def _make_bool_setter(field_name):
    def setter(_self, value):
        setattr(get_runtime_state(), field_name, bool(value))
    return setter


def _remove_legacy_properties():
    # Remove old descriptors, but never inspect or modify values inside a Scene.
    if hasattr(bpy.types.Scene, "rdc_props"):
        del bpy.types.Scene.rdc_props
    if hasattr(bpy.types.WindowManager, "rdc_props"):
        del bpy.types.WindowManager.rdc_props

    for name in WINDOW_MANAGER_PROPERTIES:
        if hasattr(bpy.types.WindowManager, name):
            delattr(bpy.types.WindowManager, name)


def register():
    _remove_legacy_properties()
    reset_runtime_state()

    bpy.types.WindowManager.rdc_profile = bpy.props.EnumProperty(
        name="Delivery Profile",
        items=PROFILE_ITEMS,
        get=_get_profile,
        set=_set_profile,
    )
    bpy.types.WindowManager.rdc_scope_type = bpy.props.EnumProperty(
        name="Audit Scope",
        items=SCOPE_ITEMS,
        get=_get_scope_type,
        set=_set_scope_type,
    )
    bpy.types.WindowManager.rdc_filter_errors = bpy.props.BoolProperty(
        name="Errors",
        get=_make_bool_getter("filter_errors"),
        set=_make_bool_setter("filter_errors"),
    )
    bpy.types.WindowManager.rdc_filter_warnings = bpy.props.BoolProperty(
        name="Warnings",
        get=_make_bool_getter("filter_warnings"),
        set=_make_bool_setter("filter_warnings"),
    )
    bpy.types.WindowManager.rdc_filter_info = bpy.props.BoolProperty(
        name="Info",
        get=_make_bool_getter("filter_info"),
        set=_make_bool_setter("filter_info"),
    )


def unregister():
    _remove_legacy_properties()
    reset_runtime_state()
