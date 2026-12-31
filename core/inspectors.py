# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-destructive mesh and component diagnostics for Blender Object Mode."""

from math import isfinite

import bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree


def _row(obj, code, message, severity="INFO", **details):
    return dict(objects=[obj.name], code=code, message=message,
                severity=severity, details=details)


def _finite(values):
    return all(isfinite(v) for v in values)


def _finite_matrix(matrix):
    return all(_finite(row) for row in matrix)


def _topology(obj, linear, tolerance):
    # Transform the copy without translation. A large world offset would throw
    # away significant digits before the distance and area tests.
    bm = bmesh.new(use_operators=False)
    try:
        bm.from_mesh(obj.data)
        bm.transform(linear.to_4x4())
        tree = KDTree(len(bm.verts))
        isolated = disconnected = 0
        for i, vertex in enumerate(bm.verts):
            if not _finite(vertex.co):
                yield _row(obj, "INVALID_VERTEX",
                           "Non-finite vertex coordinates. Topology scan stopped.",
                           "ERROR", vertex=i)
                return
            tree.insert(vertex.co, i)
            if not vertex.link_edges:
                isolated += 1
            elif not vertex.is_manifold and all(e.is_manifold for e in vertex.link_edges):
                disconnected += 1  # closed fans touching at just one point
            if i % 1024 == 0:
                yield None

        if isolated:
            yield _row(obj, "ISOLATED_VERTICES", f"{isolated} vertices without edges.",
                       "WARNING", count=isolated)

        if len(bm.verts) > 1:
            tree.balance()
            affected = 0
            for i, vertex in enumerate(bm.verts):
                # At most two neighbors suffice, even for coincident clusters.
                if any(j != i and d <= tolerance for _, j, d in tree.find_n(vertex.co, 2)):
                    affected += 1
                if i % 512 == 0:
                    yield None
            if affected:
                yield _row(obj, "DUPLICATE_VERTICES",
                           f"{affected} vertices have a neighbor within tolerance.",
                           "WARNING", count=affected, tolerance=tolerance)
        del tree

        wire = boundary = multiple = reversed_edges = 0
        for i, edge in enumerate(bm.edges):
            if edge.is_wire:
                wire += 1
            elif edge.is_boundary:
                boundary += 1
            elif not edge.is_manifold:
                multiple += 1
            elif not edge.is_contiguous:
                reversed_edges += 1
            if i % 2048 == 0:
                yield None

        if wire or boundary or multiple or disconnected:
            yield _row(obj, "NON_MANIFOLD",
                       f"{boundary} boundary, {wire} wire, {multiple} multi-face edges, "
                       f"{disconnected} split vertices.",
                       "WARNING" if multiple or disconnected else "INFO",
                       boundary=boundary, wire=wire, multi_face=multiple,
                       split_vertices=disconnected)
        if reversed_edges:
            yield _row(obj, "INCONSISTENT_NORMALS",
                       f"{reversed_edges} shared edges have inconsistent face winding.",
                       "WARNING", count=reversed_edges)

        degenerate = 0
        for i, face in enumerate(bm.faces):
            # A relative area criterion avoids a fixed cutoff for tiny parts.
            longest = max(edge.calc_length() for edge in face.edges)
            area = face.calc_area()
            if not isfinite(area) or area <= 1.0e-9 * longest * longest:
                degenerate += 1
            if i % 1024 == 0:
                yield None
        if degenerate:
            yield _row(obj, "DEGENERATE_FACES",
                       f"{degenerate} faces have negligible or invalid area.",
                       "WARNING", count=degenerate)
    finally:
        bm.free()


def geometry(obj, depsgraph, settings):
    """Yield findings and cooperative progress ticks. Thresholds are in BU."""
    evaluated = obj.evaluated_get(depsgraph)
    world = evaluated.matrix_world.copy()
    if not _finite_matrix(world) or not _finite_matrix(obj.matrix_basis):
        yield _row(obj, "INVALID_TRANSFORM", "Non-finite transform.", "ERROR")
        return
    linear = world.to_3x3()
    det = linear.determinant()
    if not isfinite(det) or det == 0:
        yield _row(obj, "INVALID_TRANSFORM", "Singular or invalid world transform.", "ERROR")
        return
    if det < 0 or any(x < 0 for x in (*obj.scale, *obj.delta_scale)):
        yield _row(obj, "NEGATIVE_SCALE",
                   "Negative local scale or mirrored world transform. Check handedness.")
    basis = obj.matrix_basis.to_3x3()
    if any(abs(basis[i][j] - (i == j)) > 1e-6 for i in range(3) for j in range(3)):
        yield _row(obj, "UNAPPLIED_TRANSFORM",
                   "Local rotation or scale differs from identity.")

    if obj.type == 'EMPTY':
        if not (obj.children or obj.constraints or obj.animation_data or obj.data
                or obj.instance_type != 'NONE'):
            yield _row(obj, "EMPTY_OBJECT", "Leaf empty. Check whether it is a marker.")
        return
    if obj.type != 'MESH':
        return
    if not obj.data or not obj.data.vertices:
        yield _row(obj, "EMPTY_MESH", "No base mesh vertices. Check procedural inputs.",
                   "WARNING")
    else:
        if not obj.data.polygons:
            yield _row(obj, "NO_FACES", "Base mesh has no faces.")
        yield from _topology(obj, linear, max(0.0, settings["duplicate_tolerance"]))

    if not evaluated.data or not evaluated.data.vertices:
        return
    dims = list(evaluated.dimensions)
    lower, upper = settings["min_dimension"], settings["max_dimension"]
    if not _finite(dims):
        yield _row(obj, "DIMENSIONS", "Invalid evaluated dimensions.", "ERROR")
    elif (lower > 0 and min(dims) < lower) or (upper > 0 and max(dims) > upper):
        yield _row(obj, "DIMENSIONS", "Evaluated dimensions outside configured limits (BU).",
                   "WARNING", dimensions=dims, minimum=lower, maximum=upper)


def _missing(block):
    return block is None or getattr(block, "is_missing", False)


def _missing_target(target, subtarget):
    if _missing(target):
        return True
    if not subtarget:
        return False
    if target.type == 'ARMATURE':
        return _missing(target.data) or subtarget not in target.data.bones
    if target.type in {'MESH', 'LATTICE'}:
        return subtarget not in target.vertex_groups
    return False


def _constraint_info(constraint, owner, missing):
    prefix = f"{owner} / {constraint.name}"
    info = dict(name=constraint.name, owner=owner, type=constraint.type,
                muted=constraint.mute, influence=constraint.influence,
                valid=constraint.is_valid, targets=[])
    if not isfinite(info["influence"]):
        info["influence"] = None

    def check(target, subtarget="", required=True):
        if target:
            info["targets"].append(dict(name=target.name, subtarget=subtarget))
        if (required or target) and _missing_target(target, subtarget):
            missing.append(prefix + " / " + (subtarget or "target"))

    if constraint.type == 'ARMATURE':
        if not constraint.targets:
            missing.append(prefix + " / targets")
        for slot in constraint.targets:
            check(slot.target, slot.subtarget)
    elif hasattr(constraint, "target"):
        optional = (constraint.type in {'PIVOT', 'IK'}
                    or getattr(constraint, "use_eval_time", False))
        check(constraint.target, getattr(constraint, "subtarget", ""), not optional)
    if constraint.type == 'ACTION' and _missing(constraint.action):
        missing.append(prefix + " / action")
    if constraint.type == 'TRANSFORM_CACHE' and _missing(constraint.cache_file):
        missing.append(prefix + " / cache")
    if hasattr(constraint, "use_active_clip") and not constraint.use_active_clip:
        if _missing(constraint.clip):
            missing.append(prefix + " / clip")
    if 'CUSTOM' in {constraint.owner_space, constraint.target_space}:
        check(constraint.space_object, constraint.space_subtarget)
    return info


def _references(obj):
    missing = []
    if obj.is_missing or (obj.type != 'EMPTY' and _missing(obj.data)):
        missing.append("Object or data block")
    if obj.type == 'EMPTY' and obj.empty_display_type == 'IMAGE' and _missing(obj.data):
        missing.append("Image data")
    if obj.instance_type == 'COLLECTION' and _missing(obj.instance_collection):
        missing.append("Collection instance")
    if obj.parent:
        if obj.parent.is_missing:
            missing.append("Parent")
        elif obj.parent_type == 'BONE':
            if obj.parent.type != 'ARMATURE' or not obj.parent_bone or _missing_target(
                    obj.parent, obj.parent_bone):
                missing.append("Parent bone")
        elif obj.parent_type in {'VERTEX', 'VERTEX_3'} and obj.parent.type == 'MESH':
            count = 3 if obj.parent_type == 'VERTEX_3' else 1
            if _missing(obj.parent.data) or any(
                    idx >= len(obj.parent.data.vertices) for idx in obj.parent_vertices[:count]):
                missing.append("Parent vertex")
    elif obj.parent_type in {'BONE', 'VERTEX', 'VERTEX_3'}:
        missing.append("Parent")

    for modifier in obj.modifiers:
        if modifier.type in {'ARMATURE', 'CURVE', 'LATTICE', 'MESH_DEFORM', 'HOOK'}:
            if _missing(modifier.object):
                missing.append(modifier.name + " / object")
        elif modifier.type == 'BOOLEAN' and modifier.operand_type == 'OBJECT':
            if _missing(modifier.object):
                missing.append(modifier.name + " / operand")
        elif modifier.type in {'SHRINKWRAP', 'SURFACE_DEFORM'} and _missing(modifier.target):
            missing.append(modifier.name + " / target")
    return missing


def _constraints(obj):
    for c in obj.constraints:
        yield obj.name, c
    if obj.pose:
        for bone in obj.pose.bones:
            for c in bone.constraints:
                yield bone.name, c


def assembly(obj, depsgraph, settings):
    """Inventory one object. Statistics refer to its evaluated mesh."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.data if evaluated.type == 'MESH' else None
    origin = evaluated.matrix_world.translation
    missing = _references(obj)
    constraints = []
    for i, (owner, constraint) in enumerate(_constraints(obj)):
        constraints.append(_constraint_info(constraint, owner, missing))
        if i % 128 == 0:
            yield None
    invalid = [c["name"] for c in constraints if not c["valid"] and not c["muted"]]
    parent = obj.parent
    collections = sorted(c.name for c in obj.users_collection)
    details = dict(
        type=obj.type, collections=collections,
        vertices=len(mesh.vertices) if mesh else 0,
        faces=len(mesh.polygons) if mesh else 0,
        triangles=len(mesh.loop_triangles) if mesh else 0,
        parent=parent.name if parent else None,
        parent_type=obj.parent_type if parent else None,
        parent_bone=obj.parent_bone if parent and obj.parent_type == 'BONE' else None,
        children=sorted(child.name for child in obj.children),
        constraints=constraints, origin=list(origin) if _finite(origin) else None,
        dimensions=None, center_offset=None,
    )

    outside = False
    if mesh and mesh.vertices and _finite_matrix(evaluated.matrix_world):
        dims = list(evaluated.dimensions)
        if _finite(dims):
            details["dimensions"] = dims
        corners = [Vector(p) for p in evaluated.bound_box]
        if all(_finite(p) for p in corners):
            # Is the local origin outside the evaluated local bounds?
            for axis in range(3):
                coordinates = [p[axis] for p in corners]
                lo, hi = min(coordinates), max(coordinates)
                margin = max(abs(lo), abs(hi)) * 1e-6
                if lo > margin or hi < -margin:
                    outside = True
            center = sum(corners, Vector()) / len(corners)
            offset = evaluated.matrix_world.to_3x3() @ center
            if _finite(offset):
                details["center_offset"] = list(offset)

    group = ", ".join(collections) or "Unlinked"
    summary = (f"{group} | Parent: {parent.name if parent else 'none'} | "
               f"{len(details['children'])} children, {len(constraints)} constraints, "
               f"{details['triangles']} triangles.")
    yield _row(obj, "COMPONENT", summary, **details)
    if outside:
        yield _row(obj, "OFFSET_ORIGIN", "Origin outside evaluated bounds. Check pivot.",
                   center_offset=details["center_offset"])
    if missing:
        yield _row(obj, "MISSING_REFERENCE",
                   "Check references: " + ", ".join(missing), "WARNING", references=missing)
    if invalid:
        yield _row(obj, "INVALID_CONSTRAINT",
                   "Blender flagged constraints: " + ", ".join(invalid),
                   "WARNING", constraints=invalid)
