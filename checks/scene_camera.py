# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Scene & Camera checks (SCENE-*)."""

from __future__ import annotations
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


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
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_SCENE_002)
def check_scene_camera(ctx: CheckContext) -> CheckOutcome:
    """SCENE-002: Detect a missing active render camera."""
    camera_name = ctx.blender.active_camera_name()

    if not camera_name:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_002,
                title_key="scene.camera.missing.title",
                message_key="scene.camera.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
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
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_003,
                title_key="scene.camera.hidden.title",
                message_key="scene.camera.hidden.message",
                message_args={"name": camera_name},
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                datablock=camera_name,
                recommendation_key="recommendation.unhide_camera",
            )
        ])

    return CheckOutcome.passed()
