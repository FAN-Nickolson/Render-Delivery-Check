# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Render Output checks (OUT-*)."""

from __future__ import annotations

import os
import ntpath
import math
import re
from collections.abc import Mapping

from ..core import ids
from ..core.confidence import Confidence
from ..core.path_results import FilesystemState, PathResolutionStatus
from ..core.read_only import CheckContext, mark_check, read_only_check
from ..core.result import CheckOutcome, DiagnosticFinding
from ..core.severity import Severity
from ..core.traceability import make_evidence, make_source_context
from .path_semantics import inspect_path, resolve_path


def _output_source(ctx: CheckContext, property_path: str):
    scene_name_getter = getattr(ctx.blender, "active_scene_name", None)
    scene_name = scene_name_getter() if callable(scene_name_getter) else None
    return make_source_context(
        module="render_output",
        owner_type="scene_render_settings",
        owner_name=scene_name,
        property_path=property_path,
    )


@read_only_check
@mark_check(ids.RDC_OUT_001)
def check_output_path_defined(ctx: CheckContext) -> CheckOutcome:
    """OUT-001: Detect an empty or unset render output path."""
    path = ctx.blender.output_path()

    if not path:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_001,
                title_key="out.path.empty.title",
                message_key="out.path.empty.message",
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_path_empty",
                    path_configured=False,
                ),
                recommendation_key="recommendation.set_output_path",
            )
        ])
    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_OUT_002)
def check_output_path_type(ctx: CheckContext) -> CheckOutcome:
    """OUT-002: Identify absolute versus relative output-path config."""
    path = ctx.blender.output_path()
    if not path:
        return CheckOutcome.skipped()

    is_abs = ctx.paths.is_absolute(path)

    if is_abs:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_002,
                title_key="out.path.absolute.title",
                message_key="out.path.absolute.message",
                message_args={"path": path},
                # Policy elevates this to WARNING for Farm/Portable.
                default_severity=Severity.INFORMATION,
                confidence=Confidence.HIGH,
                file_path=path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "absolute_output_path",
                    is_absolute=True,
                    path_style="native_absolute",
                ),
                recommendation_key="recommendation.use_relative",
            )
        ])
    return CheckOutcome.passed()


def _output_dir_unverifiable(
    ctx: CheckContext, path: str, reason: str, evidence: dict
) -> CheckOutcome:
    finding = DiagnosticFinding(
        check_id=ids.RDC_OUT_003,
        title_key="out.dir.unverifiable.title",
        message_key="out.dir.unverifiable.message",
        message_args={"path": path, "reason": reason},
        default_severity=Severity.WARNING,
        confidence=Confidence.LOW,
        file_path=path,
        source_context=_output_source(ctx, "Scene.render.filepath"),
        evidence=make_evidence("output_directory_unverifiable", **evidence),
        recommendation_key="recommendation.verify_resource_path",
    )
    return CheckOutcome.unverifiable([finding])


@read_only_check
@mark_check(ids.RDC_OUT_003)
def check_output_dir_exists(ctx: CheckContext) -> CheckOutcome:
    """OUT-003: Distinguish missing directories from uncheckable metadata."""
    path = ctx.blender.output_path()
    if not path:
        return CheckOutcome.skipped()

    resolution = resolve_path(ctx.paths, path)
    if resolution.status is not PathResolutionStatus.RESOLVED:
        return _output_dir_unverifiable(
            ctx,
            path,
            resolution.reason or resolution.status.value,
            {
                "availability_state": "unverifiable",
                "path_resolution_status": resolution.status.value,
                "path_resolution_reason": resolution.reason,
            },
        )

    resolved_path = resolution.resolved_path
    if path.endswith(("/", "\\")):
        dir_path = resolved_path
    else:
        dir_path = os.path.dirname(resolved_path) or resolved_path

    observation = inspect_path(ctx.filesystem, dir_path)
    if observation.state is FilesystemState.MISSING:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.missing.title",
                message_key="out.dir.missing.message",
                message_args={"path": dir_path},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=dir_path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_directory_missing",
                    availability_state="missing",
                    filesystem_reason=observation.reason,
                    filesystem_error_code=observation.error_code,
                    resolved_path_identity=dir_path,
                ),
                recommendation_key="recommendation.create_directory",
            )
        ])

    if observation.state in {FilesystemState.ACCESS_DENIED, FilesystemState.UNVERIFIABLE}:
        reason = (
            "Filesystem metadata access was explicitly denied."
            if observation.state is FilesystemState.ACCESS_DENIED
            else "Filesystem metadata could not be inspected."
        )
        return _output_dir_unverifiable(
            ctx,
            dir_path,
            reason,
            {
                "filesystem_state": observation.state.value,
                "filesystem_reason": observation.reason,
                "filesystem_error_code": observation.error_code,
                "resolved_path_identity": dir_path,
            },
        )

    if observation.object_type != "directory":
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_003,
                title_key="out.dir.not_directory.title",
                message_key="out.dir.not_directory.message",
                message_args={"path": dir_path, "object_type": observation.object_type},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                file_path=dir_path,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_path_parent_wrong_type",
                    availability_state="wrong_type",
                    observed_object_type=observation.object_type,
                    resolved_path_identity=dir_path,
                ),
                recommendation_key="recommendation.create_directory",
            )
        ])

    return CheckOutcome.passed()


@read_only_check
@mark_check(ids.RDC_OUT_004)
def check_output_format_configuration(ctx: CheckContext) -> CheckOutcome:
    """OUT-004: Report configured output format and core image settings."""
    getter = getattr(ctx.blender, "output_format_settings", None)
    settings = getter() if callable(getter) else None
    required = ("file_format", "color_mode", "color_depth")
    if not isinstance(settings, Mapping) or any(
        not isinstance(settings.get(key), str) or not settings.get(key).strip()
        for key in required
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_004,
            title_key="out.format.unverifiable.title",
            message_key="out.format.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.image_settings"),
            evidence=make_evidence(
                "output_format_settings_unverifiable",
                required_settings_available=False,
                available_setting_names=sorted(
                    str(key) for key in settings
                ) if isinstance(settings, Mapping) else [],
            ),
            recommendation_key="recommendation.verify_output_format",
        )
        return CheckOutcome.unverifiable([finding])

    optional_settings = {
        key: value for key, value in settings.items()
        if key not in required and value is not None
    }
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_OUT_004,
            title_key="out.format.configured.title",
            message_key="out.format.configured.message",
            message_args={
                "file_format": settings["file_format"],
                "color_mode": settings["color_mode"],
                "color_depth": settings["color_depth"],
            },
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.image_settings"),
            evidence=make_evidence(
                "output_format_configuration_observed",
                file_format=settings["file_format"],
                color_mode=settings["color_mode"],
                color_depth=settings["color_depth"],
                optional_format_settings=optional_settings,
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_OUT_009)
def check_format_specific_output_constraints(ctx: CheckContext) -> CheckOutcome:
    """OUT-009: Validate observable media/format and FFmpeg stream constraints."""
    getter = getattr(ctx.blender, "output_format_settings", None)
    settings = getter() if callable(getter) else None
    required = ("media_type", "file_format")
    if not isinstance(settings, Mapping) or any(
        not isinstance(settings.get(key), str) or not settings.get(key).strip()
        for key in required
    ):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_009,
            title_key="out.constraints.unverifiable.title",
            message_key="out.constraints.unverifiable.message",
            message_args={"reason": "media_type_or_file_format_unavailable"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.image_settings.media_type/file_format"),
            evidence=make_evidence(
                "output_format_constraints_unverifiable",
                required_settings_available=False,
                available_setting_names=sorted(str(key) for key in settings) if isinstance(settings, Mapping) else [],
            ),
            recommendation_key="recommendation.verify_output_format_constraints",
        )
        return CheckOutcome.unverifiable([finding])

    media_type = settings["media_type"]
    file_format = settings["file_format"]
    findings = []
    unverifiable = False

    # These pairings follow Blender's explicit media-type/file-format identities.
    expected_formats = {
        "IMAGE": None,
        "MULTI_LAYER_IMAGE": "OPEN_EXR_MULTILAYER",
        "VIDEO": "FFMPEG",
    }
    media_items = settings.get("media_type_enum_items")
    format_items = settings.get("file_format_enum_items")
    if isinstance(media_items, (tuple, list)) and media_type not in media_items:
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_OUT_009,
            title_key="out.constraints.enum_unrecognized.title",
            message_key="out.constraints.enum_unrecognized.message",
            message_args={"setting": "media_type", "value": media_type},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.image_settings.media_type"),
            evidence=make_evidence("output_media_type_not_in_runtime_enum", media_type=media_type, available_values=tuple(media_items)),
            recommendation_key="recommendation.verify_output_format_constraints",
        ))
    elif not isinstance(media_items, (tuple, list)):
        unverifiable = True

    if isinstance(format_items, (tuple, list)) and file_format not in format_items:
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_OUT_009,
            title_key="out.constraints.enum_unrecognized.title",
            message_key="out.constraints.enum_unrecognized.message",
            message_args={"setting": "file_format", "value": file_format},
            default_severity=Severity.WARNING,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.image_settings.file_format"),
            evidence=make_evidence("output_file_format_not_in_runtime_enum", file_format=file_format, available_values=tuple(format_items)),
            recommendation_key="recommendation.verify_output_format_constraints",
        ))
    elif not isinstance(format_items, (tuple, list)):
        unverifiable = True

    if media_type in expected_formats and isinstance(format_items, (tuple, list)) and file_format in format_items:
        expected = expected_formats[media_type]
        mismatch = (
            (media_type == "VIDEO" and file_format != "FFMPEG")
            or (media_type == "MULTI_LAYER_IMAGE" and file_format != "OPEN_EXR_MULTILAYER")
            or (media_type == "IMAGE" and file_format in {"FFMPEG", "OPEN_EXR_MULTILAYER"})
        )
        if mismatch:
            findings.append(DiagnosticFinding(
                check_id=ids.RDC_OUT_009,
                title_key="out.constraints.media_format_mismatch.title",
                message_key="out.constraints.media_format_mismatch.message",
                message_args={"media_type": media_type, "file_format": file_format},
                default_severity=Severity.ERROR,
                confidence=Confidence.HIGH,
                source_context=_output_source(ctx, "Scene.render.image_settings.media_type/file_format"),
                evidence=make_evidence(
                    "output_media_type_file_format_mismatch",
                    media_type=media_type, file_format=file_format,
                    expected_file_format=expected,
                ),
                recommendation_key="recommendation.verify_output_format_constraints",
            ))

    if media_type == "VIDEO" and file_format == "FFMPEG":
        required_video = ("ffmpeg_format", "ffmpeg_codec", "ffmpeg_audio_codec")
        if any(settings.get(key) is None for key in required_video):
            unverifiable = True
        else:
            enum_fields = (
                ("ffmpeg_format", "ffmpeg_format_enum_items"),
                ("ffmpeg_codec", "ffmpeg_codec_enum_items"),
                ("ffmpeg_audio_codec", "ffmpeg_audio_codec_enum_items"),
            )
            for field, enum_key in enum_fields:
                allowed = settings.get(enum_key)
                value = settings.get(field)
                if isinstance(allowed, (tuple, list)) and value not in allowed:
                    findings.append(DiagnosticFinding(
                        check_id=ids.RDC_OUT_009,
                        title_key="out.constraints.enum_unrecognized.title",
                        message_key="out.constraints.enum_unrecognized.message",
                        message_args={"setting": field, "value": str(value)},
                        default_severity=Severity.WARNING,
                        confidence=Confidence.HIGH,
                        source_context=_output_source(ctx, "Scene.render.ffmpeg." + field.removeprefix("ffmpeg_")),
                        evidence=make_evidence("ffmpeg_identifier_not_in_runtime_enum", setting=field, value=value, available_values=tuple(allowed)),
                        recommendation_key="recommendation.verify_output_format_constraints",
                    ))
                elif not isinstance(allowed, (tuple, list)):
                    unverifiable = True

            video_codec = settings["ffmpeg_codec"]
            audio_codec = settings["ffmpeg_audio_codec"]
            minrate = settings.get("ffmpeg_minrate")
            maxrate = settings.get("ffmpeg_maxrate")
            if (
                video_codec != "NONE"
                and isinstance(minrate, int) and not isinstance(minrate, bool)
                and isinstance(maxrate, int) and not isinstance(maxrate, bool)
                and minrate > 0 and maxrate > 0 and minrate > maxrate
            ):
                findings.append(DiagnosticFinding(
                    check_id=ids.RDC_OUT_009,
                    title_key="out.constraints.rate_range.title",
                    message_key="out.constraints.rate_range.message",
                    message_args={"minrate": minrate, "maxrate": maxrate},
                    default_severity=Severity.ERROR,
                    confidence=Confidence.HIGH,
                    source_context=_output_source(ctx, "Scene.render.ffmpeg.minrate/maxrate"),
                    evidence=make_evidence("ffmpeg_minrate_exceeds_maxrate", minrate=minrate, maxrate=maxrate),
                    recommendation_key="recommendation.verify_output_format_constraints",
                ))

            if video_codec == "NONE" and audio_codec == "NONE":
                findings.append(DiagnosticFinding(
                    check_id=ids.RDC_OUT_009,
                    title_key="out.constraints.no_streams.title",
                    message_key="out.constraints.no_streams.message",
                    default_severity=Severity.WARNING,
                    confidence=Confidence.HIGH,
                    source_context=_output_source(ctx, "Scene.render.ffmpeg.codec/audio_codec"),
                    evidence=make_evidence("ffmpeg_video_and_audio_streams_disabled", video_codec=video_codec, audio_codec=audio_codec),
                    recommendation_key="recommendation.verify_output_format_constraints",
                ))

    if unverifiable:
        findings.append(DiagnosticFinding(
            check_id=ids.RDC_OUT_009,
            title_key="out.constraints.unverifiable.title",
            message_key="out.constraints.unverifiable.message",
            message_args={"reason": "required_runtime_enum_metadata_or_ffmpeg_settings_unavailable"},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.image_settings/Scene.render.ffmpeg"),
            evidence=make_evidence(
                "output_format_constraint_metadata_incomplete",
                media_type=media_type, file_format=file_format,
                media_enum_available=isinstance(media_items, (tuple, list)),
                file_format_enum_available=isinstance(format_items, (tuple, list)),
                ffmpeg_settings_required=(media_type == "VIDEO"),
            ),
            recommendation_key="recommendation.verify_output_format_constraints",
        ))

    if not findings:
        return CheckOutcome.passed()
    if unverifiable and all(f.default_severity is Severity.INFORMATION for f in findings):
        return CheckOutcome.unverifiable(findings)
    return CheckOutcome.with_findings(findings)


@read_only_check
@mark_check(ids.RDC_OUT_005)
def check_output_outside_project_root(ctx: CheckContext) -> CheckOutcome:
    """OUT-005: Determine whether the output directory is outside project root."""
    raw_path = ctx.blender.output_path()
    if not raw_path:
        return CheckOutcome.skipped()  # OUT-001 owns an empty output path.

    root_getter = getattr(ctx.paths, "project_root", None)
    project_root = root_getter() if callable(root_getter) else None
    resolution = resolve_path(ctx.paths, raw_path)
    if not project_root or resolution.status is not PathResolutionStatus.RESOLVED:
        reason = (
            "project_root_unavailable" if not project_root
            else resolution.reason or resolution.status.value
        )
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_005,
            title_key="out.path.outside.unverifiable.title",
            message_key="out.path.outside.unverifiable.message",
            message_args={"reason": reason},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.filepath"),
            evidence=make_evidence(
                "output_project_root_comparison_unverifiable",
                output_path_resolution=resolution.status.value,
                output_path_reason=resolution.reason,
                project_root_available=bool(project_root),
            ),
            recommendation_key="recommendation.verify_resource_path",
        )
        return CheckOutcome.unverifiable([finding])

    normalized_output = resolution.resolved_path
    if raw_path.endswith(("/", "\\")):
        output_directory = normalized_output
    else:
        output_directory = os.path.dirname(normalized_output) or normalized_output

    normalized_root = None
    normalized_directory = None
    try:
        normalized_root = os.path.normcase(os.path.normpath(project_root))
        normalized_directory = os.path.normcase(os.path.normpath(output_directory))
        common = os.path.commonpath((normalized_root, normalized_directory))
        outside = common != normalized_root
    except (OSError, ValueError, TypeError):
        # Different Windows drives / incompatible path roots are outside only
        # when both resolved paths expose distinct, non-empty drive roots.
        root_drive = ntpath.splitdrive(normalized_root or "")[0]
        output_drive = ntpath.splitdrive(normalized_directory or "")[0]
        if root_drive and output_drive and root_drive.casefold() != output_drive.casefold():
            outside = True
        else:
            finding = DiagnosticFinding(
                check_id=ids.RDC_OUT_005,
                title_key="out.path.outside.unverifiable.title",
                message_key="out.path.outside.unverifiable.message",
                message_args={"reason": "path_roots_could_not_be_compared"},
                default_severity=Severity.WARNING,
                confidence=Confidence.LOW,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_project_root_comparison_unverifiable",
                    project_root_available=True,
                    output_path_resolution="resolved",
                    comparison_error="incompatible_path_roots",
                ),
                recommendation_key="recommendation.verify_resource_path",
            )
            return CheckOutcome.unverifiable([finding])

    if not outside:
        return CheckOutcome.passed()

    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_OUT_005,
            title_key="out.path.outside.title",
            message_key="out.path.outside.message",
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.filepath"),
            evidence=make_evidence(
                "output_directory_outside_project_root",
                output_directory_identity=output_directory,
                project_root_identity=normalized_root,
                comparison_basis="normalized_absolute_path_structure",
                symlink_target_traversal_performed=False,
                outside_project_root=True,
            ),
            recommendation_key="recommendation.review_output_location",
        )
    ])


@read_only_check
@mark_check(ids.RDC_OUT_006)
def check_output_filename_pattern(ctx: CheckContext) -> CheckOutcome:
    """OUT-006: Inspect whether the output filepath contains a filename prefix."""
    raw_path = ctx.blender.output_path()
    if not raw_path:
        return CheckOutcome.skipped()  # OUT-001 owns an empty path.

    normalized_separators = raw_path.replace("\\", "/")
    has_trailing_separator = normalized_separators.endswith("/")
    stripped = normalized_separators.rstrip("/")
    filename = "" if has_trailing_separator else (stripped.rsplit("/", 1)[-1] if stripped else "")
    if filename in {"", ".", ".."}:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_006,
                title_key="out.filename.missing.title",
                message_key="out.filename.missing.message",
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                source_context=_output_source(ctx, "Scene.render.filepath"),
                evidence=make_evidence(
                    "output_filename_component_missing",
                    filename_component_available=False,
                    path_ends_with_separator=has_trailing_separator,
                ),
                recommendation_key="recommendation.set_output_filename",
            )
        ])

    frame_tokens = re.findall(r"#+", filename)
    widths = [len(token) for token in frame_tokens]
    sequence_getter = getattr(ctx.blender, "output_sequence_settings", None)
    sequence_settings = sequence_getter() if callable(sequence_getter) else None
    is_movie_format = (
        sequence_settings.get("is_movie_format")
        if isinstance(sequence_settings, Mapping) else None
    )
    if frame_tokens:
        numbering_mode = "explicit_hash_padding"
    elif is_movie_format is True:
        numbering_mode = "movie_container_filename"
    elif is_movie_format is False:
        numbering_mode = "blender_default_four_digit_suffix_for_animation"
    else:
        numbering_mode = "numbering_semantics_unverifiable"
    return CheckOutcome.with_findings([
        DiagnosticFinding(
            check_id=ids.RDC_OUT_006,
            title_key="out.filename.pattern.title",
            message_key="out.filename.pattern.message",
            message_args={"filename": filename},
            default_severity=Severity.INFORMATION,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.render.filepath"),
            evidence=make_evidence(
                "output_filename_pattern_observed",
                filename_component=filename,
                explicit_frame_padding=bool(frame_tokens),
                frame_padding_widths=widths,
                frame_numbering_mode=numbering_mode,
                frame_numbering_semantics_available=numbering_mode != "numbering_semantics_unverifiable",
                is_movie_format=is_movie_format if isinstance(is_movie_format, bool) else None,
            ),
        )
    ])


@read_only_check
@mark_check(ids.RDC_OUT_007)
def check_output_frame_sequencing(ctx: CheckContext) -> CheckOutcome:
    """OUT-007: Inspect frame step, fps, fps_base, and numbering semantics only."""
    getter = getattr(ctx.blender, "output_sequence_settings", None)
    settings = getter() if callable(getter) else None
    required = ("frame_step", "fps", "fps_base")
    if not isinstance(settings, Mapping) or any(key not in settings for key in required):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.unverifiable.title",
            message_key="out.sequence.unverifiable.message",
            message_args={"reason": "required_public_properties_unavailable"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.frame_step / Scene.render.fps / Scene.render.fps_base"),
            evidence=make_evidence(
                "output_sequence_settings_unverifiable",
                required_settings_available=False,
                available_setting_names=sorted(str(key) for key in settings) if isinstance(settings, Mapping) else [],
            ),
        )
        return CheckOutcome.unverifiable([finding])

    step, fps, fps_base = (settings[key] for key in required)
    numeric_valid = (
        isinstance(step, int) and not isinstance(step, bool)
        and isinstance(fps, int) and not isinstance(fps, bool)
        and isinstance(fps_base, (int, float)) and not isinstance(fps_base, bool)
        and math.isfinite(float(fps_base))
    )
    if not numeric_valid:
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.unverifiable.title",
            message_key="out.sequence.unverifiable.message",
            message_args={"reason": "required_settings_have_unexpected_types"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.frame_step / Scene.render.fps / Scene.render.fps_base"),
            evidence=make_evidence(
                "output_sequence_settings_unverifiable",
                required_settings_available=True,
                values_have_expected_types=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    invalid = []
    if step < 0:
        invalid.append("frame_step_negative")
    if fps <= 0:
        invalid.append("fps_not_positive")
    if float(fps_base) <= 0.0:
        invalid.append("fps_base_not_positive")
    if invalid:
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.invalid.title",
            message_key="out.sequence.invalid.message",
            message_args={"reasons": ", ".join(invalid)},
            default_severity=Severity.ERROR,
            confidence=Confidence.HIGH,
            source_context=_output_source(ctx, "Scene.frame_step / Scene.render.fps / Scene.render.fps_base"),
            evidence=make_evidence(
                "output_sequence_settings_invalid",
                frame_step=step,
                fps=fps,
                fps_base=float(fps_base),
                invalid_reasons=invalid,
            ),
        )
        return CheckOutcome.with_findings([finding])

    if step == 0:
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.unverifiable.title",
            message_key="out.sequence.unverifiable.message",
            message_args={"reason": "frame_step_zero_semantics_not_assumed"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.frame_step"),
            evidence=make_evidence(
                "output_frame_step_semantics_unverifiable",
                frame_step=step,
                api_range_allows_zero=True,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    raw_path = ctx.blender.output_path() or ""
    frame_tokens = re.findall(r"#+", raw_path.replace("\\", "/").rsplit("/", 1)[-1])
    is_movie_format_value = settings.get("is_movie_format")
    try:
        effective_fps = float(fps) / float(fps_base)
    except (OverflowError, TypeError, ValueError, ZeroDivisionError):
        effective_fps = float("inf")
    if not math.isfinite(effective_fps) or effective_fps <= 0.0:
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.unverifiable.title",
            message_key="out.sequence.unverifiable.message",
            message_args={"reason": "effective_frame_rate_is_not_finite_and_positive"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.fps / Scene.render.fps_base"),
            evidence=make_evidence(
                "output_effective_frame_rate_unverifiable",
                fps=fps,
                fps_base=float(fps_base),
                effective_fps_finite=False,
            ),
        )
        return CheckOutcome.unverifiable([finding])
    if not isinstance(is_movie_format_value, bool):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_007,
            title_key="out.sequence.unverifiable.title",
            message_key="out.sequence.unverifiable.message",
            message_args={"reason": "movie_format_semantics_unavailable"},
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.is_movie_format / Scene.render.filepath"),
            evidence=make_evidence(
                "output_frame_numbering_semantics_unverifiable",
                frame_step=step,
                fps=fps,
                fps_base=float(fps_base),
                effective_fps=effective_fps,
                frame_padding_widths=[len(token) for token in frame_tokens],
                is_movie_format=None,
                frame_start_end_checked_by="RDC-SCENE-005",
            ),
        )
        return CheckOutcome.unverifiable([finding])
    if is_movie_format_value:
        numbering_mode = "movie_container"
    else:
        numbering_mode = (
            "explicit_hash_padding" if frame_tokens
            else "blender_default_four_digit_suffix"
        )
    severity = Severity.WARNING if step > 1 else Severity.INFORMATION
    finding = DiagnosticFinding(
        check_id=ids.RDC_OUT_007,
        title_key="out.sequence.settings.title",
        message_key="out.sequence.settings.message",
        message_args={
            "frame_step": step,
            "effective_fps": round(effective_fps, 6),
            "numbering_mode": numbering_mode,
        },
        default_severity=severity,
        confidence=Confidence.HIGH,
        source_context=_output_source(ctx, "Scene.frame_step / Scene.render.fps / Scene.render.fps_base / Scene.render.filepath"),
        evidence=make_evidence(
            "output_frame_sequence_settings_observed",
            frame_step=step,
            fps=fps,
            fps_base=float(fps_base),
            effective_fps=effective_fps,
            numbering_mode=numbering_mode,
            frame_padding_widths=[len(token) for token in frame_tokens],
            is_movie_format=is_movie_format_value,
            frame_start_end_checked_by="RDC-SCENE-005",
        ),
        recommendation_key="recommendation.review_frame_sequence" if step > 1 else None,
    )
    return CheckOutcome.with_findings([finding])


@read_only_check
@mark_check(ids.RDC_OUT_008)
def check_output_extension_consistency(ctx: CheckContext) -> CheckOutcome:
    """OUT-008: Compare an explicit filename suffix with Blender's resolved extension."""
    raw_path = ctx.blender.output_path()
    if not raw_path:
        return CheckOutcome.skipped()

    getter = getattr(ctx.blender, "output_extension_settings", None)
    settings = getter() if callable(getter) else None
    if not isinstance(settings, Mapping):
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_008,
            title_key="out.extension.unverifiable.title",
            message_key="out.extension.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.file_extension / Scene.render.filepath"),
            evidence=make_evidence("output_extension_settings_unverifiable", settings_available=False),
        )
        return CheckOutcome.unverifiable([finding])

    basename = raw_path.replace("\\", "/").rsplit("/", 1)[-1]
    _root, configured_suffix = ntpath.splitext(basename)
    if not configured_suffix:
        return CheckOutcome.passed()  # No explicit suffix to contradict Blender's format.

    expected = settings.get("file_extension")
    file_format = settings.get("file_format")
    if not isinstance(expected, str) or not expected.strip():
        finding = DiagnosticFinding(
            check_id=ids.RDC_OUT_008,
            title_key="out.extension.unverifiable.title",
            message_key="out.extension.unverifiable.message",
            default_severity=Severity.WARNING,
            confidence=Confidence.LOW,
            source_context=_output_source(ctx, "Scene.render.file_extension"),
            evidence=make_evidence(
                "output_extension_mapping_unavailable",
                explicit_suffix=configured_suffix,
                file_format=file_format if isinstance(file_format, str) else None,
            ),
        )
        return CheckOutcome.unverifiable([finding])

    expected_normalized = expected.lower()
    actual_normalized = configured_suffix.lower()
    if not expected_normalized.startswith("."):
        expected_normalized = "." + expected_normalized

    if actual_normalized != expected_normalized:
        return CheckOutcome.with_findings([
            DiagnosticFinding(
                check_id=ids.RDC_OUT_008,
                title_key="out.extension.mismatch.title",
                message_key="out.extension.mismatch.message",
                message_args={"actual": configured_suffix, "expected": expected_normalized},
                default_severity=Severity.WARNING,
                confidence=Confidence.HIGH,
                source_context=_output_source(ctx, "Scene.render.filepath / Scene.render.file_extension"),
                evidence=make_evidence(
                    "output_extension_mismatch",
                    explicit_suffix=configured_suffix,
                    blender_file_extension=expected_normalized,
                    configured_file_format=file_format,
                    use_file_extension=settings.get("use_file_extension"),
                ),
                recommendation_key="recommendation.review_output_extension",
            )
        ])

    return CheckOutcome.passed()
