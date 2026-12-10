# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Check registration and metadata."""

from __future__ import annotations
from typing import Callable, Mapping

from ..checks.project import (
    check_project_saved,
    check_project_filepath,
    check_saved_project_path,
    check_project_relative_path_context,
)
from ..checks.render_output import (
    check_output_path_defined,
    check_output_path_type,
    check_output_dir_exists,
    check_output_format_configuration,
)
from ..checks.scene_camera import (
    check_scene_available,
    check_scene_camera,
    check_camera_validity,
)
from ..checks.compositor import (
    check_compositor_enabled,
    check_compositor_tree_availability,
    check_composite_output,
)
from ..checks.external_dependencies import (
    check_missing_images,
    check_linked_library_availability,
    check_packed_images,
    check_dependency_usage_classification,
    check_movie_clip_availability,
    check_image_sequence_availability,
)
from ..checks.environment import check_blender_version, check_local_render_engine_availability

from ..core.ids import (
    RDC_PROJ_001, RDC_PROJ_002, RDC_PROJ_003, RDC_PROJ_004,
    RDC_OUT_001, RDC_OUT_002, RDC_OUT_003, RDC_OUT_004,
    RDC_SCENE_001, RDC_SCENE_002, RDC_SCENE_003,
    RDC_COMP_001, RDC_COMP_002, RDC_COMP_003,
    RDC_EXT_001, RDC_EXT_002, RDC_EXT_003, RDC_EXT_004, RDC_EXT_005, RDC_EXT_010,
    RDC_ENV_001, RDC_ENV_002,
)


def get_registry() -> Mapping[str, Callable]:
    return {
        RDC_PROJ_001: check_project_saved,
        RDC_PROJ_002: check_project_filepath,
        RDC_PROJ_003: check_saved_project_path,
        RDC_PROJ_004: check_project_relative_path_context,
        RDC_OUT_001: check_output_path_defined,
        RDC_OUT_002: check_output_path_type,
        RDC_OUT_003: check_output_dir_exists,
        RDC_OUT_004: check_output_format_configuration,
        RDC_SCENE_001: check_scene_available,
        RDC_SCENE_002: check_scene_camera,
        RDC_SCENE_003: check_camera_validity,
        RDC_COMP_001: check_compositor_enabled,
        RDC_COMP_002: check_compositor_tree_availability,
        RDC_COMP_003: check_composite_output,
        RDC_EXT_001: check_missing_images,
        RDC_EXT_002: check_linked_library_availability,
        RDC_EXT_003: check_packed_images,
        RDC_EXT_004: check_dependency_usage_classification,
        RDC_EXT_005: check_movie_clip_availability,
        RDC_EXT_010: check_image_sequence_availability,
        RDC_ENV_001: check_blender_version,
        RDC_ENV_002: check_local_render_engine_availability,
    }
