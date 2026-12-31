# SPDX-License-Identifier: GPL-3.0-or-later
"""Small CPU fixtures. Run via scripts/check.py after isolated installation."""

import json
from pathlib import Path
import statistics
import sys
import time

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate import build

addon = addon_utils.enable("bl_ext.user_default.tgk_mechanical_tools", default_set=True)
assert addon
context = bpy.context
context.window_manager.tgk.scope = "LAYER"


def measure(mode, expected):
    elapsed = []
    for _ in range(3):
        start = time.perf_counter()
        assert bpy.ops.tgk.scan(mode=mode) == {"FINISHED"}
        elapsed.append(round(1000 * (time.perf_counter() - start), 3))
        report = addon.operators.last[0]
        assert len(report["results"]) == expected, report["statistics"]
    print("BENCH", json.dumps(dict(mode=mode, parts=len(context.scene.objects),
                                   samples=report["statistics"]["samples"],
                                   results=expected, runs_ms=elapsed,
                                   median_ms=statistics.median(elapsed))))


for count in (10, 50, 150):
    scene = bpy.data.scenes.new("Fixture")
    context.window.scene = scene
    for i in range(count):
        part = bpy.data.objects.new("Block", bpy.data.meshes["Cube"])
        part.location.x = i * 3
        scene.collection.objects.link(part)
    context.view_layer.update()
    measure("INTERFERENCE", 0)
    measure("GEOMETRY", 0)
    if count <= 50:
        measure("CLEARANCE", count * (count - 1) // 2)

build("collision")
context.window_manager.tgk.frame_end = 21
measure("ANIMATION", 5)
