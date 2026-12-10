# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI Panels for RDC."""

import bpy  # type: ignore
from bpy.types import Panel

from .runtime_state import get_runtime_state, finding_is_visible


class RDC_PT_main_panel(Panel):
    bl_label = "Render Delivery Check"
    bl_idname = "RDC_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RDC"

    def draw(self, context):
        layout = self.layout
        wm = context.window_manager
        state = get_runtime_state()

        col = layout.column()
        col.prop(wm, "rdc_profile", text="Profile")
        col.prop(wm, "rdc_scope_type", text="Scope")

        layout.operator("rdc.run_audit", icon='PLAY')
        layout.separator()

        if state.has_report:
            status_box = layout.box()
            status_box.label(text="Check Execution Status")

            row = status_box.row(align=True)
            row.label(text=f"Executed: {state.executed}")
            row.label(text=f"Passed: {state.passed}", icon='CHECKMARK')

            row = status_box.row(align=True)
            row.label(text=f"With findings: {state.with_findings}", icon='INFO')
            row.label(text=f"Skipped: {state.skipped}", icon='PAUSE')

            row = status_box.row(align=True)
            row.label(text=f"Unverifiable: {state.unverifiable}", icon='QUESTION')
            row.label(
                text=f"Execution errors: {state.execution_errors}",
                icon='CANCEL',
            )

            non_passed = [
                execution for execution in state.executions
                if execution.status != "PASSED"
            ]
            if non_passed:
                details = status_box.column(align=True)
                details.label(text="Checks requiring attention:")
                status_labels = {
                    "WITH_FINDINGS": ("Findings reported", "INFO"),
                    "SKIPPED": ("Skipped", "PAUSE"),
                    "UNVERIFIABLE": ("Unverifiable", "QUESTION"),
                    "EXECUTION_ERROR": ("Execution error", "CANCEL"),
                }
                for execution in non_passed:
                    label, icon = status_labels.get(
                        execution.status, (execution.status.title(), "QUESTION")
                    )
                    item = details.row(align=True)
                    item.label(text=f"{execution.check_id}: {label}", icon=icon)
                    if execution.execution_error:
                        details.label(text=execution.execution_error)
            else:
                status_box.label(text="All requested checks passed.", icon='CHECKMARK')

            severity_box = layout.box()
            severity_box.label(text="Finding Severity")
            row = severity_box.row(align=True)
            row.label(text=f"Errors: {state.errors}", icon='CANCEL')
            row.label(text=f"Warnings: {state.warnings}", icon='ERROR')
            row.label(text=f"Information: {state.info}", icon='INFO')

        layout.separator()
        row = layout.row(align=True)
        row.label(text="Filters:")
        row.prop(wm, "rdc_filter_errors", toggle=True, text="Errors", icon='CANCEL')
        row.prop(wm, "rdc_filter_warnings", toggle=True, text="Warnings", icon='ERROR')
        row.prop(wm, "rdc_filter_info", toggle=True, text="Information", icon='INFO')

        layout.separator()
        if state.findings:
            box = layout.box()
            box.label(text="Findings:")
            has_visible_findings = False

            for finding in state.findings:
                if not finding_is_visible(
                    finding.severity,
                    show_errors=wm.rdc_filter_errors,
                    show_warnings=wm.rdc_filter_warnings,
                    show_information=wm.rdc_filter_info,
                ):
                    continue

                has_visible_findings = True
                icon = {
                    "ERROR": "CANCEL",
                    "WARNING": "ERROR",
                    "INFORMATION": "INFO",
                }.get(finding.severity, "QUESTION")

                col = box.column(align=True)
                row = col.row()
                row.label(text=f"{finding.check_id}: {finding.title}", icon=icon)
                sub = col.column()
                sub.scale_y = 0.8
                sub.label(text=finding.message)
                if finding.recommendation:
                    sub.label(text=f"Recommendation: {finding.recommendation}")
                if finding.evidence_lines or finding.source_lines:
                    trace_box = col.box()
                    trace_box.label(text="Evidence & Source", icon='INFO')
                    trace_col = trace_box.column(align=True)
                    for line in finding.evidence_lines:
                        trace_col.label(text=line)
                    for line in finding.source_lines:
                        trace_col.label(text=line)

            if not has_visible_findings:
                box.label(text="No findings match the active filters.", icon='INFO')
        elif state.has_report:
            if state.skipped or state.unverifiable or state.execution_errors:
                layout.label(
                    text=(
                        "No findings were reported. Review execution "
                        "statuses above."
                    ),
                    icon='INFO',
                )
            else:
                layout.label(text="No diagnostic findings.", icon='CHECKMARK')
        else:
            layout.label(text="No audit has been run in this session yet.", icon='INFO')


def register():
    bpy.utils.register_class(RDC_PT_main_panel)


def unregister():
    bpy.utils.unregister_class(RDC_PT_main_panel)
