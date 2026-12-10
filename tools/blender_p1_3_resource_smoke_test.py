"""Blender-runtime smoke test for RDC P1-3 resource support.

Run from Blender's Python Console after enabling RDC 1.0.5:
    p = r"...\\blender_p1_3_resource_smoke_test.py"
    exec(compile(open(p, encoding="utf-8").read(), p, "exec"))

All test inputs are plain Python fixtures. No Blender datablocks, scenes,
materials, images, movie clips, files, or directories are created or changed.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import traceback
import types


def _load_package_module(suffix: str):
    candidates = [name for name in sys.modules if name.endswith(suffix)]
    if candidates:
        return importlib.import_module(candidates[0])
    return importlib.import_module(
        "bl_ext.user_default.render_delivery_check" + suffix
    )


inspector_module = _load_package_module(".inspection.blender_data")
read_only_module = _load_package_module(".core.read_only")
checks_module = _load_package_module(".checks.external_dependencies")
BlenderInspector = inspector_module.BlenderInspector
ResourceKind = read_only_module.ResourceKind
ResourceId = read_only_module.ResourceId
ResourceReference = read_only_module.ResourceReference
path_results_module = _load_package_module(".core.path_results")


class FakeTile:
    def __init__(self, number, generated=False):
        self.number = number
        self.is_generated_tile = generated


class FakePackedImageFile:
    def __init__(self, tile_number, packed_file=True):
        self.tile_number = tile_number
        self.packed_file = object() if packed_file else None


class FakeImage:
    def __init__(self, name, filepath, *, source="FILE", tiles=(),
                 packed_file=None, packed_files=(), frame_path=None):
        self.name = name
        self.filepath = filepath
        self.source = source
        self.packed_file = packed_file
        self.packed_files = tuple(packed_files)
        self.tiles = tuple(tiles)
        self._frame_path = frame_path

    def filepath_from_user(self, *, image_user=None):
        return self._frame_path or self.filepath


class FakeMovieClip:
    def __init__(self, name, filepath, source="MOVIE"):
        self.name = name
        self.filepath = filepath
        self.source = source


class FakeNode:
    def __init__(self, name, *, image=None, clip=None, image_user=None, mute=False):
        self.name = name
        self.image = image
        self.clip = clip
        self.image_user = image_user
        self.mute = mute


class FakeTree:
    def __init__(self, name, nodes):
        self.name = name
        self.nodes = list(nodes)


class FakePaths:
    @staticmethod
    def resolve_detailed(path):
        if not path:
            return path_results_module.PathResolution(
                raw_path=path,
                status=path_results_module.PathResolutionStatus.EMPTY,
                reason="empty_path",
            )
        if path.startswith("//"):
            resolved = "C:/rdc_fixture/" + path[2:].replace("\\", "/")
        elif os.path.isabs(path):
            resolved = path
        else:
            return path_results_module.PathResolution(
                raw_path=path,
                status=path_results_module.PathResolutionStatus.UNRESOLVED_BASE,
                reason="plain_relative_path_has_no_defined_base",
            )
        return path_results_module.PathResolution(
            raw_path=path,
            status=path_results_module.PathResolutionStatus.RESOLVED,
            resolved_path=resolved,
        )


class FakeFilesystem:
    def __init__(self, existing):
        self.existing = {os.path.normcase(os.path.normpath(p)) for p in existing}

    def inspect_path(self, path):
        if os.path.normcase(os.path.normpath(path)) in self.existing:
            return path_results_module.FilesystemObservation(
                state=path_results_module.FilesystemState.PRESENT,
                object_type="file",
            )
        return path_results_module.FilesystemObservation(
            state=path_results_module.FilesystemState.MISSING,
            reason="path_not_found",
        )


def _material(name, tree):
    return types.SimpleNamespace(name=name, use_nodes=True, node_tree=tree)


def _object(name, *materials, constraints=()):
    return types.SimpleNamespace(
        name=name,
        material_slots=[types.SimpleNamespace(material=m) for m in materials],
        constraints=list(constraints),
        hide_render=False,
    )


def _scene(*, objects=(), compositor=None, active_clip=None, strips=()):
    return types.SimpleNamespace(
        name="P1_3_FixtureScene",
        objects=list(objects),
        world=None,
        active_clip=active_clip,
        sequence_editor=types.SimpleNamespace(strips=list(strips)),
        render=types.SimpleNamespace(use_compositing=True),
        compositing_node_group=compositor,
        use_nodes=True,
        node_tree=None,
    )


report = {
    "blender_version": getattr(
        getattr(sys.modules.get("bpy"), "app", None), "version_string", "unknown"
    ),
    "cases": {},
    "errors": [],
}


def check(name, condition, detail=""):
    report["cases"][name] = {"pass": bool(condition), "detail": detail}
    if not condition:
        report["errors"].append(name)


def main():
    import bpy

    dirty_before = bool(getattr(bpy.data, "is_dirty", False))
    report["baseline_dirty"] = dirty_before

    image_user = types.SimpleNamespace(
        frame_current=1001,
        frame_start=1,
        frame_offset=0,
        frame_duration=4,
        use_cyclic=False,
    )
    sequence = FakeImage(
        "PlateSequence", "//sequence/plate_####.exr", source="SEQUENCE",
        frame_path="//sequence/plate_1001.exr",
    )
    tiled = FakeImage(
        "UDIMAlbedo", "//textures/albedo.<UDIM>.exr", source="TILED",
        tiles=(FakeTile(1001), FakeTile(1002), FakeTile(1003, generated=True)),
    )
    partially_packed_tiled = FakeImage(
        "PartiallyPackedUDIM", "//textures/partial.<UDIM>.exr", source="TILED",
        packed_file=object(),
        packed_files=(FakePackedImageFile(1001),),
        tiles=(FakeTile(1001), FakeTile(1002)),
    )
    movie_image = FakeImage(
        "MovieTexture", "//media/texture_movie.mp4", source="MOVIE"
    )
    movie_active = FakeMovieClip("ActiveClip", "//media/missing.mov")
    movie_compositor = FakeMovieClip("CompositorClip", "//media/available.mov")
    movie_vse = FakeMovieClip("VSEOnlyClip", "//media/vse_deferred.mov")
    movie_sequence = FakeMovieClip(
        "MovieClipSequence", "//media/clip_####.png", source="SEQUENCE"
    )

    material = _material("FixtureMaterial", FakeTree("MaterialTree", [
        FakeNode("SequenceTexture", image=sequence, image_user=image_user),
        FakeNode("TiledTexture", image=tiled),
        FakeNode("MovieTexture", image=movie_image),
        FakeNode("PartiallyPackedUDIM", image=partially_packed_tiled),
    ]))
    compositor = FakeTree("CompositorTree", [
        FakeNode("MovieClipNode", clip=movie_compositor),
    ])
    scene = _scene(
        objects=[_object("FixtureObject", material)],
        compositor=compositor,
        active_clip=movie_active,
        strips=[types.SimpleNamespace(type="MOVIE", clip=movie_vse)],
    )

    inspector = BlenderInspector(scene)
    ordinary_images = inspector.used_images()
    tiled_images = inspector.tiled_images()
    image_sequences = inspector.image_sequences()
    movie_clips = inspector.movie_clips()

    check(
        "sequence_source_is_not_misclassified_as_still_image",
        not ordinary_images,
        "SEQUENCE image sources are routed to RDC-EXT-010, not RDC-EXT-001.",
    )
    check(
        "sequence_uses_image_user_resolved_current_frame",
        len(image_sequences) == 1
        and image_sequences[0].kind is ResourceKind.IMAGE_SEQUENCE
        and image_sequences[0].file_path == "//sequence/plate_1001.exr",
        "Uses Image.filepath_from_user(image_user=...) without changing ImageUser.",
    )
    # The same fixture intentionally contains a second, partially packed
    # UDIM image below. Filter this assertion to the image under test instead
    # of comparing the entire multi-image inventory against one image's paths.
    albedo_tiles = tuple(
        item for item in tiled_images
        if item.name.startswith("UDIMAlbedo [tile ")
    )
    check(
        "udim_external_tiles_are_expanded",
        len(albedo_tiles) == 2
        and {item.file_path for item in albedo_tiles}
        == {"//textures/albedo.1001.exr", "//textures/albedo.1002.exr"},
        "The UDIMAlbedo fixture expands to exactly its two non-generated external tiles.",
    )
    check(
        "all_tiled_image_fixtures_are_inventoried",
        {item.file_path for item in tiled_images}
        == {
            "//textures/albedo.1001.exr",
            "//textures/albedo.1002.exr",
            "//textures/partial.1002.exr",
        },
        "The aggregate inventory also retains the external sibling tile from the partially packed second image.",
    )
    check(
        "generated_udim_tiles_are_excluded",
        all("1003" not in (item.file_path or "") for item in tiled_images),
        "Generated tiles are not treated as external files.",
    )
    check(
        "packed_udim_tile_is_excluded_but_external_sibling_is_kept",
        {item.file_path for item in inspector.tiled_images()
         if item.name.startswith("PartiallyPackedUDIM")} == {
             "//textures/partial.1002.exr"
         },
        "Per-tile packed metadata is used; packing one tile does not hide other external tiles.",
    )
    check(
        "movie_clips_are_collected_from_scene_and_compositor",
        {item.name for item in movie_clips}
        == {"ActiveClip", "CompositorClip", "MovieTexture"},
        "Scene.active_clip, direct compositor clips and Image source=MOVIE are supported.",
    )
    check(
        "video_sequencer_strips_remain_out_of_scope",
        "VSEOnlyClip" not in {item.name for item in movie_clips},
        "Video Sequencer strip availability remains proposed RDC-EXT-014 (1.x).",
    )

    existing = {
        "C:/rdc_fixture/media/available.mov",
        "C:/rdc_fixture/media/texture_movie.mp4",
        "C:/rdc_fixture/sequence/plate_1001.exr",
        "C:/rdc_fixture/textures/albedo.1001.exr",
    }
    context = types.SimpleNamespace(
        blender=inspector,
        paths=FakePaths(),
        filesystem=FakeFilesystem(existing),
    )

    movie_outcome = checks_module.check_movie_clip_availability(context)
    sequence_outcome = checks_module.check_image_sequence_availability(context)
    movie_sequence_inventory = BlenderInspector(
        _scene(active_clip=movie_sequence)
    ).movie_clips()
    movie_sequence_context = types.SimpleNamespace(
        blender=types.SimpleNamespace(
            movie_clips=lambda: movie_sequence_inventory
        ),
        paths=FakePaths(),
        filesystem=FakeFilesystem(existing),
    )
    movie_sequence_outcome = checks_module.check_movie_clip_availability(
        movie_sequence_context
    )
    image_outcome = checks_module.check_missing_images(context)

    check(
        "movie_clip_missing_path_generates_ext005",
        movie_outcome.status.value == "with_findings"
        and any(item.check_id == "RDC-EXT-005" for item in movie_outcome.findings),
        "The missing active MovieClip is reported under RDC-EXT-005.",
    )
    check(
        "image_sequence_available_current_frame_passes_ext010",
        sequence_outcome.status.value == "passed",
        "The concrete current frame resolved by ImageUser exists.",
    )
    check(
        "movie_clip_sequence_source_is_unverifiable_not_treated_as_one_file",
        len(movie_sequence_inventory) == 1
        and movie_sequence_inventory[0].file_path is None
        and movie_sequence_outcome.status.value == "unverifiable"
        and movie_sequence_outcome.findings
        and movie_sequence_outcome.findings[0].check_id == "RDC-EXT-005"
        and "MovieClip source=SEQUENCE" in
            movie_sequence_outcome.findings[0].message_args["reason"],
        "The inspector keeps a MovieClip sequence path unresolved; EXT-005 reports the unsupported frame-resolution reason instead of testing the template as one file.",
    )
    check(
        "missing_udim_tile_generates_ext001_finding",
        image_outcome.status.value == "with_findings"
        and any(item.check_id == "RDC-EXT-001" for item in image_outcome.findings),
        "The missing external tile is reported by the existing image-file owner.",
    )
    check(
        "compositor_movie_clip_provenance_is_retained",
        any(
            reference.module == "compositor"
            for item in movie_clips
            for reference in item.references
        ),
        "Movie Clip inventory retains compositor source_context.",
    )

    dirty_after = bool(getattr(bpy.data, "is_dirty", False))
    report["final_dirty"] = dirty_after
    report["read_only_observation"] = (
        "unchanged_clean_baseline" if not dirty_before and not dirty_after
        else "inconclusive_baseline_dirty" if dirty_before
        else "dirty_state_changed"
    )
    report["failed_cases"] = [
        name for name, value in report["cases"].items() if not value["pass"]
    ]
    if dirty_before:
        report["errors"].append(
            "Diagnostic started with bpy.data.is_dirty=True; reopen a saved clean test file and run this as the first console command."
        )
    if not dirty_before and dirty_after:
        report["errors"].append(
            "Read-only observation failed: bpy.data.is_dirty changed during diagnostics."
        )
    report["result"] = (
        "FAIL" if report["failed_cases"] or (not dirty_before and dirty_after)
        else "INCONCLUSIVE" if dirty_before
        else "PASS"
    )


try:
    main()
except Exception as exc:
    report["errors"].append(f"{type(exc).__name__}: {exc}")
    report["traceback"] = traceback.format_exc()
    report["result"] = "FAIL"

print("RDC 1.0.5 P1-3 RESOURCE SMOKE TEST")
print(json.dumps(report, indent=2, ensure_ascii=False))
