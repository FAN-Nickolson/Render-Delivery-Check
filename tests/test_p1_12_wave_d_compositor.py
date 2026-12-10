"""Wave D compositor graph checks: bounded, conservative and read-only."""
from __future__ import annotations

import importlib
import types
import unittest

import test_p1_7_mvp_completion as shared

checks = shared.checks_compositor
ids = shared.ids
status = shared.status_module
severity = shared.severity_module


class CompositorWaveDTests(unittest.TestCase):
    def setUp(self):
        self.factory = shared.ContextFactory()
        self.factory.blender.enabled = True
        self.factory.blender.tree_available = True
        self.factory.blender.compositor_graph_snapshot = lambda: None

    @staticmethod
    def node(name, node_type, *, mute=False, active=None, connected=True, render=False, output=False):
        return types.SimpleNamespace(
            name=name, bl_idname=node_type, mute=mute,
            is_active_output=active, input_connected=connected,
            is_render_layers=render, is_composite_output=output,
        )

    @staticmethod
    def graph(nodes, links=()):
        return types.SimpleNamespace(nodes=tuple(nodes), links=tuple(links))

    def test_comp004_skips_when_compositor_disabled(self):
        self.factory.blender.enabled = False
        result = checks.check_render_layers_source(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.SKIPPED)

    def test_comp002_owns_missing_tree_while_wave_d_skips_without_a_graph(self):
        self.factory.blender.tree_available = False
        missing_tree = checks.check_compositor_tree_availability(self.factory.context())
        render_layers = checks.check_render_layers_source(self.factory.context())
        output_chain = checks.check_basic_output_chain_connectivity(self.factory.context())
        output_state = checks.check_composite_output_state(self.factory.context())
        self.assertIs(missing_tree.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertEqual(missing_tree.findings[0].check_id, ids.RDC_COMP_002)
        self.assertIs(render_layers.status, status.ExecutionStatus.SKIPPED)
        self.assertIs(output_chain.status, status.ExecutionStatus.SKIPPED)
        self.assertIs(output_state.status, status.ExecutionStatus.SKIPPED)

    def test_comp004_passes_when_direct_render_layers_source_exists(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Render Layers", "CompositorNodeRLayers", render=True),
        ])
        result = checks.check_render_layers_source(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.PASSED)

    def test_comp004_reports_absence_as_information_not_render_failure(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Image", "CompositorNodeImage"),
        ])
        result = checks.check_render_layers_source(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(result.findings[0].default_severity, severity.Severity.INFORMATION)
        self.assertEqual(result.findings[0].check_id, ids.RDC_COMP_004)

    def test_comp004_unverifiable_when_graph_inventory_unavailable(self):
        result = checks.check_render_layers_source(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_comp005_skips_when_comp003_owns_missing_output(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Blur", "CompositorNodeBlur"),
        ])
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.SKIPPED)

    def test_comp005_passes_connected_unmuted_output_chain(self):
        nodes = [
            self.node("Render Layers", "CompositorNodeRLayers", render=True),
            self.node("Composite", "CompositorNodeComposite", output=True),
        ]
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph(nodes, ((0, 1),))
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.PASSED)

    def test_comp005_reports_disconnected_composite_input(self):
        nodes = [self.node("Composite", "CompositorNodeComposite", output=True, connected=False)]
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph(nodes)
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(result.findings[0].default_severity, severity.Severity.WARNING)
        self.assertIn("Composite", result.findings[0].evidence["disconnected_output_names"])

    def test_comp005_reports_muted_upstream_node(self):
        nodes = [
            self.node("Color Balance", "CompositorNodeColorBalance", mute=True),
            self.node("Composite", "CompositorNodeComposite", output=True),
        ]
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph(nodes, ((0, 1),))
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIn("Color Balance", result.findings[0].evidence["muted_upstream_node_names"])

    def test_comp005_unverifiable_when_graph_exceeds_or_cannot_be_snapshotted(self):
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_comp005_unverifiable_when_upstream_mute_state_is_unknown(self):
        nodes = [
            self.node("Unknown Node", "CompositorNodeBlur", mute=None),
            self.node("Composite", "CompositorNodeComposite", output=True),
        ]
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph(nodes, ((0, 1),))
        result = checks.check_basic_output_chain_connectivity(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_comp006_passes_unmuted_legacy_composite_output(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Composite", "CompositorNodeComposite", output=True, active=None),
        ])
        result = checks.check_composite_output_state(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.PASSED)

    def test_comp006_reports_muted_composite_output(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Composite", "CompositorNodeComposite", mute=True, output=True),
        ])
        result = checks.check_composite_output_state(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIs(result.findings[0].default_severity, severity.Severity.WARNING)

    def test_comp006_reports_inactive_blender_5_output(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Group Output", "NodeGroupOutput", active=False, output=True),
        ])
        result = checks.check_composite_output_state(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.WITH_FINDINGS)
        self.assertIn("Group Output", result.findings[0].evidence["inactive_output_names"])

    def test_comp006_unverifiable_when_mute_state_is_not_exposed(self):
        self.factory.blender.compositor_graph_snapshot = lambda: self.graph([
            self.node("Composite", "CompositorNodeComposite", mute=None, output=True),
        ])
        result = checks.check_composite_output_state(self.factory.context())
        self.assertIs(result.status, status.ExecutionStatus.UNVERIFIABLE)

    def test_all_wave_d_checks_are_registered_read_only(self):
        registry = shared.registry_module.get_registry()
        for check_id in (ids.RDC_COMP_004, ids.RDC_COMP_005, ids.RDC_COMP_006):
            self.assertIn(check_id, registry)
            self.assertIs(getattr(registry[check_id], "__rdc_read_only__", None), True)
            self.assertEqual(getattr(registry[check_id], "__check_id__", None), check_id)


    def test_all_wave_d_findings_have_formatable_messages_and_traceability(self):
        factory = shared.ContextFactory()
        factory.blender.compositor_graph_snapshot = lambda: types.SimpleNamespace(
            nodes=(self.node("Composite", "CompositorNodeComposite", output=True, connected=False),),
            links=(),
        )
        outcome = checks.check_basic_output_chain_connectivity(factory.context())
        finding = outcome.findings[0]
        self.assertEqual(finding.evidence["schema_version"], 1)
        self.assertEqual(finding.source_context["schema_version"], 1)
        i18n = shared.i18n_module
        i18n.t_strict(finding.title_key)
        i18n.t_strict(finding.message_key, **dict(finding.message_args))


if __name__ == "__main__":
    unittest.main()

class CompositorSnapshotAdapterTests(unittest.TestCase):
    def test_snapshot_captures_direct_nodes_and_links_without_group_expansion(self):
        compatibility = importlib.import_module("rdc_fix_work.inspection.compatibility")
        source = types.SimpleNamespace(
            name="Render Layers", bl_idname="CompositorNodeRLayers", mute=False,
            inputs=(),
        )
        output_socket = types.SimpleNamespace(is_linked=True, bl_idname="NodeSocketColor", type="RGBA")
        output = types.SimpleNamespace(
            name="Composite", bl_idname="CompositorNodeComposite", mute=False,
            inputs=(output_socket,),
        )
        link = types.SimpleNamespace(
            from_node=source, to_node=output, is_valid=True,
        )
        tree = types.SimpleNamespace(nodes=(source, output), links=(link,))
        snapshot = compatibility.compositor_graph_snapshot(tree)
        self.assertIsNotNone(snapshot)
        self.assertEqual(len(snapshot.nodes), 2)
        self.assertEqual(snapshot.links, ((0, 1),))
        self.assertTrue(snapshot.nodes[0].is_render_layers)
        self.assertTrue(snapshot.nodes[1].is_composite_output)
        self.assertTrue(snapshot.nodes[1].input_connected)

    def test_snapshot_returns_none_when_node_bound_is_exceeded(self):
        compatibility = importlib.import_module("rdc_fix_work.inspection.compatibility")
        nodes = tuple(types.SimpleNamespace(
            name=f"Node{i}", bl_idname="CompositorNodeBlur", mute=False, inputs=(),
        ) for i in range(3))
        tree = types.SimpleNamespace(nodes=nodes, links=())
        self.assertIsNone(compatibility.compositor_graph_snapshot(tree, max_nodes=2))
