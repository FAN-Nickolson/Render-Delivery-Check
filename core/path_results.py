# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Typed outcomes for path resolution and read-only filesystem inspection."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class PathResolutionStatus(str, Enum):
    RESOLVED = "resolved"
    EMPTY = "empty"
    UNRESOLVED_BASE = "unresolved_base"
    INVALID = "invalid"
    UNSUPPORTED_STYLE = "unsupported_style"


@dataclass(frozen=True)
class PathResolution:
    raw_path: Optional[str]
    status: PathResolutionStatus
    resolved_path: Optional[str] = None
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        if not isinstance(self.status, PathResolutionStatus):
            raise TypeError("PathResolution.status must be PathResolutionStatus")
        if self.raw_path is not None and not isinstance(self.raw_path, str):
            raise TypeError("PathResolution.raw_path must be str or None")
        if self.resolved_path is not None and not isinstance(self.resolved_path, str):
            raise TypeError("PathResolution.resolved_path must be str or None")
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError("PathResolution.reason must be str or None")
        if self.status is PathResolutionStatus.RESOLVED:
            if not self.resolved_path:
                raise ValueError("RESOLVED PathResolution requires resolved_path")
        elif self.resolved_path is not None:
            raise ValueError("Unresolved PathResolution must not carry resolved_path")


class FilesystemState(str, Enum):
    PRESENT = "present"
    MISSING = "missing"
    ACCESS_DENIED = "access_denied"
    UNVERIFIABLE = "unverifiable"


@dataclass(frozen=True)
class FilesystemObservation:
    state: FilesystemState
    object_type: str = "unknown"
    reason: Optional[str] = None
    error_code: Optional[int] = None

    def __post_init__(self) -> None:
        if not isinstance(self.state, FilesystemState):
            raise TypeError("FilesystemObservation.state must be FilesystemState")
        if self.object_type not in {"file", "directory", "other", "unknown"}:
            raise ValueError("FilesystemObservation.object_type is invalid")
        if self.reason is not None and not isinstance(self.reason, str):
            raise TypeError("FilesystemObservation.reason must be str or None")
        if self.error_code is not None and not isinstance(self.error_code, int):
            raise TypeError("FilesystemObservation.error_code must be int or None")
        if self.state is not FilesystemState.PRESENT and self.object_type != "unknown":
            raise ValueError("Non-present filesystem observations must have unknown object_type")

