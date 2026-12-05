# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors

"""Version-aware accessors and public-API feature detection."""

from __future__ import annotations


def get_compositor_tree(scene):
    """Return the compositor tree across Blender 4.5 and 5.x.

    Blender 5.0+ exposes ``compositing_node_group`` and no longer uses
    ``scene.node_tree`` for the compositor. Blender 4.5 uses ``node_tree``.
    """
    if hasattr(scene, "compositing_node_group"):
        return getattr(scene, "compositing_node_group", None)
    return getattr(scene, "node_tree", None)


def compositor_is_enabled(scene) -> bool:
    """Return whether a compositor tree will be used by the render pipeline.

    In 4.5, both Use Nodes and the render post-processing switch must be on.
    In 5.0+, the node group must be assigned and render compositing enabled;
    ``scene.use_nodes`` is deprecated and always reads True.
    """
    render = getattr(scene, "render", None)
    if render is None or not bool(getattr(render, "use_compositing", True)):
        return False

    if hasattr(scene, "compositing_node_group"):
        return getattr(scene, "compositing_node_group", None) is not None

    return bool(getattr(scene, "use_nodes", False)) and (
        getattr(scene, "node_tree", None) is not None
    )


def has_compositor_output(tree) -> bool:
    """Detect the correct final output node in Blender 4.5 and 5.x.

    Blender 4.5 uses CompositorNodeComposite. Blender 5.0 replaced it with
    a NodeGroupOutput node whose interface includes a Color input.
    """
    if tree is None:
        return False

    for node in getattr(tree, "nodes", ()):
        node_type = getattr(node, "bl_idname", "")
        if node_type == "CompositorNodeComposite":
            return True

        if node_type != "NodeGroupOutput":
            continue
        if getattr(node, "is_active_output", True) is False:
            continue

        inputs = tuple(getattr(node, "inputs", ()))
        if inputs:
            first_socket = inputs[0]
            socket_id = getattr(first_socket, "bl_idname", "")
            socket_type = getattr(first_socket, "type", "")
            if socket_id == "NodeSocketColor" or socket_type in {"RGBA", "COLOR"}:
                return True

    return False


def get_image_settings(scene):
    return scene.render.image_settings


def is_cycles_available(scene) -> bool:
    return hasattr(scene, "cycles")
