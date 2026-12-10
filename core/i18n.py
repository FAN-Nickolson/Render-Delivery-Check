# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""English-only message catalog."""

from __future__ import annotations
from string import Formatter
from typing import Any

MESSAGES_EN: dict[str, str] = {
    # -- project ------------------------------------------------------------
    "proj.saved.title": "Project saved state",
    "proj.saved.message": "Project has no saved filepath.",
    "proj.unsaved_changes.title": "Unsaved project changes",
    "proj.unsaved_changes.message": (
        "The project contains unsaved changes."
    ),
    "proj.filepath.absolute.title": "Absolute project path",
    "proj.filepath.absolute.message": (
        "Project path is absolute and may not be portable: {path}"
    ),
    "proj.path.available.title": "Saved project path availability",
    "proj.path.available.message": (
        "The saved project file does not exist at: {path}"
    ),
    "proj.path.unverifiable.title": "Saved project path unverifiable",
    "proj.path.unverifiable.message": (
        "The saved project path '{path}' could not be checked: {reason}"
    ),
    "proj.path.not_file.title": "Saved project path is not a file",
    "proj.path.not_file.message": (
        "The saved project path points to a {object_type}, not a regular .blend file: {path}"
    ),
    "proj.root.unverifiable.title": "Project-relative path base unverifiable",
    "proj.root.unverifiable.message": (
        "The project root required to resolve Blender-relative paths could not be verified: {reason}"
    ),
    "proj.root.missing.title": "Project-relative path base missing",
    "proj.root.missing.message": "The project root directory does not exist: {path}",
    "proj.root.wrong_type.title": "Project-relative path base is not a directory",
    "proj.root.wrong_type.message": "The project root resolves to a {object_type}, not a directory.",

    "ext.sound.missing.title": "Missing sound resource",
    "ext.sound.missing.message": "The sound resource '{name}' is missing at: {path}",
    "ext.sound.unverifiable.title": "Sound resource availability unverifiable",
    "ext.sound.unverifiable.message": "The sound resource '{name}' could not be verified: {reason}",
    "ext.font.missing.title": "Missing external font",
    "ext.font.missing.message": "The font resource '{name}' is missing at: {path}",
    "ext.font.unverifiable.title": "Font resource availability unverifiable",
    "ext.font.unverifiable.message": "The font resource '{name}' could not be verified: {reason}",
    "ext.cache.missing.title": "Missing cache or simulation resource",
    "ext.cache.missing.message": "The cache or simulation resource '{name}' is missing at: {path}",
    "ext.cache.unverifiable.title": "Cache or simulation resource availability unverifiable",
    "ext.cache.unverifiable.message": "The cache or simulation resource '{name}' could not be verified: {reason}",
    "ext.volume.missing.title": "Missing volume resource",
    "ext.volume.missing.message": "The volume resource '{name}' is missing at: {path}",
    "ext.volume.unverifiable.title": "Volume resource availability unverifiable",
    "ext.volume.unverifiable.message": "The volume resource '{name}' could not be verified: {reason}",
    "ext.image_sequence_coverage.missing.title": "Missing image sequence frame",
    "ext.image_sequence_coverage.missing.message": "The image sequence '{name}' has a missing referenced frame at: {path}",
    "ext.image_sequence_coverage.unverifiable.title": "Image sequence frame coverage unverifiable",
    "ext.image_sequence_coverage.unverifiable.message": "The referenced frame coverage for image sequence '{name}' could not be verified: {reason}",

    # -- env ----------------------------------------------------------------
    "env.version.title": "Blender version",
    "env.version.message": (
        "The project was last saved with Blender {version}."
    ),
    "env.engine.available.title": "Local render engine available",
    "env.engine.available.message": (
        "The configured render engine '{engine}' is registered in this Blender session."
    ),
    "env.engine.missing.title": "Local render engine unavailable",
    "env.engine.missing.message": (
        "The configured render engine '{engine}' is not registered in this Blender session."
    ),
    "env.engine.unverifiable.title": "Local render engine availability unverifiable",
    "env.engine.unverifiable.message": (
        "The local render engine registry could not be inspected for '{engine}'."
    ),
    "env.ocio.unverifiable.title": "OCIO configuration source unverifiable",
    "env.ocio.not_exposed.message": (
        "The active OCIO configuration source is not exposed by the supported public API. "
        "No environment override was observed; this does not prove which fallback configuration is active."
    ),
    "env.ocio.override_present.title": "Local OCIO override candidate found",
    "env.ocio.override_present.message": (
        "The OCIO override configured through {variable} points to a locally accessible file. "
        "The active configuration source and target-machine availability are not confirmed."
    ),
    "env.ocio.override_missing.title": "OCIO override candidate unavailable locally",
    "env.ocio.override_missing.message": (
        "The OCIO override configured through {variable} is not available as a regular local file ({state}). "
        "Blender may fall back to another valid configuration; target availability is not assessed."
    ),
    "env.ocio.override_unverifiable.message": (
        "The OCIO override configured through {variable} could not be verified locally ({state}). "
        "The active configuration source and target availability remain unknown."
    ),
    "env.ocio.loaded_bundled.title": "Blender bundled OCIO configuration observed",
    "env.ocio.loaded_bundled.message": (
        "Blender reports its bundled OCIO configuration as the locally loaded source. "
        "This does not establish target-machine availability or exclude other external color dependencies."
    ),
    "env.ocio.loaded_fallback.title": "OCIO fallback or configuration problem observed",
    "env.ocio.loaded_fallback.message": (
        "Blender reports OCIO source '{source}' or a configuration-loading problem. "
        "Review the local color-management configuration; target availability is not assessed."
    ),
    "env.ocio.loaded_uri.title": "OCIO configuration URI observed",
    "env.ocio.loaded_uri.message": (
        "The OCIO source '{source}' reports an ocio:// configuration URI. "
        "No local filesystem probe was performed and target-machine availability is not assessed."
    ),
    "env.platform.context.title": "Local platform context",
    "env.platform.context.message": (
        "Local operating system context: {platform}; Blender build platform: {build_platform}. "
        "This is not a compatibility assessment of the delivery target."
    ),
    "env.platform.unverifiable.title": "Local platform context unverifiable",
    "env.platform.unverifiable.message": (
        "The local operating-system or Blender build platform context could not be inspected reliably."
    ),
    "env.color.context.title": "Color-management settings context",
    "env.color.context.message": (
        "Display device is {display_device}; view transform is {view_transform}; look is {look}; "
        "exposure is {exposure}; gamma is {gamma}. Local enum recognition does not establish target availability."
    ),
    "env.color.unrecognized.title": "Color-management identifier not locally recognized",
    "env.color.unrecognized.message": (
        "The following configured color-management identifiers were not found in the locally exposed enum values: {unrecognized}. "
        "Display device: {display_device}; view transform: {view_transform}; look: {look}."
    ),
    "env.color.unverifiable.title": "Color-management settings unverifiable",
    "env.color.unverifiable.message": (
        "The active scene's display device or view settings could not be inspected completely."
    ),

    # -- render output ------------------------------------------------------
    "out.path.empty.title": "Output path configured",
    "out.path.empty.message": (
        "Render output path is empty. The render will not save automatically."
    ),
    "out.path.absolute.title": "Absolute output path",
    "out.path.absolute.message": (
        "Output path is absolute and may not be portable: {path}"
    ),
    "out.dir.missing.title": "Output directory availability",
    "out.dir.missing.message": (
        "The output directory does not exist: {path}"
    ),
    "out.dir.unverifiable.title": "Output directory availability",
    "out.dir.unverifiable.message": (
        "Could not inspect output directory metadata at '{path}': {reason}"
    ),
    "out.dir.not_directory.title": "Output path parent is not a directory",
    "out.dir.not_directory.message": (
        "The output path parent exists but is a {object_type}, not a directory: {path}"
    ),
    "out.format.configured.title": "Output format configuration",
    "out.format.configured.message": (
        "Output format is {file_format} with {color_mode} color and {color_depth}-bit channels."
    ),
    "out.format.unverifiable.title": "Output format configuration unverifiable",
    "out.format.unverifiable.message": (
        "The core output format settings could not be inspected reliably."
    ),
    "out.constraints.unverifiable.title": "Format-specific output constraints unverifiable",
    "out.constraints.unverifiable.message": "Output format constraints could not be fully inspected: {reason}.",
    "out.constraints.enum_unrecognized.title": "Output setting is not recognized by this Blender build",
    "out.constraints.enum_unrecognized.message": "The configured output setting '{setting}' has value '{value}', which is not present in the current Blender RNA enum.",
    "out.constraints.media_format_mismatch.title": "Output media type and file format conflict",
    "out.constraints.media_format_mismatch.message": "The output media type '{media_type}' conflicts with file format '{file_format}'.",
    "out.constraints.rate_range.title": "Invalid FFmpeg bitrate range",
    "out.constraints.rate_range.message": "The configured FFmpeg minimum bitrate ({minrate} kbit/s) exceeds its maximum ({maxrate} kbit/s).",
    "out.constraints.no_streams.title": "FFmpeg output has no enabled streams",
    "out.constraints.no_streams.message": "Both FFmpeg video and audio codecs are set to NONE; the output may contain no media streams.",
    "out.path.outside.title": "Output directory outside project root",
    "out.path.outside.message": (
        "The resolved output directory is outside the saved project root. "
        "This may require additional path setup on the delivery target."
    ),
    "out.path.outside.unverifiable.title": "Output location comparison unverifiable",
    "out.path.outside.unverifiable.message": (
        "The output directory could not be compared with the project root: {reason}"
    ),
    "out.filename.missing.title": "Output filename component missing",
    "out.filename.missing.message": (
        "The configured output path ends at a directory and does not include a filename component."
    ),
    "out.filename.pattern.title": "Output filename pattern",
    "out.filename.pattern.message": "The configured output filename component is '{filename}'.",
    "out.sequence.unverifiable.title": "Output frame-sequencing settings unverifiable",
    "out.sequence.unverifiable.message": (
        "The frame-sequencing settings could not be interpreted reliably: {reason}"
    ),
    "out.sequence.invalid.title": "Invalid output frame-sequencing settings",
    "out.sequence.invalid.message": "Output frame-sequencing settings are invalid: {reasons}.",
    "out.sequence.settings.title": "Output frame-sequencing settings",
    "out.sequence.settings.message": (
        "Frame step is {frame_step}; effective frame rate is {effective_fps} fps; "
        "numbering mode is {numbering_mode}."
    ),
    "out.extension.unverifiable.title": "Output extension consistency unverifiable",
    "out.extension.unverifiable.message": (
        "The configured output extension could not be compared with the filename suffix."
    ),
    "out.extension.mismatch.title": "Output filename extension mismatch",
    "out.extension.mismatch.message": (
        "The explicit filename suffix is '{actual}', while Blender's configured output extension is '{expected}'."
    ),

    # -- scene & camera -----------------------------------------------------
    "scene.engine.configured.title": "Configured render engine",
    "scene.engine.configured.message": "The active scene is configured to use render engine '{engine}'.",
    "scene.engine.unverifiable.title": "Configured render engine unverifiable",
    "scene.engine.unverifiable.message": "The active scene's configured render engine could not be read.",
    "scene.frame_range.invalid.title": "Invalid scene frame range",
    "scene.frame_range.invalid.message": "Frame start {frame_start} is greater than frame end {frame_end}.",
    "scene.frame_range.valid.title": "Scene frame range",
    "scene.frame_range.valid.message": "Scene frame range is {frame_start} through {frame_end}.",
    "scene.frame_range.unverifiable.title": "Scene frame range unverifiable",
    "scene.frame_range.unverifiable.message": "Scene frame start and end could not be read reliably.",
    "scene.view_layers.available.title": "View layers available",
    "scene.view_layers.available.message": "The active scene exposes {count} view layer(s).",
    "scene.view_layers.missing.title": "No view layers available",
    "scene.view_layers.missing.message": "The active scene has no available view layers.",
    "scene.view_layers.unverifiable.title": "View layer availability unverifiable",
    "scene.view_layers.unverifiable.message": "The active scene's view-layer inventory could not be inspected.",
    "scene.visibility.clear.title": "Render visibility context inspected",
    "scene.visibility.clear.message": "All {count} scene object(s) are included in the inspected active view-layer render context.",
    "scene.visibility.hidden.title": "Objects excluded from the inspected render context",
    "scene.visibility.hidden.message": "{count} scene object(s) are not render-visible through the inspected active view-layer and collection context. Examples: {examples}.",
    "scene.visibility.unverifiable.title": "Render visibility context unverifiable",
    "scene.visibility.unverifiable.message": "The scene and collection visibility context could not be inspected completely within the supported read-only bounds.",
    "scene.resolution.valid.title": "Render resolution settings",
    "scene.resolution.valid.message": "Render resolution is {resolution_x} × {resolution_y} at {percentage}%.",
    "scene.resolution.invalid.title": "Invalid render resolution settings",
    "scene.resolution.invalid.message": "Render resolution settings are invalid: {reasons}",
    "scene.resolution.unverifiable.title": "Render resolution unverifiable",
    "scene.resolution.unverifiable.message": "Render resolution settings could not be inspected reliably.",
    "scene.missing.title": "Active scene available",
    "scene.missing.message": "No active scene is available to inspect.",
    "scene.camera.missing.title": "Active scene render camera",
    "scene.camera.missing.message": (
        "The scene has no active render camera."
    ),
    "scene.camera.hidden.title": "Camera hidden from render",
    "scene.camera.hidden.message": (
        "The active camera '{name}' is hidden from render."
    ),
    "scene.camera.invalid.title": "Invalid active camera object",
    "scene.camera.invalid.message": (
        "The assigned camera '{name}' is invalid: {reason}"
    ),
    "scene.camera.unverifiable.title": "Camera object validity unverifiable",
    "scene.camera.unverifiable.message": (
        "The assigned camera '{name}' could not be fully inspected: {reason}"
    ),

    # -- compositor ---------------------------------------------------------
    "comp.enabled.title": "Compositor enabled state",
    "comp.enabled.message": "Compositing is enabled.",
    "comp.tree.missing.title": "Compositor node-tree availability",
    "comp.tree.missing.message": (
        "Compositing is enabled but no node tree is available."
    ),
    "comp.composite.missing.title": "Composite output node",
    "comp.composite.missing.message": (
        "The compositor tree is missing a required Composite Output node."
    ),
    "comp.render_layers.absent.title": "Render Layers source not found",
    "comp.render_layers.absent.message": (
        "No direct Render Layers source node was found in the active compositor tree; other source types may be intentional."
    ),
    "comp.output_chain.warning.title": "Compositor output chain may be incomplete",
    "comp.output_chain.warning.message": (
        "The active Composite output has a disconnected input or an upstream node on its path is muted."
    ),
    "comp.output_state.warning.title": "Composite output node is inactive",
    "comp.output_state.warning.message": (
        "A relevant Composite output node is muted or marked as an inactive output."
    ),

    # -- external dependencies ---------------------------------------------
    "ext.image.missing.title": "Missing image file",
    "ext.image.missing.message": (
        "The image '{name}' is missing at: {path}"
    ),
    "ext.packed.title": "Packed resources",
    "ext.packed.message": (
        "{count} supported resource datablock(s) contain packed data in the .blend file."
    ),
    "ext.packed.unverifiable.title": "Packed resource inventory unverifiable",
    "ext.packed.unverifiable.message": (
        "The packed state of supported resource datablocks could not be inspected reliably."
    ),
    "ext.library.missing.title": "Linked Blender library missing",
    "ext.library.missing.message": (
        "The linked Blender library '{name}' is missing at: {path}"
    ),
    "ext.library.unverifiable.title": "Linked Blender library availability unverifiable",
    "ext.library.unverifiable.message": (
        "The linked Blender library '{name}' could not be checked: {reason}"
    ),
    "ext.usage.summary.title": "Dependency usage classification",
    "ext.usage.summary.message": (
        "Classified {resource_count} supported resource(s): {active_count} active, "
        "{indirect_count} indirect, {inactive_count} inactive, {unused_count} unused, "
        "{unknown_count} unknown."
    ),
    "ext.usage.unverifiable.title": "Dependency usage classification unverifiable",
    "ext.usage.unverifiable.message": (
        "The supported dependency usage inventory could not be inspected reliably."
    ),
    "ext.image.unverifiable.title": "Image resource path unverifiable",
    "ext.image.unverifiable.message": (
        "The file path for image resource '{name}' could not be checked: {reason}"
    ),
    "ext.resource.not_file.title": "External resource path is not a file",
    "ext.resource.not_file.message": (
        "The {resource_label} '{name}' resolves to an existing {object_type}, not a regular file: {path}"
    ),
    "ext.movie_clip.missing.title": "Missing movie resource",
    "ext.movie_clip.missing.message": (
        "The movie resource '{name}' is missing at: {path}"
    ),
    "ext.movie_clip.unverifiable.title": "Movie resource availability unverifiable",
    "ext.movie_clip.unverifiable.message": (
        "The movie resource '{name}' could not be checked: {reason}"
    ),
    "ext.image_sequence.missing.title": "Missing image sequence frame",
    "ext.image_sequence.missing.message": (
        "The current frame for image sequence '{name}' is missing at: {path}"
    ),
    "ext.image_sequence.unverifiable.title": "Image sequence availability unverifiable",
    "ext.image_sequence.unverifiable.message": (
        "The current frame for image sequence '{name}' could not be checked: {reason}"
    ),

    # -- generic recommendations -------------------------------------------
    "recommendation.review_output_location": "Review whether the output directory should be inside the delivered project structure.",
    "recommendation.set_output_filename": "Choose a filename or frame-name prefix for rendered output.",
    "recommendation.review_frame_sequence": "Review the non-default frame step; frames may be skipped intentionally or unintentionally.",
    "recommendation.review_output_extension": "Align the explicit filename suffix with the configured Blender output format.",
    "recommendation.review_frame_range": "Set the scene frame start and end so the start is not greater than the end.",
    "recommendation.review_view_layers": "Ensure the scene contains the view-layer context required by the render workflow.",
    "recommendation.verify_render_visibility": "Review Object Hide in Render, Collection Hide in Render, and the active View Layer collection exclusions. RDC did not change these settings.",
    "recommendation.review_render_resolution": "Set positive render width, height, and resolution percentage values.",
    "recommendation.save_project": (
        "Save the project to ensure all changes are included."
    ),
    "recommendation.use_relative": (
        "Use a project-relative path when the delivery target "
        "requires a portable directory structure."
    ),
    "recommendation.use_relative_for_farm": (
        "Use a project-relative path. Absolute paths may not exist "
        "on the render farm workers."
    ),
    "recommendation.set_output_path": (
        "Set a valid output path before rendering."
    ),
    "recommendation.create_directory": (
        "Create the directory or change the output path to an "
        "existing location."
    ),
    "recommendation.assign_camera": (
        "Assign a valid camera to the scene before rendering."
    ),
    "recommendation.unhide_camera": (
        "Unhide the camera or disable 'Hide in Render'."
    ),
    "recommendation.verify_camera": (
        "Verify that the assigned object is a valid Camera object with Camera data and readable render visibility."
    ),
    "recommendation.fix_compositor": (
        "Add a Composite Output node to the compositor tree or "
        "disable compositing."
    ),
    "recommendation.restore_resource": (
        "Restore the referenced resource, or remove the reference "
        "if it is no longer required."
    ),
    "recommendation.verify_resource_path": (
        "Verify the resource path and the saved project base; RDC did not "
        "guess a path relative to the process working directory."
    ),
    "recommendation.verify_output_format": (
        "Review the render output format and core image settings in Output Properties."
    ),
    "recommendation.verify_output_format_constraints": (
        "Review the selected media type, file format, and any active FFmpeg stream settings in Output Properties."
    ),
    "recommendation.verify_render_engine": (
        "Check whether the required render engine is installed and registered in this Blender session."
    ),
    "recommendation.verify_ocio_config": (
        "Verify the OCIO configuration override on this workstation and independently on the delivery target."
    ),
    "recommendation.compare_platform_context": (
        "Compare the local platform context with the delivery target; this observation does not establish compatibility."
    ),
    "recommendation.review_color_management": (
        "Review display device, view transform, and look settings on the delivery target."
    ),

    # -- internal ----------------------------------------------------------
    "internal.check_failed.title": "Check failed",
    "internal.check_failed.message": (
        "Check '{check}' raised an internal error: {error}"
    ),
}

_FORMATTER = Formatter()
_MISSING_PLACEHOLDER = "⟪missing:{key}⟫"


def t(key: str, **args: Any) -> str:
    """Format a message by key."""
    if key not in MESSAGES_EN:
        return _MISSING_PLACEHOLDER.format(key=key)

    try:
        return _FORMATTER.vformat(MESSAGES_EN[key], (), args)
    except KeyError as e:
        return f"⟪format_error: {key} missing {e}⟫"


def t_strict(key: str, **args: Any) -> str:
    template = MESSAGES_EN[key]
    return _FORMATTER.vformat(template, (), args)


def has_key(key: str) -> bool:
    return key in MESSAGES_EN


def validate_keys(keys: set[str]) -> list[str]:
    return sorted(k for k in keys if not has_key(k))
