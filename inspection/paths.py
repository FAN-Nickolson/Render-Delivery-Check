# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors

"""Safe path normalization and Blender-relative path resolution."""

from __future__ import annotations

import os
from typing import Optional


class PathResolver:
    def __init__(self, project_root: Optional[str]) -> None:
        self._project_root = self.normalize(project_root) if project_root else None

    def project_root(self) -> Optional[str]:
        return self._project_root

    def resolve(self, raw_path: str) -> Optional[str]:
        """Resolve a path only when its base is known.

        Blender's ``//`` prefix is relative to the current .blend file. An
        unsaved project has no reliable project-relative base, so such paths
        remain unresolved instead of being interpreted against the process CWD.
        Plain relative OS paths are also left unresolved; callers can report
        them as unverifiable rather than guessing their intended base.
        """
        if not raw_path:
            return None

        if self.is_blender_relative(raw_path):
            if not self._project_root:
                return None
            relative_part = raw_path[2:].lstrip("/\\")
            return self.normalize(os.path.join(self._project_root, relative_part))

        if not os.path.isabs(raw_path):
            return None

        return self.normalize(raw_path)

    @staticmethod
    def normalize(path: str) -> str:
        if not path:
            return path
        path = path.replace("/", os.sep).replace("\\", os.sep)
        return os.path.normpath(path)

    @staticmethod
    def is_blender_relative(path: str) -> bool:
        return bool(path) and path.startswith("//")

    @staticmethod
    def is_absolute(path: str) -> bool:
        if PathResolver.is_blender_relative(path):
            return False
        return os.path.isabs(path)
