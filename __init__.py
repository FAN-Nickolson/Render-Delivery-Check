# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Render Delivery Check contributors
"""Render Delivery Check — main entry point."""

import bpy  # noqa: F401 # type: ignore


def register():
    from . import ui
    ui.register()


def unregister():
    from . import ui
    ui.unregister()


if __name__ == "__main__":
    register()
