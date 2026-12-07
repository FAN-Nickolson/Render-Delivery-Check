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
from .runtime_state import get_runtime_state


class MockResourceIndex:
    """Simple mock until full resource indexing is implemented."""

    def classify(self, resource: ResourceId) -> UsageClass:
        return UsageClass.UNKNOWN


class RDC_OT_run_audit(Operator):
    """Run the Render Delivery Check audit."""

    bl_idname = "rdc.run_audit"
    bl_label = "Run Audit"
    # No UNDO and no REGISTER redo history for a read-only audit.
    bl_options = set()

    def execute(self, context: Context | None) -> set[str]:
        if not context or not context.scene:
            self.report({'ERROR'}, "No active scene.")
            return {'CANCELLED'}

        runtime_state = get_runtime_state()
        profile_id = context.window_manager.rdc_profile
        scope_value = context.window_manager.rdc_scope_type

        blender_inst = BlenderInspector.from_context()
        filesystem_inst = FilesystemInspector()
        project_root = bpy.path.abspath("//") if bpy.data.filepath else ""
        paths_inst = PathResolver(project_root=project_root)
        resources_inst = MockResourceIndex()

        audit_ctx = AuditContext(
            audit_id=f"audit-{datetime.now().timestamp()}",
            started_at=datetime.now(timezone.utc),
            product_version="1.0.4",
            blender_version=blender_inst.blender_version(),
            blender=blender_inst,
            filesystem=filesystem_inst,
            paths=paths_inst,
            resources=resources_inst,
        )

        policy_engine = ProfilePolicyEngine()
        policy_ctx = get_policy_context(profile_id)
        registry = get_registry()
        runner = AuditRunner(registry=registry, policy_engine=policy_engine)

        scope_kind = ScopeKind.FULL
        requested_module = None
        requested_ids = list(registry.keys())

        if scope_value != "FULL":
            scope_kind = ScopeKind.MODULE
            try:
                requested_module = ModuleName(scope_value)
            except ValueError:
                self.report({'ERROR'}, f"Unknown audit scope: {scope_value}")
                return {'CANCELLED'}

            requested_ids = [
                cid for cid in registry.keys()
                if module_for_check_id(cid) is requested_module
            ]
            if not requested_ids:
                self.report(
                    {'WARNING'},
                    f"No checks implemented for {scope_value} yet.",
                )
                return {'CANCELLED'}

        scope = AuditScope(
            kind=scope_kind,
            requested_check_ids=tuple(requested_ids),
            requested_module=requested_module,
        )

        try:
            report = runner.run(
                scope=scope,
                audit_context=audit_ctx,
                policy_context=policy_ctx,
            )
        except Exception as exc:
            self.report({'ERROR'}, f"Audit failed: {exc}")
            return {'CANCELLED'}

        # Report counters and rows are held only by the Python runtime model.
        runtime_state.set_report(report, t)
        self.report(
            {'INFO'},
            f"Audit complete: {runtime_state.errors} errors, "
            f"{runtime_state.warnings} warnings",
        )
        return {'FINISHED'}


def register():
    bpy.utils.register_class(RDC_OT_run_audit)


def unregister():
    bpy.utils.unregister_class(RDC_OT_run_audit)
