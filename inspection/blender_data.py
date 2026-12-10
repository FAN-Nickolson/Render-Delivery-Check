# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Narrow read-only accessors for Blender data."""

from __future__ import annotations

import math
import os
import platform as platform_module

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
        """Read core render output format settings exposed by ImageFormatSettings."""
        render = getattr(self._scene, "render", None)
        settings = getattr(render, "image_settings", None)
        if settings is None:
            return None
        values = {}
        for name in (
            "file_format", "color_mode", "color_depth", "compression",
            "quality", "exr_codec", "color_management",
        ):
            try:
                value = getattr(settings, name)
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                continue
            if isinstance(value, (str, int, float, bool)) or value is None:
                values[name] = value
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

    def compositor_enabled(self) -> bool:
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

    def sounds(self) -> Tuple[ResourceId, ...]: return ()
    def fonts(self) -> Tuple[ResourceId, ...]: return ()
    def volumes(self) -> Tuple[ResourceId, ...]: return ()
    def caches(self) -> Tuple[ResourceId, ...]: return ()
