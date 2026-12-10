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
    enabled = ctx.blender.compositor_enabled()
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
    if not ctx.blender.compositor_enabled():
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
