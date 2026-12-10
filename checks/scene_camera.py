# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Scene & Camera checks (SCENE-*)."""

from __future__ import annotations

from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context


@read_only_check
@mark_check(ids.RDC_SCENE_001)
def check_scene_available(ctx: CheckContext) -> CheckOutcome:
    """SCENE-001: Confirm that the active scene can be inspected."""
    scene_name = ctx.blender.active_scene_name()

    if not scene_name:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_001,
                title_key="scene.missing.title",
                message_key="scene.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="scene",
                    owner_type="active_scene_context",
                    owner_name=None,
                    property_path="bpy.context.scene",
                ),
                evidence=make_evidence(
                    "active_scene_unavailable",
                    active_scene_available=False,
                ),
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_SCENE_002)
def check_scene_camera(ctx: CheckContext) -> CheckOutcome:
    """SCENE-002: Detect a missing active render camera."""
    camera_name = ctx.blender.active_camera_name()

    if not camera_name:
        scene_name = ctx.blender.active_scene_name()
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_002,
                title_key="scene.camera.missing.title",
                message_key="scene.camera.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="scene",
                    owner_type="scene",
                    owner_name=scene_name,
                    property_path="Scene.camera",
                ),
                evidence=make_evidence(
                    "active_render_camera_unassigned",
                    active_camera_assigned=False,
                    scene_available=bool(scene_name),
                ),
                recommendation_key="recommendation.assign_camera",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_SCENE_003)
def check_camera_validity(ctx: CheckContext) -> CheckOutcome:
    """SCENE-003: Inspect camera hidden status."""
    camera_name = ctx.blender.active_camera_name()
    if not camera_name:
        return CheckOutcome.skipped()

    if ctx.blender.camera_is_hidden(camera_name):
        scene_name = ctx.blender.active_scene_name()
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_003,
                title_key="scene.camera.hidden.title",
                message_key="scene.camera.hidden.message",
                message_args={"name": camera_name},
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                datablock=camera_name,
                source_context=make_source_context(
                    module="scene",
                    owner_type="camera_object",
                    owner_name=camera_name,
                    property_path="Object.hide_render",
                    references=(({
                        "module": "scene",
                        "owner_type": "scene_camera_assignment",
                        "owner_name": scene_name,
                        "object_name": camera_name,
                    },) if scene_name else ()),
                ),
                evidence=make_evidence(
                    "active_camera_hidden_from_render",
                    camera_name=camera_name,
                    hide_render=True,
                ),
                recommendation_key="recommendation.unhide_camera",
            )
        ])

    return CheckOutcome.passed()
