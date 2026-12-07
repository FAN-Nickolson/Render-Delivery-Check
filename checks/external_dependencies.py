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


@read_only_check
@mark_check(ids.RDC_EXT_001)
def check_missing_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-001: Detect missing image files."""
    images = ctx.blender.used_images()
    findings = []

    # Deduplicate by normalized resolved path, not by Image datablock name.
    # A single file can be referenced by several materials/objects or by both
    # the scene and compositor; it must produce one finding with all contexts.
    missing_by_path = {}
    for img in images:
        if not img.file_path:
            continue

        resolved_path = ctx.paths.resolve(img.file_path)
        if not resolved_path:
            continue  # Unresolved-path semantics are handled by P1-4.

        identity = os.path.normcase(os.path.normpath(resolved_path))
        if ctx.filesystem.exists(resolved_path):
            continue

        entry = missing_by_path.setdefault(
            identity,
            {
                "path": img.file_path,
                "resolved_path": resolved_path,
                "names": [],
                "references": [],
            },
        )
        if img.name not in entry["names"]:
            entry["names"].append(img.name)
        for reference in getattr(img, "references", ()):
            if reference not in entry["references"]:
                entry["references"].append(reference)

    for entry in missing_by_path.values():
        references = entry["references"]
        modules = sorted({reference.module for reference in references})
        # Preserve the explicit compositor ownership signal required by the
        # catalog when a resource is referenced by compositor nodes.
        source_module = (
            "compositor" if "compositor" in modules
            else (modules[0] if len(modules) == 1 else "multiple")
        )
        source_context = {
            "module": source_module,
            "modules": modules,
            "references": [
                {
                    "module": reference.module,
                    "owner_type": reference.owner_type,
                    "owner_name": reference.owner_name,
                    "node_name": reference.node_name,
                    "object_name": reference.object_name,
                }
                for reference in references
            ],
        }
        names = entry["names"]
        findings.append(
            DiagnosticFinding(
                check_id=ids.RDC_EXT_001,
                title_key="ext.image.missing.title",
                message_key="ext.image.missing.message",
                message_args={
                    "name": names[0] if names else "<unnamed image>",
                    "path": entry["path"],
                },
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                datablock=names[0] if names else None,
                file_path=entry["path"],
                source_context=source_context,
                evidence={
                    "image_datablocks": names,
                    "reference_count": len(references),
                    "resolved_path_identity": entry["resolved_path"],
                },
                recommendation_key="recommendation.restore_resource",
            )
        )

    if findings:
        return CheckOutcome.with_findings(findings)
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_EXT_002)
def check_packed_images(ctx: CheckContext) -> CheckOutcome:
    """EXT-002: Report packed resources state."""
    count = ctx.blender.packed_images_count()

    if count > 0:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_EXT_002,
                title_key="ext.packed.title",
                message_key="ext.packed.message",
                message_args={"count": count},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                evidence={"packed_count": count},
            )
        ])
    return CheckOutcome.passed()
