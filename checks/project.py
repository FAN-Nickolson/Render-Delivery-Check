# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Project integrity checks (PROJ-*)."""

from __future__ import annotations

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from .path_semantics import inspect_path, resolve_path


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
                evidence={"is_saved": False},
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
                evidence={"is_saved": True, "is_dirty": True},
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
                evidence={"is_absolute": True},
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
        evidence={"availability_state": "unverifiable", **evidence},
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
                evidence={
                    "availability_state": "missing",
                    "filesystem_reason": observation.reason,
                    "filesystem_error_code": observation.error_code,
                },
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
                evidence={
                    "availability_state": "wrong_type",
                    "observed_object_type": observation.object_type,
                },
                recommendation_key="recommendation.restore_resource",
            )
        ])

    return CheckOutcome.passed()
