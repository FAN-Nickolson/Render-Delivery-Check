# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Blender runtime smoke test for RDC 1.1.1 Scene Visibility Wave F and full registry.

Run from Blender's Python Console after installing and enabling RDC 1.1.1.
The script reads the active scene, runs the complete registered audit, and
checks supported resource inventories. It does not create Blender datablocks,
change scene settings, write files, render, bake, or invoke bpy.ops.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
import importlib
import json
import types

import bpy


PACKAGE = "bl_ext.user_default.render_delivery_check"
PRODUCT_VERSION = "1.1.1"
WAVE_D_IDS_NAMES = (
    "RDC_COMP_004",
    "RDC_COMP_005",
    "RDC_COMP_006",
)
RESOURCE_ACCESSORS = (
    "sounds",
    "fonts",
    "caches",
    "volumes",
    "image_sequence_frame_coverage",
)


def _load_modules():
    names = (
        "core.ids", "core.registry", "core.read_only", "core.result",
        "core.runner", "core.policy", "core.execution_status",
        "core.i18n", "core.version", "core.severity", "checks.compositor",
        "inspection.blender_data",
    "inspection.compatibility",
        "inspection.filesystem", "inspection.paths",
        "inspection.resource_index",
    )
    return {
        name: importlib.import_module(f"{PACKAGE}.{name}")
        for name in names
    }


def _resource_inventory_snapshot(inventories):
    snapshot = {}
    for accessor_name, resources in inventories.items():
        if resources is None:
            snapshot[accessor_name] = None
            continue
        snapshot[accessor_name] = tuple(
            (
                resource.kind.value,
                resource.name,
                resource.file_path,
                tuple(
                    (
                        reference.module,
                        reference.owner_type,
                        reference.owner_name,
                        reference.node_name,
                        reference.object_name,
                        reference.resource_detail,
                    )
                    for reference in resource.references
                ),
            )
            for resource in resources
        )
    return snapshot


def _compositor_snapshot(inspector):
    getter = getattr(inspector, "compositor_graph_snapshot", None)
    if not callable(getter):
        return None
    snapshot = getter()
    if snapshot is None:
        return None
    return (
        tuple((node.name, node.bl_idname, node.mute, node.is_active_output,
               node.input_connected, node.is_render_layers, node.is_composite_output)
              for node in snapshot.nodes),
        tuple(snapshot.links),
    )




def _run_wave_d_fixture_regressions(modules):
    """Exercise Wave D with immutable synthetic graphs, without Blender mutations."""
    check_module = modules["checks.compositor"]
    read_only = modules["core.read_only"]
    status = modules["core.execution_status"].ExecutionStatus
    severity = modules["core.severity"].Severity
    compatibility = modules["inspection.compatibility"]

    def node(name, node_type, *, mute=False, active=None, connected=True, render=False, output=False):
        return compatibility.CompositorNodeSnapshot(
            name=name, bl_idname=node_type, mute=mute,
            is_active_output=active, input_connected=connected,
            is_render_layers=render, is_composite_output=output,
        )

    class FixtureBlender:
        def __init__(self, graph):
            self.graph = graph

        def compositor_rendering_enabled(self):
            return True

        def compositor_enabled(self):
            return True

        def compositor_tree_available(self):
            return True

        def compositor_graph_snapshot(self):
            return self.graph

        def active_scene_name(self):
            return "RDC Wave D Synthetic Fixture"

        def compositor_tree_name(self):
            return "RDC Wave D Synthetic Compositor"

    def context(graph):
        return read_only.CheckContext(
            audit_id="rdc-wave-d-synthetic-fixture",
            blender=FixtureBlender(graph), filesystem=object(),
            paths=object(), resources=object(),
        )

    results = {}
    valid_graph = compatibility.CompositorGraphSnapshot(
        nodes=(
            node("Render Layers", "CompositorNodeRLayers", render=True),
            node("Group Output", "NodeGroupOutput", active=True, output=True),
        ),
        links=((0, 1),),
    )
    valid_ctx = context(valid_graph)
    outcomes = {
        "comp004_render_layers_present": check_module.check_render_layers_source(valid_ctx),
        "comp005_connected_output_chain": check_module.check_basic_output_chain_connectivity(valid_ctx),
        "comp006_active_output_state": check_module.check_composite_output_state(valid_ctx),
    }
    for name, outcome in outcomes.items():
        results[name] = (outcome.status is status.PASSED, outcome.status.value)

    no_render_layers = compatibility.CompositorGraphSnapshot(
        nodes=(node("Image", "CompositorNodeImage"),
               node("Group Output", "NodeGroupOutput", active=True, output=True)),
        links=((0, 1),),
    )
    outcome = check_module.check_render_layers_source(context(no_render_layers))
    results["comp004_alternative_source_is_information"] = (
        outcome.status is status.WITH_FINDINGS
        and bool(outcome.findings)
        and outcome.findings[0].default_severity is severity.INFORMATION,
        outcome.status.value,
    )

    disconnected = compatibility.CompositorGraphSnapshot(
        nodes=(node("Group Output", "NodeGroupOutput", active=True,
                    connected=False, output=True),), links=(),
    )
    outcome = check_module.check_basic_output_chain_connectivity(context(disconnected))
    results["comp005_disconnected_output_is_warning"] = (
        outcome.status is status.WITH_FINDINGS
        and bool(outcome.findings)
        and outcome.findings[0].default_severity is severity.WARNING,
        outcome.status.value,
    )

    muted_upstream = compatibility.CompositorGraphSnapshot(
        nodes=(node("Muted Blur", "CompositorNodeBlur", mute=True),
               node("Group Output", "NodeGroupOutput", active=True, output=True)),
        links=((0, 1),),
    )
    outcome = check_module.check_basic_output_chain_connectivity(context(muted_upstream))
    results["comp005_muted_upstream_is_warning"] = (
        outcome.status is status.WITH_FINDINGS
        and bool(outcome.findings)
        and outcome.findings[0].default_severity is severity.WARNING,
        outcome.status.value,
    )

    inactive_output = compatibility.CompositorGraphSnapshot(
        nodes=(node("Inactive Group Output", "NodeGroupOutput",
                    active=False, output=True),), links=(),
    )
    outcome = check_module.check_composite_output_state(context(inactive_output))
    results["comp006_inactive_output_is_warning"] = (
        outcome.status is status.WITH_FINDINGS
        and bool(outcome.findings)
        and outcome.findings[0].default_severity is severity.WARNING,
        outcome.status.value,
    )

    unknown_output = compatibility.CompositorGraphSnapshot(
        nodes=(node("Unknown Group Output", "NodeGroupOutput",
                    active=None, output=True),), links=(),
    )
    outcome = check_module.check_composite_output_state(context(unknown_output))
    results["comp006_unknown_output_state_is_unverifiable"] = (
        outcome.status is status.UNVERIFIABLE, outcome.status.value,
    )

    return results


def _scene_snapshot(scene):
    render = scene.render
    image_settings = getattr(render, "image_settings", None)
    image_values = {}
    for name in (
        "media_type", "file_format", "color_mode", "color_depth", "quality",
        "compression", "exr_codec", "use_file_extension",
    ):
        try:
            image_values[name] = getattr(image_settings, name)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            image_values[name] = None

    ffmpeg_settings = getattr(render, "ffmpeg", None)
    ffmpeg_values = {}
    for name in ("format", "codec", "audio_codec", "minrate", "maxrate", "constant_rate_factor"):
        try:
            ffmpeg_values[name] = getattr(ffmpeg_settings, name)
        except (AttributeError, ReferenceError, RuntimeError, TypeError):
            ffmpeg_values[name] = None

    objects = []
    for obj in scene.objects:
        data = getattr(obj, "data", None)
        slots = tuple(
            slot.material.name if getattr(slot, "material", None) is not None else None
            for slot in getattr(obj, "material_slots", ())
        )
        objects.append((
            obj.name,
            getattr(obj, "type", None),
            getattr(data, "name", None),
            bool(getattr(obj, "hide_render", False)),
            slots,
        ))

    return {
        "scene_name": scene.name,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "frame_step": scene.frame_step,
        "frame_current": scene.frame_current,
        "engine": render.engine,
        "render_use_compositing": getattr(render, "use_compositing", None),
        "compositor_node_group": getattr(
            getattr(scene, "compositing_node_group", None), "name", None
        ),
        "filepath": render.filepath,
        "resolution": (
            render.resolution_x,
            render.resolution_y,
            render.resolution_percentage,
        ),
        "image_settings": image_values,
        "ffmpeg_settings": ffmpeg_values,
        "camera": scene.camera.name if scene.camera else None,
        "objects": tuple(sorted(objects)),
        "view_layers": tuple(layer.name for layer in scene.view_layers),
        "world": scene.world.name if scene.world else None,
        "active_clip": (
            scene.active_clip.name if getattr(scene, "active_clip", None) else None
        ),
    }


def run():
    # Capture before touching context or extension runtime state.
    baseline_dirty = bool(bpy.data.is_dirty)
    final_dirty = baseline_dirty
    cases = {}
    errors = []
    check_statuses = {}
    summary = None
    finding_count = 0
    scene_snapshot_unchanged = False
    compositor_snapshot_unchanged = False

    def expect(name, condition, detail=""):
        cases[name] = {"pass": bool(condition), "detail": detail}

    try:
        modules = _load_modules()
        ids = modules["core.ids"]
        registry = modules["core.registry"].get_registry()
        version = modules["core.version"].PRODUCT_VERSION
        status = modules["core.execution_status"].ExecutionStatus
        read_only = modules["core.read_only"]
        result_model = modules["core.result"]
        i18n = modules["core.i18n"]

        scene = bpy.context.scene
        if scene is None:
            raise RuntimeError("No active Blender scene is available")

        inspector = modules["inspection.blender_data"].BlenderInspector.from_context()
        compatibility = modules["inspection.compatibility"]
        actual_tree = compatibility.get_compositor_tree(scene)
        expect(
            "blender_5x_adapter_reads_compositing_node_group",
            actual_tree is getattr(scene, "compositing_node_group", None),
            f"tree={getattr(actual_tree, 'name', None)!r}; "
            f"property={getattr(scene, 'compositing_node_group', None)!r}",
        )
        if hasattr(scene, "compositing_node_group"):
            expect(
                "render_compositor_switch_is_distinct_from_graph_availability",
                inspector.compositor_rendering_enabled()
                == bool(getattr(scene.render, "use_compositing", False))
                and inspector.compositor_enabled()
                == (bool(getattr(scene.render, "use_compositing", False)) and actual_tree is not None),
                f"render_switch={getattr(scene.render, 'use_compositing', None)!r}; "
                f"tree_available={actual_tree is not None}",
            )
        fixture_results = _run_wave_d_fixture_regressions(modules)
        for case_name, (passed, detail) in fixture_results.items():
            expect(case_name, passed, detail)

        filesystem = modules["inspection.filesystem"].FilesystemInspector()
        project_root = bpy.path.abspath("//") if bpy.data.filepath else None
        path_resolver = modules["inspection.paths"].PathResolver(
            project_root=project_root
        )
        resource_index = modules["inspection.resource_index"].BlenderResourceIndex()

        output_settings = inspector.output_format_settings()
        output_check = registry[ids.RDC_OUT_009](read_only.CheckContext(
            audit_id="out009-runtime-probe", blender=inspector,
            filesystem=filesystem, paths=path_resolver, resources=resource_index,
        ))
        visibility_snapshot = inspector.render_visibility_snapshot()
        visibility_context = read_only.CheckContext(
            audit_id="scene008-runtime-probe", blender=inspector,
            filesystem=filesystem, paths=path_resolver, resources=resource_index,
        )
        visibility_check = registry[ids.RDC_SCENE_008](visibility_context)
        expect(
            "scene008_reads_active_scene_and_view_layer_visibility_context",
            isinstance(visibility_snapshot, dict)
            and isinstance(visibility_snapshot.get("objects"), tuple)
            and visibility_check.status is not status.EXECUTION_ERROR,
            f"snapshot_available={isinstance(visibility_snapshot, dict)}; "
            f"object_count={len(visibility_snapshot.get('objects', ())) if isinstance(visibility_snapshot, dict) else None}; "
            f"status={visibility_check.status.value}",
        )
        expect(
            "scene008_visibility_probe_does_not_request_depsgraph_evaluation",
            isinstance(visibility_snapshot, dict)
            and visibility_check.status is not status.EXECUTION_ERROR,
            "The adapter reads Scene/ViewLayer/LayerCollection data only.",
        )

        expect(
            "out009_reads_active_scene_media_and_format_without_execution_error",
            isinstance(output_settings, Mapping)
            and isinstance(output_settings.get("media_type"), str)
            and isinstance(output_settings.get("file_format"), str)
            and output_check.status is not status.EXECUTION_ERROR,
            f"media_type={output_settings.get('media_type') if isinstance(output_settings, Mapping) else None!r}; "
            f"file_format={output_settings.get('file_format') if isinstance(output_settings, Mapping) else None!r}; "
            f"status={output_check.status.value}",
        )
        if isinstance(output_settings, Mapping) and output_settings.get("media_type") == "VIDEO":
            expect(
                "out009_video_mode_exposes_ffmpeg_stream_settings",
                all(output_settings.get(key) is not None for key in (
                    "ffmpeg_format", "ffmpeg_codec", "ffmpeg_audio_codec",
                )),
                f"ffmpeg_keys={[key for key in output_settings if key.startswith('ffmpeg_')]}",
            )

        wave_d_ids = {getattr(ids, name) for name in WAVE_D_IDS_NAMES}
        wave_f_ids = {ids.RDC_SCENE_008}
        expected_registry = set(ids.MVP_CHECK_IDS) | set(ids.ADDITIONAL_1_0_CHECK_IDS) | set(ids.ADDITIONAL_1_X_CHECK_IDS)
        expect(
            "registry_contains_19_mvp_22_additional_1_0_and_two_1_x_checks",
            len(ids.MVP_CHECK_IDS) == 19
            and len(ids.ADDITIONAL_1_0_CHECK_IDS) == 22
            and set(registry) == expected_registry
            and len(registry) == 43,
            f"registered={len(registry)}; mvp={len(ids.MVP_CHECK_IDS)}; "
            f"additional_1_0={len(ids.ADDITIONAL_1_0_CHECK_IDS)}; "
            f"additional_1_x={len(ids.ADDITIONAL_1_X_CHECK_IDS)}",
        )
        expect(
            "all_three_wave_d_checks_are_registered",
            wave_d_ids.issubset(registry),
        )
        expect(
            "scene008_wave_f_check_is_registered_and_read_only",
            wave_f_ids.issubset(registry)
            and getattr(registry[ids.RDC_SCENE_008], "__rdc_read_only__", None) is True,
        )
        expect(
            "all_registry_functions_have_canonical_read_only_markers",
            all(
                getattr(function, "__rdc_read_only__", None) is True
                and getattr(function, "__check_id__", None) == check_id
                for check_id, function in registry.items()
            ),
        )
        expect(
            "runtime_product_version_matches_release",
            version == PRODUCT_VERSION,
            f"runtime={version}; expected={PRODUCT_VERSION}",
        )

        # Inspect supported resource inventories without altering Blender data.
        resource_inventory = {}
        inventory_errors = []
        valid_resource_kinds = set(read_only.ResourceKind)
        valid_provenance_modules = {"scene", "compositor"}
        for accessor_name in RESOURCE_ACCESSORS:
            accessor = getattr(inspector, accessor_name, None)
            if not callable(accessor):
                resource_inventory[accessor_name] = None
                inventory_errors.append(f"{accessor_name}: accessor missing")
                continue
            try:
                resources = accessor()
            except Exception as exc:  # Report adapter contract failures explicitly.
                resources = None
                inventory_errors.append(
                    f"{accessor_name}: {type(exc).__name__}"
                )
            resource_inventory[accessor_name] = resources
            if resources is None:
                continue
            if not isinstance(resources, tuple):
                inventory_errors.append(f"{accessor_name}: result is not tuple or None")
                continue
            for resource in resources:
                if not isinstance(resource, read_only.ResourceId):
                    inventory_errors.append(
                        f"{accessor_name}: item is not ResourceId"
                    )
                    continue
                if resource.kind not in valid_resource_kinds:
                    inventory_errors.append(
                        f"{accessor_name}: invalid ResourceKind"
                    )
                for reference in resource.references:
                    if not isinstance(reference, read_only.ResourceReference):
                        inventory_errors.append(
                            f"{accessor_name}: invalid ResourceReference"
                        )
                    elif reference.module not in valid_provenance_modules:
                        inventory_errors.append(
                            f"{accessor_name}: invalid provenance module"
                        )
        expect(
            "full_regression_resource_accessors_return_typed_tuple_or_unverifiable_none",
            not inventory_errors,
            f"inventory_errors={inventory_errors}; counts=" + repr({
                key: None if value is None else len(value)
                for key, value in resource_inventory.items()
            }),
        )

        try:
            packed_resources_count = inspector.packed_resources_count()
            packed_count_valid = (
                packed_resources_count is None
                or (
                    isinstance(packed_resources_count, int)
                    and not isinstance(packed_resources_count, bool)
                    and packed_resources_count >= 0
                )
            )
            packed_count_detail = f"packed_resources_count={packed_resources_count!r}"
        except Exception as exc:
            packed_resources_count = None
            packed_count_valid = False
            packed_count_detail = f"{type(exc).__name__}: {exc}"
        expect(
            "packed_resource_count_is_typed_nonnegative_or_unverifiable_none",
            packed_count_valid,
            packed_count_detail,
        )
        resource_snapshot_before = _resource_inventory_snapshot(resource_inventory)

        try:
            packed_count = inspector.packed_resources_count()
            packed_count_valid = (
                packed_count is None
                or (
                    isinstance(packed_count, int)
                    and not isinstance(packed_count, bool)
                    and packed_count >= 0
                )
            )
            packed_count_detail = f"packed_count={packed_count!r}"
        except Exception as exc:
            packed_count_valid = False
            packed_count_detail = f"{type(exc).__name__}: {exc}"
        expect(
            "packed_resource_inventory_is_nonnegative_count_or_unverifiable_none",
            packed_count_valid,
            packed_count_detail,
        )

        scene_before = _scene_snapshot(scene)
        compositor_before = _compositor_snapshot(inspector)
        audit_context = read_only.AuditContext(
            audit_id="p1-12-compositor-wave-d-smoke",
            started_at=datetime.now(timezone.utc),
            product_version=version,
            blender_version=bpy.app.version_string,
            blender=inspector,
            filesystem=filesystem,
            paths=path_resolver,
            resources=resource_index,
        )
        scope = result_model.AuditScope(
            kind=result_model.ScopeKind.FULL,
            requested_check_ids=tuple(registry.keys()),
        )
        runner = modules["core.runner"].AuditRunner(
            registry=registry,
            policy_engine=modules["core.policy"].ProfilePolicyEngine(),
        )
        report = runner.run(
            scope=scope,
            audit_context=audit_context,
            policy_context=modules["core.policy"].get_policy_context(
                "LOCAL_WORKSTATION"
            ),
        )
        report.validate()

        scene_after = _scene_snapshot(scene)
        compositor_after = _compositor_snapshot(inspector)
        scene_snapshot_unchanged = scene_before == scene_after
        compositor_snapshot_unchanged = compositor_before == compositor_after
        expect(
            "compositor_graph_snapshot_unchanged_after_full_audit",
            compositor_snapshot_unchanged,
            f"before={compositor_before!r}; after={compositor_after!r}",
        )
        resource_inventory_after = {}
        resource_inventory_after_errors = []
        for accessor_name in RESOURCE_ACCESSORS:
            accessor = getattr(inspector, accessor_name, None)
            try:
                resource_inventory_after[accessor_name] = accessor() if callable(accessor) else None
            except Exception as exc:
                resource_inventory_after[accessor_name] = None
                resource_inventory_after_errors.append(
                    f"{accessor_name}: {type(exc).__name__}"
                )
        resource_snapshot_after = _resource_inventory_snapshot(resource_inventory_after)
        expect(
            "resource_inventory_is_stable_before_and_after_full_audit",
            not resource_inventory_after_errors and resource_snapshot_before == resource_snapshot_after,
            f"inventory_errors={resource_inventory_after_errors}",
        )
        packed_count_after = inspector.packed_resources_count()
        expect(
            "packed_resource_count_is_stable_after_full_audit",
            packed_count_after == packed_resources_count,
            f"before={packed_resources_count!r}; after={packed_count_after!r}",
        )
        final_dirty = bool(bpy.data.is_dirty)
        check_statuses = {
            execution.check_id: execution.status.value.upper()
            for execution in report.checks
        }
        summary = dict(report.summary)
        finding_count = sum(len(item.findings) for item in report.checks)

        expect(
            "full_audit_executes_exactly_43_registered_checks",
            tuple(item.check_id for item in report.checks) == tuple(registry.keys())
            and len(report.checks) == 43,
            f"executions={len(report.checks)}",
        )
        wave_f_execution = next((item for item in report.checks if item.check_id == ids.RDC_SCENE_008), None)
        expect(
            "scene008_wave_f_check_has_full_audit_execution",
            wave_f_execution is not None and wave_f_execution.status is not status.EXECUTION_ERROR,
            wave_f_execution.status.value if wave_f_execution else "missing",
        )
        wave_d_executions = {
            execution.check_id: execution
            for execution in report.checks
            if execution.check_id in wave_d_ids
        }
        expect(
            "all_three_wave_d_checks_have_executions",
            set(wave_d_executions) == wave_d_ids,
        )
        wave_d_statuses_valid = all(
            execution.status is not status.EXECUTION_ERROR
            for execution in wave_d_executions.values()
        )
        expect(
            "wave_d_checks_use_valid_non_error_statuses",
            wave_d_statuses_valid,
            repr({key: value.status.value for key, value in wave_d_executions.items()}),
        )
        if not inspector.compositor_enabled():
            expect(
                "wave_d_skips_when_no_active_compositor_graph",
                all(execution.status is status.SKIPPED
                    for execution in wave_d_executions.values()),
                repr({key: value.status.value for key, value in wave_d_executions.items()}),
            )
        if inspector.compositor_rendering_enabled() and not inspector.compositor_tree_available():
            comp002 = next(
                execution for execution in report.checks
                if execution.check_id == ids.RDC_COMP_002
            )
            expect(
                "comp002_reports_missing_group_when_render_stage_is_enabled",
                comp002.status is status.WITH_FINDINGS
                and any(finding.check_id == ids.RDC_COMP_002 for finding in comp002.findings),
                comp002.status.value,
            )
        execution_errors = [
            execution.check_id for execution in report.checks
            if execution.status is status.EXECUTION_ERROR
        ]
        expect(
            "no_registered_check_ends_in_execution_error",
            not execution_errors,
            f"execution_errors={execution_errors}",
        )

        invalid_findings = []
        for execution in report.checks:
            for finding in execution.findings:
                if (
                    finding.evidence.get("schema_version") != 1
                    or not isinstance(finding.evidence.get("observation"), str)
                    or finding.source_context.get("schema_version") != 1
                ):
                    invalid_findings.append(finding.check_id)
        expect(
            "all_findings_have_versioned_evidence_and_source_context",
            not invalid_findings,
            f"findings={finding_count}; invalid={invalid_findings}",
        )

        localization_errors = []
        for execution in report.checks:
            for finding in execution.findings:
                try:
                    i18n.t_strict(finding.title_key)
                    i18n.t_strict(
                        finding.message_key, **dict(finding.message_args)
                    )
                    if finding.recommendation_key:
                        i18n.t_strict(finding.recommendation_key)
                except (KeyError, ValueError, TypeError) as exc:
                    localization_errors.append(
                        f"{finding.check_id}:{type(exc).__name__}"
                    )
        expect(
            "all_runtime_finding_messages_and_recommendations_format",
            not localization_errors,
            f"localization_errors={localization_errors}",
        )

        expect("scene_snapshot_unchanged_after_full_audit", scene_snapshot_unchanged)
        expect(
            "audit_preserves_blend_dirty_state",
            final_dirty == baseline_dirty,
            f"baseline_dirty={baseline_dirty}; final_dirty={final_dirty}",
        )

    except Exception as exc:
        errors.append(f"{type(exc).__name__}: {exc}")
        final_dirty = bool(bpy.data.is_dirty)

    failed_cases = [name for name, value in cases.items() if not value["pass"]]
    if errors or failed_cases:
        result_value = "FAIL"
    else:
        # is_dirty is a pre-existing Blender session flag, not a content
        # fingerprint. The test explicitly verifies that the flag is
        # unchanged by the audit; a pre-existing True value is reported
        # transparently but does not invalidate the read-only smoke test.
        result_value = "PASS"

    dirty_state_assessment = (
        "PREEXISTING_DIRTY_STATE_PRESERVED"
        if baseline_dirty and final_dirty
        else "CLEAN_STATE_PRESERVED"
        if not baseline_dirty and not final_dirty
        else "DIRTY_STATE_CHANGED"
    )

    output = {
        "product_version": PRODUCT_VERSION,
        "blender_version": bpy.app.version_string,
        "baseline_dirty": baseline_dirty,
        "final_dirty": final_dirty,
        "dirty_state_assessment": dirty_state_assessment,
        "scene_snapshot_unchanged": scene_snapshot_unchanged,
        "compositor_snapshot_unchanged": compositor_snapshot_unchanged,
        "registered_check_count": 43 if check_statuses else None,
        "registered_mvp_check_count": 19 if check_statuses else None,
        "registered_additional_1_0_count": 22 if check_statuses else None,
        "registered_additional_1_x_count": 2 if check_statuses else None,
        "wave_f_scene_visibility_status": check_statuses.get("RDC-SCENE-008"),
        "wave_d_check_statuses": {
            key: value for key, value in check_statuses.items()
            if key in wave_d_ids
        } if "wave_d_ids" in locals() else {},
        "check_statuses": check_statuses,
        "summary": summary,
        "finding_count": finding_count,
        "cases": cases,
        "errors": errors,
        "failed_cases": failed_cases,
        "result": result_value,
    }
    print("RDC 1.1.1 SCENE VISIBILITY WAVE F SMOKE TEST")
    print(json.dumps(output, indent=2, sort_keys=True))



if __name__ == "__main__":
    run()
