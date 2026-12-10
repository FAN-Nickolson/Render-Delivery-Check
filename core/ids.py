# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Canonical check-ID prefixes and module mapping."""

from __future__ import annotations
from enum import Enum
import re


class ModuleName(str, Enum):
    PROJECT = "project"
    RENDER_OUTPUT = "render_output"
    SCENE_CAMERA = "scene_camera"
    COMPOSITOR = "compositor"
    EXTERNAL_DEPENDENCIES = "external_dependencies"
    ENVIRONMENT = "environment"


PREFIX_TO_MODULE: dict[str, ModuleName] = {
    "RDC-PROJ": ModuleName.PROJECT,
    "RDC-OUT": ModuleName.RENDER_OUTPUT,
    "RDC-SCENE": ModuleName.SCENE_CAMERA,
    "RDC-COMP": ModuleName.COMPOSITOR,
    "RDC-EXT": ModuleName.EXTERNAL_DEPENDENCIES,
    "RDC-ENV": ModuleName.ENVIRONMENT,
}

TOMBSTONED_CHECK_IDS: frozenset[str] = frozenset({
    "RDC-COMP-012",
    "RDC-CAM-001", "RDC-CAM-002", "RDC-CAM-003", "RDC-CAM-004",
    "RDC-CAM-005", "RDC-CAM-006", "RDC-CAM-007", "RDC-CAM-008",
    "RDC-CAM-009", "RDC-CAM-010", "RDC-CAM-011", "RDC-CAM-012",
    "RDC-CAM-013", "RDC-CAM-014",
})

# --- MVP Checks: PROJECT ---
RDC_PROJ_001 = "RDC-PROJ-001"  # Project saved state
RDC_PROJ_002 = "RDC-PROJ-002"  # Project filepath
RDC_PROJ_004 = "RDC-PROJ-004"  # Relative path resolution context

# --- Additional 1.0 PROJECT check ---
RDC_PROJ_003 = "RDC-PROJ-003"  # Saved project path availability

# --- MVP Checks: RENDER OUTPUT ---
RDC_OUT_001 = "RDC-OUT-001"  # Output path configured
RDC_OUT_002 = "RDC-OUT-002"  # Output path type (absolute/relative)
RDC_OUT_003 = "RDC-OUT-003"  # Output directory availability
RDC_OUT_004 = "RDC-OUT-004"  # Output format configuration
RDC_OUT_005 = "RDC-OUT-005"  # Output path outside project root
RDC_OUT_006 = "RDC-OUT-006"  # Output filename pattern
RDC_OUT_007 = "RDC-OUT-007"  # Output frame sequencing settings
RDC_OUT_008 = "RDC-OUT-008"  # Output extension consistency
RDC_OUT_009 = "RDC-OUT-009"  # Format-specific output constraints

# --- MVP Checks: SCENE & CAMERA ---
RDC_SCENE_001 = "RDC-SCENE-001"  # Active scene available
RDC_SCENE_002 = "RDC-SCENE-002"  # Active scene render camera
RDC_SCENE_003 = "RDC-SCENE-003"  # Camera object validity
RDC_SCENE_004 = "RDC-SCENE-004"  # Scene render engine
RDC_SCENE_005 = "RDC-SCENE-005"  # Scene frame range
RDC_SCENE_006 = "RDC-SCENE-006"  # View layer availability
RDC_SCENE_007 = "RDC-SCENE-007"  # Render resolution sanity
RDC_SCENE_008 = "RDC-SCENE-008"  # Render visibility context

# --- MVP Checks: COMPOSITOR ---
RDC_COMP_001 = "RDC-COMP-001"  # Compositor enabled state
RDC_COMP_002 = "RDC-COMP-002"  # Compositor node-tree availability
RDC_COMP_003 = "RDC-COMP-003"  # Composite output node
RDC_COMP_004 = "RDC-COMP-004"  # Render Layers source
RDC_COMP_005 = "RDC-COMP-005"  # Basic output-chain connectivity
RDC_COMP_006 = "RDC-COMP-006"  # Composite output node state

# --- MVP Checks: EXTERNAL DEPENDENCIES ---
RDC_EXT_001 = "RDC-EXT-001"  # Missing image files
RDC_EXT_002 = "RDC-EXT-002"  # Linked library availability
RDC_EXT_003 = "RDC-EXT-003"  # Packed resource state
RDC_EXT_004 = "RDC-EXT-004"  # Dependency usage classification

# --- Additional 1.0 EXTERNAL DEPENDENCIES checks ---
RDC_EXT_005 = "RDC-EXT-005"  # Movie clip availability
RDC_EXT_010 = "RDC-EXT-010"  # Image sequence current-frame availability
RDC_EXT_011 = "RDC-EXT-011"  # Image sequence frame coverage
RDC_EXT_006 = "RDC-EXT-006"  # Sound resource availability
RDC_EXT_007 = "RDC-EXT-007"  # Font resource availability
RDC_EXT_008 = "RDC-EXT-008"  # Cache and simulation resource paths
RDC_EXT_009 = "RDC-EXT-009"  # Volume resource availability

# --- MVP Checks: ENVIRONMENT ---
RDC_ENV_001 = "RDC-ENV-001"  # Blender version/build
RDC_ENV_002 = "RDC-ENV-002"  # Local render-engine availability

# Additional 1.0 ENVIRONMENT checks.
RDC_ENV_003 = "RDC-ENV-003"  # OCIO configuration context
RDC_ENV_004 = "RDC-ENV-004"  # Local platform context
RDC_ENV_005 = "RDC-ENV-005"  # Color-management settings context

# Additional 1.0 checks implemented after MVP closure.
ADDITIONAL_1_0_CHECK_IDS = frozenset({
    RDC_PROJ_003, RDC_EXT_005, RDC_EXT_010,
    RDC_OUT_005, RDC_OUT_006, RDC_OUT_007, RDC_OUT_008,
    RDC_SCENE_004, RDC_SCENE_005, RDC_SCENE_006, RDC_SCENE_007,
    RDC_ENV_003, RDC_ENV_004, RDC_ENV_005,
    RDC_COMP_004, RDC_COMP_005, RDC_COMP_006,
    RDC_EXT_006, RDC_EXT_007, RDC_EXT_008, RDC_EXT_009, RDC_EXT_011,
})

# First implemented 1.x check. Keep separate from the frozen 1.0 catalog set.
ADDITIONAL_1_X_CHECK_IDS = frozenset({
    RDC_OUT_009, RDC_SCENE_008,
})

# The MVP catalog is the mandatory first usable diagnostic core. Keep this
# explicit so registry tests can detect omissions before release.
MVP_CHECK_IDS = frozenset({
    RDC_PROJ_001, RDC_PROJ_002, RDC_PROJ_004,
    RDC_OUT_001, RDC_OUT_002, RDC_OUT_003, RDC_OUT_004,
    RDC_SCENE_001, RDC_SCENE_002, RDC_SCENE_003,
    RDC_COMP_001, RDC_COMP_002, RDC_COMP_003,
    RDC_EXT_001, RDC_EXT_002, RDC_EXT_003, RDC_EXT_004,
    RDC_ENV_001, RDC_ENV_002,
})


_CHECK_ID_PATTERN = re.compile(
    r"^RDC-(PROJ|OUT|SCENE|COMP|EXT|ENV)-[0-9]{3}$"
)


def module_for_check_id(check_id: str) -> ModuleName:
    if not isinstance(check_id, str):
        raise TypeError("check_id must be a string")
    if check_id in TOMBSTONED_CHECK_IDS:
        raise ValueError(f"Tombstoned check_id cannot be used: {check_id!r}")
    if not _CHECK_ID_PATTERN.fullmatch(check_id):
        raise ValueError(f"Malformed or non-canonical check_id: {check_id!r}")

    prefix = "-".join(check_id.split("-")[:2])
    try:
        return PREFIX_TO_MODULE[prefix]
    except KeyError as exc:
        raise ValueError(
            f"Unknown module prefix in check_id: {check_id!r}"
        ) from exc
