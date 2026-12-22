from kivy.factory import Factory
from kivy.logger import Logger
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup

from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)


class PlotLoadPopup(Popup):
    """One place to choose where the holes come from."""
    float_view = ObjectProperty()
    PATTERNS = {"circle": "CirclePopup", "rect": "RectPopup", "line": "LinePopup"}

    def pattern(self, name: str):
        self.dismiss()
        self.float_view.active_pattern = name
        ref = getattr(self.float_view, f"{name}_pattern")
        getattr(Factory, self.PATTERNS[name])(ref=ref).show()

    def dxf(self):
        self.dismiss()
        self.float_view.dxf_source.open()


class PlotToolbar(BoxLayout):
    popup_instance = ObjectProperty(None)
    float_view = ObjectProperty()
    plane_label = StringProperty("?-?")

    def on_float_view(self, instance, value):
        if value is not None:
            value.bind(plane_label=self._sync_plane_label)
            self.plane_label = value.plane_label

    def _sync_plane_label(self, instance, value):
        self.plane_label = value

    def load_menu(self):
        PlotLoadPopup(float_view=self.float_view).open()

    def cycle_plane(self):
        if self.float_view is not None:
            self.float_view.cycle_plane()

    def step_point(self, delta):
        scene = self.float_view.scene_canvas
        if scene.points:
            scene.selected_point = (scene.selected_point + delta) % len(scene.points)
