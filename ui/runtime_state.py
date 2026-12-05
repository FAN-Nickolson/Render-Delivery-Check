# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Non-persistent UI and report state for the current Blender session.

This module intentionally stores RDC state only in Python memory. It must
not attach PropertyGroup/PointerProperty storage to Scene or WindowManager.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Callable


@dataclass(frozen=True, slots=True)
class RuntimeFinding:
    severity: str
    check_id: str
    title: str
    message: str
    recommendation: str
    confidence: str


@dataclass(frozen=True, slots=True)
class RuntimeExecution:
    check_id: str
    status: str
    execution_error: str = ""


_WINDOWS_PATH_RE = re.compile(r"(?i)\b[A-Z]:[\\/][^\r\n,;\)\]]+")
_UNC_PATH_RE = re.compile(r"\\\\[^\\\s]+\\[^\\\s]+(?:\\[^\\\s]+)*")
_POSIX_PATH_RE = re.compile(r"(?<![:\w])/(?:[^/\s]+/)*[^/\s,;\)\]]+")


def _safe_execution_error(value: str | None) -> str:
    """Compact error details and redact local absolute paths for the UI."""
    if not value:
        return ""
    text = " ".join(str(value).split())
    text = _WINDOWS_PATH_RE.sub("[local path]", text)
    text = _UNC_PATH_RE.sub("[network path]", text)
    text = _POSIX_PATH_RE.sub("[local path]", text)
    if len(text) > 280:
        text = text[:279] + "…"
    return text


def finding_is_visible(
    severity: str,
    *,
    show_errors: bool,
    show_warnings: bool,
    show_information: bool,
) -> bool:
    """Apply the UI severity filters using canonical severity names."""
    if severity == "ERROR":
        return show_errors
    if severity == "WARNING":
        return show_warnings
    if severity == "INFORMATION":
        return show_information
    return False


@dataclass(slots=True)
class RuntimeAuditState:
    profile: str = "LOCAL_WORKSTATION"
    scope_type: str = "FULL"
    filter_errors: bool = True
    filter_warnings: bool = True
    filter_info: bool = True
    executed: int = 0
    passed: int = 0
    with_findings: int = 0
    skipped: int = 0
    unverifiable: int = 0
    execution_errors: int = 0
    errors: int = 0
    warnings: int = 0
    info: int = 0
    executions: tuple[RuntimeExecution, ...] = field(default_factory=tuple)
    findings: tuple[RuntimeFinding, ...] = field(default_factory=tuple)
    has_report: bool = False

    def clear_report(self) -> None:
        self.executed = 0
        self.passed = 0
        self.with_findings = 0
        self.skipped = 0
        self.unverifiable = 0
        self.execution_errors = 0
        self.errors = 0
        self.warnings = 0
        self.info = 0
        self.executions = ()
        self.findings = ()
        self.has_report = False

    def set_report(self, report, translate: Callable) -> None:
        summary = report.summary
        self.executed = int(summary["executed"])
        self.passed = int(summary["passed"])
        self.with_findings = int(summary["with_findings"])
        self.skipped = int(summary["skipped"])
        self.unverifiable = int(summary["unverifiable"])
        self.execution_errors = int(summary["execution_errors"])
        self.errors = int(summary["errors"])
        self.warnings = int(summary["warnings"])
        self.info = int(summary["information"])

        executions = []
        findings = []
        for execution in report.checks:
            executions.append(
                RuntimeExecution(
                    check_id=execution.check_id,
                    status=execution.status.value.upper(),
                    execution_error=_safe_execution_error(
                        execution.execution_error
                    ),
                )
            )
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
        self.executions = tuple(executions)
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
