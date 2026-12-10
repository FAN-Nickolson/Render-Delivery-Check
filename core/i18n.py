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

    # -- env ----------------------------------------------------------------
    "env.version.title": "Blender version",
    "env.version.message": (
        "The project was last saved with Blender {version}."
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

    # -- scene & camera -----------------------------------------------------
    "scene.missing.title": "Active scene available",
    "scene.missing.message": "No active scene is available to inspect.",
    "scene.camera.missing.title": "Active scene render camera",
    "scene.camera.missing.message": (
        "The scene has no active render camera."
    ),
    "scene.camera.hidden.title": "Camera object validity",
    "scene.camera.hidden.message": (
        "The active camera '{name}' is hidden from render."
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
