# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender smoke test for P1-4 path-resolution semantics.

Run after installing/enabling RDC 1.0.6 and opening a saved, clean .blend:
    p = r"...\\blender_p1_4_path_semantics_smoke_test.py"
    exec(compile(open(p, encoding="utf-8").read(), p, "exec"))

The script does not create files or Blender datablocks. Synthetic filesystem
errors are injected with scoped mocks and restored immediately.
"""

from __future__ import annotations

import errno
import importlib
import json
import os
import sys
import tempfile
import uuid
from unittest.mock import patch

import bpy


baseline_dirty = bool(getattr(bpy.data, "is_dirty", False))


def _load_package_module(suffix: str):
    candidates = [name for name in sys.modules if name.endswith(suffix)]
    if candidates:
        return importlib.import_module(candidates[0])
    return importlib.import_module(
        "bl_ext.user_default.render_delivery_check" + suffix
    )


paths_module = _load_package_module(".inspection.paths")
filesystem_module = _load_package_module(".inspection.filesystem")
path_results_module = _load_package_module(".core.path_results")
read_only_module = _load_package_module(".core.read_only")
external_checks_module = _load_package_module(".checks.external_dependencies")
project_checks_module = _load_package_module(".checks.project")
output_checks_module = _load_package_module(".checks.render_output")
severity_module = _load_package_module(".core.severity")

PathResolver = paths_module.PathResolver
FilesystemInspector = filesystem_module.FilesystemInspector
PathResolutionStatus = path_results_module.PathResolutionStatus
FilesystemState = path_results_module.FilesystemState
FilesystemObservation = path_results_module.FilesystemObservation
ResourceId = read_only_module.ResourceId
ResourceKind = read_only_module.ResourceKind
Severity = severity_module.Severity

cases = {}
errors = []


def record(name, passed, detail=""):
    cases[name] = {"pass": bool(passed), "detail": detail}


def expect(name, condition, detail=""):
    record(name, bool(condition), detail)
    if not condition:
        errors.append(name)


def run():
    project_root = bpy.path.abspath("//") if bpy.data.filepath else None
    resolver = PathResolver(project_root)

    blender_relative = resolver.resolve_detailed("//textures/albedo.exr")
    expect(
        "blender_relative_path_resolves_from_saved_project_root",
        blender_relative.status is PathResolutionStatus.RESOLVED
        and blender_relative.resolved_path == os.path.normpath(
            os.path.join(project_root, "textures", "albedo.exr")
        ),
        "Blender // paths resolve against the saved .blend directory.",
    )

    no_base = PathResolver(None).resolve_detailed("//textures/albedo.exr")
    expect(
        "blender_relative_without_base_is_unresolved_not_missing",
        no_base.status is PathResolutionStatus.UNRESOLVED_BASE,
        "An unsaved-project relative path is not interpreted against CWD.",
    )

    plain_relative = resolver.resolve_detailed("textures/albedo.exr")
    expect(
        "plain_relative_path_is_not_guessed",
        plain_relative.status is PathResolutionStatus.UNRESOLVED_BASE,
        "Plain relative OS paths have no implicit base.",
    )

    empty = resolver.resolve_detailed("")
    expect(
        "empty_path_is_distinct",
        empty.status is PathResolutionStatus.EMPTY,
        "An empty path is not represented as a missing file.",
    )

    invalid = resolver.resolve_detailed("invalid\x00path")
    expect(
        "invalid_path_is_distinct",
        invalid.status is PathResolutionStatus.INVALID,
        "Invalid path syntax is not represented as a missing file.",
    )

    filesystem = FilesystemInspector()
    project_observation = filesystem.inspect_path(bpy.data.filepath) if bpy.data.filepath else None
    expect(
        "current_saved_blend_is_present_file",
        project_observation is not None
        and project_observation.state is FilesystemState.PRESENT
        and project_observation.object_type == "file",
        "The current saved blend file is observed as a regular file.",
    )

    missing_candidate = os.path.join(
        tempfile.gettempdir(),
        "rdc_p1_4_never_created_" + uuid.uuid4().hex + ".bin",
    )
    missing_observation = filesystem.inspect_path(missing_candidate)
    expect(
        "explicit_file_not_found_is_missing",
        missing_observation.state is FilesystemState.MISSING,
        "FileNotFoundError is reported as confirmed missing.",
    )

    with patch(
        "bl_ext.user_default.render_delivery_check.inspection.filesystem.os.stat",
        side_effect=PermissionError(errno.EACCES, "permission denied"),
    ):
        denied = filesystem.inspect_path("/rdc/restricted/resource.bin")
    expect(
        "explicit_permission_denial_is_access_denied",
        denied.state is FilesystemState.ACCESS_DENIED,
        "Only explicit metadata permission denial is classified as ACCESS_DENIED.",
    )

    with patch(
        "bl_ext.user_default.render_delivery_check.inspection.filesystem.os.stat",
        side_effect=OSError(errno.EIO, "I/O error"),
    ):
        io_error = filesystem.inspect_path("/rdc/device/resource.bin")
    expect(
        "generic_os_error_is_unverifiable_not_missing",
        io_error.state is FilesystemState.UNVERIFIABLE,
        "Unexpected OS errors do not become false missing-file findings.",
    )

    network_error = FileNotFoundError(errno.ENOENT, "network path unavailable")
    network_error.winerror = 53
    with patch(
        "bl_ext.user_default.render_delivery_check.inspection.filesystem.os.stat",
        side_effect=network_error,
    ):
        network_unavailable = filesystem.inspect_path(
            r"\\render-farm\assets\texture.exr"
        )
    expect(
        "windows_network_path_unavailable_is_unverifiable_not_missing",
        network_unavailable.state is FilesystemState.UNVERIFIABLE
        and network_unavailable.reason == "network_path_or_device_unavailable"
        and network_unavailable.error_code == 53,
        "Windows network-path errors retain the native WinError and are not misreported as missing assets.",
    )

    missing_resource = ResourceId(
        kind=ResourceKind.IMAGE,
        name="MissingImageFixture",
        file_path="//textures/missing_fixture.exr",
    )

    class StaticFilesystem:
        def __init__(self, observation):
            self.observation = observation

        def inspect_path(self, _path):
            return self.observation

    def resource_context(path_resolver, observation):
        return type("Context", (), {
            "blender": type("Blender", (), {
                "used_images": staticmethod(lambda: (missing_resource,)),
                "tiled_images": staticmethod(lambda: ()),
            })(),
            "paths": path_resolver,
            "filesystem": StaticFilesystem(observation),
        })()

    missing_outcome = external_checks_module.check_missing_images(
        resource_context(
            resolver,
            FilesystemObservation(FilesystemState.MISSING, reason="path_not_found"),
        )
    )
    expect(
        "external_missing_resource_is_error",
        missing_outcome.status.value == "with_findings"
        and any(f.default_severity is Severity.ERROR for f in missing_outcome.findings)
        and missing_outcome.findings[0].evidence.get("availability_state") == "missing",
        "Confirmed absent resources remain ERROR with high-confidence missing evidence.",
    )

    denied_outcome = external_checks_module.check_missing_images(
        resource_context(
            resolver,
            FilesystemObservation(
                FilesystemState.ACCESS_DENIED,
                reason="metadata_access_denied",
                error_code=errno.EACCES,
            ),
        )
    )
    expect(
        "external_access_denied_is_unverifiable_not_missing",
        denied_outcome.status.value == "unverifiable"
        and all(f.default_severity is Severity.WARNING for f in denied_outcome.findings)
        and denied_outcome.findings[0].evidence.get("filesystem_state") == "access_denied",
        "Permission denial is UNVERIFIABLE, not a confirmed missing file.",
    )

    unknown_outcome = external_checks_module.check_missing_images(
        resource_context(
            resolver,
            FilesystemObservation(
                FilesystemState.UNVERIFIABLE,
                reason="filesystem_metadata_error",
                error_code=errno.EIO,
            ),
        )
    )
    expect(
        "external_generic_io_error_is_unverifiable_not_missing",
        unknown_outcome.status.value == "unverifiable"
        and unknown_outcome.findings[0].evidence.get("filesystem_state") == "unverifiable",
        "Unexpected metadata errors remain UNVERIFIABLE.",
    )

    unresolved_outcome = external_checks_module.check_missing_images(
        resource_context(
            PathResolver(None),
            FilesystemObservation(FilesystemState.MISSING, reason="not_used"),
        )
    )
    expect(
        "external_unresolved_base_does_not_query_filesystem_as_missing",
        unresolved_outcome.status.value == "unverifiable"
        and unresolved_outcome.findings[0].evidence.get("path_resolution_status") == "unresolved_base",
        "An unresolved base is distinguished before any filesystem lookup.",
    )

    output_context = type("OutputContext", (), {
        "blender": type("OutputBlender", (), {
            "output_path": staticmethod(lambda: "//renders/frame_####"),
        })(),
        "paths": PathResolver(None),
        "filesystem": filesystem,
    })()
    output_outcome = output_checks_module.check_output_dir_exists(output_context)
    expect(
        "output_directory_unresolved_base_is_unverifiable",
        output_outcome.status.value == "unverifiable"
        and output_outcome.findings[0].evidence.get("path_resolution_status") == "unresolved_base",
        "Output directory availability is not reported missing without a resolvable base.",
    )

    final_dirty = bool(getattr(bpy.data, "is_dirty", False))
    return {
        "blender_version": bpy.app.version_string,
        "baseline_dirty": baseline_dirty,
        "final_dirty": final_dirty,
        "read_only_observation": (
            "unchanged_clean_baseline" if not baseline_dirty and not final_dirty
            else "inconclusive_baseline_dirty" if baseline_dirty
            else "dirty_state_changed"
        ),
        "cases": cases,
        "failed_cases": [name for name, result in cases.items() if not result["pass"]],
        "errors": errors,
        "result": (
            "FAIL" if errors or any(not item["pass"] for item in cases.values())
            else "PASS" if not baseline_dirty and not final_dirty
            else "INCONCLUSIVE"
        ),
    }


try:
    report = run()
except Exception as exc:
    report = {
        "blender_version": bpy.app.version_string,
        "baseline_dirty": baseline_dirty,
        "errors": [f"{type(exc).__name__}: {exc}"],
        "result": "FAIL",
    }

print("RDC 1.0.6 P1-4 PATH SEMANTICS SMOKE TEST")
print(json.dumps(report, indent=2, sort_keys=True))
