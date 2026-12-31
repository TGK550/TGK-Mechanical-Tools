# SPDX-License-Identifier: GPL-3.0-or-later
"""Bounded-memory surface queries on evaluated triangles in Blender units."""

from functools import cached_property
from math import hypot, isfinite, sqrt

from mathutils.bvhtree import BVHTree
from mathutils.geometry import closest_point_on_tri


def _bounds(points):
    return tuple((min(axis), max(axis)) for axis in zip(*points))


def _gap(a, b):
    """Euclidean lower bound between two axis-aligned boxes."""
    return hypot(*(max(0.0, l - y, x - h) for (l, h), (x, y) in zip(a, b)))


class _Node:
    """Lazy median-split BVH. Leaves carry triangles, internal nodes carry bounds."""

    def __init__(self, triangles):
        self.triangles = triangles
        self.size = len(triangles)
        self.box = tuple((min(box[i][0] for box, _ in triangles),
                          max(box[i][1] for box, _ in triangles)) for i in range(3))

    @cached_property
    def children(self):
        axis = max(range(3), key=lambda i: self.box[i][1] - self.box[i][0])
        items = self.triangles
        items.sort(key=lambda item: sum(item[0][axis]))
        middle = self.size // 2
        self.triangles = None
        return _Node(items[:middle]), _Node(items[middle:])


class Surface:
    def __init__(self, name, vertices, indices):
        self.name = name
        self.vertices = vertices
        self.indices = indices
        self.box = tuple((min(p[i] for p in vertices), max(p[i] for p in vertices))
                         for i in range(3))
        self.extent = max(h - l for l, h in self.box)

    @cached_property
    def nearest(self):
        return BVHTree.FromPolygons(self.vertices, self.indices, all_triangles=True)

    @cached_property
    def root(self):
        triangles = []
        for face in self.indices:
            tri = tuple(self.vertices[i] for i in face)
            triangles.append((_bounds(tri), tri))
        return _Node(triangles)

    @cached_property
    def orientation(self):
        """Infer winding if all connected shells are closed and agree in sign."""
        directed = {}
        links = [[] for _ in self.indices]
        for index, face in enumerate(self.indices):
            for u, v in zip(face, face[1:] + face[:1]):
                if (u, v) in directed:
                    return 0
                directed[u, v] = index
                if (v, u) in directed:
                    other = directed[v, u]
                    links[index].append(other)
                    links[other].append(index)
        if any(len(adjacent) != 3 for adjacent in links):
            return 0
        seen = set()
        sign = 0
        for seed in range(len(links)):
            if seed in seen:
                continue
            seen.add(seed)
            origin = self.vertices[self.indices[seed][0]]
            volume = 0.0
            todo = [seed]
            while todo:
                current = todo.pop()
                a, b, c = (self.vertices[i] - origin for i in self.indices[current])
                volume += a.dot(b.cross(c))
                for index in links[current]:
                    if index not in seen:
                        seen.add(index)
                        todo.append(index)
            if abs(volume) < 1e-10 * self.extent ** 3 or volume * sign < 0:
                return 0
            sign = 1 if volume > 0 else -1
        return sign


def snapshot(obj, depsgraph):
    """Copy evaluated surface data without retaining any temporary Blender IDs."""
    if obj.type != 'MESH':
        return None
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        return None
    try:
        world = evaluated.matrix_world
        if not all(isfinite(x) for row in world for x in row):
            raise ValueError("Non-finite world transform")
        mesh.calc_loop_triangles()
        # Compact away loose vertices and collapsed triangles. Loose geometry can
        # otherwise give an invalid upper bound for the nearest-surface search.
        points = {}
        faces = []
        for triangle in mesh.loop_triangles:
            face = tuple(triangle.vertices)
            for index in face:
                if index not in points:
                    point = world @ mesh.vertices[index].co
                    if not all(map(isfinite, point)):
                        raise ValueError("Non-finite world coordinates")
                    points[index] = point
            a, b, c = (points[i] for i in face)
            area2 = (b - a).cross(c - a).length_squared
            if not isfinite(area2):
                raise ValueError("Triangle exceeds numeric range")
            if area2 > 0.0:
                faces.append(face)
        if not faces:
            return None
        referenced = dict.fromkeys(i for face in faces for i in face)
        remap = {index: number for number, index in enumerate(referenced)}
        return Surface(obj.name, [points[i] for i in referenced],
                       [tuple(remap[i] for i in face) for face in faces])
    finally:
        evaluated.to_mesh_clear()


def _edges(tri):
    return zip(tri, tri[1:] + tri[:1])


def _cut(tri, sides, origin, axis):
    """Project the triangle/plane intersection segment onto their common line."""
    coords = []
    for index, (a, b) in enumerate(_edges(tri)):
        first, second = sides[index], sides[(index + 1) % 3]
        if first == 0.0:
            coords.append((a - origin).dot(axis))
        elif first * second < 0.0:
            t = first / (first - second)
            coords.append((a - origin).dot(axis) + t * (b - a).dot(axis))
    return min(coords), max(coords)


def _patch_overlap(a, b, normal, eps):
    """Separating-axis test for positive in-plane area, excluding edge contact."""
    for tri in (a, b):
        for start, end in _edges(tri):
            axis = normal.cross(end - start).normalized()
            x = [(p - start).dot(axis) for p in a]
            y = [(p - start).dot(axis) for p in b]
            if min(max(x), max(y)) - max(min(x), min(y)) <= eps:
                return False
    return True


def _crossing(a, b, left, right, eps):
    """Return 2 for crossing evidence, 1 for ambiguous touch and 0 otherwise."""
    n = (a[1] - a[0]).cross(a[2] - a[0]).normalized()
    m = (b[1] - b[0]).cross(b[2] - b[0]).normalized()
    sa = [(p - b[0]).dot(m) for p in a]
    sb = [(p - a[0]).dot(n) for p in b]
    axis = n.cross(m)
    if axis.length < 1e-6:
        # Coincident patches of *outward* skins imply shared material locally
        # only if both interiors lie on the same side of the patch.
        if (max(map(abs, sa + sb)) <= eps and _patch_overlap(a, b, n, eps)
                and left.orientation * right.orientation * n.dot(m) > 0):
            return 2
        return 0
    if min(sa) > 0 or max(sa) < 0 or min(sb) > 0 or max(sb) < 0:
        return 0
    axis.normalize()
    x, y = _cut(a, sa, a[0], axis)
    u, v = _cut(b, sb, a[0], axis)
    overlap = min(y, v) - max(x, u)
    if overlap < 0:
        return 0
    if overlap > eps and all(min(s) < -eps and max(s) > eps for s in (sa, sb)):
        return 2
    return 1


def _gap_squared(a, b):
    """Closest features of two non-crossing triangles, including edge interiors."""
    best = min((p - closest_point_on_tri(p, *other)).length_squared
               for tri, other in ((a, b), (b, a)) for p in tri)
    if best == 0:
        return 0.0
    for u, v in _edges(a):
        for w, x in _edges(b):
            d, e = v - u, x - w
            normal = d.cross(e)
            denominator = normal.length_squared
            if denominator <= 1e-12 * d.length_squared * e.length_squared:
                continue  # Near-parallel edges use the endpoint tests above.
            offset = w - u
            t = offset.cross(e).dot(normal) / denominator
            s = offset.cross(d).dot(normal) / denominator
            if 0 <= t <= 1 and 0 <= s <= 1:
                # Use the actual points to avoid understating near-parallel gaps.
                best = min(best, (t * d - offset - s * e).length_squared)
    return best


def _measure(left, right, limit, clearance):
    """Depth-first branch and bound. Yield control periodically on dense meshes."""
    # A measured vertex-to-face distance is an upper bound. Never use a
    # vertex-only sample as the final clearance without checking lower bounds.
    if len(left.vertices) > len(right.vertices):
        left, right = right, left
    count = len(left.vertices)
    best = float("inf")
    for i in range(0, count, max(1, count // 12)):
        distance = right.nearest.find_nearest(left.vertices[i])[3]
        if distance is not None:
            best = min(best, distance)
    eps = 3e-7 * max(left.extent, right.extent)
    lower = _gap(left.box, right.box)
    if (clearance or lower > 0) and best <= lower:
        return False, best
    stack = [(left.root, right.root)]
    work = 0
    while stack:
        a, b = stack.pop()
        work += 1
        if work >= 100:
            work = 0
            yield None
        if _gap(a.box, b.box) > min(best, limit):
            continue
        if max(a.size, b.size) > 4:
            branches = [(c, b) for c in a.children] if a.size >= b.size else [
                (a, c) for c in b.children]
            # Visit the closer child first so the upper bound tightens early.
            stack.extend(sorted(branches, key=lambda pair: -_gap(pair[0].box, pair[1].box)))
            continue
        for box_a, tri_a in a.triangles:
            for box_b, tri_b in b.triangles:
                work += 1
                bound = _gap(box_a, box_b)
                if bound > min(best, limit):
                    continue
                if bound == 0:
                    hit = _crossing(tri_a, tri_b, left, right, eps)
                    if hit == 2:
                        return True, 0.0
                    if hit == 1:
                        best = 0.0
                if bound < best:
                    best = min(best, sqrt(_gap_squared(tri_a, tri_b)))
                if clearance and best == 0.0:
                    return False, best
    return False, best


def pairs(surfaces, tolerance, exclusions, clearance=False, candidates=False):
    """Yield a result per relevant pair, interleaved with cooperative progress ticks.

    Distances are in world Blender units. Caller applies display units and
    decides which clearance observations breach the requested threshold.
    """
    if not isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and non-negative")
    ordered = sorted(surfaces, key=lambda surface: surface.box[0][0])
    limit = float("inf") if clearance else tolerance
    visited = 0
    for i, a in enumerate(ordered):
        yield None
        for j in range(i + 1, len(ordered)):
            b = ordered[j]
            if b.box[0][0] - a.box[0][1] > limit:
                break
            visited += 1
            if visited % 64 == 0:
                yield None
            names = [a.name, b.name]
            if frozenset(names) in exclusions or _gap(a.box, b.box) > limit:
                continue
            crossing, gap = yield from _measure(a, b, limit, clearance)
            if clearance:
                code, message = "CLEARANCE", "Estimated minimum surface separation"
            elif crossing:
                code, message = "INTERSECTION", "Surface crossing or shared solid patch"
            elif gap <= tolerance:
                code, message = "CONTACT", "Surfaces touch or lie within tolerance"
            elif candidates:
                code, message = "CANDIDATE", "Bounds within tolerance. Inspect for containment"
                gap = None
            else:
                continue
            yield dict(code=code, objects=names, distance=gap, message=message)
