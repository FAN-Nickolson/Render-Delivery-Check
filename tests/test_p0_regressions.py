"""Regression tests for the RDC 1.0.1–1.0.3 fixes.

Run from the extracted source tree with:
    python -m unittest discover -s tests -v

Blender-facing registration is tested with a deliberately small bpy stub.
Actual Blender integration still requires running the extension in Blender.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


# The package root imports bpy. This stub is sufficient for pure-Python tests
# and for verifying callback-backed UI property registration.
def _install_bpy_stub() -> None:
    if "bpy" in sys.modules:
        return

    bpy = types.ModuleType("bpy")
    bpy_types = types.ModuleType("bpy.types")
    bpy_props = types.ModuleType("bpy.props")

    class PropertyGroup:
        pass

    class Operator:
        pass

    class Panel:
        pass

    class Context:
        pass

    class Scene:
        pass

    class WindowManager:
        pass

    def _property_factory(kind):
        def factory(**kwargs):
            return {"kind": kind, **kwargs}
        return factory

    for name in (
        "StringProperty", "IntProperty", "CollectionProperty",
        "EnumProperty", "BoolProperty", "PointerProperty",
    ):
        setattr(bpy_props, name, _property_factory(name))

    bpy_types.PropertyGroup = PropertyGroup
    bpy_types.Operator = Operator
    bpy_types.Panel = Panel
    bpy_types.Context = Context
    bpy_types.Scene = Scene
    bpy_types.WindowManager = WindowManager

    class Utils:
        @staticmethod
        def register_class(_cls):
            return None

        @staticmethod
        def unregister_class(_cls):
            return None

    bpy.types = bpy_types
    bpy.props = bpy_props
    bpy.utils = Utils()

    sys.modules["bpy"] = bpy
    sys.modules["bpy.types"] = bpy_types
    sys.modules["bpy.props"] = bpy_props


_install_bpy_stub()

# Make the extracted package importable when tests are run from any directory.
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if "rdc_fix_work" not in sys.modules:
    package_spec = importlib.util.spec_from_file_location(
        "rdc_fix_work",
        PACKAGE_ROOT / "__init__.py",
        submodule_search_locations=[str(PACKAGE_ROOT)],
    )
    package_module = importlib.util.module_from_spec(package_spec)
    sys.modules["rdc_fix_work"] = package_module
    assert package_spec.loader is not None
    package_spec.loader.exec_module(package_module)


class PathResolverRegressionTests(unittest.TestCase):
    def setUp(self):
        module = importlib.import_module("rdc_fix_work.inspection.paths")
        self.PathResolver = module.PathResolver

    def test_blender_relative_path_is_not_absolute(self):
        self.assertFalse(self.PathResolver.is_absolute("//textures/albedo.png"))
        self.assertTrue(self.PathResolver.is_blender_relative("//textures/albedo.png"))

    def test_blender_relative_path_resolves_against_project_root(self):
        with TemporaryDirectory() as project_root:
            resolver = self.PathResolver(project_root)
            expected = os.path.normpath(
                os.path.join(project_root, "textures", "albedo.png")
            )
            self.assertEqual(
                resolver.resolve("//textures/albedo.png"),
                expected,
            )

    def test_blender_relative_path_is_unverifiable_without_project_root(self):
        resolver = self.PathResolver(None)
        self.assertIsNone(resolver.resolve("//textures/albedo.png"))

    def test_plain_relative_path_is_not_resolved_by_guessing_cwd(self):
        resolver = self.PathResolver(os.getcwd())
        self.assertIsNone(resolver.resolve("textures/albedo.png"))
        self.assertFalse(self.PathResolver.is_absolute("textures/albedo.png"))

    def test_absolute_path_remains_absolute(self):
        absolute = os.path.abspath(os.path.join("somewhere", "file.exr"))
        resolver = self.PathResolver(os.getcwd())
        self.assertTrue(self.PathResolver.is_absolute(absolute))
        self.assertEqual(resolver.resolve(absolute), os.path.normpath(absolute))


class CompositorCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.compat = importlib.import_module(
            "rdc_fix_work.inspection.compatibility"
        )

    def test_blender_45_requires_use_nodes_and_render_compositing(self):
        tree = types.SimpleNamespace(nodes=[])
        scene = types.SimpleNamespace(
            render=types.SimpleNamespace(use_compositing=True),
            use_nodes=True,
            node_tree=tree,
        )
        self.assertTrue(self.compat.compositor_is_enabled(scene))

        scene.use_nodes = False
        self.assertFalse(self.compat.compositor_is_enabled(scene))

        scene.use_nodes = True
        scene.render.use_compositing = False
        self.assertFalse(self.compat.compositor_is_enabled(scene))

    def test_blender_5x_ignores_deprecated_use_nodes(self):
        scene = types.SimpleNamespace(
            render=types.SimpleNamespace(use_compositing=True),
            use_nodes=True,  # Deprecated property may always read True.
            compositing_node_group=None,
        )
        self.assertTrue(self.compat.compositor_rendering_enabled(scene))
        self.assertFalse(self.compat.compositor_is_enabled(scene))

        scene.compositing_node_group = types.SimpleNamespace(nodes=[])
        self.assertTrue(self.compat.compositor_rendering_enabled(scene))
        self.assertTrue(self.compat.compositor_is_enabled(scene))

        scene.render.use_compositing = False
        self.assertFalse(self.compat.compositor_rendering_enabled(scene))
        self.assertFalse(self.compat.compositor_is_enabled(scene))

    def test_blender_45_render_stage_requires_legacy_use_nodes(self):
        scene = types.SimpleNamespace(
            render=types.SimpleNamespace(use_compositing=True),
            use_nodes=False,
            node_tree=None,
        )
        self.assertFalse(self.compat.compositor_rendering_enabled(scene))
        scene.use_nodes = True
        self.assertTrue(self.compat.compositor_rendering_enabled(scene))
        self.assertFalse(self.compat.compositor_is_enabled(scene))

    def test_tree_accessor_does_not_fall_back_from_empty_5x_group(self):
        scene = types.SimpleNamespace(
            compositing_node_group=None,
            node_tree=types.SimpleNamespace(nodes=["legacy tree"]),
        )
        self.assertIsNone(self.compat.get_compositor_tree(scene))

    def test_legacy_composite_output_node_is_recognized(self):
        tree = types.SimpleNamespace(nodes=[
            types.SimpleNamespace(bl_idname="CompositorNodeComposite")
        ])
        self.assertTrue(self.compat.has_compositor_output(tree))

    def test_5x_group_output_requires_color_socket(self):
        float_socket = types.SimpleNamespace(
            bl_idname="NodeSocketFloat", type="VALUE"
        )
        color_socket = types.SimpleNamespace(
            bl_idname="NodeSocketColor", type="RGBA"
        )
        invalid_tree = types.SimpleNamespace(nodes=[
            types.SimpleNamespace(
                bl_idname="NodeGroupOutput", inputs=[float_socket]
            )
        ])
        wrong_order_tree = types.SimpleNamespace(nodes=[
            types.SimpleNamespace(
                bl_idname="NodeGroupOutput", inputs=[float_socket, color_socket]
            )
        ])
        valid_tree = types.SimpleNamespace(nodes=[
            types.SimpleNamespace(
                bl_idname="NodeGroupOutput", inputs=[color_socket]
            )
        ])
        inactive_tree = types.SimpleNamespace(nodes=[
            types.SimpleNamespace(
                bl_idname="NodeGroupOutput", inputs=[color_socket],
                is_active_output=False,
            )
        ])
        self.assertFalse(self.compat.has_compositor_output(invalid_tree))
        self.assertFalse(self.compat.has_compositor_output(wrong_order_tree))
        self.assertTrue(self.compat.has_compositor_output(valid_tree))
        self.assertFalse(self.compat.has_compositor_output(inactive_tree))

    def test_blender_inspector_uses_cross_version_compositor_helpers(self):
        # The adapter methods must delegate to the compatibility layer rather
        # than re-reading the deprecated scene.use_nodes property directly.
        inspector_module = importlib.import_module(
            "rdc_fix_work.inspection.blender_data"
        )
        scene = types.SimpleNamespace(
            render=types.SimpleNamespace(use_compositing=True),
            compositing_node_group=types.SimpleNamespace(nodes=[
                types.SimpleNamespace(
                    bl_idname="NodeGroupOutput",
                    inputs=[types.SimpleNamespace(
                        bl_idname="NodeSocketColor", type="RGBA"
                    )],
                )
            ]),
            use_nodes=True,
        )
        inspector = inspector_module.BlenderInspector(scene)
        self.assertTrue(inspector.compositor_enabled())
        self.assertTrue(inspector.composite_node_present())



class UiScopeAndReadOnlyStateTests(unittest.TestCase):
    def setUp(self):
        self.ids = importlib.import_module("rdc_fix_work.core.ids")
        self.properties = importlib.import_module("rdc_fix_work.ui.properties")
        self.runtime = importlib.import_module("rdc_fix_work.ui.runtime_state")
        self.bpy = sys.modules["bpy"]

    def test_every_module_scope_value_maps_to_module_enum(self):
        for module in self.ids.ModuleName:
            with self.subTest(module=module):
                self.assertIn(
                    module.value,
                    {item[0] for item in self.properties.SCOPE_ITEMS},
                )
                self.assertIs(self.ids.ModuleName(module.value), module)

    def test_no_scene_or_window_manager_pointer_property_is_registered(self):
        self.bpy.types.Scene.rdc_props = object()
        self.bpy.types.WindowManager.rdc_props = object()
        self.properties.register()
        try:
            self.assertFalse(hasattr(self.bpy.types.Scene, "rdc_props"))
            self.assertFalse(hasattr(self.bpy.types.WindowManager, "rdc_props"))
            for name in self.properties.WINDOW_MANAGER_PROPERTIES:
                self.assertTrue(hasattr(self.bpy.types.WindowManager, name))
        finally:
            self.properties.unregister()

    def test_all_window_manager_properties_use_custom_get_set_callbacks(self):
        self.properties.register()
        try:
            for name in self.properties.WINDOW_MANAGER_PROPERTIES:
                with self.subTest(name=name):
                    definition = getattr(self.bpy.types.WindowManager, name)
                    self.assertIsNotNone(definition.get("get"))
                    self.assertIsNotNone(definition.get("set"))
        finally:
            self.properties.unregister()

    def test_enum_callbacks_store_state_only_in_runtime_model(self):
        self.properties.register()
        try:
            wm_type = self.bpy.types.WindowManager
            scope_prop = wm_type.rdc_scope_type
            profile_prop = wm_type.rdc_profile
            dummy = object()

            scope_prop["set"](dummy, 1)
            profile_prop["set"](dummy, 2)
            self.assertEqual(self.runtime.get_runtime_state().scope_type, "project")
            self.assertEqual(self.runtime.get_runtime_state().profile, "PORTABLE_PROJECT")
            self.assertEqual(scope_prop["get"](dummy), 1)
            self.assertEqual(profile_prop["get"](dummy), 2)
        finally:
            self.properties.unregister()

    def test_boolean_callbacks_store_filters_in_runtime_model(self):
        self.properties.register()
        try:
            prop = self.bpy.types.WindowManager.rdc_filter_errors
            dummy = object()
            prop["set"](dummy, False)
            self.assertFalse(self.runtime.get_runtime_state().filter_errors)
            self.assertFalse(prop["get"](dummy))
        finally:
            self.properties.unregister()

    def test_operator_and_panel_do_not_access_pointer_property(self):
        operator_source = (PACKAGE_ROOT / "ui" / "operators.py").read_text(encoding="utf-8")
        panel_source = (PACKAGE_ROOT / "ui" / "panels.py").read_text(encoding="utf-8")
        self.assertNotIn("context.window_manager.rdc_props", operator_source)
        self.assertNotIn("context.window_manager.rdc_props", panel_source)
        self.assertNotIn("context.scene.rdc_props", operator_source + panel_source)
        self.assertNotIn("'UNDO'", operator_source)



class UiExecutionStatusTests(unittest.TestCase):
    def setUp(self):
        self.runtime = importlib.import_module("rdc_fix_work.ui.runtime_state")
        self.result = importlib.import_module("rdc_fix_work.core.result")
        self.severity = importlib.import_module("rdc_fix_work.core.severity")
        self.confidence = importlib.import_module("rdc_fix_work.core.confidence")
        self.status = importlib.import_module("rdc_fix_work.core.execution_status")
        self.ids = importlib.import_module("rdc_fix_work.core.ids")

    def _make_report(self):
        finding = self.result.DiagnosticFinding(
            check_id=self.ids.RDC_PROJ_002,
            title_key="proj.filepath.absolute.title",
            message_key="proj.filepath.absolute.message",
            default_severity=self.severity.Severity.INFORMATION,
            message_args={"path": "//project.blend"},
            confidence=self.confidence.Confidence.HIGH,
            source_context={
                "schema_version": 1, "module": "project", "modules": ("project",),
                "owner_type": "blend_file", "owner_name": "project.blend",
                "property_path": "bpy.data.filepath", "references": (),
            },
            evidence={"schema_version": 1, "observation": "absolute_project_path", "path_kind": "blender_relative"},
        )
        checks = (
            self.result.CheckExecution(
                check_id=self.ids.RDC_PROJ_001,
                status=self.status.ExecutionStatus.PASSED,
            ),
            self.result.CheckExecution(
                check_id=self.ids.RDC_PROJ_002,
                status=self.status.ExecutionStatus.WITH_FINDINGS,
                findings=(finding,),
            ),
            self.result.CheckExecution(
                check_id=self.ids.RDC_PROJ_003,
                status=self.status.ExecutionStatus.SKIPPED,
            ),
            self.result.CheckExecution(
                check_id=self.ids.RDC_OUT_001,
                status=self.status.ExecutionStatus.UNVERIFIABLE,
            ),
            self.result.CheckExecution(
                check_id=self.ids.RDC_OUT_002,
                status=self.status.ExecutionStatus.EXECUTION_ERROR,
                execution_error=(
                    r"RuntimeError: failed to inspect C:\\Users\\tester\\secret\\scene.blend"
                ),
            ),
        )
        return types.SimpleNamespace(
            checks=checks,
            summary=self.result.compute_summary(checks),
        )

    def test_runtime_report_preserves_all_execution_statuses_and_counts(self):
        state = self.runtime.RuntimeAuditState()
        state.set_report(self._make_report(), lambda key, **args: key)

        self.assertTrue(state.has_report)
        self.assertEqual(state.executed, 4)
        self.assertEqual(state.passed, 1)
        self.assertEqual(state.with_findings, 1)
        self.assertEqual(state.skipped, 1)
        self.assertEqual(state.unverifiable, 1)
        self.assertEqual(state.execution_errors, 1)
        self.assertEqual(state.info, 1)
        self.assertEqual(
            [row.status for row in state.executions],
            ["PASSED", "WITH_FINDINGS", "SKIPPED", "UNVERIFIABLE", "EXECUTION_ERROR"],
        )
        self.assertIn("Observation: absolute_project_path", state.findings[0].evidence_lines)
        self.assertTrue(any(line.startswith("Source: project /") for line in state.findings[0].source_lines))

    def test_information_finding_is_preserved_as_canonical_severity(self):
        state = self.runtime.RuntimeAuditState()
        state.set_report(self._make_report(), lambda key, **args: key)

        self.assertEqual(len(state.findings), 1)
        self.assertEqual(state.findings[0].severity, "INFORMATION")

    def test_execution_error_redacts_windows_absolute_paths(self):
        state = self.runtime.RuntimeAuditState()
        state.set_report(self._make_report(), lambda key, **args: key)

        row = state.executions[-1]
        self.assertIn("[local path]", row.execution_error)
        self.assertNotIn("C:\\\\Users\\\\tester", row.execution_error)

    def test_information_filter_uses_canonical_severity(self):
        panel_runtime = importlib.import_module("rdc_fix_work.ui.runtime_state")
        visible = panel_runtime.finding_is_visible(
            "INFORMATION",
            show_errors=True,
            show_warnings=True,
            show_information=True,
        )
        hidden = panel_runtime.finding_is_visible(
            "INFORMATION",
            show_errors=True,
            show_warnings=True,
            show_information=False,
        )
        self.assertTrue(visible)
        self.assertFalse(hidden)

    def test_unverifiable_and_execution_error_are_not_silently_hidden(self):
        state = self.runtime.RuntimeAuditState()
        state.set_report(self._make_report(), lambda key, **args: key)
        statuses = {row.status for row in state.executions}
        self.assertIn("UNVERIFIABLE", statuses)
        self.assertIn("EXECUTION_ERROR", statuses)
        self.assertEqual(state.execution_errors, 1)
        self.assertEqual(state.unverifiable, 1)

    def test_clear_report_resets_execution_and_severity_counters(self):
        state = self.runtime.RuntimeAuditState()
        state.set_report(self._make_report(), lambda key, **args: key)
        state.clear_report()

        self.assertFalse(state.has_report)
        self.assertEqual(state.executions, ())
        self.assertEqual(state.findings, ())
        self.assertEqual(state.executed, 0)
        self.assertEqual(state.skipped, 0)
        self.assertEqual(state.unverifiable, 0)
        self.assertEqual(state.execution_errors, 0)
        self.assertEqual(state.info, 0)

    def test_panel_renders_all_non_passed_execution_states(self):
        panel_source = (PACKAGE_ROOT / "ui" / "panels.py").read_text(encoding="utf-8")
        for token in (
            '"WITH_FINDINGS"',
            '"SKIPPED"',
            '"UNVERIFIABLE"',
            '"EXECUTION_ERROR"',
            '"INFORMATION"',
            'state.execution_errors',
            'state.unverifiable',
        ):
            with self.subTest(token=token):
                self.assertIn(token, panel_source)

    def test_panel_draw_displays_status_counts_and_non_passed_rows(self):
        self.runtime.get_runtime_state().set_report(
            self._make_report(), lambda key, **args: key
        )
        panels = importlib.import_module("rdc_fix_work.ui.panels")

        class Layout:
            def __init__(self, labels=None):
                self.labels = labels if labels is not None else []
                self.alignment = None
                self.scale_y = 1.0

            def column(self, *args, **kwargs):
                return self

            def row(self, *args, **kwargs):
                return self

            def box(self, *args, **kwargs):
                return self

            def separator(self):
                return None

            def operator(self, *args, **kwargs):
                return None

            def prop(self, *args, **kwargs):
                return None

            def label(self, text="", **kwargs):
                self.labels.append(str(text))

        wm = types.SimpleNamespace(
            rdc_profile="LOCAL_WORKSTATION",
            rdc_scope_type="FULL",
            rdc_filter_errors=True,
            rdc_filter_warnings=True,
            rdc_filter_info=True,
        )
        panel = panels.RDC_PT_main_panel()
        panel.layout = Layout()
        panel.draw(types.SimpleNamespace(window_manager=wm))
        rendered_text = "\\n".join(panel.layout.labels)

        for expected in (
            "Check Execution Status",
            "Executed: 4",
            "Passed: 1",
            "With findings: 1",
            "Skipped: 1",
            "Unverifiable: 1",
            "Execution errors: 1",
            "RDC-PROJ-003: Skipped",
            "RDC-OUT-001: Unverifiable",
            "RDC-OUT-002: Execution error",
            "Finding Severity",
            "Information: 1",
            "Evidence & Source",
            "Observation: absolute_project_path",
            "Source: project / blend_file: project.blend",
            "Property: bpy.data.filepath",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, rendered_text)



if __name__ == "__main__":
    unittest.main(verbosity=2)
