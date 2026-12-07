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
        # cast(Any, ...) обходит строгую проверку Pylance для bpy_prop_array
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

    def used_images(self) -> Tuple[ResourceId, ...]:
        """Return unique file-backed images referenced by supported contexts.

        The inventory is limited to the active scene's direct dependencies:
        object material node trees, its world node tree, and its compositor
        tree when compositing is enabled. It does not scan ``bpy.data.images``
        wholesale, so orphaned images and images used only by other scenes do
        not create false missing-file findings.
        """
        if self._scene is None:
            return ()

        # Keep one Image datablock per identity and aggregate every supported
        # reference so a shared image produces one dependency record.
        collected = {}

        def add_tree_images(
            node_tree,
            *,
            module: str,
            owner_type: str,
            owner_name: str,
            object_name: Optional[str] = None,
        ) -> None:
            for node, image in self._iter_direct_image_nodes(node_tree):
                if not self._is_supported_external_file_image(image):
                    continue
                identity = self._image_identity(image)
                entry = collected.get(identity)
                if entry is None:
                    entry = {"image": image, "references": []}
                    collected[identity] = entry
                reference = ResourceReference(
                    module=module,
                    owner_type=owner_type,
                    owner_name=owner_name,
                    node_name=getattr(node, "name", None),
                    object_name=object_name,
                )
                if reference not in entry["references"]:
                    entry["references"].append(reference)

        # Scene objects -> assigned material slots -> direct material nodes.
        for obj in getattr(self._scene, "objects", ()):
            # Objects explicitly disabled for rendering are not dependencies
            # of the active scene's current render configuration.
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
                add_tree_images(
                    node_tree,
                    module="scene",
                    owner_type="material",
                    owner_name=getattr(material, "name", "<unnamed material>"),
                    object_name=object_name,
                )

        # Active scene World nodes are a supported direct dependency context.
        world = getattr(self._scene, "world", None)
        if world is not None and getattr(world, "use_nodes", False):
            add_tree_images(
                getattr(world, "node_tree", None),
                module="scene",
                owner_type="world",
                owner_name=getattr(world, "name", "<unnamed world>"),
            )

        # Compositor image nodes are owned by External Dependencies, with
        # explicit COMPOSITOR provenance. Ignore a disabled compositor tree.
        if self.compositor_enabled():
            from .compatibility import get_compositor_tree
            tree = get_compositor_tree(self._scene)
            add_tree_images(
                tree,
                module="compositor",
                owner_type="compositor_node_tree",
                owner_name=getattr(tree, "name", "<compositor tree>"),
            )

        resources = []
        for entry in collected.values():
            image = entry["image"]
            resources.append(
                ResourceId(
                    kind=ResourceKind.IMAGE,
                    name=getattr(image, "name", "<unnamed image>"),
                    file_path=getattr(image, "filepath", ""),
                    references=tuple(entry["references"]),
                )
            )
        return tuple(resources)

    def libraries(self) -> Tuple[ResourceId, ...]: return ()
    def movie_clips(self) -> Tuple[ResourceId, ...]: return ()
    def sounds(self) -> Tuple[ResourceId, ...]: return ()
    def fonts(self) -> Tuple[ResourceId, ...]: return ()
    def volumes(self) -> Tuple[ResourceId, ...]: return ()
    def caches(self) -> Tuple[ResourceId, ...]: return ()
