# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end checks against the installed ZIP, never importing the source package."""

import csv
from io import StringIO
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate import build

ID = "bl_ext.user_default.tgk_mechanical_tools"
TEMP = Path(os.environ["TEMP"])
ctx = bpy.context


def enable():
    module = addon_utils.enable(ID, default_set=True)
    assert module and module.__package__ == ID
    assert Path(module.__file__).is_relative_to(Path(os.environ["BLENDER_USER_EXTENSIONS"]))
    return module


addon = enable()
ops = addon.operators


class InstalledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {key: build(key) for key in ("clean", "collision", "defects", "arm")}
        cls.cases["empty"] = bpy.data.scenes.new("Empty")

    def activate(self, name):
        scene = self.cases[name]
        ctx.window.scene = scene
        scene.frame_set(1)
        for obj in scene.objects:
            obj.select_set(True)
        if scene.objects:
            ctx.view_layer.objects.active = scene.objects[0]
        return scene

    def setUp(self):
        self.activate("clean")
        self.state = ctx.window_manager.tgk
        for field in ("scope", "candidates", "jump", "rotation_jump", "scale_jump",
                      "step", "clearance", "max_dimension", "min_dimension", "tolerance"):
            self.state.property_unset(field)
        self.state.exclusions.clear()
        self.state.frame_start, self.state.frame_end = 1, 21

    def tearDown(self):
        ops.stop_running()

    def scan(self, mode):
        self.assertEqual(bpy.ops.tgk.scan(mode=mode), {"FINISHED"})
        self.assertIsNone(ops.running)
        report = ops.last[0]
        self.assertEqual(report["mode"], mode)
        self.assertEqual(len(self.state.results), len(report["results"]))
        self.assertGreaterEqual(report["elapsed_seconds"], 0)
        return report

    def test_operators_and_panels(self):
        for op in ("scan", "pair", "locate", "export", "stop"):
            self.assertTrue(getattr(bpy.ops.tgk, op).get_rna_type())
        self.assertEqual(len([c for c in addon.panels._CLASSES if issubclass(c, bpy.types.Panel)]), 9)
        self.assertGreater(addon.properties.prefs(ctx).budget, 0)

    def test_sidebar_draw_contract(self):
        # Exercise panel code and validate RNA names without a foreground window.
        rna = bpy.types.UILayout.bl_rna.functions
        icons = rna["label"].parameters["icon"].enum_items.keys()
        panels = [c for c in addon.panels._CLASSES if issubclass(c, bpy.types.Panel)]
        test = self

        class Layout:
            def __getattr__(self, method):
                test.assertIn(method, rna.keys())

                def call(*args, **kwargs):
                    test.assertLessEqual(set(kwargs), set(rna[method].parameters.keys()))
                    if "icon" in kwargs:
                        test.assertIn(kwargs["icon"], icons)
                    if method == "operator":
                        module, op = args[0].split(".")
                        test.assertTrue(getattr(getattr(bpy.ops, module), op).get_rna_type())
                    if method == "prop":
                        test.assertTrue(hasattr(args[0], args[1]))
                    if method == "progress":
                        test.assertTrue(0 <= kwargs["factor"] <= 1)
                    return self
                return call

        ui = SimpleNamespace(layout=Layout())
        area = next(a for a in ctx.screen.areas if a.type == "VIEW_3D")
        region = next(r for r in area.regions if r.type == "UI")
        with ctx.temp_override(area=area, region=region):
            for mode in addon.core.analysis.MODES:
                self.scan(mode)
                for panel in panels:
                    panel.draw(ui, ctx)
                for i, row in enumerate(self.state.results):
                    addon.panels.TGK_UL_results.draw_item(
                        None, ctx, ui.layout, self.state, row, 0, self.state, "active", i)
            ops.running = ops.Session(ctx, "ANIMATION")
            addon.panels.TGK_PT_overview.draw(ui, ctx)

    def test_registration_cycle(self):
        addon_utils.disable(ID, default_set=True)
        self.assertFalse(hasattr(bpy.types.WindowManager, "tgk"))
        self.assertNotIn(ops._reset, bpy.app.handlers.load_pre)
        self.assertIsNone(getattr(bpy.types, "TGK_PT_overview", None))
        self.assertIs(enable(), addon)
        self.state = ctx.window_manager.tgk
        self.scan("INTERFERENCE")

    def test_animation_and_navigation(self):
        scene = self.activate("collision")
        scene.frame_set(5, subframe=0.25)
        active, selected = ctx.object, set(ctx.selected_objects)
        report = self.scan("ANIMATION")
        self.assertEqual(report["statistics"]["first_problem"], 9)
        self.assertEqual(report["statistics"]["affected_frames"], [9, 10, 11, 12, 13])
        self.assertEqual(report["statistics"]["errors"], 5)
        self.assertEqual((scene.frame_current, scene.frame_subframe), (5, 0.25))
        self.assertEqual((ctx.object, set(ctx.selected_objects)), (active, selected))
        self.assertEqual(bpy.ops.tgk.locate(), {"FINISHED"})
        self.assertEqual(scene.frame_current, 9)
        self.assertEqual({o.name for o in ctx.selected_objects}, {"Slider", "Stop"})

    def test_navigation_checks_visibility_at_sample(self):
        scene = self.activate("collision")
        self.scan("ANIMATION")
        obj = scene.objects["Stop"]
        try:
            for i, hidden in [(1, True), (9, False)]:
                obj.hide_viewport = hidden
                obj.keyframe_insert(data_path="hide_viewport", frame=i)
            scene.frame_set(1)
            self.assertFalse(obj.visible_get())
            self.assertEqual(bpy.ops.tgk.locate(), {"FINISHED"})
            self.assertEqual(scene.frame_current, 9)
            self.assertIn(obj, ctx.selected_objects)
        finally:
            obj.animation_data_clear()
            obj.hide_viewport = False
            ctx.view_layer.update()

    def test_sampling_and_jumps(self):
        self.activate("collision")
        self.state.step = 3
        self.state.jump = 0.5
        stats = self.scan("ANIMATION")["statistics"]
        self.assertEqual(stats["samples"], 7)
        self.assertEqual(stats["by_code"]["JUMP"], 6)
        self.assertEqual(stats["errors"], 2)

    def test_rotational_jump(self):
        self.activate("arm")
        self.state.rotation_jump = 0.01
        self.assertGreater(self.scan("ANIMATION")["statistics"]["by_code"]["JUMP"], 0)

    def test_scale_jump_and_invalid(self):
        obj = ctx.object
        try:
            for i, value in enumerate((1, 2, 0), 1):
                obj.scale.x = value
                obj.keyframe_insert(data_path="scale", frame=i)
            self.state.scale_jump = 0.5
            self.state.frame_end = 3
            codes = self.scan("ANIMATION")["statistics"]["by_code"]
            self.assertEqual(codes["JUMP"], 1)
            self.assertEqual(codes["INVALID_TRANSFORM"], 1)
        finally:
            obj.animation_data_clear()
            obj.scale.x = 1

    def test_cancel_on_escape(self):
        scene = self.activate("collision")
        scene.frame_set(16, subframe=0.5)
        previous = self.scan("ASSEMBLY")
        ops.running = ops.Session(ctx, "ANIMATION")
        next(ops.running.iterator)
        self.assertEqual(scene.frame_current, 1)
        stub = SimpleNamespace(cancel=lambda c: ops.TGK_OT_scan.cancel(None, c))
        result = ops.TGK_OT_scan.modal(stub, ctx, SimpleNamespace(type="ESC"))
        self.assertEqual(result, {"CANCELLED"})
        self.assertEqual((scene.frame_current, scene.frame_subframe), (16, 0.5))
        self.assertIs(ops.last[0], previous)
        self.assertIsNone(ops.running)

    def test_cancel_button(self):
        scene = self.activate("collision")
        scene.frame_set(12)
        ops.running = ops.Session(ctx, "ANIMATION")
        next(ops.running.iterator)
        bpy.ops.tgk.stop()
        self.assertTrue(ops.running.stop)
        stub = SimpleNamespace(cancel=lambda c: ops.TGK_OT_scan.cancel(None, c))
        ops.TGK_OT_scan.modal(stub, ctx, SimpleNamespace(type="TIMER"))
        self.assertEqual(scene.frame_current, 12)

    def test_modal_completion(self):
        self.activate("collision")
        ops.running = ops.Session(ctx, "ANIMATION")
        ops.running.budget = 0
        ctx.window_manager.progress_begin(0, 100)
        try:
            for i in range(5000):
                if not ops.running:
                    break
                ops.TGK_OT_scan.modal(None, ctx, SimpleNamespace(type="TIMER"))
            self.assertIsNone(ops.running)
            self.assertEqual(ops.last[0]["statistics"]["errors"], 5)
        finally:
            ctx.window_manager.progress_end()

    def test_error_restores_frame(self):
        scene = self.activate("collision")
        scene.frame_set(17, subframe=0.75)
        previous = self.scan("GEOMETRY")
        with patch.object(addon.core.surface, "snapshot", side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                bpy.ops.tgk.scan(mode="ANIMATION")
        self.assertEqual((scene.frame_current, scene.frame_subframe), (17, 0.75))
        self.assertIsNone(ops.running)
        self.assertIs(ops.last[0], previous)

    def test_result_budget(self):
        previous = self.scan("GEOMETRY")
        with patch.object(addon.core.analysis, "MAX_ROWS", 0):
            with self.assertRaises(RuntimeError):
                bpy.ops.tgk.scan(mode="CLEARANCE")
        self.assertIs(ops.last[0], previous)

    def test_invalid_settings(self):
        self.state.frame_end = 0
        with self.assertRaises(RuntimeError):
            bpy.ops.tgk.scan(mode="ANIMATION")
        self.state.scope = "COLLECTION"
        self.state.collection = None
        with self.assertRaises(RuntimeError):
            bpy.ops.tgk.scan(mode="ASSEMBLY")

    def test_empty_scene(self):
        self.activate("empty")
        self.state.scope = "LAYER"
        for mode in addon.core.analysis.MODES:
            report = self.scan(mode)
            self.assertEqual(report["statistics"]["objects"], 0)
            self.assertEqual(report["results"][0]["code"], "EMPTY_SCOPE")

    def test_exclude_and_remove(self):
        self.assertEqual(bpy.ops.tgk.pair(), {"FINISHED"})
        self.assertFalse(self.scan("CLEARANCE")["results"])
        self.assertEqual(bpy.ops.tgk.pair(remove=0), {"FINISHED"})
        self.assertEqual(len(self.scan("CLEARANCE")["results"]), 1)

    def test_collection_includes_nested(self):
        parent = bpy.data.collections.new("Parent")
        child = bpy.data.collections.new("Child")
        ctx.scene.collection.children.link(parent)
        parent.children.link(child)
        child.objects.link(ctx.object)
        self.state.scope = "COLLECTION"
        self.state.collection = parent
        report = self.scan("ASSEMBLY")
        self.assertEqual(report["statistics"]["objects"], 1)
        self.assertEqual(report["statistics"]["collections"][child.name], [ctx.object.name])
        self.assertEqual(report["statistics"]["triangles"], 12)

    def test_gap_and_units(self):
        self.assertFalse(self.scan("INTERFERENCE")["results"])
        self.state.clearance = 0.3
        row, = self.scan("CLEARANCE")["results"]
        self.assertEqual(row["code"], "LOW_CLEARANCE")
        self.assertAlmostEqual(row["distance_mm"], 250)
        try:
            ctx.scene.unit_settings.scale_length = 0.01
            row, = self.scan("CLEARANCE")["results"]
            self.assertAlmostEqual(row["distance_mm"], 2.5, places=5)
        finally:
            ctx.scene.unit_settings.scale_length = 1

    def test_geometry_is_read_only(self):
        scene = self.activate("defects")
        vertices = [tuple(v.co) for o in scene.objects if o.type == "MESH" for v in o.data.vertices]
        report = self.scan("GEOMETRY")
        self.assertIn("INCONSISTENT_NORMALS", report["statistics"]["by_code"])
        self.assertEqual(vertices, [tuple(v.co) for o in scene.objects if o.type == "MESH"
                                    for v in o.data.vertices])

    def test_export_formats(self):
        self.activate("collision")
        report = self.scan("ANIMATION")
        for fmt in ("JSON", "CSV", "HTML"):
            self.state.format = fmt
            path = TEMP / ("test." + fmt.lower())
            self.assertEqual(bpy.ops.tgk.export(filepath=str(path)), {"FINISHED"})
            text = path.read_text(encoding="utf-8")
            self.assertIn("Slider", text)
            self.assertIn("INTERSECTION", text)
            self.assertNotIn(str(TEMP), text)
            if fmt == "JSON":
                self.assertEqual(json.loads(text), report)
            elif fmt == "CSV":
                records = list(csv.DictReader(StringIO(text)))
                self.assertEqual(len(records), 6)
                self.assertEqual(json.loads(records[0]["statistics"])["errors"], 5)
            else:
                self.assertIn("</html>", text)

    def test_safe_output(self):
        from bl_ext.user_default.tgk_mechanical_tools.utils.report import serialize, save
        sample = self.scan("ASSEMBLY").copy()
        sample["results"] = [dict(sample["results"][0], message="=1+2 <script>")]
        self.assertIn("&lt;script&gt;", serialize(sample, "HTML"))
        self.assertIn("'=1+2", serialize(sample, "CSV"))
        sample["results"][0]["message"] = "/home/example/private"
        self.assertNotIn("private", serialize(sample, "JSON"))
        with self.assertRaises(ValueError):
            save(sample, TEMP / "bad.py", "JSON")

    def test_stale_selection(self):
        self.scan("ASSEMBLY")
        obj = ctx.scene.objects[ops.last[0]["results"][0]["objects"][0]]
        old = obj.name
        try:
            obj.name = "Renamed"
            self.assertEqual(bpy.ops.tgk.locate(), {"CANCELLED"})
        finally:
            obj.name = old


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(InstalledTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    addon_utils.disable(ID, default_set=True)
    if not result.wasSuccessful():
        raise RuntimeError("Installed tests failed")
