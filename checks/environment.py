# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Environment checks (ENV-*)."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping

from ..core import ids
from ..core.confidence import Confidence
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context


@read_only_check
@mark_check(ids.RDC_ENV_001)
def check_blender_version(ctx: CheckContext) -> CheckOutcome:
    """ENV-001: Report the Blender version used to save the project."""
    version = ctx.blender.file_version()
    filepath = ctx.blender.project_filepath()

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_ENV_001,
            title_key="env.version.title",
            message_key="env.version.message",
            message_args={"version": version},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="blend_file_header",
                owner_name=os.path.basename(filepath) if filepath else None,
                property_path="bpy.data.version",
            ),
            evidence=make_evidence(
                "blend_file_version_observed",
                file_version=version,
                project_filepath_available=bool(filepath),
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_ENV_002)
def check_local_render_engine_availability(ctx: CheckContext) -> CheckOutcome:
    """ENV-002: Check whether the configured engine is available locally."""
    configured = ctx.blender.render_engine()
    getter = getattr(ctx.blender, "available_render_engines", None)
    available_engines = getter() if callable(getter) else None
    valid_engine_registry = (
        isinstance(available_engines, (tuple, list, set, frozenset))
        and all(isinstance(item, str) and item.strip() for item in available_engines)
    )
    if (
        not isinstance(configured, str) or not configured.strip()
        or not valid_engine_registry
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_002,
            title_key="env.engine.unverifiable.title",
            message_key="env.engine.unverifiable.message",
            message_args={"engine": configured},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="render_engine_registry",
                owner_name=None,
                property_path="bpy.app.render_engines and Scene.render.engine",
            ),
            evidence=make_evidence(
                "local_render_engine_availability_unverifiable",
                configured_engine=configured,
                local_engine_registry_available=False,
                target_machine_availability="not_assessed",
            ),
            recommendation_key="recommendation.verify_render_engine",
        )
        return CheckOutcome.unverifiable([finding])

    available = configured in set(available_engines)
    if available:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_ENV_002,
                title_key="env.engine.available.title",
                message_key="env.engine.available.message",
                message_args={"engine": configured},
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                source_context=make_source_context(
                    module="environment",
                    owner_type="render_engine_registry",
                    owner_name=None,
                    property_path="RenderSettings.engine",
                ),
                evidence=make_evidence(
                    "configured_render_engine_available_locally",
                    configured_engine=configured,
                    locally_available=True,
                    available_engine_count=len(set(available_engines)),
                    target_machine_availability="not_assessed",
                ),
            )
        ])

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_ENV_002,
            title_key="env.engine.missing.title",
            message_key="env.engine.missing.message",
            message_args={"engine": configured},
            default_severity=Severity.ERROR,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="render_engine_registry",
                owner_name=None,
                property_path="RenderSettings.engine",
            ),
            evidence=make_evidence(
                "configured_render_engine_not_available_locally",
                configured_engine=configured,
                locally_available=False,
                available_engine_count=len(set(available_engines)),
                target_machine_availability="not_assessed",
            ),
            recommendation_key="recommendation.verify_render_engine",
        )
    ])


def _is_finite_number(value) -> bool:
    """Return whether value is a finite real scalar without leaking conversion errors."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


@read_only_check
@mark_check(ids.RDC_ENV_003)
def check_ocio_configuration(ctx: CheckContext) -> CheckOutcome:
    """ENV-003: Inspect locally observable OCIO override configuration."""
    getter = getattr(ctx.blender, "ocio_configuration_context", None)
    context = getter() if callable(getter) else None
    if not isinstance(context, Mapping):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.unverifiable.title",
            message_key="env.ocio.not_exposed.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_runtime_configuration",
                owner_name=None,
                property_path="bpy.app.ocio and process_environment.BLENDER_OCIO/OCIO",
            ),
            evidence=make_evidence(
                "ocio_active_configuration_source_unverifiable",
                context_readable=False,
                active_configuration_source_exposed=False,
                target_configuration_availability="not_assessed",
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.unverifiable([finding])

    variable = context.get("override_variable")
    raw_path = context.get("override_path")
    library_supported = context.get("ocio_library_supported")
    library_version = context.get("ocio_library_version")
    configured_variables = context.get("configured_variables", ())
    if not isinstance(configured_variables, (tuple, list)):
        configured_variables = ()
    configured_variables = tuple(
        name for name in configured_variables
        if isinstance(name, str) and name in {"BLENDER_OCIO", "OCIO"}
    )
    if not isinstance(variable, str) or variable not in {"BLENDER_OCIO", "OCIO"}:
        variable = None
    if not isinstance(raw_path, str):
        raw_path = None

    base_evidence = {
        "configured_override_variables": configured_variables,
        "selected_override_variable": variable if variable in {"BLENDER_OCIO", "OCIO"} else None,
        "ocio_library_supported": library_supported if isinstance(library_supported, bool) else None,
        "ocio_library_version": library_version if isinstance(library_version, str) else None,
        "active_configuration_source_exposed": context.get("active_configuration_source_exposed") is True,
        "active_configuration_path_exposed": isinstance(context.get("loaded_config_path"), str) and bool(context.get("loaded_config_path")),
        "loaded_config_source": context.get("loaded_config_source") if isinstance(context.get("loaded_config_source"), str) else None,
        "loaded_config_failed": context.get("loaded_config_failed") if isinstance(context.get("loaded_config_failed"), bool) else None,
        "loaded_config_missing_identifiers": context.get("loaded_config_missing_identifiers") if isinstance(context.get("loaded_config_missing_identifiers"), bool) else None,
        "target_configuration_availability": "not_assessed",
    }

    loaded_source = context.get("loaded_config_source")
    loaded_path = context.get("loaded_config_path")
    loaded_failed = context.get("loaded_config_failed") is True
    loaded_missing_identifiers = context.get("loaded_config_missing_identifiers") is True
    if loaded_source == "BLENDER" and not loaded_failed and not loaded_missing_identifiers:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.loaded_bundled.title",
            message_key="env.ocio.loaded_bundled.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="loaded_ocio_configuration",
                owner_name="BLENDER",
                property_path="bpy.data.colorspace.ocio_config_source",
            ),
            evidence=make_evidence(
                "blender_bundled_ocio_configuration_reported_locally",
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.with_findings([finding])

    if loaded_source == "FALLBACK" or loaded_failed or loaded_missing_identifiers:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.loaded_fallback.title",
            message_key="env.ocio.loaded_fallback.message",
            message_args={"source": loaded_source or "unknown"},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH if loaded_source == "FALLBACK" or loaded_failed else Confidence.MEDIUM,
            source_context=make_source_context(
                module="environment",
                owner_type="loaded_ocio_configuration",
                owner_name=loaded_source if isinstance(loaded_source, str) else None,
                property_path="bpy.data.colorspace.ocio_config_source/is_failed_opencolorio_config/is_missing_opencolorio_config",
            ),
            evidence=make_evidence(
                "ocio_configuration_fallback_or_load_problem_observed",
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.with_findings([finding])

    if isinstance(loaded_source, str) and loaded_source in {"BLENDER_OCIO", "OCIO", "PROJECT"}:
        variable = loaded_source
        raw_path = loaded_path if isinstance(loaded_path, str) else None

    if not isinstance(variable, str) or variable not in {"BLENDER_OCIO", "OCIO", "PROJECT"}:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.unverifiable.title",
            message_key="env.ocio.not_exposed.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_runtime_configuration",
                owner_name=None,
                property_path="bpy.app.ocio and process_environment.BLENDER_OCIO/OCIO",
            ),
            evidence=make_evidence(
                "ocio_configuration_source_not_observable",
                explicit_environment_override_detected=False,
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.unverifiable([finding])

    if isinstance(raw_path, str) and raw_path.startswith("ocio://"):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.loaded_uri.title",
            message_key="env.ocio.loaded_uri.message",
            message_args={"source": variable},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH if base_evidence["active_configuration_source_exposed"] else Confidence.MEDIUM,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_uri",
                owner_name=variable,
                property_path="bpy.data.colorspace.ocio_config_path",
            ),
            evidence=make_evidence(
                "ocio_configuration_uri_observed",
                configured_source=variable,
                configuration_uri=True,
                local_filesystem_probe_performed=False,
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.with_findings([finding])

    if not isinstance(raw_path, str) or not raw_path.strip():
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.unverifiable.title",
            message_key="env.ocio.override_unverifiable.message",
            message_args={"variable": variable, "state": "empty_or_invalid_path"},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_override",
                owner_name=variable,
                property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
            ),
            evidence=make_evidence(
                "ocio_override_candidate_path_invalid",
                explicit_environment_override_detected=True,
                path_resolution_status="invalid",
                local_path_state="unverifiable",
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.unverifiable([finding])

    try:
        resolution = ctx.paths.resolve_detailed(raw_path)
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        resolution = None

    resolution_status = getattr(resolution, "status", None) if resolution is not None else None
    resolution_status_value = getattr(resolution_status, "value", resolution_status)
    if resolution is None or resolution_status_value != "resolved":
        status_value = resolution_status_value if isinstance(resolution_status_value, str) else "unverifiable"
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.unverifiable.title",
            message_key="env.ocio.override_unverifiable.message",
            message_args={"variable": variable, "state": status_value},
            default_severity=Severity.WARNING,
            confidence=Confidence.MEDIUM,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_override",
                owner_name=variable,
                property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
            ),
            evidence=make_evidence(
                "ocio_override_candidate_path_unresolved",
                explicit_environment_override_detected=True,
                path_resolution_status=status_value,
                local_path_state="unverifiable",
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.unverifiable([finding])

    resolved_path = getattr(resolution, "resolved_path", None)
    if not isinstance(resolved_path, str) or not resolved_path:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.unverifiable.title",
            message_key="env.ocio.override_unverifiable.message",
            message_args={"variable": variable, "state": "resolved_path_unavailable"},
            default_severity=Severity.WARNING,
            confidence=Confidence.MEDIUM,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_override",
                owner_name=variable,
                property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
            ),
            evidence=make_evidence(
                "ocio_override_candidate_resolution_incomplete",
                explicit_environment_override_detected=True,
                path_resolution_status="resolved_without_path",
                local_path_state="unverifiable",
                **base_evidence,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.unverifiable([finding])

    try:
        observation = ctx.filesystem.inspect_path(resolved_path)
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError):
        observation = None

    state = getattr(getattr(observation, "state", None), "value", "unverifiable")
    object_type = getattr(observation, "object_type", "unknown")
    common = {
        "explicit_environment_override_detected": variable in {"BLENDER_OCIO", "OCIO"},
        "project_ocio_configuration_source": variable == "PROJECT",
        "path_resolution_status": "resolved",
        "local_path_state": state,
        "local_object_type": object_type,
        **base_evidence,
    }

    if state == "present" and object_type == "file":
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.override_present.title",
            message_key="env.ocio.override_present.message",
            message_args={"variable": variable},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_override",
                owner_name=variable,
                property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
            ),
            evidence=make_evidence(
                "ocio_override_candidate_present_locally",
                **common,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.with_findings([finding])

    if state == "missing" or (
        state == "present" and object_type in {"directory", "other"}
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_003,
            title_key="env.ocio.override_missing.title",
            message_key="env.ocio.override_missing.message",
            message_args={"variable": variable, "state": state if state == "missing" else "not_a_regular_file"},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="ocio_configuration_override",
                owner_name=variable,
                property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
            ),
            evidence=make_evidence(
                "ocio_override_candidate_not_available_as_regular_file",
                **common,
                blender_may_fall_back_to_another_valid_configuration=True,
            ),
            recommendation_key="recommendation.verify_ocio_config",
        )
        return CheckOutcome.with_findings([finding])

    finding = DiagnosticFinding(
        check_id=ids.RDC_ENV_003,
        title_key="env.ocio.unverifiable.title",
        message_key="env.ocio.override_unverifiable.message",
        message_args={"variable": variable, "state": state},
        default_severity=Severity.WARNING if state == "access_denied" else Severity.INFORMATION,
        confidence=Confidence.HIGH if state == "access_denied" else Confidence.LOW,
        source_context=make_source_context(
            module="environment",
            owner_type="ocio_configuration_override",
            owner_name=variable,
            property_path=(f"process_environment.{variable}" if variable in {"BLENDER_OCIO", "OCIO"} else "bpy.data.colorspace.ocio_config_path"),
        ),
        evidence=make_evidence(
            "ocio_override_candidate_state_unverifiable",
            **common,
        ),
        recommendation_key="recommendation.verify_ocio_config",
    )
    return CheckOutcome.unverifiable([finding])


@read_only_check
@mark_check(ids.RDC_ENV_004)
def check_platform_context(ctx: CheckContext) -> CheckOutcome:
    """ENV-004: Report local OS/platform context without target inference."""
    getter = getattr(ctx.blender, "platform_context", None)
    context = getter() if callable(getter) else None
    if not isinstance(context, Mapping):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_004,
            title_key="env.platform.unverifiable.title",
            message_key="env.platform.unverifiable.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="runtime_platform",
                owner_name=None,
                property_path="platform.system/platform.release/platform.machine/bpy.app.build_platform",
            ),
            evidence=make_evidence(
                "local_platform_context_unverifiable",
                target_platform_availability="not_assessed",
            ),
            recommendation_key="recommendation.compare_platform_context",
        )
        return CheckOutcome.unverifiable([finding])

    def clean_platform_value(value):
        return value.strip() if isinstance(value, str) and value.strip() else None

    system = clean_platform_value(context.get("operating_system"))
    release = clean_platform_value(context.get("os_release"))
    machine = clean_platform_value(context.get("machine_architecture"))
    build_platform = clean_platform_value(context.get("blender_build_platform"))
    values = (system, release, machine, build_platform)
    available_count = sum(value is not None for value in values)
    if available_count == 0:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_004,
            title_key="env.platform.unverifiable.title",
            message_key="env.platform.unverifiable.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="runtime_platform",
                owner_name=None,
                property_path="platform.system/platform.release/platform.machine/bpy.app.build_platform",
            ),
            evidence=make_evidence(
                "local_platform_context_unverifiable",
                target_platform_availability="not_assessed",
            ),
            recommendation_key="recommendation.compare_platform_context",
        )
        return CheckOutcome.unverifiable([finding])

    display = "{system} / {release} / {machine}".format(
        system=system or "unavailable",
        release=release or "unavailable",
        machine=machine or "unavailable",
    )
    finding = DiagnosticFinding(
        check_id=ids.RDC_ENV_004,
        title_key="env.platform.context.title",
        message_key="env.platform.context.message",
        message_args={
            "platform": display,
            "build_platform": build_platform or "unavailable",
        },
        default_severity=Severity.INFORMATION,
        confidence=Confidence.HIGH if available_count >= 3 else Confidence.MEDIUM,
        source_context=make_source_context(
            module="environment",
            owner_type="runtime_platform",
            owner_name=None,
            property_path="platform.system/platform.release/platform.machine/bpy.app.build_platform",
        ),
        evidence=make_evidence(
            "local_platform_context_observed",
            operating_system=system,
            os_release=release,
            machine_architecture=machine,
            blender_build_platform=build_platform,
            available_field_count=available_count,
            target_platform_availability="not_assessed",
        ),
        recommendation_key="recommendation.compare_platform_context",
    )
    return CheckOutcome.with_findings([finding])


@read_only_check
@mark_check(ids.RDC_ENV_005)
def check_color_management_settings_context(ctx: CheckContext) -> CheckOutcome:
    """ENV-005: Report configured display/view identifiers and local recognition."""
    getter = getattr(ctx.blender, "color_management_settings_context", None)
    settings = getter() if callable(getter) else None
    required_values = ("display_device", "view_transform", "look", "exposure", "gamma")
    if not isinstance(settings, Mapping) or any(
        key not in settings or settings.get(key) is None for key in required_values
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_005,
            title_key="env.color.unverifiable.title",
            message_key="env.color.unverifiable.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="scene_color_management_settings",
                owner_name=None,
                property_path="Scene.display_settings.display_device/Scene.view_settings",
            ),
            evidence=make_evidence(
                "color_management_settings_context_unverifiable",
                required_fields=required_values,
                target_color_management_availability="not_assessed",
            ),
            recommendation_key="recommendation.review_color_management",
        )
        return CheckOutcome.unverifiable([finding])

    display_device = settings.get("display_device")
    view_transform = settings.get("view_transform")
    look = settings.get("look")
    exposure = settings.get("exposure")
    gamma = settings.get("gamma")

    numeric_values_valid = all(_is_finite_number(value) for value in (exposure, gamma))
    identifiers_valid = all(
        isinstance(value, str) and bool(value.strip())
        for value in (display_device, view_transform, look)
    )
    if not numeric_values_valid or not identifiers_valid:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_005,
            title_key="env.color.unverifiable.title",
            message_key="env.color.unverifiable.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=make_source_context(
                module="environment",
                owner_type="scene_color_management_settings",
                owner_name=None,
                property_path="Scene.display_settings.display_device/Scene.view_settings",
            ),
            evidence=make_evidence(
                "color_management_settings_values_invalid_or_non_finite",
                identifiers_valid=identifiers_valid,
                numeric_values_valid=numeric_values_valid,
                target_color_management_availability="not_assessed",
            ),
            recommendation_key="recommendation.review_color_management",
        )
        return CheckOutcome.unverifiable([finding])

    recognized_fields = {
        "display_device": settings.get("display_device_recognized"),
        "view_transform": settings.get("view_transform_recognized"),
        "look": settings.get("look_recognized"),
    }
    recognized_fields = {
        key: value if isinstance(value, bool) or value is None else None
        for key, value in recognized_fields.items()
    }
    invalid = tuple(name for name, value in recognized_fields.items() if value is False)
    unknown = tuple(name for name, value in recognized_fields.items() if value is None)
    message_args = {
        "display_device": settings["display_device"],
        "view_transform": settings["view_transform"],
        "look": settings["look"],
        "exposure": settings["exposure"],
        "gamma": settings["gamma"],
    }
    evidence_values = {
        "display_device": settings["display_device"],
        "display_device_recognized": recognized_fields["display_device"],
        "display_device_enum_count": settings.get("display_device_enum_count"),
        "view_transform": settings["view_transform"],
        "view_transform_recognized": recognized_fields["view_transform"],
        "view_transform_enum_count": settings.get("view_transform_enum_count"),
        "look": settings["look"],
        "look_recognized": recognized_fields["look"],
        "look_enum_count": settings.get("look_enum_count"),
        "exposure": settings["exposure"],
        "gamma": settings["gamma"],
        "use_curve_mapping": settings.get("use_curve_mapping"),
        "target_color_management_availability": "not_assessed",
    }

    if invalid:
        finding = DiagnosticFinding(
            check_id=ids.RDC_ENV_005,
            title_key="env.color.unrecognized.title",
            message_key="env.color.unrecognized.message",
            message_args={**message_args, "unrecognized": ", ".join(invalid)},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=make_source_context(
                module="environment",
                owner_type="scene_color_management_settings",
                owner_name=None,
                property_path="Scene.display_settings.display_device/Scene.view_settings",
            ),
            evidence=make_evidence(
                "color_management_identifier_not_locally_recognized",
                unrecognized_identifiers=invalid,
                unverified_identifiers=unknown,
                **evidence_values,
            ),
            recommendation_key="recommendation.review_color_management",
        )
        return CheckOutcome.with_findings([finding])

    finding = DiagnosticFinding(
        check_id=ids.RDC_ENV_005,
        title_key="env.color.context.title",
        message_key="env.color.context.message",
        message_args=message_args,
        default_severity=Severity.INFORMATION,
        confidence=Confidence.HIGH if not unknown else Confidence.MEDIUM,
        source_context=make_source_context(
            module="environment",
            owner_type="scene_color_management_settings",
            owner_name=None,
            property_path="Scene.display_settings.display_device/Scene.view_settings",
        ),
        evidence=make_evidence(
            "color_management_settings_context_observed",
            unverified_identifiers=unknown,
            **evidence_values,
        ),
        recommendation_key="recommendation.review_color_management",
    )
    if unknown:
        return CheckOutcome.unverifiable([finding])
    return CheckOutcome.with_findings([finding])
