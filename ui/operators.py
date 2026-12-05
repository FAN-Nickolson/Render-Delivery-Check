# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI Operators for RDC."""

import bpy  # type: ignore
from datetime import datetime, timezone
from bpy.types import Operator, Context

from ..core.registry import get_registry
from ..core.runner import AuditRunner
from ..core.result import AuditScope, ScopeKind
from ..core.policy import ProfilePolicyEngine, get_policy_context
from ..core.read_only import AuditContext, ResourceId, UsageClass
from ..core.i18n import t
from ..core.ids import ModuleName, module_for_check_id

from ..inspection.blender_data import BlenderInspector
from ..inspection.filesystem import FilesystemInspector
from ..inspection.paths import PathResolver


class MockResourceIndex:
    """Simple mock until full resource indexing is implemented."""

    def classify(self, resource: ResourceId) -> UsageClass:
        return UsageClass.UNKNOWN


class RDC_OT_run_audit(Operator):
    """Run the Render Delivery Check audit"""

    bl_idname = "rdc.run_audit"
    bl_label = "Run Audit"
    # A read-only audit must not create an undo step.
    bl_options = {'REGISTER'}

    def execute(  # type: ignore[override]
        self,
        context: Context | None,
    ) -> set[str]:
        if not context or not context.scene:
            self.report({'ERROR'}, "No active scene.")
            return {'CANCELLED'}

        scene = context.scene
        props = context.window_manager.rdc_props

        # 1. Setup Context
        blender_inst = BlenderInspector.from_context()
        filesystem_inst = FilesystemInspector()
        # Blender-relative paths have no reliable project base until the .blend is saved.
        project_root = (
            bpy.path.abspath("//") if bpy.data.filepath else ""
        )
        paths_inst = PathResolver(project_root=project_root)
        resources_inst = MockResourceIndex()

        audit_ctx = AuditContext(
            audit_id=f"audit-{datetime.now().timestamp()}",
            started_at=datetime.now(timezone.utc),
            product_version="1.0.1",
            blender_version=blender_inst.blender_version(),
            blender=blender_inst,
            filesystem=filesystem_inst,
            paths=paths_inst,
            resources=resources_inst,
        )

        # 2. Setup Runner & Policy
        policy_engine = ProfilePolicyEngine()
        policy_ctx = get_policy_context(props.profile)
        registry = get_registry()
        runner = AuditRunner(registry=registry, policy_engine=policy_engine)

        # 3. Determine Scope
        scope_kind = ScopeKind.FULL
        requested_module = None
        requested_ids = list(registry.keys())

        if props.scope_type != 'FULL':
            scope_kind = ScopeKind.MODULE
            requested_module = ModuleName(props.scope_type)
            requested_ids = [
                cid for cid in registry.keys()
                if module_for_check_id(cid) is requested_module
            ]

            if not requested_ids:
                msg = f"No checks implemented for {props.scope_type} yet."
                self.report({'WARNING'}, msg)
                return {'CANCELLED'}

        scope = AuditScope(
            kind=scope_kind,
            requested_check_ids=tuple(requested_ids),
            requested_module=requested_module
        )

        # 4. Execute
        try:
            report = runner.run(
                scope=scope,
                audit_context=audit_ctx,
                policy_context=policy_ctx
            )
        except Exception as e:
            self.report({'ERROR'}, f"Audit failed: {e}")
            return {'CANCELLED'}

        # 5. Map results to UI
        props.passed = report.summary['passed']
        props.errors = report.summary['errors']
        props.warnings = report.summary['warnings']
        props.info = report.summary['information']

        props.findings.clear()
        for check_execution in report.checks:
            for finding in check_execution.findings:
                item = props.findings.add()
                item.severity = finding.reported_severity.value.upper()
                item.check_id = finding.check_id
                item.title = t(finding.title_key)
                item.message = t(
                    finding.message_key, **finding.message_args
                )

                rec_key = finding.recommendation_key
                item.recommendation = t(rec_key) if rec_key else ""
                item.confidence = finding.confidence.value.upper()

        msg = (
            f"Audit complete: {props.errors} errors, "
            f"{props.warnings} warnings"
        )
        self.report({'INFO'}, msg)
        return {'FINISHED'}


def register():
    bpy.utils.register_class(RDC_OT_run_audit)


def unregister():
    bpy.utils.unregister_class(RDC_OT_run_audit)
