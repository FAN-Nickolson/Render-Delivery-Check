# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Non-persistent UI and report state for the current Blender session.

This module intentionally stores RDC state only in Python memory. It must
not attach PropertyGroup/PointerProperty storage to Scene or WindowManager.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True, slots=True)
class RuntimeFinding:
    severity: str
    check_id: str
    title: str
    message: str
    recommendation: str
    confidence: str


@dataclass(slots=True)
class RuntimeAuditState:
    profile: str = "LOCAL_WORKSTATION"
    scope_type: str = "FULL"
    filter_errors: bool = True
    filter_warnings: bool = True
    filter_info: bool = True
    passed: int = 0
    errors: int = 0
    warnings: int = 0
    info: int = 0
    findings: tuple[RuntimeFinding, ...] = field(default_factory=tuple)
    has_report: bool = False

    def clear_report(self) -> None:
        self.passed = 0
        self.errors = 0
        self.warnings = 0
        self.info = 0
        self.findings = ()
        self.has_report = False

    def set_report(self, report, translate: Callable) -> None:
        summary = report.summary
        self.passed = int(summary["passed"])
        self.errors = int(summary["errors"])
        self.warnings = int(summary["warnings"])
        self.info = int(summary["information"])

        findings = []
        for execution in report.checks:
            for finding in execution.findings:
                recommendation_key = finding.recommendation_key
                findings.append(
                    RuntimeFinding(
                        severity=finding.reported_severity.value.upper(),
                        check_id=finding.check_id,
                        title=translate(finding.title_key),
                        message=translate(
                            finding.message_key,
                            **dict(finding.message_args),
                        ),
                        recommendation=(
                            translate(recommendation_key)
                            if recommendation_key else ""
                        ),
                        confidence=finding.confidence.value.upper(),
                    )
                )
        self.findings = tuple(findings)
        self.has_report = True


_STATE = RuntimeAuditState()


def get_runtime_state() -> RuntimeAuditState:
    """Return the extension's current in-memory UI state."""
    return _STATE


def reset_runtime_state() -> None:
    """Reset all RDC state without touching Blender datablocks."""
    global _STATE
    _STATE = RuntimeAuditState()
