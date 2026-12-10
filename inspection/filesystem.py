# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Read-only filesystem inspection with explicit error classification."""

from __future__ import annotations

import errno
import os
import stat
from typing import Optional

from ..core.path_results import FilesystemObservation, FilesystemState


class FilesystemInspector:
    """Inspect filesystem metadata without probing write access or creating files."""

    def inspect_path(self, path: str) -> FilesystemObservation:
        """Return PRESENT, MISSING, ACCESS_DENIED, or UNVERIFIABLE.

        ``os.stat`` is used once so existence and type are observed together.
        Only explicit not-found errors become MISSING. Permission failures are
        kept separate, and all other OS errors remain UNVERIFIABLE.
        """
        if not isinstance(path, str) or not path or "\x00" in path:
            return FilesystemObservation(
                state=FilesystemState.UNVERIFIABLE,
                reason="invalid_path_for_metadata_inspection",
            )
        try:
            metadata = os.stat(path)
        except OSError as exc:
            # Windows network-path errors can surface as FileNotFoundError even
            # when the remote share is disconnected or unreachable. Do not
            # report those ambiguous cases as confirmed missing resources.
            winerror = getattr(exc, "winerror", None)
            if winerror in {5, 65}:
                state = FilesystemState.ACCESS_DENIED
                reason = "metadata_access_denied"
            elif winerror == 2:
                state = FilesystemState.MISSING
                reason = "path_not_found"
            elif winerror in {3, 21, 53, 64, 67, 121, 1231}:
                state = FilesystemState.UNVERIFIABLE
                reason = "network_path_or_device_unavailable"
            elif exc.errno in {errno.EACCES, errno.EPERM}:
                state = FilesystemState.ACCESS_DENIED
                reason = "metadata_access_denied"
            elif exc.errno == errno.ENOENT:
                state = FilesystemState.MISSING
                reason = "path_not_found"
            else:
                state = FilesystemState.UNVERIFIABLE
                reason = "filesystem_metadata_error"
            native_error_code = winerror if isinstance(winerror, int) else exc.errno
            return FilesystemObservation(
                state=state,
                reason=reason,
                error_code=native_error_code,
            )

        if stat.S_ISREG(metadata.st_mode):
            object_type = "file"
        elif stat.S_ISDIR(metadata.st_mode):
            object_type = "directory"
        else:
            object_type = "other"
        return FilesystemObservation(
            state=FilesystemState.PRESENT,
            object_type=object_type,
        )

    def exists(self, path: str) -> bool:
        return self.inspect_path(path).state is FilesystemState.PRESENT

    def is_dir(self, path: str) -> bool:
        observation = self.inspect_path(path)
        return (
            observation.state is FilesystemState.PRESENT
            and observation.object_type == "directory"
        )

    def is_file(self, path: str) -> bool:
        observation = self.inspect_path(path)
        return (
            observation.state is FilesystemState.PRESENT
            and observation.object_type == "file"
        )

    def is_link(self, path: str) -> bool:
        try:
            return os.path.islink(path)
        except (OSError, TypeError, ValueError):
            return False

    def size(self, path: str) -> Optional[int]:
        try:
            return os.path.getsize(path)
        except OSError:
            return None

    def mtime(self, path: str) -> Optional[float]:
        try:
            return os.path.getmtime(path)
        except OSError:
            return None

    def metadata_access_denied(self, path: str) -> bool:
        return self.inspect_path(path).state is FilesystemState.ACCESS_DENIED

    def same_file(self, a: str, b: str) -> bool:
        try:
            return os.path.samefile(a, b)
        except OSError:
            return False
