# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""External Dependencies checks (EXT-*)."""

from __future__ import annotations
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


@read_only_check
@mark_check(ids.RDC_EXT_001)
def check_missing_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-001: Detect missing image files."""
    images = ctx.blender.used_images()
    findings = []

    for img in images:
        if not img.file_path:
            continue

        resolved_path = ctx.paths.resolve(img.file_path)
        if not resolved_path:
            continue

        if not ctx.filesystem.exists(resolved_path):
            findings.append(
                DiagnosticFinding(
                    check_id=ids.RDC_EXT_001,
                    title_key="ext.image.missing.title",
                    message_key="ext.image.missing.message",
                    message_args={"name": img.name, "path": img.file_path},
                    default_severity=Severity.ERROR,
                    confidence=Confidence.HIGH,
                    datablock=img.name,
                    file_path=img.file_path,
                    recommendation_key="recommendation.restore_resource",
                )
            )

    if findings:
        return CheckOutcome.with_findings(findings)
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_EXT_002)
def check_packed_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-002: Report packed resources state."""
    count = ctx.blender.packed_images_count()

    if count > 0:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_EXT_002,
                title_key="ext.packed.title",
                message_key="ext.packed.message",
                message_args={"count": count},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                evidence={"packed_count": count},
            )
        ])
    return CheckOutcome.passed()
