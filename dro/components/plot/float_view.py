from kivy.logger import Logger
from kivy.core.window import Window
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.modalview import ModalView
import math

from kivy.clock import Clock

from kivy.properties import BoundedNumericProperty, BooleanProperty, ListProperty, NumericProperty, ObjectProperty, StringProperty

from dro.components.plot import position_mm
from dro.dispatchers.circle_pattern import CirclePatternDispatcher
from dro.dispatchers.line_pattern import LinePatternDispatcher
from dro.dispatchers.rect_pattern import RectPatternDispatcher
from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)


# Zoom only ever changes by multiplication, so a 0 would never recover.
# Kivy keeps these bounds as C floats, so both must be exact in binary.
ZOOM_MIN, ZOOM_MAX = 0.125, 50.0


def zoom_property():
    """1.0 is 100%; out-of-range values are pulled back to the nearest limit."""
    return BoundedNumericProperty(
        1.0, min=ZOOM_MIN, max=ZOOM_MAX,
        errorhandler=lambda value: min(max(value, ZOOM_MIN), ZOOM_MAX))


FIT_MARGIN = 0.85  # the farthest hole sits this far out from the centre


def fit_zoom(points, width: float, height: float) -> float:
    """Zoom (px per mm) showing every point in a `width` by `height` area that has
    the origin at its centre. There is no panning, so the origin stays put."""
    reach_x = max((abs(x) for x, _ in points), default=0.0)
    reach_y = max((abs(y) for _, y in points), default=0.0)
    limits = [half / reach for half, reach in ((width / 2, reach_x), (height / 2, reach_y))
              if reach > 1e-9]
    if not limits:
        return 1.0
    return min(max(min(limits) * FIT_MARGIN, ZOOM_MIN), ZOOM_MAX)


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
    zoom = zoom_property()
    # Buttons and hole table. Fixed, so the drawing does not move between tabs.
    column_width = NumericProperty(230)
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
        self._fit_wanted = False
        # A frame later, so the layout has its final size.
        self._fit_later = Clock.create_trigger(self._fit)
        super().__init__(**kwargs)
        self.bind(size=lambda *_: self._fit_wanted and self._fit_later())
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
        """"Clear Done": forget all marks and go back to the first point."""
        self.scene_canvas.new_part()
        if self.dxf_source is not None:
            self.dxf_source.new_part()      # the other sizes too

    def build_plane_pairs(self):
        """(Re)list the planes, staying on the current one if it is still valid.

        Spindle mode can change after Plot is built, so this runs again on entry
        and on every plane change."""
        from itertools import combinations
        non_spindle = [
            i for i, a in enumerate(self.app.axes)
            if not a.spindleMode
        ]
        self.plane_pairs = list(combinations(non_spindle, 2))
        if not self.plane_pairs:
            self.plane_pairs = [(0, 1)]
        current = (self.plane_h_index, self.plane_v_index)
        self._plane_index = (self.plane_pairs.index(current)
                             if current in self.plane_pairs else 0)
        self._apply_plane()

    def cycle_plane(self, *args):
        log.info(f"cycle_plane called, pairs={self.plane_pairs}, index={self._plane_index}")
        before = (self.plane_h_index, self.plane_v_index)
        self.build_plane_pairs()
        # If the current plane just became invalid, its replacement is the step.
        if before in self.plane_pairs:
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
            self.request_fit()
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
        self.request_fit()

    def request_fit(self):
        """New holes: choose a zoom that shows them, once the layout has settled."""
        self._fit_wanted = True
        self._fit_later()

    def _fit(self, *args):
        coords = self.ids.get("coords")
        if coords is None:
            return
        width = self.width - (coords.width + 10) - (self.column_width + 10)
        if width < 100:
            return                  # not on screen yet; the size binding retries
        self._fit_wanted = False
        points = self.active_points
        if self.active_pattern == "dxf" and self.dxf_source.job is not None:
            points = self.dxf_source.job.tabs[0].points   # every size, not one tab
        self.zoom = fit_zoom(points, width, self.height)

    def _on_table(self, x, y):
        """Over the hole table or the size tabs, which scroll for themselves."""
        widgets = (self.ids.get(name) for name in ("hole_table", "dxf_bar", "order", "clear_done"))
        return any(w is not None and not w.disabled and w.collide_point(x, y) for w in widgets)

    def on_touch_down(self, touch):
        if (not self.collide_point(*touch.pos) or self._on_table(*touch.pos)
                or getattr(touch, "is_mouse_scrolling", False)):
            # A finger on the table scrolls or picks a row, and a wheel notch arrives
            # as a touch too. Neither is a pinch finger.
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
            if self._pinch_distance > 0 and new_distance > 0:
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

    def zoom_step(self, direction: int):
        """Zoom in (+1) or out (-1) by one configured step."""
        percent = min(max(float(self.app.formats.plot_zoom_step), 1.0), 200.0)
        self.zoom *= (1.0 + percent / 100.0) ** direction

    def on_motion(self, window, etype, event):
        # Window-wide events: act only for the plot the operator is looking at, not
        # for a list scrolled in a popup above it, the hole table, or another screen.
        # A wheel notch sends "begin" and "end"; count it once.
        if etype != "begin" or self.app.manager.current != "plot":
            return
        if any(isinstance(child, ModalView) for child in Window.children):
            return
        if (self.collide_point(window.mouse_pos[0], window.mouse_pos[1])
                and not self._on_table(window.mouse_pos[0], window.mouse_pos[1])):
            if event.device == 'mouse' and event.button in ('scrollup', 'scrolldown'):
                if event.button == 'scrollup':
                    self.zoom_step(-1)
                if event.button == 'scrolldown':
                    self.zoom_step(1)
