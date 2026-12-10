# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Render Output checks (OUT-*)."""

from __future__ import annotations

import os
from collections.abc import Mapping

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context
from .path_semantics import inspect_path, resolve_path


def _output_source(ctx: CheckContext, property_path: str):
    scene_name_getter = getattr(ctx.blender, "active_scene_name", None)
    scene_name = scene_name_getter() if callable(scene_name_getter) else None
    return make_source_context(
        module="render_output",
        owner_type="scene_render_settings",
        owner_name=scene_name,
        property_path=property_path,
    )


@read_only_check
@mark_check(ids.RDC_OUT_001)
def check_output_path_defined(ctx: CheckContext) -> CheckOutcome:
    """OUT-001: Detect an empty or unset render output path."""
    path = ctx.blender.output_path()

    if not path:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_001,
                title_key="out.path.empty.title",
                message_key="out.path.empty.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_path_empty",
                    path_configured=False,
                ),
                recommendation_key="recommendation.set_output_path",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_OUT_002)
def check_output_path_type(ctx: CheckContext) -> CheckOutcome:
    """OUT-002: Identify absolute versus relative output-path config."""
    path = ctx.blender.output_path()
    if not path:
        return CheckOutcome.skipped()

    is_abs = ctx.paths.is_absolute(path)

    if is_abs:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_002,
                title_key="out.path.absolute.title",
                message_key="out.path.absolute.message",
                message_args={"path": path},
                # Policy elevates this to WARNING for Farm/Portable.
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                file_path=path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "absolute_output_path",
                    is_absolute=True,
                    path_style="native_absolute",
                ),
                recommendation_key="recommendation.use_relative",
            )
        ])
    return CheckOutcome.passed()


def _output_dir_unverifiable(
    ctx: CheckContext, path: str, reason: str, evidence: dict
) -> CheckOutcome:
    finding = DiagnosticFinding(
        check_id=ids.RDC_OUT_003,
        title_key="out.dir.unverifiable.title",
        message_key="out.dir.unverifiable.message",
        message_args={"path": path, "reason": reason},
        default_severity=Severity.WARNING,
        confidence=Confidence.LOW,
        file_path=path,
        source_context=_output_source(ctx, "Scene.render.filepath"),
        evidence=make_evidence("output_directory_unverifiable", **evidence),
        recommendation_key="recommendation.verify_resource_path",
    )
    return CheckOutcome.unverifiable([finding])


@read_only_check
@mark_check(ids.RDC_OUT_003)
def check_output_dir_exists(ctx: CheckContext) -> CheckOutcome:
    """OUT-003: Distinguish missing directories from uncheckable metadata."""
    path = ctx.blender.output_path()
    if not path:
        return CheckOutcome.skipped()

    resolution = resolve_path(ctx.paths, path)
    if resolution.status is not PathResolutionStatus.RESOLVED:
        return _output_dir_unverifiable(
            ctx,
            path,
            resolution.reason or resolution.status.value,
            {
                "availability_state": "unverifiable",
                "path_resolution_status": resolution.status.value,
                "path_resolution_reason": resolution.reason,
            },
        )

    resolved_path = resolution.resolved_path
    if path.endswith(("/", "\\")):
        dir_path = resolved_path
    else:
        dir_path = os.path.dirname(resolved_path) or resolved_path

    observation = inspect_path(ctx.filesystem, dir_path)
    if observation.state is FilesystemState.MISSING:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.missing.title",
                message_key="out.dir.missing.message",
                message_args={"path": dir_path},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=dir_path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_directory_missing",
                    availability_state="missing",
                    filesystem_reason=observation.reason,
                    filesystem_error_code=observation.error_code,
                    resolved_path_identity=dir_path,
                ),
                recommendation_key="recommendation.create_directory",
            )
        ])

    if observation.state in {FilesystemState.ACCESS_DENIED, FilesystemState.UNVERIFIABLE}:
        reason = (
            "Filesystem metadata access was explicitly denied."
            if observation.state is FilesystemState.ACCESS_DENIED
            else "Filesystem metadata could not be inspected."
        )
        return _output_dir_unverifiable(
            ctx,
            dir_path,
            reason,
            {
                "filesystem_state": observation.state.value,
                "filesystem_reason": observation.reason,
                "filesystem_error_code": observation.error_code,
                "resolved_path_identity": dir_path,
            },
        )

    if observation.object_type != "directory":
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.not_directory.title",
                message_key="out.dir.not_directory.message",
                message_args={"path": dir_path, "object_type": observation.object_type},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=dir_path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_path_parent_wrong_type",
                    availability_state="wrong_type",
                    observed_object_type=observation.object_type,
                    resolved_path_identity=dir_path,
                ),
                recommendation_key="recommendation.create_directory",
            )
        ])

    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_OUT_004)
def check_output_format_configuration(ctx: CheckContext) -> CheckOutcome:
    """OUT-004: Report configured output format and core image settings."""
    getter = getattr(ctx.blender, "output_format_settings", None)
    settings = getter() if callable(getter) else None
    required = ("file_format", "color_mode", "color_depth")
    if not isinstance(settings, Mapping) or any(
        not isinstance(settings.get(key), str) or not settings.get(key).strip()
        for key in required
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_004,
            title_key="out.format.unverifiable.title",
            message_key="out.format.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.image_settings"),
            evidence=make_evidence(
                "output_format_settings_unverifiable",
                required_settings_available=False,
                available_setting_names=sorted(
                    str(key) for key in settings
                ) if isinstance(settings, Mapping) else [],
            ),
            recommendation_key="recommendation.verify_output_format",
        )
        return CheckOutcome.unverifiable([finding])

    optional_settings = {
        key: value for key, value in settings.items()
        if key not in required and value is not None
    }
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_OUT_004,
            title_key="out.format.configured.title",
            message_key="out.format.configured.message",
            message_args={
                "file_format": settings["file_format"],
                "color_mode": settings["color_mode"],
                "color_depth": settings["color_depth"],
            },
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.image_settings"),
            evidence=make_evidence(
                "output_format_configuration_observed",
                file_format=settings["file_format"],
                color_mode=settings["color_mode"],
                color_depth=settings["color_depth"],
                optional_format_settings=optional_settings,
            ),
        )
    ])
