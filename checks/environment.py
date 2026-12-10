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


@read_only_check
@mark_check(ids.RDC_ENV_002)
def check_local_render_engine_availability(ctx: CheckContext) -> CheckOutcome:
    """ENV-002: Check whether the configured engine is available locally."""
    configured = ctx.blender.render_engine()
    getter = getattr(ctx.blender, "available_render_engines", None)
    available_engines = getter() if callable(getter) else None
    valid_engine_registry = (
        isinstance(available_engines, (tuple, list, set, frozenset))
        and all(isinstance(item, str) and item.strip() for item in available_engines)
    )
    if (
        not isinstance(configured, str) or not configured.strip()
        or not valid_engine_registry
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_002,
            title_key="env.engine.unverifiable.title",
            message_key="env.engine.unverifiable.message",
            message_args={"engine": configured},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="render_engine_registry",
                owner_name=None,
                property_path="bpy.app.render_engines and Scene.render.engine",
            ),
            evidence=make_evidence(
                "local_render_engine_availability_unverifiable",
                configured_engine=configured,
                local_engine_registry_available=False,
                target_machine_availability="not_assessed",
            ),
            recommendation_key="recommendation.verify_render_engine",
        )
        return CheckOutcome.unverifiable([finding])

    available = configured in set(available_engines)
    if available:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_ENV_002,
                title_key="env.engine.available.title",
                message_key="env.engine.available.message",
                message_args={"engine": configured},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="environment",
                    owner_type="render_engine_registry",
                    owner_name=None,
                    property_path="RenderSettings.engine",
                ),
                evidence=make_evidence(
                    "configured_render_engine_available_locally",
                    configured_engine=configured,
                    locally_available=True,
                    available_engine_count=len(set(available_engines)),
                    target_machine_availability="not_assessed",
                ),
            )
        ])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_ENV_002,
            title_key="env.engine.missing.title",
            message_key="env.engine.missing.message",
            message_args={"engine": configured},
            default_severity=Severity.ERROR,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="render_engine_registry",
                owner_name=None,
                property_path="RenderSettings.engine",
            ),
            evidence=make_evidence(
                "configured_render_engine_not_available_locally",
                configured_engine=configured,
                locally_available=False,
                available_engine_count=len(set(available_engines)),
                target_machine_availability="not_assessed",
            ),
            recommendation_key="recommendation.verify_render_engine",
        )
    ])
