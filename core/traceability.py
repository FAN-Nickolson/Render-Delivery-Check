# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Versioned finding evidence and source-context helpers.

The schema deliberately stores only stable, JSON-compatible values. It must
never contain Blender RNA objects, Python object identities, or guessed paths.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

TRACEABILITY_SCHEMA_VERSION = 1

_SOURCE_MODULES = frozenset({
    "project",
    "render_output",
    "scene",
    "compositor",
    "environment",
    "external_dependencies",
})
_SOURCE_MODULE_MARKERS = _SOURCE_MODULES | {"multiple", "unknown"}
_REFERENCE_MODULES = frozenset({"scene", "compositor"})
_REFERENCE_OPTIONAL_FIELDS = frozenset({
    "node_name", "object_name", "resource_detail",
})


def make_evidence(observation_value: str, **facts: Any) -> dict[str, Any]:
    """Create versioned evidence while preserving check-specific facts."""
    if not isinstance(observation_value, str) or not observation_value.strip():
        raise TypeError("evidence observation must be a non-empty string")
    if "schema_version" in facts or "observation" in facts:
        raise ValueError("schema_version and observation are reserved evidence fields")
    return {
        "schema_version": TRACEABILITY_SCHEMA_VERSION,
        "observation": observation_value,
        **facts,
    }


def make_source_context(
    *,
    module: str,
    owner_type: str,
    owner_name: Optional[str] = None,
    property_path: Optional[str] = None,
    modules: Optional[Sequence[str]] = None,
    references: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Create versioned provenance for the inspected owner and references.

    ``module`` describes the origin of the observation, not the diagnostic
    module derived from ``check_id``. External-resource findings use
    ``scene``, ``compositor``, or ``multiple`` and preserve each reference.
    """
    if modules is None:
        modules = (module,) if module in _SOURCE_MODULES else ()
    return {
        "schema_version": TRACEABILITY_SCHEMA_VERSION,
        "module": module,
        "modules": tuple(modules),
        "owner_type": owner_type,
        "owner_name": owner_name,
        "property_path": property_path,
        "references": tuple(dict(reference) for reference in references),
    }


def validate_evidence_payload(value: Mapping[str, Any]) -> None:
    """Validate the stable envelope of a finding's evidence mapping."""
    version = value.get("schema_version")
    if isinstance(version, bool) or version != TRACEABILITY_SCHEMA_VERSION:
        raise ValueError(
            f"evidence.schema_version must be {TRACEABILITY_SCHEMA_VERSION}"
        )
    observation = value.get("observation")
    if not isinstance(observation, str) or not observation.strip():
        raise ValueError("evidence.observation must be a non-empty string")


def validate_source_context_payload(value: Mapping[str, Any]) -> None:
    """Validate source provenance without requiring unavailable identities."""
    expected_keys = {
        "schema_version", "module", "modules", "owner_type",
        "owner_name", "property_path", "references",
    }
    if set(value) != expected_keys:
        missing = expected_keys - set(value)
        unknown = set(value) - expected_keys
        raise ValueError(
            f"source_context keys mismatch; missing={sorted(missing)}, "
            f"unknown={sorted(unknown)}"
        )

    version = value.get("schema_version")
    if isinstance(version, bool) or version != TRACEABILITY_SCHEMA_VERSION:
        raise ValueError(
            f"source_context.schema_version must be {TRACEABILITY_SCHEMA_VERSION}"
        )

    module = value.get("module")
    if not isinstance(module, str) or module not in _SOURCE_MODULE_MARKERS:
        raise ValueError("source_context.module is not a supported provenance module")

    owner_type = value.get("owner_type")
    if not isinstance(owner_type, str) or not owner_type.strip():
        raise ValueError("source_context.owner_type must be a non-empty string")

    owner_name = value.get("owner_name")
    if owner_name is not None and (not isinstance(owner_name, str) or not owner_name.strip()):
        raise ValueError("source_context.owner_name must be a non-empty string or None")

    property_path = value.get("property_path")
    if property_path is not None and (
        not isinstance(property_path, str) or not property_path.strip()
    ):
        raise ValueError("source_context.property_path must be a non-empty string or None")

    modules = value.get("modules")
    if not isinstance(modules, (tuple, list)):
        raise TypeError("source_context.modules must be a sequence")
    for item in modules:
        if not isinstance(item, str) or item not in _SOURCE_MODULES:
            raise ValueError(f"Unsupported source_context module: {item!r}")
    if len(set(modules)) != len(modules):
        raise ValueError("source_context.modules must not contain duplicates")
    if module == "multiple" and len(modules) < 2:
        raise ValueError("source_context.module='multiple' requires at least two modules")
    if module in _SOURCE_MODULES and modules and module not in modules:
        raise ValueError("source_context.module must be represented in modules")
    if module not in {"unknown", "external_dependencies"} and not modules:
        raise ValueError("source_context.modules must identify the source module")

    references = value.get("references")
    if not isinstance(references, (tuple, list)):
        raise TypeError("source_context.references must be a sequence")
    for index, reference in enumerate(references):
        if not isinstance(reference, Mapping):
            raise TypeError(f"source_context.references[{index}] must be a mapping")
        ref_module = reference.get("module")
        if not isinstance(ref_module, str) or ref_module not in _REFERENCE_MODULES:
            raise ValueError(
                f"source_context.references[{index}].module must be scene or compositor"
            )
        for field_name in ("owner_type", "owner_name"):
            field_value = reference.get(field_name)
            if not isinstance(field_value, str) or not field_value.strip():
                raise ValueError(
                    f"source_context.references[{index}].{field_name} must be non-empty"
                )
        unknown = set(reference) - {
            "module", "owner_type", "owner_name", *_REFERENCE_OPTIONAL_FIELDS
        }
        if unknown:
            raise ValueError(
                f"source_context.references[{index}] has unknown fields: {sorted(unknown)}"
            )
        for field_name in _REFERENCE_OPTIONAL_FIELDS:
            field_value = reference.get(field_name)
            if field_value is not None and not isinstance(field_value, str):
                raise TypeError(
                    f"source_context.references[{index}].{field_name} must be str or None"
                )
