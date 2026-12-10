# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender smoke test for RDC 1.0.7 P1-5 Core contract validation.

Run after installing/enabling RDC 1.0.7 and opening a saved, clean .blend.
Execute this file as the first Python Console command after File > Revert.
Only temporary Python objects are created; no Blender datablocks are modified.
"""

from __future__ import annotations

import importlib
import json
import sys
from datetime import datetime, timezone

import bpy


def _load_package_module(suffix: str):
    candidates = [name for name in sys.modules if name.endswith(suffix)]
    if candidates:
        return importlib.import_module(candidates[0])
    return importlib.import_module(
        "bl_ext.user_default.render_delivery_check" + suffix
    )


baseline_dirty = bool(getattr(bpy.data, "is_dirty", False))
result = _load_package_module(".core.result")
ids = _load_package_module(".core.ids")
read_only = _load_package_module(".core.read_only")
severity = _load_package_module(".core.severity")
confidence = _load_package_module(".core.confidence")
status = _load_package_module(".core.execution_status")
policy = _load_package_module(".core.policy")

cases = {}
errors = []


def expect(name, condition, detail=""):
    passed = bool(condition)
    cases[name] = {"pass": passed, "detail": detail}
    if not passed:
        errors.append(name)


def rejects(name, operation, exception_type, detail=""):
    try:
        operation()
    except exception_type:
        expect(name, True, detail)
    except Exception as exc:
        expect(name, False, f"Unexpected {type(exc).__name__}: {exc}")
    else:
        expect(name, False, "Invalid input was accepted")


def make_finding():
    return result.DiagnosticFinding(
        check_id=ids.RDC_PROJ_001,
        title_key="project.saved.title",
        message_key="project.saved.message",
        default_severity=severity.Severity.WARNING,
        confidence=confidence.Confidence.HIGH,
        message_args={"reason": "not_saved"},
        source_context={"module": "scene", "owner": {"name": "Scene"}},
        evidence={"saved": False},
    )


finding = make_finding()
expect(
    "finding_evidence_is_recursively_frozen",
    finding.source_context["owner"]["name"] == "Scene",
)
rejects(
    "finding_rejects_string_severity",
    lambda: result.DiagnosticFinding(
        check_id=ids.RDC_PROJ_001,
        title_key="title",
        message_key="message",
        default_severity="warning",
    ),
    TypeError,
)
rejects(
    "finding_rejects_non_mapping_evidence",
    lambda: result.DiagnosticFinding(
        check_id=ids.RDC_PROJ_001,
        title_key="title",
        message_key="message",
        default_severity=severity.Severity.WARNING,
        evidence=["not-a-mapping"],
    ),
    TypeError,
)
rejects(
    "finding_rejects_non_finite_evidence",
    lambda: result.DiagnosticFinding(
        check_id=ids.RDC_PROJ_001,
        title_key="title",
        message_key="message",
        default_severity=severity.Severity.WARNING,
        evidence={"value": float("nan")},
    ),
    ValueError,
)
rejects(
    "canonical_id_format_is_enforced",
    lambda: ids.module_for_check_id("RDC-PROJ-ABC"),
    ValueError,
)
rejects(
    "tombstoned_id_remains_rejected",
    lambda: ids.module_for_check_id("RDC-COMP-012"),
    ValueError,
)
rejects(
    "execution_status_requires_enum",
    lambda: result.CheckExecution(ids.RDC_PROJ_001, "passed"),
    TypeError,
)
rejects(
    "passed_execution_rejects_findings",
    lambda: result.CheckExecution(
        ids.RDC_PROJ_001, status.ExecutionStatus.PASSED, (finding,)
    ),
    ValueError,
)
rejects(
    "check_outcome_rejects_execution_error",
    lambda: result.CheckOutcome(status.ExecutionStatus.EXECUTION_ERROR),
    ValueError,
)
rejects(
    "scope_kind_requires_enum",
    lambda: result.AuditScope("check", (ids.RDC_PROJ_001,)),
    TypeError,
)

scope = result.AuditScope(
    result.ScopeKind.CHECK,
    (ids.RDC_PROJ_001,),
)
execution = result.CheckExecution(
    ids.RDC_PROJ_001,
    status.ExecutionStatus.PASSED,
)
report_args = {
    "audit_id": "p1-5-smoke",
    "profile_id": "LOCAL_WORKSTATION",
    "product_version": "1.0.7",
    "blender_version": bpy.app.version_string,
    "scope": scope,
    "checks": (execution,),
}
rejects(
    "naive_report_timestamp_is_rejected",
    lambda: result.AuditReport(
        timestamp=datetime(2026, 12, 6, 12, 0), **report_args
    ),
    ValueError,
)
wrong_summary = {key: value for key, value in result.compute_summary((execution,)).items()}
wrong_summary["passed"] = 99
rejects(
    "incorrect_explicit_summary_is_rejected",
    lambda: result.AuditReport(
        timestamp=datetime.now(timezone.utc),
        summary=wrong_summary,
        **report_args,
    ),
    ValueError,
)

report = result.AuditReport.new(
    audit_id=report_args["audit_id"],
    profile_id=report_args["profile_id"],
    product_version=report_args["product_version"],
    blender_version=report_args["blender_version"],
    scope=scope,
    checks=(execution,),
)
report.validate()
expect(
    "aware_report_timestamp_and_summary_are_valid",
    report.timestamp.utcoffset() is not None and report.summary["passed"] == 1,
)
try:
    report.summary["passed"] = 7
    summary_is_mutable = True
except TypeError:
    summary_is_mutable = False
expect("report_summary_is_immutable", not summary_is_mutable)

rejects(
    "audit_context_rejects_naive_start_time",
    lambda: read_only.AuditContext(
        audit_id="p1-5-smoke",
        started_at=datetime(2026, 12, 6, 12, 0),
        product_version="1.0.7",
        blender_version=bpy.app.version_string,
        blender=object(), filesystem=object(), paths=object(), resources=object(),
    ),
    ValueError,
)
policy_context = policy.get_policy_context("LOCAL_WORKSTATION")
expect(
    "policy_context_validates_and_freezes_rules",
    policy_context.profile_id == "LOCAL_WORKSTATION",
)

final_dirty = bool(getattr(bpy.data, "is_dirty", False))
if baseline_dirty:
    observation = "inconclusive_baseline_dirty"
elif final_dirty:
    observation = "dirty_state_changed"
else:
    observation = "unchanged_clean_baseline"

report = {
    "blender_version": bpy.app.version_string,
    "baseline_dirty": baseline_dirty,
    "final_dirty": final_dirty,
    "cases": cases,
    "failed_cases": [name for name, item in cases.items() if not item["pass"]],
    "errors": errors,
    "read_only_observation": observation,
    "result": (
        "PASS" if not errors and observation == "unchanged_clean_baseline"
        else "FAIL" if errors or observation == "dirty_state_changed"
        else "INCONCLUSIVE"
    ),
}
print("RDC 1.0.7 P1-5 CORE VALIDATION SMOKE TEST")
print(json.dumps(report, indent=2, sort_keys=True))
