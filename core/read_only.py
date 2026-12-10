# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Read-only contract and inspection-layer protocols."""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Mapping, Optional, Protocol, Tuple

from .path_results import FilesystemObservation, PathResolution


class ResourceKind(str, Enum):
    IMAGE = "image"
    IMAGE_SEQUENCE = "image_sequence"
    IMAGE_TILE = "image_tile"
    MOVIE = "movie"
    SOUND = "sound"
    FONT = "font"
    LIBRARY = "library"
    CACHE = "cache"
    VOLUME = "volume"


class UsageClass(str, Enum):
    ACTIVE = "active"
    INDIRECT = "indirect"
    INACTIVE = "inactive"
    UNUSED = "unused"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ResourceReference:
    """One supported scene context that references a resource."""

    module: str
    owner_type: str
    owner_name: str
    node_name: Optional[str] = None
    object_name: Optional[str] = None
    resource_detail: Optional[str] = None

    def __post_init__(self) -> None:
        for field_name in ("module", "owner_type", "owner_name"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value:
                raise TypeError(f"ResourceReference.{field_name} must be a non-empty string")
        for field_name in ("node_name", "object_name", "resource_detail"):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, str):
                raise TypeError(f"ResourceReference.{field_name} must be str or None")


@dataclass(frozen=True)
class ResourceId:
    kind: ResourceKind
    name: str
    library: Optional[str] = None
    file_path: Optional[str] = None
    references: Tuple[ResourceReference, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ResourceKind):
            raise TypeError("ResourceId.kind must be ResourceKind")
        if not isinstance(self.name, str) or not self.name:
            raise TypeError("ResourceId.name must be a non-empty string")
        object.__setattr__(self, "references", tuple(self.references))
        for reference in self.references:
            if not isinstance(reference, ResourceReference):
                raise TypeError("ResourceId.references must contain ResourceReference")


class BlenderInspector(Protocol):
    def blender_version(self) -> str: ...
    def project_filepath(self) -> str: ...
    def project_is_dirty(self) -> bool: ...

    # --- MVP v2 Methods ---
    def file_version(self) -> str: ...
    def packed_images_count(self) -> int: ...
    # ----------------------

    def render_engine(self) -> str: ...
    def output_path(self) -> str: ...
    def resolution(self) -> Tuple[int, int, int]: ...
    def frame_range(self) -> Tuple[int, int, int]: ...

    def active_scene_name(self) -> Optional[str]: ...
    def active_camera_name(self) -> Optional[str]: ...
    def camera_is_hidden(self, name: str) -> bool: ...
    def view_layers(self) -> Tuple[str, ...]: ...

    def compositor_enabled(self) -> bool: ...
    def composite_node_present(self) -> bool: ...
    def composite_node_muted(self) -> bool: ...

    def used_images(self) -> Tuple[ResourceId, ...]: ...
    def tiled_images(self) -> Tuple[ResourceId, ...]: ...
    def image_sequences(self) -> Tuple[ResourceId, ...]: ...
    def libraries(self) -> Tuple[ResourceId, ...]: ...
    def movie_clips(self) -> Tuple[ResourceId, ...]: ...
    def sounds(self) -> Tuple[ResourceId, ...]: ...
    def fonts(self) -> Tuple[ResourceId, ...]: ...
    def volumes(self) -> Tuple[ResourceId, ...]: ...
    def caches(self) -> Tuple[ResourceId, ...]: ...


class FilesystemInspector(Protocol):
    def inspect_path(self, path: str) -> FilesystemObservation: ...
    def exists(self, path: str) -> bool: ...
    def is_dir(self, path: str) -> bool: ...
    def is_file(self, path: str) -> bool: ...
    def is_link(self, path: str) -> bool: ...
    def size(self, path: str) -> Optional[int]: ...
    def mtime(self, path: str) -> Optional[float]: ...
    def metadata_access_denied(self, path: str) -> bool: ...
    def same_file(self, a: str, b: str) -> bool: ...


class PathResolver(Protocol):
    def resolve_detailed(self, raw_path: Optional[str]) -> PathResolution: ...
    def resolve(self, raw_path: str) -> Optional[str]: ...
    def project_root(self) -> Optional[str]: ...
    def is_absolute(self, path: str) -> bool: ...


class ResourceIndex(Protocol):
    def classify(self, resource: ResourceId) -> UsageClass: ...


@dataclass(frozen=True)
class AuditContext:
    audit_id: str
    started_at: datetime
    product_version: str
    blender_version: str
    blender: BlenderInspector
    filesystem: FilesystemInspector
    paths: PathResolver
    resources: ResourceIndex


@dataclass(frozen=True)
class CheckContext:
    audit_id: str
    blender: BlenderInspector
    filesystem: FilesystemInspector
    paths: PathResolver
    resources: ResourceIndex


@dataclass(frozen=True)
class ProfilePolicyContext:
    profile_id: str
    policy_table: Mapping[str, Mapping[str, Any]]


class ReadOnlyViolation(RuntimeError):
    pass


def read_only_check(fn: Callable[..., Any]) -> Callable[..., Any]:
    setattr(fn, "__rdc_read_only__", True)
    return fn


def mark_check(
    check_id: str,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        from .ids import module_for_check_id
        module_for_check_id(check_id)
        setattr(fn, "__check_id__", check_id)
        return fn
    return decorator
