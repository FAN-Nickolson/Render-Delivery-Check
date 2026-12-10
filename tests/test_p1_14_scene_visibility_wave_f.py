"""Wave F SCENE-008 tests: effective collection visibility, bounded and read-only."""
from __future__ import annotations

import test_p1_7_mvp_completion as shared

checks = shared.checks_scene
ids = shared.ids
status = shared.status_module
severity = shared.severity_module


class SceneVisibilityWaveFTests(shared.unittest.TestCase):
    def setUp(self):
        self.factory = shared.ContextFactory()
        self.factory.blender.render_visibility_snapshot = lambda: {
            "scene_name": "Scene", "view_layer_name": "ViewLayer",
            "scene_object_count": 2, "view_layer_object_count": 2,
            "collection_count": 1,
            "objects": (
                {"name": "Cube", "object_hide_render": False, "in_active_view_layer": True,
                 "path_count": 1, "visible_path_count": 1, "excluded_path_count": 0,
                 "hidden_collection_path_count": 0, "render_visible_by_inspected_context": True},
                {"name": "Camera", "object_hide_render": False, "in_active_view_layer": True,
                 "path_count": 1, "visible_path_count": 1, "excluded_path_count": 0,
                 "hidden_collection_path_count": 0, "render_visible_by_inspected_context": True},
            ),
        }

    def test_scene008_passes_when_all_scene_objects_are_visible(self):
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(result.findings[0].default_severity, severity.Severity.INFORMATION)
        self.assertEqual(result.findings[0].check_id, ids.RDC_SCENE_008)

    def test_scene008_warns_for_direct_object_hide_render(self):
        snapshot = self.factory.blender.render_visibility_snapshot()
        obj = dict(snapshot["objects"][0], object_hide_render=True,
                   render_visible_by_inspected_context=False)
        snapshot["objects"] = (obj, snapshot["objects"][1])
        self.factory.blender.render_visibility_snapshot = lambda: snapshot
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(result.findings[0].default_severity, severity.Severity.WARNING)
        self.assertEqual(result.findings[0].evidence["direct_object_hide_render_count"], 1)

    def test_scene008_warns_when_every_collection_path_is_excluded(self):
        snapshot = self.factory.blender.render_visibility_snapshot()
        obj = dict(snapshot["objects"][0], visible_path_count=0, excluded_path_count=1,
                   render_visible_by_inspected_context=False)
        snapshot["objects"] = (obj, snapshot["objects"][1])
        self.factory.blender.render_visibility_snapshot = lambda: snapshot
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertEqual(result.findings[0].evidence["excluded_or_not_in_active_view_layer_count"], 1)

    def test_scene008_does_not_warn_when_an_alternate_collection_path_is_visible(self):
        snapshot = self.factory.blender.render_visibility_snapshot()
        obj = dict(snapshot["objects"][0], path_count=2, visible_path_count=1,
                   excluded_path_count=1, render_visible_by_inspected_context=True)
        snapshot["objects"] = (obj, snapshot["objects"][1])
        self.factory.blender.render_visibility_snapshot = lambda: snapshot
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertIs(result.findings[0].default_severity, severity.Severity.INFORMATION)

    def test_scene008_is_unverifiable_when_adapter_snapshot_is_missing(self):
        self.factory.blender.render_visibility_snapshot = lambda: None
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_scene008_is_unverifiable_for_malformed_records(self):
        self.factory.blender.render_visibility_snapshot = lambda: {"objects": ({"name": "Cube"},)}
        result = checks.check_render_visibility_context(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_scene008_is_registered_as_additional_1x(self):
        registry = shared.registry_module.get_registry()
        self.assertIn(ids.RDC_SCENE_008, registry)
        self.assertIn(ids.RDC_SCENE_008, ids.ADDITIONAL_1_X_CHECK_IDS)
        self.assertNotIn(ids.RDC_SCENE_008, ids.ADDITIONAL_1_0_CHECK_IDS)


class BlenderInspectorVisibilitySnapshotTests(shared.unittest.TestCase):
    @staticmethod
    def make_layer_collection(collection, *, exclude=False, children=()):
        return shared.types.SimpleNamespace(
            collection=collection, exclude=exclude, children=tuple(children)
        )

    @staticmethod
    def make_collection(name, objects=(), *, hide_render=False):
        return shared.types.SimpleNamespace(
            name=name, objects=tuple(objects), hide_render=hide_render
        )

    def test_snapshot_combines_object_and_inherited_collection_visibility(self):
        inspector = shared.inspector_module.BlenderInspector
        cube = shared.types.SimpleNamespace(name="Cube", hide_render=False)
        hidden_obj = shared.types.SimpleNamespace(name="Hidden", hide_render=False)
        root_collection = self.make_collection("Scene Collection", (cube, hidden_obj))
        child_collection = self.make_collection("Hidden Collection", (hidden_obj,), hide_render=True)
        root_layer = self.make_layer_collection(
            root_collection,
            children=(self.make_layer_collection(child_collection),),
        )
        scene = shared.types.SimpleNamespace(name="Scene", objects=(cube, hidden_obj))
        view_layer = shared.types.SimpleNamespace(
            name="ViewLayer", objects=(cube, hidden_obj), layer_collection=root_layer
        )
        snapshot = inspector(scene, view_layer).render_visibility_snapshot()
        self.assertIsNotNone(snapshot)
        records = {item["name"]: item for item in snapshot["objects"]}
        self.assertTrue(records["Cube"]["render_visible_by_inspected_context"])
        self.assertTrue(records["Hidden"]["render_visible_by_inspected_context"])
        # The root collection is a visible inclusion path, so a second hidden
        # collection link does not incorrectly hide the same object.
        self.assertEqual(records["Hidden"]["visible_path_count"], 1)

    def test_snapshot_respects_exclusion_inherited_from_layer_collection(self):
        inspector = shared.inspector_module.BlenderInspector
        cube = shared.types.SimpleNamespace(name="Cube", hide_render=False)
        root_collection = self.make_collection("Root")
        child_collection = self.make_collection("Excluded", (cube,))
        root_layer = self.make_layer_collection(
            root_collection,
            children=(self.make_layer_collection(child_collection, exclude=True),),
        )
        scene = shared.types.SimpleNamespace(name="Scene", objects=(cube,))
        view_layer = shared.types.SimpleNamespace(
            name="ViewLayer", objects=(), layer_collection=root_layer
        )
        snapshot = inspector(scene, view_layer).render_visibility_snapshot()
        record = snapshot["objects"][0]
        self.assertFalse(record["render_visible_by_inspected_context"])
        self.assertEqual(record["excluded_path_count"], 1)

    def test_snapshot_detects_an_object_hidden_only_by_its_collection(self):
        inspector = shared.inspector_module.BlenderInspector
        cube = shared.types.SimpleNamespace(name="Cube", hide_render=False)
        root_collection = self.make_collection("Root")
        hidden_collection = self.make_collection("Hidden", (cube,), hide_render=True)
        root_layer = self.make_layer_collection(
            root_collection,
            children=(self.make_layer_collection(hidden_collection),),
        )
        scene = shared.types.SimpleNamespace(name="Scene", objects=(cube,))
        view_layer = shared.types.SimpleNamespace(
            name="ViewLayer", objects=(cube,), layer_collection=root_layer
        )
        snapshot = inspector(scene, view_layer).render_visibility_snapshot()
        record = snapshot["objects"][0]
        self.assertFalse(record["render_visible_by_inspected_context"])
        self.assertEqual(record["hidden_collection_path_count"], 1)

    def test_snapshot_returns_none_when_inventory_exceeds_bound(self):
        inspector = shared.inspector_module.BlenderInspector
        cube = shared.types.SimpleNamespace(name="Cube", hide_render=False)
        root_collection = self.make_collection("Root", (cube,))
        root_layer = self.make_layer_collection(root_collection)
        scene = shared.types.SimpleNamespace(name="Scene", objects=(cube,))
        view_layer = shared.types.SimpleNamespace(
            name="ViewLayer", objects=(cube,), layer_collection=root_layer
        )
        self.assertIsNone(inspector(scene, view_layer).render_visibility_snapshot(max_objects=0))


    def test_scene008_localization_templates_format(self):
        from test_p1_7_mvp_completion import i18n_module
        for key, args in ((
            "scene.visibility.hidden.message", {"count": 2, "examples": "Cube, Sphere"},
        ), (
            "scene.visibility.clear.message", {"count": 2},
        ), (
            "scene.visibility.unverifiable.message", {},
        )):
            self.assertTrue(i18n_module.t(key, **args))
        self.assertTrue(i18n_module.t("recommendation.verify_render_visibility"))
