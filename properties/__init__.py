# SPDX-License-Identifier: GPL-3.0-or-later
"""Session-scoped controls and the small view model used by UIList."""

import math

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty,
                       IntProperty, PointerProperty, StringProperty)


def length(name, default, description):
    return FloatProperty(name=name, default=default, min=0, precision=6,
                         subtype="DISTANCE", unit="LENGTH", description=description)


class TGK_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__.rsplit(".", 1)[0]

    rows: IntProperty(name="Visible results", min=3, max=18, default=6)
    budget: IntProperty(name="Work per tick (ms)", min=4, max=80, default=18,
                        description="Yield to Blender after this approximate time budget")

    def draw(self, context):
        self.layout.prop(self, "rows")
        self.layout.prop(self, "budget")


def prefs(context):
    addon = context.preferences.addons.get(TGK_Preferences.bl_idname)
    return addon.preferences if addon else None


class TGK_Exclusion(bpy.types.PropertyGroup):
    left: PointerProperty(type=bpy.types.Object, name="First")
    right: PointerProperty(type=bpy.types.Object, name="Second")


class TGK_Result(bpy.types.PropertyGroup):
    index: IntProperty()
    severity: StringProperty()


class TGK_State(bpy.types.PropertyGroup):
    scope: EnumProperty(name="Scope", items=[
        ("SELECTED", "Selected", "Use selected objects in Object Mode"),
        ("COLLECTION", "Collection", "Include nested collections in this view layer"),
        ("LAYER", "View layer", "Include all objects in this view layer"),
    ])
    collection: PointerProperty(type=bpy.types.Collection, name="Collection")
    tolerance: length("Contact tolerance", 0.00001, "World-space gap considered a contact")
    clearance: length("Minimum gap", 0.001, "Warn when estimated surface separation is smaller")
    candidates: BoolProperty(name="Show candidates", default=True,
                             description="Include inconclusive pairs with nearby bounds")
    frame_start: IntProperty(name="Start", default=1, min=-1048574, max=1048574)
    frame_end: IntProperty(name="End", default=250, min=-1048574, max=1048574)
    step: IntProperty(name="Step", default=1, min=1, max=1048574)
    jump: length("Translation jump", 0.0, "Maximum movement per sample, zero disables")
    rotation_jump: FloatProperty(name="Rotation jump", min=0, max=math.pi,
                                 subtype="ANGLE", unit="ROTATION", default=0,
                                 description="Maximum angle per sample, zero disables")
    scale_jump: FloatProperty(name="Scale jump", min=0, default=0,
                              description="Maximum scale change per axis per sample, zero disables")
    duplicate_tolerance: length("Duplicate radius", 0.000001, "World-space vertex proximity")
    min_dimension: length("Minimum size", 0, "Minimum evaluated dimension, zero disables")
    max_dimension: length("Maximum size", 0, "Maximum evaluated dimension, zero disables")
    exclusions: CollectionProperty(type=TGK_Exclusion)
    results: CollectionProperty(type=TGK_Result)
    active: IntProperty(default=0)
    format: EnumProperty(name="Format", items=[
        ("JSON", "JSON", "Structured report"), ("CSV", "CSV", "Spreadsheet table"),
        ("HTML", "HTML", "Standalone printable page"),
    ])
    status: StringProperty(default="Ready")


_CLASSES = (TGK_Preferences, TGK_Exclusion, TGK_Result, TGK_State)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.tgk = PointerProperty(type=TGK_State, options={"SKIP_SAVE"})


def unregister():
    del bpy.types.WindowManager.tgk
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
