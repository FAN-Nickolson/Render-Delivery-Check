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

    # -- scene & camera -----------------------------------------------------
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

    # -- external dependencies ---------------------------------------------
    "ext.image.missing.title": "Missing image file",
    "ext.image.missing.message": (
        "The image '{name}' is missing at: {path}"
    ),
    "ext.packed.title": "Packed images",
    "ext.packed.message": (
        "{count} image(s) are packed into the .blend file."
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
    "recommendation.verify_render_engine": (
        "Check whether the required render engine is installed and registered in this Blender session."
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
