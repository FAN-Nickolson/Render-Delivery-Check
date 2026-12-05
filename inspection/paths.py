# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Safe path normalization and Blender-relative path resolution."""

from __future__ import annotations
import os
import bpy  # type: ignore
from typing import Optional


class PathResolver:
    def __init__(self, project_root: str) -> None:
        self._project_root = project_root

    def project_root(self) -> Optional[str]:
        return self._project_root or None

    def resolve(self, raw_path: str) -> Optional[str]:
        if not raw_path:
            return None
        try:
            resolved = bpy.path.abspath(raw_path)
            return self.normalize(resolved)
        except Exception:
            return None

    @staticmethod
    def normalize(path: str) -> str:
        if not path:
            return path
        path = path.replace("/", os.sep).replace("\\", os.sep)
        return os.path.normpath(path)

    @staticmethod
    def is_absolute(path: str) -> bool:
        return os.path.isabs(path)
