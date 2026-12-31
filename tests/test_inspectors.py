# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in Blender with --background --factory-startup --python-exit-code 1."""

import json
import sys
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.inspectors import assembly, geometry


def mesh_object(points, faces=(), edges=()):
    mesh = bpy.data.meshes.new("Fixture")
    mesh.from_pydata(points, edges, faces)
    mesh.update()
    return link("Part", mesh)


def link(name, data=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def cube():
    bpy.ops.mesh.primitive_cube_add()
    return bpy.context.object


def inspect(obj, module=geometry, **settings):
    options = dict(duplicate_tolerance=1e-5, min_dimension=0, max_dimension=0)
    options.update(settings)
    graph = bpy.context.evaluated_depsgraph_get()
    rows = [row for row in module(obj, graph, options) if row is not None]
    json.dumps(rows, allow_nan=False)
    return {row["code"]: row for row in rows}


class InspectorTests(unittest.TestCase):
    def setUp(self):
        self.before = set(bpy.data.objects)

    def tearDown(self):
        for obj in set(bpy.data.objects) - self.before:
            bpy.data.objects.remove(obj, do_unlink=True)

    def test_clean_world_translation(self):
        obj = cube()
        obj.location = (1e7, 1e7, 1e7)
        self.assertEqual(inspect(obj), {})

    def test_coincident_cluster(self):
        obj = mesh_object([(0, 0, 0)] * 3 + [(0, 0, 1)])
        rows = inspect(obj, duplicate_tolerance=0)
        self.assertEqual(rows["DUPLICATE_VERTICES"]["details"]["count"], 3)
        self.assertEqual(rows["ISOLATED_VERTICES"]["details"]["count"], 4)
        self.assertIn("NO_FACES", rows)

    def test_duplicate_distances_include_scale(self):
        obj = mesh_object([(0, 0, 0), (0.01, 0, 0)])
        obj.scale.x = 0.1
        self.assertIn("DUPLICATE_VERTICES", inspect(obj, duplicate_tolerance=0.002))
        self.assertNotIn("DUPLICATE_VERTICES", inspect(obj, duplicate_tolerance=0.0001))

    def test_degenerate_face_and_open_boundaries(self):
        obj = mesh_object([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2)])
        rows = inspect(obj)
        self.assertEqual(rows["DEGENERATE_FACES"]["details"]["count"], 1)
        self.assertEqual(rows["NON_MANIFOLD"]["severity"], "INFO")
        self.assertEqual(rows["NON_MANIFOLD"]["details"]["boundary"], 3)

    def test_wire_and_isolated(self):
        obj = mesh_object([(0, 0, 0), (0, 1, 0), (0, 0, 1)], edges=[(0, 1)])
        rows = inspect(obj)
        self.assertEqual(rows["NON_MANIFOLD"]["details"]["wire"], 1)
        self.assertEqual(rows["ISOLATED_VERTICES"]["details"]["count"], 1)

    def test_reversed_winding(self):
        obj = mesh_object([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)],
                          [(0, 1, 2), (0, 3, 2)])
        self.assertEqual(inspect(obj)["INCONSISTENT_NORMALS"]["details"]["count"], 1)

    def test_nonmanifold_edge(self):
        obj = mesh_object([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)],
                          [(0, 1, 2), (1, 0, 3), (0, 1, 4)])
        result = inspect(obj)["NON_MANIFOLD"]
        self.assertEqual(result["details"]["multi_face"], 1)
        self.assertEqual(result["severity"], "WARNING")

    def test_disconnected_fans(self):
        obj = mesh_object([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1),
                           (-1, 0, 0), (0, -1, 0), (0, 0, -1)],
                          [(0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2),
                           (0, 4, 5), (0, 6, 4), (0, 5, 6), (4, 6, 5)])
        self.assertEqual(inspect(obj)["NON_MANIFOLD"]["details"]["split_vertices"], 1)

    def test_unapplied_channels_and_dimensions(self):
        obj = cube()
        obj.scale = (-1, -1, 2)
        obj.rotation_euler.z = 0.4
        rows = inspect(obj, max_dimension=3)
        self.assertIn("NEGATIVE_SCALE", rows)
        self.assertIn("UNAPPLIED_TRANSFORM", rows)
        self.assertIn("DIMENSIONS", rows)
        self.assertIn("DIMENSIONS", inspect(obj, min_dimension=2.1))
        self.assertNotIn("DIMENSIONS", inspect(obj, min_dimension=1.9, max_dimension=4.1))

    def test_singular_scale(self):
        obj = cube()
        obj.scale.z = 0
        self.assertEqual(inspect(obj)["INVALID_TRANSFORM"]["severity"], "ERROR")

    def test_empty_and_marker(self):
        self.assertIn("EMPTY_MESH", inspect(mesh_object([])))
        marker = link("Marker")
        self.assertEqual(inspect(marker)["EMPTY_OBJECT"]["severity"], "INFO")
        cube().parent = marker
        self.assertNotIn("EMPTY_OBJECT", inspect(marker))

    def test_evaluated_stats_and_base_topology(self):
        obj = cube()
        array = obj.modifiers.new("Array", 'ARRAY')
        array.count = 3
        rows = inspect(obj, max_dimension=5)
        self.assertIn("DIMENSIONS", rows)
        self.assertNotIn("DUPLICATE_VERTICES", rows)
        info = inspect(obj, assembly)["COMPONENT"]["details"]
        self.assertEqual((info["vertices"], info["faces"], info["triangles"]), (24, 18, 36))
        self.assertEqual(len(obj.data.vertices), 8)

    def test_parent_and_collection(self):
        parent = link("Anchor")
        obj = cube()
        obj.parent = parent
        obj.location = (2, 3, 4)
        extra = bpy.data.collections.new("Additional")
        try:
            extra.objects.link(obj)
            info = inspect(obj, assembly)["COMPONENT"]["details"]
            self.assertIn(extra.name, info["collections"])
            self.assertEqual(info["origin"], [2, 3, 4])
            self.assertEqual(info["parent"], parent.name)
            owner = inspect(parent, assembly)["COMPONENT"]["details"]
            self.assertEqual(owner["children"], [obj.name])
        finally:
            bpy.data.collections.remove(extra)

    def test_constraints_and_missing_references(self):
        obj = cube()
        constraint = obj.constraints.new("COPY_LOCATION")
        obj.constraints.new("LIMIT_ROTATION")
        rows = inspect(obj, assembly)
        self.assertIn("MISSING_REFERENCE", rows)
        constraint.target = link("Target")
        rows = inspect(obj, assembly)
        self.assertNotIn("MISSING_REFERENCE", rows)
        constraints = rows["COMPONENT"]["details"]["constraints"]
        self.assertEqual(len(constraints), 2)
        self.assertEqual(constraints[0]["targets"][0]["name"], constraint.target.name)

    def test_missing_group_and_modifier(self):
        obj = cube()
        target = cube()
        con = obj.constraints.new("COPY_LOCATION")
        con.target = target
        con.subtarget = "Guide"
        obj.modifiers.new("Subtract", "BOOLEAN")
        rows = inspect(obj, assembly)
        self.assertEqual(len(rows["MISSING_REFERENCE"]["details"]["references"]), 2)
        target.vertex_groups.new(name="Guide")
        self.assertEqual(len(inspect(obj, assembly)["MISSING_REFERENCE"]["details"]["references"]), 1)

    def test_pivot_target_optional(self):
        obj = cube()
        obj.constraints.new("PIVOT")
        self.assertNotIn("MISSING_REFERENCE", inspect(obj, assembly))

    def test_missing_cache(self):
        obj = cube()
        obj.constraints.new("TRANSFORM_CACHE")
        rows = inspect(obj, assembly)
        self.assertIn("MISSING_REFERENCE", rows)

    def test_missing_bone(self):
        obj = cube()
        rig_data = bpy.data.armatures.new("Rig")
        rig = link("Frame", rig_data)
        try:
            obj.parent = rig
            obj.parent_type = 'BONE'
            obj.parent_bone = "MissingBone"
            rows = inspect(obj, assembly)
            self.assertIn("Parent bone", rows["MISSING_REFERENCE"]["details"]["references"])
            self.assertEqual(rows["COMPONENT"]["details"]["parent_type"], "BONE")
        finally:
            bpy.data.objects.remove(rig, do_unlink=True)
            bpy.data.armatures.remove(rig_data)

    def test_pivot_location(self):
        obj = mesh_object([(3, 1, 0), (5, 1, 0), (3, 3, 0)], [(0, 1, 2)])
        obj.scale.x = 2
        obj.location.x = 4
        rows = inspect(obj, assembly)
        self.assertEqual(rows["OFFSET_ORIGIN"]["severity"], "INFO")
        self.assertEqual(rows["COMPONENT"]["details"]["center_offset"], [8, 2, 0])

    def test_close_generator_leaves_object_intact(self):
        obj = cube()
        graph = bpy.context.evaluated_depsgraph_get()
        before = ([tuple(v.co) for v in obj.data.vertices], obj.matrix_world.copy(),
                  obj.select_get(), len(bpy.data.meshes))
        job = geometry(obj, graph, {"duplicate_tolerance": 0})
        self.assertIsNone(next(job))
        job.close()
        after = ([tuple(v.co) for v in obj.data.vertices], obj.matrix_world.copy(),
                 obj.select_get(), len(bpy.data.meshes))
        self.assertEqual(before, after)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(InspectorTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise AssertionError("Inspector tests failed")
