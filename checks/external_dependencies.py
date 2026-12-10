# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""External Dependencies checks (EXT-*)."""

from __future__ import annotations

import os

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, mark_check, read_only_check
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
        "cache": "CacheFile.filepath",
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
            if observation.object_type in {"file", "unknown"}:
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


@read_only_check
@mark_check(ids.RDC_EXT_003)
def check_packed_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-003: Report packed resources state."""
    count = ctx.blender.packed_images_count()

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
                    property_path="Image.packed_files",
                ),
                evidence=make_evidence(
                    "packed_resource_count_observed",
                    packed_count=count,
                ),
            )
        ])
    return CheckOutcome.passed()
