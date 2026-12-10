# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Strict adapters for the P1-4 path and filesystem contracts."""

from __future__ import annotations

from ..core.path_results import FilesystemObservation, PathResolution


def resolve_path(paths, raw_path) -> PathResolution:
    """Require the detailed path-resolution contract."""
    detailed = getattr(paths, "resolve_detailed", None)
    if not callable(detailed):
        raise TypeError("PathResolver must implement resolve_detailed()")
    result = detailed(raw_path)
    if not isinstance(result, PathResolution):
        raise TypeError("PathResolver.resolve_detailed must return PathResolution")
    return result


def inspect_path(filesystem, path: str) -> FilesystemObservation:
    """Require explicit filesystem observations; bool-only checks are ambiguous."""
    detailed = getattr(filesystem, "inspect_path", None)
    if not callable(detailed):
        raise TypeError("FilesystemInspector must implement inspect_path()")
    result = detailed(path)
    if not isinstance(result, FilesystemObservation):
        raise TypeError("FilesystemInspector.inspect_path must return FilesystemObservation")
    return result
