# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""External Dependencies checks (EXT-*)."""

from __future__ import annotations
import os
from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity


def _source_context_for_resources(resources):
    references = [
        reference
        for resource in resources
        for reference in getattr(resource, "references", ())
    ]
    modules = sorted({reference.module for reference in references})
    source_module = (
        "compositor" if "compositor" in modules
        else (modules[0] if len(modules) == 1 else "multiple")
    )
    return {
        "module": source_module,
        "modules": modules,
        "references": [
            {
                "module": reference.module,
                "owner_type": reference.owner_type,
                "owner_name": reference.owner_name,
                "node_name": reference.node_name,
                "object_name": reference.object_name,
                "resource_detail": getattr(reference, "resource_detail", None),
            }
            for reference in references
        ],
    }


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
    """Check supported resource paths without guessing unresolved bases."""
    missing_by_path = {}
    unverifiable = []

    for resource in resources:
        raw_path = getattr(resource, "file_path", None)
        name = getattr(resource, "name", "<unnamed resource>")
        resolved_path = ctx.paths.resolve(raw_path) if raw_path else None
        if not resolved_path:
            reference_details = sorted({
                reference.resource_detail
                for reference in getattr(resource, "references", ())
                if getattr(reference, "resource_detail", None)
            })
            reason = (
                "; ".join(reference_details)
                if not raw_path and reference_details
                else "The resource path is empty or cannot be resolved from the saved project base."
            )
            unverifiable.append({
                "resource": resource,
                "reason": reason,
            })
            continue

        access_denied = getattr(ctx.filesystem, "metadata_access_denied", None)
        if callable(access_denied) and access_denied(resolved_path):
            unverifiable.append({
                "resource": resource,
                "reason": "Filesystem metadata access was denied.",
                "resolved_path": resolved_path,
            })
            continue

        exists = ctx.filesystem.exists(resolved_path)
        is_file = getattr(ctx.filesystem, "is_file", None)
        if exists and callable(is_file):
            exists = bool(is_file(resolved_path))
        if exists:
            continue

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
                evidence={
                    "resource_names": names,
                    **({"image_datablocks": names}
                       if all(resource.kind.value in {"image", "image_tile"}
                              for resource in group) else {}),
                    "resource_kinds": sorted({resource.kind.value for resource in group}),
                    "reference_count": len(source_context["references"]),
                    "resolved_path_identity": entry["resolved_path"],
                },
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
                evidence={
                    "resource_kind": resource.kind.value,
                    "unverifiable_reason": entry["reason"],
                    "resolved_path": entry.get("resolved_path"),
                },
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
                evidence={"packed_count": count},
            )
        ])
    return CheckOutcome.passed()
