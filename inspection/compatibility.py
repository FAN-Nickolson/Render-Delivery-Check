# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors

"""Version-aware accessors and public-API feature detection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional



@dataclass(frozen=True)
class CompositorNodeSnapshot:
    """Read-only facts for one direct compositor node."""

    name: str
    bl_idname: str
    mute: Optional[bool]
    is_active_output: Optional[bool]
    input_connected: Optional[bool]
    is_render_layers: bool
    is_composite_output: bool


@dataclass(frozen=True)
class CompositorGraphSnapshot:
    """Bounded direct-node graph snapshot; nested node groups are not traversed."""

    nodes: tuple[CompositorNodeSnapshot, ...]
    links: tuple[tuple[int, int], ...]


def get_compositor_tree(scene):
    """Return the compositor tree across Blender 4.5 and 5.x.

    Blender 5.0+ exposes ``compositing_node_group`` and no longer uses
    ``scene.node_tree`` for the compositor. Blender 4.5 uses ``node_tree``.
    """
    if hasattr(scene, "compositing_node_group"):
        return getattr(scene, "compositing_node_group", None)
    return getattr(scene, "node_tree", None)


def compositor_rendering_enabled(scene) -> bool:
    """Return whether the render pipeline's compositor stage is enabled.

    Blender 4.5 additionally requires the legacy Use Nodes switch. Blender 5.x
    removed that switch from the effective API; ``render.use_compositing`` is
    the render-stage switch even when no compositor node group is assigned.
    Tree availability is deliberately checked separately by COMP-002.
    """
    render = getattr(scene, "render", None)
    if render is None or not bool(getattr(render, "use_compositing", True)):
        return False
    if hasattr(scene, "compositing_node_group"):
        return True
    return bool(getattr(scene, "use_nodes", False))


def compositor_is_enabled(scene) -> bool:
    """Return whether an assigned compositor graph participates in rendering.

    In 4.5, both Use Nodes and the render post-processing switch must be on.
    In 5.0+, a node group must be assigned and render compositing enabled;
    ``scene.use_nodes`` is deprecated and always reads True.
    """
    if not compositor_rendering_enabled(scene):
        return False
    if hasattr(scene, "compositing_node_group"):
        return getattr(scene, "compositing_node_group", None) is not None
    return getattr(scene, "node_tree", None) is not None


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


def compositor_graph_snapshot(tree, *, max_nodes: int = 256, max_links: int = 1024):
    """Return a bounded snapshot of direct compositor nodes and links.

    ``None`` means the API inventory was unavailable or exceeded the documented
    bounds. Group-node internals are deliberately not traversed.
    """
    if tree is None:
        return None
    try:
        raw_nodes = tuple(tree.nodes)
        if len(raw_nodes) > max_nodes:
            return None
        indices = {getattr(node, "name", None): index for index, node in enumerate(raw_nodes)}
        records = []
        for node in raw_nodes:
            node_type = getattr(node, "bl_idname", None)
            if not isinstance(node_type, str) or not node_type:
                return None
            name = getattr(node, "name", None)
            if not isinstance(name, str) or not name:
                name = node_type
            try:
                mute_value = getattr(node, "mute")
                mute = mute_value if isinstance(mute_value, bool) else None
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                mute = None
            try:
                active_value = getattr(node, "is_active_output")
                active_output = active_value if isinstance(active_value, bool) else None
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                active_output = None
            try:
                inputs = tuple(getattr(node, "inputs", ()))
                input_connected = any(
                    bool(getattr(socket, "is_linked", False)) for socket in inputs
                ) if inputs else False
            except (AttributeError, ReferenceError, RuntimeError, TypeError):
                input_connected = None
            is_output = node_type == "CompositorNodeComposite" or (
                node_type == "NodeGroupOutput" and _has_color_input(node)
            )
            records.append(CompositorNodeSnapshot(
                name=name,
                bl_idname=node_type,
                mute=mute,
                is_active_output=active_output,
                input_connected=input_connected,
                is_render_layers=node_type == "CompositorNodeRLayers",
                is_composite_output=is_output,
            ))

        raw_links = tuple(tree.links)
        if len(raw_links) > max_links:
            return None
        links = []
        for link in raw_links:
            if getattr(link, "is_valid", True) is False:
                continue
            source_node = getattr(link, "from_node", None)
            target_node = getattr(link, "to_node", None)
            source = indices.get(getattr(source_node, "name", None))
            target = indices.get(getattr(target_node, "name", None))
            if source is None or target is None:
                return None
            links.append((source, target))
        return CompositorGraphSnapshot(tuple(records), tuple(links))
    except (AttributeError, ReferenceError, RuntimeError, TypeError, ValueError):
        return None


def _has_color_input(node) -> bool:
    try:
        inputs = tuple(getattr(node, "inputs", ()))
        if not inputs:
            return False
        first = inputs[0]
        socket_id = getattr(first, "bl_idname", "")
        socket_type = getattr(first, "type", "")
        return socket_id == "NodeSocketColor" or socket_type in {"RGBA", "COLOR"}
    except (AttributeError, ReferenceError, RuntimeError, TypeError):
        return False
