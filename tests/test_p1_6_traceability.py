"""P1-6: versioned evidence and source-provenance contract tests."""

from __future__ import annotations

import ast
import importlib
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import MappingProxyType

import test_p0_regressions as support

support._install_bpy_stub()

result = importlib.import_module("rdc_fix_work.core.result")
traceability = importlib.import_module("rdc_fix_work.core.traceability")
severity = importlib.import_module("rdc_fix_work.core.severity")
confidence = importlib.import_module("rdc_fix_work.core.confidence")
ids = importlib.import_module("rdc_fix_work.core.ids")
status = importlib.import_module("rdc_fix_work.core.execution_status")
runtime = importlib.import_module("rdc_fix_work.ui.runtime_state")


def source_context(**overrides):
    values = {
        "schema_version": 1,
        "module": "scene",
        "modules": ("scene",),
        "owner_type": "scene",
        "owner_name": "Scene",
        "property_path": "Scene.camera",
        "references": (),
    }
    values.update(overrides)
    return values


def make_finding(**overrides):
    values = {
        "check_id": ids.RDC_SCENE_002,
        "title_key": "scene.camera.missing.title",
        "message_key": "scene.camera.missing.message",
        "default_severity": severity.Severity.ERROR,
        "confidence": confidence.Confidence.HIGH,
        "source_context": source_context(),
        "evidence": traceability.make_evidence(
            "active_render_camera_unassigned",
            active_camera_assigned=False,
        ),
    }
    values.update(overrides)
    return result.DiagnosticFinding(**values)


class EvidenceSchemaTests(unittest.TestCase):
    def test_builder_adds_version_and_observation(self):
        evidence = traceability.make_evidence("file_missing", is_missing=True)
        self.assertEqual(evidence["schema_version"], 1)
        self.assertEqual(evidence["observation"], "file_missing")
        traceability.validate_evidence_payload(evidence)

    def test_builder_rejects_blank_observation(self):
        with self.assertRaises(TypeError):
            traceability.make_evidence(" ")

    def test_builder_reserves_schema_fields(self):
        with self.assertRaises(ValueError):
            traceability.make_evidence("valid", schema_version=2)
        with self.assertRaises(ValueError):
            traceability.make_evidence("valid", observation="overridden")

    def test_validator_rejects_missing_version(self):
        with self.assertRaises(ValueError):
            traceability.validate_evidence_payload({"observation": "file_missing"})

    def test_validator_rejects_wrong_version(self):
        with self.assertRaises(ValueError):
            traceability.validate_evidence_payload({"schema_version": 2, "observation": "x"})

    def test_validator_rejects_boolean_version(self):
        with self.assertRaises(ValueError):
            traceability.validate_evidence_payload({"schema_version": True, "observation": "x"})

    def test_validator_rejects_empty_observation(self):
        with self.assertRaises(ValueError):
            traceability.validate_evidence_payload({"schema_version": 1, "observation": " "})


class SourceContextSchemaTests(unittest.TestCase):
    def test_builder_produces_canonical_context(self):
        context = traceability.make_source_context(
            module="scene",
            owner_type="material",
            owner_name="Material",
            property_path="Material.node_tree.nodes",
        )
        traceability.validate_source_context_payload(context)
        self.assertEqual(context["modules"], ("scene",))

    def test_unknown_owner_name_is_allowed_without_fabrication(self):
        context = source_context(owner_name=None)
        traceability.validate_source_context_payload(context)
        self.assertIsNone(context["owner_name"])

    def test_multiple_modules_requires_all_origins(self):
        context = source_context(
            module="multiple",
            modules=("scene", "compositor"),
        )
        traceability.validate_source_context_payload(context)

    def test_multiple_module_marker_rejects_single_module(self):
        context = source_context(module="multiple", modules=("scene",))
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_unknown_source_module_is_rejected(self):
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(source_context(module="checks"))

    def test_missing_schema_keys_are_rejected(self):
        context = source_context()
        del context["property_path"]
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_unknown_schema_keys_are_rejected(self):
        context = source_context(unexpected="value")
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_duplicate_modules_are_rejected(self):
        context = source_context(modules=("scene", "scene"))
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_reference_requires_real_source_owner(self):
        context = source_context(references=({"module": "compositor", "owner_type": "node"},))
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_reference_module_is_limited_to_scene_or_compositor(self):
        context = source_context(references=({
            "module": "external_dependencies",
            "owner_type": "resource",
            "owner_name": "Texture",
        },))
        with self.assertRaises(ValueError):
            traceability.validate_source_context_payload(context)

    def test_compositor_provenance_is_preserved(self):
        context = traceability.make_source_context(
            module="compositor",
            owner_type="resource_group",
            owner_name="HDRI",
            property_path="Image.filepath",
            references=({
                "module": "compositor",
                "owner_type": "compositor_node",
                "owner_name": "Compositor",
                "node_name": "Environment Texture",
                "resource_detail": "Environment texture node references this image.",
            },),
        )
        traceability.validate_source_context_payload(context)
        self.assertEqual(context["references"][0]["module"], "compositor")


class DiagnosticFindingTraceabilityTests(unittest.TestCase):
    def test_finding_requires_evidence(self):
        with self.assertRaises(ValueError):
            make_finding(evidence={})

    def test_finding_requires_versioned_evidence(self):
        with self.assertRaises(ValueError):
            make_finding(evidence={"observation": "missing"})

    def test_finding_requires_observation(self):
        with self.assertRaises(ValueError):
            make_finding(evidence={"schema_version": 1})

    def test_finding_requires_structured_source_context(self):
        with self.assertRaises(ValueError):
            make_finding(source_context={})

    def test_finding_recursively_freezes_source_references(self):
        finding = make_finding(source_context=source_context(
            references=({
                "module": "scene",
                "owner_type": "material",
                "owner_name": "Material",
                "object_name": "Cube",
            },),
        ))
        self.assertIsInstance(finding.source_context, MappingProxyType)
        self.assertIsInstance(finding.source_context["references"][0], MappingProxyType)
        with self.assertRaises(TypeError):
            finding.source_context["references"][0]["owner_name"] = "Changed"

    def test_external_finding_marks_target_dependency(self):
        finding = make_finding(
            check_id=ids.RDC_EXT_001,
            target_dependency=True,
            source_context=source_context(
                module="compositor",
                modules=("compositor",),
                owner_type="external_resource_group",
                owner_name="HDRI",
                property_path="Image.filepath",
                references=({
                    "module": "compositor",
                    "owner_type": "compositor_node",
                    "owner_name": "Compositor",
                    "node_name": "Environment Texture",
                },),
            ),
            evidence=traceability.make_evidence(
                "external_resource_missing",
                availability_state="missing",
                resource_kinds=("image",),
            ),
        )
        self.assertTrue(finding.target_dependency)
        self.assertEqual(finding.source_context["module"], "compositor")


class ProductionFindingCoverageTests(unittest.TestCase):
    def test_every_production_finding_declares_evidence_and_source_context(self):
        checks_root = Path(__file__).resolve().parents[1] / "checks"
        finding_count = 0
        for source_file in checks_root.glob("*.py"):
            tree = ast.parse(source_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                if not isinstance(node.func, ast.Name) or node.func.id != "DiagnosticFinding":
                    continue
                finding_count += 1
                kwargs = {item.arg for item in node.keywords if item.arg}
                self.assertIn("evidence", kwargs, f"{source_file.name}:{node.lineno}")
                self.assertIn("source_context", kwargs, f"{source_file.name}:{node.lineno}")
        self.assertGreater(finding_count, 0)


class ProductionCompositorTraceabilityTests(unittest.TestCase):
    def setUp(self):
        self.compositor = importlib.import_module("rdc_fix_work.checks.compositor")
        read_only = importlib.import_module("rdc_fix_work.core.read_only")
        from types import SimpleNamespace

        self.blender = SimpleNamespace(
            compositor_enabled=lambda: True,
            compositor_tree_available=lambda: True,
            active_scene_name=lambda: None,
            compositor_tree_name=lambda: None,
            composite_node_present=lambda: False,
        )
        self.context = read_only.CheckContext(
            audit_id="compositor-traceability-test",
            blender=self.blender,
            filesystem=object(),
            paths=object(),
            resources=object(),
        )

    def test_enabled_finding_does_not_fabricate_scene_reference(self):
        outcome = self.compositor.check_compositor_enabled(self.context)
        finding = outcome.findings[0]
        self.assertIsNone(finding.source_context["owner_name"])
        self.assertEqual(finding.source_context["references"], ())

    def test_missing_output_finding_does_not_fabricate_scene_reference(self):
        outcome = self.compositor.check_composite_output(self.context)
        finding = outcome.findings[0]
        self.assertIsNone(finding.source_context["owner_name"])
        self.assertEqual(finding.source_context["references"], ())

    def test_known_scene_name_is_preserved_as_real_reference(self):
        self.blender.active_scene_name = lambda: "Compositor Test Scene"
        outcome = self.compositor.check_compositor_enabled(self.context)
        finding = outcome.findings[0]
        self.assertEqual(
            finding.source_context["references"][0]["owner_name"],
            "Compositor Test Scene",
        )


class RuntimeTraceabilityDisplayTests(unittest.TestCase):
    def test_runtime_state_preserves_evidence_and_source_lines(self):
        finding = make_finding()
        execution = result.CheckExecution(
            check_id=finding.check_id,
            status=status.ExecutionStatus.WITH_FINDINGS,
            findings=(finding,),
        )
        scope = result.AuditScope(
            kind=result.ScopeKind.CHECK,
            requested_check_ids=(finding.check_id,),
        )
        report = result.AuditReport.new(
            audit_id="traceability-test",
            profile_id="LOCAL_WORKSTATION",
            product_version="1.0.8",
            blender_version="5.2.3 LTS",
            scope=scope,
            checks=(execution,),
        )
        state = runtime.RuntimeAuditState()
        state.set_report(report, lambda key, **args: key)
        row = state.findings[0]
        self.assertIn("Observation: active_render_camera_unassigned", row.evidence_lines)
        self.assertTrue(any("Source: scene / scene: Scene" in line for line in row.source_lines))

    def test_runtime_state_displays_multiple_origins_and_reference_details(self):
        finding = make_finding(
            check_id=ids.RDC_EXT_001,
            target_dependency=True,
            source_context=traceability.make_source_context(
                module="compositor",
                modules=("scene", "compositor"),
                owner_type="external_resource_group",
                owner_name="HDRI",
                property_path="Image.filepath",
                references=({
                    "module": "compositor",
                    "owner_type": "compositor_node",
                    "owner_name": "Compositor",
                    "node_name": "Environment Texture",
                    "resource_detail": "Environment texture node references this image.",
                },),
            ),
            evidence=traceability.make_evidence(
                "external_resource_missing", availability_state="missing"
            ),
        )
        execution = result.CheckExecution(
            check_id=finding.check_id,
            status=status.ExecutionStatus.WITH_FINDINGS,
            findings=(finding,),
        )
        scope = result.AuditScope(
            kind=result.ScopeKind.CHECK,
            requested_check_ids=(finding.check_id,),
        )
        report = result.AuditReport.new(
            audit_id="traceability-multiple-origin-test",
            profile_id="LOCAL_WORKSTATION",
            product_version="1.0.8",
            blender_version="5.2.3 LTS",
            scope=scope,
            checks=(execution,),
        )
        state = runtime.RuntimeAuditState()
        state.set_report(report, lambda key, **args: key)
        lines = state.findings[0].source_lines
        self.assertTrue(any("Source modules: scene, compositor" in line for line in lines))
        self.assertTrue(any("Reference detail: Environment texture node references this image." in line for line in lines))


if __name__ == "__main__":
    unittest.main()
