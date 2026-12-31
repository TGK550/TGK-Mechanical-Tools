# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate independent inspection fixtures in Blender. See examples/README.md."""

import argparse
from math import atan2, cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy


# Set this when running the script from Blender's Text Editor.
DEFAULT_CASE = "collision"

PALETTE = {
    "Steel": (0.48, 0.58, 0.67),
    "Graphite": (0.068, 0.093, 0.132),
    "Orange": (1.0, 0.226, 0.025),
    "Blue": (0.027, 0.158, 0.334),
}


def circle(radius, count=32):
    return [(radius * cos(tau * i / count), radius * sin(tau * i / count))
            for i in range(count)]


def prism(points, depth):
    """Extrude one counterclockwise outline along Z."""
    n = len(points)
    vertices = [(x, y, z) for z in (-depth / 2, depth / 2) for x, y in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return vertices, faces


def box(x, y, z):
    a, b = x / 2, y / 2
    return prism([(-a, -b), (a, -b), (a, b), (-a, b)], z)


def annulus(outline, bore, depth):
    """Connect a star-shaped outer profile to a bore on matching radial rays."""
    n = len(outline)
    inside = [(bore * cos(atan2(y, x)), bore * sin(atan2(y, x))) for x, y in outline]
    vertices = [(x, y, z) for z in (-depth / 2, depth / 2)
                for x, y in outline + inside]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.extend([
            (i, j, j + 2*n, i + 2*n),
            (i + n, i + 3*n, j + 3*n, j + n),
            (i, i + n, j + n, j),
            (i + 2*n, j + 2*n, j + 3*n, i + 3*n),
        ])
    return vertices, faces


def capsule(length, radius, depth):
    points = [(radius * cos(i*pi/12), length + radius * sin(i*pi/12))
              for i in range(13)]
    points.extend((radius * cos(i*pi/12), radius * sin(i*pi/12))
                  for i in range(12, 25))
    return prism(points, depth)


def sphere(r, n=16):
    rings = n // 2
    vertices = [(0, 0, -r)]
    for k in range(1, rings):
        ang = pi * (k / rings - 0.5)
        vertices.extend((x, y, r * sin(ang)) for x, y in circle(r * cos(ang), n))
    top = len(vertices)
    vertices.append((0, 0, r))
    faces = []
    for i in range(n):
        a, b = i + 1, (i + 1) % n + 1
        faces.append((0, b, a))
        for _ in range(rings - 2):
            faces.append((a, b, b + n, a + n))
            a += n
            b += n
        faces.append((a, b, top))
    return vertices, faces


class Fixture:
    def __init__(self, case):
        self.scene = bpy.data.scenes.new(f"TGK | {case.title()}")
        self.scene.unit_settings.system = 'METRIC'
        self.scene.unit_settings.scale_length = 1.0
        self.scene.frame_start = self.scene.frame_end = 1
        self.scene.render.fps = 24
        self.materials = {}

    def part(self, name, shape, color="Steel", xyz=(0, 0, 0), parent=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(shape[0], [], shape[1])
        mesh.update()
        if color not in self.materials:
            mat = bpy.data.materials.new(f"Fixture | {color}")
            mat.diffuse_color = (*PALETTE[color], 1.0)
            self.materials[color] = mat
        mesh.materials.append(self.materials[color])
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        obj.color = self.materials[color].diffuse_color
        obj.parent = parent
        obj.location = xyz
        return obj


def key(obj, frame, xyz=None, angle=None):
    if xyz is not None:
        obj.location = xyz
        obj.keyframe_insert(data_path="location", frame=frame)
    if angle is not None:
        obj.rotation_euler.z = angle
        obj.keyframe_insert(data_path="rotation_euler", index=2, frame=frame)


def piston(f):
    """Solve a slider crank of radius 1 with a connecting rod of length 3."""
    f.scene.frame_end = 49
    crank = f.part("Flywheel", prism(circle(1.3, 48), 0.2), "Blue", (0, 0, -0.48))
    low = f.part("Crank pin", prism(circle(0.16), 0.2), "Orange")
    rod = f.part("Connecting rod", capsule(3, 0.20, 0.18))
    high = f.part("Wrist pin", prism(circle(0.13), 0.15), "Orange")
    head = f.part("Piston", prism(circle(0.32), 0.96), "Graphite")
    head.rotation_euler.x = -pi/2
    for side, x in (("Left", -0.56), ("Right", 0.56)):
        f.part(f"{side} guide", box(0.18, 3.6, 0.36), "Blue", (x, 3, 0.65))
    for frame in range(1, 50):
        t = tau * (frame - 1) / 48
        x, y = sin(t), cos(t)
        rise = sqrt(9 - x*x)
        key(crank, frame, angle=-t)
        key(low, frame, (x, y, -0.24))
        key(rod, frame, (x, y, 0), atan2(x, rise))
        key(high, frame, (0, y + rise, 0.225))
        key(head, frame, (0, y + rise, 0.65))


def gears(f):
    """Two stylized straight-sided tooth profiles with equal angular speeds."""
    f.scene.frame_end = 49
    pitch = tau / 12
    tooth = [(-0.5, 1.04), (-0.22, 1.04), (-0.14, 1.33),
             (0.14, 1.33), (0.22, 1.04)]
    profile = [(r * cos(pitch * (i + u)), r * sin(pitch * (i + u)))
               for i in range(12) for u, r in tooth]
    for label, direction, tint in (("Drive", 1, "Orange"), ("Driven", -1, "Blue")):
        pos = (-direction * 1.215, 0, 0)
        gear = f.part(f"{label} gear", annulus(profile, 0.24, 0.46), tint, pos)
        f.part(f"{label} axle", prism(circle(0.18), 0.95), "Graphite", pos)
        for frame in range(1, 50):
            t = direction * tau * (frame - 1) / 48
            key(gear, frame, angle=t if direction == 1 else t + pitch / 2)


def bearing(f):
    f.part("Outer race", annulus(circle(1.88, 48), 1.54, 0.58), "Blue")
    f.part("Inner race", annulus(circle(0.85, 48), 0.46, 0.58), "Graphite")
    for i, (x, y) in enumerate(circle(1.2, 10)):
        f.part(f"Ball {i+1:02}", sphere(0.31), "Orange" if i == 0 else "Steel", (x, y, 0))


def arm(f):
    f.scene.frame_end = 49
    base = f.part("Turntable", prism(circle(0.78), 0.36), "Graphite", (0, 0, -0.45))
    shoulder = f.part("Shoulder", capsule(2, 0.28, 0.22), "Blue", (0, 0, 0.45), base)
    elbow = f.part("Elbow", capsule(1.55, 0.21, 0.22), "Orange", (0, 2, 0.4), shoulder)
    f.part("Pivot", prism(circle(0.14), 0.12), "Steel", (0, 2, 0.2), shoulder)
    claw = [(-0.32, -0.15), (0.32, -0.15), (0.32, 0.48), (0.17, 0.48),
            (0.17, 0.1), (-0.17, 0.1), (-0.17, 0.48), (-0.32, 0.48)]
    f.part("Fork", prism(claw, 0.17), "Graphite", (0, 1.55, 0.38), elbow)
    for frame in range(1, 50):
        t = tau * (frame - 1) / 48
        key(shoulder, frame, angle=0.6 * sin(t))
        key(elbow, frame, angle=-0.8 + 0.7 * cos(t))


def plate():
    # Join two square annuli along their common seam without internal faces.
    outline = [(x / max(abs(x), abs(y)), y / max(abs(x), abs(y)))
               for x, y in circle(1, 24)]
    vertices, faces = annulus(outline, 0.225, 0.28)
    indices, combined = {}, []
    for offset in (-1, 1):
        for face in faces:
            coords = [(round(vertices[i][0] + offset, 7), round(vertices[i][1], 7),
                       vertices[i][2]) for i in face]
            if any(v[0] for v in coords):
                combined.append(tuple(indices.setdefault(v, len(indices)) for v in coords))
    return list(indices), combined


def bolt():
    # Map each group of four shank edges to one side of the hexagonal head.
    hexagon = circle(0.4, 6)
    head = []
    for i, (x, y) in enumerate(hexagon):
        nx, ny = hexagon[(i + 1) % 6]
        head.extend((x + u*(nx-x)/4, y + u*(ny-y)/4) for u in range(4))
    stem = circle(0.16, 24)
    vertices = [(x, y, z) for z, ring in ((-0.72, stem), (0.48, stem),
                                          (0.48, head), (0.72, head))
                for x, y in ring]
    faces = [tuple(reversed(range(24))), tuple(range(72, 96))]
    for k in (0, 24, 48):
        for i in range(24):
            a, b = k + i, k + (i+1) % 24
            faces.append((a, b, b+24, a+24))
    return vertices, faces


def fasteners(f):
    f.part("Upper plate", plate(), "Blue", (0, 0, 0.19))
    f.part("Lower plate", plate(), "Graphite", (0, 0, -0.19))
    for label, x in (("Left", -1), ("Right", 1)):
        f.part(f"{label} bolt", bolt(), "Steel", (x, 0, 0))
        f.part(f"{label} washer", annulus(circle(0.42), 0.21, 0.08), "Orange",
               (x, 0, 0.40))
        f.part(f"{label} nut", annulus(circle(0.39, 6), 0.21, 0.23), "Steel",
               (x, 0, -0.485))


def collision(f):
    f.scene.frame_end = 21
    slider = f.part("Slider", box(1.2, 1.0, 0.45), "Orange")
    f.part("Stop", box(0.9, 0.75, 0.8), "Blue")
    for label, y in (("Front", -0.84), ("Rear", 0.84)):
        f.part(f"{label} rail", box(9, 0.2, 0.58), "Graphite", (0, y, -0.12))
    for frame in range(1, 22):
        key(slider, frame, (0.4 * (frame - 11), 0, 0))


def defects(f):
    vertices, faces = box(1, 1, 1)
    faces[-1] = tuple(reversed(faces[-1]))
    f.part("Flipped face", (vertices, faces), "Orange", (-1.5, 0, 0))
    f.part("Open shell", (vertices, faces[:-1]), "Steel")
    mirrored = f.part("Mirrored", box(0.9, 1, 1), "Blue", (1.5, 0, 0))
    mirrored.scale.x = -1.35
    f.part("Loose duplicate", (vertices + [vertices[0]], faces[:-1]),
           "Graphite", (-1.5, 1.5, 0))
    f.part("Flat triangle", ([(-0.5, 0, 0), (0, 0, 0), (0.5, 0, 0)], [(0, 1, 2)]),
           "Orange", (0, 1.5, 0))
    f.part("Blank mesh", ([], []), xyz=(1.5, 1.5, 0))
    marker = bpy.data.objects.new("Unassigned helper", None)
    f.scene.collection.objects.link(marker)
    marker.location = (1.5, 1.5, 0)


def clean(f):
    f.part("Left block", box(2, 1.2, 1.2), "Blue", (-1.125, 0, 0))
    f.part("Right block", box(2, 1.2, 1.2), "Orange", (1.125, 0, 0))


CASES = {fn.__name__: fn for fn in (
    piston, gears, bearing, arm, fasteners, collision, defects, clean,
)}


def build(case):
    """Create a separate scene, activate it and select its components."""
    if case not in CASES:
        raise ValueError("Unknown example. Choose " + ", ".join(CASES))
    f = Fixture(case)
    CASES[case](f)
    bpy.context.window.scene = f.scene
    f.scene.frame_set(1)
    for obj in f.scene.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = f.scene.objects[0]
    return f.scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES, nargs="?", default=DEFAULT_CASE)
    parser.add_argument("--output", type=Path, help="New .blend file (optional)")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if args.output:
        if args.output.suffix.lower() != ".blend" or args.output.exists():
            parser.error("Choose a new .blend file.")
        if not args.output.parent.is_dir():
            parser.error("Choose an existing directory.")
    scene = build(args.case)
    if args.output:
        # Export just the fixture and its dependencies, even in a populated session.
        bpy.data.libraries.write(str(args.output.absolute()), {scene}, compress=True)
    print(f"{scene.name}: {len(scene.objects)} objects, frames 1 to {scene.frame_end}")


if __name__ == "__main__":
    main()
