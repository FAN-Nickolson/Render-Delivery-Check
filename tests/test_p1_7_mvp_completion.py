"""MVP registry closure and representative check contract tests."""

from __future__ import annotations

import importlib
import sys
import types
import unittest
from pathlib import Path

import test_p0_regressions as support
support._install_bpy_stub()

if "rdc_fix_work" not in sys.modules:
    package_spec = importlib.util.spec_from_file_location(
        "rdc_fix_work",
        Path(__file__).resolve().parents[1] / "__init__.py",
        submodule_search_locations=[str(Path(__file__).resolve().parents[1])],
    )
    package_module = importlib.util.module_from_spec(package_spec)
    sys.modules["rdc_fix_work"] = package_module
    package_spec.loader.exec_module(package_module)

ids = importlib.import_module("rdc_fix_work.core.ids")
read_only = importlib.import_module("rdc_fix_work.core.read_only")
path_results = importlib.import_module("rdc_fix_work.core.path_results")
checks_project = importlib.import_module("rdc_fix_work.checks.project")
checks_output = importlib.import_module("rdc_fix_work.checks.render_output")
checks_compositor = importlib.import_module("rdc_fix_work.checks.compositor")
checks_external = importlib.import_module("rdc_fix_work.checks.external_dependencies")
checks_environment = importlib.import_module("rdc_fix_work.checks.environment")
checks_scene = importlib.import_module("rdc_fix_work.checks.scene_camera")
registry_module = importlib.import_module("rdc_fix_work.core.registry")
resource_index_module = importlib.import_module("rdc_fix_work.inspection.resource_index")
inspector_module = importlib.import_module("rdc_fix_work.inspection.blender_data")
status_module = importlib.import_module("rdc_fix_work.core.execution_status")
severity_module = importlib.import_module("rdc_fix_work.core.severity")
i18n_module = importlib.import_module("rdc_fix_work.core.i18n")


class FakePaths:
    def __init__(self, root="/project"):
        self.root = root

    def project_root(self):
        return self.root

    def is_absolute(self, path):
        return path.startswith("/")

    def resolve_detailed(self, path):
        if not path:
            return path_results.PathResolution(path, path_results.PathResolutionStatus.EMPTY, reason="empty_path")
        if path.startswith("//"):
            if self.root:
                return path_results.PathResolution(
                    path,
                    path_results.PathResolutionStatus.RESOLVED,
                    resolved_path=self.root + path[1:],
                )
            return path_results.PathResolution(
                path, path_results.PathResolutionStatus.UNRESOLVED_BASE,
                reason="saved_project_base_unavailable",
            )
        if path.startswith("/"):
            return path_results.PathResolution(
                path,
                path_results.PathResolutionStatus.RESOLVED,
                resolved_path=path,
            )
        return path_results.PathResolution(
            path,
            path_results.PathResolutionStatus.UNRESOLVED_BASE,
            reason="plain_relative_path_has_no_defined_base",
        )

    def resolve(self, path):
        value = self.resolve_detailed(path)
        return value.resolved_path


class FakeFilesystem:
    def __init__(self, observations=None):
        self.observations = observations or {}

    def inspect_path(self, path):
        return self.observations.get(
            path,
            path_results.FilesystemObservation(
                path_results.FilesystemState.PRESENT,
                object_type="directory" if path.endswith("project") else "file",
            ),
        )


class FakeBlender:
    def __init__(self):
        self.root = "/project"
        self.format_settings = {
            "file_format": "PNG",
            "color_mode": "RGBA",
            "color_depth": "8",
            "compression": 15,
            "media_type": "IMAGE",
            "media_type_enum_items": ("IMAGE", "MULTI_LAYER_IMAGE", "VIDEO"),
            "file_format_enum_items": ("PNG", "JPEG", "OPEN_EXR", "OPEN_EXR_MULTILAYER", "FFMPEG"),
        }
        self.engines = ("BLENDER_EEVEE_NEXT", "CYCLES")
        self.enabled = True
        self.tree_name = "CompositorNodeTree"
        self.tree_available = True
        self.output_present = True
        self.camera_name = "Camera"
        self.camera_type = "CAMERA"
        self.camera_data_available_value = True
        self.camera_hidden = False
        self.library_resources = ()
        self.inventory = ()
        self._engine = "CYCLES"
        self.sequence_settings = {
            "frame_step": 1, "fps": 24, "fps_base": 1.0,
            "is_movie_format": False,
        }
        self.extension_settings = {
            "file_extension": ".png", "use_file_extension": True,
            "file_format": "PNG",
        }
        self.frame_bounds = (1, 250)
        self.layer_names = ("ViewLayer",)
        self.resolution_values = (1920, 1080, 100)

    def active_camera_name(self):
        return self.camera_name

    def camera_object_type(self):
        return self.camera_type

    def camera_data_available(self):
        return self.camera_data_available_value

    def camera_is_hidden(self, name):
        return self.camera_hidden

    def project_filepath(self):
        return "/project/test.blend"

    def project_is_dirty(self):
        return False

    def active_scene_name(self):
        return "Scene"

    def output_path(self):
        return "//renders/frame_"

    def output_format_settings(self):
        return self.format_settings

    def output_sequence_settings(self):
        return self.sequence_settings

    def output_extension_settings(self):
        return self.extension_settings

    def scene_frame_bounds(self):
        return self.frame_bounds

    def view_layer_inventory(self):
        return self.layer_names

    def resolution(self):
        return self.resolution_values

    def compositor_rendering_enabled(self):
        return self.enabled

    def compositor_enabled(self):
        return self.enabled and self.tree_available

    def compositor_tree_name(self):
        return self.tree_name if self.tree_available else None

    def compositor_tree_available(self):
        return self.tree_available

    def compositor_tree_property_path(self):
        return "Scene.compositing_node_group"

    def composite_node_present(self):
        return self.output_present

    def libraries(self):
        return self.library_resources

    def dependency_inventory(self):
        return self.inventory

    def render_engine(self):
        return self._engine

    def available_render_engines(self):
        return self.engines


class FakeResourceIndex:
    def __init__(self, by_name):
        self.by_name = by_name

    def classify(self, resource):
        return self.by_name.get(resource.name, read_only.UsageClass.UNKNOWN)


class ContextFactory:
    def __init__(self, *, root="/project", observations=None):
        self.blender = FakeBlender()
        self.filesystem = FakeFilesystem(observations)
        self.paths = FakePaths(root)
        self.resources = FakeResourceIndex({})
        self.audit_id = "audit-p1-7"

    def context(self):
        return read_only.CheckContext(
            audit_id=self.audit_id,
            blender=self.blender,
            filesystem=self.filesystem,
            paths=self.paths,
            resources=self.resources,
        )


class MVPRegistryClosureTests(unittest.TestCase):
    def test_all_nineteen_catalog_mvp_ids_are_registered(self):
        registry = registry_module.get_registry()
        self.assertEqual(len(ids.MVP_CHECK_IDS), 19)
        self.assertTrue(ids.MVP_CHECK_IDS.issubset(registry))

    def test_registry_contains_six_new_mvp_checks_and_only_expected_additional_checks(self):
        registry = registry_module.get_registry()
        expected_registry = set(ids.MVP_CHECK_IDS) | set(ids.ADDITIONAL_1_0_CHECK_IDS) | set(ids.ADDITIONAL_1_X_CHECK_IDS)
        self.assertEqual(set(registry), expected_registry)
        self.assertEqual(len(ids.ADDITIONAL_1_0_CHECK_IDS), 22)
        self.assertEqual(len(registry), 43)

    def test_all_registered_checks_are_marked_read_only_and_with_ids(self):
        for check_id, check_fn in registry_module.get_registry().items():
            with self.subTest(check_id=check_id):
                self.assertIs(getattr(check_fn, "__rdc_read_only__", None), True)
                self.assertEqual(getattr(check_fn, "__check_id__", None), check_id)


class ProjectRelativeContextTests(unittest.TestCase):
    def test_project_root_directory_passes(self):
        factory = ContextFactory()
        outcome = checks_project.check_project_relative_path_context(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.PASSED)

    def test_missing_project_root_is_confirmed_error(self):
        missing = path_results.FilesystemObservation(path_results.FilesystemState.MISSING, reason="path_not_found")
        factory = ContextFactory(observations={"/project": missing})
        outcome = checks_project.check_project_relative_path_context(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.ERROR)

    def test_unknown_project_root_is_unverifiable(self):
        factory = ContextFactory(root=None)
        outcome = checks_project.check_project_relative_path_context(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["observation"], "project_root_unavailable")


class CameraValidityTests(unittest.TestCase):
    def test_valid_camera_object_with_data_and_visible_render_state_passes(self):
        factory = ContextFactory()
        outcome = checks_scene.check_camera_validity(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.PASSED)

    def test_non_camera_object_is_reported_as_error(self):
        factory = ContextFactory()
        factory.blender.camera_type = "MESH"
        outcome = checks_scene.check_camera_validity(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.ERROR)
        self.assertIn("not CAMERA", outcome.findings[0].message_args["reason"])

    def test_camera_without_camera_data_is_reported_as_error(self):
        factory = ContextFactory()
        factory.blender.camera_data_available_value = False
        outcome = checks_scene.check_camera_validity(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.ERROR)
        self.assertIn("Camera data is not assigned", outcome.findings[0].message_args["reason"])

    def test_hidden_camera_is_warning(self):
        factory = ContextFactory()
        factory.blender.camera_hidden = True
        outcome = checks_scene.check_camera_validity(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.WARNING)
        self.assertEqual(outcome.findings[0].evidence["observation"], "active_camera_hidden_from_render")

    def test_unreadable_camera_properties_are_unverifiable(self):
        factory = ContextFactory()
        factory.blender.camera_type = None
        factory.blender.camera_data_available_value = None
        outcome = checks_scene.check_camera_validity(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)


class OutputFormatTests(unittest.TestCase):
    def test_output_format_is_reported_as_information(self):
        factory = ContextFactory()
        outcome = checks_output.check_output_format_configuration(factory.context())
        finding = outcome.findings[0]
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(finding.default_severity, severity_module.Severity.INFORMATION)
        self.assertEqual(finding.evidence["file_format"], "PNG")
        self.assertEqual(finding.evidence["color_mode"], "RGBA")
        self.assertEqual(finding.evidence["color_depth"], "8")

    def test_unavailable_required_format_property_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.format_settings = {"file_format": "PNG"}
        outcome = checks_output.check_output_format_configuration(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)

    def test_read_only_mapping_implementation_is_accepted(self):
        from types import MappingProxyType
        factory = ContextFactory()
        factory.blender.format_settings = MappingProxyType({
            "file_format": "OPEN_EXR",
            "color_mode": "RGBA",
            "color_depth": "16",
        })
        outcome = checks_output.check_output_format_configuration(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].evidence["file_format"], "OPEN_EXR")


class CompositorTreeTests(unittest.TestCase):
    def test_render_switch_enabled_without_5x_group_reports_missing_tree(self):
        factory = ContextFactory()
        factory.blender.tree_available = False
        enabled = checks_compositor.check_compositor_enabled(factory.context())
        missing = checks_compositor.check_compositor_tree_availability(factory.context())
        self.assertIs(enabled.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertFalse(enabled.findings[0].evidence["compositor_tree_available"])
        self.assertIs(missing.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(missing.findings[0].check_id, ids.RDC_COMP_002)

    def test_disabled_compositor_skips_tree_check(self):
        factory = ContextFactory()
        factory.blender.enabled = False
        outcome = checks_compositor.check_compositor_tree_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.SKIPPED)

    def test_enabled_compositor_without_tree_is_comp002_warning(self):
        factory = ContextFactory()
        factory.blender.tree_available = False
        outcome = checks_compositor.check_compositor_tree_availability(factory.context())
        self.assertEqual(outcome.findings[0].check_id, ids.RDC_COMP_002)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.WARNING)

    def test_comp003_skips_when_comp002_owns_missing_tree(self):
        factory = ContextFactory()
        factory.blender.tree_available = False
        outcome = checks_compositor.check_composite_output(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.SKIPPED)

    def test_comp002_uses_version_specific_tree_property_path(self):
        factory = ContextFactory()
        factory.blender.tree_available = False
        factory.blender.compositor_tree_property_path = lambda: "Scene.compositing_node_group"
        outcome = checks_compositor.check_compositor_tree_availability(factory.context())
        self.assertEqual(
            outcome.findings[0].source_context["property_path"],
            "Scene.compositing_node_group",
        )


class LinkedLibraryTests(unittest.TestCase):
    def test_missing_linked_library_is_reported_under_ext002(self):
        factory = ContextFactory()
        library = read_only.ResourceId(
            kind=read_only.ResourceKind.LIBRARY,
            name="AssetLibrary",
            file_path="//asset_library.blend",
            references=(read_only.ResourceReference(
                "scene", "linked_object", "LinkedObject",
                resource_detail="usage=active;scene=Scene",
            ),),
        )
        factory.blender.library_resources = (library,)
        factory.resources = FakeResourceIndex({"AssetLibrary": read_only.UsageClass.INDIRECT})
        factory.filesystem.observations["/project/asset_library.blend"] = path_results.FilesystemObservation(
            path_results.FilesystemState.MISSING,
            reason="path_not_found",
        )
        outcome = checks_external.check_linked_library_availability(factory.context())
        self.assertEqual(outcome.findings[0].check_id, ids.RDC_EXT_002)
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.ERROR)

    def test_unresolvable_library_path_is_unverifiable(self):
        factory = ContextFactory(root=None)
        library = read_only.ResourceId(
            kind=read_only.ResourceKind.LIBRARY,
            name="AssetLibrary",
            file_path="//asset_library.blend",
            references=(read_only.ResourceReference(
                "scene", "linked_object", "LinkedObject",
                resource_detail="usage=active;scene=Scene",
            ),),
        )
        factory.blender.library_resources = (library,)
        factory.resources = FakeResourceIndex({"AssetLibrary": read_only.UsageClass.INDIRECT})
        outcome = checks_external.check_linked_library_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)

    def test_unreadable_library_inventory_is_unverifiable_not_passed(self):
        factory = ContextFactory()
        factory.blender.library_resources = None
        outcome = checks_external.check_linked_library_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        self.assertTrue(outcome.findings[0].evidence["inventory_read_failed"])

    def test_unknown_library_usage_is_unverifiable_without_filesystem_lookup(self):
        factory = ContextFactory()
        library = read_only.ResourceId(
            kind=read_only.ResourceKind.LIBRARY,
            name="UnknownLibrary",
            file_path="//unknown_library.blend",
            usage_scan_complete=False,
        )
        factory.blender.library_resources = (library,)
        factory.resources = FakeResourceIndex({"UnknownLibrary": read_only.UsageClass.UNKNOWN})
        outcome = checks_external.check_linked_library_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        finding = outcome.findings[0]
        self.assertFalse(finding.target_dependency)
        self.assertFalse(finding.evidence["filesystem_lookup_performed"])

    def test_inactive_missing_library_does_not_block_active_scene(self):
        factory = ContextFactory()
        library = read_only.ResourceId(
            kind=read_only.ResourceKind.LIBRARY,
            name="InactiveLibrary",
            file_path="//inactive_library.blend",
            references=(read_only.ResourceReference(
                "scene", "linked_object", "InactiveObject",
                resource_detail="usage=inactive;scene=OtherScene",
            ),),
        )
        factory.blender.library_resources = (library,)
        factory.resources = FakeResourceIndex({"InactiveLibrary": read_only.UsageClass.INACTIVE})
        outcome = checks_external.check_linked_library_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.PASSED)
        self.assertEqual(outcome.findings, ())


class DependencyUsageTests(unittest.TestCase):
    def test_resource_index_classifies_all_five_catalog_states(self):
        index = resource_index_module.BlenderResourceIndex()
        active = read_only.ResourceId(
            read_only.ResourceKind.IMAGE, "active", references=(read_only.ResourceReference(
                "scene", "material", "Mat", resource_detail="usage=active;scene=Scene"
            ),)
        )
        indirect = read_only.ResourceId(
            read_only.ResourceKind.LIBRARY, "linked", references=(read_only.ResourceReference(
                "scene", "linked_object", "Obj", resource_detail="usage=active;scene=Scene"
            ),)
        )
        inactive = read_only.ResourceId(
            read_only.ResourceKind.IMAGE, "inactive", references=(read_only.ResourceReference(
                "scene", "material", "OtherMat", resource_detail="usage=inactive;scene=Other"
            ),)
        )
        unused = read_only.ResourceId(read_only.ResourceKind.IMAGE, "unused")
        unknown = read_only.ResourceId(
            read_only.ResourceKind.LIBRARY, "unknown", usage_scan_complete=False
        )
        self.assertIs(index.classify(active), read_only.UsageClass.ACTIVE)
        self.assertIs(index.classify(indirect), read_only.UsageClass.INDIRECT)
        self.assertIs(index.classify(inactive), read_only.UsageClass.INACTIVE)
        self.assertIs(index.classify(unused), read_only.UsageClass.UNUSED)
        self.assertIs(index.classify(unknown), read_only.UsageClass.UNKNOWN)

    def test_usage_check_emits_counts_and_bounded_scope(self):
        factory = ContextFactory()
        resources = (
            read_only.ResourceId(read_only.ResourceKind.IMAGE, "active", references=(read_only.ResourceReference(
                "scene", "material", "Mat", resource_detail="usage=active;scene=Scene"
            ),)),
            read_only.ResourceId(read_only.ResourceKind.LIBRARY, "indirect", references=(read_only.ResourceReference(
                "scene", "linked_object", "Obj", resource_detail="usage=active;scene=Scene"
            ),)),
            read_only.ResourceId(read_only.ResourceKind.IMAGE, "unused"),
        )
        factory.blender.inventory = resources
        factory.resources = FakeResourceIndex({
            "active": read_only.UsageClass.ACTIVE,
            "indirect": read_only.UsageClass.INDIRECT,
            "unused": read_only.UsageClass.UNUSED,
        })
        outcome = checks_external.check_dependency_usage_classification(factory.context())
        finding = outcome.findings[0]
        self.assertIs(outcome.status, status_module.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(finding.evidence["usage_class_counts"]["active"], 1)
        self.assertEqual(finding.evidence["usage_class_counts"]["indirect"], 1)
        self.assertEqual(finding.evidence["usage_class_counts"]["unused"], 1)
        self.assertIn("Nested node groups", finding.evidence["analysis_scope"])
        self.assertTrue(finding.target_dependency)

    def test_unknown_usage_makes_check_unverifiable(self):
        factory = ContextFactory()
        factory.blender.inventory = (
            read_only.ResourceId(
                read_only.ResourceKind.LIBRARY,
                "unknown",
                usage_scan_complete=False,
            ),
        )
        factory.resources = FakeResourceIndex({"unknown": read_only.UsageClass.UNKNOWN})
        outcome = checks_external.check_dependency_usage_classification(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["usage_class_counts"]["unknown"], 1)

    def test_unreadable_dependency_inventory_is_unverifiable_not_passed(self):
        factory = ContextFactory()
        factory.blender.inventory = None
        outcome = checks_external.check_dependency_usage_classification(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        self.assertTrue(outcome.findings[0].evidence["inventory_read_failed"])


class RenderEngineAvailabilityTests(unittest.TestCase):
    def test_locally_available_engine_is_information(self):
        factory = ContextFactory()
        outcome = checks_environment.check_local_render_engine_availability(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.INFORMATION)
        self.assertEqual(outcome.findings[0].evidence["target_machine_availability"], "not_assessed")

    def test_missing_local_engine_is_error(self):
        factory = ContextFactory()
        factory.blender._engine = "MISSING_ENGINE"
        outcome = checks_environment.check_local_render_engine_availability(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity_module.Severity.ERROR)
        self.assertFalse(outcome.findings[0].evidence["locally_available"])

    def test_unobservable_engine_registry_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.engines = None
        outcome = checks_environment.check_local_render_engine_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)

    def test_malformed_engine_registry_is_unverifiable_not_missing(self):
        factory = ContextFactory()
        factory.blender.engines = "CYCLES"
        outcome = checks_environment.check_local_render_engine_availability(factory.context())
        self.assertIs(outcome.status, status_module.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "local_render_engine_availability_unverifiable",
        )


class BlenderInspectorAdapterTests(unittest.TestCase):
    def setUp(self):
        self.bpy = sys.modules["bpy"]
        self.old_app = getattr(self.bpy, "app", None)
        self.old_data = getattr(self.bpy, "data", None)

    def tearDown(self):
        if self.old_app is None:
            if hasattr(self.bpy, "app"):
                delattr(self.bpy, "app")
        else:
            self.bpy.app = self.old_app
        if self.old_data is None:
            if hasattr(self.bpy, "data"):
                delattr(self.bpy, "data")
        else:
            self.bpy.data = self.old_data

    def test_output_format_settings_reads_core_rna_fields(self):
        self.bpy.app = types.SimpleNamespace(render_engines=("CYCLES", "BLENDER_EEVEE_NEXT"))
        scene = types.SimpleNamespace(
            name="Scene",
            render=types.SimpleNamespace(
                image_settings=types.SimpleNamespace(
                    file_format="PNG", color_mode="RGBA", color_depth="16", compression=10
                )
            ),
        )
        inspector = inspector_module.BlenderInspector(scene)
        self.assertEqual(inspector.output_format_settings()["file_format"], "PNG")
        self.assertEqual(inspector.available_render_engines(), ("BLENDER_EEVEE_NEXT", "CYCLES"))

    def test_string_render_engine_registry_is_rejected_as_malformed(self):
        self.bpy.app = types.SimpleNamespace(render_engines="CYCLES")
        inspector = inspector_module.BlenderInspector(types.SimpleNamespace(render=None))
        self.assertIsNone(inspector.available_render_engines())

    def test_static_render_engine_enum_is_not_used_as_live_availability_registry(self):
        class EnumItems:
            identifier = "BLENDER_EEVEE"

        engine_property = types.SimpleNamespace(enum_items=[EnumItems()])
        scene = types.SimpleNamespace(
            render=types.SimpleNamespace(
                bl_rna=types.SimpleNamespace(
                    properties={"engine": engine_property}
                )
            )
        )
        self.bpy.app = types.SimpleNamespace()
        inspector = inspector_module.BlenderInspector(scene)
        self.assertIsNone(inspector.available_render_engines())

    def test_unreadable_blend_collections_return_none_not_empty_inventory(self):
        class BrokenCollection:
            def __iter__(self):
                raise RuntimeError("collection read failed")

        self.bpy.data = types.SimpleNamespace(images=BrokenCollection(), libraries=[])
        inspector = inspector_module.BlenderInspector(types.SimpleNamespace(name="Scene"))
        self.assertIsNone(inspector.dependency_inventory())

    def test_missing_linked_user_inventory_is_marked_incomplete(self):
        library = types.SimpleNamespace(
            name="LinkedLibrary", filepath="//library.blend", packed_file=None
        )
        self.bpy.data = types.SimpleNamespace(
            scenes=[], libraries=[library], images=[]
        )
        inspector = inspector_module.BlenderInspector(types.SimpleNamespace(name="Scene"))
        resources = inspector.libraries()
        self.assertEqual(len(resources), 1)
        self.assertFalse(resources[0].usage_scan_complete)

    def test_library_metadata_read_failure_returns_unavailable_inventory(self):
        class BrokenLibrary:
            name = "BrokenLibrary"
            filepath = "//broken.blend"

            @property
            def packed_file(self):
                raise RuntimeError("RNA metadata unavailable")

        self.bpy.data = types.SimpleNamespace(
            scenes=[], libraries=[BrokenLibrary()], images=[]
        )
        inspector = inspector_module.BlenderInspector(types.SimpleNamespace(name="Scene"))
        self.assertIsNone(inspector.libraries())

    def test_image_metadata_read_failure_returns_unavailable_inventory(self):
        class BrokenImage:
            name = "BrokenImage"
            filepath = "//broken.png"
            library = None

            @property
            def source(self):
                raise RuntimeError("Image RNA unavailable")

        self.bpy.data = types.SimpleNamespace(
            scenes=[], libraries=[], images=[BrokenImage()]
        )
        inspector = inspector_module.BlenderInspector(types.SimpleNamespace(name="Scene"))
        self.assertIsNone(inspector.dependency_inventory())

    def test_incomplete_scene_image_scan_does_not_claim_unused(self):
        image = types.SimpleNamespace(
            name="PossiblyReferenced", source="FILE", filepath="//image.png",
            packed_file=None, library=None,
        )

        class BrokenObjectsScene:
            name = "UnreadableScene"

            @property
            def objects(self):
                raise RuntimeError("Scene object inventory unavailable")

            world = None
            render = types.SimpleNamespace(use_compositing=False)

        self.bpy.data = types.SimpleNamespace(
            scenes=[BrokenObjectsScene()], libraries=[], images=[image]
        )
        inspector = inspector_module.BlenderInspector(BrokenObjectsScene())
        resources = inspector.dependency_inventory()
        self.assertIsNotNone(resources)
        by_name = {resource.name: resource for resource in resources}
        self.assertFalse(by_name["PossiblyReferenced"].usage_scan_complete)
        index = resource_index_module.BlenderResourceIndex()
        self.assertIs(index.classify(by_name["PossiblyReferenced"]), read_only.UsageClass.UNKNOWN)

    def test_dependency_inventory_classifies_active_inactive_and_unused_images(self):
        active_image = types.SimpleNamespace(name="ActiveImage", source="FILE", filepath="//active.png", packed_file=None)
        inactive_image = types.SimpleNamespace(name="InactiveImage", source="FILE", filepath="//inactive.png", packed_file=None)
        unused_image = types.SimpleNamespace(name="UnusedImage", source="FILE", filepath="//unused.png", packed_file=None)
        active_node = types.SimpleNamespace(name="ImageNode", image=active_image, mute=False)
        inactive_node = types.SimpleNamespace(name="ImageNodeOther", image=inactive_image, mute=False)
        active_material = types.SimpleNamespace(name="ActiveMaterial", use_nodes=True, node_tree=types.SimpleNamespace(nodes=[active_node]))
        inactive_material = types.SimpleNamespace(name="InactiveMaterial", use_nodes=True, node_tree=types.SimpleNamespace(nodes=[inactive_node]))
        active_obj = types.SimpleNamespace(name="ActiveObject", hide_render=False, material_slots=[types.SimpleNamespace(material=active_material)], data=None)
        inactive_obj = types.SimpleNamespace(name="OtherObject", hide_render=False, material_slots=[types.SimpleNamespace(material=inactive_material)], data=None)
        active_scene = types.SimpleNamespace(
            name="Scene", objects=[active_obj], world=None,
            render=types.SimpleNamespace(use_compositing=False),
            use_nodes=False, node_tree=None,
        )
        other_scene = types.SimpleNamespace(
            name="OtherScene", objects=[inactive_obj], world=None,
            render=types.SimpleNamespace(use_compositing=False),
            use_nodes=False, node_tree=None,
        )
        self.bpy.data = types.SimpleNamespace(
            scenes=[active_scene, other_scene],
            images=[active_image, inactive_image, unused_image],
            libraries=[],
        )
        inspector = inspector_module.BlenderInspector(active_scene)
        resources = inspector.dependency_inventory()
        by_name = {resource.name: resource for resource in resources}
        index = resource_index_module.BlenderResourceIndex()
        self.assertIs(index.classify(by_name["ActiveImage"]), read_only.UsageClass.ACTIVE)
        self.assertIs(index.classify(by_name["InactiveImage"]), read_only.UsageClass.INACTIVE)
        self.assertIs(index.classify(by_name["UnusedImage"]), read_only.UsageClass.UNUSED)


if __name__ == "__main__":
    unittest.main()
