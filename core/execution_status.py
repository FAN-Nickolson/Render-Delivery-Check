# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Execution status of a single diagnostic check."""

from __future__ import annotations
from enum import Enum


class ExecutionStatus(Enum):
    PASSED = "passed"
    WITH_FINDINGS = "with_findings"
    SKIPPED = "skipped"
    UNVERIFIABLE = "unverifiable"
    EXECUTION_ERROR = "execution_error"

    @property
    def carries_findings(self) -> bool:
        return self in (
            ExecutionStatus.WITH_FINDINGS,
            ExecutionStatus.UNVERIFIABLE,
        )

    @property
    def counts_as_executed(self) -> bool:
        return self is not ExecutionStatus.SKIPPED
