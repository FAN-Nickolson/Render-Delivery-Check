"""Wave C external-resource checks: sounds, fonts, caches, volumes and sequence coverage."""

from __future__ import annotations

import importlib
import types
import unittest
from unittest.mock import patch
from unittest.mock import patch

import test_p1_7_mvp_completion as shared

ids = shared.ids
read_only = shared.read_only
status = shared.status_module
severity = shared.severity_module
ResourceId = read_only.ResourceId
ResourceKind = read_only.ResourceKind
ResourceReference = read_only.ResourceReference
inspector_module = shared.inspector_module
BlenderInspector = inspector_module.BlenderInspector
external = shared.checks_external
registry = shared.registry_module


class FakeImage:
    def __init__(self, name, filepath, *, source="SEQUENCE", packed_file=None):
        self.name = name
        self.filepath = filepath
        self.source = source
        self.packed_file = packed_file
        self.frame_duration = 3


class FakeNode:
    def __init__(self, image, image_user):
        self.name = "Sequence Image"
        self.image = image
        self.image_user = image_user


class FakeMaterial:
    def __init__(self, node):
        self.name = "Sequence Material"
        self.use_nodes = True
        self.node_tree = types.SimpleNamespace(nodes=[node])


class FakeObject:
    def __init__(self, name, object_type, data, *, modifiers=(), constraints=(),
                 particle_systems=(), hide_render=False):
        self.name = name
        self.type = object_type
        self.data = data
        self.modifiers = list(modifiers)
        self.constraints = list(constraints)
        self.particle_systems = list(particle_systems)
        self.material_slots = []
        self.hide_render = hide_render


class WaveCRegistryTests(unittest.TestCase):
    def test_all_five_wave_c_ids_are_registered_and_read_only(self):
        expected = {
            ids.RDC_EXT_006, ids.RDC_EXT_007, ids.RDC_EXT_008,
            ids.RDC_EXT_009, ids.RDC_EXT_011,
        }
        registered = registry.get_registry()
        self.assertTrue(expected.issubset(registered))
        for check_id in expected:
            self.assertIs(getattr(registered[check_id], "__rdc_read_only__", None), True)
            self.assertEqual(getattr(registered[check_id], "__check_id__", None), check_id)

    def test_registry_is_mvp_1_0_and_wave_e_1_x(self):
        expected = set(ids.MVP_CHECK_IDS) | set(ids.ADDITIONAL_1_0_CHECK_IDS) | set(ids.ADDITIONAL_1_X_CHECK_IDS)
        self.assertEqual(len(ids.MVP_CHECK_IDS), 19)
        self.assertEqual(len(ids.ADDITIONAL_1_0_CHECK_IDS), 22)
        self.assertEqual(set(registry.get_registry()), expected)
        self.assertEqual(len(expected), 43)


class WaveCInspectorInventoryTests(unittest.TestCase):
    @staticmethod
    def make_scene(objects):
        return types.SimpleNamespace(
            name="WaveCScene",
            objects=list(objects),
            world=None,
            render=types.SimpleNamespace(use_compositing=False),
            compositing_node_group=None,
            use_nodes=False,
            node_tree=None,
        )

    def test_sounds_collect_visible_speaker_resources_and_deduplicate(self):
        sound = types.SimpleNamespace(
            name="Audio_Main", filepath="//audio/main.wav", packed_file=None,
            as_pointer=lambda: 501,
        )
        speaker_a = FakeObject("Speaker_A", "SPEAKER", types.SimpleNamespace(sound=sound))
        speaker_b = FakeObject("Speaker_B", "SPEAKER", types.SimpleNamespace(sound=sound))
        hidden = FakeObject(
            "HiddenSpeaker", "SPEAKER", types.SimpleNamespace(sound=types.SimpleNamespace(
                name="Hidden", filepath="//audio/hidden.wav", packed_file=None,
            )), hide_render=True,
        )
        scene = self.make_scene([speaker_a, speaker_b, hidden])
        resources = BlenderInspector(scene).sounds()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].kind, ResourceKind.SOUND)
        self.assertEqual(resources[0].file_path, "//audio/main.wav")
        self.assertEqual(len(resources[0].references), 2)

    def test_sound_inventory_includes_sequencer_sound_strips_and_deduplicates_with_speakers(self):
        sound = types.SimpleNamespace(
            name="SharedAudio", filepath="//audio/shared.wav", packed_file=None,
            as_pointer=lambda: 511,
        )
        speaker = FakeObject("Speaker", "SPEAKER", types.SimpleNamespace(sound=sound))
        strip = types.SimpleNamespace(
            name="Music Strip", type="SOUND", sound=sound, mute=False,
        )
        scene = self.make_scene([speaker])
        scene.sequence_editor = types.SimpleNamespace(strips_all=[strip])

        resources = BlenderInspector(scene).sounds()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].file_path, "//audio/shared.wav")
        self.assertEqual(len(resources[0].references), 2)
        self.assertEqual(
            {ref.owner_type for ref in resources[0].references},
            {"speaker_object", "sequencer_sound_strip"},
        )

    def test_muted_sequencer_sound_strip_is_not_inventoried(self):
        sound = types.SimpleNamespace(name="MutedAudio", filepath="//audio/muted.wav", packed_file=None)
        strip = types.SimpleNamespace(name="Muted Strip", type="SOUND", sound=sound, mute=True)
        scene = self.make_scene([])
        scene.sequence_editor = types.SimpleNamespace(strips_all=[strip])
        self.assertEqual(BlenderInspector(scene).sounds(), ())

    def test_unreadable_sequencer_strip_inventory_is_unverifiable(self):
        scene = self.make_scene([])
        scene.sequence_editor = types.SimpleNamespace(strips_all=None, sequences_all=None)
        self.assertIsNone(BlenderInspector(scene).sounds())

    def test_packed_sounds_are_not_reported_as_external(self):
        sound = types.SimpleNamespace(name="Packed", filepath="//audio/packed.wav", packed_file=object())
        speaker = FakeObject("Speaker", "SPEAKER", types.SimpleNamespace(sound=sound))
        self.assertEqual(BlenderInspector(self.make_scene([speaker])).sounds(), ())

    def test_muted_speaker_is_not_inventoried(self):
        sound = types.SimpleNamespace(name="Muted", filepath="//audio/muted.wav", packed_file=None)
        speaker = FakeObject("MutedSpeaker", "SPEAKER", types.SimpleNamespace(sound=sound, muted=True))
        self.assertEqual(BlenderInspector(self.make_scene([speaker])).sounds(), ())

    def test_packed_resources_count_covers_supported_datablocks_and_packed_udim_tiles(self):
        packed = object()
        data = types.SimpleNamespace(
            images=[
                types.SimpleNamespace(packed_file=packed, packed_files=()),
                types.SimpleNamespace(packed_file=None, packed_files=[types.SimpleNamespace(packed_file=packed)]),
                types.SimpleNamespace(packed_file=None, packed_files=()),
            ],
            sounds=[types.SimpleNamespace(packed_file=packed)],
            fonts=[types.SimpleNamespace(packed_file=packed)],
            volumes=[types.SimpleNamespace(packed_file=packed)],
            libraries=[types.SimpleNamespace(packed_file=packed)],
        )
        with patch.object(inspector_module, "bpy", types.SimpleNamespace(data=data)):
            self.assertEqual(BlenderInspector.packed_resources_count(None), 6)

    def test_packed_resources_count_is_unverifiable_if_required_collection_is_unavailable(self):
        data = types.SimpleNamespace(images=[], sounds=[], fonts=[], volumes=[])
        with patch.object(inspector_module, "bpy", types.SimpleNamespace(data=data)):
            self.assertIsNone(BlenderInspector.packed_resources_count(None))

    def test_muted_speaker_is_not_inventoried(self):
        sound = types.SimpleNamespace(name="Muted", filepath="//audio/muted.wav", packed_file=None)
        speaker_data = types.SimpleNamespace(sound=sound, muted=True)
        speaker = FakeObject("MutedSpeaker", "SPEAKER", speaker_data)
        self.assertEqual(BlenderInspector(self.make_scene([speaker])).sounds(), ())

    def test_fonts_collect_only_external_font_slots_on_visible_text_objects(self):
        regular = types.SimpleNamespace(name="Regular", filepath="//fonts/regular.otf", packed_file=None)
        bold = types.SimpleNamespace(name="Bold", filepath="//fonts/bold.otf", packed_file=None)
        packed = types.SimpleNamespace(name="Packed", filepath="//fonts/packed.otf", packed_file=object())
        text_curve = types.SimpleNamespace(
            font=regular, font_bold=bold, font_italic=None, font_bold_italic=packed,
        )
        text_obj = FakeObject("Text", "FONT", text_curve)
        hidden = FakeObject("HiddenText", "FONT", types.SimpleNamespace(
            font=types.SimpleNamespace(name="Hidden", filepath="//fonts/hidden.otf", packed_file=None),
            font_bold=None, font_italic=None, font_bold_italic=None,
        ), hide_render=True)
        non_text = FakeObject("Mesh", "MESH", text_curve)
        resources = BlenderInspector(self.make_scene([text_obj, hidden, non_text])).fonts()
        self.assertEqual({item.file_path for item in resources}, {"//fonts/regular.otf", "//fonts/bold.otf"})
        self.assertTrue(all(item.kind is ResourceKind.FONT for item in resources))

    def test_blank_builtin_font_path_is_not_treated_as_external_dependency(self):
        builtin = types.SimpleNamespace(name="Bfont", filepath="", packed_file=None)
        text_obj = FakeObject("Text", "FONT", types.SimpleNamespace(
            font=builtin, font_bold=None, font_italic=None, font_bold_italic=None,
        ))
        self.assertEqual(BlenderInspector(self.make_scene([text_obj])).fonts(), ())

    def test_cache_inventory_collects_cache_files_and_baked_point_caches(self):
        cache_file = types.SimpleNamespace(name="Alembic", filepath="//cache/shot.abc", as_pointer=lambda: 601)
        point_cache = types.SimpleNamespace(
            name="ClothCache", filepath="//cache/cloth", is_baked=True,
            use_disk_cache=True, use_external=False, as_pointer=lambda: 602,
        )
        unbaked_cache = types.SimpleNamespace(
            name="Unbaked", filepath="//cache/unbaked", is_baked=False,
            use_disk_cache=True, use_external=False,
        )
        modifier = types.SimpleNamespace(
            name="MeshSequenceCache", show_render=True, cache_file=cache_file,
            point_cache=point_cache,
        )
        unbaked_modifier = types.SimpleNamespace(
            name="UnbakedModifier", show_render=True, cache_file=None,
            point_cache=unbaked_cache,
        )
        hidden_modifier = types.SimpleNamespace(
            name="HiddenModifier", show_render=False, cache_file=types.SimpleNamespace(
                name="HiddenCache", filepath="//cache/hidden.abc", as_pointer=lambda: 603,
            ), point_cache=None,
        )
        obj = FakeObject("Cube", "MESH", None, modifiers=[modifier, unbaked_modifier, hidden_modifier])
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual({item.file_path for item in resources}, {"//cache/shot.abc", "//cache/cloth"})
        self.assertTrue(all(item.kind is ResourceKind.CACHE for item in resources))
        point_resource = next(item for item in resources if item.name == "ClothCache")
        self.assertIn("cache_path_type=directory", point_resource.references[0].resource_detail)

    def test_cache_file_sequence_is_unverifiable_not_checked_as_one_file(self):
        cache_file = types.SimpleNamespace(
            name="AlembicSequence", filepath="//cache/shot.abc", is_sequence=True,
            as_pointer=lambda: 605,
        )
        modifier = types.SimpleNamespace(name="SequenceCache", show_render=True, cache_file=cache_file)
        obj = FakeObject("Cube", "MESH", None, modifiers=[modifier])
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)
        self.assertIn("sequence is not expanded", resources[0].references[0].resource_detail)

    def test_fluid_domain_baked_cache_directory_is_inventoried(self):
        domain = types.SimpleNamespace(
            name="FluidDomain", cache_directory="//cache/fluid", has_cache_baked_any=True,
        )
        modifier = types.SimpleNamespace(
            name="Fluid", show_render=True, cache_file=None, domain_settings=domain,
        )
        obj = FakeObject("Domain", "MESH", None, modifiers=[modifier])
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].file_path, "//cache/fluid")
        self.assertIn("cache_path_type=directory", resources[0].references[0].resource_detail)

    def test_fluid_domain_unbaked_cache_directory_is_excluded(self):
        domain = types.SimpleNamespace(
            name="FluidDomain", cache_directory="//cache/fluid", has_cache_baked_any=False,
        )
        modifier = types.SimpleNamespace(
            name="Fluid", show_render=True, cache_file=None, domain_settings=domain,
        )
        obj = FakeObject("Domain", "MESH", None, modifiers=[modifier])
        self.assertEqual(BlenderInspector(self.make_scene([obj])).caches(), ())

    def test_rigid_body_world_baked_point_cache_is_inventoried(self):
        point_cache = types.SimpleNamespace(
            name="RigidBodies", filepath="//cache/rigidbody", is_baked=True,
            use_disk_cache=True, use_external=False, as_pointer=lambda: 606,
        )
        scene = self.make_scene([])
        scene.rigidbody_world = types.SimpleNamespace(enabled=True, point_cache=point_cache)
        resources = BlenderInspector(scene).caches()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].file_path, "//cache/rigidbody")
        self.assertEqual(resources[0].references[0].owner_type, "rigid_body_world_point_cache")

    def test_dynamic_paint_active_surface_cache_is_inventoried(self):
        active_cache = types.SimpleNamespace(
            name="PaintCache", filepath="//cache/paint", is_baked=True,
            use_disk_cache=True, use_external=False, as_pointer=lambda: 607,
        )
        inactive_cache = types.SimpleNamespace(
            name="InactivePaintCache", filepath="//cache/paint_inactive", is_baked=True,
            use_disk_cache=True, use_external=False, as_pointer=lambda: 608,
        )
        canvas = types.SimpleNamespace(canvas_surfaces=[
            types.SimpleNamespace(name="ActiveSurface", is_active=True, point_cache=active_cache),
            types.SimpleNamespace(name="InactiveSurface", is_active=False, point_cache=inactive_cache),
        ])
        modifier = types.SimpleNamespace(
            name="DynamicPaint", show_render=True, cache_file=None, canvas_settings=canvas,
        )
        obj = FakeObject("Canvas", "MESH", None, modifiers=[modifier])
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].file_path, "//cache/paint")
        self.assertEqual(
            resources[0].references[0].owner_type,
            "dynamic_paint_surface_point_cache",
        )

    def test_unknown_point_cache_bake_state_is_retained_as_unverifiable(self):
        point_cache = types.SimpleNamespace(
            name="UnknownBakeState", filepath="//cache/unknown", is_baked=None,
            use_disk_cache=True, use_external=False, as_pointer=lambda: 609,
        )
        modifier = types.SimpleNamespace(name="Modifier", show_render=True, cache_file=None, point_cache=point_cache)
        obj = FakeObject("Cube", "MESH", None, modifiers=[modifier])
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)
        self.assertIn("bake state is not observable", resources[0].references[0].resource_detail)

    def test_cache_file_references_are_deduplicated_across_modifiers(self):
        cache_file = types.SimpleNamespace(name="SharedCache", filepath="//cache/shared.abc", as_pointer=lambda: 604)
        modifiers = [
            types.SimpleNamespace(name=f"Modifier{i}", show_render=True, cache_file=cache_file)
            for i in range(2)
        ]
        obj = FakeObject("Cube", "MESH", None, modifiers=modifiers)
        resources = BlenderInspector(self.make_scene([obj])).caches()
        self.assertEqual(len(resources), 1)
        self.assertEqual(len(resources[0].references), 2)

    def test_packed_resources_count_includes_supported_datablock_kinds_and_packed_udim_tiles(self):
        packed = object()
        data = types.SimpleNamespace(
            images=[
                types.SimpleNamespace(packed_file=packed, packed_files=()),
                types.SimpleNamespace(
                    packed_file=None,
                    packed_files=[types.SimpleNamespace(packed_file=packed)],
                ),
                types.SimpleNamespace(packed_file=None, packed_files=()),
            ],
            sounds=[types.SimpleNamespace(packed_file=packed)],
            fonts=[types.SimpleNamespace(packed_file=packed)],
            volumes=[types.SimpleNamespace(packed_file=packed)],
            libraries=[types.SimpleNamespace(packed_file=packed)],
        )
        with patch.object(inspector_module, "bpy", types.SimpleNamespace(data=data)):
            self.assertEqual(BlenderInspector.packed_resources_count(None), 6)

    def test_packed_resources_count_returns_none_when_required_collection_is_unreadable(self):
        data = types.SimpleNamespace(
            images=[], sounds=[], fonts=[], volumes=[],
        )
        with patch.object(inspector_module, "bpy", types.SimpleNamespace(data=data)):
            self.assertIsNone(BlenderInspector.packed_resources_count(None))

    def test_volume_inventory_collects_active_volume_objects_and_excludes_packed(self):
        volume = types.SimpleNamespace(name="Smoke", filepath="//volumes/smoke.vdb", packed_file=None, is_sequence=False)
        packed = types.SimpleNamespace(name="PackedVolume", filepath="//volumes/packed.vdb", packed_file=object(), is_sequence=False)
        sequence = types.SimpleNamespace(name="VolumeSequence", filepath="//volumes/frame_####.vdb", packed_file=None, is_sequence=True)
        objects = [
            FakeObject("VolumeObject", "VOLUME", volume),
            FakeObject("PackedObject", "VOLUME", packed),
            FakeObject("SequenceObject", "VOLUME", sequence),
        ]
        resources = BlenderInspector(self.make_scene(objects)).volumes()
        self.assertEqual(len(resources), 2)
        self.assertEqual(resources[0].file_path, "//volumes/smoke.vdb")
        unresolved = next(item for item in resources if item.name == "VolumeSequence")
        self.assertIsNone(unresolved.file_path)
        self.assertIn("not expanded", unresolved.references[0].resource_detail)

    def test_sequence_frame_coverage_expands_explicit_hash_template_and_duration(self):
        image = FakeImage("Plate", "//sequence/plate_####.exr")
        image_user = types.SimpleNamespace(frame_duration=3, frame_offset=0)
        node = FakeNode(image, image_user)
        material = FakeMaterial(node)
        obj = FakeObject("Cube", "MESH", None)
        obj.material_slots = [types.SimpleNamespace(material=material)]
        resources = BlenderInspector(self.make_scene([obj])).image_sequence_frame_coverage()
        self.assertEqual(
            {item.file_path for item in resources},
            {"//sequence/plate_0001.exr", "//sequence/plate_0002.exr", "//sequence/plate_0003.exr"},
        )
        self.assertTrue(all(item.kind is ResourceKind.IMAGE_SEQUENCE for item in resources))

    def test_sequence_frame_coverage_respects_explicit_frame_offset(self):
        image = FakeImage("Plate", "//sequence/plate_####.exr")
        image_user = types.SimpleNamespace(frame_duration=2, frame_offset=4)
        node = FakeNode(image, image_user)
        obj = FakeObject("Cube", "MESH", None)
        obj.material_slots = [types.SimpleNamespace(material=FakeMaterial(node))]
        resources = BlenderInspector(self.make_scene([obj])).image_sequence_frame_coverage()
        self.assertEqual(
            {item.file_path for item in resources},
            {"//sequence/plate_0005.exr", "//sequence/plate_0006.exr"},
        )

    def test_sequence_frame_coverage_returns_unverifiable_for_unknown_template(self):
        image = FakeImage("Plate", "//sequence/plate_%04d.exr")
        node = FakeNode(image, types.SimpleNamespace(frame_duration=3, frame_offset=0))
        obj = FakeObject("Cube", "MESH", None)
        obj.material_slots = [types.SimpleNamespace(material=FakeMaterial(node))]
        resources = BlenderInspector(self.make_scene([obj])).image_sequence_frame_coverage()
        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)
        self.assertIn("frame token", resources[0].references[0].resource_detail)

    def test_sequence_frame_coverage_caps_excessive_duration(self):
        image = FakeImage("Plate", "//sequence/plate_####.exr")
        node = FakeNode(image, types.SimpleNamespace(frame_duration=10001, frame_offset=0))
        obj = FakeObject("Cube", "MESH", None)
        obj.material_slots = [types.SimpleNamespace(material=FakeMaterial(node))]
        resources = BlenderInspector(self.make_scene([obj])).image_sequence_frame_coverage()
        self.assertEqual(len(resources), 1)
        self.assertIsNone(resources[0].file_path)
        self.assertIn("coverage limit", resources[0].references[0].resource_detail)


class WaveCCheckTests(unittest.TestCase):
    def test_all_five_checks_are_callable_and_use_canonical_ids(self):
        registry_map = registry.get_registry()
        for check_id in (ids.RDC_EXT_006, ids.RDC_EXT_007, ids.RDC_EXT_008, ids.RDC_EXT_009, ids.RDC_EXT_011):
            fn = registry_map[check_id]
            self.assertIs(getattr(fn, "__rdc_read_only__", None), True)
            self.assertEqual(getattr(fn, "__check_id__", None), check_id)

    def test_sound_missing_path_reports_ext006_with_traceability(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.SOUND, "MissingSound", file_path="//audio/missing.wav",
            references=(ResourceReference("scene", "speaker_object", "Speaker", object_name="Speaker"),),
        )
        factory.blender.sounds = lambda: (resource,)
        factory.filesystem = shared.FakeFilesystem({
            "/project/audio/missing.wav": shared.path_results.FilesystemObservation(
                shared.path_results.FilesystemState.MISSING, reason="path_not_found",
            )
        })
        outcome = external.check_sound_resource_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertEqual(finding.check_id, ids.RDC_EXT_006)
        self.assertEqual(finding.evidence["availability_state"], "missing")
        self.assertEqual(finding.source_context["references"][0]["owner_name"], "Speaker")

    def test_present_path_with_unknown_object_type_is_unverifiable(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.SOUND, "UnknownTypeSound", file_path="//audio/unknown.wav",
            references=(ResourceReference("scene", "speaker_object", "Speaker"),),
        )
        factory.blender.sounds = lambda: (resource,)
        factory.filesystem = shared.FakeFilesystem({
            "/project/audio/unknown.wav": shared.path_results.FilesystemObservation(
                shared.path_results.FilesystemState.PRESENT,
                object_type="unknown", reason="object_type_unavailable",
            )
        })
        outcome = external.check_sound_resource_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "unverifiable")
        self.assertIn("object type could not be determined", outcome.findings[0].evidence["unverifiable_reason"])

    def test_font_inventory_failure_is_unverifiable(self):
        factory = shared.ContextFactory()
        factory.blender.fonts = lambda: None
        outcome = external.check_font_resource_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].check_id, ids.RDC_EXT_007)
        self.assertFalse(outcome.findings[0].target_dependency)

    def test_cache_directory_is_accepted_as_present_cache_resource(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.CACHE, "BakedPointCache", file_path="//cache/cloth",
            references=(ResourceReference("scene", "baked_point_cache", "Cloth", object_name="Cube", resource_detail="cache_path_type=directory"),),
        )
        factory.blender.caches = lambda: (resource,)
        factory.filesystem = shared.FakeFilesystem({
            "/project/cache/cloth": shared.path_results.FilesystemObservation(
                shared.path_results.FilesystemState.PRESENT, object_type="directory",
            )
        })
        outcome = external.check_cache_and_simulation_resource_paths(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_volume_missing_file_reports_ext009(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.VOLUME, "SmokeVolume", file_path="//volumes/smoke.vdb",
            references=(ResourceReference("scene", "volume_object", "VolumeObject", object_name="VolumeObject"),),
        )
        factory.blender.volumes = lambda: (resource,)
        factory.filesystem = shared.FakeFilesystem({
            "/project/volumes/smoke.vdb": shared.path_results.FilesystemObservation(
                shared.path_results.FilesystemState.MISSING, reason="path_not_found",
            )
        })
        outcome = external.check_volume_resource_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].check_id, ids.RDC_EXT_009)

    def test_sequence_coverage_reports_each_missing_frame_under_ext011(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.IMAGE_SEQUENCE, "Sequence [frame 0002]", file_path="//seq/frame_0002.exr",
            references=(ResourceReference("scene", "material", "Material", object_name="Cube", resource_detail="Image sequence frame 2"),),
        )
        factory.blender.image_sequence_frame_coverage = lambda: (resource,)
        factory.filesystem = shared.FakeFilesystem({
            "/project/seq/frame_0002.exr": shared.path_results.FilesystemObservation(
                shared.path_results.FilesystemState.MISSING, reason="path_not_found",
            )
        })
        outcome = external.check_image_sequence_frame_coverage(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].check_id, ids.RDC_EXT_011)

    def test_missing_frame_template_is_unverifiable_not_missing(self):
        factory = shared.ContextFactory()
        resource = ResourceId(
            ResourceKind.IMAGE_SEQUENCE, "Sequence", file_path=None,
            references=(ResourceReference("scene", "material", "Material", object_name="Cube", resource_detail="Image sequence frame coverage unavailable: no token"),),
        )
        factory.blender.image_sequence_frame_coverage = lambda: (resource,)
        outcome = external.check_image_sequence_frame_coverage(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertNotEqual(outcome.findings[0].evidence["availability_state"], "missing")

    def test_packed_resource_check_uses_expanded_supported_inventory(self):
        factory = shared.ContextFactory()
        factory.blender.packed_resources_count = lambda: 3
        outcome = external.check_packed_images(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].message_args["count"], 3)
        self.assertEqual(outcome.findings[0].evidence["observation"], "packed_resource_count_observed")

    def test_wave_c_finding_messages_and_recommendations_format(self):
        factory = shared.ContextFactory()
        resources = [
            (ids.RDC_EXT_006, ResourceKind.SOUND, "Sound", "//sound.wav", external.check_sound_resource_availability, "sounds"),
            (ids.RDC_EXT_007, ResourceKind.FONT, "Font", "//font.otf", external.check_font_resource_availability, "fonts"),
            (ids.RDC_EXT_008, ResourceKind.CACHE, "Cache", "//cache.abc", external.check_cache_and_simulation_resource_paths, "caches"),
            (ids.RDC_EXT_009, ResourceKind.VOLUME, "Volume", "//volume.vdb", external.check_volume_resource_availability, "volumes"),
            (ids.RDC_EXT_011, ResourceKind.IMAGE_SEQUENCE, "Sequence", "//seq_0001.exr", external.check_image_sequence_frame_coverage, "image_sequence_frame_coverage"),
        ]
        observations = {}
        for check_id, kind, name, path, fn, getter_name in resources:
            resource = ResourceId(
                kind, name, file_path=path,
                references=(ResourceReference("scene", "fixture_owner", "Owner", object_name="Object"),),
            )
            setattr(factory.blender, getter_name, lambda resource=resource: (resource,))
            # FakeFilesystem defaults to PRESENT; no real file operations occur.
            outcome = fn(factory.context())
            for finding in outcome.findings:
                shared.i18n_module.t_strict(finding.title_key)
                shared.i18n_module.t_strict(finding.message_key, **dict(finding.message_args))
                if finding.recommendation_key:
                    shared.i18n_module.t_strict(finding.recommendation_key)


if __name__ == "__main__":
    unittest.main()
