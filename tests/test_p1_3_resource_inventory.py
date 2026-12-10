"""Regression tests for P1-3 movie clips, image sequences, and UDIM tiles."""

from __future__ import annotations

import importlib
import types
import unittest


PACKAGE = "rdc_fix_work"


class FakeTile:
    def __init__(self, number, *, generated=False):
        self.number = number
        self.is_generated_tile = generated


class FakePackedImageFile:
    def __init__(self, tile_number, *, packed_file=True):
        self.tile_number = tile_number
        self.packed_file = object() if packed_file else None


class FakeImage:
    def __init__(
        self, name, filepath, *, source="FILE", packed_file=None,
        packed_files=(), tiles=(), pointer=None, sequence_frame_path=None,
    ):
        self.name = name
        self.filepath = filepath
        self.source = source
        self.packed_file = packed_file
        self.packed_files = tuple(packed_files)
        self.tiles = tuple(tiles)
        self._pointer = pointer
        self._sequence_frame_path = sequence_frame_path

    def as_pointer(self):
        return self._pointer if self._pointer is not None else id(self)

    def filepath_from_user(self, *, image_user=None):
        if self._sequence_frame_path is None:
            return self.filepath
        return self._sequence_frame_path


class FakeClip:
    def __init__(self, name, filepath, pointer=None, source="MOVIE"):
        self.name = name
        self.filepath = filepath
        self.source = source
        self._pointer = pointer

    def as_pointer(self):
        return self._pointer if self._pointer is not None else id(self)


class FakeNode:
    def __init__(self, name, *, image=None, clip=None, node_tree=None,
                 image_user=None, mute=False):
        self.name = name
        self.image = image
        self.clip = clip
        self.node_tree = node_tree
        self.image_user = image_user
        self.mute = mute


class FakeTree:
    def __init__(self, name, nodes):
        self.name = name
        self.nodes = list(nodes)


class BlenderResourceInventoryTests(unittest.TestCase):
    def setUp(self):
        module = importlib.import_module(f"{PACKAGE}.inspection.blender_data")
        self.BlenderInspector = module.BlenderInspector

    @staticmethod
    def make_material(name, tree):
        return types.SimpleNamespace(name=name, use_nodes=True, node_tree=tree)

    @staticmethod
    def make_object(name, *materials, constraints=(), hide_render=False):
        slots = [types.SimpleNamespace(material=item) for item in materials]
        return types.SimpleNamespace(
            name=name,
            material_slots=slots,
            constraints=list(constraints),
            hide_render=hide_render,
        )

    @staticmethod
    def make_scene(*, objects=(), world=None, compositor=None,
                   compositor_enabled=True, active_clip=None):
        return types.SimpleNamespace(
            name="P1_3_Scene",
            objects=list(objects),
            world=world,
            active_clip=active_clip,
            render=types.SimpleNamespace(use_compositing=compositor_enabled),
            compositing_node_group=compositor,
            use_nodes=True,
            node_tree=None,
        )

    def test_tiled_images_expand_udim_paths_and_skip_generated_tiles(self):
        image = FakeImage(
            "UDIMTexture",
            "//textures/albedo.<UDIM>.exr",
            source="TILED",
            tiles=(FakeTile(1001), FakeTile(1002), FakeTile(1003, generated=True)),
        )
        material = self.make_material(
            "Material", FakeTree("MaterialTree", [FakeNode("UDIMNode", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(len(resources), 2)
        self.assertEqual(
            {resource.file_path for resource in resources},
            {"//textures/albedo.1001.exr", "//textures/albedo.1002.exr"},
        )
        self.assertTrue(all(resource.kind.value == "image_tile" for resource in resources))
        self.assertTrue(all("UDIM tile" in resource.references[0].resource_detail
                            for resource in resources))

    def test_tiled_images_skip_only_tiles_packed_in_the_blend(self):
        image = FakeImage(
            "PartiallyPackedUDIM",
            "//textures/packed.<UDIM>.exr",
            source="TILED",
            packed_file=object(),
            packed_files=(FakePackedImageFile(1001),),
            tiles=(FakeTile(1001), FakeTile(1002)),
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("Texture", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].file_path, "//textures/packed.1002.exr")

    def test_tiled_images_do_not_guess_when_packed_tile_mapping_is_incomplete(self):
        image = FakeImage(
            "UnknownPackedUDIM",
            "//textures/unknown.<UDIM>.exr",
            source="TILED",
            packed_file=object(),
            packed_files=(FakePackedImageFile(None),),
            tiles=(FakeTile(1001), FakeTile(1002)),
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("Texture", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(len(resources), 2)
        self.assertTrue(all(item.file_path is None for item in resources))
        self.assertTrue(all(
            "Packed tile association unavailable" in item.references[0].resource_detail
            for item in resources
        ))

    def test_tiled_image_missing_tile_metadata_deduplicates_references(self):
        image = FakeImage("NoTiles", "//textures/no_tiles.<UDIM>.exr", source="TILED")
        material = self.make_material(
            "Material", FakeTree("Tree", [
                FakeNode("TextureA", image=image),
                FakeNode("TextureB", image=image),
            ])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(len(resources), 1)
        self.assertEqual(len(resources[0].references), 2)

    def test_udim_tokens_reject_tile_numbers_before_udim_base(self):
        self.assertIsNone(
            self.BlenderInspector._udim_tile_path("//tex.<UDIM>.exr", 1000)
        )
        self.assertIsNone(
            self.BlenderInspector._udim_tile_path("//tex.<UVTILE>.exr", 1000)
        )

    def test_tiled_images_expand_uvtile_token(self):
        image = FakeImage(
            "UVTileTexture", "//textures/paint.<UVTILE>.png", source="TILED",
            tiles=(FakeTile(1001), FakeTile(1012)),
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("Texture", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(
            {resource.file_path for resource in resources},
            {"//textures/paint.u1_v1.png", "//textures/paint.u2_v2.png"},
        )

    def test_tiled_image_without_supported_token_is_preserved_unresolved(self):
        image = FakeImage(
            "UnresolvedUDIM", "//textures/albedo.exr", source="TILED",
            tiles=(FakeTile(1001),),
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("Texture", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).tiled_images()

        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)

    def test_image_sequences_use_blenders_image_user_resolved_frame_path(self):
        image_user = types.SimpleNamespace(frame_current=12, frame_start=1)
        image = FakeImage(
            "PlateSequence", "//sequence/plate_####.exr", source="SEQUENCE",
            sequence_frame_path="//sequence/plate_0012.exr",
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [
                FakeNode("SequenceNode", image=image, image_user=image_user)
            ])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).image_sequences()

        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].kind.value, "image_sequence")
        self.assertEqual(resources[0].file_path, "//sequence/plate_0012.exr")
        self.assertEqual(resources[0].references[0].node_name, "SequenceNode")

    def test_image_sequence_without_resolver_is_unverifiable(self):
        class ImageWithoutResolver:
            name = "NoResolver"
            filepath = "//sequence/frame_####.png"
            source = "SEQUENCE"
            packed_file = None

        image = ImageWithoutResolver()
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("SequenceNode", image=image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).image_sequences()

        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)

    def test_movie_clips_are_collected_from_active_scene_and_compositor(self):
        active_clip = FakeClip("ActiveClip", "//footage/plate.mov", pointer=1)
        compositor_clip = FakeClip("CompositorClip", "//footage/key.mov", pointer=2)
        muted_clip = FakeClip("MutedClip", "//footage/muted.mov", pointer=3)
        compositor = FakeTree("Compositor", [
            FakeNode("MovieClip", clip=compositor_clip),
            FakeNode("MutedMovieClip", clip=muted_clip, mute=True),
        ])
        scene = self.make_scene(
            compositor=compositor, active_clip=active_clip, compositor_enabled=True
        )

        resources = self.BlenderInspector(scene).movie_clips()

        self.assertEqual({resource.name for resource in resources},
                         {"ActiveClip", "CompositorClip"})
        self.assertEqual(
            {reference.module for item in resources for reference in item.references},
            {"scene", "compositor"},
        )

    def test_movie_clip_sequence_source_is_unresolved_not_checked_as_one_file(self):
        clip = FakeClip(
            "MovieClipSequence", "//footage/plate_####.png", source="SEQUENCE"
        )
        scene = self.make_scene(active_clip=clip)

        resources = self.BlenderInspector(scene).movie_clips()

        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)
        self.assertIn(
            "source=SEQUENCE",
            resources[0].references[0].resource_detail,
        )

    def test_movie_clips_are_deduplicated_across_scene_and_compositor(self):
        shared = FakeClip("SharedClip", "//footage/shared.mov", pointer=100)
        compositor = FakeTree("Compositor", [FakeNode("ClipNode", clip=shared)])
        scene = self.make_scene(
            compositor=compositor, active_clip=shared, compositor_enabled=True
        )

        resources = self.BlenderInspector(scene).movie_clips()

        self.assertEqual(len(resources), 1)
        self.assertEqual(len(resources[0].references), 2)

    def test_movie_clips_include_supported_object_constraints(self):
        clip = FakeClip("TrackingClip", "//footage/tracking.mov")
        constraint = types.SimpleNamespace(name="Track", clip=clip)
        scene = self.make_scene(objects=[self.make_object("Camera", constraints=(constraint,))])

        resources = self.BlenderInspector(scene).movie_clips()

        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].references[0].owner_type, "object_constraint")
        self.assertEqual(resources[0].references[0].object_name, "Camera")

    def test_movie_image_source_is_included_with_movie_clip_resources(self):
        movie_image = FakeImage(
            "MovieTexture", "//footage/texture_movie.mp4", source="MOVIE"
        )
        material = self.make_material(
            "Material", FakeTree("Tree", [FakeNode("MovieTextureNode", image=movie_image)])
        )
        scene = self.make_scene(objects=[self.make_object("Cube", material)])

        resources = self.BlenderInspector(scene).movie_clips()

        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].name, "MovieTexture")
        self.assertEqual(resources[0].references[0].owner_type, "movie_image_node")
        self.assertEqual(
            resources[0].references[0].resource_detail,
            "Image datablock source=MOVIE",
        )


class ResourceAvailabilityCheckTests(unittest.TestCase):
    def setUp(self):
        self.checks = importlib.import_module(f"{PACKAGE}.checks.external_dependencies")
        self.core = importlib.import_module(f"{PACKAGE}.core.read_only")
        self.ids = importlib.import_module(f"{PACKAGE}.core.ids")

    @staticmethod
    def make_context(resources, *, exists=True, resolvable=True, access_denied=False):
        path_results = importlib.import_module(f"{PACKAGE}.core.path_results")

        class FakePaths:
            def resolve_detailed(self, path):
                if not path:
                    return path_results.PathResolution(
                        raw_path=path,
                        status=path_results.PathResolutionStatus.EMPTY,
                        reason="empty_path",
                    )
                if not resolvable:
                    return path_results.PathResolution(
                        raw_path=path,
                        status=path_results.PathResolutionStatus.UNRESOLVED_BASE,
                        reason="saved_project_base_unavailable",
                    )
                return path_results.PathResolution(
                    raw_path=path,
                    status=path_results.PathResolutionStatus.RESOLVED,
                    resolved_path="C:/project/" + path.replace("//", "").replace("\\", "/"),
                )

        class FakeFilesystem:
            def inspect_path(self, _path):
                if access_denied:
                    return path_results.FilesystemObservation(
                        state=path_results.FilesystemState.ACCESS_DENIED,
                        reason="metadata_access_denied",
                    )
                if exists:
                    return path_results.FilesystemObservation(
                        state=path_results.FilesystemState.PRESENT,
                        object_type="file",
                    )
                return path_results.FilesystemObservation(
                    state=path_results.FilesystemState.MISSING,
                    reason="path_not_found",
                )

        return types.SimpleNamespace(
            blender=types.SimpleNamespace(
                movie_clips=lambda: tuple(resources),
                image_sequences=lambda: tuple(resources),
                used_images=lambda: (),
                tiled_images=lambda: tuple(resources),
            ),
            paths=FakePaths(),
            filesystem=FakeFilesystem(),
        )

    def test_missing_movie_clip_generates_ext005_error_finding(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.MOVIE,
            name="Plate",
            file_path="//footage/plate.mov",
            references=(self.core.ResourceReference(
                module="compositor", owner_type="compositor_node",
                owner_name="Compositor", node_name="Movie Clip",
            ),),
        )
        outcome = self.checks.check_movie_clip_availability(
            self.make_context([resource], exists=False)
        )

        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(len(outcome.findings), 1)
        self.assertEqual(outcome.findings[0].check_id, self.ids.RDC_EXT_005)
        self.assertEqual(outcome.findings[0].source_context["module"], "compositor")

    def test_unresolved_movie_clip_path_returns_unverifiable(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.MOVIE, name="Clip", file_path="//clip.mov"
        )
        outcome = self.checks.check_movie_clip_availability(
            self.make_context([resource], resolvable=False)
        )
        self.assertEqual(outcome.status.value, "unverifiable")

    def test_movie_clip_sequence_source_is_unverifiable_not_false_missing(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.MOVIE,
            name="MovieClipSequence",
            file_path=None,
            references=(self.core.ResourceReference(
                module="scene", owner_type="scene_active_clip",
                owner_name="Scene",
                resource_detail="MovieClip source=SEQUENCE; frame-specific path resolution is not supported by RDC-EXT-005",
            ),),
        )
        outcome = self.checks.check_movie_clip_availability(
            self.make_context([resource], exists=False)
        )
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(outcome.findings[0].default_severity.name, "WARNING")
        self.assertIn(
            "MovieClip source=SEQUENCE",
            outcome.findings[0].message_args["reason"],
        )
        self.assertIn(
            "frame-specific path resolution is not supported",
            outcome.findings[0].message_args["reason"],
        )

    def test_unverifiable_udim_tile_metadata_reason_is_preserved(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE_TILE,
            name="NoTileMetadata [tile unknown]",
            file_path=None,
            references=(self.core.ResourceReference(
                module="scene", owner_type="material", owner_name="Material",
                resource_detail="UDIM tile metadata unavailable",
            ),),
        )
        outcome = self.checks.check_missing_images(
            self.make_context([resource])
        )
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(
            outcome.findings[0].message_args["reason"],
            "UDIM tile metadata unavailable",
        )

    def test_image_sequence_current_frame_missing_generates_ext010(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE_SEQUENCE,
            name="Sequence",
            file_path="//sequence/frame_0012.png",
        )
        outcome = self.checks.check_image_sequence_availability(
            self.make_context([resource], exists=False)
        )
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(outcome.findings[0].check_id, self.ids.RDC_EXT_010)

    def test_tiled_missing_file_is_reported_by_ext001(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE_TILE,
            name="Albedo [tile 1001]",
            file_path="//textures/albedo.1001.exr",
        )
        context = self.make_context([resource], exists=False)
        outcome = self.checks.check_missing_images(context)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(outcome.findings[0].check_id, self.ids.RDC_EXT_001)

    def test_tiled_image_without_token_is_unverifiable_not_false_missing(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE_TILE,
            name="Albedo [tile 1001]",
            file_path=None,
        )
        context = self.make_context([resource])
        outcome = self.checks.check_missing_images(context)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(outcome.findings[0].default_severity.name, "WARNING")

    def test_existing_movie_and_sequence_resources_pass(self):
        movie = self.core.ResourceId(
            kind=self.core.ResourceKind.MOVIE, name="Movie", file_path="//movie.mov"
        )
        sequence = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE_SEQUENCE,
            name="Sequence", file_path="//frame_0001.png",
        )
        self.assertEqual(
            self.checks.check_movie_clip_availability(
                self.make_context([movie], exists=True)
            ).status.value,
            "passed",
        )
        self.assertEqual(
            self.checks.check_image_sequence_availability(
                self.make_context([sequence], exists=True)
            ).status.value,
            "passed",
        )

    def test_movie_resource_finding_does_not_label_image_movie_as_image_datablock(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.MOVIE,
            name="MovieTexture",
            file_path="//movie.mp4",
            references=(self.core.ResourceReference(
                module="scene", owner_type="movie_image_node",
                owner_name="Material", node_name="Movie Texture",
                resource_detail="Image datablock source=MOVIE",
            ),),
        )
        outcome = self.checks.check_movie_clip_availability(
            self.make_context([resource], exists=False)
        )
        finding = outcome.findings[0]
        self.assertNotIn("image_datablocks", finding.evidence)
        self.assertEqual(finding.evidence["resource_kinds"], ("movie",))

    def test_linked_library_and_packed_resource_checks_use_catalog_identifiers(self):
        registry = importlib.import_module(f"{PACKAGE}.core.registry").get_registry()
        self.assertIn("RDC-EXT-002", registry)
        self.assertIn("RDC-EXT-003", registry)
        self.assertEqual(
            getattr(registry["RDC-EXT-002"], "__check_id__"),
            "RDC-EXT-002",
        )
        self.assertEqual(
            getattr(registry["RDC-EXT-003"], "__check_id__"),
            "RDC-EXT-003",
        )


if __name__ == "__main__":
    unittest.main()
