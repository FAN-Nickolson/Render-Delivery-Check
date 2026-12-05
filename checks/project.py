# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Project integrity checks (PROJ-*)."""

from __future__ import annotations
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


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


@read_only_check
@mark_check(ids.RDC_PROJ_003)
def check_saved_project_path(ctx: CheckContext) -> CheckOutcome:
    """PROJ-003: Check if the .blend file actually exists on disk."""
    filepath = ctx.blender.project_filepath()
    if not filepath:
        return CheckOutcome.skipped()

    if not ctx.filesystem.exists(filepath):
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_PROJ_003,
                title_key="proj.path.available.title",
                message_key="proj.path.available.message",
                message_args={"path": filepath},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=filepath,
                recommendation_key="recommendation.restore_resource",
            )
        ])

    return CheckOutcome.passed()
