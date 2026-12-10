# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Safe path normalization and explicit Blender-relative path resolution."""

from __future__ import annotations

import ntpath
import os
from typing import Optional

from ..core.path_results import PathResolution, PathResolutionStatus


class PathResolver:
    def __init__(self, project_root: Optional[str]) -> None:
        self._project_root: Optional[str] = None
        if project_root:
            try:
                if "\x00" not in project_root:
                    self._project_root = self.normalize(project_root)
            except (TypeError, ValueError, OSError):
                self._project_root = None

    def project_root(self) -> Optional[str]:
        return self._project_root

    def resolve_detailed(self, raw_path: Optional[str]) -> PathResolution:
        """Resolve a path and preserve why resolution did or did not succeed.

        Blender ``//`` paths require a saved-project base. Plain relative paths
        are not guessed against the process working directory. Foreign absolute
        path syntax is not treated as a relative path on the current platform.
        """
        if raw_path is None or raw_path == "":
            return PathResolution(
                raw_path=raw_path,
                status=PathResolutionStatus.EMPTY,
                reason="empty_path",
            )
        if not isinstance(raw_path, str) or "\x00" in raw_path:
            return PathResolution(
                raw_path=raw_path if isinstance(raw_path, str) else None,
                status=PathResolutionStatus.INVALID,
                reason="invalid_path_value",
            )

        try:
            if self.is_blender_relative(raw_path):
                if not self._project_root:
                    return PathResolution(
                        raw_path=raw_path,
                        status=PathResolutionStatus.UNRESOLVED_BASE,
                        reason="saved_project_base_unavailable",
                    )
                relative_part = raw_path[2:].lstrip("/\\")
                resolved = self.normalize(os.path.join(self._project_root, relative_part))
                return PathResolution(
                    raw_path=raw_path,
                    status=PathResolutionStatus.RESOLVED,
                    resolved_path=resolved,
                )

            if os.path.isabs(raw_path):
                return PathResolution(
                    raw_path=raw_path,
                    status=PathResolutionStatus.RESOLVED,
                    resolved_path=self.normalize(raw_path),
                )

            # A Windows absolute path copied into a non-Windows environment,
            # or vice versa, is not a plain relative path and must not be
            # guessed against the current process directory.
            if ntpath.isabs(raw_path):
                return PathResolution(
                    raw_path=raw_path,
                    status=PathResolutionStatus.UNSUPPORTED_STYLE,
                    reason="absolute_path_style_not_native_to_current_platform",
                )

            return PathResolution(
                raw_path=raw_path,
                status=PathResolutionStatus.UNRESOLVED_BASE,
                reason="plain_relative_path_has_no_defined_base",
            )
        except (OSError, TypeError, ValueError):
            return PathResolution(
                raw_path=raw_path,
                status=PathResolutionStatus.INVALID,
                reason="path_normalization_failed",
            )

    def resolve(self, raw_path: str) -> Optional[str]:
        """Compatibility convenience API; use resolve_detailed for checks."""
        result = self.resolve_detailed(raw_path)
        return result.resolved_path if result.status is PathResolutionStatus.RESOLVED else None

    @staticmethod
    def normalize(path: str) -> str:
        if not isinstance(path, str):
            raise TypeError("path must be str")
        if "\x00" in path:
            raise ValueError("path contains a null character")
        if not path:
            return path
        path = path.replace("/", os.sep).replace("\\", os.sep)
        return os.path.normpath(path)

    @staticmethod
    def is_blender_relative(path: str) -> bool:
        return isinstance(path, str) and bool(path) and path.startswith("//")

    @staticmethod
    def is_absolute(path: str) -> bool:
        if PathResolver.is_blender_relative(path):
            return False
        if not isinstance(path, str) or not path:
            return False
        return os.path.isabs(path) or ntpath.isabs(path)
