"""The holes on the Plot as a list: number, coordinates, done.

The row for the Plot's selected point is highlighted and kept in view. Tapping a
row selects that point. The table holds no state of its own; Scene does.
"""
from kivy.logger import Logger
from kivy.properties import BooleanProperty, NumericProperty, ObjectProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout

from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)

ROW_HEIGHT = 40


def scroll_to_show(index: int, count: int, row: float, view: float, scroll_y: float) -> float:
    """scroll_y (1 is the top) that moves the list as little as puts row `index` in view."""
    hidden = count * row - view
    if hidden <= 0:
        return 1.0
    top = (1.0 - min(max(scroll_y, 0.0), 1.0)) * hidden   # px scrolled past
    top = min(max(top, (index + 1) * row - view), index * row)
    return 1.0 - min(max(top, 0.0), hidden) / hidden


class HoleRow(ButtonBehavior, BoxLayout):
    table = ObjectProperty(None, allownone=True)
    index = NumericProperty(0)
    selected = BooleanProperty(False)
    done = BooleanProperty(False)

    def on_release(self):
        if self.table is not None:
            self.table.select(self.index)


class HoleTable(BoxLayout):
    float_view = ObjectProperty(None)
    sized = BooleanProperty(False)  # show the diameter column

    def __init__(self, **kwargs):
        from dro.app import MainApp
        self.app: MainApp = MainApp.get_running_app()
        super().__init__(**kwargs)

    def on_float_view(self, instance, view):
        scene = view.scene_canvas
        scene.bind(points=self.refresh, completed=self.refresh, selected_point=self.refresh)
        view.bind(plane_h_label=self.refresh, plane_v_label=self.refresh,
                  point_diameters=self.refresh)
        self.app.formats.bind(factor=self.refresh)
        self.ids.list.bind(height=self.follow)
        self.refresh()

    def refresh(self, *args):
        view = self.float_view
        scene = view.scene_canvas
        factor = float(self.app.formats.factor)
        places = 3 if self.app.formats.current_format == "MM" else 4
        self.ids.h_name.text = view.plane_h_label
        self.ids.v_name.text = view.plane_v_label
        sizes = view.point_diameters
        sizes = [f"{d * factor:.{places}f}" for d in sizes] if len(sizes) == len(scene.points) else []
        self.sized = bool(sizes)
        self.ids.list.data = [
            {"table": self, "index": i, "selected": i == scene.selected_point,
             "done": i in scene.completed,
             "h_text": f"{x * factor:.{places}f}", "v_text": f"{y * factor:.{places}f}",
             "size_text": sizes[i] if sizes else ""}
            for i, (x, y) in enumerate(scene.points)]
        self.follow()

    def follow(self, *args):
        scene = self.float_view.scene_canvas
        rows = self.ids.list
        rows.scroll_y = scroll_to_show(int(scene.selected_point), len(scene.points),
                                       ROW_HEIGHT, rows.height, rows.scroll_y)

    def select(self, index: int):
        self.float_view.scene_canvas.selected_point = index
