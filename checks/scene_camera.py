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
    """SCENE-003: Validate camera object type, data, and direct render visibility."""
    camera_name = ctx.blender.active_camera_name()
    if not camera_name:
        return CheckOutcome.skipped()

    type_getter = getattr(ctx.blender, "camera_object_type", None)
    data_getter = getattr(ctx.blender, "camera_data_available", None)
    hidden_getter = getattr(ctx.blender, "camera_is_hidden", None)
    if not all(callable(getter) for getter in (type_getter, data_getter, hidden_getter)):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_003,
            title_key="scene.camera.unverifiable.title",
            message_key="scene.camera.unverifiable.message",
            message_args={
                "name": camera_name,
                "reason": "The Blender inspection adapter does not expose all required camera properties.",
            },
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            datablock=camera_name,
            source_context=make_source_context(
                module="scene",
                owner_type="camera_object",
                owner_name=camera_name,
                property_path="Object.type / Object.data / Object.hide_render",
            ),
            evidence=make_evidence(
                "camera_object_validity_unverifiable",
                camera_name=camera_name,
                required_properties_available=False,
            ),
            recommendation_key="recommendation.verify_camera",
        )
        return CheckOutcome.unverifiable([finding])

    camera_type = type_getter()
    data_available = data_getter()
    hidden = hidden_getter(camera_name)
    findings = []
    unverifiable = False

    invalid_reasons = []
    if camera_type is not None and camera_type != "CAMERA":
        invalid_reasons.append(f"object type is {camera_type}, not CAMERA")
    if data_available is False:
        invalid_reasons.append("Camera data is not assigned")

    if invalid_reasons:
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_SCENE_003,
            title_key="scene.camera.invalid.title",
            message_key="scene.camera.invalid.message",
            message_args={"name": camera_name, "reason": "; ".join(invalid_reasons)},
            default_severity=Severity.ERROR,
            confidence=Confidence.HIGH,
            datablock=camera_name,
            source_context=make_source_context(
                module="scene",
                owner_type="camera_object",
                owner_name=camera_name,
                property_path="Object.type / Object.data",
            ),
            evidence=make_evidence(
                "assigned_camera_object_invalid",
                camera_name=camera_name,
                observed_object_type=camera_type,
                camera_data_available=data_available,
                invalid_reasons=invalid_reasons,
            ),
            recommendation_key="recommendation.assign_camera",
        ))
    elif camera_type is None or data_available is None:
        unverifiable = True
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_SCENE_003,
            title_key="scene.camera.unverifiable.title",
            message_key="scene.camera.unverifiable.message",
            message_args={
                "name": camera_name,
                "reason": "The object type or Camera data pointer could not be read.",
            },
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            datablock=camera_name,
            source_context=make_source_context(
                module="scene",
                owner_type="camera_object",
                owner_name=camera_name,
                property_path="Object.type / Object.data",
            ),
            evidence=make_evidence(
                "camera_object_validity_unverifiable",
                camera_name=camera_name,
                observed_object_type=camera_type,
                camera_data_available=data_available,
            ),
            recommendation_key="recommendation.verify_camera",
        ))

    if hidden is True:
        findings.append(DiagnosticFinding(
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
            ),
            evidence=make_evidence(
                "active_camera_hidden_from_render",
                camera_name=camera_name,
                hide_render=True,
            ),
            recommendation_key="recommendation.unhide_camera",
        ))
    elif hidden is None:
        unverifiable = True
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_SCENE_003,
            title_key="scene.camera.unverifiable.title",
            message_key="scene.camera.unverifiable.message",
            message_args={
                "name": camera_name,
                "reason": "The direct render-visibility property could not be read.",
            },
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            datablock=camera_name,
            source_context=make_source_context(
                module="scene",
                owner_type="camera_object",
                owner_name=camera_name,
                property_path="Object.hide_render",
            ),
            evidence=make_evidence(
                "camera_render_visibility_unverifiable",
                camera_name=camera_name,
                hide_render=None,
            ),
            recommendation_key="recommendation.verify_camera",
        ))

    if unverifiable:
        return CheckOutcome.unverifiable(findings)
    if findings:
        return CheckOutcome.with_findings(findings)
    return CheckOutcome.passed()

