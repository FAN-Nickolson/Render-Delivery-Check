# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Version-aware accessors and public-API feature detection."""

from __future__ import annotations


def get_compositor_tree(scene) -> any:
    group = getattr(scene, "compositing_node_group", None)
    if group is not None:
        return group
    return getattr(scene, "node_tree", None)


def get_image_settings(scene) -> any:
    return scene.render.image_settings


def is_cycles_available(scene) -> bool:
    return hasattr(scene, "cycles")
