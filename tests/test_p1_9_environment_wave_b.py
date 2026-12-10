"""Wave B environment checks: OCIO, platform, and color settings."""

from __future__ import annotations

import types
import unittest
from unittest.mock import Mock

import test_p1_7_mvp_completion as shared

ids = shared.ids
status = shared.status_module
severity = shared.severity_module
checks = shared.checks_environment
registry = shared.registry_module
inspector_module = shared.inspector_module
path_results = shared.path_results
ContextFactory = shared.ContextFactory


class EnvironmentWaveBRegistryTests(unittest.TestCase):
    def test_three_environment_ids_are_registered(self):
        expected = {ids.RDC_ENV_003, ids.RDC_ENV_004, ids.RDC_ENV_005}
        self.assertTrue(expected.issubset(registry.get_registry()))

    def test_registry_includes_mvp_1_0_and_wave_e_1_x(self):
        expected = set(ids.MVP_CHECK_IDS) | set(ids.ADDITIONAL_1_0_CHECK_IDS) | set(ids.ADDITIONAL_1_X_CHECK_IDS)
        self.assertEqual(set(registry.get_registry()), expected)
        self.assertEqual(len(ids.MVP_CHECK_IDS), 19)
        self.assertEqual(len(ids.ADDITIONAL_1_0_CHECK_IDS), 22)
        self.assertEqual(len(registry.get_registry()), 43)

    def test_wave_b_checks_have_canonical_read_only_markers(self):
        for check_id in (ids.RDC_ENV_003, ids.RDC_ENV_004, ids.RDC_ENV_005):
            fn = registry.get_registry()[check_id]
            self.assertIs(getattr(fn, "__rdc_read_only__", None), True)
            self.assertEqual(getattr(fn, "__check_id__", None), check_id)


class OcioConfigurationCheckTests(unittest.TestCase):
    def setUp(self):
        self.factory = ContextFactory()

    def _context(self, **kwargs):
        self.factory.blender.ocio_configuration_context = lambda: kwargs
        return self.factory.context()


    def test_malformed_unhashable_override_identifier_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.ocio_configuration_context = lambda: {
            "override_variable": ["BLENDER_OCIO"],
            "override_path": "/config/config.ocio",
            "configured_variables": (),
            "ocio_library_supported": True,
            "ocio_library_version": "2.4",
        }
        outcome = checks.check_ocio_configuration(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "ocio_configuration_source_not_observable",
        )

    def test_no_explicit_override_is_unverifiable_not_assumed_builtin(self):
        outcome = checks.check_ocio_configuration(self._context(
            override_variable=None,
            override_path=None,
            configured_variables=(),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            active_configuration_source_exposed=False,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertFalse(finding.evidence["explicit_environment_override_detected"])
        self.assertEqual(
            finding.evidence["target_configuration_availability"], "not_assessed"
        )
        self.assertEqual(finding.evidence["ocio_library_version"], "2.4")

    def test_locally_present_override_is_information_not_target_success(self):
        outcome = checks.check_ocio_configuration(self._context(
            override_variable="BLENDER_OCIO",
            override_path="/config/config.ocio",
            configured_variables=("BLENDER_OCIO", "OCIO"),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            active_configuration_source_exposed=False,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertEqual(finding.evidence["local_path_state"], "present")
        self.assertFalse(finding.evidence["active_configuration_source_exposed"])
        self.assertEqual(finding.evidence["target_configuration_availability"], "not_assessed")
        self.assertNotIn("/config/config.ocio", repr(finding.evidence))
        self.assertEqual(finding.source_context["owner_name"], "BLENDER_OCIO")

    def test_missing_override_candidate_is_warning_not_active_config_error(self):
        target = "/config/missing.ocio"
        self.factory.filesystem.observations[target] = path_results.FilesystemObservation(
            path_results.FilesystemState.MISSING,
            reason="path_not_found",
        )
        outcome = checks.check_ocio_configuration(self._context(
            override_variable="OCIO",
            override_path=target,
            configured_variables=("OCIO",),
            ocio_library_supported=True,
            ocio_library_version="2.4",
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.WARNING)
        self.assertTrue(
            finding.evidence["blender_may_fall_back_to_another_valid_configuration"]
        )
        self.assertEqual(finding.evidence["local_path_state"], "missing")

    def test_unresolved_relative_override_is_unverifiable_without_filesystem_lookup(self):
        factory = ContextFactory(root=None)
        tracker = Mock()
        factory.filesystem.inspect_path = tracker
        factory.blender.ocio_configuration_context = lambda: {
            "override_variable": "OCIO",
            "override_path": "configs/config.ocio",
            "configured_variables": ("OCIO",),
            "ocio_library_supported": True,
            "ocio_library_version": "2.4",
        }
        outcome = checks.check_ocio_configuration(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        tracker.assert_not_called()
        self.assertEqual(outcome.findings[0].evidence["path_resolution_status"], "unresolved_base")

    def test_access_denied_override_is_unverifiable(self):
        target = "/secure/config.ocio"
        self.factory.filesystem.observations[target] = path_results.FilesystemObservation(
            path_results.FilesystemState.ACCESS_DENIED,
            reason="metadata_access_denied",
            error_code=13,
        )
        outcome = checks.check_ocio_configuration(self._context(
            override_variable="BLENDER_OCIO",
            override_path=target,
            configured_variables=("BLENDER_OCIO",),
            ocio_library_supported=True,
            ocio_library_version="2.4",
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)
        self.assertEqual(outcome.findings[0].evidence["local_path_state"], "access_denied")

    def test_present_but_unknown_object_type_is_unverifiable(self):
        target = "/config/config.ocio"
        self.factory.filesystem.observations[target] = path_results.FilesystemObservation(
            path_results.FilesystemState.PRESENT,
            object_type="unknown",
        )
        outcome = checks.check_ocio_configuration(self._context(
            override_variable="OCIO",
            override_path=target,
            configured_variables=("OCIO",),
            ocio_library_supported=True,
            ocio_library_version="2.4",
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["local_path_state"], "present")
        self.assertEqual(outcome.findings[0].evidence["local_object_type"], "unknown")

    def test_generic_io_failure_is_unverifiable(self):
        target = "/config/config.ocio"
        self.factory.filesystem.observations[target] = path_results.FilesystemObservation(
            path_results.FilesystemState.UNVERIFIABLE,
            reason="filesystem_metadata_error",
            error_code=5,
        )
        outcome = checks.check_ocio_configuration(self._context(
            override_variable="OCIO",
            override_path=target,
            configured_variables=("OCIO",),
            ocio_library_supported=None,
            ocio_library_version=None,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(outcome.findings[0].evidence["local_path_state"], "unverifiable")

    def test_unreadable_adapter_is_unverifiable(self):
        self.factory.blender.ocio_configuration_context = lambda: None
        outcome = checks.check_ocio_configuration(self.factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_loaded_bundled_configuration_is_reported_without_target_claim(self):
        outcome = checks.check_ocio_configuration(self._context(
            override_variable=None,
            override_path=None,
            configured_variables=(),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            loaded_config_source="BLENDER",
            loaded_config_path=None,
            loaded_config_failed=False,
            loaded_config_missing_identifiers=False,
            active_configuration_source_exposed=True,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertEqual(finding.evidence["loaded_config_source"], "BLENDER")
        self.assertEqual(finding.evidence["target_configuration_availability"], "not_assessed")

    def test_loaded_fallback_is_warning(self):
        outcome = checks.check_ocio_configuration(self._context(
            override_variable=None,
            override_path=None,
            configured_variables=(),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            loaded_config_source="FALLBACK",
            loaded_config_failed=True,
            loaded_config_missing_identifiers=True,
            active_configuration_source_exposed=True,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)

    def test_project_ocio_uri_is_not_sent_to_filesystem(self):
        tracker = Mock()
        self.factory.filesystem.inspect_path = tracker
        outcome = checks.check_ocio_configuration(self._context(
            override_variable=None,
            override_path=None,
            configured_variables=(),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            loaded_config_source="PROJECT",
            loaded_config_path="ocio://ACES_1_3_STUDIO",
            loaded_config_failed=False,
            loaded_config_missing_identifiers=False,
            active_configuration_source_exposed=True,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertTrue(outcome.findings[0].evidence["configuration_uri"])
        tracker.assert_not_called()

    def test_project_file_configuration_uses_path_resolver_and_filesystem(self):
        target = "/project/config/ocio/config.ocio"
        self.factory.filesystem.observations[target] = path_results.FilesystemObservation(
            path_results.FilesystemState.PRESENT,
            object_type="file",
        )
        outcome = checks.check_ocio_configuration(self._context(
            override_variable=None,
            override_path=None,
            configured_variables=(),
            ocio_library_supported=True,
            ocio_library_version="2.4",
            loaded_config_source="PROJECT",
            loaded_config_path=target,
            loaded_config_failed=False,
            loaded_config_missing_identifiers=False,
            active_configuration_source_exposed=True,
        ))
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].source_context["owner_name"], "PROJECT")
        self.assertTrue(outcome.findings[0].evidence["project_ocio_configuration_source"])


class PlatformContextCheckTests(unittest.TestCase):
    def test_platform_context_is_information_and_does_not_assess_target(self):
        factory = ContextFactory()
        factory.blender.platform_context = lambda: {
            "operating_system": "Windows",
            "os_release": "11",
            "machine_architecture": "AMD64",
            "blender_build_platform": "Windows",
            "target_platform_availability": "not_assessed",
        }
        outcome = checks.check_platform_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertEqual(finding.evidence["target_platform_availability"], "not_assessed")
        self.assertEqual(finding.evidence["machine_architecture"], "AMD64")

    def test_partial_platform_context_is_reported_without_guessing(self):
        factory = ContextFactory()
        factory.blender.platform_context = lambda: {
            "operating_system": "Windows",
            "os_release": None,
            "machine_architecture": "AMD64",
            "blender_build_platform": None,
        }
        outcome = checks.check_platform_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].evidence["os_release"], None)
        self.assertEqual(outcome.findings[0].evidence["target_platform_availability"], "not_assessed")

    def test_unavailable_platform_context_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.platform_context = lambda: None
        outcome = checks.check_platform_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_empty_platform_context_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.platform_context = lambda: {
            "operating_system": None,
            "os_release": None,
            "machine_architecture": None,
            "blender_build_platform": None,
        }
        outcome = checks.check_platform_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


class ColorManagementSettingsCheckTests(unittest.TestCase):
    def _settings(self, **overrides):
        values = {
            "display_device": "sRGB",
            "display_device_recognized": True,
            "display_device_enum_count": 2,
            "view_transform": "AgX",
            "view_transform_recognized": True,
            "view_transform_enum_count": 5,
            "look": "None",
            "look_recognized": True,
            "look_enum_count": 3,
            "exposure": 0.0,
            "gamma": 1.0,
            "use_curve_mapping": False,
        }
        values.update(overrides)
        return values

    def test_all_recognized_settings_are_information(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: self._settings()
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        finding = outcome.findings[0]
        self.assertIs(finding.default_severity, severity.Severity.INFORMATION)
        self.assertEqual(finding.evidence["view_transform"], "AgX")
        self.assertEqual(finding.evidence["target_color_management_availability"], "not_assessed")

    def test_unrecognized_local_identifier_is_warning(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: self._settings(
            view_transform_recognized=False
        )
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.WARNING)
        self.assertEqual(
            outcome.findings[0].evidence["unrecognized_identifiers"],
            ("view_transform",),
        )

    def test_unavailable_enum_introspection_is_unverifiable_not_unrecognized(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: self._settings(
            display_device_recognized=None,
            view_transform_recognized=None,
            look_recognized=None,
        )
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertIs(outcome.findings[0].default_severity, severity.Severity.INFORMATION)
        self.assertEqual(outcome.findings[0].evidence["unverified_identifiers"], (
            "display_device", "view_transform", "look"
        ))

    def test_missing_required_color_setting_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: self._settings(look=None)
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_adapter_failure_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: None
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


class BlenderInspectorEnvironmentAccessorTests(unittest.TestCase):
    def test_ocio_accessor_uses_blender_ocio_before_ocio(self):
        inspector = inspector_module.BlenderInspector(scene=types.SimpleNamespace())
        bpy = __import__("bpy")
        old_app = getattr(bpy, "app", None)
        bpy.app = types.SimpleNamespace(
            ocio=types.SimpleNamespace(supported=True, version_string="2.4")
        )
        try:
            with unittest.mock.patch.dict(
                "os.environ",
                {"BLENDER_OCIO": "/blender/config.ocio", "OCIO": "/shared/config.ocio"},
                clear=False,
            ):
                context = inspector.ocio_configuration_context()
        finally:
            if old_app is None:
                delattr(bpy, "app")
            else:
                bpy.app = old_app
        self.assertEqual(context["override_variable"], "BLENDER_OCIO")
        self.assertEqual(context["configured_variables"], ("BLENDER_OCIO", "OCIO"))
        self.assertFalse(context["active_configuration_source_exposed"])

    def test_platform_accessor_returns_local_context_only(self):
        inspector = inspector_module.BlenderInspector(scene=types.SimpleNamespace())
        context = inspector.platform_context()
        self.assertIsInstance(context, dict)
        self.assertEqual(context["target_platform_availability"], "not_assessed")
        self.assertNotIn("hostname", context)

    def test_color_management_accessor_exposes_values_and_recognition(self):
        def rna(enum_ids):
            return types.SimpleNamespace(properties={
                name: types.SimpleNamespace(enum_items=[
                    types.SimpleNamespace(identifier=item) for item in options
                ])
                for name, options in enum_ids.items()
            })

        display = types.SimpleNamespace(
            display_device="sRGB",
            bl_rna=rna({"display_device": ("sRGB", "Display P3")}),
        )
        view = types.SimpleNamespace(
            view_transform="AgX",
            look="None",
            exposure=0.0,
            gamma=1.0,
            use_curve_mapping=False,
            bl_rna=rna({"view_transform": ("AgX", "Standard"), "look": ("None", "High Contrast")}),
        )
        scene = types.SimpleNamespace(display_settings=display, view_settings=view)
        inspector = inspector_module.BlenderInspector(scene=scene)
        settings = inspector.color_management_settings_context()
        self.assertEqual(settings["display_device"], "sRGB")
        self.assertIs(settings["display_device_recognized"], True)
        self.assertIs(settings["view_transform_recognized"], True)
        self.assertIs(settings["look_recognized"], True)
        self.assertEqual(settings["exposure"], 0.0)
        self.assertEqual(settings["gamma"], 1.0)


class EnvironmentWaveBHardeningTests(unittest.TestCase):

    def test_color_check_rejects_integer_that_overflows_float_conversion(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: {
            "display_device": "sRGB", "display_device_recognized": True,
            "view_transform": "AgX", "view_transform_recognized": True,
            "look": "None", "look_recognized": True,
            "exposure": 10 ** 10000, "gamma": 1.0,
        }
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "color_management_settings_values_invalid_or_non_finite",
        )

    def test_color_check_rejects_non_finite_exposure(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: {
            "display_device": "sRGB", "display_device_recognized": True,
            "view_transform": "AgX", "view_transform_recognized": True,
            "look": "None", "look_recognized": True,
            "exposure": float("nan"), "gamma": 1.0,
        }
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["observation"],
            "color_management_settings_values_invalid_or_non_finite",
        )

    def test_color_check_rejects_non_finite_gamma(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: {
            "display_device": "sRGB", "display_device_recognized": True,
            "view_transform": "AgX", "view_transform_recognized": True,
            "look": "None", "look_recognized": True,
            "exposure": 0.0, "gamma": float("inf"),
        }
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


    def test_color_adapter_rejects_integer_that_overflows_float_conversion(self):
        display = types.SimpleNamespace(
            display_device="sRGB",
            bl_rna=types.SimpleNamespace(properties={
                "display_device": types.SimpleNamespace(enum_items=[types.SimpleNamespace(identifier="sRGB")])
            }),
        )
        view = types.SimpleNamespace(
            view_transform="AgX", look="None", exposure=0.0, gamma=10 ** 10000,
            use_curve_mapping=False,
            bl_rna=types.SimpleNamespace(properties={
                "view_transform": types.SimpleNamespace(enum_items=[types.SimpleNamespace(identifier="AgX")]),
                "look": types.SimpleNamespace(enum_items=[types.SimpleNamespace(identifier="None")]),
            }),
        )
        inspector = inspector_module.BlenderInspector(
            scene=types.SimpleNamespace(display_settings=display, view_settings=view)
        )
        settings = inspector.color_management_settings_context()
        self.assertIsNone(settings["gamma"])
        self.assertIs(settings["display_device_recognized"], True)

    def test_color_check_treats_malformed_enum_state_as_unknown(self):
        factory = ContextFactory()
        factory.blender.color_management_settings_context = lambda: {
            "display_device": "sRGB", "display_device_recognized": "yes",
            "view_transform": "AgX", "view_transform_recognized": True,
            "look": "None", "look_recognized": True,
            "exposure": 0.0, "gamma": 1.0,
        }
        outcome = checks.check_color_management_settings_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(
            outcome.findings[0].evidence["unverified_identifiers"],
            ("display_device",),
        )

    def test_platform_check_ignores_non_string_adapter_values(self):
        factory = ContextFactory()
        factory.blender.platform_context = lambda: {
            "operating_system": 11,
            "os_release": None,
            "machine_architecture": "AMD64",
            "blender_build_platform": False,
        }
        outcome = checks.check_platform_context(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].evidence["operating_system"], None)
        self.assertEqual(outcome.findings[0].evidence["blender_build_platform"], None)
        self.assertEqual(outcome.findings[0].evidence["machine_architecture"], "AMD64")

    def test_ocio_accessor_tolerates_optional_rna_property_failure(self):
        class Colorspace:
            @property
            def ocio_config_source(self):
                raise RuntimeError("RNA property unavailable")

            @property
            def ocio_config_path(self):
                raise ReferenceError("RNA data unavailable")

        inspector = inspector_module.BlenderInspector(scene=types.SimpleNamespace())
        bpy = __import__("bpy")
        old_data = getattr(bpy, "data", None)
        bpy.data = types.SimpleNamespace(colorspace=Colorspace())
        try:
            with unittest.mock.patch.dict("os.environ", {}, clear=True):
                context = inspector.ocio_configuration_context()
        finally:
            if old_data is None:
                delattr(bpy, "data")
            else:
                bpy.data = old_data
        self.assertIsInstance(context, dict)
        self.assertIsNone(context["loaded_config_source"])
        self.assertIsNone(context["loaded_config_path"])
        self.assertFalse(context["active_configuration_source_exposed"])

    def test_audit_operator_uses_single_product_version_constant(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        operator_source = (root / "ui" / "operators.py").read_text(encoding="utf-8")
        version_source = (root / "core" / "version.py").read_text(encoding="utf-8")
        manifest_source = (root / "blender_manifest.toml").read_text(encoding="utf-8")
        self.assertIn("from ..core.version import PRODUCT_VERSION", operator_source)
        self.assertIn("product_version=PRODUCT_VERSION", operator_source)
        self.assertIn('PRODUCT_VERSION = "1.1.1"', version_source)
        self.assertIn('version = "1.1.1"', manifest_source)


class EnvironmentMessageCoverageTests(unittest.TestCase):
    def test_all_environment_findings_have_formatable_messages(self):
        factory = ContextFactory()
        factory.blender.ocio_configuration_context = lambda: {
            "override_variable": None,
            "override_path": None,
            "configured_variables": (),
            "ocio_library_supported": True,
            "ocio_library_version": "2.4",
        }
        factory.blender.platform_context = lambda: {
            "operating_system": "Windows",
            "os_release": "11",
            "machine_architecture": "AMD64",
            "blender_build_platform": "Windows",
        }
        factory.blender.color_management_settings_context = lambda: {
            "display_device": "sRGB", "display_device_recognized": True,
            "view_transform": "AgX", "view_transform_recognized": True,
            "look": "None", "look_recognized": True,
            "exposure": 0.0, "gamma": 1.0, "use_curve_mapping": False,
        }
        outcomes = [
            checks.check_ocio_configuration(factory.context()),
            checks.check_platform_context(factory.context()),
            checks.check_color_management_settings_context(factory.context()),
        ]
        for outcome in outcomes:
            for finding in outcome.findings:
                shared.i18n_module.t_strict(finding.title_key)
                shared.i18n_module.t_strict(
                    finding.message_key, **dict(finding.message_args)
                )
                if finding.recommendation_key:
                    shared.i18n_module.t_strict(finding.recommendation_key)

    def test_required_wave_b_message_keys_exist(self):
        required = {
            "env.ocio.unverifiable.title", "env.ocio.not_exposed.message",
            "env.ocio.override_present.title", "env.ocio.override_present.message",
            "env.ocio.override_missing.title", "env.ocio.override_missing.message",
            "env.ocio.override_unverifiable.message",
            "env.platform.context.title", "env.platform.context.message",
            "env.platform.unverifiable.title", "env.platform.unverifiable.message",
            "env.color.context.title", "env.color.context.message",
            "env.color.unrecognized.title", "env.color.unrecognized.message",
            "env.color.unverifiable.title", "env.color.unverifiable.message",
            "env.ocio.loaded_bundled.title", "env.ocio.loaded_bundled.message",
            "env.ocio.loaded_fallback.title", "env.ocio.loaded_fallback.message",
            "env.ocio.loaded_uri.title", "env.ocio.loaded_uri.message",
            "recommendation.verify_ocio_config",
            "recommendation.compare_platform_context",
            "recommendation.review_color_management",
        }
        self.assertEqual(shared.i18n_module.validate_keys(required), [])

