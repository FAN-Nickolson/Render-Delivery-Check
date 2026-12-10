# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Compositor checks (COMP-*)."""

from __future__ import annotations

from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context


def _compositor_owner(ctx: CheckContext):
    scene_name = ctx.blender.active_scene_name()
    tree_name_getter = getattr(ctx.blender, "compositor_tree_name", None)
    tree_name = tree_name_getter() if callable(tree_name_getter) else None
    return scene_name, tree_name


@read_only_check
@mark_check(ids.RDC_COMP_001)
def check_compositor_enabled(ctx: CheckContext) -> CheckOutcome:
    """COMP-001: Report whether compositing is enabled."""
    enabled_getter = getattr(ctx.blender, "compositor_rendering_enabled", None)
    enabled = bool(enabled_getter()) if callable(enabled_getter) else ctx.blender.compositor_enabled()
    if enabled:
        scene_name, tree_name = _compositor_owner(ctx)
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_COMP_001,
                title_key="comp.enabled.title",
                message_key="comp.enabled.message",
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="compositor",
                    owner_type="compositor_tree",
                    owner_name=tree_name,
                    property_path="Scene.render.use_compositing",
                    references=(({
                        "module": "compositor",
                        "owner_type": "active_scene_compositor",
                        "owner_name": scene_name,
                        "resource_detail": "Compositor is enabled for rendering.",
                    },) if scene_name else ()),
                ),
                evidence=make_evidence(
                    "compositor_enabled_for_render",
                    compositor_enabled=True,
                    active_scene_available=bool(scene_name),
                    compositor_tree_available=bool(tree_name),
                ),
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_COMP_002)
def check_compositor_tree_availability(ctx: CheckContext) -> CheckOutcome:
    """COMP-002: Detect a missing compositor tree when compositing is enabled."""
    enabled_getter = getattr(ctx.blender, "compositor_rendering_enabled", None)
    render_stage_enabled = (
        bool(enabled_getter()) if callable(enabled_getter)
        else ctx.blender.compositor_enabled()
    )
    if not render_stage_enabled:
        return CheckOutcome.skipped()

    available_getter = getattr(ctx.blender, "compositor_tree_available", None)
    if callable(available_getter):
        available = bool(available_getter())
    else:
        available = bool(ctx.blender.compositor_tree_name())

    if not available:
        scene_name, tree_name = _compositor_owner(ctx)
        property_path_getter = getattr(ctx.blender, "compositor_tree_property_path", None)
        property_path = property_path_getter() if callable(property_path_getter) else None
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_COMP_002,
                title_key="comp.tree.missing.title",
                message_key="comp.tree.missing.message",
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="compositor",
                    owner_type="compositor_tree_context",
                    owner_name=tree_name,
                    property_path=property_path,
                    references=(({
                        "module": "compositor",
                        "owner_type": "active_scene_compositor",
                        "owner_name": scene_name,
                        "resource_detail": "Compositing is enabled but the node tree is unavailable.",
                    },) if scene_name else ()),
                ),
                evidence=make_evidence(
                    "compositor_tree_unavailable",
                    compositor_enabled=True,
                    compositor_tree_available=False,
                ),
                recommendation_key="recommendation.fix_compositor",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_COMP_003)
def check_composite_output(ctx: CheckContext) -> CheckOutcome:
    """COMP-003: Detect absence of a required Composite output node."""
    if not ctx.blender.compositor_enabled():
        return CheckOutcome.skipped()

    tree_available_getter = getattr(ctx.blender, "compositor_tree_available", None)
    tree_available = (
        bool(tree_available_getter())
        if callable(tree_available_getter)
        else bool(ctx.blender.compositor_tree_name())
    )
    if not tree_available:
        # COMP-002 owns tree availability. Do not duplicate its finding here.
        return CheckOutcome.skipped()

    if not ctx.blender.composite_node_present():
        scene_name, tree_name = _compositor_owner(ctx)
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_COMP_003,
                title_key="comp.composite.missing.title",
                message_key="comp.composite.missing.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="compositor",
                    owner_type="compositor_tree",
                    owner_name=tree_name,
                    property_path="CompositorNodeTree.nodes",
                    references=(({
                        "module": "compositor",
                        "owner_type": "active_scene_compositor",
                        "owner_name": scene_name,
                        "resource_detail": "No active Composite output node was found.",
                    },) if scene_name else ()),
                ),
                evidence=make_evidence(
                    "compositor_output_missing",
                    compositor_enabled=True,
                    composite_output_present=False,
                    compositor_tree_available=bool(tree_name),
                ),
                recommendation_key="recommendation.fix_compositor",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_COMP_004)
def check_render_layers_source(ctx: CheckContext) -> CheckOutcome:
    """COMP-004: Inspect for a supported direct Render Layers source."""
    if not ctx.blender.compositor_enabled():
        return CheckOutcome.skipped()
    tree_available = getattr(ctx.blender, "compositor_tree_available", None)
    if callable(tree_available) and not tree_available():
        return CheckOutcome.skipped()
    snapshot_getter = getattr(ctx.blender, "compositor_graph_snapshot", None)
    snapshot = snapshot_getter() if callable(snapshot_getter) else None
    if snapshot is None:
        return CheckOutcome.unverifiable()
    names = tuple(node.name for node in snapshot.nodes if node.is_render_layers)
    if names:
        return CheckOutcome.passed()
    scene_name, tree_name = _compositor_owner(ctx)
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_COMP_004,
            title_key="comp.render_layers.absent.title",
            message_key="comp.render_layers.absent.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="compositor", owner_type="compositor_tree",
                owner_name=tree_name, property_path="CompositorNodeTree.nodes",
                references=(({
                    "module": "compositor", "owner_type": "active_scene_compositor",
                    "owner_name": scene_name,
                    "resource_detail": "No direct Render Layers source node was found; other source types may be intentional.",
                },) if scene_name else ()),
            ),
            evidence=make_evidence(
                "render_layers_source_absent", render_layers_node_names=(),
                inspected_node_count=len(snapshot.nodes), nested_groups_traversed=False,
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_COMP_005)
def check_basic_output_chain_connectivity(ctx: CheckContext) -> CheckOutcome:
    """COMP-005: Bounded upstream traversal from active Composite outputs."""
    if not ctx.blender.compositor_enabled():
        return CheckOutcome.skipped()
    tree_available = getattr(ctx.blender, "compositor_tree_available", None)
    if callable(tree_available) and not tree_available():
        return CheckOutcome.skipped()
    snapshot_getter = getattr(ctx.blender, "compositor_graph_snapshot", None)
    snapshot = snapshot_getter() if callable(snapshot_getter) else None
    if snapshot is None:
        return CheckOutcome.unverifiable()

    if any(
        node.is_composite_output and node.bl_idname == "NodeGroupOutput"
        and node.is_active_output is None for node in snapshot.nodes
    ):
        return CheckOutcome.unverifiable()
    output_indices = [
        index for index, node in enumerate(snapshot.nodes)
        if node.is_composite_output and (
            node.bl_idname != "NodeGroupOutput" or node.is_active_output is True
        )
    ]
    if not output_indices:
        # COMP-003 owns the missing-output condition.
        return CheckOutcome.skipped()

    reverse_edges = {}
    for source, target in snapshot.links:
        reverse_edges.setdefault(target, []).append(source)
    if any(snapshot.nodes[index].input_connected is None for index in output_indices):
        return CheckOutcome.unverifiable()
    disconnected = [snapshot.nodes[index].name for index in output_indices
                    if snapshot.nodes[index].input_connected is False]
    visited = set()
    muted = set()
    unknown_mute = set()
    queue = [(index, 0) for index in output_indices]
    while queue:
        current, depth = queue.pop(0)
        if current in visited:
            continue
        if len(visited) >= 256 or depth > 64:
            return CheckOutcome.unverifiable()
        visited.add(current)
        node = snapshot.nodes[current]
        if current not in output_indices:
            if node.mute is True:
                muted.add(node.name)
            elif node.mute is None:
                unknown_mute.add(node.name)
        for upstream in reverse_edges.get(current, ()):
            if upstream not in visited:
                queue.append((upstream, depth + 1))

    if unknown_mute:
        return CheckOutcome.unverifiable()
    if not disconnected and not muted:
        return CheckOutcome.passed()
    scene_name, tree_name = _compositor_owner(ctx)
    observations = []
    if disconnected:
        observations.append("composite_output_input_disconnected")
    if muted:
        observations.append("muted_upstream_node_on_output_path")
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_COMP_005,
            title_key="comp.output_chain.warning.title",
            message_key="comp.output_chain.warning.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="compositor", owner_type="compositor_tree",
                owner_name=tree_name, property_path="CompositorNodeTree.links",
                references=(({
                    "module": "compositor", "owner_type": "active_scene_compositor",
                    "owner_name": scene_name,
                    "resource_detail": "Bounded upstream traversal from active Composite output nodes.",
                },) if scene_name else ()),
            ),
            evidence=make_evidence(
                "compositor_output_chain_has_issues", observations=tuple(observations),
                disconnected_output_names=tuple(disconnected),
                muted_upstream_node_names=tuple(sorted(muted)),
                traversed_node_count=len(visited), max_nodes=256, max_depth=64,
                nested_groups_traversed=False,
            ),
            recommendation_key="recommendation.fix_compositor",
        )
    ])


@read_only_check
@mark_check(ids.RDC_COMP_006)
def check_composite_output_state(ctx: CheckContext) -> CheckOutcome:
    """COMP-006: Inspect mute and active-output state where exposed."""
    if not ctx.blender.compositor_enabled():
        return CheckOutcome.skipped()
    tree_available = getattr(ctx.blender, "compositor_tree_available", None)
    if callable(tree_available) and not tree_available():
        return CheckOutcome.skipped()
    snapshot_getter = getattr(ctx.blender, "compositor_graph_snapshot", None)
    snapshot = snapshot_getter() if callable(snapshot_getter) else None
    if snapshot is None:
        return CheckOutcome.unverifiable()
    outputs = [node for node in snapshot.nodes if node.is_composite_output]
    active_outputs = [
        node for node in outputs
        if node.bl_idname != "NodeGroupOutput" or node.is_active_output is not False
    ]
    if not outputs:
        # COMP-003 owns missing required output detection.
        return CheckOutcome.skipped()
    unknown = [node.name for node in active_outputs if node.mute is None]
    unknown.extend(
        node.name for node in outputs
        if node.bl_idname == "NodeGroupOutput" and node.is_active_output is None
    )
    inactive = [
        node.name for node in outputs
        if node.bl_idname == "NodeGroupOutput" and node.is_active_output is False
    ]
    muted = [node.name for node in active_outputs if node.mute is True]
    if unknown:
        return CheckOutcome.unverifiable()
    if not inactive and not muted:
        return CheckOutcome.passed()
    scene_name, tree_name = _compositor_owner(ctx)
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_COMP_006,
            title_key="comp.output_state.warning.title",
            message_key="comp.output_state.warning.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="compositor", owner_type="compositor_tree",
                owner_name=tree_name, property_path="CompositorNodeTree.nodes",
                references=(({
                    "module": "compositor", "owner_type": "active_scene_compositor",
                    "owner_name": scene_name,
                    "resource_detail": "Composite output mute and active-output flags were inspected.",
                },) if scene_name else ()),
            ),
            evidence=make_evidence(
                "composite_output_inactive_or_muted",
                muted_output_names=tuple(muted), inactive_output_names=tuple(inactive),
            ),
            recommendation_key="recommendation.fix_compositor",
        )
    ])
