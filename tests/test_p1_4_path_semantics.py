"""Regression tests for P1-4 path resolution and filesystem semantics."""

from __future__ import annotations

import errno
import importlib
import os
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


PACKAGE = "rdc_fix_work"


def _load_package_if_needed() -> None:
    if PACKAGE in sys.modules:
        return
    package_root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        PACKAGE,
        package_root / "__init__.py",
        submodule_search_locations=[str(package_root)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[PACKAGE] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)


_load_package_if_needed()


class PathResolverSemanticsTests(unittest.TestCase):
    def setUp(self):
        module = importlib.import_module(f"{PACKAGE}.inspection.paths")
        results = importlib.import_module(f"{PACKAGE}.core.path_results")
        self.PathResolver = module.PathResolver
        self.PathResolutionStatus = results.PathResolutionStatus

    def test_blender_relative_path_resolves_against_known_project_root(self):
        with TemporaryDirectory() as root:
            result = self.PathResolver(root).resolve_detailed("//textures/a.png")
            self.assertIs(result.status, self.PathResolutionStatus.RESOLVED)
            self.assertEqual(
                result.resolved_path,
                os.path.normpath(os.path.join(root, "textures", "a.png")),
            )

    def test_blender_relative_path_without_project_root_is_unresolved_base(self):
        result = self.PathResolver(None).resolve_detailed("//textures/a.png")
        self.assertIs(result.status, self.PathResolutionStatus.UNRESOLVED_BASE)
        self.assertEqual(result.reason, "saved_project_base_unavailable")
        self.assertIsNone(result.resolved_path)

    def test_plain_relative_path_is_not_guessed_against_cwd(self):
        resolver = self.PathResolver(os.getcwd())
        result = resolver.resolve_detailed("textures/a.png")
        self.assertIs(result.status, self.PathResolutionStatus.UNRESOLVED_BASE)
        self.assertEqual(result.reason, "plain_relative_path_has_no_defined_base")

    def test_empty_path_is_distinct_from_unresolved_base(self):
        result = self.PathResolver(None).resolve_detailed("")
        self.assertIs(result.status, self.PathResolutionStatus.EMPTY)

    def test_invalid_nul_path_is_not_treated_as_missing(self):
        result = self.PathResolver(os.getcwd()).resolve_detailed("bad\x00path")
        self.assertIs(result.status, self.PathResolutionStatus.INVALID)

    def test_native_absolute_path_resolves(self):
        with TemporaryDirectory() as root:
            absolute = os.path.join(root, "scene.blend")
            result = self.PathResolver(root).resolve_detailed(absolute)
            self.assertIs(result.status, self.PathResolutionStatus.RESOLVED)
            self.assertEqual(result.resolved_path, os.path.normpath(absolute))

    def test_legacy_resolve_returns_none_for_unresolved_input(self):
        resolver = self.PathResolver(None)
        self.assertIsNone(resolver.resolve("//textures/a.png"))
        self.assertIsNone(resolver.resolve("textures/a.png"))


class FilesystemObservationTests(unittest.TestCase):
    def setUp(self):
        module = importlib.import_module(f"{PACKAGE}.inspection.filesystem")
        results = importlib.import_module(f"{PACKAGE}.core.path_results")
        self.FilesystemInspector = module.FilesystemInspector
        self.FilesystemState = results.FilesystemState

    def test_existing_file_and_directory_are_distinguished(self):
        inspector = self.FilesystemInspector()
        with TemporaryDirectory() as root:
            file_path = os.path.join(root, "asset.exr")
            Path(file_path).write_bytes(b"data")
            file_result = inspector.inspect_path(file_path)
            dir_result = inspector.inspect_path(root)
        self.assertIs(file_result.state, self.FilesystemState.PRESENT)
        self.assertEqual(file_result.object_type, "file")
        self.assertIs(dir_result.state, self.FilesystemState.PRESENT)
        self.assertEqual(dir_result.object_type, "directory")

    def test_file_not_found_is_missing(self):
        result = self.FilesystemInspector().inspect_path(
            os.path.join(os.getcwd(), "rdc_missing_path_semantics_test.file")
        )
        self.assertIs(result.state, self.FilesystemState.MISSING)
        self.assertEqual(result.reason, "path_not_found")

    def test_permission_error_is_access_denied(self):
        inspector = self.FilesystemInspector()
        denied = PermissionError(errno.EACCES, "permission denied")
        with patch("rdc_fix_work.inspection.filesystem.os.stat", side_effect=denied):
            result = inspector.inspect_path("/restricted/asset.exr")
        self.assertIs(result.state, self.FilesystemState.ACCESS_DENIED)
        self.assertEqual(result.reason, "metadata_access_denied")

    def test_generic_os_error_is_unverifiable_not_missing(self):
        inspector = self.FilesystemInspector()
        io_error = OSError(errno.EIO, "I/O error")
        with patch("rdc_fix_work.inspection.filesystem.os.stat", side_effect=io_error):
            result = inspector.inspect_path("/device/asset.exr")
        self.assertIs(result.state, self.FilesystemState.UNVERIFIABLE)
        self.assertEqual(result.reason, "filesystem_metadata_error")

    def test_not_a_directory_is_unverifiable_not_missing(self):
        inspector = self.FilesystemInspector()
        with patch(
            "rdc_fix_work.inspection.filesystem.os.stat",
            side_effect=NotADirectoryError(errno.ENOTDIR, "not a directory"),
        ):
            result = inspector.inspect_path("/file-as-parent/asset.exr")
        self.assertIs(result.state, self.FilesystemState.UNVERIFIABLE)

    def test_windows_network_path_unavailable_is_unverifiable_not_missing(self):
        inspector = self.FilesystemInspector()
        network_error = FileNotFoundError(errno.ENOENT, "network path unavailable")
        network_error.winerror = 53
        with patch(
            "rdc_fix_work.inspection.filesystem.os.stat",
            side_effect=network_error,
        ):
            result = inspector.inspect_path(r"\\render-farm\assets\texture.exr")
        self.assertIs(result.state, self.FilesystemState.UNVERIFIABLE)
        self.assertEqual(result.reason, "network_path_or_device_unavailable")
        self.assertEqual(result.error_code, 53)

    def test_windows_native_access_denied_code_is_access_denied(self):
        inspector = self.FilesystemInspector()
        denied = PermissionError(errno.EACCES, "network access denied")
        denied.winerror = 65
        with patch(
            "rdc_fix_work.inspection.filesystem.os.stat",
            side_effect=denied,
        ):
            result = inspector.inspect_path(r"\\render-farm\restricted\asset.exr")
        self.assertIs(result.state, self.FilesystemState.ACCESS_DENIED)
        self.assertEqual(result.reason, "metadata_access_denied")
        self.assertEqual(result.error_code, 65)

    def test_windows_native_file_not_found_code_is_missing(self):
        inspector = self.FilesystemInspector()
        missing = FileNotFoundError(errno.ENOENT, "file not found")
        missing.winerror = 2
        with patch(
            "rdc_fix_work.inspection.filesystem.os.stat",
            side_effect=missing,
        ):
            result = inspector.inspect_path(r"C:\project\missing.exr")
        self.assertIs(result.state, self.FilesystemState.MISSING)
        self.assertEqual(result.reason, "path_not_found")
        self.assertEqual(result.error_code, 2)


class PathDependentCheckSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.project_checks = importlib.import_module(f"{PACKAGE}.checks.project")
        self.output_checks = importlib.import_module(f"{PACKAGE}.checks.render_output")
        self.ext_checks = importlib.import_module(f"{PACKAGE}.checks.external_dependencies")
        self.path_module = importlib.import_module(f"{PACKAGE}.inspection.paths")
        self.fs_module = importlib.import_module(f"{PACKAGE}.inspection.filesystem")
        self.core = importlib.import_module(f"{PACKAGE}.core.read_only")
        self.results = importlib.import_module(f"{PACKAGE}.core.path_results")
        self.severity = importlib.import_module(f"{PACKAGE}.core.severity")

    def project_context(self, filepath, fs):
        with TemporaryDirectory() as root:
            # Use the absolute project file itself as the known root base here;
            # absolute project filepath resolution does not depend on the temp dir lifetime.
            paths = self.path_module.PathResolver(root)
        return types.SimpleNamespace(
            blender=types.SimpleNamespace(
                project_filepath=lambda: filepath,
                project_is_dirty=lambda: False,
            ),
            paths=paths,
            filesystem=fs,
        )

    def test_project_missing_is_error_with_high_confidence(self):
        class MissingFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.MISSING,
                    reason="path_not_found",
                )
        self_outer = self
        with TemporaryDirectory() as root:
            filepath = os.path.join(root, "missing.blend")
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(project_filepath=lambda: filepath),
                paths=self.path_module.PathResolver(root),
                filesystem=MissingFS(),
            )
            outcome = self.project_checks.check_saved_project_path(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertIs(outcome.findings[0].default_severity, self.severity.Severity.ERROR)
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "missing")

    def test_project_access_denied_is_unverifiable_not_missing(self):
        self_outer = self
        class DeniedFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.ACCESS_DENIED,
                    reason="metadata_access_denied",
                    error_code=errno.EACCES,
                )
        with TemporaryDirectory() as root:
            filepath = os.path.join(root, "scene.blend")
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(project_filepath=lambda: filepath),
                paths=self.path_module.PathResolver(root),
                filesystem=DeniedFS(),
            )
            outcome = self.project_checks.check_saved_project_path(ctx)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(outcome.findings[0].evidence["filesystem_state"], "access_denied")

    def test_external_generic_os_error_is_unverifiable_not_error(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE,
            name="Asset",
            file_path="//textures/asset.exr",
        )
        self_outer = self
        class ErrorFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.UNVERIFIABLE,
                    reason="filesystem_metadata_error",
                    error_code=errno.EIO,
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(used_images=lambda: (resource,), tiled_images=lambda: ()),
                paths=self.path_module.PathResolver(root),
                filesystem=ErrorFS(),
            )
            outcome = self.ext_checks.check_missing_images(ctx)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertIs(outcome.findings[0].default_severity, self.severity.Severity.WARNING)
        self.assertEqual(outcome.findings[0].evidence["filesystem_state"], "unverifiable")

    def test_external_missing_is_confirmed_error(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE,
            name="MissingAsset",
            file_path="//textures/missing.exr",
        )
        self_outer = self
        class MissingFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.MISSING,
                    reason="path_not_found",
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(used_images=lambda: (resource,), tiled_images=lambda: ()),
                paths=self.path_module.PathResolver(root),
                filesystem=MissingFS(),
            )
            outcome = self.ext_checks.check_missing_images(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertIs(outcome.findings[0].default_severity, self.severity.Severity.ERROR)
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "missing")

    def test_external_directory_at_file_path_is_wrong_type_error(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE,
            name="DirectoryInsteadOfImage",
            file_path="//textures/not_an_image.exr",
        )
        self_outer = self
        class DirectoryFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.PRESENT,
                    object_type="directory",
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(used_images=lambda: (resource,), tiled_images=lambda: ()),
                paths=self.path_module.PathResolver(root),
                filesystem=DirectoryFS(),
            )
            outcome = self.ext_checks.check_missing_images(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "wrong_type")

    def test_output_directory_access_denied_is_unverifiable(self):
        self_outer = self
        class DeniedFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.ACCESS_DENIED,
                    reason="metadata_access_denied",
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(output_path="//renders/frame_####"),
                paths=self.path_module.PathResolver(root),
                filesystem=DeniedFS(),
            )
            # output_path is an inspector method rather than a value.
            ctx.blender.output_path = lambda: "//renders/frame_####"
            outcome = self.output_checks.check_output_dir_exists(ctx)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(outcome.findings[0].evidence["filesystem_state"], "access_denied")

    def test_output_parent_file_is_not_reported_as_missing_directory(self):
        self_outer = self
        class FileFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.PRESENT,
                    object_type="file",
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(output_path=lambda: "//renders/frame_####"),
                paths=self.path_module.PathResolver(root),
                filesystem=FileFS(),
            )
            outcome = self.output_checks.check_output_dir_exists(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "wrong_type")

    def test_project_directory_at_blend_filepath_is_wrong_type_error(self):
        self_outer = self
        class DirectoryFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.PRESENT,
                    object_type="directory",
                )
        with TemporaryDirectory() as root:
            filepath = os.path.join(root, "not_a_blend_file.blend")
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(project_filepath=lambda: filepath),
                paths=self.path_module.PathResolver(root),
                filesystem=DirectoryFS(),
            )
            outcome = self.project_checks.check_saved_project_path(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "wrong_type")

    def test_external_access_denied_is_unverifiable_not_missing(self):
        resource = self.core.ResourceId(
            kind=self.core.ResourceKind.IMAGE,
            name="RestrictedAsset",
            file_path="//textures/restricted.exr",
        )
        self_outer = self
        class DeniedFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.ACCESS_DENIED,
                    reason="metadata_access_denied",
                    error_code=errno.EACCES,
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(used_images=lambda: (resource,), tiled_images=lambda: ()),
                paths=self.path_module.PathResolver(root),
                filesystem=DeniedFS(),
            )
            outcome = self.ext_checks.check_missing_images(ctx)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(outcome.findings[0].evidence["filesystem_state"], "access_denied")
        self.assertIs(outcome.findings[0].default_severity, self.severity.Severity.WARNING)

    def test_output_path_without_known_base_is_unverifiable(self):
        ctx = types.SimpleNamespace(
            blender=types.SimpleNamespace(output_path=lambda: "//renders/frame_####"),
            paths=self.path_module.PathResolver(None),
            filesystem=self.fs_module.FilesystemInspector(),
        )
        outcome = self.output_checks.check_output_dir_exists(ctx)
        self.assertEqual(outcome.status.value, "unverifiable")
        self.assertEqual(
            outcome.findings[0].evidence["path_resolution_status"],
            "unresolved_base",
        )

    def test_missing_output_directory_is_confirmed_error(self):
        self_outer = self
        class MissingFS:
            def inspect_path(self, _path):
                return self_outer.results.FilesystemObservation(
                    self_outer.results.FilesystemState.MISSING,
                    reason="path_not_found",
                )
        with TemporaryDirectory() as root:
            ctx = types.SimpleNamespace(
                blender=types.SimpleNamespace(output_path=lambda: "//renders/frame_####"),
                paths=self.path_module.PathResolver(root),
                filesystem=MissingFS(),
            )
            outcome = self.output_checks.check_output_dir_exists(ctx)
        self.assertEqual(outcome.status.value, "with_findings")
        self.assertIs(outcome.findings[0].default_severity, self.severity.Severity.ERROR)
        self.assertEqual(outcome.findings[0].evidence["availability_state"], "missing")


if __name__ == "__main__":
    unittest.main()
