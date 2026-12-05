# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Narrow read-only accessors for Blender data."""

from __future__ import annotations
import bpy  # type: ignore
from typing import Optional, Tuple, Any, cast
from ..core.read_only import ResourceId, ResourceKind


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
        # Разбиваем длинную строку на две
        group = getattr(self._scene, "compositing_node_group", None)
        if group is not None:
            return True
        return bool(getattr(self._scene, "use_nodes", False))

    def composite_node_present(self) -> bool:
        from .compatibility import get_compositor_tree
        tree = get_compositor_tree(self._scene)
        if not tree:
            return False

        return any(
            node.bl_idname == "CompositorNodeComposite"
            for node in tree.nodes
        )

    def composite_node_muted(self) -> bool:
        # TODO: Implement when compositor check requires it
        return False

    def used_images(self) -> Tuple[ResourceId, ...]:
        images = []
        for img in bpy.data.images:
            if getattr(img, "source", "") != "FILE":
                continue
            if getattr(img, "packed_file", None) is not None:
                continue

            images.append(
                ResourceId(
                    kind=ResourceKind.IMAGE,
                    name=img.name,
                    file_path=img.filepath
                )
            )
        return tuple(images)

    def libraries(self) -> Tuple[ResourceId, ...]: return ()
    def movie_clips(self) -> Tuple[ResourceId, ...]: return ()
    def sounds(self) -> Tuple[ResourceId, ...]: return ()
    def fonts(self) -> Tuple[ResourceId, ...]: return ()
    def volumes(self) -> Tuple[ResourceId, ...]: return ()
    def caches(self) -> Tuple[ResourceId, ...]: return ()
