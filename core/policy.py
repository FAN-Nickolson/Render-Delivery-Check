# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Profile Policy Engine."""

from __future__ import annotations
from dataclasses import replace
from typing import Any, Mapping

from .read_only import ProfilePolicyContext
from .result import DiagnosticFinding
from .severity import Severity
from .ids import RDC_PROJ_002, RDC_OUT_002

POLICY_TABLE: Mapping[str, Mapping[str, dict[str, Any]]] = {
    "NETWORK_RENDER_FARM": {
        RDC_PROJ_002: {
            "effective_severity": Severity.WARNING,
            "recommendation_key": (
                "recommendation.use_relative_for_farm"
            ),
        },
        RDC_OUT_002: {
            "effective_severity": Severity.WARNING,
            "recommendation_key": (
                "recommendation.use_relative_for_farm"
            ),
        },
    },
    "PORTABLE_PROJECT": {
        RDC_PROJ_002: {
            "effective_severity": Severity.WARNING,
            "recommendation_key": "recommendation.use_relative",
        },
        RDC_OUT_002: {
            "effective_severity": Severity.WARNING,
            "recommendation_key": "recommendation.use_relative",
        },
    },
}


class ProfilePolicyEngine:
    def apply_finding(
        self,
        finding: DiagnosticFinding,
        context: ProfilePolicyContext,
    ) -> DiagnosticFinding:
        profile_rules = context.policy_table.get(
            context.profile_id, {}
        )
        check_rule = profile_rules.get(finding.check_id)

        if not check_rule:
            return finding

        new_severity = check_rule.get("effective_severity")
        new_recommendation = check_rule.get(
            "recommendation_key"
        )

        return replace(
            finding,
            effective_severity=new_severity,
            recommendation_key=(
                new_recommendation
                if new_recommendation
                else finding.recommendation_key
            ),
        )


def get_policy_context(
    profile_id: str,
) -> ProfilePolicyContext:
    return ProfilePolicyContext(
        profile_id=profile_id,
        policy_table=POLICY_TABLE,
    )
