"""A fit-to-window picture of holes, for review and ordering before the Plot."""
import math

from kivy.core.text import Label as CoreLabel
from kivy.graphics import Color, Line, Rectangle
from kivy.properties import ListProperty
from kivy.uix.widget import Widget

from dro.components.plot.scene import AXIS_COLOR, BG_COLOR, SELECTED_COLOR, UNSELECTED_COLOR

MARGIN = 24        # px around the drawing
PICK_RADIUS = 30   # px; a fingertip


class HolePreview(Widget):
    """Draws `points` (mm, datum at 0,0). `labels[i]` is shown beside point i.

    Dispatches on_pick(index) for a tap near a hole.
    """
    points = ListProperty([])
    labels = ListProperty([])

    def __init__(self, **kwargs):
        self.register_event_type("on_pick")
        super().__init__(**kwargs)
        self.bind(pos=self._draw, size=self._draw, points=self._draw, labels=self._draw)

    def on_pick(self, index):
        pass

    def screen_points(self) -> list[tuple[float, float]]:
        """Window positions. The datum is always kept in view."""
        xs = [0.0, *(p[0] for p in self.points)]
        ys = [0.0, *(p[1] for p in self.points)]
        span_x, span_y = max(xs) - min(xs), max(ys) - min(ys)
        room_x, room_y = max(self.width - 2 * MARGIN, 1), max(self.height - 2 * MARGIN, 1)
        scales = [room / span for room, span in ((room_x, span_x), (room_y, span_y)) if span > 0]
        self._scale = min(scales, default=1.0)
        self._origin = (self.center_x - (max(xs) + min(xs)) / 2 * self._scale,
                        self.center_y - (max(ys) + min(ys)) / 2 * self._scale)
        ox, oy = self._origin
        return [(ox + x * self._scale, oy + y * self._scale) for x, y in self.points]

    def _draw(self, *args):
        placed = self.screen_points()
        ox, oy = self._origin
        self.canvas.clear()
        with self.canvas:
            Color(*BG_COLOR)
            Rectangle(pos=self.pos, size=self.size)
            Color(*AXIS_COLOR)
            Line(points=[ox - 15, oy, ox + 15, oy], width=1.5)
            Line(points=[ox, oy - 15, ox, oy + 15], width=1.5)
            for i, (px, py) in enumerate(placed):
                text = self.labels[i] if i < len(self.labels) else ""
                Color(*(SELECTED_COLOR if text else UNSELECTED_COLOR[:3] + (1,)))
                Line(circle=(px, py, 6), width=1.5)
                if text:
                    label = CoreLabel(text=text, font_size=16)
                    label.refresh()
                    Color(1, 1, 1, 1)
                    Rectangle(texture=label.texture, pos=(px + 7, py + 3), size=label.texture.size)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        near = [(math.dist(touch.pos, p), i) for i, p in enumerate(self.screen_points())]
        if near and min(near)[0] <= PICK_RADIUS:
            self.dispatch("on_pick", min(near)[1])
        return True
