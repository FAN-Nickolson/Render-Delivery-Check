# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Conservative usage classification for the declared resource inventory."""

from __future__ import annotations

from ..core.read_only import ResourceId, ResourceKind, UsageClass


class BlenderResourceIndex:
    """Classify resource usage from bounded, explicit reference evidence.

    The inventory records direct references across scenes. It deliberately does
    not infer usage through nested node groups, Geometry Nodes, or unsupported
    dependency graphs. An incomplete scan therefore yields UNKNOWN unless a
    direct active reference is already conclusive.
    """

    @staticmethod
    def classify(resource: ResourceId) -> UsageClass:
        if not isinstance(resource, ResourceId):
            return UsageClass.UNKNOWN

        active_reference = any(
            "usage=active;" in (reference.resource_detail or "")
            for reference in resource.references
        )
        if active_reference:
            if resource.kind is ResourceKind.LIBRARY:
                # The scene uses linked datablocks; the library file is their
                # indirect backing dependency, not a direct render resource.
                return UsageClass.INDIRECT
            return UsageClass.ACTIVE

        if not resource.usage_scan_complete:
            return UsageClass.UNKNOWN

        if resource.references:
            return UsageClass.INACTIVE

        if resource.kind in {
            ResourceKind.IMAGE,
            ResourceKind.IMAGE_SEQUENCE,
            ResourceKind.IMAGE_TILE,
            ResourceKind.MOVIE,
            ResourceKind.LIBRARY,
        }:
            return UsageClass.UNUSED

        return UsageClass.UNKNOWN
