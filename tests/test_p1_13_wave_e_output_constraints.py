"""Regression tests for RDC-OUT-009 format-specific output constraints."""

from __future__ import annotations

import unittest

import test_p1_7_mvp_completion as shared

ids = shared.ids
status = shared.status_module
severity = shared.severity_module
checks = shared.checks_output
registry = shared.registry_module
ContextFactory = shared.ContextFactory
i18n = shared.i18n_module
inspector_module = shared.inspector_module


class OutputConstraintsRegistryTests(unittest.TestCase):
    def test_out009_is_registered_and_read_only(self):
        fn = registry.get_registry()[ids.RDC_OUT_009]
        self.assertIs(getattr(fn, "__rdc_read_only__", None), True)
        self.assertEqual(getattr(fn, "__check_id__", None), ids.RDC_OUT_009)


class OutputConstraintsTests(unittest.TestCase):
    def test_regular_image_format_passes(self):
        factory = ContextFactory()
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_multilayer_exr_pair_passes(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "MULTI_LAYER_IMAGE",
            "file_format": "OPEN_EXR_MULTILAYER",
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_video_ffmpeg_with_audio_and_video_passes(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4",
            "ffmpeg_codec": "H264",
            "ffmpeg_audio_codec": "AAC",
            "ffmpeg_format_enum_items": ("MPEG4", "MKV"),
            "ffmpeg_codec_enum_items": ("NONE", "H264", "H265"),
            "ffmpeg_audio_codec_enum_items": ("NONE", "AAC", "MP3"),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_video_without_audio_is_valid(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4",
            "ffmpeg_codec": "H264",
            "ffmpeg_audio_codec": "NONE",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("H264",),
            "ffmpeg_audio_codec_enum_items": ("NONE", "AAC"),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_audio_only_output_is_valid(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4",
            "ffmpeg_codec": "NONE",
            "ffmpeg_audio_codec": "AAC",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("NONE", "H264"),
            "ffmpeg_audio_codec_enum_items": ("NONE", "AAC"),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)

    def test_video_and_audio_both_disabled_warns(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4",
            "ffmpeg_codec": "NONE",
            "ffmpeg_audio_codec": "NONE",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("NONE", "H264"),
            "ffmpeg_audio_codec_enum_items": ("NONE", "AAC"),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(outcome.findings[0].default_severity, severity.Severity.WARNING)
        self.assertEqual(outcome.findings[0].evidence["observation"], "ffmpeg_video_and_audio_streams_disabled")

    def test_minimum_bitrate_above_maximum_is_error(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4",
            "ffmpeg_codec": "H264",
            "ffmpeg_audio_codec": "NONE",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("H264",),
            "ffmpeg_audio_codec_enum_items": ("NONE",),
            "ffmpeg_minrate": 5000, "ffmpeg_maxrate": 1000,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertTrue(any(f.default_severity is severity.Severity.ERROR for f in outcome.findings))

    def test_media_and_file_format_conflict_is_error(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({"media_type": "VIDEO", "file_format": "PNG"})
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertTrue(any(f.evidence["observation"] == "output_media_type_file_format_mismatch" for f in outcome.findings))

    def test_unknown_enum_value_is_warning_when_runtime_enum_is_available(self):
        factory = ContextFactory()
        factory.blender.format_settings["file_format"] = "UNKNOWN_FORMAT"
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertTrue(any(f.evidence["observation"] == "output_file_format_not_in_runtime_enum" for f in outcome.findings))

    def test_missing_required_settings_is_unverifiable(self):
        factory = ContextFactory()
        factory.blender.format_settings = {"file_format": "PNG"}
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.UNVERIFIABLE)


    def test_all_out009_messages_and_recommendations_format(self):
        scenarios = []

        factory = ContextFactory()
        factory.blender.format_settings.update({"media_type": "VIDEO", "file_format": "PNG"})
        scenarios.append(checks.check_format_specific_output_constraints(factory.context()))

        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4", "ffmpeg_codec": "H264",
            "ffmpeg_audio_codec": "NONE",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("H264",),
            "ffmpeg_audio_codec_enum_items": ("NONE",),
            "ffmpeg_minrate": 5000, "ffmpeg_maxrate": 1000,
        })
        scenarios.append(checks.check_format_specific_output_constraints(factory.context()))

        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "MPEG4", "ffmpeg_codec": "NONE",
            "ffmpeg_audio_codec": "NONE",
            "ffmpeg_format_enum_items": ("MPEG4",),
            "ffmpeg_codec_enum_items": ("NONE",),
            "ffmpeg_audio_codec_enum_items": ("NONE",),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        scenarios.append(checks.check_format_specific_output_constraints(factory.context()))

        factory = ContextFactory()
        factory.blender.format_settings = {"file_format": "PNG"}
        scenarios.append(checks.check_format_specific_output_constraints(factory.context()))

        for outcome in scenarios:
            for finding in outcome.findings:
                i18n.t_strict(finding.title_key)
                i18n.t_strict(finding.message_key, **dict(finding.message_args))
                if finding.recommendation_key:
                    i18n.t_strict(finding.recommendation_key)

    def test_unknown_container_codec_pair_is_not_guessed(self):
        factory = ContextFactory()
        factory.blender.format_settings.update({
            "media_type": "VIDEO", "file_format": "FFMPEG",
            "ffmpeg_format": "QUICKTIME", "ffmpeg_codec": "AV1",
            "ffmpeg_audio_codec": "AAC",
            "ffmpeg_format_enum_items": ("QUICKTIME",),
            "ffmpeg_codec_enum_items": ("AV1",),
            "ffmpeg_audio_codec_enum_items": ("AAC",),
            "ffmpeg_minrate": 0, "ffmpeg_maxrate": 0,
        })
        outcome = checks.check_format_specific_output_constraints(factory.context())
        self.assertIs(outcome.status, status.ExecutionStatus.PASSED)


class OutputFormatInspectorAdapterTests(unittest.TestCase):
    def test_reads_media_type_and_ffmpeg_settings_as_scalar_snapshot(self):
        class RNAProperty:
            def __init__(self, identifier, kind, enum_items=()):
                self.identifier = identifier
                self.type = kind
                self.enum_items = [type("EnumItem", (), {"identifier": item}) for item in enum_items]

        class RNAProperties(dict):
            def get(self, key, default=None):
                return super().get(key, default)

        image = type("ImageSettings", (), {})()
        image.media_type = "VIDEO"
        image.file_format = "FFMPEG"
        image.color_mode = "RGB"
        image.color_depth = "8"
        image.bl_rna = type("RNA", (), {"properties": RNAProperties({
            "media_type": RNAProperty("media_type", "ENUM", ("IMAGE", "VIDEO")),
            "file_format": RNAProperty("file_format", "ENUM", ("PNG", "FFMPEG")),
        })})()
        ffmpeg = type("FFmpegSettings", (), {})()
        ffmpeg.format = "MPEG4"
        ffmpeg.codec = "H264"
        ffmpeg.audio_codec = "AAC"
        ffmpeg.bl_rna = type("RNA", (), {"properties": RNAProperties({
            "format": RNAProperty("format", "ENUM", ("MPEG4",)),
            "codec": RNAProperty("codec", "ENUM", ("H264",)),
            "audio_codec": RNAProperty("audio_codec", "ENUM", ("AAC",)),
        })})()
        scene = type("Scene", (), {"render": type("Render", (), {"image_settings": image, "ffmpeg": ffmpeg})()})()
        snapshot = inspector_module.BlenderInspector(scene).output_format_settings()
        self.assertEqual(snapshot["media_type"], "VIDEO")
        self.assertEqual(snapshot["file_format"], "FFMPEG")
        self.assertEqual(snapshot["ffmpeg_format"], "MPEG4")
        self.assertEqual(snapshot["ffmpeg_codec"], "H264")
        self.assertEqual(snapshot["ffmpeg_audio_codec"], "AAC")
        self.assertEqual(snapshot["media_type_enum_items"], ("IMAGE", "VIDEO"))
        self.assertEqual(snapshot["ffmpeg_codec_enum_items"], ("H264",))


if __name__ == "__main__":
    unittest.main()
