"""Blender-runtime smoke test for RDC P1-2 image dependency inventory.

Run from Blender's Python Console after enabling RDC 1.0.4:
    p = r"...\\blender_p1_2_image_inventory_smoke_test.py"
    exec(compile(open(p, encoding="utf-8").read(), p, "exec"))

The fixtures are plain Python objects. The test does not create or modify
Blender datablocks, scenes, materials, images, or files.
"""

from __future__ import annotations

import importlib
import json
import sys
import traceback
import types


def _load_package_module(suffix: str):
    candidates = [
        name for name in sys.modules
        if name.endswith(suffix)
    ]
    if candidates:
        return importlib.import_module(candidates[0])
    return importlib.import_module(
        "bl_ext.user_default.render_delivery_check" + suffix
    )


inspector_module = _load_package_module(".inspection.blender_data")
read_only_module = _load_package_module(".core.read_only")
path_results_module = _load_package_module(".core.path_results")
check_module = _load_package_module(".checks.external_dependencies")
BlenderInspector = inspector_module.BlenderInspector
ResourceId = read_only_module.ResourceId
ResourceKind = read_only_module.ResourceKind
ResourceReference = read_only_module.ResourceReference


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


def _material(name, tree):
    return types.SimpleNamespace(name=name, use_nodes=True, node_tree=tree)


def _object(name, *materials):
    return types.SimpleNamespace(
        name=name,
        material_slots=[types.SimpleNamespace(material=m) for m in materials],
    )


def _scene(*, objects=(), world=None, compositor=None, compositor_enabled=True):
    return types.SimpleNamespace(
        name="P1_2_FakeScene",
        objects=list(objects),
        world=world,
        render=types.SimpleNamespace(use_compositing=compositor_enabled),
        compositing_node_group=compositor,
        # Blender 5.x keeps this deprecated attribute truthy; the adapter
        # must use the compositor node group and render switch instead.
        use_nodes=True,
        node_tree=None,
    )


report = {
    "blender_version": getattr(
        getattr(sys.modules.get("bpy"), "app", None),
        "version_string",
        "unknown",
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

    # Scene object materials, world and compositor contexts.
    shared = FakeImage("SharedImage", "//textures/shared_missing.png", pointer=101)
    packed = FakeImage("PackedImage", "//textures/packed.png", packed_file=object())
    orphan = FakeImage("OrphanImage", "//textures/orphan_missing.png")
    sequence = FakeImage("SequenceImage", "//seq/frame_0001.png", source="SEQUENCE")
    tiled = FakeImage("TiledImage", "//tiles/albedo.<UDIM>.exr", source="TILED")

    mat_a = _material("MaterialA", FakeTree("MaterialTreeA", [
        FakeNode("SharedTextureA", shared),
        FakeNode("PackedTexture", packed),
        FakeNode("SequenceTexture", sequence),
        FakeNode("TiledTexture", tiled),
    ]))
    mat_b = _material("MaterialB", FakeTree("MaterialTreeB", [
        FakeNode("SharedTextureB", shared),
    ]))
    world = types.SimpleNamespace(
        name="World",
        use_nodes=True,
        node_tree=FakeTree("WorldTree", [FakeNode("WorldTexture", shared)]),
    )
    compositor = FakeTree(
        "CompositorTree", [FakeNode("CompositorTexture", shared)]
    )
    scene = _scene(
        objects=[_object("Cube", mat_a), _object("Sphere", mat_b)],
        world=world,
        compositor=compositor,
        compositor_enabled=True,
    )

    resources = BlenderInspector(scene).used_images()
    by_name = {resource.name: resource for resource in resources}
    check(
        "orphaned_bpy_image_not_included",
        "OrphanImage" not in by_name,
        "Inventory is derived from supported active-scene references, not bpy.data.images wholesale.",
    )
    check(
        "packed_sequence_and_tiled_images_excluded_from_ext001",
        set(by_name) == {"SharedImage"},
        "Packed resources are separate; sequence/movie/tiled formats are deferred to their checks.",
    )
    check(
        "shared_image_deduplicated_across_contexts",
        len(resources) == 1 and len(resources[0].references) == 4,
        "Two object materials, World and Compositor aggregate into one resource with four references.",
    )
    check(
        "compositor_source_context_preserved",
        any(ref.module == "compositor" and ref.node_name == "CompositorTexture"
            for ref in resources[0].references),
        "Compositor-origin image references remain attributable to COMPOSITOR.",
    )

    # A disabled compositor must not be treated as an active scene dependency.
    disabled_scene = _scene(
        compositor=compositor,
        compositor_enabled=False,
    )
    disabled_resources = BlenderInspector(disabled_scene).used_images()
    check(
        "disabled_compositor_reference_excluded",
        disabled_resources == (),
        "A disabled compositor tree does not add an active dependency in this scoped check.",
    )

    # Nested node groups are deliberately out of scope for this bounded P1-2
    # inventory; EXT-012 owns deep dependency graph traversal.
    nested = FakeTree("NestedGroup", [
        FakeNode("NestedTexture", FakeImage("NestedImage", "//nested/missing.png"))
    ])
    nested_scene = _scene(objects=[_object(
        "Cube",
        _material("GroupedMaterial", FakeTree("OuterTree", [
            FakeNode("GroupInstance", node_tree=nested)
        ])),
    )])
    nested_resources = BlenderInspector(nested_scene).used_images()
    check(
        "nested_node_group_not_traversed_in_p1_2",
        nested_resources == (),
        "Nested groups and Geometry Nodes remain deferred to the documented complex-graph scope.",
    )

    # Same missing path in two Image datablocks (with different references)
    # must yield one EXT-001 finding and preserve both source contexts.
    reference_a = ResourceReference(
        module="scene", owner_type="material", owner_name="MaterialA",
        node_name="ImageA", object_name="Cube",
    )
    reference_b = ResourceReference(
        module="compositor", owner_type="compositor_node_tree",
        owner_name="CompositorTree", node_name="ImageB",
    )
    duplicate_resources = (
        ResourceId(
            kind=ResourceKind.IMAGE,
            name="ImageA",
            file_path="//textures/missing.png",
            references=(reference_a,),
        ),
        ResourceId(
            kind=ResourceKind.IMAGE,
            name="ImageB",
            file_path="//textures/./missing.png",
            references=(reference_b,),
        ),
    )

    class FakePaths:
        @staticmethod
        def resolve_detailed(_path):
            return path_results_module.PathResolution(
                raw_path=_path,
                status=path_results_module.PathResolutionStatus.RESOLVED,
                resolved_path="C:/rdc_test/textures/missing.png",
            )

    class FakeFilesystem:
        @staticmethod
        def inspect_path(_path):
            return path_results_module.FilesystemObservation(
                state=path_results_module.FilesystemState.MISSING,
                reason="path_not_found",
            )

    ctx = types.SimpleNamespace(
        blender=types.SimpleNamespace(used_images=lambda: duplicate_resources),
        paths=FakePaths(),
        filesystem=FakeFilesystem(),
    )
    outcome = check_module.check_missing_images(ctx)
    findings = tuple(getattr(outcome, "findings", ()))
    check(
        "duplicate_path_generates_single_finding",
        len(findings) == 1,
        "Two datablocks referencing one normalized missing file yield one finding.",
    )
    if findings:
        finding = findings[0]
        check(
            "deduplicated_finding_contains_both_datablocks",
            tuple(finding.evidence.get("image_datablocks", ())) == ("ImageA", "ImageB"),
            "Both image datablock names are retained in evidence.",
        )
        check(
            "deduplicated_finding_identifies_compositor_context",
            finding.source_context.get("module") == "compositor"
            and len(finding.source_context.get("references", ())) == 2,
            "The finding retains scene and compositor origins without duplicating the warning.",
        )

    dirty_after = bool(getattr(bpy.data, "is_dirty", False))
    report["final_dirty"] = dirty_after
    check(
        "diagnostic_does_not_change_blend_dirty_state",
        dirty_before == dirty_after,
        "The test uses plain Python fixtures and must not change Blender datablocks.",
    )
    report["read_only_observation"] = (
        "inconclusive_baseline_dirty" if dirty_before else
        ("unchanged_clean_baseline" if not dirty_after else "dirty_after_test")
    )


try:
    main()
except Exception as exc:
    report["errors"].append(f"{type(exc).__name__}: {exc}")
    report["traceback"] = traceback.format_exc()

report["failed_cases"] = [
    name for name, result in report["cases"].items()
    if not result["pass"]
]
if report["failed_cases"] or report["errors"]:
    report["result"] = "FAIL"
elif report.get("baseline_dirty"):
    report["result"] = "INCONCLUSIVE"
else:
    report["result"] = "PASS"
print("RDC 1.0.4 P1-2 IMAGE INVENTORY SMOKE TEST")
print(json.dumps(report, indent=2, ensure_ascii=False))
