# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a background factory session with --python-exit-code 1."""

import math
from pathlib import Path
import random
import sys
import unittest

import bpy
from mathutils import Euler, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.surface import pairs, snapshot  # noqa: E402


def cube(x=0, y=0, z=0):
    bpy.ops.mesh.primitive_cube_add(size=2, location=(x, y, z))
    return bpy.context.object


def mesh_object(points, polygons):
    mesh = bpy.data.meshes.new("Fixture")
    mesh.from_pydata(points, [], polygons)
    obj = bpy.data.objects.new("Fixture", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def capture(*objects):
    graph = bpy.context.evaluated_depsgraph_get()
    return [snapshot(obj, graph) for obj in objects]


def results(*objects, tolerance=0.0, exclusions=None, **kwargs):
    return [hit for hit in pairs(capture(*objects), tolerance, exclusions or set(), **kwargs)
            if hit is not None]


class SurfaceTests(unittest.TestCase):
    def setUp(self):
        self.originals = set(bpy.data.objects)

    def tearDown(self):
        for obj in set(bpy.data.objects) - self.originals:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh and mesh.users == 0:
                bpy.data.meshes.remove(mesh)

    def test_aligned_crossing_and_exclusion(self):
        a, b = cube(), cube(1.5)
        hit, = results(a, b)
        self.assertEqual(hit["code"], "INTERSECTION")
        self.assertEqual(hit["distance"], 0)
        omit = {frozenset([b.name, a.name])}
        self.assertEqual(results(a, b, exclusions=omit), [])
        self.assertEqual(results(a, b, exclusions=omit, clearance=True), [])

    def test_coincident_with_reversed_normals(self):
        a, b = cube(), cube()
        b.data.flip_normals()
        self.assertEqual(results(a, b)[0]["code"], "INTERSECTION")

    def test_rotated_nonuniform_and_mirrored(self):
        a, b = cube(), cube(2.5)
        b.rotation_euler.z = math.pi / 4
        b.scale = (-2, 1, 0.5)
        self.assertEqual(results(a, b)[0]["code"], "INTERSECTION")
        self.assertEqual(results(a, b, clearance=True)[0]["distance"], 0)

    def test_contacts(self):
        a = cube()
        for coords in [(2, 0, 0), (2, 2, 0), (2, 2, 2), (2, 0.25, 0.75)]:
            with self.subTest(coords=coords):
                self.assertEqual(results(a, cube(*coords))[0]["code"], "CONTACT")

    def test_separated_and_metric_threshold(self):
        a, b = cube(), cube(2.125)
        self.assertEqual(results(a, b, tolerance=0.124), [])
        self.assertEqual(results(a, b, tolerance=0.125)[0]["code"], "CONTACT")
        self.assertAlmostEqual(results(a, b, clearance=True)[0]["distance"], 0.125)

    def test_containment_is_only_candidate(self):
        a, b = cube(), cube()
        b.scale *= 0.25
        self.assertEqual(results(a, b), [])
        self.assertEqual(results(a, b, candidates=True)[0]["code"], "CANDIDATE")
        self.assertAlmostEqual(results(a, b, clearance=True)[0]["distance"], 0.75)

    def test_separation_despite_overlapping_bounds(self):
        a, b = cube(), cube(1.9, 1.9)
        b.rotation_euler.z = math.pi / 4
        self.assertEqual(results(a, b), [])
        self.assertAlmostEqual(results(a, b, clearance=True)[0]["distance"],
                               0.9 * math.sqrt(2) - 1, places=5)

    def test_evaluated_array_and_parent(self):
        a, b = cube(), cube(5)
        parent = cube(-1)
        b.parent = parent
        self.assertEqual(results(a, b), [])
        mod = a.modifiers.new("Copies", 'ARRAY')
        mod.count = 2
        mod.relative_offset_displace = (1.75, 0, 0)
        self.assertEqual(results(a, b)[0]["code"], "INTERSECTION")
        self.assertEqual(len(a.data.vertices), 8)

    def test_loose_and_collapsed_ignored(self):
        a = mesh_object([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2)])
        b = mesh_object([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 10)], [(0, 1, 2)])
        self.assertIsNone(capture(a)[0])
        self.assertAlmostEqual(results(b, cube(0, 0, 11), clearance=True)[0]["distance"], 10)

    def test_edge_interior_gap(self):
        a = mesh_object([(-2, 0, 0), (2, 0, 0), (0, -1, -1)], [(0, 1, 2)])
        b = mesh_object([(0, -2, 0.2), (0, 2, 0.2), (1, 0, 1.2)], [(0, 1, 2)])
        self.assertAlmostEqual(results(a, b, clearance=True)[0]["distance"], 0.2, places=6)
        self.assertEqual(results(a, b, tolerance=0.21)[0]["code"], "CONTACT")

    def test_open_triangles(self):
        a = mesh_object([(-2, -1, 0), (2, -1, 0), (0, 2, 0)], [(0, 1, 2)])
        b = mesh_object([(0, -1, -1), (0, -1, 1), (0, 2, 0)], [(0, 1, 2)])
        self.assertEqual(results(a, b)[0]["code"], "INTERSECTION")
        c = mesh_object([(0, -1, 0), (0.5, 1, 0), (-0.5, 1, 0)], [(0, 1, 2)])
        self.assertEqual(results(a, c)[0]["code"], "CONTACT")

    def test_all_pairs_and_empty_scope(self):
        self.assertEqual(results(), [])
        self.assertEqual(results(cube()), [])
        parts = [cube(i * 4) for i in range(5)]
        self.assertEqual(len(results(*parts, clearance=True)), 10)

    def test_rigid_transform_invariance(self):
        # Nearly parallel world-space edges are particularly sensitive to numeric
        # error. Keep the random seed fixed for reproducible regression checks.
        rng = random.Random(45)
        a, b = cube(), cube()
        for gap, expected in [(0, "CONTACT"), (0.125, None), (-0.125, "INTERSECTION")]:
            for i in range(60):
                rotation = Euler([rng.uniform(0, 6.28) for _ in range(3)])
                a.matrix_world = rotation.to_matrix().to_4x4()
                b.matrix_world = a.matrix_world @ Matrix.Translation((2 + gap, 0, 0))
                with self.subTest(gap=gap, index=i):
                    hits = results(a, b, tolerance=1e-5)
                    self.assertEqual(hits[0]["code"] if hits else None, expected)
                    distance = results(a, b, clearance=True)[0]["distance"]
                    self.assertAlmostEqual(distance, max(gap, 0), delta=1e-5)

    def test_invalid_tolerance(self):
        for bad in (-1, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                list(pairs([], bad, set()))


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SurfaceTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise RuntimeError("Surface tests failed")
