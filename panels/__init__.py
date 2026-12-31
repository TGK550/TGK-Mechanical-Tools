# SPDX-License-Identifier: GPL-3.0-or-later
"""Sidebar and navigable findings."""

from textwrap import wrap

import bpy

from .. import operators
from ..core import VERSION
from ..properties import prefs

CATEGORY = "TGK Mechanical Tools"


def _lines(layout, context, text):
    pixels = context.region.width if context.region else 280
    width = max(19, int(pixels / (7.6 * (context.preferences.system.ui_scale or 1.0))) - 6)
    col = layout.column(align=True)
    for line in wrap(text, width=width):
        col.label(text=line, translate=False)


def _scan(layout, mode, title, icon):
    row = layout.row()
    row.scale_y = 1.25
    row.operator("tgk.scan", text=title, icon=icon).mode = mode


class TGK_UL_results(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        icons = {"ERROR": "ERROR", "WARNING": "RADIOBUT_ON", "INFO": "INFO"}
        layout.alert = item.severity == "ERROR"
        layout.label(text=item.name, icon=icons[item.severity], translate=False)


class Sidebar:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = CATEGORY
    bl_options = {"DEFAULT_CLOSED"}


class TGK_PT_overview(Sidebar, bpy.types.Panel):
    bl_label = "Overview"
    bl_options = set()

    def draw(self, context):
        layout = self.layout
        state = context.window_manager.tgk
        if operators.running:
            job = operators.running.job
            layout.label(text=f"{job.mode.title()} · {job.frame}", icon="TIME")
            layout.progress(factor=job.progress, type="BAR", text=f"{job.progress:.0%}")
            layout.operator("tgk.stop", icon="CANCEL")
            return
        layout.prop(state, "scope")
        if state.scope == "COLLECTION":
            layout.prop(state, "collection", text="")
        if context.mode != "OBJECT":
            layout.label(text="Switch to Object Mode", icon="INFO")
        if context.screen and context.screen.is_animation_playing:
            layout.label(text="Stop playback to inspect", icon="INFO")
        if state.status != "Complete":
            _lines(layout, context, bpy.app.translations.pgettext_iface(state.status))
        if not operators.last:
            return
        report = operators.last[0]
        stats = report["statistics"]
        box = layout.box()
        box.label(text=f"{report['mode'].title()} · {stats['objects']} objects · {report['elapsed_seconds']:.3f} s")
        box.label(text=f"{stats['errors']} errors    {stats['warnings']} warnings    {stats['info']} info")
        if report["mode"] == "ASSEMBLY":
            box.label(text=f"{stats.get('vertices', 0)} vertices · {stats.get('triangles', 0)} triangles")
        if report["mode"] == "ANIMATION" and stats["first_problem"] is not None:
            box.label(text=f"First issue · {stats['first_problem']}", icon="TIME")
        if not state.results:
            layout.label(text="No findings in last scan", icon="CHECKMARK")
            return
        options = prefs(context)
        layout.template_list("TGK_UL_results", "", state, "results", state, "active",
                             rows=options.rows if options else 6, maxrows=18)
        if 0 <= state.active < len(report["results"]):
            row = report["results"][state.active]
            if row["objects"]:
                _lines(layout, context, " + ".join(row["objects"]))
            _lines(layout, context, row["message"])
            if "distance_mm" in row:
                cfg = report["settings"]
                limit = cfg["clearance"] * cfg["meters_per_unit"] * 1000
                if limit > 0:
                    meter = layout.row()
                    meter.alert = row["severity"] == "WARNING"
                    meter.progress(factor=min(1.0, row["distance_mm"] / limit),
                                   text=f"{row['distance_mm']:.5g} / {limit:.5g} mm", type="BAR")
            if row["code"] == "COMPONENT":
                part = row["details"]
                if part["origin"]:
                    _lines(layout, context, "Origin (BU)  " + "  ".join(f"{v:.5g}" for v in part["origin"]))
                for constraint in part["constraints"][:4]:
                    _lines(layout, context, constraint["type"] + " · " + constraint["name"])
            if row["objects"]:
                layout.operator("tgk.locate", icon="RESTRICT_SELECT_OFF")


class TGK_PT_interference(Sidebar, bpy.types.Panel):
    bl_label = "Interference"

    def draw(self, context):
        state = context.window_manager.tgk
        col = self.layout.column()
        col.enabled = not operators.running
        col.prop(state, "tolerance")
        col.prop(state, "candidates")
        _scan(col, "INTERFERENCE", "Check surfaces", "MOD_BOOLEAN")


class TGK_PT_animation(Sidebar, bpy.types.Panel):
    bl_label = "Animation"

    def draw(self, context):
        state = context.window_manager.tgk
        col = self.layout.column()
        col.enabled = not operators.running
        row = col.row(align=True)
        row.prop(state, "frame_start")
        row.prop(state, "frame_end")
        col.prop(state, "step")
        col.label(text="Jump limits · 0 disables")
        for key in ("jump", "rotation_jump", "scale_jump"):
            col.prop(state, key)
        col.label(text="Uses Interference settings", icon="INFO")
        _scan(col, "ANIMATION", "Validate motion", "PLAY")


class TGK_PT_geometry(Sidebar, bpy.types.Panel):
    bl_label = "Geometry"

    def draw(self, context):
        state = context.window_manager.tgk
        col = self.layout.column()
        col.enabled = not operators.running
        for key in ("duplicate_tolerance", "min_dimension", "max_dimension"):
            col.prop(state, key)
        _scan(col, "GEOMETRY", "Inspect geometry", "MESH_DATA")


class TGK_PT_assembly(Sidebar, bpy.types.Panel):
    bl_label = "Assembly"

    def draw(self, context):
        self.layout.label(text="Hierarchy, pivots and constraints")
        _scan(self.layout, "ASSEMBLY", "Inspect assembly", "OUTLINER")


class TGK_PT_clearance(Sidebar, bpy.types.Panel):
    bl_label = "Clearance"

    def draw(self, context):
        col = self.layout.column()
        col.enabled = not operators.running
        col.prop(context.window_manager.tgk, "clearance")
        col.label(text="Surface estimates in mm", icon="INFO")
        _scan(col, "CLEARANCE", "Measure gaps", "DRIVER_DISTANCE")


class TGK_PT_reports(Sidebar, bpy.types.Panel):
    bl_label = "Reports"

    def draw(self, context):
        self.layout.label(text="Last completed inspection")
        self.layout.prop(context.window_manager.tgk, "format", expand=True)
        self.layout.operator("tgk.export", icon="EXPORT")


class TGK_PT_settings(Sidebar, bpy.types.Panel):
    bl_label = "Settings"

    def draw(self, context):
        state = context.window_manager.tgk
        layout = self.layout
        layout.enabled = not operators.running
        layout.label(text="Pair exclusions")
        layout.operator("tgk.pair", icon="RESTRICT_SELECT_OFF")
        for i, pair in enumerate(state.exclusions):
            row = layout.row(align=True)
            names = [o.name if o else "?" for o in (pair.left, pair.right)]
            row.label(text=" + ".join(names), translate=False)
            row.operator("tgk.pair", text="", icon="X").remove = i
        options = prefs(context)
        if options:
            layout.prop(options, "rows")
            layout.prop(options, "budget")


class TGK_PT_about(Sidebar, bpy.types.Panel):
    bl_label = "About"

    def draw(self, context):
        self.layout.label(text=CATEGORY + "  " + VERSION)
        self.layout.label(text="TGK Studios · Open Source Division")
        self.layout.label(text="GPL-3.0-or-later")
        self.layout.label(text="Local analysis · No telemetry")
        self.layout.label(text="Review estimates before use", icon="INFO")


_CLASSES = (
    TGK_UL_results, TGK_PT_overview, TGK_PT_interference, TGK_PT_animation,
    TGK_PT_geometry, TGK_PT_assembly, TGK_PT_clearance, TGK_PT_reports,
    TGK_PT_settings, TGK_PT_about,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
