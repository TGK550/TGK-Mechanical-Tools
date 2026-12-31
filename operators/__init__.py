# SPDX-License-Identifier: GPL-3.0-or-later
"""One cooperative session at a time. Publish only complete reports."""

from pathlib import Path
from time import perf_counter

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from ..core.analysis import Analysis, MODES
from ..properties import prefs
from ..utils.report import save


running = None
last = None


def _redraw(wm):
    for window in wm.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


class Session:
    def __init__(self, context, mode):
        self.wm = context.window_manager
        self.job = Analysis(context, mode)
        self.iterator = self.job.steps()
        self.timer = None
        self.stop = False
        options = prefs(context)
        self.budget = (options.budget if options else 18) / 1000

    def advance(self, background=False):
        deadline = perf_counter() + self.budget
        for _ in self.iterator:
            if not background and perf_counter() >= deadline:
                return False
        return True

    def close(self):
        global running
        try:
            self.iterator.close()
        finally:
            running = None
            if self.timer is not None:
                self.wm.event_timer_remove(self.timer)
                self.timer = None
                self.wm.progress_end()
            _redraw(self.wm)

    def commit(self):
        global last
        state = self.wm.tgk
        state.results.clear()
        state.active = 0
        for i, row in enumerate(self.job.rows):
            item = state.results.add()
            item.index = i
            item.severity = row["severity"]
            label = " + ".join(row["objects"]) or row["message"]
            prefix = f'{row["frame"]}  ' if self.job.mode == "ANIMATION" else ""
            title = row["code"].replace("_", " ").title()
            if "distance_mm" in row:
                title = f"{row['distance_mm']:.5g} mm"
            item.name = prefix + title + " · " + label
        last = (self.job.report, self.job.ids, self.job.scene.session_uid)
        state.status = "Complete"


def stop_running():
    if running:
        running.close()


@persistent
def _reset(_):
    global last
    stop_running()
    last = None


def _fail(operator, context, error):
    stop_running()
    message = str(error) if isinstance(error, ValueError) else (
        f"Inspection stopped ({type(error).__name__}). Check the scene and scope."
    )
    context.window_manager.tgk.status = message
    operator.report({"ERROR"}, message)
    return {"CANCELLED"}


class TGK_OT_scan(bpy.types.Operator):
    """Inspect the chosen scope. Press Esc to stop and restore the original frame"""

    bl_idname = "tgk.scan"
    bl_label = "Run inspection"

    mode: EnumProperty(items=[(mode, mode.title(), "") for mode in MODES])

    @classmethod
    def poll(cls, context):
        if running or context.mode != "OBJECT":
            cls.poll_message_set("Switch to Object Mode and finish any running scan")
            return False
        if context.screen and context.screen.is_animation_playing:
            cls.poll_message_set("Stop playback before inspecting")
            return False
        return True

    def execute(self, context):
        global running
        try:
            running = Session(context, self.mode)
            running.advance(background=True)
            running.commit()
            running.close()
            return {"FINISHED"}
        except Exception as error:
            return _fail(self, context, error)

    def invoke(self, context, event):
        global running
        if bpy.app.background:
            return self.execute(context)
        try:
            running = Session(context, self.mode)
            wm = context.window_manager
            running.timer = wm.event_timer_add(0.035, window=context.window)
            wm.progress_begin(0, 100)
            wm.tgk.status = "Working"
            wm.modal_handler_add(self)
            return {"RUNNING_MODAL"}
        except Exception as error:
            return _fail(self, context, error)

    def modal(self, context, event):
        if not running:
            return {"CANCELLED"}
        if (running.stop or event.type == "ESC" or context.scene != running.job.scene
                or context.view_layer != running.job.layer or context.mode != "OBJECT"):
            self.cancel(context)
            return {"CANCELLED"}
        if event.type != "TIMER":
            # Allow sidebar controls (including Stop), but keep viewport editing out of the job.
            if event.type in {"LEFTMOUSE", "MOUSEMOVE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"}:
                area = context.area
                if area and any(r.type == "UI" and r.x <= event.mouse_x < r.x + r.width
                                and r.y <= event.mouse_y < r.y + r.height for r in area.regions):
                    return {"PASS_THROUGH"}
            return {"RUNNING_MODAL"}
        try:
            if running.advance():
                running.commit()
                running.close()
                return {"FINISHED"}
            running.wm.progress_update(100 * running.job.progress)
            _redraw(running.wm)
            # Event has no timer identifier in 5.3. Let other timer clients run too.
            return {"PASS_THROUGH"}
        except Exception as error:
            return _fail(self, context, error)

    def cancel(self, context):
        stop_running()
        context.window_manager.tgk.status = "Canceled"


class TGK_OT_stop(bpy.types.Operator):
    """Cancel at the next cooperative checkpoint"""

    bl_idname = "tgk.stop"
    bl_label = "Cancel scan"

    def execute(self, context):
        if running:
            running.stop = True
        return {"FINISHED"}


class TGK_OT_pair(bpy.types.Operator):
    """Add the two selected objects to exclusions, or remove one exclusion"""

    bl_idname = "tgk.pair"
    bl_label = "Exclude selected pair"

    remove: IntProperty(default=-1)

    def execute(self, context):
        pairs = context.window_manager.tgk.exclusions
        if self.remove >= 0:
            if self.remove >= len(pairs):
                return {"CANCELLED"}
            pairs.remove(self.remove)
        else:
            if len(context.selected_objects) != 2:
                self.report({"WARNING"}, "Select exactly two objects")
                return {"CANCELLED"}
            a, b = context.selected_objects
            if any({p.left, p.right} == {a, b} for p in pairs):
                self.report({"WARNING"}, "Pair already excluded")
                return {"CANCELLED"}
            pair = pairs.add()
            pair.left, pair.right = a, b
        return {"FINISHED"}


class TGK_OT_locate(bpy.types.Operator):
    """Select available parts of the highlighted result and visit its animation sample"""

    bl_idname = "tgk.locate"
    bl_label = "Go to result"

    @classmethod
    def poll(cls, context):
        return bool(last and not running and context.mode == "OBJECT")

    def execute(self, context):
        report, ids, scene_id = last
        index = context.window_manager.tgk.active
        if context.scene.session_uid != scene_id or not 0 <= index < len(report["results"]):
            self.report({"WARNING"}, "Return to the inspected scene or run a new scan")
            return {"CANCELLED"}
        row = report["results"][index]
        layer = context.view_layer
        original = (context.scene.frame_current, context.scene.frame_subframe)
        if report["mode"] == "ANIMATION":
            context.scene.frame_set(row["frame"])
        objects = []
        for name in row["objects"]:
            obj = layer.objects.get(name)
            if obj and obj.session_uid == ids.get(name) and obj.visible_get() and not obj.hide_select:
                objects.append(obj)
        previous = list(context.selected_objects)
        for obj in objects:
            obj.select_set(True)
        objects = [obj for obj in objects if obj.select_get()]
        if not objects:
            if report["mode"] == "ANIMATION":
                context.scene.frame_set(original[0], subframe=original[1])
            self.report({"WARNING"}, "Result objects unavailable, hidden or renamed")
            return {"CANCELLED"}
        for obj in previous:
            if obj not in objects:
                obj.select_set(False)
        layer.objects.active = objects[0]
        if len(objects) != len(row["objects"]):
            self.report({"WARNING"}, "Only available objects were selected")
        return {"FINISHED"}


class TGK_OT_export(bpy.types.Operator):
    """Save the last completed scan to a local file"""

    bl_idname = "tgk.export"
    bl_label = "Export report"

    filepath: StringProperty(subtype="FILE_PATH")
    check_existing: BoolProperty(default=True, options={"HIDDEN"})
    filter_glob: StringProperty(options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return last is not None and running is None

    def invoke(self, context, event):
        ext = context.window_manager.tgk.format.lower()
        self.filter_glob = "*." + ext
        self.filepath = "tgk-" + last[0]["mode"].lower() + "." + ext
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            path = Path(bpy.path.abspath(self.filepath))
            if not path.is_absolute():
                raise ValueError("Choose a destination folder")
            save(last[0], path, context.window_manager.tgk.format)
        except (ValueError, OSError) as error:
            message = str(error) if isinstance(error, ValueError) else "Cannot write report. Check the folder and permissions."
            self.report({"ERROR"}, message)
            return {"CANCELLED"}
        self.report({"INFO"}, "Report saved")
        return {"FINISHED"}


_CLASSES = (TGK_OT_scan, TGK_OT_stop, TGK_OT_pair, TGK_OT_locate, TGK_OT_export)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.app.handlers.load_pre.append(_reset)


def unregister():
    _reset(None)
    bpy.app.handlers.load_pre.remove(_reset)
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
