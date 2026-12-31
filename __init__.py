# SPDX-License-Identifier: GPL-3.0-or-later
"""TGK Mechanical Tools | TGK Studios | GPL-3.0-or-later."""

import bpy

from . import operators, panels, properties
from .utils.translations import TRANSLATIONS


def register():
    bpy.app.translations.register(__package__, TRANSLATIONS)
    for module in (properties, operators, panels):
        module.register()


def unregister():
    operators.stop_running()
    for module in (panels, operators, properties):
        module.unregister()
    bpy.app.translations.unregister(__package__)
