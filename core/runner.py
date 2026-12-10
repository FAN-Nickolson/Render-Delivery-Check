# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Execute registered RDC checks and assemble an audit report."""

from __future__ import annotations
from dataclasses import fields, replace
from typing import Callable, Mapping, Optional, Protocol, Sequence

from .execution_status import ExecutionStatus
from .ids import module_for_check_id
from .read_only import (
    AuditContext,
    CheckContext,
    ProfilePolicyContext,
    ReadOnlyViolation,
)
from .result import (
    AuditReport,
    AuditScope,
    CheckExecution,
    DiagnosticFinding,
    CheckOutcome,
    ScopeKind,
)

CheckFunction = Callable[[CheckContext], CheckOutcome]


class PolicyEngine(Protocol):
    def apply_finding(
        self,
        finding: DiagnosticFinding,
        context: ProfilePolicyContext,
    ) -> DiagnosticFinding: ...


class RunnerError(RuntimeError):
    pass


class RegistryContractError(RunnerError):
    pass


class ScopeError(RunnerError):
    pass


class PolicyContractError(RunnerError):
    pass


_POLICY_MUTABLE_FIELDS = frozenset({
    "effective_severity", "recommendation_key"
})


class AuditRunner:
    def __init__(
        self,
        registry: Mapping[str, CheckFunction],
        *,
        policy_engine: Optional[PolicyEngine] = None,
        max_error_length: int = 500,
    ) -> None:
        if max_error_length < 80:
            raise ValueError("max_error_length must be >= 80")
        self._registry = dict(registry)
        self._policy_engine = policy_engine
        self._max_error_length = max_error_length
        self._registry_ids = tuple(self._registry.keys())
        self._validate_registry()

    def run(
        self,
        *,
        scope: AuditScope,
        audit_context: AuditContext,
        policy_context: ProfilePolicyContext,
    ) -> AuditReport:
        if not isinstance(audit_context, AuditContext):
            raise TypeError("audit_context must be AuditContext")
        if not isinstance(policy_context, ProfilePolicyContext):
            raise TypeError("policy_context must be ProfilePolicyContext")
        self._validate_scope(scope)

        check_context = CheckContext(
            audit_id=audit_context.audit_id,
            blender=audit_context.blender,
            filesystem=audit_context.filesystem,
            paths=audit_context.paths,
            resources=audit_context.resources,
        )

        executions = []
        for check_id in scope.requested_check_ids:
            check_fn = self._registry[check_id]
            execution = self._run_one(
                check_id, check_fn, check_context
            )
            executions.append(execution)

        if self._policy_engine is not None:
            executions = self._apply_policy(
                executions, policy_context
            )

        report = AuditReport.new(
            audit_id=audit_context.audit_id,
            profile_id=policy_context.profile_id,
            product_version=audit_context.product_version,
            blender_version=audit_context.blender_version,
            scope=scope,
            checks=tuple(executions),
        )
        report = replace(
            report, timestamp=audit_context.started_at
        )
        report.validate()
        return report

    def _validate_registry(self) -> None:
        if not self._registry_ids:
            raise RegistryContractError("Registry is empty")
        for registry_key, check_fn in self._registry.items():
            if not callable(check_fn):
                raise RegistryContractError(
                    f"Registered check {registry_key!r} is not callable"
                )
            try:
                module_for_check_id(registry_key)
            except ValueError as exc:
                raise RegistryContractError(str(exc))
            if getattr(check_fn, "__check_id__", None) != registry_key:
                raise RegistryContractError(
                    f"Key {registry_key} != __check_id__"
                )
            if (
                getattr(check_fn, "__rdc_read_only__", False)
                is not True
            ):
                raise RegistryContractError(
                    f"Check {registry_key} missing "
                    f"@read_only_check"
                )

    def _validate_scope(self, scope: AuditScope) -> None:
        if not isinstance(scope, AuditScope):
            raise TypeError("scope must be AuditScope")
        requested = tuple(scope.requested_check_ids)
        unknown = [
            cid for cid in requested
            if cid not in self._registry
        ]
        if unknown:
            raise ScopeError(
                f"Scope contains unregistered checks: {unknown}"
            )
        if (
            scope.kind is ScopeKind.CHECK
            and len(requested) != 1
        ):
            raise ScopeError(
                "CHECK scope must contain exactly one check"
            )
        if scope.kind is ScopeKind.MODULE:
            expected = tuple(
                cid for cid in self._registry_ids
                if module_for_check_id(cid)
                is scope.requested_module
            )
            if requested != expected:
                raise ScopeError(
                    "MODULE scope does not match registry"
                )
        if scope.kind is ScopeKind.FULL:
            if requested != self._registry_ids:
                raise ScopeError(
                    "FULL scope does not match registry"
                )

    def _run_one(
        self,
        check_id: str,
        check_fn: CheckFunction,
        context: CheckContext,
    ) -> CheckExecution:
        try:
            outcome = check_fn(context)
            self._validate_outcome(check_id, outcome)
            return CheckExecution(
                check_id=check_id,
                status=outcome.status,
                findings=outcome.findings,
            )
        except ReadOnlyViolation as exc:
            return self._execution_error(
                check_id, exc, prefix="Read-only violation"
            )
        except Exception as exc:
            return self._execution_error(check_id, exc)

    @staticmethod
    def _validate_outcome(
        check_id: str, outcome: object
    ) -> None:
        if not isinstance(outcome, CheckOutcome):
            raise TypeError(
                f"Check {check_id} must return CheckOutcome"
            )
        for finding in outcome.findings:
            if finding.check_id != check_id:
                raise ValueError("Finding ID mismatch")
            if finding.effective_severity is not None:
                raise ValueError(
                    "Checks must return raw findings "
                    "with effective_severity=None"
                )

    def _execution_error(
        self,
        check_id: str,
        exc: Exception,
        *,
        prefix: Optional[str] = None,
    ) -> CheckExecution:
        detail = " ".join(str(exc).split())
        if not detail:
            detail = "No exception message provided"
        detail = f"{type(exc).__name__}: {detail}"
        if prefix:
            detail = f"{prefix}: {detail}"
        if len(detail) > self._max_error_length:
            detail = detail[: self._max_error_length - 1] + "…"
        return CheckExecution(
            check_id=check_id,
            status=ExecutionStatus.EXECUTION_ERROR,
            execution_error=detail,
        )

    def _apply_policy(
        self,
        executions: Sequence[CheckExecution],
        context: ProfilePolicyContext,
    ) -> list[CheckExecution]:
        interpreted = []
        for execution in executions:
            if not execution.findings:
                interpreted.append(execution)
                continue
            new_findings = []
            for finding in execution.findings:
                updated = self._policy_engine.apply_finding(
                    finding, context
                )
                self._validate_policy_result(finding, updated)
                new_findings.append(updated)
            interpreted.append(
                replace(execution, findings=tuple(new_findings))
            )
        return interpreted

    @staticmethod
    def _validate_policy_result(
        original: DiagnosticFinding, updated: object
    ) -> None:
        if not isinstance(updated, DiagnosticFinding):
            raise PolicyContractError(
                "Policy engine must return DiagnosticFinding"
            )
        for item in fields(DiagnosticFinding):
            if item.name in _POLICY_MUTABLE_FIELDS:
                continue
            if (
                getattr(original, item.name)
                != getattr(updated, item.name)
            ):
                raise PolicyContractError(
                    f"Policy engine changed immutable "
                    f"field {item.name}"
                )
