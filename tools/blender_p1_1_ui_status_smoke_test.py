# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Populate the RDC panel with synthetic execution states for a visual test.

Run from Blender's Python Console after enabling RDC 1.0.3. The script does
not create or modify Blender datablocks and does not run real diagnostics.
It places one synthetic row for each CheckExecution status in the in-memory
RDC report model so the user can visually inspect the sidebar presentation.
"""

from __future__ import annotations

import importlib
import json
from types import SimpleNamespace

import bpy


def _load_package_modules():
    package = "bl_ext.user_default.render_delivery_check"
    runtime = importlib.import_module(f"{package}.ui.runtime_state")
    result = importlib.import_module(f"{package}.core.result")
    status = importlib.import_module(f"{package}.core.execution_status")
    severity = importlib.import_module(f"{package}.core.severity")
    confidence = importlib.import_module(f"{package}.core.confidence")
    ids = importlib.import_module(f"{package}.core.ids")
    i18n = importlib.import_module(f"{package}.core.i18n")
    return runtime, result, status, severity, confidence, ids, i18n


def run():
    baseline_dirty = bool(bpy.data.is_dirty)
    runtime, result, status, severity, confidence, ids, i18n = (
        _load_package_modules()
    )

    information_finding = result.DiagnosticFinding(
        check_id=ids.RDC_COMP_001,
        title_key="comp.enabled.title",
        message_key="comp.enabled.message",
        default_severity=severity.Severity.INFORMATION,
        confidence=confidence.Confidence.HIGH,
        evidence={"synthetic_test": True},
    )
    warning_finding = result.DiagnosticFinding(
        check_id=ids.RDC_OUT_002,
        title_key="out.path.absolute.title",
        message_key="out.path.absolute.message",
        default_severity=severity.Severity.WARNING,
        message_args={"path": "C:\\Synthetic\\output"},
        confidence=confidence.Confidence.HIGH,
        evidence={"synthetic_test": True},
    )

    executions = (
        result.CheckExecution(
            check_id=ids.RDC_PROJ_001,
            status=status.ExecutionStatus.PASSED,
        ),
        result.CheckExecution(
            check_id=ids.RDC_COMP_001,
            status=status.ExecutionStatus.WITH_FINDINGS,
            findings=(information_finding,),
        ),
        result.CheckExecution(
            check_id=ids.RDC_PROJ_003,
            status=status.ExecutionStatus.SKIPPED,
        ),
        result.CheckExecution(
            check_id=ids.RDC_OUT_003,
            status=status.ExecutionStatus.UNVERIFIABLE,
        ),
        result.CheckExecution(
            check_id=ids.RDC_SCENE_003,
            status=status.ExecutionStatus.EXECUTION_ERROR,
            execution_error=(
                r"RuntimeError: synthetic failure at "
                r"C:\Users\Example User\scene.blend"
            ),
        ),
        result.CheckExecution(
            check_id=ids.RDC_OUT_002,
            status=status.ExecutionStatus.WITH_FINDINGS,
            findings=(warning_finding,),
        ),
    )

    synthetic_report = SimpleNamespace(
        checks=executions,
        summary=result.compute_summary(executions),
    )
    runtime.get_runtime_state().set_report(synthetic_report, i18n.t)

    state = runtime.get_runtime_state()
    output = {
        "blender_version": bpy.app.version_string,
        "baseline_dirty": baseline_dirty,
        "final_dirty_before_console_history_update": bool(bpy.data.is_dirty),
        "synthetic_report_loaded": state.has_report,
        "execution_statuses": [row.status for row in state.executions],
        "status_counters": {
            "executed": state.executed,
            "passed": state.passed,
            "with_findings": state.with_findings,
            "skipped": state.skipped,
            "unverifiable": state.unverifiable,
            "execution_errors": state.execution_errors,
        },
        "severity_counters": {
            "errors": state.errors,
            "warnings": state.warnings,
            "information": state.info,
        },
        "information_finding_visible_by_default": runtime.finding_is_visible(
            "INFORMATION",
            show_errors=True,
            show_warnings=True,
            show_information=True,
        ),
        "execution_error_path_redacted": (
            "C:\\Users\\Example User" not in state.executions[4].execution_error
            and "[local path]" in state.executions[4].execution_error
        ),
    }
    output["result"] = (
        "PASS"
        if (
            state.has_report
            and state.skipped == 1
            and state.unverifiable == 1
            and state.execution_errors == 1
            and state.info == 1
            and output["information_finding_visible_by_default"]
            and output["execution_error_path_redacted"]
            and output["final_dirty_before_console_history_update"] == baseline_dirty
        )
        else "FAIL"
    )

    print("RDC 1.0.3 P1-1 UI STATUS SMOKE TEST")
    print(json.dumps(output, indent=2))
    print("Open the 3D Viewport > N-panel > RDC tab to inspect the synthetic rows.")


run()
