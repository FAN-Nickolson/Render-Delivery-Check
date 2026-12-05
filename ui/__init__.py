# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""UI package entry point."""

from . import properties, operators, panels


def register():
    properties.register()
    operators.register()
    panels.register()


def unregister():
    panels.unregister()
    operators.unregister()
    properties.unregister()
