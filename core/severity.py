# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Severity of a finding — not of a check."""

from __future__ import annotations
from enum import Enum


class Severity(Enum):
    INFORMATION = "information"
    WARNING = "warning"
    ERROR = "error"

    @property
    def rank(self) -> int:
        return _RANK[self]

    @classmethod
    def max_of(cls, values: list["Severity"]) -> "Severity | None":
        if not values:
            return None
        return max(values, key=lambda s: s.rank)


_RANK: dict[Severity, int] = {
    Severity.INFORMATION: 0,
    Severity.WARNING: 1,
    Severity.ERROR: 2,
}
