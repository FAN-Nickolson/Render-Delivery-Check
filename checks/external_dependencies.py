# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""External Dependencies checks (EXT-*)."""

from __future__ import annotations

import os

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, UsageClass, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context
from .path_semantics import inspect_path, resolve_path


def _source_context_for_resources(resources):
    resources = tuple(resources)
    references = [
        reference
        for resource in resources
        for reference in getattr(resource, "references", ())
    ]
    modules = sorted({reference.module for reference in references})
    # Preserve compositor ownership as the primary origin when present;
    # ``modules`` and ``references`` retain every additional source.
    source_module = (
        "compositor" if "compositor" in modules
        else (modules[0] if modules else "unknown")
    )
    names = sorted({
        getattr(resource, "name", "<unnamed resource>")
        for resource in resources
    })
    kinds = {resource.kind.value for resource in resources}
    property_paths = {
        "image": "Image.filepath",
        "image_tile": "Image.tiles",
        "image_sequence": "Image.filepath_from_user",
        "movie": "MovieClip.filepath",
        "sound": "Sound.filepath",
        "font": "VectorFont.filepath",
        "library": "Library.filepath",
        "cache": "CacheFile.filepath / PointCache.filepath / FluidDomainSettings.cache_directory",
        "volume": "Volume.filepath",
    }
    property_path_values = sorted({property_paths[kind] for kind in kinds if kind in property_paths})
    property_path = property_path_values[0] if len(property_path_values) == 1 else None

    return make_source_context(
        module=source_module,
        modules=modules,
        owner_type="external_resource_group",
        owner_name=names[0] if len(names) == 1 else None,
        property_path=property_path,
        references=(
            {
                "module": reference.module,
                "owner_type": reference.owner_type,
                "owner_name": reference.owner_name,
                "node_name": reference.node_name,
                "object_name": reference.object_name,
                "resource_detail": getattr(reference, "resource_detail", None),
            }
            for reference in references
        ),
    )


def _resolution_reason(resolution) -> str:
    reasons = {
        "empty_path": "The resource path is empty.",
        "saved_project_base_unavailable": (
            "The saved project base is unavailable, so the Blender-relative path cannot be resolved."
        ),
        "plain_relative_path_has_no_defined_base": (
            "The path is relative but has no defined base; RDC did not guess the process working directory."
        ),
        "absolute_path_style_not_native_to_current_platform": (
            "The path uses an absolute-path syntax that is not native to the current operating system."
        ),
        "invalid_path_value": "The path value is invalid.",
        "path_normalization_failed": "The path could not be normalized safely.",
    }
    return reasons.get(
        resolution.reason,
        "The path could not be resolved from the available project context.",
    )


def _filesystem_reason(observation) -> str:
    if observation.state is FilesystemState.ACCESS_DENIED:
        return "Filesystem metadata access was explicitly denied."
    if observation.state is FilesystemState.UNVERIFIABLE:
        suffix = (
            f" (OS error code {observation.error_code})"
            if observation.error_code is not None else ""
        )
        return f"Filesystem metadata could not be inspected{suffix}."
    return "Filesystem availability could not be established."


def _resource_availability(
    ctx: CheckContext,
    resources,
    *,
    check_id: str,
    title_key: str,
    message_key: str,
    unverifiable_title_key: str,
    unverifiable_message_key: str,
    resource_label: str,
) -> CheckOutcome:
    """Distinguish confirmed missing resources from unresolved or inaccessible paths."""
    missing_by_path = {}
    wrong_type_by_path = {}
    unverifiable = []

    for resource in resources:
        raw_path = getattr(resource, "file_path", None)
        resolution = resolve_path(ctx.paths, raw_path)
        if resolution.status is not PathResolutionStatus.RESOLVED:
            reference_details = sorted({
                reference.resource_detail
                for reference in getattr(resource, "references", ())
                if getattr(reference, "resource_detail", None)
            })
            reason = (
                "; ".join(reference_details)
                if not raw_path and reference_details
                else _resolution_reason(resolution)
            )
            unverifiable.append({
                "resource": resource,
                "reason": reason,
                "path_resolution_status": resolution.status.value,
                "path_resolution_reason": resolution.reason,
            })
            continue

        resolved_path = resolution.resolved_path
        observation = inspect_path(ctx.filesystem, resolved_path)

        if observation.state is FilesystemState.PRESENT:
            if observation.object_type == "unknown":
                unverifiable.append({
                    "resource": resource,
                    "reason": "The path exists, but its filesystem object type could not be determined.",
                    "resolved_path": resolved_path,
                    "filesystem_state": observation.state.value,
                    "filesystem_reason": "object_type_unavailable",
                })
                continue

            accepted_types = {"file"}
            if resource.kind.value == "cache" and any(
                "cache_path_type=directory" in (reference.resource_detail or "")
                for reference in getattr(resource, "references", ())
            ):
                accepted_types = {"directory"}
            if observation.object_type in accepted_types:
                continue
            identity = os.path.normcase(os.path.normpath(resolved_path))
            entry = wrong_type_by_path.setdefault(
                identity,
                {
                    "path": raw_path,
                    "resolved_path": resolved_path,
                    "object_type": observation.object_type,
                    "resources": [],
                },
            )
            if resource not in entry["resources"]:
                entry["resources"].append(resource)
            continue

        if observation.state is FilesystemState.MISSING:
            identity = os.path.normcase(os.path.normpath(resolved_path))
            entry = missing_by_path.setdefault(
                identity,
                {
                    "path": raw_path,
                    "resolved_path": resolved_path,
                    "resources": [],
                },
            )
            if resource not in entry["resources"]:
                entry["resources"].append(resource)
            continue

        unverifiable.append({
            "resource": resource,
            "reason": _filesystem_reason(observation),
            "resolved_path": resolved_path,
            "filesystem_state": observation.state.value,
            "filesystem_reason": observation.reason,
            "filesystem_error_code": observation.error_code,
        })

    findings = []
    for entry in missing_by_path.values():
        group = entry["resources"]
        names = sorted({getattr(resource, "name", "<unnamed resource>") for resource in group})
        source_context = _source_context_for_resources(group)
        findings.append(
            DiagnosticFinding(
                check_id=check_id,
                title_key=title_key,
                message_key=message_key,
                message_args={
                    "name": names[0] if names else "<unnamed resource>",
                    "path": entry["path"],
                    "resource_label": resource_label,
                },
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                datablock=names[0] if names else None,
                file_path=entry["path"],
                source_context=source_context,
                target_dependency=True,
                evidence=make_evidence(
                    "external_resource_missing",
                    availability_state="missing",
                    resource_names=names,
                    **({"image_datablocks": names}
                       if all(resource.kind.value in {"image", "image_tile"}
                              for resource in group) else {}),
                    resource_kinds=sorted({resource.kind.value for resource in group}),
                    reference_count=len(source_context["references"]),
                    resolved_path_identity=entry["resolved_path"],
                ),
                recommendation_key="recommendation.restore_resource",
            )
        )

    for entry in wrong_type_by_path.values():
        group = entry["resources"]
        names = sorted({getattr(resource, "name", "<unnamed resource>") for resource in group})
        source_context = _source_context_for_resources(group)
        findings.append(
            DiagnosticFinding(
                check_id=check_id,
                title_key="ext.resource.not_file.title",
                message_key="ext.resource.not_file.message",
                message_args={
                    "name": names[0] if names else "<unnamed resource>",
                    "path": entry["path"],
                    "resource_label": resource_label,
                    "object_type": entry["object_type"],
                },
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                datablock=names[0] if names else None,
                file_path=entry["path"],
                source_context=source_context,
                target_dependency=True,
                evidence=make_evidence(
                    "external_resource_wrong_object_type",
                    availability_state="wrong_type",
                    observed_object_type=entry["object_type"],
                    resource_names=names,
                    resolved_path_identity=entry["resolved_path"],
                ),
                recommendation_key="recommendation.restore_resource",
            )
        )

    for entry in unverifiable:
        resource = entry["resource"]
        source_context = _source_context_for_resources((resource,))
        raw_path = getattr(resource, "file_path", None)
        findings.append(
            DiagnosticFinding(
                check_id=check_id,
                title_key=unverifiable_title_key,
                message_key=unverifiable_message_key,
                message_args={
                    "name": getattr(resource, "name", "<unnamed resource>"),
                    "reason": entry["reason"],
                    "path": raw_path or "<no path>",
                },
                default_severity=Severity.WARNING,
                confidence=Confidence.LOW,
                datablock=getattr(resource, "name", None),
                file_path=raw_path,
                source_context=source_context,
                target_dependency=True,
                evidence=make_evidence(
                    "external_resource_availability_unverifiable",
                    availability_state="unverifiable",
                    resource_kind=resource.kind.value,
                    unverifiable_reason=entry["reason"],
                    path_resolution_status=entry.get("path_resolution_status"),
                    path_resolution_reason=entry.get("path_resolution_reason"),
                    filesystem_state=entry.get("filesystem_state"),
                    filesystem_reason=entry.get("filesystem_reason"),
                    filesystem_error_code=entry.get("filesystem_error_code"),
                    resolved_path=entry.get("resolved_path"),
                ),
                recommendation_key="recommendation.verify_resource_path",
            )
        )

    if unverifiable:
        return CheckOutcome.unverifiable(findings)
    if findings:
        return CheckOutcome.with_findings(findings)
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_EXT_001)
def check_missing_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-001: Detect missing ordinary images and external UDIM tiles."""
    images = list(ctx.blender.used_images())
    tiled_images = getattr(ctx.blender, "tiled_images", None)
    if callable(tiled_images):
        images.extend(tiled_images())
    return _resource_availability(
        ctx,
        images,
        check_id=ids.RDC_EXT_001,
        title_key="ext.image.missing.title",
        message_key="ext.image.missing.message",
        unverifiable_title_key="ext.image.unverifiable.title",
        unverifiable_message_key="ext.image.unverifiable.message",
        resource_label="image file or UDIM tile",
    )


@read_only_check
@mark_check(ids.RDC_EXT_002)
def check_linked_library_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-002: Inspect active linked libraries without guessing unknown usage."""
    getter = getattr(ctx.blender, "libraries", None)
    if not callable(getter):
        resources = None
    else:
        resources = getter()

    if resources is None:
        finding = DiagnosticFinding(
            check_id=ids.RDC_EXT_002,
            title_key="ext.library.unverifiable.title",
            message_key="ext.library.unverifiable.message",
            message_args={"name": "Linked libraries", "reason": "Library inventory could not be read."},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="external_dependencies",
                owner_type="linked_library_inventory",
                owner_name=None,
                property_path="bpy.data.libraries",
            ),
            evidence=make_evidence(
                "linked_library_inventory_unverifiable",
                inventory_available=False,
                inventory_read_failed=True,
            ),
            recommendation_key="recommendation.verify_resource_path",
        )
        return CheckOutcome.unverifiable([finding])

    active_resources = []
    unknown_resources = []
    for resource in resources:
        try:
            usage = ctx.resources.classify(resource)
        except Exception:
            usage = UsageClass.UNKNOWN
        if not isinstance(usage, UsageClass):
            usage = UsageClass.UNKNOWN
        if usage in {UsageClass.ACTIVE, UsageClass.INDIRECT}:
            active_resources.append(resource)
        elif usage is UsageClass.UNKNOWN:
            unknown_resources.append(resource)
        # INACTIVE and UNUSED libraries do not block delivery of the active
        # scene. Their classification remains visible in EXT-004.

    availability_outcome = _resource_availability(
        ctx,
        active_resources,
        check_id=ids.RDC_EXT_002,
        title_key="ext.library.missing.title",
        message_key="ext.library.missing.message",
        unverifiable_title_key="ext.library.unverifiable.title",
        unverifiable_message_key="ext.library.unverifiable.message",
        resource_label="linked Blender library",
    )

    if not unknown_resources:
        return availability_outcome

    unknown_findings = []
    for resource in unknown_resources:
        source_context = _source_context_for_resources((resource,))
        unknown_findings.append(
            DiagnosticFinding(
                check_id=ids.RDC_EXT_002,
                title_key="ext.library.unverifiable.title",
                message_key="ext.library.unverifiable.message",
                message_args={
                    "name": resource.name,
                    "reason": "Library usage could not be classified within the supported scene-reference scope.",
                },
                default_severity=Severity.WARNING,
                confidence=Confidence.LOW,
                datablock=resource.name,
                file_path=resource.file_path,
                source_context=source_context,
                target_dependency=False,
                evidence=make_evidence(
                    "linked_library_usage_unverifiable",
                    availability_state="not_assessed",
                    usage_class=UsageClass.UNKNOWN.value,
                    usage_scan_complete=bool(resource.usage_scan_complete),
                    filesystem_lookup_performed=False,
                ),
                recommendation_key="recommendation.verify_resource_path",
            )
        )

    combined_findings = list(availability_outcome.findings) + unknown_findings
    return CheckOutcome.unverifiable(combined_findings)


@read_only_check
@mark_check(ids.RDC_EXT_004)
def check_dependency_usage_classification(ctx: CheckContext) -> CheckOutcome:
    """EXT-004: Classify supported image and linked-library usage conservatively."""
    getter = getattr(ctx.blender, "dependency_inventory", None)
    if not callable(getter):
        finding = DiagnosticFinding(
            check_id=ids.RDC_EXT_004,
            title_key="ext.usage.unverifiable.title",
            message_key="ext.usage.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="external_dependencies",
                owner_type="dependency_usage_inventory",
                owner_name=None,
                property_path="supported scene resource references",
            ),
            evidence=make_evidence(
                "dependency_usage_inventory_unverifiable",
                inventory_available=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    inventory = getter()
    if inventory is None:
        finding = DiagnosticFinding(
            check_id=ids.RDC_EXT_004,
            title_key="ext.usage.unverifiable.title",
            message_key="ext.usage.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="external_dependencies",
                owner_type="dependency_usage_inventory",
                owner_name=None,
                property_path="bpy.data.images / bpy.data.libraries / supported scene references",
            ),
            evidence=make_evidence(
                "dependency_usage_inventory_unverifiable",
                inventory_available=False,
                inventory_read_failed=True,
            ),
            recommendation_key="recommendation.verify_resource_path",
        )
        return CheckOutcome.unverifiable([finding])

    resources = tuple(inventory)
    if not resources:
        return CheckOutcome.passed()

    counts = {usage.value: 0 for usage in UsageClass}
    details = []
    source_refs = []
    source_modules = set()
    unknown_scan_count = 0

    for resource in resources:
        try:
            usage = ctx.resources.classify(resource)
            if not isinstance(usage, UsageClass):
                usage = UsageClass.UNKNOWN
        except Exception:
            usage = UsageClass.UNKNOWN
        counts[usage.value] += 1
        if not getattr(resource, "usage_scan_complete", True):
            unknown_scan_count += 1
        details.append({
            "name": resource.name,
            "kind": resource.kind.value,
            "usage_class": usage.value,
            "reference_count": len(resource.references),
            "usage_scan_complete": bool(getattr(resource, "usage_scan_complete", True)),
        })
        for reference in resource.references:
            source_refs.append({
                "module": reference.module,
                "owner_type": reference.owner_type,
                "owner_name": reference.owner_name,
                "node_name": reference.node_name,
                "object_name": reference.object_name,
                "resource_detail": reference.resource_detail,
            })
            source_modules.add(reference.module)

    source_module = (
        "multiple" if len(source_modules) > 1
        else (next(iter(source_modules)) if source_modules else "external_dependencies")
    )
    finding = DiagnosticFinding(
        check_id=ids.RDC_EXT_004,
        title_key="ext.usage.summary.title",
        message_key="ext.usage.summary.message",
        message_args={
            "resource_count": len(resources),
            "active_count": counts[UsageClass.ACTIVE.value],
            "indirect_count": counts[UsageClass.INDIRECT.value],
            "inactive_count": counts[UsageClass.INACTIVE.value],
            "unused_count": counts[UsageClass.UNUSED.value],
            "unknown_count": counts[UsageClass.UNKNOWN.value],
        },
        default_severity=Severity.INFORMATION,
        confidence=Confidence.MEDIUM,
        source_context=make_source_context(
            module=source_module,
            modules=tuple(sorted(source_modules)),
            owner_type="dependency_usage_inventory",
            owner_name=None,
            property_path="supported direct scene image references and linked library users",
            references=source_refs,
        ),
        target_dependency=bool(
            counts[UsageClass.ACTIVE.value] or counts[UsageClass.INDIRECT.value]
        ),
        evidence=make_evidence(
            "supported_dependency_usage_classified",
            analysis_scope=(
                "All scenes; direct material/world/compositor image references and "
                "direct linked datablock users. Nested node groups, Geometry Nodes, "
                "and unsupported dependency graphs are not traversed."
            ),
            resource_count=len(resources),
            usage_class_counts=counts,
            usage_scan_incomplete_count=unknown_scan_count,
            resources=details,
        ),
    )
    if counts[UsageClass.UNKNOWN.value] or unknown_scan_count:
        return CheckOutcome.unverifiable([finding])
    return CheckOutcome.with_findings([finding])


@read_only_check
@mark_check(ids.RDC_EXT_005)
def check_movie_clip_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-005: Check MovieClip datablocks referenced by the active scene."""
    return _resource_availability(
        ctx,
        ctx.blender.movie_clips(),
        check_id=ids.RDC_EXT_005,
        title_key="ext.movie_clip.missing.title",
        message_key="ext.movie_clip.missing.message",
        unverifiable_title_key="ext.movie_clip.unverifiable.title",
        unverifiable_message_key="ext.movie_clip.unverifiable.message",
        resource_label="movie clip",
    )


@read_only_check
@mark_check(ids.RDC_EXT_010)
def check_image_sequence_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-010: Check the concrete frame path resolved by each ImageUser."""
    return _resource_availability(
        ctx,
        ctx.blender.image_sequences(),
        check_id=ids.RDC_EXT_010,
        title_key="ext.image_sequence.missing.title",
        message_key="ext.image_sequence.missing.message",
        unverifiable_title_key="ext.image_sequence.unverifiable.title",
        unverifiable_message_key="ext.image_sequence.unverifiable.message",
        resource_label="image sequence frame",
    )


def _unverifiable_resource_inventory(
    *, check_id: str, title_key: str, message_key: str,
    inventory_name: str, property_path: str,
) -> CheckOutcome:
    finding = DiagnosticFinding(
        check_id=check_id,
        title_key=title_key,
        message_key=message_key,
        message_args={"name": inventory_name, "reason": "The supported active-scene inventory could not be read."},
        default_severity=Severity.WARNING,
        confidence=Confidence.LOW,
        source_context=make_source_context(
            module="external_dependencies",
            owner_type="external_resource_inventory",
            owner_name=None,
            property_path=property_path,
        ),
        target_dependency=False,
        evidence=make_evidence(
            "external_resource_inventory_unverifiable",
            resource_inventory=inventory_name,
            inventory_available=False,
            filesystem_lookup_performed=False,
        ),
        recommendation_key="recommendation.verify_resource_path",
    )
    return CheckOutcome.unverifiable([finding])


@read_only_check
@mark_check(ids.RDC_EXT_006)
def check_sound_resource_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-006: Check external sounds referenced by visible Speakers and Sound strips."""
    getter = getattr(ctx.blender, "sounds", None)
    resources = getter() if callable(getter) else None
    if resources is None:
        return _unverifiable_resource_inventory(
            check_id=ids.RDC_EXT_006,
            title_key="ext.sound.unverifiable.title",
            message_key="ext.sound.unverifiable.message",
            inventory_name="active-scene Speaker objects and Sound strips",
            property_path="Speaker.sound / SequenceEditor.strips_all[type=SOUND].sound / Sound.filepath",
        )
    return _resource_availability(
        ctx, resources,
        check_id=ids.RDC_EXT_006,
        title_key="ext.sound.missing.title",
        message_key="ext.sound.missing.message",
        unverifiable_title_key="ext.sound.unverifiable.title",
        unverifiable_message_key="ext.sound.unverifiable.message",
        resource_label="sound file",
    )


@read_only_check
@mark_check(ids.RDC_EXT_007)
def check_font_resource_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-007: Check external fonts used by visible Text objects."""
    getter = getattr(ctx.blender, "fonts", None)
    resources = getter() if callable(getter) else None
    if resources is None:
        return _unverifiable_resource_inventory(
            check_id=ids.RDC_EXT_007,
            title_key="ext.font.unverifiable.title",
            message_key="ext.font.unverifiable.message",
            inventory_name="active-scene text-object fonts",
            property_path="Object(type=FONT).data.font / VectorFont.filepath",
        )
    return _resource_availability(
        ctx, resources,
        check_id=ids.RDC_EXT_007,
        title_key="ext.font.missing.title",
        message_key="ext.font.missing.message",
        unverifiable_title_key="ext.font.unverifiable.title",
        unverifiable_message_key="ext.font.unverifiable.message",
        resource_label="font file",
    )


@read_only_check
@mark_check(ids.RDC_EXT_008)
def check_cache_and_simulation_resource_paths(ctx: CheckContext) -> CheckOutcome:
    """EXT-008: Check selected CacheFile and explicitly baked PointCache paths."""
    getter = getattr(ctx.blender, "caches", None)
    resources = getter() if callable(getter) else None
    if resources is None:
        return _unverifiable_resource_inventory(
            check_id=ids.RDC_EXT_008,
            title_key="ext.cache.unverifiable.title",
            message_key="ext.cache.unverifiable.message",
            inventory_name="active-scene cache and simulation paths",
            property_path="Modifier.cache_file / Constraint.cache_file / PointCache.filepath / FluidDomainSettings.cache_directory",
        )
    return _resource_availability(
        ctx, resources,
        check_id=ids.RDC_EXT_008,
        title_key="ext.cache.missing.title",
        message_key="ext.cache.missing.message",
        unverifiable_title_key="ext.cache.unverifiable.title",
        unverifiable_message_key="ext.cache.unverifiable.message",
        resource_label="cache or simulation resource",
    )


@read_only_check
@mark_check(ids.RDC_EXT_009)
def check_volume_resource_availability(ctx: CheckContext) -> CheckOutcome:
    """EXT-009: Check external Volume files used by visible Volume objects."""
    getter = getattr(ctx.blender, "volumes", None)
    resources = getter() if callable(getter) else None
    if resources is None:
        return _unverifiable_resource_inventory(
            check_id=ids.RDC_EXT_009,
            title_key="ext.volume.unverifiable.title",
            message_key="ext.volume.unverifiable.message",
            inventory_name="active-scene volume objects",
            property_path="Object(type=VOLUME).data.filepath / Volume.filepath",
        )
    return _resource_availability(
        ctx, resources,
        check_id=ids.RDC_EXT_009,
        title_key="ext.volume.missing.title",
        message_key="ext.volume.missing.message",
        unverifiable_title_key="ext.volume.unverifiable.title",
        unverifiable_message_key="ext.volume.unverifiable.message",
        resource_label="volume file",
    )


@read_only_check
@mark_check(ids.RDC_EXT_011)
def check_image_sequence_frame_coverage(ctx: CheckContext) -> CheckOutcome:
    """EXT-011: Check explicitly configured image-sequence frame files."""
    getter = getattr(ctx.blender, "image_sequence_frame_coverage", None)
    resources = getter() if callable(getter) else None
    if resources is None:
        return _unverifiable_resource_inventory(
            check_id=ids.RDC_EXT_011,
            title_key="ext.image_sequence_coverage.unverifiable.title",
            message_key="ext.image_sequence_coverage.unverifiable.message",
            inventory_name="active-scene image sequence frame coverage",
            property_path="Image.filepath / ImageUser.frame_duration / ImageUser.frame_offset",
        )
    return _resource_availability(
        ctx, resources,
        check_id=ids.RDC_EXT_011,
        title_key="ext.image_sequence_coverage.missing.title",
        message_key="ext.image_sequence_coverage.missing.message",
        unverifiable_title_key="ext.image_sequence_coverage.unverifiable.title",
        unverifiable_message_key="ext.image_sequence_coverage.unverifiable.message",
        resource_label="image sequence frame",
    )


@read_only_check
@mark_check(ids.RDC_EXT_003)
def check_packed_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-003: Report supported packed resource datablocks."""
    getter = getattr(ctx.blender, "packed_resources_count", None)
    if not callable(getter):
        getter = getattr(ctx.blender, "packed_images_count", None)
    count = getter() if callable(getter) else None
    if count is None or isinstance(count, bool) or not isinstance(count, int) or count < 0:
        finding = DiagnosticFinding(
            check_id=ids.RDC_EXT_003,
            title_key="ext.packed.unverifiable.title",
            message_key="ext.packed.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="external_dependencies",
                owner_type="packed_resource_inventory",
                owner_name=None,
                property_path="supported packed Images, Sounds, Fonts, Volumes and Libraries",
            ),
            evidence=make_evidence(
                "packed_resource_inventory_unverifiable",
                inventory_available=False,
            ),
            recommendation_key="recommendation.verify_resource_path",
        )
        return CheckOutcome.unverifiable([finding])

    if count > 0:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_EXT_003,
                title_key="ext.packed.title",
                message_key="ext.packed.message",
                message_args={"count": count},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="external_dependencies",
                    owner_type="packed_resource_inventory",
                    owner_name=None,
                    property_path="supported packed Images, Sounds, Fonts, Volumes and Libraries",
                ),
                evidence=make_evidence(
                    "packed_resource_count_observed",
                    packed_count=count,
                    resource_kinds=("image", "sound", "font", "volume", "library"),
                ),
            )
        ])
    return CheckOutcome.passed()
