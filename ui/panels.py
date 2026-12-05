# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI Panels for RDC."""

import bpy  # type: ignore
from bpy.types import Panel

from .runtime_state import get_runtime_state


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

        row = layout.row()
        row.alignment = 'CENTER'
        row.label(text=f"Passed: {state.passed}", icon='CHECKMARK')
        row.label(text=f"Errors: {state.errors}", icon='CANCEL')

        row = layout.row()
        row.alignment = 'CENTER'
        row.label(text=f"Warnings: {state.warnings}", icon='ERROR')
        row.label(text=f"Info: {state.info}", icon='INFO')

        layout.separator()
        row = layout.row(align=True)
        row.label(text="Filters:")
        row.prop(wm, "rdc_filter_errors", toggle=True, text="Errors", icon='CANCEL')
        row.prop(wm, "rdc_filter_warnings", toggle=True, text="Warnings", icon='ERROR')
        row.prop(wm, "rdc_filter_info", toggle=True, text="Info", icon='INFO')

        layout.separator()
        if state.findings:
            box = layout.box()
            box.label(text="Findings:")
            has_visible_findings = False

            for finding in state.findings:
                if finding.severity == "ERROR" and not wm.rdc_filter_errors:
                    continue
                if finding.severity == "WARNING" and not wm.rdc_filter_warnings:
                    continue
                if finding.severity == "INFORMATION" and not wm.rdc_filter_info:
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

            if not has_visible_findings:
                box.label(text="No findings match the active filters.", icon='INFO')
        elif state.has_report:
            layout.label(text="No diagnostic findings.", icon='CHECKMARK')
        else:
            layout.label(text="No audit has been run in this session yet.", icon='INFO')


def register():
    bpy.utils.register_class(RDC_PT_main_panel)


def unregister():
    bpy.utils.unregister_class(RDC_PT_main_panel)
