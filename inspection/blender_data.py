# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Narrow read-only accessors for Blender data."""

from __future__ import annotations

import math
import os
import platform as platform_module
import re

import bpy  # type: ignore
from typing import Optional, Tuple, Any, cast, Mapping
from ..core.read_only import ResourceId, ResourceKind, ResourceReference


def _is_finite_number(value) -> bool:
    """Validate Blender numeric settings without propagating float overflow."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


class BlenderInspector:
    def __init__(self, scene, view_layer=None) -> None:
        self._scene = scene
        if view_layer is None:
            context = self._safe_runtime_attr(bpy, "context")
            if self._safe_runtime_attr(context, "scene") is scene:
                view_layer = self._safe_runtime_attr(context, "view_layer")
        self._view_layer = view_layer

    @classmethod
    def from_context(cls):
        return cls(bpy.context.scene, getattr(bpy.context, "view_layer", None))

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

    def packed_resources_count(self) -> Optional[int]:
        """Count supported packed resource datablocks without modifying them.

        A tiled image counts once when one or more tiles are packed. The
        inventory is bounded to Images, Sounds, Fonts, Volumes and Libraries.
        None means at least one required collection could not be inspected.
        """
        data = getattr(bpy, "data", None)
        if data is None:
            return None
        collection_names = ("images", "sounds", "fonts", "volumes", "libraries")
        count = 0
        for collection_name in collection_names:
            collection = getattr(data, collection_name, None)
            if collection is None:
                return None
            try:
                values = tuple(collection)
                for item in values:
                    packed = getattr(item, "packed_file", None) is not None
                    if not packed and collection_name == "images":
                        packed_files = getattr(item, "packed_files", ())
                        packed = any(
                            getattr(entry, "packed_file", None) is not None
                            for entry in tuple(packed_files)
                        )
                    if packed:
                        count += 1
            except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
                return None
        return count

    def packed_images_count(self) -> int:
        """Backward-compatible alias retained for earlier adapters."""
        value = self.packed_resources_count()
        return value if value is not None else 0

    def render_engine(self) -> Optional[str]:
        if self._scene is None:
            return None
        try:
            value = self._scene.render.engine
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None
        return value if isinstance(value, str) and value else None

    def available_render_engines(self) -> Optional[Tuple[str, ...]]:
        """Return the locally registered engine IDs, or None if unobservable.

        Do not fall back to RenderSettings.engine RNA enum items: on Blender
        5.2 that enum can expose only the built-in EEVEE identifier even when
        Cycles or third-party render engines are registered. The enum therefore
        describes a property default/selection surface, not the live registry.
        """
        app = getattr(bpy, "app", None)
        if app is None:
            return None
        try:
            engines = getattr(app, "render_engines", None)
            if engines is None or isinstance(engines, (str, bytes)):
                return None
            values = tuple(engines)
            if not values or any(
                not isinstance(item, str) or not item.strip()
                for item in values
            ):
                return None
        except (AttributeError, TypeError, RuntimeError, ReferenceError, ValueError):
            return None
        normalized = tuple(sorted(set(values)))
        return normalized or None

    @staticmethod
    def _decode_runtime_string(value):
        if isinstance(value, bytes):
            try:
                return value.decode("utf-8", errors="replace")
            except Exception:
                return None
        return value if isinstance(value, str) else None

    @staticmethod
    def _safe_runtime_attr(owner, name):
        """Read an optional Blender API attribute without leaking RNA errors."""
        if owner is None:
            return None
        try:
            return getattr(owner, name, None)
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
            return None

    @staticmethod
    def _enum_identifiers(owner, property_name):
        """Return publicly exposed RNA enum identifiers, or None if unavailable."""
        try:
            rna = getattr(owner, "bl_rna", None)
            properties = getattr(rna, "properties", None)
            prop = properties.get(property_name) if properties is not None else None
            if prop is None:
                return None
            enum_items = getattr(prop, "enum_items", None)
            if enum_items is None:
                enum_items = getattr(prop, "enum_items_static", None)
            if enum_items is None:
                return None
            identifiers = tuple(
                identifier
                for identifier in (getattr(item, "identifier", None) for item in enum_items)
                if isinstance(identifier, str) and identifier
            )
            return identifiers or None
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
            return None

    def ocio_configuration_context(self) -> Optional[Mapping[str, Any]]:
        """Inspect documented OCIO override variables and locally exposed build info.

        Environment variables are reported as override candidates only. They do
        not prove that Blender loaded the referenced configuration. Newer
        public Blender APIs may expose the loaded source/path; older versions
        remain explicitly unobservable rather than guessed.
        """
        configured = []
        try:
            for variable in ("BLENDER_OCIO", "OCIO"):
                value = os.environ.get(variable)
                if isinstance(value, str) and value.strip():
                    configured.append((variable, value.strip()))
        except (OSError, RuntimeError, TypeError, ValueError):
            return None

        selected = configured[0] if configured else (None, None)
        app = self._safe_runtime_attr(bpy, "app")
        ocio = self._safe_runtime_attr(app, "ocio")
        supported = self._safe_runtime_attr(ocio, "supported")
        version = self._decode_runtime_string(
            self._safe_runtime_attr(ocio, "version_string")
        )
        if not isinstance(supported, bool):
            supported = None

        data = self._safe_runtime_attr(bpy, "data")
        loaded_colorspace = self._safe_runtime_attr(data, "colorspace")
        loaded_source = self._decode_runtime_string(
            self._safe_runtime_attr(loaded_colorspace, "ocio_config_source")
        )
        loaded_path = self._decode_runtime_string(
            self._safe_runtime_attr(loaded_colorspace, "ocio_config_path")
        )
        loaded_failed = self._safe_runtime_attr(
            loaded_colorspace, "is_failed_opencolorio_config"
        )
        loaded_missing = self._safe_runtime_attr(
            loaded_colorspace, "is_missing_opencolorio_config"
        )
        if not isinstance(loaded_failed, bool):
            loaded_failed = None
        if not isinstance(loaded_missing, bool):
            loaded_missing = None

        return {
            "override_variable": selected[0],
            "override_path": selected[1],
            "configured_variables": tuple(name for name, _ in configured),
            "ocio_library_supported": supported,
            "ocio_library_version": version,
            "loaded_config_source": loaded_source,
            "loaded_config_path": loaded_path,
            "loaded_config_failed": loaded_failed,
            "loaded_config_missing_identifiers": loaded_missing,
            "active_configuration_source_exposed": bool(loaded_source),
        }

    def platform_context(self) -> Optional[Mapping[str, Any]]:
        """Report local OS/build context without inferring target compatibility."""
        try:
            app = self._safe_runtime_attr(bpy, "app")
            build_platform = self._decode_runtime_string(
                self._safe_runtime_attr(app, "build_platform")
            )
            operating_system = platform_module.system()
            os_release = platform_module.release()
            architecture = platform_module.machine()

            def non_empty_string(value):
                return value.strip() if isinstance(value, str) and value.strip() else None

            return {
                "operating_system": non_empty_string(operating_system),
                "os_release": non_empty_string(os_release),
                "machine_architecture": non_empty_string(architecture),
                "blender_build_platform": non_empty_string(build_platform),
                "target_platform_availability": "not_assessed",
            }
        except (OSError, RuntimeError, TypeError, ValueError):
            return None

    def color_management_settings_context(self) -> Optional[Mapping[str, Any]]:
        """Read configured display/view settings and locally exposed enum membership."""
        if self._scene is None:
            return None
        try:
            display_settings = getattr(self._scene, "display_settings", None)
            view_settings = getattr(self._scene, "view_settings", None)
            if display_settings is None or view_settings is None:
                return None

            display_device = getattr(display_settings, "display_device", None)
            view_transform = getattr(view_settings, "view_transform", None)
            look = getattr(view_settings, "look", None)
            exposure = getattr(view_settings, "exposure", None)
            gamma = getattr(view_settings, "gamma", None)
            use_curve_mapping = getattr(view_settings, "use_curve_mapping", None)

            def recognized(owner, prop_name, value):
                identifiers = self._enum_identifiers(owner, prop_name)
                if identifiers is None or not isinstance(value, str):
                    return None, None
                return value in identifiers, len(identifiers)

            display_recognized, display_enum_count = recognized(
                display_settings, "display_device", display_device
            )
            view_recognized, view_enum_count = recognized(
                view_settings, "view_transform", view_transform
            )
            look_recognized, look_enum_count = recognized(
                view_settings, "look", look
            )

            if not _is_finite_number(exposure):
                exposure = None
            if not _is_finite_number(gamma):
                gamma = None
            if not isinstance(use_curve_mapping, bool):
                use_curve_mapping = None

            return {
                "display_device": display_device if isinstance(display_device, str) else None,
                "display_device_recognized": display_recognized,
                "display_device_enum_count": display_enum_count,
                "view_transform": view_transform if isinstance(view_transform, str) else None,
                "view_transform_recognized": view_recognized,
                "view_transform_enum_count": view_enum_count,
                "look": look if isinstance(look, str) else None,
                "look_recognized": look_recognized,
                "look_enum_count": look_enum_count,
                "exposure": float(exposure) if exposure is not None else None,
                "gamma": float(gamma) if gamma is not None else None,
                "use_curve_mapping": use_curve_mapping,
                "target_color_management_availability": "not_assessed",
            }
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
            return None

    def output_format_settings(self):
        """Read output-format settings and exposed RNA metadata without mutation."""
        render = getattr(self._scene, "render", None)
        settings = getattr(render, "image_settings", None)
        if settings is None:
            return None

        values = {}
        image_names = (
            "media_type", "file_format", "color_mode", "color_depth",
            "compression", "quality", "exr_codec", "color_management",
            "use_cineon_log", "cineon_black", "cineon_white",
            "cineon_gamma", "views_format", "has_linear_colorspace",
        )
        for name in image_names:
            try:
                value = getattr(settings, name)
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                continue
            if isinstance(value, (str, int, float, bool)) or value is None:
                values[name] = value

            # Runtime enum identifiers are authoritative for the current Blender build.
            try:
                prop = settings.bl_rna.properties.get(name)
                if prop is not None and prop.type == "ENUM":
                    values[name + "_enum_items"] = tuple(
                        item.identifier for item in prop.enum_items
                    )
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                pass

        # FFmpeg settings live on RenderSettings, not ImageFormatSettings.
        try:
            ffmpeg = getattr(render, "ffmpeg", None)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            ffmpeg = None
        if ffmpeg is not None:
            ffmpeg_names = (
                "format", "codec", "audio_codec", "video_bitrate",
                "minrate", "maxrate", "muxrate", "gopsize",
                "max_b_frames", "use_max_b_frames", "buffersize",
                "packetsize", "constant_rate_factor",
                "custom_constant_rate_factor", "ffmpeg_preset",
                "ffmpeg_prores_profile", "use_autosplit",
                "use_lossless_output", "audio_bitrate", "audio_volume",
                "audio_mixrate", "audio_channels",
            )
            for name in ffmpeg_names:
                try:
                    value = getattr(ffmpeg, name)
                except (AttributeError, ReferenceError, RuntimeError, TypeError):
                    continue
                key = "ffmpeg_" + name
                if isinstance(value, (str, int, float, bool)) or value is None:
                    values[key] = value
                try:
                    prop = ffmpeg.bl_rna.properties.get(name)
                    if prop is not None and prop.type == "ENUM":
                        values[key + "_enum_items"] = tuple(
                            item.identifier for item in prop.enum_items
                        )
                except (AttributeError, ReferenceError, RuntimeError, TypeError):
                    pass

        return values or None

    def output_path(self) -> str:
        return self._scene.render.filepath

    def resolution(self) -> Optional[Tuple[int, int, int]]:
        if self._scene is None:
            return None
        try:
            r = self._scene.render
            return (r.resolution_x, r.resolution_y, r.resolution_percentage)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def scene_frame_bounds(self) -> Optional[Tuple[int, int]]:
        """Return only frame_start/frame_end; OUT-007 owns frame_step."""
        if self._scene is None:
            return None
        try:
            return (self._scene.frame_start, self._scene.frame_end)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def output_sequence_settings(self):
        """Read frame-step and frame-rate settings without changing the scene."""
        if self._scene is None:
            return None
        render = getattr(self._scene, "render", None)
        if render is None:
            return None
        try:
            return {
                "frame_step": getattr(self._scene, "frame_step"),
                "fps": getattr(render, "fps"),
                "fps_base": getattr(render, "fps_base"),
                "is_movie_format": getattr(render, "is_movie_format", None),
            }
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def output_extension_settings(self):
        """Read Blender's resolved extension and extension-appending toggle."""
        if self._scene is None:
            return None
        render = getattr(self._scene, "render", None)
        if render is None:
            return None
        try:
            image_settings = getattr(render, "image_settings", None)
            return {
                "file_extension": getattr(render, "file_extension", None),
                "use_file_extension": getattr(render, "use_file_extension", None),
                "file_format": getattr(image_settings, "file_format", None),
            }
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def frame_range(self) -> Tuple[int, int, int]:
        s = self._scene
        return (s.frame_start, s.frame_end, s.frame_step)

    def active_camera_name(self) -> Optional[str]:
        if not self._scene or not self._scene.camera:
            return None
        return self._scene.camera.name

    def camera_object_type(self) -> Optional[str]:
        """Return the assigned camera object's Blender object type, if readable."""
        camera = getattr(self._scene, "camera", None) if self._scene else None
        if camera is None:
            return None
        try:
            value = getattr(camera, "type", None)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None
        return value if isinstance(value, str) and value else None

    def camera_data_available(self) -> Optional[bool]:
        """Return whether the assigned camera has Camera data, if readable."""
        camera = getattr(self._scene, "camera", None) if self._scene else None
        if camera is None:
            return None
        try:
            return getattr(camera, "data", None) is not None
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def camera_is_hidden(self, name: str) -> Optional[bool]:
        camera = getattr(self._scene, "camera", None) if self._scene else None
        if camera is None or getattr(camera, "name", None) != name:
            return None
        try:
            value = getattr(camera, "hide_render")
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None
        return value if isinstance(value, bool) else None

    def view_layers(self) -> Tuple[str, ...]:
        return tuple(vl.name for vl in self._scene.view_layers)

    def view_layer_inventory(self) -> Optional[Tuple[str, ...]]:
        """Return available active-scene view-layer names, or None if unreadable."""
        if self._scene is None:
            return None
        try:
            layers = getattr(self._scene, "view_layers")
            return tuple(
                name for name in (getattr(layer, "name", None) for layer in layers)
                if isinstance(name, str) and name.strip()
            )
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            return None

    def render_visibility_snapshot(self, *, max_objects: int = 10000, max_collections: int = 4096, max_depth: int = 64):
        """Return a bounded, read-only visibility snapshot for the active scene/view layer.

        Effective collection visibility is evaluated over every LayerCollection path.
        An object is considered collection-included when at least one path is neither
        excluded from the active view layer nor hidden from render by an ancestor or
        its Collection datablock. Object.hide_render applies independently.
        No depsgraph evaluation or scene update is requested.
        """
        scene = self._scene
        view_layer = self._view_layer
        if scene is None or view_layer is None:
            return None
        try:
            scene_objects = tuple(scene.objects)
            layer_objects = tuple(view_layer.objects)
            if len(scene_objects) > max_objects or len(layer_objects) > max_objects:
                return None
            root = getattr(view_layer, "layer_collection", None)
            if root is None:
                return None

            def identity(value):
                try:
                    return value.as_pointer()
                except (AttributeError, ReferenceError, RuntimeError, TypeError):
                    return id(value)

            layer_ids = {identity(obj) for obj in layer_objects}
            paths = {}
            collection_count = 0
            stack = [(root, False, False, 0)]
            while stack:
                layer_collection, inherited_excluded, inherited_hidden, depth = stack.pop()
                collection_count += 1
                if collection_count > max_collections or depth > max_depth:
                    return None
                collection = getattr(layer_collection, "collection", None)
                if collection is None:
                    return None
                excluded_value = getattr(layer_collection, "exclude", None)
                hidden_value = getattr(collection, "hide_render", None)
                if not isinstance(excluded_value, bool) or not isinstance(hidden_value, bool):
                    return None
                excluded = inherited_excluded or excluded_value
                hidden = inherited_hidden or hidden_value
                try:
                    members = tuple(collection.objects)
                    children = tuple(layer_collection.children)
                except (AttributeError, ReferenceError, RuntimeError, TypeError):
                    return None
                for obj in members:
                    key = identity(obj)
                    entry = paths.setdefault(key, {"visible_path_count": 0, "path_count": 0, "excluded_path_count": 0, "hidden_collection_path_count": 0})
                    entry["path_count"] += 1
                    if excluded:
                        entry["excluded_path_count"] += 1
                    if hidden:
                        entry["hidden_collection_path_count"] += 1
                    if not excluded and not hidden:
                        entry["visible_path_count"] += 1
                for child in reversed(children):
                    stack.append((child, excluded, hidden, depth + 1))

            records = []
            for obj in scene_objects:
                name = getattr(obj, "name", None)
                if not isinstance(name, str) or not name:
                    return None
                hidden_value = getattr(obj, "hide_render", None)
                if not isinstance(hidden_value, bool):
                    return None
                key = identity(obj)
                path = paths.get(key, {"visible_path_count": 0, "path_count": 0, "excluded_path_count": 0, "hidden_collection_path_count": 0})
                in_layer = key in layer_ids
                effective = (not hidden_value) and path["visible_path_count"] > 0 and in_layer
                records.append({
                    "name": name,
                    "object_hide_render": hidden_value,
                    "in_active_view_layer": in_layer,
                    "path_count": path["path_count"],
                    "visible_path_count": path["visible_path_count"],
                    "excluded_path_count": path["excluded_path_count"],
                    "hidden_collection_path_count": path["hidden_collection_path_count"],
                    "render_visible_by_inspected_context": effective,
                })
            return {"scene_name": getattr(scene, "name", None), "view_layer_name": getattr(view_layer, "name", None), "scene_object_count": len(scene_objects), "view_layer_object_count": len(layer_objects), "collection_count": collection_count, "objects": tuple(records)}
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
            return None

    def compositor_rendering_enabled(self) -> bool:
        """Return the render compositor-stage switch, independent of tree presence."""
        from .compatibility import compositor_rendering_enabled
        return compositor_rendering_enabled(self._scene)

    def compositor_enabled(self) -> bool:
        """Return whether an assigned compositor graph is active for rendering."""
        from .compatibility import compositor_is_enabled
        return compositor_is_enabled(self._scene)

    def compositor_tree_name(self) -> Optional[str]:
        """Return the assigned compositor tree name when one is available."""
        from .compatibility import get_compositor_tree
        tree = get_compositor_tree(self._scene)
        return getattr(tree, "name", None) if tree is not None else None

    def compositor_tree_available(self) -> bool:
        from .compatibility import get_compositor_tree
        return get_compositor_tree(self._scene) is not None

    def compositor_tree_property_path(self) -> str:
        return (
            "Scene.compositing_node_group"
            if hasattr(self._scene, "compositing_node_group")
            else "Scene.node_tree"
        )

    def composite_node_present(self) -> bool:
        from .compatibility import (
            get_compositor_tree,
            has_compositor_output,
        )
        tree = get_compositor_tree(self._scene)
        return has_compositor_output(tree)

    def composite_node_muted(self) -> bool:
        # Backward-compatible aggregate accessor; detailed state is exposed below.
        from .compatibility import get_compositor_tree, compositor_graph_snapshot
        snapshot = compositor_graph_snapshot(get_compositor_tree(self._scene))
        if snapshot is None:
            return False
        values = [snapshot.nodes[index].mute for index in range(len(snapshot.nodes))
                  if snapshot.nodes[index].is_composite_output]
        return any(value is True for value in values)

    def compositor_graph_snapshot(self):
        """Return a bounded, read-only snapshot of the active compositor graph."""
        from .compatibility import get_compositor_tree, compositor_graph_snapshot
        return compositor_graph_snapshot(get_compositor_tree(self._scene))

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

    MAX_SEQUENCE_COVERAGE_FRAMES = 10000

    def image_sequence_frame_coverage(self) -> Optional[Tuple[ResourceId, ...]]:
        """Enumerate explicitly configured image-sequence frames conservatively.

        Only a single contiguous '#' token and a positive ImageUser frame
        duration are supported. Frame numbering is derived from the explicit
        ImageUser frame_offset. Other filename conventions, missing metadata,
        or an excessive duration are returned as unresolved resources so the
        owning check can report UNVERIFIABLE rather than guessing.
        """
        collected = {}
        try:
            references = tuple(self._iter_scene_image_references() or ())
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return None

        for node, image, reference in references:
            if getattr(image, "source", "") != "SEQUENCE":
                continue
            if getattr(image, "packed_file", None) is not None:
                continue

            raw_template = getattr(image, "filepath", None)
            image_user = getattr(node, "image_user", None)
            reason = None
            if not isinstance(raw_template, str) or not raw_template:
                reason = "Image sequence filepath template is unavailable."
            elif image_user is None:
                reason = "Image sequence ImageUser is unavailable."

            token_matches = list(re.finditer(r"#+", raw_template)) if not reason else []
            if reason is None and len(token_matches) != 1:
                reason = "Only one explicit contiguous '#' frame token is supported."

            duration = None
            frame_offset = None
            if reason is None:
                try:
                    duration_value = getattr(image_user, "frame_duration", 0)
                    if isinstance(duration_value, bool):
                        raise TypeError
                    duration = int(duration_value)
                    offset_value = getattr(image_user, "frame_offset", 0)
                    if isinstance(offset_value, bool):
                        raise TypeError
                    frame_offset = int(offset_value)
                except (AttributeError, TypeError, ValueError, OverflowError, ReferenceError, RuntimeError):
                    reason = "ImageUser frame duration or offset is unavailable."

            if reason is None and (duration is None or duration <= 0):
                # Image.frame_duration is read-only metadata and is an
                # acceptable fallback only when the ImageUser has no duration.
                try:
                    fallback_duration = getattr(image, "frame_duration", 0)
                    duration = int(fallback_duration) if not isinstance(fallback_duration, bool) else 0
                except (TypeError, ValueError, OverflowError, ReferenceError, RuntimeError):
                    duration = 0
                if duration <= 0:
                    reason = "Image sequence frame duration is not exposed."

            if reason is None and duration > self.MAX_SEQUENCE_COVERAGE_FRAMES:
                reason = (
                    f"Image sequence duration {duration} exceeds the supported "
                    f"coverage limit of {self.MAX_SEQUENCE_COVERAGE_FRAMES} frames."
                )

            image_name = getattr(image, "name", "<unnamed sequence>")
            if reason is not None:
                detail = f"Image sequence frame coverage unavailable: {reason}"
                key = (self._image_identity(image), None, detail)
                entry = collected.setdefault(
                    key, {"image": image, "path": None, "references": [], "name": image_name}
                )
                if reference not in entry["references"]:
                    entry["references"].append(ResourceReference(
                        module=reference.module,
                        owner_type=reference.owner_type,
                        owner_name=reference.owner_name,
                        node_name=reference.node_name,
                        object_name=reference.object_name,
                        resource_detail=detail,
                    ))
                continue

            match = token_matches[0]
            token_width = len(match.group(0))
            first_frame = 1 + frame_offset
            for frame_number in range(first_frame, first_frame + duration):
                frame_text = f"{frame_number:0{token_width}d}"
                frame_path = (
                    raw_template[:match.start()] + frame_text + raw_template[match.end():]
                )
                key = (self._image_identity(image), frame_path)
                entry = collected.setdefault(
                    key,
                    {
                        "image": image,
                        "path": frame_path,
                        "references": [],
                        "name": image_name,
                        "frame_number": frame_number,
                    },
                )
                frame_detail = f"Image sequence frame {frame_number}; configured duration={duration}."
                frame_reference = ResourceReference(
                    module=reference.module,
                    owner_type=reference.owner_type,
                    owner_name=reference.owner_name,
                    node_name=reference.node_name,
                    object_name=reference.object_name,
                    resource_detail=frame_detail,
                )
                if frame_reference not in entry["references"]:
                    entry["references"].append(frame_reference)

        return tuple(
            ResourceId(
                kind=ResourceKind.IMAGE_SEQUENCE,
                name=(
                    f"{entry['name']} [frame {entry.get('frame_number')}]"
                    if entry.get("frame_number") is not None else entry["name"]
                ),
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

    @staticmethod
    def _resource_identity(value) -> int:
        return BlenderInspector._image_identity(value)

    @staticmethod
    def _scene_candidate_linked_ids(scene):
        """Yield directly inspectable linked IDs from a bounded scene scope."""
        if scene is None:
            return
        for obj in getattr(scene, "objects", ()):
            hidden = bool(getattr(obj, "hide_render", False))
            yield obj, "scene", "linked_object", getattr(obj, "name", "Linked object"), getattr(obj, "name", None), not hidden
            data = getattr(obj, "data", None)
            if data is not None:
                yield data, "scene", "linked_object_data", getattr(data, "name", "Linked object data"), getattr(obj, "name", None), not hidden
            for slot in getattr(obj, "material_slots", ()):
                material = getattr(slot, "material", None)
                if material is not None:
                    yield material, "scene", "linked_material", getattr(material, "name", "Linked material"), getattr(obj, "name", None), not hidden

        world = getattr(scene, "world", None)
        if world is not None:
            yield world, "scene", "linked_world", getattr(world, "name", "Linked world"), None, True

        from .compatibility import get_compositor_tree, compositor_is_enabled
        tree = get_compositor_tree(scene)
        if tree is not None:
            active = bool(compositor_is_enabled(scene))
            yield tree, "compositor", "linked_compositor_tree", getattr(tree, "name", "Compositor tree"), None, active

    @staticmethod
    def _usage_detail(scene_name: str, active: bool) -> str:
        return f"usage={'active' if active else 'inactive'};scene={scene_name}"

    def _image_usage_references(self, image):
        """Find bounded direct image references across scenes without evaluating graphs.

        A failure while inspecting any scene makes the scan incomplete. Direct
        references already observed are retained, but resources without a
        conclusive active reference will classify as UNKNOWN rather than UNUSED.
        """
        try:
            data = getattr(bpy, "data", None)
            scenes = getattr(data, "scenes", None) if data is not None else None
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return (), False
        if scenes is None:
            return (), False

        active_scene_name = getattr(self._scene, "name", None)
        references = []
        scan_complete = True
        try:
            scene_values = tuple(scenes)
        except (TypeError, ReferenceError, RuntimeError, ValueError):
            return (), False

        image_identity = self._image_identity(image)
        for scene in scene_values:
            try:
                scene_name = getattr(scene, "name", "<unnamed scene>")
                is_active_scene = scene is self._scene or (
                    active_scene_name is not None and scene_name == active_scene_name
                )
                # Object materials. Hidden objects remain represented as INACTIVE.
                for obj in getattr(scene, "objects", ()):
                    object_active = is_active_scene and not bool(getattr(obj, "hide_render", False))
                    object_name = getattr(obj, "name", "Object")
                    for slot in getattr(obj, "material_slots", ()):
                        material = getattr(slot, "material", None)
                        if material is None or not getattr(material, "use_nodes", False):
                            continue
                        tree = getattr(material, "node_tree", None)
                        for node, node_image in self._iter_direct_image_nodes(tree) or ():
                            if self._image_identity(node_image) != image_identity:
                                continue
                            active = object_active and not bool(getattr(node, "mute", False))
                            references.append(ResourceReference(
                                module="scene",
                                owner_type="material",
                                owner_name=getattr(material, "name", "Material"),
                                node_name=getattr(node, "name", None),
                                object_name=object_name,
                                resource_detail=self._usage_detail(scene_name, active),
                            ))

                world = getattr(scene, "world", None)
                if world is not None and getattr(world, "use_nodes", False):
                    tree = getattr(world, "node_tree", None)
                    for node, node_image in self._iter_direct_image_nodes(tree) or ():
                        if self._image_identity(node_image) != image_identity:
                            continue
                        active = is_active_scene and not bool(getattr(node, "mute", False))
                        references.append(ResourceReference(
                            module="scene",
                            owner_type="world",
                            owner_name=getattr(world, "name", "World"),
                            node_name=getattr(node, "name", None),
                            resource_detail=self._usage_detail(scene_name, active),
                        ))

                from .compatibility import get_compositor_tree, compositor_is_enabled
                compositor_tree = get_compositor_tree(scene)
                if compositor_tree is not None:
                    compositor_active = is_active_scene and bool(compositor_is_enabled(scene))
                    for node, node_image in self._iter_direct_image_nodes(compositor_tree) or ():
                        if self._image_identity(node_image) != image_identity:
                            continue
                        active = compositor_active and not bool(getattr(node, "mute", False))
                        references.append(ResourceReference(
                            module="compositor",
                            owner_type="compositor_node_tree",
                            owner_name=getattr(compositor_tree, "name", "Compositor"),
                            node_name=getattr(node, "name", None),
                            resource_detail=self._usage_detail(scene_name, active),
                        ))
            except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
                scan_complete = False
                continue

        # No references in this bounded direct-reference scope is UNUSED only
        # when every scene was inspected successfully. Otherwise the result is
        # UNKNOWN through usage_scan_complete=False.
        return tuple(references), scan_complete

    def _library_usage_references(self, library):
        try:
            data = getattr(bpy, "data", None)
            scenes = getattr(data, "scenes", None) if data is not None else None
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return (), False
        if scenes is None:
            return (), False
        active_scene_name = getattr(self._scene, "name", None)
        references = []
        observed_ids = set()
        scan_complete = True
        try:
            scene_values = tuple(scenes)
            library_users = tuple(getattr(library, "users_id"))
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            return (), False

        for scene in scene_values:
            try:
                scene_name = getattr(scene, "name", "<unnamed scene>")
                is_active_scene = scene is self._scene or (
                    active_scene_name is not None and scene_name == active_scene_name
                )
                for datablock, module, owner_type, owner_name, object_name, context_active in self._scene_candidate_linked_ids(scene):
                    if getattr(datablock, "library", None) is not library:
                        continue
                    observed_ids.add(self._resource_identity(datablock))
                    references.append(ResourceReference(
                        module=module,
                        owner_type=owner_type,
                        owner_name=owner_name,
                        object_name=object_name,
                        resource_detail=self._usage_detail(
                            scene_name,
                            bool(is_active_scene and context_active),
                        ),
                    ))
            except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
                scan_complete = False

        try:
            users_ids = {self._resource_identity(item) for item in library_users}
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            return tuple(references), False

        # Any linked ID outside the supported direct scene inventory could be
        # used through a nested graph or another uninspected relationship.
        if users_ids - observed_ids:
            scan_complete = False
        return tuple(references), scan_complete

    def libraries(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return linked libraries, or None when the inventory cannot be read."""
        try:
            data = getattr(bpy, "data", None)
            library_collection = getattr(data, "libraries", None) if data is not None else None
            if library_collection is None:
                return None
            libraries = tuple(library_collection)
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            return None
        resources = []
        try:
            for library in libraries:
                # A packed linked library does not require its external file at
                # the delivery target. Packed state is handled by EXT-003.
                if getattr(library, "packed_file", None) is not None:
                    continue
                refs, complete = self._library_usage_references(library)
                active_refs = tuple(
                    ref for ref in refs
                    if "usage=active;" in (ref.resource_detail or "")
                )
                # A fully scanned library with no active references is outside the
                # active-scene availability scope. An incomplete scan is retained
                # as UNKNOWN so EXT-002 cannot silently pass or label it missing.
                if not active_refs and complete:
                    continue
                resources.append(ResourceId(
                    kind=ResourceKind.LIBRARY,
                    name=getattr(library, "name", "<linked library>"),
                    file_path=getattr(library, "filepath", "") or None,
                    references=active_refs if active_refs else refs,
                    usage_scan_complete=complete,
                ))
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            # A partial list could falsely imply that all relevant libraries
            # were inspected. Return None so EXT-002 reports UNVERIFIABLE.
            return None
        return tuple(resources)

    def dependency_inventory(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return bounded image/library inventory, or None if it cannot be read."""
        try:
            data = getattr(bpy, "data", None)
            image_collection = getattr(data, "images", None) if data is not None else None
            library_collection = getattr(data, "libraries", None) if data is not None else None
            if image_collection is None or library_collection is None:
                return None
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            return None

        kind_by_source = {
            "FILE": ResourceKind.IMAGE,
            "TILED": ResourceKind.IMAGE_TILE,
            "SEQUENCE": ResourceKind.IMAGE_SEQUENCE,
            "MOVIE": ResourceKind.MOVIE,
        }
        resources = []
        try:
            images = tuple(image_collection)
            libraries = tuple(library_collection)
            for image in images:
                kind = kind_by_source.get(getattr(image, "source", ""))
                if kind is None:
                    continue
                references, complete = self._image_usage_references(image)
                image_library = getattr(image, "library", None)
                resources.append(ResourceId(
                    kind=kind,
                    name=getattr(image, "name", "<unnamed image>"),
                    library=(getattr(image_library, "filepath", None) if image_library else None),
                    file_path=getattr(image, "filepath", "") or None,
                    references=references,
                    usage_scan_complete=complete,
                ))

            for library in libraries:
                if getattr(library, "packed_file", None) is not None:
                    continue
                references, complete = self._library_usage_references(library)
                resources.append(ResourceId(
                    kind=ResourceKind.LIBRARY,
                    name=getattr(library, "name", "<linked library>"),
                    file_path=getattr(library, "filepath", "") or None,
                    references=references,
                    usage_scan_complete=complete,
                ))
        except (AttributeError, TypeError, ReferenceError, RuntimeError, ValueError, OSError):
            # Fail closed: never return a partial inventory as though it were complete.
            return None
        return tuple(resources)

    @staticmethod
    def _add_resource_reference(collected, resource, reference, *, kind, path, detail=None):
        identity = BlenderInspector._resource_identity(resource)
        entry = collected.setdefault(
            identity,
            {
                "resource": resource,
                "kind": kind,
                "path": path,
                "references": [],
                "detail": detail,
            },
        )
        if entry["path"] is None and path is not None:
            entry["path"] = path
        if detail and not entry.get("detail"):
            entry["detail"] = detail
        if reference not in entry["references"]:
            entry["references"].append(reference)

    def sounds(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return external sounds referenced by visible Speakers and Sound strips.

        Blender 4.5+ exposes recursively nested sequencer strips through
        ``strips_all``; the deprecated ``sequences_all`` name is retained as a
        compatibility fallback. Muted strips and packed Sound datablocks are
        not external dependencies.
        """
        if self._scene is None:
            return ()
        try:
            collected = {}

            def add_sound(sound, *, owner_type, owner_name, object_name=None, detail=None):
                if sound is None or getattr(sound, "packed_file", None) is not None:
                    return
                filepath = getattr(sound, "filepath", None)
                if filepath is not None and not isinstance(filepath, str):
                    raise TypeError("Sound filepath is not a string")
                reference = ResourceReference(
                    module="scene",
                    owner_type=owner_type,
                    owner_name=owner_name or "<unnamed sound owner>",
                    object_name=object_name,
                    resource_detail=detail or "Sound.filepath external resource",
                )
                self._add_resource_reference(
                    collected, sound, reference,
                    kind=ResourceKind.SOUND, path=filepath or None,
                )

            objects = tuple(getattr(self._scene, "objects", ()))
            for obj in objects:
                if bool(getattr(obj, "hide_render", False)):
                    continue
                if getattr(obj, "type", None) != "SPEAKER":
                    continue
                speaker = getattr(obj, "data", None)
                if speaker is None:
                    return None
                if bool(getattr(speaker, "muted", False)):
                    continue
                sound = getattr(speaker, "sound", None)
                add_sound(
                    sound,
                    owner_type="speaker_object",
                    owner_name=getattr(obj, "name", "<unnamed speaker>"),
                    object_name=getattr(obj, "name", None),
                    detail="Speaker.sound external resource",
                )

            sequence_editor = getattr(self._scene, "sequence_editor", None)
            if sequence_editor is not None:
                strips = getattr(sequence_editor, "strips_all", None)
                if strips is None:
                    strips = getattr(sequence_editor, "sequences_all", None)
                if strips is None:
                    # A Sequence Editor exists but its strip inventory cannot be
                    # inspected. Do not silently claim its audio dependencies are absent.
                    return None
                for strip in tuple(strips):
                    if getattr(strip, "type", None) != "SOUND":
                        continue
                    if bool(getattr(strip, "mute", False)):
                        continue
                    sound = getattr(strip, "sound", None)
                    if sound is None:
                        return None
                    add_sound(
                        sound,
                        owner_type="sequencer_sound_strip",
                        owner_name=getattr(strip, "name", "<unnamed sound strip>"),
                        detail="SoundStrip.sound external resource",
                    )

            return tuple(
                ResourceId(
                    kind=entry["kind"],
                    name=getattr(entry["resource"], "name", "<unnamed sound>"),
                    file_path=entry["path"],
                    references=tuple(entry["references"]),
                )
                for entry in collected.values()
            )
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return None

    def fonts(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return externally referenced fonts on visible Text objects.

        Empty-path built-in fonts are not treated as external dependencies;
        packed fonts are handled by EXT-003.
        """
        if self._scene is None:
            return ()
        try:
            objects = tuple(getattr(self._scene, "objects", ()))
            collected = {}
            font_slots = ("font", "font_bold", "font_italic", "font_bold_italic")
            for obj in objects:
                if bool(getattr(obj, "hide_render", False)):
                    continue
                if getattr(obj, "type", None) != "FONT":
                    continue
                curve = getattr(obj, "data", None)
                if curve is None:
                    return None
                for slot_name in font_slots:
                    font = getattr(curve, slot_name, None)
                    if font is None or getattr(font, "packed_file", None) is not None:
                        continue
                    filepath = getattr(font, "filepath", None)
                    if filepath is not None and not isinstance(filepath, str):
                        return None
                    # A blank font filepath is the public API representation
                    # for an internal/built-in font; no external path is exposed.
                    if not filepath:
                        continue
                    reference = ResourceReference(
                        module="scene", owner_type="text_object_font",
                        owner_name=getattr(obj, "name", "<unnamed text object>"),
                        object_name=getattr(obj, "name", None),
                        resource_detail=f"TextCurve.{slot_name}",
                    )
                    self._add_resource_reference(
                        collected, font, reference, kind=ResourceKind.FONT,
                        path=filepath,
                    )
            return tuple(
                ResourceId(
                    kind=entry["kind"],
                    name=getattr(entry["resource"], "name", "<unnamed font>"),
                    file_path=entry["path"],
                    references=tuple(entry["references"]),
                )
                for entry in collected.values()
            )
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return None

    def caches(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return supported external cache and simulation paths in the scene.

        Supported references include CacheFile datablocks on visible modifiers
        and constraints, explicitly baked external PointCache entries on
        modifiers, Dynamic Paint surfaces, particle systems and Rigid Body
        World, plus baked Fluid Domain cache directories. Unsupported cache
        sequences are retained as unresolved resources rather than tested as a
        single file. Nested graphs and unexposed simulation caches remain out
        of scope.
        """
        if self._scene is None:
            return ()
        try:
            objects = tuple(getattr(self._scene, "objects", ()))
            collected = {}

            def add_cache(
                cache, *, owner_type, owner_name, object_name, path_kind,
                force_unresolved=False, unresolved_reason=None,
            ):
                if cache is None:
                    return
                filepath = getattr(cache, "filepath", None)
                if filepath is not None and not isinstance(filepath, str):
                    raise TypeError("Cache filepath is not a string")
                detail = f"cache_path_type={path_kind}"
                if force_unresolved:
                    detail += "; " + (unresolved_reason or "cache state is not observable")
                    filepath = None
                else:
                    is_sequence = getattr(cache, "is_sequence", False)
                    if is_sequence is True or (isinstance(filepath, str) and "#" in filepath):
                        detail += "; cache sequence is not expanded by EXT-008"
                        filepath = None
                reference = ResourceReference(
                    module="scene", owner_type=owner_type, owner_name=owner_name,
                    object_name=object_name, resource_detail=detail,
                )
                self._add_resource_reference(
                    collected, cache, reference, kind=ResourceKind.CACHE,
                    path=filepath or None, detail=detail,
                )

            def add_point_cache(point_cache, *, owner_type, owner_name, object_name):
                if point_cache is None:
                    return
                baked = getattr(point_cache, "is_baked", None)
                if baked is False:
                    return
                if baked is not True:
                    # An exposed cache owner with unreadable bake state is
                    # retained as UNVERIFIABLE instead of silently ignored.
                    if baked is False:
                        return
                    add_cache(
                        point_cache, owner_type=owner_type, owner_name=owner_name,
                        object_name=object_name, path_kind="directory",
                        force_unresolved=True,
                        unresolved_reason="cache bake state is not observable",
                    )
                    return

                use_disk_cache = getattr(point_cache, "use_disk_cache", None)
                use_external = getattr(point_cache, "use_external", None)
                if use_disk_cache is False and use_external is False:
                    # A baked cache stored in the .blend file is not an
                    # external filesystem dependency.
                    return
                if use_disk_cache is not True and use_external is not True:
                    add_cache(
                        point_cache, owner_type=owner_type, owner_name=owner_name,
                        object_name=object_name, path_kind="directory",
                        force_unresolved=True,
                        unresolved_reason="cache storage mode is not observable",
                    )
                    return
                add_cache(
                    point_cache, owner_type=owner_type, owner_name=owner_name,
                    object_name=object_name, path_kind="directory",
                )

            def add_fluid_domain_cache(domain_settings, *, modifier_name, object_name):
                cache_directory = getattr(domain_settings, "cache_directory", None)
                if cache_directory is None:
                    return
                if not isinstance(cache_directory, str):
                    raise TypeError("Fluid cache_directory is not a string")
                baked_any = getattr(domain_settings, "has_cache_baked_any", None)
                if baked_any is False:
                    return
                if baked_any is True:
                    detail = "cache_path_type=directory; fluid_cache_baked=true"
                    path = cache_directory or None
                else:
                    detail = "cache_path_type=directory; fluid_cache_bake_state_unverifiable"
                    path = None
                reference = ResourceReference(
                    module="scene", owner_type="fluid_domain_cache_directory",
                    owner_name=modifier_name, object_name=object_name,
                    resource_detail=detail,
                )
                self._add_resource_reference(
                    collected, domain_settings, reference,
                    kind=ResourceKind.CACHE, path=path, detail=detail,
                )

            for obj in objects:
                if bool(getattr(obj, "hide_render", False)):
                    continue
                object_name = getattr(obj, "name", "<unnamed object>")
                for modifier in tuple(getattr(obj, "modifiers", ())):
                    if getattr(modifier, "show_render", True) is False:
                        continue
                    modifier_name = getattr(modifier, "name", "<unnamed modifier>")
                    cache_file = getattr(modifier, "cache_file", None)
                    if cache_file is not None:
                        add_cache(
                            cache_file, owner_type="modifier_cache_file",
                            owner_name=modifier_name, object_name=object_name,
                            path_kind="file",
                        )

                    domain_settings = getattr(modifier, "domain_settings", None)
                    if domain_settings is not None:
                        add_fluid_domain_cache(
                            domain_settings, modifier_name=modifier_name,
                            object_name=object_name,
                        )

                    for owner in (modifier, domain_settings):
                        if owner is None:
                            continue
                        point_cache = getattr(owner, "point_cache", None)
                        add_point_cache(
                            point_cache, owner_type="baked_point_cache",
                            owner_name=modifier_name, object_name=object_name,
                        )

                    canvas_settings = getattr(modifier, "canvas_settings", None)
                    if canvas_settings is not None:
                        surfaces = getattr(canvas_settings, "canvas_surfaces", None)
                        if surfaces is None:
                            return None
                        for surface in tuple(surfaces):
                            if getattr(surface, "is_active", True) is False:
                                continue
                            add_point_cache(
                                getattr(surface, "point_cache", None),
                                owner_type="dynamic_paint_surface_point_cache",
                                owner_name=getattr(surface, "name", modifier_name),
                                object_name=object_name,
                            )

                for constraint in tuple(getattr(obj, "constraints", ())):
                    if bool(getattr(constraint, "mute", False)):
                        continue
                    cache_file = getattr(constraint, "cache_file", None)
                    if cache_file is not None:
                        add_cache(
                            cache_file, owner_type="constraint_cache_file",
                            owner_name=getattr(constraint, "name", "<unnamed constraint>"),
                            object_name=object_name, path_kind="file",
                        )

                for particle_system in tuple(getattr(obj, "particle_systems", ())):
                    add_point_cache(
                        getattr(particle_system, "point_cache", None),
                        owner_type="baked_particle_point_cache",
                        owner_name=getattr(particle_system, "name", "<unnamed particle system>"),
                        object_name=object_name,
                    )

            rigid_body_world = getattr(self._scene, "rigidbody_world", None)
            if rigid_body_world is not None and bool(getattr(rigid_body_world, "enabled", True)):
                add_point_cache(
                    getattr(rigid_body_world, "point_cache", None),
                    owner_type="rigid_body_world_point_cache",
                    owner_name="Rigid Body World", object_name=None,
                )

            return tuple(
                ResourceId(
                    kind=entry["kind"],
                    name=getattr(entry["resource"], "name", "<unnamed cache>"),
                    file_path=entry["path"],
                    references=tuple(entry["references"]),
                )
                for entry in collected.values()
            )
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return None

    def volumes(self) -> Optional[Tuple[ResourceId, ...]]:
        """Return external Volume datablocks assigned to visible Volume objects."""
        if self._scene is None:
            return ()
        try:
            objects = tuple(getattr(self._scene, "objects", ()))
            collected = {}
            for obj in objects:
                if bool(getattr(obj, "hide_render", False)):
                    continue
                if getattr(obj, "type", None) != "VOLUME":
                    continue
                volume = getattr(obj, "data", None)
                if volume is None or getattr(volume, "packed_file", None) is not None:
                    continue
                filepath = getattr(volume, "filepath", None)
                if filepath is not None and not isinstance(filepath, str):
                    return None
                detail = "Volume.filepath"
                if bool(getattr(volume, "is_sequence", False)) or (isinstance(filepath, str) and "#" in filepath):
                    detail = "Volume sequence path is not expanded within EXT-009."
                    filepath = None
                reference = ResourceReference(
                    module="scene", owner_type="volume_object",
                    owner_name=getattr(obj, "name", "<unnamed volume object>"),
                    object_name=getattr(obj, "name", None),
                    resource_detail=detail,
                )
                self._add_resource_reference(
                    collected, volume, reference, kind=ResourceKind.VOLUME,
                    path=filepath or None, detail=detail,
                )
            return tuple(
                ResourceId(
                    kind=entry["kind"],
                    name=getattr(entry["resource"], "name", "<unnamed volume>"),
                    file_path=entry["path"],
                    references=tuple(entry["references"]),
                )
                for entry in collected.values()
            )
        except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError, OSError):
            return None
