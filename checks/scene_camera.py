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




def _scene_source(ctx: CheckContext, property_path: str):
    scene_name_getter = getattr(ctx.blender, "active_scene_name", None)
    scene_name = scene_name_getter() if callable(scene_name_getter) else None
    return make_source_context(
        module="scene",
        owner_type="scene",
        owner_name=scene_name,
        property_path=property_path,
    )


@read_only_check
@mark_check(ids.RDC_SCENE_004)
def check_scene_render_engine(ctx: CheckContext) -> CheckOutcome:
    """SCENE-004: Report the configured engine without inferring availability."""
    getter = getattr(ctx.blender, "render_engine", None)
    engine = getter() if callable(getter) else None
    if not isinstance(engine, str) or not engine.strip():
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_004,
            title_key="scene.engine.unverifiable.title",
            message_key="scene.engine.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.render.engine"),
            evidence=make_evidence(
                "configured_render_engine_unverifiable",
                configured_engine_available=False,
                target_engine_availability="not_assessed",
            ),
        )
        return CheckOutcome.unverifiable([finding])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_SCENE_004,
            title_key="scene.engine.configured.title",
            message_key="scene.engine.configured.message",
            message_args={"engine": engine},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_scene_source(ctx, "Scene.render.engine"),
            evidence=make_evidence(
                "configured_render_engine_observed",
                configured_engine=engine,
                local_engine_availability_checked_by="RDC-ENV-002",
                target_engine_availability="not_assessed",
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_SCENE_005)
def check_scene_frame_range(ctx: CheckContext) -> CheckOutcome:
    """SCENE-005: Validate frame_start/frame_end only; OUT-007 owns frame_step."""
    getter = getattr(ctx.blender, "scene_frame_bounds", None)
    bounds = getter() if callable(getter) else None
    if not isinstance(bounds, (tuple, list)) or len(bounds) != 2:
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_005,
            title_key="scene.frame_range.unverifiable.title",
            message_key="scene.frame_range.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.frame_start / Scene.frame_end"),
            evidence=make_evidence(
                "scene_frame_range_unverifiable",
                frame_start_end_available=False,
                frame_step_owned_by="RDC-OUT-007",
            ),
        )
        return CheckOutcome.unverifiable([finding])

    start, end = bounds
    if (
        isinstance(start, bool) or not isinstance(start, int)
        or isinstance(end, bool) or not isinstance(end, int)
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_005,
            title_key="scene.frame_range.unverifiable.title",
            message_key="scene.frame_range.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.frame_start / Scene.frame_end"),
            evidence=make_evidence(
                "scene_frame_range_unverifiable",
                values_have_expected_types=False,
                frame_step_owned_by="RDC-OUT-007",
            ),
        )
        return CheckOutcome.unverifiable([finding])

    if start > end:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_005,
                title_key="scene.frame_range.invalid.title",
                message_key="scene.frame_range.invalid.message",
                message_args={"frame_start": start, "frame_end": end},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_scene_source(ctx, "Scene.frame_start / Scene.frame_end"),
                evidence=make_evidence(
                    "scene_frame_range_inverted",
                    frame_start=start,
                    frame_end=end,
                    invalid_order=True,
                    frame_step_checked_by="RDC-OUT-007",
                ),
                recommendation_key="recommendation.review_frame_range",
            )
        ])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_SCENE_005,
            title_key="scene.frame_range.valid.title",
            message_key="scene.frame_range.valid.message",
            message_args={"frame_start": start, "frame_end": end},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_scene_source(ctx, "Scene.frame_start / Scene.frame_end"),
            evidence=make_evidence(
                "scene_frame_range_observed",
                frame_start=start,
                frame_end=end,
                ordered=True,
                frame_step_checked_by="RDC-OUT-007",
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_SCENE_006)
def check_view_layer_availability(ctx: CheckContext) -> CheckOutcome:
    """SCENE-006: Check that the active scene exposes view-layer context."""
    getter = getattr(ctx.blender, "view_layer_inventory", None)
    layers = getter() if callable(getter) else None
    if layers is None:
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_006,
            title_key="scene.view_layers.unverifiable.title",
            message_key="scene.view_layers.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.view_layers"),
            evidence=make_evidence(
                "view_layer_inventory_unverifiable",
                inventory_available=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    if not isinstance(layers, (tuple, list)) or any(
        not isinstance(name, str) or not name.strip()
        for name in layers
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_006,
            title_key="scene.view_layers.unverifiable.title",
            message_key="scene.view_layers.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.view_layers"),
            evidence=make_evidence(
                "view_layer_inventory_unverifiable",
                inventory_available=True,
                inventory_values_have_expected_types=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    names = tuple(layers)
    if not names:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_006,
                title_key="scene.view_layers.missing.title",
                message_key="scene.view_layers.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_scene_source(ctx, "Scene.view_layers"),
                evidence=make_evidence(
                    "view_layer_inventory_empty",
                    view_layer_count=0,
                ),
                recommendation_key="recommendation.review_view_layers",
            )
        ])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_SCENE_006,
            title_key="scene.view_layers.available.title",
            message_key="scene.view_layers.available.message",
            message_args={"count": len(names)},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_scene_source(ctx, "Scene.view_layers"),
            evidence=make_evidence(
                "view_layer_inventory_observed",
                view_layer_count=len(names),
                view_layer_names=names,
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_SCENE_007)
def check_render_resolution_sanity(ctx: CheckContext) -> CheckOutcome:
    """SCENE-007: Check positive render resolution and scale percentage."""
    getter = getattr(ctx.blender, "resolution", None)
    values = getter() if callable(getter) else None
    if not isinstance(values, (tuple, list)) or len(values) != 3:
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_007,
            title_key="scene.resolution.unverifiable.title",
            message_key="scene.resolution.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.render.resolution_x / resolution_y / resolution_percentage"),
            evidence=make_evidence(
                "render_resolution_unverifiable",
                resolution_settings_available=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    x, y, percentage = values
    if any(isinstance(value, bool) or not isinstance(value, int) for value in values):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_007,
            title_key="scene.resolution.unverifiable.title",
            message_key="scene.resolution.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.render.resolution_x / resolution_y / resolution_percentage"),
            evidence=make_evidence(
                "render_resolution_unverifiable",
                values_have_expected_types=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    invalid = []
    if x <= 0:
        invalid.append("resolution_x_not_positive")
    if y <= 0:
        invalid.append("resolution_y_not_positive")
    if percentage <= 0:
        invalid.append("resolution_percentage_not_positive")
    if invalid:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_SCENE_007,
                title_key="scene.resolution.invalid.title",
                message_key="scene.resolution.invalid.message",
                message_args={"reasons": ", ".join(invalid)},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_scene_source(ctx, "Scene.render.resolution_x / resolution_y / resolution_percentage"),
                evidence=make_evidence(
                    "render_resolution_invalid",
                    resolution_x=x,
                    resolution_y=y,
                    resolution_percentage=percentage,
                    invalid_reasons=invalid,
                ),
                recommendation_key="recommendation.review_render_resolution",
            )
        ])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_SCENE_007,
            title_key="scene.resolution.valid.title",
            message_key="scene.resolution.valid.message",
            message_args={"resolution_x": x, "resolution_y": y, "percentage": percentage},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_scene_source(ctx, "Scene.render.resolution_x / resolution_y / resolution_percentage"),
            evidence=make_evidence(
                "render_resolution_observed",
                resolution_x=x,
                resolution_y=y,
                resolution_percentage=percentage,
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_SCENE_008)
def check_render_visibility_context(ctx: CheckContext) -> CheckOutcome:
    """SCENE-008: Inspect effective object visibility through scene collections.

    This is a local scene-context observation, not a guarantee that every
    object is required or that the delivery target has the same view-layer state.
    """
    getter = getattr(ctx.blender, "render_visibility_snapshot", None)
    snapshot = getter() if callable(getter) else None
    if not isinstance(snapshot, dict):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_008,
            title_key="scene.visibility.unverifiable.title",
            message_key="scene.visibility.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.objects / ViewLayer.objects / LayerCollection.exclude / Collection.hide_render / Object.hide_render"),
            evidence=make_evidence(
                "render_visibility_inventory_unverifiable",
                inventory_available=False,
                depsgraph_evaluation_requested=False,
            ),
            recommendation_key="recommendation.verify_render_visibility",
        )
        return CheckOutcome.unverifiable([finding])

    objects = snapshot.get("objects")
    if not isinstance(objects, (tuple, list)) or any(not isinstance(item, dict) for item in objects):
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_008,
            title_key="scene.visibility.unverifiable.title",
            message_key="scene.visibility.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_scene_source(ctx, "Scene.objects / ViewLayer.objects / LayerCollection"),
            evidence=make_evidence("render_visibility_inventory_malformed", inventory_available=True, records_valid=False),
            recommendation_key="recommendation.verify_render_visibility",
        )
        return CheckOutcome.unverifiable([finding])

    hidden = []
    for item in objects:
        name = item.get("name")
        visible = item.get("render_visible_by_inspected_context")
        if not isinstance(name, str) or not isinstance(visible, bool):
            finding = DiagnosticFinding(
                check_id=ids.RDC_SCENE_008,
                title_key="scene.visibility.unverifiable.title",
                message_key="scene.visibility.unverifiable.message",
                default_severity=Severity.WARNING,
                confidence=Confidence.LOW,
                source_context=_scene_source(ctx, "Scene.objects / ViewLayer.objects / LayerCollection"),
                evidence=make_evidence("render_visibility_record_unverifiable", records_valid=False),
                recommendation_key="recommendation.verify_render_visibility",
            )
            return CheckOutcome.unverifiable([finding])
        if not visible:
            hidden.append(item)

    if hidden:
        direct_hidden = sum(1 for item in hidden if item.get("object_hide_render") is True)
        excluded = sum(1 for item in hidden if item.get("in_active_view_layer") is False or item.get("excluded_path_count", 0) > 0)
        collection_hidden = sum(1 for item in hidden if item.get("hidden_collection_path_count", 0) > 0)
        examples = tuple(item["name"] for item in hidden[:20])
        finding = DiagnosticFinding(
            check_id=ids.RDC_SCENE_008,
            title_key="scene.visibility.hidden.title",
            message_key="scene.visibility.hidden.message",
            message_args={"count": len(hidden), "examples": ", ".join(examples)},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=_scene_source(ctx, "Object.hide_render / Collection.hide_render / LayerCollection.exclude / ViewLayer.objects"),
            evidence=make_evidence(
                "objects_not_render_visible_in_inspected_context",
                hidden_object_count=len(hidden),
                direct_object_hide_render_count=direct_hidden,
                excluded_or_not_in_active_view_layer_count=excluded,
                hidden_collection_path_count=collection_hidden,
                example_object_names=examples,
                scene_object_count=snapshot.get("scene_object_count"),
                view_layer_object_count=snapshot.get("view_layer_object_count"),
                collection_count=snapshot.get("collection_count"),
                target_render_visibility="not_assessed",
                evaluated_scene_membership="not_assessed",
                depsgraph_evaluation_requested=False,
            ),
            recommendation_key="recommendation.verify_render_visibility",
        )
        return CheckOutcome.with_findings([finding])

    finding = DiagnosticFinding(
        check_id=ids.RDC_SCENE_008,
        title_key="scene.visibility.clear.title",
        message_key="scene.visibility.clear.message",
        message_args={"count": len(objects)},
        default_severity=Severity.INFORMATION,
        confidence=Confidence.HIGH,
        source_context=_scene_source(ctx, "Object.hide_render / Collection.hide_render / LayerCollection.exclude / ViewLayer.objects"),
        evidence=make_evidence(
            "render_visibility_context_observed",
            scene_object_count=len(objects),
            view_layer_object_count=snapshot.get("view_layer_object_count"),
            collection_count=snapshot.get("collection_count"),
            all_scene_objects_render_visible=True,
            target_render_visibility="not_assessed",
            evaluated_scene_membership="not_assessed",
            depsgraph_evaluation_requested=False,
        ),
    )
    return CheckOutcome.with_findings([finding])
