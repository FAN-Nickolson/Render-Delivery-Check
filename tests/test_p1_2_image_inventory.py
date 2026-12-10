"""Regression tests for P1-2 scene-scoped image dependency inventory."""

from __future__ import annotations

import importlib
import types
import unittest


PACKAGE = "rdc_fix_work"


class FakeImage:
    def __init__(self, name, filepath, *, source="FILE", packed_file=None, pointer=None):
        self.name = name
        self.filepath = filepath
        self.source = source
        self.packed_file = packed_file
        self._pointer = pointer

    def as_pointer(self):
        return self._pointer if self._pointer is not None else id(self)


class FakeNode:
    def __init__(self, name, image=None, node_tree=None):
        self.name = name
        self.image = image
        self.node_tree = node_tree


class FakeTree:
    def __init__(self, name, nodes):
        self.name = name
        self.nodes = list(nodes)


class BlenderImageInventoryTests(unittest.TestCase):
    def setUp(self):
        self.module = importlib.import_module(
            f"{PACKAGE}.inspection.blender_data"
        )
        self.BlenderInspector = self.module.BlenderInspector

    @staticmethod
    def make_material(name, tree):
        return types.SimpleNamespace(
            name=name, use_nodes=True, node_tree=tree
        )

    @staticmethod
    def make_object(name, *materials, hide_render=False):
        slots = [types.SimpleNamespace(material=m) for m in materials]
        return types.SimpleNamespace(
            name=name, material_slots=slots, hide_render=hide_render
        )

    def make_scene(self, *, objects=(), world=None, compositor=None, enabled=True):
        return types.SimpleNamespace(
            name="ActiveScene",
            objects=list(objects),
            world=world,
            render=types.SimpleNamespace(use_compositing=enabled),
            compositing_node_group=compositor,
            use_nodes=True,
            node_tree=None,
        )

    def test_ignores_orphaned_and_other_scene_images(self):
        used = FakeImage("Used", "//textures/used.png")
        orphan = FakeImage("Orphan", "//textures/orphan.png")
        other_scene_only = FakeImage("OtherScene", "//textures/other.png")
        material = self.make_material(
            "ActiveMaterial", FakeTree("MaterialTree", [FakeNode("Image", used)])
        )
        other_material = self.make_material(
            "OtherSceneMaterial",
            FakeTree("OtherSceneTree", [FakeNode("Image", other_scene_only)]),
        )
        active_scene = self.make_scene(
            objects=[self.make_object("ActiveObject", material)]
        )
        other_scene = self.make_scene(
            objects=[self.make_object("OtherSceneObject", other_material)]
        )
        inspector = self.BlenderInspector(active_scene)

        # Model a global Blender image registry. The active-scene inspector
        # must not consult it to build its missing-image inventory.
        bpy_module = importlib.import_module("bpy")
        old_data = getattr(bpy_module, "data", None)
        bpy_module.data = types.SimpleNamespace(
            images=[used, orphan, other_scene_only]
        )
        try:
            result = inspector.used_images()
        finally:
            if old_data is None:
                delattr(bpy_module, "data")
            else:
                bpy_module.data = old_data

        self.assertEqual([item.name for item in result], ["Used"])
        self.assertNotIn("Orphan", [item.name for item in result])
        self.assertNotIn("OtherScene", [item.name for item in result])
        self.assertEqual(
            [item.name for item in self.BlenderInspector(other_scene).used_images()],
            ["OtherScene"],
        )

    def test_skips_packed_and_non_file_image_sources(self):
        external = FakeImage("External", "//textures/external.png")
        packed = FakeImage(
            "Packed", "//textures/packed.png", packed_file=object()
        )
        sequence = FakeImage(
            "Sequence", "//seq/frame_0001.png", source="SEQUENCE"
        )
        tiled = FakeImage("Tiled", "//tiles/texture.<UDIM>.png", source="TILED")
        material = self.make_material(
            "Material",
            FakeTree("Tree", [
                FakeNode("ExternalNode", external),
                FakeNode("PackedNode", packed),
                FakeNode("SequenceNode", sequence),
                FakeNode("TiledNode", tiled),
            ]),
        )
        result = self.BlenderInspector(
            self.make_scene(objects=[self.make_object("Object", material)])
        ).used_images()

        self.assertEqual([item.name for item in result], ["External"])

    def test_collects_world_and_enabled_compositor_references(self):
        world_image = FakeImage("WorldImage", "//world/world.exr")
        compositor_image = FakeImage("CompositorImage", "//comp/grade.exr")
        world = types.SimpleNamespace(
            name="World", use_nodes=True,
            node_tree=FakeTree("WorldTree", [FakeNode("Environment", world_image)]),
        )
        compositor = FakeTree(
            "CompositorGroup", [FakeNode("ImageNode", compositor_image)]
        )
        scene = self.make_scene(world=world, compositor=compositor, enabled=True)

        result = self.BlenderInspector(scene).used_images()
        by_name = {item.name: item for item in result}

        self.assertEqual(set(by_name), {"WorldImage", "CompositorImage"})
        self.assertEqual(by_name["WorldImage"].references[0].module, "scene")
        self.assertEqual(
            by_name["CompositorImage"].references[0].module,
            "compositor",
        )
        self.assertEqual(
            by_name["CompositorImage"].references[0].owner_type,
            "compositor_node_tree",
        )

    def test_disabled_compositor_does_not_contribute_image_references(self):
        compositor_image = FakeImage("CompositorImage", "//comp/grade.exr")
        compositor = FakeTree(
            "CompositorGroup", [FakeNode("ImageNode", compositor_image)]
        )
        scene = self.make_scene(compositor=compositor, enabled=False)

        self.assertEqual(self.BlenderInspector(scene).used_images(), ())

    def test_shared_image_is_deduplicated_and_all_references_are_kept(self):
        image = FakeImage("Shared", "//textures/shared.png", pointer=9001)
        material_a = self.make_material(
            "MaterialA", FakeTree("TreeA", [FakeNode("TextureA", image)])
        )
        material_b = self.make_material(
            "MaterialB", FakeTree("TreeB", [FakeNode("TextureB", image)])
        )
        world = types.SimpleNamespace(
            name="World", use_nodes=True,
            node_tree=FakeTree("WorldTree", [FakeNode("WorldTexture", image)]),
        )
        compositor = FakeTree(
            "CompositorGroup", [FakeNode("CompositorTexture", image)]
        )
        scene = self.make_scene(
            objects=[
                self.make_object("ObjectA", material_a),
                self.make_object("ObjectB", material_b),
            ],
            world=world,
            compositor=compositor,
        )

        result = self.BlenderInspector(scene).used_images()

        self.assertEqual(len(result), 1)
        references = result[0].references
        self.assertEqual(len(references), 4)
        self.assertEqual(
            {reference.module for reference in references},
            {"scene", "compositor"},
        )
        self.assertEqual(
            {reference.object_name for reference in references if reference.object_name},
            {"ObjectA", "ObjectB"},
        )

    def test_does_not_traverse_nested_node_groups_in_bounded_scope(self):
        nested_image = FakeImage("NestedImage", "//nested/missing.png")
        nested = FakeTree("NestedGroup", [FakeNode("NestedTexture", nested_image)])
        group_node = FakeNode("GroupInstance", image=None, node_tree=nested)
        material = self.make_material("Material", FakeTree("Tree", [group_node]))
        scene = self.make_scene(objects=[self.make_object("Object", material)])

        result = self.BlenderInspector(scene).used_images()

        self.assertEqual(result, ())

    def test_ignores_objects_explicitly_hidden_for_render(self):
        hidden_image = FakeImage("HiddenObjectImage", "//hidden/missing.png")
        material = self.make_material(
            "HiddenMaterial", FakeTree("Tree", [FakeNode("ImageNode", hidden_image)])
        )
        scene = self.make_scene(objects=[
            self.make_object("HiddenObject", material, hide_render=True)
        ])

        result = self.BlenderInspector(scene).used_images()

        self.assertEqual(result, ())

    def test_no_scene_returns_empty_inventory(self):
        self.assertEqual(self.BlenderInspector(None).used_images(), ())


class MissingImageDeduplicationTests(unittest.TestCase):
    def test_same_resolved_path_generates_one_finding_with_all_contexts(self):
        ids = importlib.import_module(f"{PACKAGE}.core.ids")
        core = importlib.import_module(f"{PACKAGE}.core.read_only")
        checks = importlib.import_module(
            f"{PACKAGE}.checks.external_dependencies"
        )
        scene_ref = core.ResourceReference(
            module="scene", owner_type="material", owner_name="MaterialA",
            node_name="ImageNode", object_name="Cube",
        )
        compositor_ref = core.ResourceReference(
            module="compositor", owner_type="compositor_node_tree",
            owner_name="Compositor", node_name="ImageNode",
        )
        resources = (
            core.ResourceId(
                kind=core.ResourceKind.IMAGE,
                name="ImageA",
                file_path="//textures/missing.png",
                references=(scene_ref,),
            ),
            core.ResourceId(
                kind=core.ResourceKind.IMAGE,
                name="ImageB",
                file_path="//textures/./missing.png",
                references=(compositor_ref,),
            ),
        )

        path_results = importlib.import_module(f"{PACKAGE}.core.path_results")

        class FakePaths:
            @staticmethod
            def resolve_detailed(path):
                # Both syntactic forms resolve to the same canonical path.
                return path_results.PathResolution(
                    raw_path=path,
                    status=path_results.PathResolutionStatus.RESOLVED,
                    resolved_path="C:/project/textures/missing.png",
                )

        class FakeFilesystem:
            @staticmethod
            def inspect_path(_path):
                return path_results.FilesystemObservation(
                    state=path_results.FilesystemState.MISSING,
                    reason="path_not_found",
                )

        ctx = types.SimpleNamespace(
            blender=types.SimpleNamespace(used_images=lambda: resources),
            paths=FakePaths(),
            filesystem=FakeFilesystem(),
        )
        outcome = checks.check_missing_images(ctx)

        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(len(outcome.findings), 1)
        finding = outcome.findings[0]
        self.assertEqual(finding.check_id, ids.RDC_EXT_001)
        self.assertEqual(finding.source_context["module"], "compositor")
        self.assertEqual(finding.source_context["modules"], ("compositor", "scene"))
        self.assertEqual(finding.evidence["image_datablocks"], ("ImageA", "ImageB"))
        self.assertEqual(finding.evidence["reference_count"], 2)
        self.assertEqual(len(finding.source_context["references"]), 2)

    def test_existing_resource_does_not_generate_finding(self):
        checks = importlib.import_module(
            f"{PACKAGE}.checks.external_dependencies"
        )
        core = importlib.import_module(f"{PACKAGE}.core.read_only")
        resource = core.ResourceId(
            kind=core.ResourceKind.IMAGE,
            name="Existing",
            file_path="//textures/existing.png",
        )
        path_results = importlib.import_module(f"{PACKAGE}.core.path_results")
        ctx = types.SimpleNamespace(
            blender=types.SimpleNamespace(used_images=lambda: (resource,)),
            paths=types.SimpleNamespace(
                resolve_detailed=lambda raw: path_results.PathResolution(
                    raw_path=raw,
                    status=path_results.PathResolutionStatus.RESOLVED,
                    resolved_path="/project/textures/existing.png",
                )
            ),
            filesystem=types.SimpleNamespace(
                inspect_path=lambda _path: path_results.FilesystemObservation(
                    state=path_results.FilesystemState.PRESENT,
                    object_type="file",
                )
            ),
        )

        outcome = checks.check_missing_images(ctx)
        self.assertEqual(outcome.status.value, "passed")
        self.assertEqual(outcome.findings, ())


if __name__ == "__main__":
    unittest.main()
