# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Narrow read-only accessors for Blender data."""

from __future__ import annotations
import bpy  # type: ignore
from typing import Optional, Tuple, Any, cast
from ..core.read_only import ResourceId, ResourceKind, ResourceReference


class BlenderInspector:
    def __init__(self, scene) -> None:
        self._scene = scene

    @classmethod
    def from_context(cls):
        return cls(bpy.context.scene)

    def blender_version(self) -> str:
        return bpy.app.version_string

    def active_scene_name(self) -> Optional[str]:
        return self._scene.name if self._scene else None

    def project_filepath(self) -> str:
        return bpy.data.filepath

    def project_is_dirty(self) -> bool:
        return bool(getattr(bpy.data, "is_dirty", False))

    def file_version(self) -> str:
        """Return the version of Blender that saved the file."""
        # Cast the RNA array to Any for static type-checker compatibility.
        v = tuple(cast(Any, bpy.data.version))
        return f"{v[0]}.{v[1]}.{v[2]}"

    def packed_images_count(self) -> int:
        """Return the number of packed images."""
        count = 0
        for img in bpy.data.images:
            if getattr(img, "packed_file", None) is not None:
                count += 1
        return count

    def render_engine(self) -> str:
        return self._scene.render.engine

    def output_path(self) -> str:
        return self._scene.render.filepath

    def resolution(self) -> Tuple[int, int, int]:
        r = self._scene.render
        return (r.resolution_x, r.resolution_y, r.resolution_percentage)

    def frame_range(self) -> Tuple[int, int, int]:
        s = self._scene
        return (s.frame_start, s.frame_end, s.frame_step)

    def active_camera_name(self) -> Optional[str]:
        if not self._scene or not self._scene.camera:
            return None
        return self._scene.camera.name

    def camera_is_hidden(self, name: str) -> bool:
        if not self._scene or not self._scene.camera:
            return False
        return getattr(self._scene.camera, "hide_render", False)

    def view_layers(self) -> Tuple[str, ...]:
        return tuple(vl.name for vl in self._scene.view_layers)

    def compositor_enabled(self) -> bool:
        from .compatibility import compositor_is_enabled
        return compositor_is_enabled(self._scene)

    def compositor_tree_name(self) -> Optional[str]:
        """Return the assigned compositor tree name when one is available."""
        from .compatibility import get_compositor_tree
        tree = get_compositor_tree(self._scene)
        return getattr(tree, "name", None) if tree is not None else None

    def composite_node_present(self) -> bool:
        from .compatibility import (
            get_compositor_tree,
            has_compositor_output,
        )
        tree = get_compositor_tree(self._scene)
        return has_compositor_output(tree)

    def composite_node_muted(self) -> bool:
        # TODO: Implement when compositor check requires it
        return False

    @staticmethod
    def _image_identity(image) -> int:
        """Return a stable identity for one Blender Image datablock."""
        pointer = getattr(image, "as_pointer", None)
        if callable(pointer):
            try:
                value = pointer()
                if value:
                    return int(value)
            except (ReferenceError, RuntimeError, TypeError, ValueError):
                pass
        return id(image)

    @staticmethod
    def _iter_direct_image_nodes(node_tree):
        """Yield direct image references without traversing nested node groups.

        Nested groups, Geometry Nodes and linked-asset traversal are deliberately
        excluded from this bounded MVP inventory. Those require the deferred
        complex dependency graph work described by RDC-EXT-012.
        """
        if node_tree is None:
            return
        for node in getattr(node_tree, "nodes", ()):
            image = getattr(node, "image", None)
            if image is not None:
                yield node, image

    @staticmethod
    def _is_supported_external_file_image(image) -> bool:
        """P1-2 scope: ordinary external FILE images only.

        Packed resources are reported by the packed-resource check. Sequence,
        movie and tiled images are handled by the later EXT-010/EXT-011 scope.
        """
        if getattr(image, "source", "") != "FILE":
            return False
        if not getattr(image, "filepath", ""):
            return False
        if getattr(image, "packed_file", None) is not None:
            return False
        return True

    def _iter_scene_image_references(self):
        """Yield direct image references from the supported active-scene scope.

        This deliberately does not traverse nested node groups, Geometry
        Nodes, linked assets, or the global bpy.data.images collection.
        """
        if self._scene is None:
            return

        def iter_tree(node_tree, *, module, owner_type, owner_name,
                      object_name=None):
            for node, image in self._iter_direct_image_nodes(node_tree):
                reference = ResourceReference(
                    module=module,
                    owner_type=owner_type,
                    owner_name=owner_name,
                    node_name=getattr(node, "name", None),
                    object_name=object_name,
                )
                yield node, image, reference

        for obj in getattr(self._scene, "objects", ()):
            if bool(getattr(obj, "hide_render", False)):
                continue
            object_name = getattr(obj, "name", "<unnamed object>")
            for slot in getattr(obj, "material_slots", ()):
                material = getattr(slot, "material", None)
                if material is None or not getattr(material, "use_nodes", False):
                    continue
                node_tree = getattr(material, "node_tree", None)
                if node_tree is None:
                    continue
                yield from iter_tree(
                    node_tree,
                    module="scene",
                    owner_type="material",
                    owner_name=getattr(material, "name", "<unnamed material>"),
                    object_name=object_name,
                )

        world = getattr(self._scene, "world", None)
        if world is not None and getattr(world, "use_nodes", False):
            yield from iter_tree(
                getattr(world, "node_tree", None),
                module="scene",
                owner_type="world",
                owner_name=getattr(world, "name", "<unnamed world>"),
            )

        if self.compositor_enabled():
            from .compatibility import get_compositor_tree
            tree = get_compositor_tree(self._scene)
            yield from iter_tree(
                tree,
                module="compositor",
                owner_type="compositor_node_tree",
                owner_name=getattr(tree, "name", "<compositor tree>"),
            )

    @staticmethod
    def _sequence_frame_path(image, node) -> Optional[str]:
        """Return the concrete path for the ImageUser's current sequence frame.

        Blender's public Image.filepath_from_user API resolves the currently
        configured ImageUser frame without changing the datablock. If this API
        is unavailable or the reference cannot be resolved, return None so
        the owning check can report UNVERIFIABLE rather than guessing.
        """
        resolver = getattr(image, "filepath_from_user", None)
        if not callable(resolver):
            return None
        image_user = getattr(node, "image_user", None)
        try:
            value = resolver(image_user=image_user)
        except (ReferenceError, RuntimeError, TypeError, ValueError):
            return None
        return value if isinstance(value, str) and value else None

    def used_images(self) -> Tuple[ResourceId, ...]:
        """Return unique ordinary external FILE images in the active scene."""
        collected = {}
        for _node, image, reference in self._iter_scene_image_references() or ():
            if not self._is_supported_external_file_image(image):
                continue
            identity = self._image_identity(image)
            entry = collected.setdefault(
                identity, {"image": image, "references": []}
            )
            if reference not in entry["references"]:
                entry["references"].append(reference)

        return tuple(
            ResourceId(
                kind=ResourceKind.IMAGE,
                name=getattr(entry["image"], "name", "<unnamed image>"),
                file_path=getattr(entry["image"], "filepath", "") or None,
                references=tuple(entry["references"]),
            )
            for entry in collected.values()
        )

    @staticmethod
    def _udim_tile_path(template: str, tile_number: int) -> Optional[str]:
        """Expand Blender's documented UDIM and UVTILE filename tokens."""
        if tile_number < 1001:
            return None
        if "<UDIM>" in template:
            return template.replace("<UDIM>", f"{tile_number:04d}")
        if "<UVTILE>" in template:
            offset = tile_number - 1001
            u = (offset % 10) + 1
            v = (offset // 10) + 1
            return template.replace("<UVTILE>", f"u{u}_v{v}")
        return None

    @staticmethod
    def _packed_udim_tile_numbers(image):
        """Return (packed tile numbers, mapping incomplete) for a TILED image.

        Blender exposes packed UDIM entries through Image.packed_files, where
        each ImagePackedFile identifies its tile_number and PackedFile. If a
        packed file exists but its tile association cannot be read, callers
        must not assume that the corresponding on-disk tile is external.
        """
        packed_entries = getattr(image, "packed_files", None)
        if packed_entries is None:
            return set(), getattr(image, "packed_file", None) is not None

        packed_entries = tuple(packed_entries)
        packed_numbers = set()
        incomplete = False
        for packed_entry in packed_entries:
            if getattr(packed_entry, "packed_file", None) is None:
                continue
            try:
                tile_number = int(getattr(packed_entry, "tile_number"))
            except (TypeError, ValueError, AttributeError):
                incomplete = True
                continue
            packed_numbers.add(tile_number)

        if not packed_entries and getattr(image, "packed_file", None) is not None:
            incomplete = True
        return packed_numbers, incomplete

    def tiled_images(self) -> Tuple[ResourceId, ...]:
        """Return external, non-generated UDIM tile paths in active-scene scope.

        Tiles are owned by RDC-EXT-001 (missing image files). Generated tiles
        are not external dependencies. If a supported token is absent, the
        tile is retained with an unresolved path so the check can report
        UNVERIFIABLE rather than checking the unexpanded template as a file.
        """
        collected = {}
        for _node, image, reference in self._iter_scene_image_references() or ():
            if getattr(image, "source", "") != "TILED":
                continue
            packed_tile_numbers, packed_mapping_incomplete = (
                self._packed_udim_tile_numbers(image)
            )

            tiles = tuple(getattr(image, "tiles", ()) or ())
            if not tiles:
                key = (self._image_identity(image), None)
                entry = collected.setdefault(
                    key,
                    {
                        "image": image,
                        "tile_number": None,
                        "path": None,
                        "references": [],
                        "detail": "UDIM tile metadata unavailable",
                    },
                )
                tile_reference = ResourceReference(
                    module=reference.module,
                    owner_type=reference.owner_type,
                    owner_name=reference.owner_name,
                    node_name=reference.node_name,
                    object_name=reference.object_name,
                    resource_detail="UDIM tile metadata unavailable",
                )
                if tile_reference not in entry["references"]:
                    entry["references"].append(tile_reference)
                continue

            template = getattr(image, "filepath", "") or ""
            for tile in tiles:
                if bool(getattr(tile, "is_generated_tile", False)):
                    continue
                try:
                    tile_number = int(getattr(tile, "number"))
                except (TypeError, ValueError, AttributeError):
                    tile_number = None

                # A tile explicitly packed inside the .blend is not an
                # external file dependency and must not be checked on disk.
                if tile_number is not None and tile_number in packed_tile_numbers:
                    continue

                if packed_mapping_incomplete:
                    tile_path = None
                    detail = (
                        "Packed tile association unavailable "
                        f"for UDIM tile {tile_number}"
                        if tile_number is not None
                        else "Packed tile association unavailable; tile number unknown"
                    )
                else:
                    tile_path = (
                        self._udim_tile_path(template, tile_number)
                        if tile_number is not None else None
                    )
                    detail = (
                        f"UDIM tile {tile_number}"
                        if tile_number is not None
                        else "UDIM tile number unavailable"
                    )

                key = (self._image_identity(image), tile_number)
                entry = collected.setdefault(
                    key,
                    {
                        "image": image,
                        "tile_number": tile_number,
                        "path": tile_path,
                        "references": [],
                        "detail": detail if tile_path else f"{detail}; path cannot be safely determined",
                    },
                )
                tile_reference = ResourceReference(
                    module=reference.module,
                    owner_type=reference.owner_type,
                    owner_name=reference.owner_name,
                    node_name=reference.node_name,
                    object_name=reference.object_name,
                    resource_detail=detail,
                )
                if tile_reference not in entry["references"]:
                    entry["references"].append(tile_reference)

        resources = []
        for entry in collected.values():
            image_name = getattr(entry["image"], "name", "<unnamed image>")
            tile_number = entry["tile_number"]
            resource_name = (
                f"{image_name} [tile {tile_number}]"
                if tile_number is not None else image_name
            )
            resources.append(
                ResourceId(
                    kind=ResourceKind.IMAGE_TILE,
                    name=resource_name,
                    file_path=entry["path"],
                    references=tuple(entry["references"]),
                )
            )
        return tuple(resources)

    def image_sequences(self) -> Tuple[ResourceId, ...]:
        """Return active-scene image-sequence datablocks and current frame paths."""
        collected = {}
        for node, image, reference in self._iter_scene_image_references() or ():
            if getattr(image, "source", "") != "SEQUENCE":
                continue
            if getattr(image, "packed_file", None) is not None:
                continue
            frame_path = self._sequence_frame_path(image, node)
            identity = (self._image_identity(image), frame_path)
            entry = collected.setdefault(
                identity, {"image": image, "path": frame_path, "references": []}
            )
            if reference not in entry["references"]:
                entry["references"].append(reference)

        return tuple(
            ResourceId(
                kind=ResourceKind.IMAGE_SEQUENCE,
                name=getattr(entry["image"], "name", "<unnamed sequence>"),
                file_path=entry["path"],
                references=tuple(entry["references"]),
            )
            for entry in collected.values()
        )

    @staticmethod
    def _movie_clip_identity(clip) -> int:
        return BlenderInspector._image_identity(clip)

    def movie_clips(self) -> Tuple[ResourceId, ...]:
        """Return MovieClip datablocks referenced by supported active-scene contexts.

        Supported owners: Scene.active_clip, direct compositor nodes exposing
        a ``clip`` property, and active-scene object constraints exposing a
        ``clip`` property. Video Sequencer strips remain deferred (proposed
        RDC-EXT-014, 1.x) and are deliberately not traversed here.
        """
        if self._scene is None:
            return ()

        collected = {}

        def add_clip(clip, *, module, owner_type, owner_name,
                     node_name=None, object_name=None, resource_detail=None):
            if clip is None:
                return
            identity = self._movie_clip_identity(clip)
            entry = collected.setdefault(
                identity, {"clip": clip, "references": []}
            )
            if (
                resource_detail is None
                and getattr(clip, "source", None) == "SEQUENCE"
            ):
                resource_detail = (
                    "MovieClip source=SEQUENCE; frame-specific path resolution "
                    "is not supported by RDC-EXT-005"
                )
            reference = ResourceReference(
                module=module,
                owner_type=owner_type,
                owner_name=owner_name,
                node_name=node_name,
                object_name=object_name,
                resource_detail=resource_detail,
            )
            if reference not in entry["references"]:
                entry["references"].append(reference)

        active_clip = getattr(self._scene, "active_clip", None)
        add_clip(
            active_clip,
            module="scene",
            owner_type="scene_active_clip",
            owner_name=getattr(active_clip, "name", "Active Movie Clip"),
        )

        # Image datablocks can also use a movie file as their source. They are
        # distinct from MovieClip IDs but represent the same external movie
        # availability risk, so include direct active-scene node references.
        for node, image, reference in self._iter_scene_image_references() or ():
            if getattr(image, "source", "") != "MOVIE":
                continue
            if getattr(image, "packed_file", None) is not None:
                continue
            add_clip(
                image,
                module=reference.module,
                owner_type="movie_image_node",
                owner_name=reference.owner_name,
                node_name=reference.node_name,
                object_name=reference.object_name,
                resource_detail="Image datablock source=MOVIE",
            )

        if self.compositor_enabled():
            from .compatibility import get_compositor_tree
            tree = get_compositor_tree(self._scene)
            for node in getattr(tree, "nodes", ()) if tree is not None else ():
                if bool(getattr(node, "mute", False)):
                    continue
                clip = getattr(node, "clip", None)
                add_clip(
                    clip,
                    module="compositor",
                    owner_type="compositor_node",
                    owner_name=getattr(tree, "name", "Compositor"),
                    node_name=getattr(node, "name", None),
                )

        for obj in getattr(self._scene, "objects", ()):
            if bool(getattr(obj, "hide_render", False)):
                continue
            object_name = getattr(obj, "name", "<unnamed object>")
            for constraint in getattr(obj, "constraints", ()):
                clip = getattr(constraint, "clip", None)
                add_clip(
                    clip,
                    module="scene",
                    owner_type="object_constraint",
                    owner_name=getattr(constraint, "name", "<unnamed constraint>"),
                    object_name=object_name,
                )

        return tuple(
            ResourceId(
                kind=ResourceKind.MOVIE,
                name=getattr(entry["clip"], "name", "<unnamed movie clip>"),
                file_path=(
                    None
                    if getattr(entry["clip"], "source", None) == "SEQUENCE"
                    else (getattr(entry["clip"], "filepath", "") or None)
                ),
                references=tuple(entry["references"]),
            )
            for entry in collected.values()
        )

    def libraries(self) -> Tuple[ResourceId, ...]: return ()
    def sounds(self) -> Tuple[ResourceId, ...]: return ()
    def fonts(self) -> Tuple[ResourceId, ...]: return ()
    def volumes(self) -> Tuple[ResourceId, ...]: return ()
    def caches(self) -> Tuple[ResourceId, ...]: return ()
