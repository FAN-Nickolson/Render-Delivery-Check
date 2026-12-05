# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Compositor checks (COMP-*)."""

from __future__ import annotations
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


@read_only_check
@mark_check(ids.RDC_COMP_001)
def check_compositor_enabled(ctx: CheckContext) -> CheckOutcome:
    """COMP-001: Report whether compositing is enabled."""
    if ctx.blender.compositor_enabled():
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_COMP_001,
                title_key="comp.enabled.title",
                message_key="comp.enabled.message",
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_COMP_003)
def check_composite_output(ctx: CheckContext) -> CheckOutcome:
    """COMP-003: Detect absence of a required Composite output node."""
    if not ctx.blender.compositor_enabled():
        return CheckOutcome.skipped()

    if not ctx.blender.composite_node_present():
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_COMP_003,
                title_key="comp.composite.missing.title",
                message_key="comp.composite.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                recommendation_key="recommendation.fix_compositor",
            )
        ])
    return CheckOutcome.passed()
