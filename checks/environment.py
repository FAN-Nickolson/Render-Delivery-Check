# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Environment checks (ENV-*)."""

from __future__ import annotations
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


@read_only_check
@mark_check(ids.RDC_ENV_001)
def check_blender_version(ctx: CheckContext) -> CheckOutcome:
    """ENV-001: Report the Blender version used to save the project."""
    version = ctx.blender.file_version()

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_ENV_001,
            title_key="env.version.title",
            message_key="env.version.message",
            message_args={"version": version},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            evidence={"file_version": version},
        )
    ])
