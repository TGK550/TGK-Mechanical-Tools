# SPDX-License-Identifier: GPL-3.0-or-later
"""Cooperative, read-only inspection sessions. All Blender access stays on the main thread."""

import math
import time
from collections import Counter
from datetime import datetime, timezone

import bpy

from . import VERSION, inspectors, surface

MODES = ("INTERFERENCE", "ANIMATION", "GEOMETRY", "ASSEMBLY", "CLEARANCE")
MAX_ROWS = 100_000


def settings_from(context):
    options = context.window_manager.tgk
    fields = (
        "scope", "tolerance", "candidates", "frame_start", "frame_end", "step",
        "jump", "rotation_jump", "scale_jump", "duplicate_tolerance", "min_dimension",
        "max_dimension", "clearance",
    )
    result = {key: getattr(options, key) for key in fields}
    result["collection"] = options.collection.name if options.scope == "COLLECTION" and options.collection else None
    result["exclusions"] = [
        [pair.left.name, pair.right.name] for pair in options.exclusions
        if pair.left and pair.right and pair.left != pair.right
    ]
    result["meters_per_unit"] = context.scene.unit_settings.scale_length
    return result


def resolve(context):
    """Resolve only objects available to the current dependency graph."""
    options = context.window_manager.tgk
    if options.scope == "COLLECTION":
        if not options.collection:
            raise ValueError("Choose a collection first")
        objects = (obj for obj in options.collection.all_objects
                   if context.view_layer.objects.get(obj.name) == obj)
    elif options.scope == "LAYER":
        objects = context.view_layer.objects
    else:
        objects = context.selected_objects
    return sorted(objects, key=lambda obj: (obj.name.casefold(), obj.name))


def transform(obj, depsgraph):
    matrix = obj.evaluated_get(depsgraph).matrix_world.copy()
    if not all(math.isfinite(x) for row in matrix for x in row):
        return None
    if not math.isfinite(matrix.determinant()) or matrix.determinant() == 0:
        return None
    return matrix.decompose()


def motion(prev, now, settings):
    """Compare sampled world transforms. Quaternion signs are equivalent."""
    angle = prev[1].rotation_difference(now[1]).angle
    differences = {
        "jump": (now[0] - prev[0]).length,
        "rotation_jump": min(angle, abs(math.tau - angle)),
        "scale_jump": max(abs(a - b) for a, b in zip(prev[2], now[2])),
    }
    return {key: value for key, value in differences.items()
            if settings[key] > 0 and value > settings[key]}


class Analysis:
    """A single-use job. Consume steps() to completion, or close the iterator to cancel."""

    def __init__(self, context, mode):
        if mode not in MODES:
            raise ValueError("Unknown inspection")
        self.context = context
        self.scene = context.scene
        self.layer = context.view_layer
        self.mode = mode
        self.objects = resolve(context)
        self.ids = {obj.name: obj.session_uid for obj in self.objects}
        if len(self.ids) != len(self.objects):
            raise ValueError("Object names must be unique across linked libraries")
        self.cfg = s = settings_from(context)
        if mode == "ANIMATION" and s["frame_end"] < s["frame_start"]:
            raise ValueError("End frame must be at or after start")
        if mode == "GEOMETRY" and s["max_dimension"] and s["min_dimension"] > s["max_dimension"]:
            raise ValueError("Minimum dimension exceeds maximum")
        self.excluded = {frozenset(pair) for pair in s["exclusions"]}
        self.membership = {obj.name: sorted(c.name for c in obj.users_collection)
                           for obj in self.objects} if mode == "ASSEMBLY" else {}
        if self.membership:
            self.objects.sort(key=lambda obj: self.membership[obj.name])
        self.rows = []
        self.frame = self.scene.frame_current
        self.progress = 0.0
        self.report = None
        self.previous = {}
        self.stats = dict(objects=len(self.objects), meshes=sum(o.type == "MESH" for o in self.objects),
                          samples=0, surfaces_evaluated=0)
        self.groups = Counter()
        self.component_groups = {}

    def add(self, row):
        if len(self.rows) >= MAX_ROWS:
            raise ValueError("Result limit exceeded. Reduce objects or frame range")
        row["frame"] = self.frame
        self.rows.append(row)
        self.groups[row["code"]] += 1
        if row["code"] == "COMPONENT":
            details = row["details"]
            for key in ("vertices", "faces", "triangles"):
                self.stats[key] = self.stats.get(key, 0) + details[key]
            for collection in details["collections"]:
                self.component_groups.setdefault(collection, []).append(row["objects"][0])

    def note(self, obj, code, message, severity="WARNING", **details):
        self.add(dict(objects=[obj.name] if obj else [], code=code, message=message,
                      severity=severity, details=details))

    def inspect(self, depsgraph):
        for index, obj in enumerate(self.objects):
            self.progress = index / len(self.objects)
            check = inspectors.geometry if self.mode == "GEOMETRY" else inspectors.assembly
            for row in check(obj, depsgraph, self.cfg):
                if row:
                    self.add(row)
                yield
            yield

    def sample(self, depsgraph, index, total):
        surfaces = []
        for i, obj in enumerate(self.objects):
            self.progress = (index + 0.4 * i / len(self.objects)) / total
            yield
            if obj.type != "MESH" and self.mode != "ANIMATION":
                continue
            state = transform(obj, depsgraph)
            if not state:
                self.note(obj, "INVALID_TRANSFORM", "Singular or non-finite world transform", "ERROR")
                self.previous.pop(obj.name, None)
                continue
            if self.mode == "ANIMATION":
                if obj.name in self.previous:
                    changes = motion(self.previous[obj.name], state, self.cfg)
                    if changes:
                        self.note(obj, "JUMP", "Sample change exceeds threshold", **changes)
                self.previous[obj.name] = state
            if obj.type == "MESH":
                try:
                    mesh = surface.snapshot(obj, depsgraph)
                except ValueError:
                    self.note(obj, "INVALID_SURFACE", "Invalid surface data", "ERROR")
                    continue
                if mesh is None:
                    self.note(obj, "NO_SURFACE", "Mesh has no usable triangles")
                else:
                    surfaces.append(mesh)
        self.stats["surfaces_evaluated"] += len(surfaces)
        self.progress = (index + 0.4) / total
        gap = self.mode == "CLEARANCE"
        threshold = self.cfg["clearance" if gap else "tolerance"]
        estimated_pairs = max(1, len(surfaces) * (len(surfaces) - 1) // 2)
        count = 0
        if gap and estimated_pairs - len(self.excluded) > MAX_ROWS:
            raise ValueError("Too many clearance pairs. Select fewer parts")
        for row in surface.pairs(surfaces, threshold, self.excluded,
                                 clearance=gap, candidates=self.cfg["candidates"]):
            if row:
                if gap:
                    count += 1
                    self.progress = (index + 0.4 + 0.6 * count / estimated_pairs) / total
                    distance = row["distance"]
                    row["distance_mm"] = distance * self.cfg["meters_per_unit"] * 1000
                    below = distance < threshold
                    row["severity"] = "WARNING" if below else "INFO"
                    if below:
                        row["code"] = "LOW_CLEARANCE"
                    label = "Below threshold" if below else "Estimated gap"
                    row["message"] = f"{label} · {row['distance_mm']:.6g} mm"
                else:
                    row["severity"] = {"INTERSECTION": "ERROR", "CONTACT": "WARNING",
                                       "CANDIDATE": "INFO"}[row["code"]]
                self.add(row)
            yield

    def steps(self):
        scene = self.scene
        frame, subframe = scene.frame_current, scene.frame_subframe
        self.cfg.update(original_frame=frame, original_subframe=subframe)
        animated = self.mode == "ANIMATION"
        frames = (range(self.cfg["frame_start"], self.cfg["frame_end"] + 1, self.cfg["step"])
                  if animated else (frame,))
        started = datetime.now(timezone.utc).isoformat(timespec="seconds")
        start = time.perf_counter()
        try:
            if not self.objects:
                self.note(None, "EMPTY_SCOPE", "No objects in scope", "INFO")
            elif self.mode in {"INTERFERENCE", "CLEARANCE"} and self.stats["meshes"] < 2:
                self.note(None, "FEW_MESHES", "Choose at least two mesh objects", "INFO")
            if self.objects:
                for i, current in enumerate(frames):
                    self.frame = current
                    if animated:
                        scene.frame_set(current)
                    graph = self.context.evaluated_depsgraph_get()
                    self.stats["samples"] += 1
                    if self.mode in {"GEOMETRY", "ASSEMBLY"}:
                        yield from self.inspect(graph)
                    else:
                        yield from self.sample(graph, i, len(frames))
                    self.progress = (i + 1) / len(frames)
                    yield
        finally:
            # No edit-mode changes, selection writes or active-object changes during analysis.
            if animated and (scene.frame_current != frame or scene.frame_subframe != subframe):
                scene.frame_set(frame, subframe=subframe)
        if self.mode == "CLEARANCE":
            self.rows.sort(key=lambda row: row.get("distance", math.inf))
        levels = Counter(row["severity"] for row in self.rows)
        affected = sorted({r["frame"] for r in self.rows if r["severity"] != "INFO"})
        self.stats.update(errors=levels["ERROR"], warnings=levels["WARNING"], info=levels["INFO"],
                          by_code=dict(self.groups), affected_frames=affected,
                          first_problem=next(iter(affected), None))
        if self.mode == "ASSEMBLY":
            self.stats["collections"] = dict(sorted(self.component_groups.items()))
        self.report = dict(
            timestamp_utc=started, blender=bpy.app.version_string, extension=VERSION,
            mode=self.mode, elapsed_seconds=round(time.perf_counter() - start, 6),
            settings=self.cfg, statistics=self.stats, results=self.rows,
        )
        self.progress = 1.0
