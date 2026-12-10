# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Project integrity checks (PROJ-*)."""

from __future__ import annotations

import os

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context
from .path_semantics import inspect_path, resolve_path


def _project_source(filepath: str | None, property_path: str):
    return make_source_context(
        module="project",
        owner_type="blend_file",
        owner_name=os.path.basename(filepath) if filepath else None,
        property_path=property_path,
    )


@read_only_check
@mark_check(ids.RDC_PROJ_001)
def check_project_saved(ctx: CheckContext) -> CheckOutcome:
    """PROJ-001: Check if project is saved and has no unsaved changes."""
    filepath = ctx.blender.project_filepath()

    if not filepath:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_001,
                title_key="proj.saved.title",
                message_key="proj.saved.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_project_source(None, "bpy.data.filepath"),
                evidence=make_evidence(
                    "project_not_saved",
                    is_saved=False,
                    filepath_available=False,
                ),
            )
        ])

    if ctx.blender.project_is_dirty():
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_001,
                title_key="proj.unsaved_changes.title",
                message_key="proj.unsaved_changes.message",
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                file_path=filepath,
                source_context=_project_source(filepath, "bpy.data.is_dirty"),
                evidence=make_evidence(
                    "project_has_unsaved_changes",
                    is_saved=True,
                    is_dirty=True,
                ),
                recommendation_key="recommendation.save_project",
            )
        ])

    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_PROJ_002)
def check_project_filepath(ctx: CheckContext) -> CheckOutcome:
    """PROJ-002: Check if the project path is relative or absolute."""
    filepath = ctx.blender.project_filepath()
    if not filepath:
        return CheckOutcome.skipped()

    is_abs = ctx.paths.is_absolute(filepath)

    if is_abs:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_002,
                title_key="proj.filepath.absolute.title",
                message_key="proj.filepath.absolute.message",
                message_args={"path": filepath},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                file_path=filepath,
                source_context=_project_source(filepath, "bpy.data.filepath"),
                evidence=make_evidence(
                    "absolute_project_path",
                    is_absolute=True,
                    path_style="native_absolute",
                ),
                recommendation_key="recommendation.use_relative",
            )
        ])

    return CheckOutcome.passed()


def _project_path_unverifiable(filepath: str, reason: str, evidence: dict) -> CheckOutcome:
    finding = DiagnosticFinding(
        check_id=ids.RDC_PROJ_003,
        title_key="proj.path.unverifiable.title",
        message_key="proj.path.unverifiable.message",
        message_args={"path": filepath, "reason": reason},
        default_severity=Severity.WARNING,
        confidence=Confidence.LOW,
        file_path=filepath,
        source_context=_project_source(filepath, "bpy.data.filepath"),
        evidence=make_evidence("saved_project_path_unverifiable", **evidence),
        recommendation_key="recommendation.verify_resource_path",
    )
    return CheckOutcome.unverifiable([finding])


@read_only_check
@mark_check(ids.RDC_PROJ_003)
def check_saved_project_path(ctx: CheckContext) -> CheckOutcome:
    """PROJ-003: Distinguish a missing .blend file from an uncheckable path."""
    filepath = ctx.blender.project_filepath()
    if not filepath:
        return CheckOutcome.skipped()

    resolution = resolve_path(ctx.paths, filepath)
    if resolution.status is not PathResolutionStatus.RESOLVED:
        return _project_path_unverifiable(
            filepath,
            resolution.reason or resolution.status.value,
            {
                "availability_state": "unverifiable",
                "path_resolution_status": resolution.status.value,
                "path_resolution_reason": resolution.reason,
            },
        )

    observation = inspect_path(ctx.filesystem, resolution.resolved_path)
    if observation.state is FilesystemState.MISSING:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_003,
                title_key="proj.path.available.title",
                message_key="proj.path.available.message",
                message_args={"path": filepath},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=filepath,
                source_context=_project_source(filepath, "bpy.data.filepath"),
                evidence=make_evidence(
                    "saved_project_file_missing",
                    availability_state="missing",
                    filesystem_reason=observation.reason,
                    filesystem_error_code=observation.error_code,
                    resolved_path_identity=resolution.resolved_path,
                ),
                recommendation_key="recommendation.restore_resource",
            )
        ])

    if observation.state in {FilesystemState.ACCESS_DENIED, FilesystemState.UNVERIFIABLE}:
        reason = (
            "Filesystem metadata access was explicitly denied."
            if observation.state is FilesystemState.ACCESS_DENIED
            else "Filesystem metadata could not be inspected."
        )
        return _project_path_unverifiable(
            filepath,
            reason,
            {
                "filesystem_state": observation.state.value,
                "filesystem_reason": observation.reason,
                "filesystem_error_code": observation.error_code,
                "path_resolution_status": resolution.status.value,
                "resolved_path_identity": resolution.resolved_path,
            },
        )

    if observation.object_type != "file":
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_003,
                title_key="proj.path.not_file.title",
                message_key="proj.path.not_file.message",
                message_args={"path": filepath, "object_type": observation.object_type},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=filepath,
                source_context=_project_source(filepath, "bpy.data.filepath"),
                evidence=make_evidence(
                    "saved_project_path_wrong_type",
                    availability_state="wrong_type",
                    observed_object_type=observation.object_type,
                    resolved_path_identity=resolution.resolved_path,
                ),
                recommendation_key="recommendation.restore_resource",
            )
        ])

    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_PROJ_004)
def check_project_relative_path_context(ctx: CheckContext) -> CheckOutcome:
    """PROJ-004: Check whether the saved project root can resolve // paths."""
    root_getter = getattr(ctx.paths, "project_root", None)
    root = root_getter() if callable(root_getter) else None
    if not root:
        finding = DiagnosticFinding(
            check_id=ids.RDC_PROJ_004,
            title_key="proj.root.unverifiable.title",
            message_key="proj.root.unverifiable.message",
            message_args={"reason": "The saved project root is unavailable."},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="project",
                owner_type="project_root_context",
                owner_name=None,
                property_path="bpy.path.abspath('//')",
            ),
            evidence=make_evidence(
                "project_root_unavailable",
                root_available=False,
                path_resolution_state="unresolved_base",
            ),
            recommendation_key="recommendation.save_project",
        )
        return CheckOutcome.unverifiable([finding])

    observation = inspect_path(ctx.filesystem, root)
    if observation.state is FilesystemState.MISSING:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_004,
                title_key="proj.root.missing.title",
                message_key="proj.root.missing.message",
                message_args={"path": root},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=root,
                source_context=make_source_context(
                    module="project",
                    owner_type="project_root_context",
                    owner_name=None,
                    property_path="bpy.path.abspath('//')",
                ),
                evidence=make_evidence(
                    "project_root_missing",
                    root_available=True,
                    filesystem_state=observation.state.value,
                    filesystem_reason=observation.reason,
                    filesystem_error_code=observation.error_code,
                ),
                recommendation_key="recommendation.verify_resource_path",
            )
        ])

    if observation.state in {FilesystemState.ACCESS_DENIED, FilesystemState.UNVERIFIABLE}:
        finding = DiagnosticFinding(
            check_id=ids.RDC_PROJ_004,
            title_key="proj.root.unverifiable.title",
            message_key="proj.root.unverifiable.message",
            message_args={"reason": observation.reason or observation.state.value},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            file_path=root,
            source_context=make_source_context(
                module="project",
                owner_type="project_root_context",
                owner_name=None,
                property_path="bpy.path.abspath('//')",
            ),
            evidence=make_evidence(
                "project_root_availability_unverifiable",
                root_available=True,
                filesystem_state=observation.state.value,
                filesystem_reason=observation.reason,
                filesystem_error_code=observation.error_code,
            ),
            recommendation_key="recommendation.verify_resource_path",
        )
        return CheckOutcome.unverifiable([finding])

    if observation.object_type != "directory":
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_004,
                title_key="proj.root.wrong_type.title",
                message_key="proj.root.wrong_type.message",
                message_args={"object_type": observation.object_type},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=root,
                source_context=make_source_context(
                    module="project",
                    owner_type="project_root_context",
                    owner_name=None,
                    property_path="bpy.path.abspath('//')",
                ),
                evidence=make_evidence(
                    "project_root_wrong_object_type",
                    root_available=True,
                    observed_object_type=observation.object_type,
                ),
                recommendation_key="recommendation.verify_resource_path",
            )
        ])

    return CheckOutcome.passed()
