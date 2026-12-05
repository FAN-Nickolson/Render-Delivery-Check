# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Result model for the diagnostic core."""

from __future__ import annotations
import math
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Optional

from .confidence import Confidence
from .execution_status import ExecutionStatus
from .ids import ModuleName, module_for_check_id
from .severity import Severity


def _freeze(value: Any) -> Any:
    if isinstance(value, Enum):
        return _freeze(value.value)
    if isinstance(value, Mapping):
        for key in value.keys():
            if not isinstance(key, str):
                raise TypeError(
                    f"Evidence keys must be strings; got "
                    f"{type(key).__name__}"
                )
        return MappingProxyType(
            {k: _freeze(v) for k, v in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(v) for v in value)
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ValueError(
                "NaN and Infinity are not allowed in report data"
            )
        return value
    if isinstance(value, bool):
        return value
    if isinstance(value, (str, int)) or value is None:
        return value
    raise TypeError(
        f"Report values must be JSON-compatible; got "
        f"{type(value).__name__}"
    )


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_thaw(v) for v in value]
    if isinstance(value, frozenset):
        return sorted(_thaw(v) for v in value)
    return value


@dataclass(frozen=True)
class DiagnosticFinding:
    check_id: str
    title_key: str
    message_key: str
    default_severity: Severity
    message_args: Mapping[str, Any] = field(default_factory=dict)
    effective_severity: Optional[Severity] = None
    confidence: Confidence = Confidence.UNKNOWN
    target_dependency: bool = False
    datablock: Optional[str] = None
    property_path: Optional[str] = None
    file_path: Optional[str] = None
    source_context: Mapping[str, Any] = field(default_factory=dict)
    evidence: Mapping[str, Any] = field(default_factory=dict)
    recommendation_key: Optional[str] = None

    def __post_init__(self) -> None:
        module_for_check_id(self.check_id)
        if not isinstance(self.default_severity, Severity):
            raise TypeError("default_severity must be Severity")
        if (
            self.effective_severity is not None
            and not isinstance(self.effective_severity, Severity)
        ):
            raise TypeError(
                "effective_severity must be Severity or None"
            )
        if not isinstance(self.confidence, Confidence):
            raise TypeError("confidence must be Confidence")

        object.__setattr__(
            self, "message_args", _freeze(self.message_args)
        )
        object.__setattr__(
            self, "source_context", _freeze(self.source_context)
        )
        object.__setattr__(self, "evidence", _freeze(self.evidence))

    @property
    def module(self) -> ModuleName:
        return module_for_check_id(self.check_id)

    @property
    def reported_severity(self) -> Severity:
        return self.effective_severity or self.default_severity

    def with_effective_severity(
        self, severity: Optional[Severity]
    ) -> "DiagnosticFinding":
        return replace(self, effective_severity=severity)


@dataclass(frozen=True)
class CheckOutcome:
    status: ExecutionStatus
    findings: tuple[DiagnosticFinding, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, ExecutionStatus):
            raise TypeError(
                "CheckOutcome.status must be an ExecutionStatus"
            )
        object.__setattr__(self, "findings", tuple(self.findings))
        for finding in self.findings:
            if not isinstance(finding, DiagnosticFinding):
                raise TypeError(
                    "CheckOutcome.findings must contain "
                    "DiagnosticFinding"
                )
        if self.status is ExecutionStatus.PASSED and self.findings:
            raise ValueError(
                "PASSED outcome must not contain findings"
            )
        if (
            self.status is ExecutionStatus.WITH_FINDINGS
            and not self.findings
        ):
            raise ValueError(
                "WITH_FINDINGS outcome requires at least one finding"
            )
        if self.status is ExecutionStatus.SKIPPED and self.findings:
            raise ValueError(
                "SKIPPED outcome must not contain findings"
            )
        if self.status is ExecutionStatus.EXECUTION_ERROR:
            raise ValueError(
                "Checks must not return EXECUTION_ERROR"
            )

    @classmethod
    def passed(cls) -> "CheckOutcome":
        return cls(status=ExecutionStatus.PASSED)

    @classmethod
    def with_findings(
        cls, findings: Iterable[DiagnosticFinding]
    ) -> "CheckOutcome":
        return cls(
            status=ExecutionStatus.WITH_FINDINGS,
            findings=tuple(findings),
        )

    @classmethod
    def skipped(cls) -> "CheckOutcome":
        return cls(status=ExecutionStatus.SKIPPED)

    @classmethod
    def unverifiable(
        cls, findings: Iterable[DiagnosticFinding] = ()
    ) -> "CheckOutcome":
        return cls(
            status=ExecutionStatus.UNVERIFIABLE,
            findings=tuple(findings),
        )


@dataclass(frozen=True)
class CheckExecution:
    check_id: str
    status: ExecutionStatus
    findings: tuple[DiagnosticFinding, ...] = ()
    execution_error: Optional[str] = None

    def __post_init__(self) -> None:
        module_for_check_id(self.check_id)
        object.__setattr__(self, "findings", tuple(self.findings))
        for finding in self.findings:
            if finding.check_id != self.check_id:
                raise ValueError(
                    f"Finding check_id {finding.check_id} != "
                    f"Execution {self.check_id}"
                )

        if self.status is ExecutionStatus.PASSED:
            if self.findings or self.execution_error is not None:
                raise ValueError(
                    "PASSED must have no findings "
                    "and no execution_error"
                )
        elif self.status is ExecutionStatus.WITH_FINDINGS:
            if not self.findings or self.execution_error is not None:
                raise ValueError(
                    "WITH_FINDINGS must have findings "
                    "and no execution_error"
                )
        elif self.status is ExecutionStatus.SKIPPED:
            if self.findings or self.execution_error is not None:
                raise ValueError(
                    "SKIPPED must have no findings "
                    "and no execution_error"
                )
        elif self.status is ExecutionStatus.UNVERIFIABLE:
            if self.execution_error is not None:
                raise ValueError(
                    "UNVERIFIABLE must have no execution_error"
                )
        elif self.status is ExecutionStatus.EXECUTION_ERROR:
            if self.findings or not self.execution_error:
                raise ValueError(
                    "EXECUTION_ERROR requires no findings "
                    "and a non-empty execution_error"
                )


class ScopeKind(Enum):
    FULL = "full"
    MODULE = "module"
    CHECK = "check"


@dataclass(frozen=True)
class AuditScope:
    kind: ScopeKind
    requested_check_ids: tuple[str, ...]
    requested_module: Optional[ModuleName] = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "requested_check_ids", tuple(self.requested_check_ids)
        )
        if not self.requested_check_ids:
            raise ValueError(
                "AuditScope requires at least one check_id"
            )
        if len(set(self.requested_check_ids)) != len(
            self.requested_check_ids
        ):
            raise ValueError("requested_check_ids must be unique")
        for cid in self.requested_check_ids:
            module_for_check_id(cid)

        if self.kind is ScopeKind.CHECK:
            if len(self.requested_check_ids) != 1:
                raise ValueError(
                    "CHECK scope requires exactly one check_id"
                )
            if self.requested_module is not None:
                raise ValueError(
                    "CHECK scope must not set requested_module"
                )
        elif self.kind is ScopeKind.MODULE:
            if self.requested_module is None:
                raise ValueError(
                    "MODULE scope requires requested_module"
                )
            for cid in self.requested_check_ids:
                if (
                    module_for_check_id(cid)
                    is not self.requested_module
                ):
                    raise ValueError(
                        f"{cid} does not belong to "
                        f"{self.requested_module}"
                    )
        elif self.kind is ScopeKind.FULL:
            if self.requested_module is not None:
                raise ValueError(
                    "FULL scope must not set requested_module"
                )


def compute_summary(
    checks: Iterable[CheckExecution],
) -> Mapping[str, int]:
    counters = {
        "executed": 0, "passed": 0, "with_findings": 0, "skipped": 0,
        "unverifiable": 0, "execution_errors": 0,
        "errors": 0, "warnings": 0, "information": 0,
    }
    for execution in checks:
        if execution.status is ExecutionStatus.SKIPPED:
            counters["skipped"] += 1
            continue
        counters["executed"] += 1
        status = execution.status
        if status is ExecutionStatus.PASSED:
            counters["passed"] += 1
        elif status is ExecutionStatus.WITH_FINDINGS:
            counters["with_findings"] += 1
        elif status is ExecutionStatus.UNVERIFIABLE:
            counters["unverifiable"] += 1
        elif status is ExecutionStatus.EXECUTION_ERROR:
            counters["execution_errors"] += 1

        for finding in execution.findings:
            severity = finding.reported_severity
            if severity is Severity.ERROR:
                counters["errors"] += 1
            elif severity is Severity.WARNING:
                counters["warnings"] += 1
            elif severity is Severity.INFORMATION:
                counters["information"] += 1
    return MappingProxyType(counters)


@dataclass(frozen=True)
class AuditReport:
    audit_id: str
    timestamp: datetime
    profile_id: str
    product_version: str
    blender_version: str
    scope: AuditScope
    checks: tuple[CheckExecution, ...] = ()
    summary: Mapping[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "checks", tuple(self.checks))
        object.__setattr__(
            self, "summary", compute_summary(self.checks)
        )
        self._validate_structure()

    def _validate_structure(self) -> None:
        seen: set[str] = set()
        for execution in self.checks:
            if execution.check_id in seen:
                raise ValueError(
                    f"Duplicate check_id: {execution.check_id}"
                )
            seen.add(execution.check_id)

        actual = tuple(e.check_id for e in self.checks)
        requested = tuple(self.scope.requested_check_ids)
        if actual != requested:
            raise ValueError(
                "checks do not match scope requested_check_ids"
            )

    def validate(self) -> None:
        self._validate_structure()

    @classmethod
    def new(
        cls,
        *,
        audit_id: str,
        profile_id: str,
        product_version: str,
        blender_version: str,
        scope: AuditScope,
        checks: Iterable[CheckExecution] = (),
    ) -> "AuditReport":
        return cls(
            audit_id=audit_id,
            timestamp=datetime.now(timezone.utc),
            profile_id=profile_id,
            product_version=product_version,
            blender_version=blender_version,
            scope=scope,
            checks=tuple(checks),
        )
