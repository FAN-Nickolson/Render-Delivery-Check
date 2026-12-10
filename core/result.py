# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Strict, immutable result contracts for the diagnostic core."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, fields, replace
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Optional

from .confidence import Confidence
from .execution_status import ExecutionStatus
from .ids import ModuleName, module_for_check_id
from .severity import Severity
from .traceability import validate_evidence_payload, validate_source_context_payload


def _require_non_empty_string(value: object, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise TypeError(f"{field_name} must be a non-empty string")


def _require_optional_string(value: object, field_name: str) -> None:
    if value is not None and not isinstance(value, str):
        raise TypeError(f"{field_name} must be str or None")
    if isinstance(value, str) and not value.strip():
        raise ValueError(f"{field_name} must not be an empty string")


def _is_aware_datetime(value: object) -> bool:
    if not isinstance(value, datetime):
        return False
    try:
        return value.tzinfo is not None and value.utcoffset() is not None
    except Exception:
        return False


def _freeze(value: Any) -> Any:
    """Recursively freeze JSON-compatible report data."""
    if isinstance(value, Enum):
        return _freeze(value.value)
    if isinstance(value, Mapping):
        frozen = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key.strip():
                raise TypeError("Evidence and context keys must be non-empty strings")
            frozen[key] = _freeze(item)
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(item) for item in value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("NaN and Infinity are not allowed in report data")
        return value
    if isinstance(value, bool):
        return value
    if isinstance(value, (str, int)) or value is None:
        return value
    raise TypeError(
        f"Report values must be JSON-compatible; got {type(value).__name__}"
    )


def _require_mapping(value: object, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")
    frozen = _freeze(value)
    # _freeze returns MappingProxyType for mappings.
    return frozen


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_thaw(item) for item in value]
    if isinstance(value, frozenset):
        return sorted((_thaw(item) for item in value), key=repr)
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
        _require_non_empty_string(self.title_key, "title_key")
        _require_non_empty_string(self.message_key, "message_key")
        if not isinstance(self.default_severity, Severity):
            raise TypeError("default_severity must be Severity")
        if self.effective_severity is not None and not isinstance(
            self.effective_severity, Severity
        ):
            raise TypeError("effective_severity must be Severity or None")
        if not isinstance(self.confidence, Confidence):
            raise TypeError("confidence must be Confidence")
        if not isinstance(self.target_dependency, bool):
            raise TypeError("target_dependency must be bool")

        for field_name in ("datablock", "property_path", "file_path", "recommendation_key"):
            _require_optional_string(getattr(self, field_name), field_name)

        object.__setattr__(
            self, "message_args", _require_mapping(self.message_args, "message_args")
        )
        source_context = _require_mapping(self.source_context, "source_context")
        evidence = _require_mapping(self.evidence, "evidence")
        if not source_context:
            raise ValueError("source_context must identify the inspection origin")
        if not evidence:
            raise ValueError("evidence must contain an explicit observation")
        validate_source_context_payload(source_context)
        validate_evidence_payload(evidence)
        object.__setattr__(self, "source_context", source_context)
        object.__setattr__(self, "evidence", evidence)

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
            raise TypeError("CheckOutcome.status must be an ExecutionStatus")
        try:
            findings = tuple(self.findings)
        except TypeError as exc:
            raise TypeError("CheckOutcome.findings must be iterable") from exc
        for finding in findings:
            if not isinstance(finding, DiagnosticFinding):
                raise TypeError("CheckOutcome.findings must contain DiagnosticFinding")
        object.__setattr__(self, "findings", findings)

        if self.status is ExecutionStatus.PASSED and findings:
            raise ValueError("PASSED outcome must not contain findings")
        if self.status is ExecutionStatus.WITH_FINDINGS and not findings:
            raise ValueError("WITH_FINDINGS outcome requires at least one finding")
        if self.status is ExecutionStatus.SKIPPED and findings:
            raise ValueError("SKIPPED outcome must not contain findings")
        if self.status is ExecutionStatus.EXECUTION_ERROR:
            raise ValueError("Checks must not return EXECUTION_ERROR")

    @classmethod
    def passed(cls) -> "CheckOutcome":
        return cls(status=ExecutionStatus.PASSED)

    @classmethod
    def with_findings(cls, findings: Iterable[DiagnosticFinding]) -> "CheckOutcome":
        return cls(status=ExecutionStatus.WITH_FINDINGS, findings=tuple(findings))

    @classmethod
    def skipped(cls) -> "CheckOutcome":
        return cls(status=ExecutionStatus.SKIPPED)

    @classmethod
    def unverifiable(
        cls, findings: Iterable[DiagnosticFinding] = ()
    ) -> "CheckOutcome":
        return cls(status=ExecutionStatus.UNVERIFIABLE, findings=tuple(findings))


@dataclass(frozen=True)
class CheckExecution:
    check_id: str
    status: ExecutionStatus
    findings: tuple[DiagnosticFinding, ...] = ()
    execution_error: Optional[str] = None

    def __post_init__(self) -> None:
        module_for_check_id(self.check_id)
        if not isinstance(self.status, ExecutionStatus):
            raise TypeError("CheckExecution.status must be an ExecutionStatus")
        try:
            findings = tuple(self.findings)
        except TypeError as exc:
            raise TypeError("CheckExecution.findings must be iterable") from exc
        for finding in findings:
            if not isinstance(finding, DiagnosticFinding):
                raise TypeError("CheckExecution.findings must contain DiagnosticFinding")
            if finding.check_id != self.check_id:
                raise ValueError(
                    f"Finding check_id {finding.check_id} != Execution {self.check_id}"
                )
        object.__setattr__(self, "findings", findings)

        if self.execution_error is not None:
            if not isinstance(self.execution_error, str):
                raise TypeError("execution_error must be str or None")
            if not self.execution_error.strip():
                raise ValueError("execution_error must not be empty")

        if self.status is ExecutionStatus.PASSED:
            if findings or self.execution_error is not None:
                raise ValueError("PASSED must have no findings and no execution_error")
        elif self.status is ExecutionStatus.WITH_FINDINGS:
            if not findings or self.execution_error is not None:
                raise ValueError("WITH_FINDINGS requires findings and no execution_error")
        elif self.status is ExecutionStatus.SKIPPED:
            if findings or self.execution_error is not None:
                raise ValueError("SKIPPED must have no findings and no execution_error")
        elif self.status is ExecutionStatus.UNVERIFIABLE:
            if self.execution_error is not None:
                raise ValueError("UNVERIFIABLE must have no execution_error")
        elif self.status is ExecutionStatus.EXECUTION_ERROR:
            if findings or self.execution_error is None:
                raise ValueError("EXECUTION_ERROR requires no findings and a non-empty execution_error")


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
        if not isinstance(self.kind, ScopeKind):
            raise TypeError("AuditScope.kind must be ScopeKind")
        if self.requested_module is not None and not isinstance(
            self.requested_module, ModuleName
        ):
            raise TypeError("AuditScope.requested_module must be ModuleName or None")
        try:
            requested_ids = tuple(self.requested_check_ids)
        except TypeError as exc:
            raise TypeError("AuditScope.requested_check_ids must be iterable") from exc
        if not requested_ids:
            raise ValueError("AuditScope requires at least one check_id")
        if len(set(requested_ids)) != len(requested_ids):
            raise ValueError("requested_check_ids must be unique")
        for check_id in requested_ids:
            module_for_check_id(check_id)
        object.__setattr__(self, "requested_check_ids", requested_ids)

        if self.kind is ScopeKind.CHECK:
            if len(requested_ids) != 1:
                raise ValueError("CHECK scope requires exactly one check_id")
            if self.requested_module is not None:
                raise ValueError("CHECK scope must not set requested_module")
        elif self.kind is ScopeKind.MODULE:
            if self.requested_module is None:
                raise ValueError("MODULE scope requires requested_module")
            for check_id in requested_ids:
                if module_for_check_id(check_id) is not self.requested_module:
                    raise ValueError(
                        f"{check_id} does not belong to {self.requested_module.value}"
                    )
        elif self.requested_module is not None:
            raise ValueError("FULL scope must not set requested_module")


def compute_summary(checks: Iterable[CheckExecution]) -> Mapping[str, int]:
    counters = {
        "executed": 0,
        "passed": 0,
        "with_findings": 0,
        "skipped": 0,
        "unverifiable": 0,
        "execution_errors": 0,
        "errors": 0,
        "warnings": 0,
        "information": 0,
    }
    for execution in checks:
        if not isinstance(execution, CheckExecution):
            raise TypeError("compute_summary expects CheckExecution items")
        if execution.status is ExecutionStatus.SKIPPED:
            counters["skipped"] += 1
            continue
        counters["executed"] += 1
        if execution.status is ExecutionStatus.PASSED:
            counters["passed"] += 1
        elif execution.status is ExecutionStatus.WITH_FINDINGS:
            counters["with_findings"] += 1
        elif execution.status is ExecutionStatus.UNVERIFIABLE:
            counters["unverifiable"] += 1
        elif execution.status is ExecutionStatus.EXECUTION_ERROR:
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
    summary: Optional[Mapping[str, int]] = None

    def __post_init__(self) -> None:
        _require_non_empty_string(self.audit_id, "audit_id")
        _require_non_empty_string(self.profile_id, "profile_id")
        _require_non_empty_string(self.product_version, "product_version")
        _require_non_empty_string(self.blender_version, "blender_version")
        if not _is_aware_datetime(self.timestamp):
            raise ValueError("AuditReport.timestamp must be timezone-aware")
        if not isinstance(self.scope, AuditScope):
            raise TypeError("AuditReport.scope must be AuditScope")
        try:
            checks = tuple(self.checks)
        except TypeError as exc:
            raise TypeError("AuditReport.checks must be iterable") from exc
        for execution in checks:
            if not isinstance(execution, CheckExecution):
                raise TypeError("AuditReport.checks must contain CheckExecution")
        object.__setattr__(self, "checks", checks)

        expected_summary = compute_summary(checks)
        if self.summary is not None:
            supplied = _validate_summary(self.summary)
            if dict(supplied) != dict(expected_summary):
                raise ValueError("AuditReport.summary does not match checks")
        object.__setattr__(self, "summary", expected_summary)
        self._validate_structure()

    def _validate_structure(self) -> None:
        seen: set[str] = set()
        for execution in self.checks:
            if execution.check_id in seen:
                raise ValueError(f"Duplicate check_id: {execution.check_id}")
            seen.add(execution.check_id)

        actual = tuple(execution.check_id for execution in self.checks)
        requested = tuple(self.scope.requested_check_ids)
        if actual != requested:
            raise ValueError("checks do not match scope requested_check_ids")

    def validate(self) -> None:
        """Revalidate report invariants without modifying the report."""
        if not _is_aware_datetime(self.timestamp):
            raise ValueError("AuditReport.timestamp must be timezone-aware")
        self._validate_structure()
        expected_summary = compute_summary(self.checks)
        if dict(self.summary) != dict(expected_summary):
            raise ValueError("AuditReport.summary does not match checks")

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
        from datetime import timezone

        return cls(
            audit_id=audit_id,
            timestamp=datetime.now(timezone.utc),
            profile_id=profile_id,
            product_version=product_version,
            blender_version=blender_version,
            scope=scope,
            checks=tuple(checks),
        )


def _validate_summary(value: object) -> Mapping[str, int]:
    if not isinstance(value, Mapping):
        raise TypeError("AuditReport.summary must be a mapping")
    expected_keys = {
        "executed", "passed", "with_findings", "skipped",
        "unverifiable", "execution_errors", "errors", "warnings",
        "information",
    }
    if set(value.keys()) != expected_keys:
        raise ValueError("AuditReport.summary has missing or unknown counters")
    normalized: dict[str, int] = {}
    for key, count in value.items():
        if not isinstance(key, str):
            raise TypeError("AuditReport.summary keys must be strings")
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError(f"AuditReport.summary[{key!r}] must be int")
        if count < 0:
            raise ValueError(f"AuditReport.summary[{key!r}] must be >= 0")
        normalized[key] = count
    return MappingProxyType(normalized)
