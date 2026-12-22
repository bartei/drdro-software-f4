from kivy.logger import Logger
from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout
import math

from kivy.properties import BooleanProperty, ListProperty, NumericProperty, ObjectProperty, StringProperty

from dro.components.plot import position_mm
from dro.dispatchers.circle_pattern import CirclePatternDispatcher
from dro.dispatchers.line_pattern import LinePatternDispatcher
from dro.dispatchers.rect_pattern import RectPatternDispatcher
from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)


class FloatView(FloatLayout):
    scene_canvas = ObjectProperty(None)
    mouse_position = ListProperty([0, 0])
    circle_pattern = ObjectProperty(CirclePatternDispatcher(id_override="0"))
    rect_pattern = ObjectProperty(RectPatternDispatcher(id_override="0"))
    line_pattern = ObjectProperty(LinePatternDispatcher(id_override="0"))
    active_pattern = StringProperty("circle")
    active_points = ListProperty([])
    point_diameters = ListProperty([])  # mm per point, when the points mix sizes
    dxf_source = ObjectProperty(None, allownone=True)  # DxfBar, for the "dxf" pattern
    zoom = NumericProperty(1.0)
    # Buttons and hole table. Fixed, so the drawing does not move between tabs.
    column_width = NumericProperty(300)
    tool_x = NumericProperty(0)
    tool_y = NumericProperty(0)
    tool_z = NumericProperty(0)
    plane_label = StringProperty("?-?")
    plane_h_index = NumericProperty(0)
    plane_v_index = NumericProperty(1)
    plane_h_label = StringProperty("X")
    plane_v_label = StringProperty("Y")
    at_position = BooleanProperty(False)

    def __init__(self, **kwargs):
        from dro.app import MainApp
        self.app: MainApp = MainApp.get_running_app()
        self.plane_pairs: list[tuple[int, int]] = []
        self._plane_index = 0
        self._pinch_touches = {}
        self._pinch_distance = 0
        super().__init__(**kwargs)
        Window.bind(on_motion=self.on_motion)
        self.circle_pattern.recalculate()
        self.rect_pattern.recalculate()
        self.line_pattern.recalculate()
        self.bind(active_pattern=self.update_active_points)
        self.circle_pattern.bind(points=self.update_active_points)
        self.rect_pattern.bind(points=self.update_active_points)
        self.line_pattern.bind(points=self.update_active_points)
        self.update_active_points()
        self.build_plane_pairs()
        self.app.board.bind(update_tick=self.update_tick)

    def update_tick(self, *arg, **kv):
        if self.app.manager.current != "plot":
            return
        axes = self.app.axes
        h = int(self.plane_h_index)
        v = int(self.plane_v_index)
        if (h == v or not (0 <= h < len(axes) and 0 <= v < len(axes))
                or axes[h].spindleMode or axes[v].spindleMode):
            self.at_position = False
            return
        self.tool_x = position_mm(axes[h])
        self.tool_y = position_mm(axes[v])
        self.tool_z = position_mm(axes[2]) if len(axes) > 2 and not axes[2].spindleMode else 0.0

        if self.app.board.connected and self.active_points and self.scene_canvas:
            idx = self.scene_canvas.selected_point
            if 0 <= idx < len(self.active_points):
                pt = self.active_points[idx]
                dist = math.hypot(self.tool_x - pt[0], self.tool_y - pt[1])
                self.at_position = dist <= self.app.formats.position_tolerance
            else:
                self.at_position = False
        else:
            self.at_position = False

    def clear_done(self):
        """Toolbar "Clear Done": forget all marks and go back to the first point."""
        self.scene_canvas.new_part()
        if self.dxf_source is not None:
            self.dxf_source.new_part()      # the other sizes too

    def build_plane_pairs(self):
        from itertools import combinations
        non_spindle = [
            i for i, a in enumerate(self.app.axes)
            if not a.spindleMode
        ]
        self.plane_pairs = list(combinations(non_spindle, 2))
        if not self.plane_pairs:
            self.plane_pairs = [(0, 1)]
        self._plane_index = 0
        self._apply_plane()

    def cycle_plane(self, *args):
        log.info(f"cycle_plane called, pairs={self.plane_pairs}, index={self._plane_index}")
        if not self.plane_pairs:
            return
        self._plane_index = (self._plane_index + 1) % len(self.plane_pairs)
        self._apply_plane()
        log.info(f"plane now: {self.plane_label} (index={self._plane_index})")

    def _apply_plane(self):
        if not self.plane_pairs:
            return
        self._plane_index = min(self._plane_index, len(self.plane_pairs) - 1)
        h, v = self.plane_pairs[self._plane_index]
        axes = self.app.axes
        # Clamp to valid range in case axes were removed
        h = min(h, len(axes) - 1) if axes else 0
        v = min(v, len(axes) - 1) if axes else 0
        if (h, v) != (self.plane_h_index, self.plane_v_index):
            self.scene_canvas.completed = {}
        self.plane_h_index = h
        self.plane_v_index = v
        self.plane_h_label = axes[h].axis_name if h < len(axes) else "?"
        self.plane_v_label = axes[v].axis_name if v < len(axes) else "?"
        self.plane_label = f"{self.plane_h_label}-{self.plane_v_label}"

    def update_active_points(self, *args):
        if self.active_pattern == "dxf":
            self.dxf_source.show()  # keeps each size's marks
            return
        self.point_diameters = []
        if self.scene_canvas is not None:
            self.scene_canvas.selected_point = 0
            self.scene_canvas.completed = {}
        if self.active_pattern == "circle":
            self.active_points = self.circle_pattern.points
        elif self.active_pattern == "line":
            self.active_points = self.line_pattern.points
        else:
            self.active_points = self.rect_pattern.points

    def _on_table(self, x, y):
        table = self.ids.get("hole_table")
        return table is not None and not table.disabled and table.collide_point(x, y)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos) or self._on_table(*touch.pos):
            # A finger on the table scrolls or picks a row; it is not a pinch.
            return super().on_touch_down(touch)

        self._pinch_touches[touch.uid] = touch
        if len(self._pinch_touches) == 2:
            # Two fingers down — record initial distance and grab both
            points = list(self._pinch_touches.values())
            self._pinch_distance = math.hypot(
                points[0].x - points[1].x,
                points[0].y - points[1].y,
            )
            for t in points:
                t.grab(self)
            return True

        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self and len(self._pinch_touches) == 2:
            points = list(self._pinch_touches.values())
            new_distance = math.hypot(
                points[0].x - points[1].x,
                points[0].y - points[1].y,
            )
            if self._pinch_distance > 0:
                scale = new_distance / self._pinch_distance
                self.zoom *= scale
                self._pinch_distance = new_distance
            return True

        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        self._pinch_touches.pop(touch.uid, None)
        if touch.grab_current is self:
            touch.ungrab(self)
            return True
        return super().on_touch_up(touch)

    def on_motion(self, window, etype, event):
        # will receive all motion events.
        if (self.collide_point(window.mouse_pos[0], window.mouse_pos[1])
                and not self._on_table(window.mouse_pos[0], window.mouse_pos[1])):
            if event.device == 'mouse' and event.button in ('scrollup', 'scrolldown'):
                if event.button == 'scrollup':
                    self.zoom = self.zoom / 1.1
                if event.button == 'scrolldown':
                    self.zoom = self.zoom * 1.1
