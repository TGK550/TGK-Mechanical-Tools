# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a fresh background instance of Blender."""

from itertools import combinations
from pathlib import Path
import sys
import unittest

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate import CASES, build

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import inspectors, surface


def crossing_pairs(scene):
    """Independently check sample meshes against the Blender BVH."""
    trees = {}
    for obj in scene.objects:
        mesh = obj.data
        trees[obj.name] = BVHTree.FromPolygons(
            [obj.matrix_world @ v.co for v in mesh.vertices],
            [p.vertices[:] for p in mesh.polygons],
        )
    return {frozenset((a, b)) for a, b in combinations(trees, 2) if trees[a].overlap(trees[b])}


class ExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = bpy.context.scene
        cls.original_names = set(cls.original.objects.keys())
        cls.scenes = {case: build(case) for case in CASES}

    def activate(self, case):
        scene = self.scenes[case]
        bpy.context.window.scene = scene
        scene.frame_set(1)
        return scene

    def test_inventory_and_isolation(self):
        counts = {"piston": 7, "gears": 4, "bearing": 12, "arm": 5, "fasteners": 8,
                  "collision": 4, "defects": 7, "clean": 2}
        self.assertEqual({k: len(s.objects) for k, s in self.scenes.items()}, counts)
        self.assertEqual(self.original_names, set(self.original.objects.keys()))
        seen = set(self.original.objects)
        for case in CASES:
            scene = self.activate(case)
            self.assertFalse(seen.intersection(scene.objects))
            seen.update(scene.objects)
            self.assertEqual(set(bpy.context.selected_objects), set(scene.objects))
            self.assertEqual(scene.unit_settings.system, 'METRIC')
            self.assertEqual(scene.unit_settings.scale_length, 1.0)

    def test_invalid_case_leaves_scene_alone(self):
        before = bpy.context.scene
        count = len(bpy.data.scenes)
        with self.assertRaises(ValueError):
            build("__invalid__")
        self.assertEqual(len(bpy.data.scenes), count)
        self.assertEqual(before, bpy.context.scene)

    def test_nominal_solids_closed_and_oriented(self):
        for case, scene in self.scenes.items():
            if case == "defects":
                continue
            for obj in scene.objects:
                with self.subTest(case=case, object=obj.name):
                    bm = bmesh.new()
                    try:
                        bm.from_mesh(obj.data)
                        self.assertTrue(all(e.is_manifold and e.is_contiguous for e in bm.edges))
                        self.assertTrue(all(v.is_manifold for v in bm.verts))
                        self.assertGreater(bm.calc_volume(signed=True), 0.0)
                        self.assertGreater(min(face.calc_area() for face in bm.faces), 0.0)
                    finally:
                        bm.free()

    def test_collision_window(self):
        scene = self.activate("collision")
        for frame in range(1, 22):
            scene.frame_set(frame)
            expected = {frozenset(("Slider", "Stop"))} if 9 <= frame <= 13 else set()
            self.assertEqual(crossing_pairs(scene), expected, frame)

    def test_all_nominal_samples_disjoint(self):
        for case in ("piston", "gears", "arm", "fasteners", "bearing", "clean"):
            scene = self.activate(case)
            for frame in range(1, scene.frame_end + 1):
                scene.frame_set(frame)
                self.assertFalse(crossing_pairs(scene), (case, frame))

    def test_rod_tracks_wrist(self):
        scene = self.activate("piston")
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            tip = scene.objects["Connecting rod"].matrix_world @ Vector((0, 3, 0))
            wrist = scene.objects["Wrist pin"].location
            self.assertLess((tip.xy - wrist.xy).length, 1e-5)

    def test_two_level_arm(self):
        scene = self.activate("arm")
        fork = scene.objects["Fork"]
        self.assertEqual(fork.parent.parent, scene.objects["Shoulder"])
        start = fork.matrix_world.translation.copy()
        scene.frame_set(13)
        self.assertGreater((fork.matrix_world.translation - start).length, 0.5)

    def test_faults_survive_construction(self):
        objs = self.activate("defects").objects
        self.assertEqual(len(objs["Blank mesh"].data.vertices), 0)
        self.assertEqual(objs["Unassigned helper"].type, 'EMPTY')
        self.assertLess(objs["Mirrored"].scale.x, 0)
        self.assertEqual(objs["Flat triangle"].data.polygons[0].area, 0)
        vertices = objs["Loose duplicate"].data.vertices
        self.assertEqual(vertices[0].co, vertices[-1].co)
        self.assertEqual(len(objs["Open shell"].data.polygons), 5)
        faces = objs["Flipped face"].data.polygons
        self.assertTrue(any(p.normal.dot(p.center) < 0 for p in faces))

    def test_interference_engine_on_slider(self):
        scene = self.activate("collision")
        for frame in range(1, 22):
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            parts = [surface.snapshot(o, graph) for o in scene.objects]
            results = [r for r in surface.pairs(parts, 1e-5, set()) if r]
            expected = [("INTERSECTION", {"Slider", "Stop"})] if 9 <= frame <= 13 else []
            self.assertEqual([(r["code"], set(r["objects"])) for r in results], expected, frame)

    def test_geometry_engine_on_defects(self):
        scene = self.activate("defects")
        settings = dict(duplicate_tolerance=1e-5, min_dimension=0, max_dimension=0)
        graph = bpy.context.evaluated_depsgraph_get()
        codes = {r["code"] for obj in scene.objects
                 for r in inspectors.geometry(obj, graph, settings) if r}
        expected = {"ISOLATED_VERTICES", "DUPLICATE_VERTICES", "NON_MANIFOLD",
                    "INCONSISTENT_NORMALS", "DEGENERATE_FACES", "NEGATIVE_SCALE",
                    "EMPTY_OBJECT", "EMPTY_MESH"}
        self.assertTrue(expected <= codes, expected - codes)

    def test_clearance_engine_on_reference(self):
        scene = self.activate("clean")
        graph = bpy.context.evaluated_depsgraph_get()
        parts = [surface.snapshot(o, graph) for o in scene.objects]
        self.assertFalse(any(surface.pairs(parts, 1e-5, set())))
        rows = [r for r in surface.pairs(parts, 0.3, set(), clearance=True) if r]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["code"], "CLEARANCE")
        self.assertAlmostEqual(rows[0]["distance"], 0.25)

    def test_reference_clearance(self):
        scene = self.activate("clean")
        left, right = sorted(scene.objects, key=lambda obj: obj.location.x)
        left_max = max((left.matrix_world @ v.co).x for v in left.data.vertices)
        right_min = min((right.matrix_world @ v.co).x for v in right.data.vertices)
        self.assertAlmostEqual(right_min - left_max, 0.25)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ExampleTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("Example validation failed")
