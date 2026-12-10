# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Environment checks (ENV-*)."""

from __future__ import annotations

import os

from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context


@read_only_check
@mark_check(ids.RDC_ENV_001)
def check_blender_version(ctx: CheckContext) -> CheckOutcome:
    """ENV-001: Report the Blender version used to save the project."""
    version = ctx.blender.file_version()
    filepath = ctx.blender.project_filepath()

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_ENV_001,
            title_key="env.version.title",
            message_key="env.version.message",
            message_args={"version": version},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="blend_file_header",
                owner_name=os.path.basename(filepath) if filepath else None,
                property_path="bpy.data.version",
            ),
            evidence=make_evidence(
                "blend_file_version_observed",
                file_version=version,
                project_filepath_available=bool(filepath),
            ),
        )
    ])
