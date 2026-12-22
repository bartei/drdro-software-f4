import math

from kivy.logger import Logger
from kivy.properties import (
    NumericProperty,
    ListProperty,
)

from dro.dispatchers.saving_dispatcher import SavingDispatcher, read_settings

log = Logger.getChild(__name__)


class CirclePatternDispatcher(SavingDispatcher):
    origin_x = NumericProperty(0)
    origin_y = NumericProperty(0)
    holes_count = NumericProperty(6)
    diameter = NumericProperty(120.0)
    start_angle = NumericProperty(0)
    end_angle = NumericProperty(360)
    points = ListProperty([])

    def __init__(self, **kv):
        super().__init__(**kv)
        # Legacy arcs stored the number of gaps between holes. Changing the
        # count also saves the new convention, so reopening preserves the arc.
        saved = read_settings(self.filename)
        if (saved and "holes_count" in saved and "count_unit" not in saved
                and abs(self.end_angle - self.start_angle) != 360
                and self._valid_count()):
            self.holes_count += 1

        self.bind(
            origin_x=self.recalculate,
            origin_y=self.recalculate,
            holes_count=self.recalculate,
            diameter=self.recalculate,
            start_angle=self.recalculate,
            end_angle=self.recalculate,
        )

    def _get_extra_save_data(self):
        return {"count_unit": "holes"}

    def _valid_count(self):
        count = self.holes_count
        return math.isfinite(count) and count > 0 and int(count) == count

    def recalculate(self, *kv):
        if not self._valid_count():
            self.points = []
            return
        count = int(self.holes_count)
        sweep = self.end_angle - self.start_angle
        # Include both arc endpoints, but don't repeat the first hole on a
        # full circle. A single hole always sits at the start angle.
        intervals = count if abs(sweep) == 360 else max(1, count - 1)
        radius = self.diameter / 2
        points = []
        for i in range(count):
            angle = math.radians(self.start_angle + sweep * i / intervals)
            points.append((self.origin_x + radius * math.cos(angle),
                           self.origin_y + radius * math.sin(angle)))
        self.points = points
