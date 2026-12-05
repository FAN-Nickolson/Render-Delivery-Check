# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Render Output checks (OUT-*)."""

from __future__ import annotations
import os
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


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
                evidence={"path": path},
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
                # Policy elevates this to WARNING for Farm/Portable
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                file_path=path,
                evidence={"is_absolute": True},
                recommendation_key="recommendation.use_relative",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_OUT_003)
def check_output_dir_exists(ctx: CheckContext) -> CheckOutcome:
    """OUT-003: Inspect directory existence."""
    path = ctx.blender.output_path()
    if not path:
        return CheckOutcome.skipped()

    # Resolve Blender path (e.g. //render -> D:\Projects\render)
    resolved_path = ctx.paths.resolve(path)
    if not resolved_path:
        return CheckOutcome.unverifiable()

    # Get the parent directory of the output path
    # since path might be //render/frame_
    if path.endswith(("/", "\\")):
        dir_path = resolved_path
    else:
        dir_path = os.path.dirname(resolved_path)

    if not dir_path:
        # E.g., output is "C:\frame_", dirname is "C:\"
        dir_path = resolved_path

    if ctx.filesystem.metadata_access_denied(dir_path):
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.unverifiable.title",
                message_key="out.dir.unverifiable.message",
                message_args={"path": dir_path},
                default_severity=Severity.WARNING,
                confidence=Confidence.UNKNOWN,
                file_path=dir_path,
            )
        ])

    is_valid_dir = (
        ctx.filesystem.exists(dir_path)
        and ctx.filesystem.is_dir(dir_path)
    )

    if not is_valid_dir:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.missing.title",
                message_key="out.dir.missing.message",
                message_args={"path": dir_path},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=dir_path,
                recommendation_key=(
                    "recommendation.create_directory"
                ),
            )
        ])

    return CheckOutcome.passed()
