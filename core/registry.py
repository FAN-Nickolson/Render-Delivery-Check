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
    check_format_specific_output_constraints,
    check_output_outside_project_root,
    check_output_filename_pattern,
    check_output_frame_sequencing,
    check_output_extension_consistency,
)
from ..checks.scene_camera import (
    check_scene_available,
    check_scene_camera,
    check_camera_validity,
    check_scene_render_engine,
    check_scene_frame_range,
    check_view_layer_availability,
    check_render_resolution_sanity,
    check_render_visibility_context,
)
from ..checks.compositor import (
    check_compositor_enabled,
    check_compositor_tree_availability,
    check_composite_output,
    check_render_layers_source,
    check_basic_output_chain_connectivity,
    check_composite_output_state,
)
from ..checks.external_dependencies import (
    check_missing_images,
    check_linked_library_availability,
    check_packed_images,
    check_dependency_usage_classification,
    check_movie_clip_availability,
    check_image_sequence_availability,
    check_sound_resource_availability,
    check_font_resource_availability,
    check_cache_and_simulation_resource_paths,
    check_volume_resource_availability,
    check_image_sequence_frame_coverage,
)
from ..checks.environment import (
    check_blender_version,
    check_local_render_engine_availability,
    check_ocio_configuration,
    check_platform_context,
    check_color_management_settings_context,
)

from ..core.ids import (
    RDC_PROJ_001, RDC_PROJ_002, RDC_PROJ_003, RDC_PROJ_004,
    RDC_OUT_001, RDC_OUT_002, RDC_OUT_003, RDC_OUT_004,
    RDC_OUT_005, RDC_OUT_006, RDC_OUT_007, RDC_OUT_008, RDC_OUT_009,
    RDC_SCENE_001, RDC_SCENE_002, RDC_SCENE_003,
    RDC_SCENE_004, RDC_SCENE_005, RDC_SCENE_006, RDC_SCENE_007, RDC_SCENE_008,
    RDC_COMP_001, RDC_COMP_002, RDC_COMP_003,
    RDC_COMP_004, RDC_COMP_005, RDC_COMP_006,
    RDC_EXT_001, RDC_EXT_002, RDC_EXT_003, RDC_EXT_004, RDC_EXT_005,
    RDC_EXT_006, RDC_EXT_007, RDC_EXT_008, RDC_EXT_009, RDC_EXT_010, RDC_EXT_011,
    RDC_ENV_001, RDC_ENV_002, RDC_ENV_003, RDC_ENV_004, RDC_ENV_005,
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
        RDC_OUT_005: check_output_outside_project_root,
        RDC_OUT_006: check_output_filename_pattern,
        RDC_OUT_007: check_output_frame_sequencing,
        RDC_OUT_008: check_output_extension_consistency,
        RDC_OUT_009: check_format_specific_output_constraints,
        RDC_SCENE_001: check_scene_available,
        RDC_SCENE_002: check_scene_camera,
        RDC_SCENE_003: check_camera_validity,
        RDC_SCENE_004: check_scene_render_engine,
        RDC_SCENE_005: check_scene_frame_range,
        RDC_SCENE_006: check_view_layer_availability,
        RDC_SCENE_007: check_render_resolution_sanity,
        RDC_SCENE_008: check_render_visibility_context,
        RDC_COMP_001: check_compositor_enabled,
        RDC_COMP_002: check_compositor_tree_availability,
        RDC_COMP_003: check_composite_output,
        RDC_COMP_004: check_render_layers_source,
        RDC_COMP_005: check_basic_output_chain_connectivity,
        RDC_COMP_006: check_composite_output_state,
        RDC_EXT_001: check_missing_images,
        RDC_EXT_002: check_linked_library_availability,
        RDC_EXT_003: check_packed_images,
        RDC_EXT_004: check_dependency_usage_classification,
        RDC_EXT_005: check_movie_clip_availability,
        RDC_EXT_010: check_image_sequence_availability,
        RDC_EXT_006: check_sound_resource_availability,
        RDC_EXT_007: check_font_resource_availability,
        RDC_EXT_008: check_cache_and_simulation_resource_paths,
        RDC_EXT_009: check_volume_resource_availability,
        RDC_EXT_011: check_image_sequence_frame_coverage,
        RDC_ENV_001: check_blender_version,
        RDC_ENV_002: check_local_render_engine_availability,
        RDC_ENV_003: check_ocio_configuration,
        RDC_ENV_004: check_platform_context,
        RDC_ENV_005: check_color_management_settings_context,
    }
