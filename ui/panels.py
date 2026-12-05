# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI Panels for RDC."""

import bpy  # type: ignore
from bpy.types import Panel


class RDC_PT_main_panel(Panel):
    bl_label = "Render Delivery Check"
    bl_idname = "RDC_PT_main_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "RDC"

    def draw(self, context):
        layout = self.layout
        props = context.window_manager.rdc_props

        col = layout.column()
        col.prop(props, "profile", text="Profile")
        col.prop(props, "scope_type", text="Scope")

        layout.operator("rdc.run_audit", icon='PLAY')

        layout.separator()

        row = layout.row()
        row.alignment = 'CENTER'
        row.label(
            text=f"Passed: {props.passed}", icon='CHECKMARK'
        )
        row.label(
            text=f"Errors: {props.errors}", icon='CANCEL'
        )

        row = layout.row()
        row.alignment = 'CENTER'
        row.label(
            text=f"Warnings: {props.warnings}", icon='ERROR'
        )
        row.label(text=f"Info: {props.info}", icon='INFO')

        layout.separator()

        row = layout.row(align=True)
        row.label(text="Filters:")
        row.prop(
            props, "filter_errors",
            toggle=True, text="Errors", icon='CANCEL'
        )
        row.prop(
            props, "filter_warnings",
            toggle=True, text="Warnings", icon='ERROR'
        )
        row.prop(
            props, "filter_info",
            toggle=True, text="Info", icon='INFO'
        )

        layout.separator()

        if len(props.findings) > 0:
            box = layout.box()
            box.label(text="Findings:")

            has_visible_findings = False
            for finding in props.findings:
                if (
                    finding.severity == 'ERROR'
                    and not props.filter_errors
                ):
                    continue
                if (
                    finding.severity == 'WARNING'
                    and not props.filter_warnings
                ):
                    continue
                if (
                    finding.severity == 'INFORMATION'
                    and not props.filter_info
                ):
                    continue

                has_visible_findings = True

                icon = 'CANCEL'
                if finding.severity == 'WARNING':
                    icon = 'ERROR'
                elif finding.severity == 'INFORMATION':
                    icon = 'INFO'

                col = box.column(align=True)
                row = col.row()
                row.label(
                    text=(
                        f"{finding.check_id}: "
                        f"{finding.title}"
                    ),
                    icon=icon
                )

                sub = col.column()
                sub.scale_y = 0.8
                sub.label(text=finding.message)

                if finding.recommendation:
                    sub.label(
                        text=f"Fix: {finding.recommendation}"
                    )

            if not has_visible_findings:
                box.label(
                    text="No findings match the active filters.",
                    icon='INFO'
                )


def register():
    bpy.utils.register_class(RDC_PT_main_panel)


def unregister():
    bpy.utils.unregister_class(RDC_PT_main_panel)
