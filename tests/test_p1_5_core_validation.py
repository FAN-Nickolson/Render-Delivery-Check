"""Strict validation tests for RDC Core result and context contracts."""

from __future__ import annotations

import importlib
import unittest
from datetime import datetime, timezone
from types import MappingProxyType, SimpleNamespace

import test_p0_regressions as support  # installs the bpy stub and package

support._install_bpy_stub()

result = importlib.import_module("rdc_fix_work.core.result")
ids = importlib.import_module("rdc_fix_work.core.ids")
read_only = importlib.import_module("rdc_fix_work.core.read_only")
severity = importlib.import_module("rdc_fix_work.core.severity")
confidence = importlib.import_module("rdc_fix_work.core.confidence")
status = importlib.import_module("rdc_fix_work.core.execution_status")
runner_module = importlib.import_module("rdc_fix_work.core.runner")
policy_module = importlib.import_module("rdc_fix_work.core.policy")


def make_finding(**overrides):
    values = {
        "check_id": ids.RDC_PROJ_001,
        "title_key": "project.saved.title",
        "message_key": "project.saved.message",
        "default_severity": severity.Severity.WARNING,
        "message_args": {"reason": "not_saved"},
        "confidence": confidence.Confidence.HIGH,
        "target_dependency": False,
        "source_context": {
            "schema_version": 1, "module": "project", "modules": ("project",),
            "owner_type": "project_context", "owner_name": None,
            "property_path": "bpy.data.filepath", "references": (),
        },
        "evidence": {"schema_version": 1, "observation": "project_not_saved", "saved": False, "count": 1},
    }
    values.update(overrides)
    return result.DiagnosticFinding(**values)


def make_scope(check_id=ids.RDC_PROJ_001):
    return result.AuditScope(
        kind=result.ScopeKind.CHECK,
        requested_check_ids=(check_id,),
    )


def make_execution(check_id=ids.RDC_PROJ_001):
    return result.CheckExecution(
        check_id=check_id,
        status=status.ExecutionStatus.PASSED,
    )


def make_report(**overrides):
    values = {
        "audit_id": "audit-001",
        "timestamp": datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc),
        "profile_id": "LOCAL_WORKSTATION",
        "product_version": "1.0.6",
        "blender_version": "5.2.3 LTS",
        "scope": make_scope(),
        "checks": (make_execution(),),
    }
    values.update(overrides)
    return result.AuditReport(**values)


class CheckIdValidationTests(unittest.TestCase):
    def test_accepts_canonical_check_id(self):
        self.assertIs(
            ids.module_for_check_id("RDC-PROJ-001"),
            ids.ModuleName.PROJECT,
        )

    def test_rejects_non_string_check_id(self):
        with self.assertRaises(TypeError):
            ids.module_for_check_id(None)

    def test_rejects_non_numeric_suffix(self):
        for value in ("RDC-PROJ-ABC", "RDC-PROJ-1A2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ids.module_for_check_id(value)

    def test_rejects_non_canonical_shapes(self):
        for value in (
            "RDC-PROJ-001-extra",
            "RDC-proj-001",
            " RDC-PROJ-001",
            "RDC-PROJ-01",
            "RDC-PROJ-0001",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ids.module_for_check_id(value)

    def test_still_rejects_tombstoned_id(self):
        with self.assertRaisesRegex(ValueError, "Tombstoned"):
            ids.module_for_check_id("RDC-COMP-012")


class DiagnosticFindingValidationTests(unittest.TestCase):
    def test_valid_finding_freezes_nested_mappings(self):
        finding = make_finding()
        self.assertIsInstance(finding.message_args, MappingProxyType)
        self.assertIsInstance(finding.source_context, MappingProxyType)
        with self.assertRaises(TypeError):
            finding.source_context["owner_name"] = "Changed"

    def test_severity_and_confidence_require_enums(self):
        with self.assertRaises(TypeError):
            make_finding(default_severity="warning")
        with self.assertRaises(TypeError):
            make_finding(confidence="high")
        with self.assertRaises(TypeError):
            make_finding(effective_severity="error")

    def test_required_message_keys_must_be_non_empty_strings(self):
        for field_name in ("title_key", "message_key"):
            with self.subTest(field=field_name), self.assertRaises(TypeError):
                make_finding(**{field_name: "   "})

    def test_optional_text_fields_require_string_or_none(self):
        for field_name in ("datablock", "property_path", "file_path", "recommendation_key"):
            with self.subTest(field=field_name), self.assertRaises(TypeError):
                make_finding(**{field_name: 123})

    def test_optional_text_fields_reject_blank_strings(self):
        with self.assertRaises(ValueError):
            make_finding(file_path="  ")

    def test_target_dependency_requires_actual_bool(self):
        with self.assertRaises(TypeError):
            make_finding(target_dependency=1)

    def test_top_level_context_fields_must_be_mappings(self):
        for field_name in ("message_args", "source_context", "evidence"):
            with self.subTest(field=field_name), self.assertRaises(TypeError):
                make_finding(**{field_name: ["not", "a", "mapping"]})

    def test_nested_mapping_keys_must_be_non_empty_strings(self):
        with self.assertRaises(TypeError):
            make_finding(evidence={1: "bad"})
        with self.assertRaises(TypeError):
            make_finding(evidence={"nested": {"": "bad"}})

    def test_non_finite_numbers_are_rejected(self):
        with self.assertRaises(ValueError):
            make_finding(evidence={"measurement": float("nan")})
        with self.assertRaises(ValueError):
            make_finding(evidence={"measurement": float("inf")})

    def test_non_json_values_are_rejected(self):
        with self.assertRaises(TypeError):
            make_finding(evidence={"opaque": object()})


class CheckOutcomeValidationTests(unittest.TestCase):
    def test_status_must_be_enum(self):
        with self.assertRaises(TypeError):
            result.CheckOutcome(status="passed")

    def test_findings_must_be_diagnostic_findings(self):
        with self.assertRaises(TypeError):
            result.CheckOutcome(status=status.ExecutionStatus.UNVERIFIABLE, findings=(object(),))

    def test_passed_and_skipped_reject_findings(self):
        finding = make_finding()
        for state in (status.ExecutionStatus.PASSED, status.ExecutionStatus.SKIPPED):
            with self.subTest(state=state), self.assertRaises(ValueError):
                result.CheckOutcome(status=state, findings=(finding,))

    def test_with_findings_requires_at_least_one_finding(self):
        with self.assertRaises(ValueError):
            result.CheckOutcome(status=status.ExecutionStatus.WITH_FINDINGS)

    def test_checks_cannot_return_execution_error(self):
        with self.assertRaises(ValueError):
            result.CheckOutcome(status=status.ExecutionStatus.EXECUTION_ERROR)

    def test_unverifiable_may_have_optional_evidence_findings(self):
        empty = result.CheckOutcome(status=status.ExecutionStatus.UNVERIFIABLE)
        with_findings = result.CheckOutcome.unverifiable((make_finding(),))
        self.assertEqual(empty.status, status.ExecutionStatus.UNVERIFIABLE)
        self.assertEqual(len(with_findings.findings), 1)


class CheckExecutionValidationTests(unittest.TestCase):
    def test_status_must_be_enum(self):
        with self.assertRaises(TypeError):
            result.CheckExecution(check_id=ids.RDC_PROJ_001, status="passed")

    def test_findings_must_be_diagnostic_findings(self):
        with self.assertRaises(TypeError):
            result.CheckExecution(
                check_id=ids.RDC_PROJ_001,
                status=status.ExecutionStatus.UNVERIFIABLE,
                findings=(object(),),
            )

    def test_finding_must_belong_to_execution_check(self):
        with self.assertRaisesRegex(ValueError, "!= Execution"):
            result.CheckExecution(
                check_id=ids.RDC_PROJ_001,
                status=status.ExecutionStatus.WITH_FINDINGS,
                findings=(make_finding(check_id=ids.RDC_OUT_001),),
            )

    def test_execution_error_requires_non_empty_string(self):
        for value in (None, "", "  "):
            with self.subTest(value=value), self.assertRaises((TypeError, ValueError)):
                result.CheckExecution(
                    check_id=ids.RDC_PROJ_001,
                    status=status.ExecutionStatus.EXECUTION_ERROR,
                    execution_error=value,
                )

    def test_execution_error_must_be_string(self):
        with self.assertRaises(TypeError):
            result.CheckExecution(
                check_id=ids.RDC_PROJ_001,
                status=status.ExecutionStatus.EXECUTION_ERROR,
                execution_error=123,
            )

    def test_non_error_status_rejects_execution_error(self):
        with self.assertRaises(ValueError):
            result.CheckExecution(
                check_id=ids.RDC_PROJ_001,
                status=status.ExecutionStatus.PASSED,
                execution_error="Unexpected",
            )

    def test_all_status_combinations_are_strict(self):
        finding = make_finding()
        valid = (
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.PASSED),
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.WITH_FINDINGS, (finding,)),
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.SKIPPED),
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.UNVERIFIABLE),
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.EXECUTION_ERROR, execution_error="RuntimeError: failed"),
        )
        self.assertEqual(len(valid), 5)

    def test_passed_rejects_findings(self):
        with self.assertRaises(ValueError):
            result.CheckExecution(
                ids.RDC_PROJ_001,
                status.ExecutionStatus.PASSED,
                (make_finding(),),
            )

    def test_with_findings_requires_findings(self):
        with self.assertRaises(ValueError):
            result.CheckExecution(ids.RDC_PROJ_001, status.ExecutionStatus.WITH_FINDINGS)

    def test_skipped_rejects_findings(self):
        with self.assertRaises(ValueError):
            result.CheckExecution(
                ids.RDC_PROJ_001,
                status.ExecutionStatus.SKIPPED,
                (make_finding(),),
            )


class AuditScopeValidationTests(unittest.TestCase):
    def test_kind_must_be_scope_kind(self):
        with self.assertRaises(TypeError):
            result.AuditScope("full", (ids.RDC_PROJ_001,))

    def test_module_must_be_module_enum(self):
        with self.assertRaises(TypeError):
            result.AuditScope(
                result.ScopeKind.MODULE,
                (ids.RDC_PROJ_001,),
                requested_module="project",
            )

    def test_module_scope_checks_must_belong_to_module(self):
        with self.assertRaises(ValueError):
            result.AuditScope(
                result.ScopeKind.MODULE,
                (ids.RDC_OUT_001,),
                requested_module=ids.ModuleName.PROJECT,
            )

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            result.AuditScope(
                result.ScopeKind.FULL,
                (ids.RDC_PROJ_001, ids.RDC_PROJ_001),
            )

    def test_full_scope_rejects_requested_module(self):
        with self.assertRaises(ValueError):
            result.AuditScope(
                result.ScopeKind.FULL,
                (ids.RDC_PROJ_001,),
                requested_module=ids.ModuleName.PROJECT,
            )


class AuditReportValidationTests(unittest.TestCase):
    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            make_report(timestamp=datetime(2026, 12, 6, 12, 0))

    def test_non_datetime_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            make_report(timestamp="2026-12-06T12:00:00Z")

    def test_offset_aware_timestamp_is_accepted(self):
        report = make_report(timestamp=datetime.fromisoformat("2026-12-06T12:00:00+03:00"))
        self.assertIsNotNone(report.timestamp.utcoffset())

    def test_required_report_strings_are_validated(self):
        for field_name in ("audit_id", "profile_id", "product_version", "blender_version"):
            with self.subTest(field=field_name), self.assertRaises(TypeError):
                make_report(**{field_name: " "})

    def test_scope_must_be_audit_scope(self):
        with self.assertRaises(TypeError):
            make_report(scope=object())

    def test_checks_must_contain_check_execution(self):
        with self.assertRaises(TypeError):
            make_report(checks=(object(),))

    def test_checks_must_match_scope_exactly(self):
        with self.assertRaisesRegex(ValueError, "do not match scope"):
            make_report(checks=(make_execution(ids.RDC_OUT_001),))

    def test_duplicate_check_ids_rejected(self):
        scope = result.AuditScope(
            result.ScopeKind.FULL,
            (ids.RDC_PROJ_001, ids.RDC_OUT_001),
        )
        execution = make_execution(ids.RDC_PROJ_001)
        with self.assertRaises(ValueError):
            make_report(scope=scope, checks=(execution, execution))

    def test_summary_is_computed_and_immutable_when_omitted(self):
        report = make_report()
        self.assertEqual(report.summary["passed"], 1)
        with self.assertRaises(TypeError):
            report.summary["passed"] = 99

    def test_explicit_matching_summary_is_accepted(self):
        execution = make_execution()
        expected = dict(result.compute_summary((execution,)))
        report = make_report(summary=expected)
        self.assertEqual(dict(report.summary), expected)

    def test_incorrect_explicit_summary_is_rejected_not_overwritten(self):
        summary = dict(result.compute_summary((make_execution(),)))
        summary["passed"] = 99
        with self.assertRaisesRegex(ValueError, "does not match"):
            make_report(summary=summary)

    def test_summary_counts_must_be_non_negative_ints_not_bools(self):
        correct = dict(result.compute_summary((make_execution(),)))
        incorrect = dict(correct)
        incorrect["passed"] = True
        with self.assertRaises(TypeError):
            make_report(summary=incorrect)
        incorrect = dict(correct)
        incorrect["passed"] = -1
        with self.assertRaises(ValueError):
            make_report(summary=incorrect)

    def test_validate_rechecks_summary_and_timestamp(self):
        report = make_report()
        report.validate()
        self.assertIsInstance(report.timestamp, datetime)


class ContextValidationTests(unittest.TestCase):
    def test_resource_reference_accepts_supported_source_provenance(self):
        reference = read_only.ResourceReference(
            module="compositor", owner_type="compositor_node",
            owner_name="Compositor", node_name="Image Texture",
        )
        self.assertEqual(reference.module, "compositor")

    def test_resource_reference_rejects_unknown_source_provenance(self):
        with self.assertRaises(ValueError):
            read_only.ResourceReference(
                module="external_dependencies", owner_type="material",
                owner_name="Material",
            )

    def test_resource_id_validates_kind_and_optional_path_types(self):
        valid = read_only.ResourceId(
            kind=read_only.ResourceKind.IMAGE,
            name="Albedo",
            file_path="//textures/albedo.exr",
        )
        self.assertEqual(valid.name, "Albedo")
        with self.assertRaises(TypeError):
            read_only.ResourceId(
                kind="image", name="Albedo", file_path="//textures/albedo.exr"
            )
        with self.assertRaises(TypeError):
            read_only.ResourceId(
                kind=read_only.ResourceKind.IMAGE,
                name="Albedo",
                file_path=123,
            )

    def test_audit_context_requires_timezone_aware_started_at(self):
        values = dict(
            audit_id="audit-001",
            started_at=datetime(2026, 12, 6, 12, 0),
            product_version="1.0.6",
            blender_version="5.2.3",
            blender=object(), filesystem=object(), paths=object(), resources=object(),
        )
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            read_only.AuditContext(**values)

    def test_audit_context_rejects_empty_identifiers(self):
        values = dict(
            audit_id=" ",
            started_at=datetime.now(timezone.utc),
            product_version="1.0.6",
            blender_version="5.2.3",
            blender=object(), filesystem=object(), paths=object(), resources=object(),
        )
        with self.assertRaises(TypeError):
            read_only.AuditContext(**values)

    def test_check_context_rejects_missing_services(self):
        with self.assertRaises(TypeError):
            read_only.CheckContext("audit-001", object(), None, object(), object())

    def test_profile_policy_context_freezes_and_validates_rules(self):
        context = policy_module.get_policy_context("NETWORK_RENDER_FARM")
        self.assertIsInstance(context.policy_table, MappingProxyType)
        with self.assertRaises(TypeError):
            context.policy_table["x"] = {}

    def test_profile_policy_context_rejects_non_mapping(self):
        with self.assertRaises(TypeError):
            read_only.ProfilePolicyContext("LOCAL_WORKSTATION", [])

    def test_profile_policy_context_rejects_noncanonical_check_id(self):
        with self.assertRaises(ValueError):
            read_only.ProfilePolicyContext(
                "LOCAL_WORKSTATION",
                {"LOCAL_WORKSTATION": {"RDC-PROJ-ABC": {}}},
            )

    def test_profile_policy_context_rejects_wrong_severity_type(self):
        with self.assertRaises(TypeError):
            read_only.ProfilePolicyContext(
                "LOCAL_WORKSTATION",
                {"LOCAL_WORKSTATION": {ids.RDC_PROJ_001: {"effective_severity": "warning"}}},
            )


class RunnerContractValidationTests(unittest.TestCase):
    def _make_runner(self, function):
        marked = read_only.mark_check(ids.RDC_PROJ_001)(
            read_only.read_only_check(function)
        )
        return runner_module.AuditRunner({ids.RDC_PROJ_001: marked})

    def _make_contexts(self):
        audit_context = read_only.AuditContext(
            audit_id="audit-runner-test",
            started_at=datetime.now(timezone.utc),
            product_version="1.0.6",
            blender_version="5.2.3",
            blender=object(),
            filesystem=object(),
            paths=object(),
            resources=object(),
        )
        policy_context = policy_module.get_policy_context("LOCAL_WORKSTATION")
        return audit_context, policy_context

    def test_registry_rejects_non_callable(self):
        with self.assertRaises(runner_module.RegistryContractError):
            runner_module.AuditRunner({ids.RDC_PROJ_001: object()})

    def test_runner_rejects_non_scope_before_execution(self):
        calls = []
        runner = self._make_runner(lambda _ctx: calls.append(True))
        audit_context, policy_context = self._make_contexts()
        with self.assertRaises(TypeError):
            runner.run(
                scope=object(),
                audit_context=audit_context,
                policy_context=policy_context,
            )
        self.assertEqual(calls, [])

    def test_runner_converts_invalid_check_return_to_execution_error(self):
        runner = self._make_runner(lambda _ctx: object())
        audit_context, policy_context = self._make_contexts()
        report = runner.run(
            scope=make_scope(),
            audit_context=audit_context,
            policy_context=policy_context,
        )
        self.assertEqual(len(report.checks), 1)
        self.assertIs(
            report.checks[0].status,
            status.ExecutionStatus.EXECUTION_ERROR,
        )
        self.assertIn("must return CheckOutcome", report.checks[0].execution_error)

    def test_runner_accepts_valid_contract_and_aware_timestamp(self):
        runner = self._make_runner(lambda _ctx: result.CheckOutcome.passed())
        audit_context, policy_context = self._make_contexts()
        report = runner.run(
            scope=make_scope(),
            audit_context=audit_context,
            policy_context=policy_context,
        )
        self.assertIs(report.checks[0].status, status.ExecutionStatus.PASSED)
        self.assertIsNotNone(report.timestamp.utcoffset())
        self.assertEqual(report.summary["passed"], 1)


if __name__ == "__main__":
    unittest.main()
