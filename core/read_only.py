# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Read-only contract and inspection-layer protocols."""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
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
        # This is source provenance, not the diagnostic module derived from
        # a check_id. Keep the deliberately small set of supported contexts.
        if self.module not in {"scene", "compositor"}:
            raise ValueError(
                "ResourceReference.module must be 'scene' or 'compositor'"
            )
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
    usage_scan_complete: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ResourceKind):
            raise TypeError("ResourceId.kind must be ResourceKind")
        if not isinstance(self.name, str) or not self.name.strip():
            raise TypeError("ResourceId.name must be a non-empty string")
        for field_name in ("library", "file_path"):
            value = getattr(self, field_name)
            if value is not None and not isinstance(value, str):
                raise TypeError(f"ResourceId.{field_name} must be str or None")
        object.__setattr__(self, "references", tuple(self.references))
        for reference in self.references:
            if not isinstance(reference, ResourceReference):
                raise TypeError("ResourceId.references must contain ResourceReference")
        if not isinstance(self.usage_scan_complete, bool):
            raise TypeError("ResourceId.usage_scan_complete must be bool")


class BlenderInspector(Protocol):
    def blender_version(self) -> str: ...
    def project_filepath(self) -> str: ...
    def project_is_dirty(self) -> bool: ...

    # --- MVP v2 Methods ---
    def file_version(self) -> str: ...
    def packed_resources_count(self) -> Optional[int]: ...
    def packed_images_count(self) -> int: ...  # Backward-compatible adapter alias
    # ----------------------

    def render_engine(self) -> str: ...
    def output_path(self) -> str: ...
    def resolution(self) -> Tuple[int, int, int]: ...
    def frame_range(self) -> Tuple[int, int, int]: ...

    def active_scene_name(self) -> Optional[str]: ...
    def active_camera_name(self) -> Optional[str]: ...
    def camera_object_type(self) -> Optional[str]: ...
    def camera_data_available(self) -> Optional[bool]: ...
    def camera_is_hidden(self, name: str) -> Optional[bool]: ...
    def view_layers(self) -> Tuple[str, ...]: ...

    def compositor_enabled(self) -> bool: ...
    def compositor_tree_name(self) -> Optional[str]: ...
    def composite_node_present(self) -> bool: ...
    def composite_node_muted(self) -> bool: ...

    def used_images(self) -> Tuple[ResourceId, ...]: ...
    def tiled_images(self) -> Tuple[ResourceId, ...]: ...
    def image_sequences(self) -> Tuple[ResourceId, ...]: ...
    def image_sequence_frame_coverage(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def libraries(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def dependency_inventory(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def output_format_settings(self) -> Optional[Mapping[str, Any]]: ...
    def available_render_engines(self) -> Optional[Tuple[str, ...]]: ...
    def ocio_configuration_context(self) -> Optional[Mapping[str, Any]]: ...
    def platform_context(self) -> Optional[Mapping[str, Any]]: ...
    def color_management_settings_context(self) -> Optional[Mapping[str, Any]]: ...
    def compositor_tree_available(self) -> bool: ...
    def compositor_tree_property_path(self) -> Optional[str]: ...
    def compositor_graph_snapshot(self): ...
    def movie_clips(self) -> Tuple[ResourceId, ...]: ...
    def sounds(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def fonts(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def volumes(self) -> Optional[Tuple[ResourceId, ...]]: ...
    def caches(self) -> Optional[Tuple[ResourceId, ...]]: ...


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


def _require_context_string(value: object, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise TypeError(f"{field_name} must be a non-empty string")


def _require_aware_datetime(value: object, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be datetime")
    try:
        aware = value.tzinfo is not None and value.utcoffset() is not None
    except Exception:
        aware = False
    if not aware:
        raise ValueError(f"{field_name} must be timezone-aware")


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

    def __post_init__(self) -> None:
        _require_context_string(self.audit_id, "AuditContext.audit_id")
        _require_aware_datetime(self.started_at, "AuditContext.started_at")
        _require_context_string(self.product_version, "AuditContext.product_version")
        _require_context_string(self.blender_version, "AuditContext.blender_version")
        for field_name in ("blender", "filesystem", "paths", "resources"):
            if getattr(self, field_name) is None:
                raise TypeError(f"AuditContext.{field_name} must not be None")


@dataclass(frozen=True)
class CheckContext:
    audit_id: str
    blender: BlenderInspector
    filesystem: FilesystemInspector
    paths: PathResolver
    resources: ResourceIndex

    def __post_init__(self) -> None:
        _require_context_string(self.audit_id, "CheckContext.audit_id")
        for field_name in ("blender", "filesystem", "paths", "resources"):
            if getattr(self, field_name) is None:
                raise TypeError(f"CheckContext.{field_name} must not be None")


@dataclass(frozen=True)
class ProfilePolicyContext:
    profile_id: str
    policy_table: Mapping[str, Mapping[str, Any]]

    def __post_init__(self) -> None:
        _require_context_string(self.profile_id, "ProfilePolicyContext.profile_id")
        if not isinstance(self.policy_table, Mapping):
            raise TypeError("ProfilePolicyContext.policy_table must be a mapping")
        from .ids import module_for_check_id
        from .severity import Severity

        frozen_profiles = {}
        for profile_key, rules in self.policy_table.items():
            _require_context_string(profile_key, "policy profile key")
            if not isinstance(rules, Mapping):
                raise TypeError("Each profile policy must be a mapping")
            frozen_rules = {}
            for check_id, rule in rules.items():
                module_for_check_id(check_id)
                if not isinstance(rule, Mapping):
                    raise TypeError("Each check policy must be a mapping")
                unknown = set(rule) - {"effective_severity", "recommendation_key"}
                if unknown:
                    raise ValueError(f"Unknown policy fields for {check_id}: {sorted(unknown)}")
                severity = rule.get("effective_severity")
                if severity is not None and not isinstance(severity, Severity):
                    raise TypeError("effective_severity policy value must be Severity or None")
                recommendation = rule.get("recommendation_key")
                if recommendation is not None and (
                    not isinstance(recommendation, str) or not recommendation.strip()
                ):
                    raise TypeError("recommendation_key must be a non-empty string or None")
                frozen_rules[check_id] = MappingProxyType(dict(rule))
            frozen_profiles[profile_key] = MappingProxyType(frozen_rules)
        object.__setattr__(self, "policy_table", MappingProxyType(frozen_profiles))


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
