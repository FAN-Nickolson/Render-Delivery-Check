"""Wave A tests for the remaining Scene and Render Output 1.0 checks."""

from __future__ import annotations

import unittest

import test_p1_7_mvp_completion as shared

ids = shared.ids
status = shared.status_module
severity = shared.severity_module
i18n = shared.i18n_module
registry = shared.registry_module
checks_output = shared.checks_output
checks_scene = shared.checks_scene
ContextFactory = shared.ContextFactory


class WaveARegistryTests(unittest.TestCase):
    def test_all_eight_wave_a_ids_are_registered(self):
        expected = {
            ids.RDC_OUT_005, ids.RDC_OUT_006, ids.RDC_OUT_007, ids.RDC_OUT_008,
            ids.RDC_SCENE_004, ids.RDC_SCENE_005, ids.RDC_SCENE_006, ids.RDC_SCENE_007,
        }
        self.assertTrue(expected.issubset(registry.get_registry()))

    def test_registry_is_mvp_plus_1_0_and_registered_1_x(self):
        expected = set(ids.MVP_CHECK_IDS) | set(ids.ADDITIONAL_1_0_CHECK_IDS) | set(ids.ADDITIONAL_1_X_CHECK_IDS)
        self.assertEqual(set(registry.get_registry()), expected)
        self.assertEqual(len(expected), 43)

    def test_wave_a_checks_are_marked_read_only_with_canonical_ids(self):
        for check_id in (
            ids.RDC_OUT_005, ids.RDC_OUT_006, ids.RDC_OUT_007, ids.RDC_OUT_008,
            ids.RDC_SCENE_004, ids.RDC_SCENE_005, ids.RDC_SCENE_006, ids.RDC_SCENE_007,
        ):
            fn = registry.get_registry()[check_id]
            self.assertIs(getattr(fn, "__rdc_read_only__", None), True)
            self.assertEqual(getattr(fn, "__check_id__", None), check_id)

    def test_all_wave_a_message_and_recommendation_keys_exist(self):
        required = {
            "out.path.outside.title", "out.path.outside.message",
            "out.path.outside.unverifiable.title", "out.path.outside.unverifiable.message",
            "out.filename.missing.title", "out.filename.missing.message",
            "out.filename.pattern.title", "out.filename.pattern.message",
            "out.sequence.unverifiable.title", "out.sequence.unverifiable.message",
            "out.sequence.invalid.title", "out.sequence.invalid.message",
            "out.sequence.settings.title", "out.sequence.settings.message",
            "out.extension.unverifiable.title", "out.extension.unverifiable.message",
            "out.extension.mismatch.title", "out.extension.mismatch.message",
            "recommendation.review_output_location", "recommendation.set_output_filename",
            "recommendation.review_frame_sequence", "recommendation.review_output_extension",
        }
        self.assertEqual(i18n.validate_keys(required), [])

    def test_wave_a_finding_templates_format_with_supplied_arguments(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "/shared/renders/frame_.jpg"
        factory.blender.extension_settings = {
            "file_extension": ".png", "use_file_extension": True, "file_format": "PNG"
        }
        factory.blender.sequence_settings = {
            "frame_step": 2, "fps": 24, "fps_base": 1.0, "is_movie_format": False
        }
        outcomes = [
            checks_output.check_output_outside_project_root(factory.context()),
            checks_output.check_output_filename_pattern(factory.context()),
            checks_output.check_output_frame_sequencing(factory.context()),
            checks_output.check_output_extension_consistency(factory.context()),
        ]
        for outcome in outcomes:
            for finding in outcome.findings:
                i18n.t_strict(finding.title_key)
                i18n.t_strict(finding.message_key, **dict(finding.message_args))
                if finding.recommendation_key:
                    i18n.t_strict(finding.recommendation_key)

        factory = ContextFactory(root=None)
        factory.blender.output_path = lambda: "//renders/frame_"
        outcomes = [
            checks_output.check_output_outside_project_root(factory.context()),
            checks_output.check_output_frame_sequencing(factory.context()),
        ]
        factory.blender.sequence_settings["is_movie_format"] = None
        outcomes.append(checks_output.check_output_frame_sequencing(factory.context()))
        factory.blender.sequence_settings["frame_step"] = 0
        outcomes.append(checks_output.check_output_frame_sequencing(factory.context()))

        factory.blender.output_path = lambda: "//renders/"
        outcomes.append(checks_output.check_output_filename_pattern(factory.context()))
        factory.blender.extension_settings = {"file_extension": None, "file_format": "UNKNOWN"}
        factory.blender.output_path = lambda: "//renders/frame_.abc"
        outcomes.append(checks_output.check_output_extension_consistency(factory.context()))

        factory = ContextFactory()
        factory.blender._engine = "CYCLES"
        outcomes.append(checks_scene.check_scene_render_engine(factory.context()))
        factory.blender.render_engine = None
        outcomes.append(checks_scene.check_scene_render_engine(factory.context()))
        factory.blender.frame_bounds = (100, 1)
        outcomes.append(checks_scene.check_scene_frame_range(factory.context()))
        factory.blender.frame_bounds = (1, 100)
        outcomes.append(checks_scene.check_scene_frame_range(factory.context()))
        factory.blender.scene_frame_bounds = None
        outcomes.append(checks_scene.check_scene_frame_range(factory.context()))
        factory.blender.layer_names = ("ViewLayer",)
        outcomes.append(checks_scene.check_view_layer_availability(factory.context()))
        factory.blender.layer_names = ()
        outcomes.append(checks_scene.check_view_layer_availability(factory.context()))
        factory.blender.view_layer_inventory = None
        outcomes.append(checks_scene.check_view_layer_availability(factory.context()))
        factory.blender.resolution_values = (1920, 1080, 100)
        outcomes.append(checks_scene.check_render_resolution_sanity(factory.context()))
        factory.blender.resolution_values = (0, 1080, 100)
        outcomes.append(checks_scene.check_render_resolution_sanity(factory.context()))
        factory.blender.resolution = None
        outcomes.append(checks_scene.check_render_resolution_sanity(factory.context()))

        for outcome in outcomes:
            for finding in outcome.findings:
                i18n.t_strict(finding.title_key)
                i18n.t_strict(finding.message_key, **dict(finding.message_args))
                if finding.recommendation_key:
                    i18n.t_strict(finding.recommendation_key)


class OutputOutsideProjectRootTests(unittest.TestCase):
    def test_output_directory_inside_project_root_passes(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_"
        outcome = checks_output.check_output_outside_project_root(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_output_directory_outside_project_root_is_information(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "/shared/renders/frame_"
        outcome = checks_output.check_output_outside_project_root(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertEqual(finding.check_id, ids.RDC_OUT_005)
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertTrue(finding.evidence["outside_project_root"])

    def test_output_path_is_unverifiable_when_project_root_is_unknown(self):
        factory = ContextFactory(root=None)
        outcome = checks_output.check_output_outside_project_root(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_empty_output_path_is_owned_by_out001(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: ""
        outcome = checks_output.check_output_outside_project_root(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.SKIPPED)


class OutputFilenamePatternTests(unittest.TestCase):
    def test_hash_padding_is_reported(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/image_##_beauty"
        outcome = checks_output.check_output_filename_pattern(factory.context())
        finding = outcome.findings[0]
        self.assertEqual(finding.evidence["frame_padding_widths"], (2,))
        self.assertEqual(finding.evidence["frame_numbering_mode"], "explicit_hash_padding")

    def test_no_hash_uses_blender_default_frame_suffix(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_"
        outcome = checks_output.check_output_filename_pattern(factory.context())
        self.assertEqual(
            outcome.findings[0].evidence["frame_numbering_mode"],
            "blender_default_four_digit_suffix_for_animation",
        )

    def test_no_hash_movie_format_is_not_reported_as_image_sequence_numbering(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/animation"
        factory.blender.sequence_settings["is_movie_format"] = True
        outcome = checks_output.check_output_filename_pattern(factory.context())
        self.assertEqual(
            outcome.findings[0].evidence["frame_numbering_mode"],
            "movie_container_filename",
        )

    def test_no_hash_with_unknown_format_does_not_guess_numbering(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/animation"
        factory.blender.sequence_settings["is_movie_format"] = None
        outcome = checks_output.check_output_filename_pattern(factory.context())
        self.assertEqual(
            outcome.findings[0].evidence["frame_numbering_mode"],
            "numbering_semantics_unverifiable",
        )
        self.assertFalse(
            outcome.findings[0].evidence["frame_numbering_semantics_available"]
        )

    def test_directory_only_path_is_warning(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/"
        outcome = checks_output.check_output_filename_pattern(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)

    def test_empty_path_is_skipped(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: ""
        outcome = checks_output.check_output_filename_pattern(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.SKIPPED)


class OutputFrameSequenceTests(unittest.TestCase):
    def test_sequence_reports_effective_fps_and_hash_padding(self):
        factory = ContextFactory()
        factory.blender.sequence_settings = {
            "frame_step": 1, "fps": 30000, "fps_base": 1001.0,
            "is_movie_format": False,
        }
        factory.blender.output_path = lambda: "//renders/shot_####"
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        finding = outcome.findings[0]
        self.assertAlmostEqual(finding.evidence["effective_fps"], 30000 / 1001)
        self.assertEqual(finding.evidence["numbering_mode"], "explicit_hash_padding")
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)

    def test_frame_step_greater_than_one_is_warning(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["frame_step"] = 2
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)

    def test_zero_frame_step_is_unverifiable_not_assumed_invalid(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["frame_step"] = 0
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["api_range_allows_zero"], True)

    def test_negative_fps_base_is_error(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["fps_base"] = -1.0
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.ERROR)

    def test_missing_sequence_adapter_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.output_sequence_settings = None
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_movie_format_uses_container_semantics(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["is_movie_format"] = True
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertEqual(outcome.findings[0].evidence["numbering_mode"], "movie_container")

    def test_missing_movie_format_semantics_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["is_movie_format"] = None
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "output_frame_numbering_semantics_unverifiable",
        )
        self.assertEqual(
            outcome.findings[0].message_args["reason"],
            "movie_format_semantics_unavailable",
        )

    def test_effective_fps_must_remain_finite(self):
        factory = ContextFactory()
        factory.blender.sequence_settings = {
            "frame_step": 1,
            "fps": 2147483647,
            "fps_base": 5e-324,
            "is_movie_format": False,
        }
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "output_effective_frame_rate_unverifiable",
        )

    def test_invalid_sequence_types_have_explanatory_message_args(self):
        factory = ContextFactory()
        factory.blender.sequence_settings["fps"] = "24"
        outcome = checks_output.check_output_frame_sequencing(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].message_args["reason"],
            "required_settings_have_unexpected_types",
        )


class OutputExtensionTests(unittest.TestCase):
    def test_matching_extension_passes(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_.png"
        outcome = checks_output.check_output_extension_consistency(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_mismatched_extension_is_warning(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_.jpg"
        outcome = checks_output.check_output_extension_consistency(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)
        self.assertEqual(outcome.findings[0].evidence["blender_file_extension"], ".png")

    def test_missing_explicit_suffix_is_not_a_mismatch(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_"
        outcome = checks_output.check_output_extension_consistency(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_unknown_extension_mapping_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.output_path = lambda: "//renders/frame_.abc"
        factory.blender.extension_settings = {"file_extension": None, "file_format": "UNKNOWN"}
        outcome = checks_output.check_output_extension_consistency(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


class SceneRenderEngineTests(unittest.TestCase):
    def test_configured_engine_is_reported_without_claiming_availability(self):
        factory = ContextFactory()
        factory.blender._engine = "CYCLES"
        outcome = checks_scene.check_scene_render_engine(factory.context())
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertEqual(finding.evidence["target_engine_availability"], "not_assessed")

    def test_unreadable_configured_engine_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.render_engine = None
        outcome = checks_scene.check_scene_render_engine(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


class SceneFrameRangeTests(unittest.TestCase):
    def test_ordered_range_passes_as_information(self):
        factory = ContextFactory()
        factory.blender.frame_bounds = (1, 100)
        outcome = checks_scene.check_scene_frame_range(factory.context())
        self.assertEqual(outcome.findings[0].evidence["frame_step_checked_by"], "RDC-OUT-007")
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.INFORMATION)

    def test_inverted_range_is_error(self):
        factory = ContextFactory()
        factory.blender.frame_bounds = (100, 1)
        outcome = checks_scene.check_scene_frame_range(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.ERROR)

    def test_unreadable_bounds_are_unverifiable(self):
        factory = ContextFactory()
        factory.blender.scene_frame_bounds = None
        outcome = checks_scene.check_scene_frame_range(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


class SceneViewLayerTests(unittest.TestCase):
    def test_available_view_layers_are_reported(self):
        factory = ContextFactory()
        factory.blender.layer_names = ("ViewLayer", "Shadow")
        outcome = checks_scene.check_view_layer_availability(factory.context())
        self.assertEqual(outcome.findings[0].message_args["count"], 2)

    def test_empty_view_layer_inventory_is_error(self):
        factory = ContextFactory()
        factory.blender.layer_names = ()
        outcome = checks_scene.check_view_layer_availability(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.ERROR)

    def test_unreadable_view_layer_inventory_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.view_layer_inventory = None
        outcome = checks_scene.check_view_layer_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_malformed_view_layer_inventory_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.layer_names = ("ViewLayer", None)
        outcome = checks_scene.check_view_layer_availability(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "view_layer_inventory_unverifiable",
        )


class SceneResolutionTests(unittest.TestCase):
    def test_positive_resolution_values_are_reported(self):
        factory = ContextFactory()
        factory.blender.resolution_values = (2560, 1440, 125)
        outcome = checks_scene.check_render_resolution_sanity(factory.context())
        self.assertEqual(outcome.findings[0].evidence["resolution_percentage"], 125)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.INFORMATION)

    def test_non_positive_dimension_is_error(self):
        factory = ContextFactory()
        factory.blender.resolution_values = (0, 1080, 100)
        outcome = checks_scene.check_render_resolution_sanity(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.ERROR)

    def test_non_positive_percentage_is_error(self):
        factory = ContextFactory()
        factory.blender.resolution_values = (1920, 1080, 0)
        outcome = checks_scene.check_render_resolution_sanity(factory.context())
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.ERROR)

    def test_unreadable_resolution_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.resolution = None
        outcome = checks_scene.check_render_resolution_sanity(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


if __name__ == "__main__":
    unittest.main()
