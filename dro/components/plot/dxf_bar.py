"""All and per-size tabs for an imported DXF, under the Plot's hole table.

The bar owns the DxfJob and feeds the current tab to FloatView as the "dxf"
pattern, so Plot selection, distance to go, marks and Clear Done work unchanged.
Scene holds the marks on screen; the bar copies them back into the tab.
"""
from kivy.factory import Factory
from kivy.logger import Logger
from kivy.properties import BooleanProperty, ObjectProperty
from kivy.uix.boxlayout import BoxLayout

from dro.components.plot.dxf_order_popup import DxfOrderPopup
from dro.components.plot.dxf_popup import DxfImportPopup
from dro.utils import dxf_job
from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)

SHOWN_TAB = (0.3, 0.8, 0.77, 1)


class DxfBar(BoxLayout):
    float_view = ObjectProperty(None)
    shown = BooleanProperty(False)

    def __init__(self, **kwargs):
        from dro.app import MainApp
        self.app: MainApp = MainApp.get_running_app()
        self.job: dxf_job.DxfJob | None = None
        self.folder = ""
        self._loading = False
        super().__init__(**kwargs)

    def on_float_view(self, instance, view):
        view.dxf_source = self
        view.bind(active_pattern=self._pattern_changed,
                  plane_h_index=self._plane_changed, plane_v_index=self._plane_changed)
        scene = view.scene_canvas
        scene.bind(completed=self._keep, selected_point=self._keep)
        self.app.formats.bind(factor=lambda *_: self._label_tabs())  # set after current_format

    # ---- entry points

    def open(self):
        """Toolbar button: return to the import, or choose one."""
        if self.job is not None and self.float_view.active_pattern != "dxf":
            self.float_view.active_pattern = "dxf"
        else:
            self.open_file()

    def open_file(self):
        popup = DxfImportPopup(folder=self.folder, accepted=self.accept,
                               marks_at_risk=self.job.marks if self.job else 0)
        popup.bind(folder=lambda _, folder: setattr(self, "folder", folder))
        popup.open()

    def accept(self, job: dxf_job.DxfJob):
        self.job = job
        if self.float_view.active_pattern == "dxf":
            self.show()
            self.float_view.request_fit()
        else:
            self.float_view.active_pattern = "dxf"  # FloatView calls show() and fits
        self._build_tabs()

    def set_order(self):
        tab = self.job.tab

        def apply(order):
            tab.reorder(order)
            self.show()

        groups = None
        if tab.diameter is None:        # "All": finish one tool before the next
            sizes = [t for t in self.job.tabs if t.diameter is not None]
            groups = [next(n for n, t in enumerate(sizes) if hole in t.holes) for hole in tab.holes]
        DxfOrderPopup(tab.points, groups=groups, accepted=apply).open()

    # ---- Scene <-> job

    def show(self):
        """Put the current tab on the Plot. FloatView calls this for "dxf"."""
        if self.job is None:
            return
        tab = self.job.tab
        view, scene = self.float_view, self.float_view.scene_canvas
        self._loading = True
        try:
            # Zero first: the old index may be past the end of the new list.
            scene.selected_point = 0
            scene.completed = {}
            view.active_points = tab.points
            # The table names each hole's size where one tab mixes them.
            view.point_diameters = [h.diameter for h in tab.holes] if tab.diameter is None else []
            scene.completed = dict.fromkeys(tab.completed, True)
            scene.selected_point = tab.selected
        finally:
            self._loading = False
        self.shown = True
        self._label_tabs()

    def show_tab(self, index: int):
        self.job.current = index
        self.show()

    def new_part(self):
        if self.job is None or self.float_view.active_pattern != "dxf":
            return
        self.job.new_part()
        self.show()

    def _keep(self, scene, value):
        if self._loading or self.job is None or self.float_view.active_pattern != "dxf":
            return
        self.job.tab.completed = set(scene.completed)
        self.job.tab.selected = int(scene.selected_point)
        self._label_tabs()

    def _pattern_changed(self, view, pattern):
        self.shown = pattern == "dxf" and self.job is not None
        if self.shown:
            self._build_tabs()

    def _plane_changed(self, *args):
        # Marks say what was done in one plane; they mean nothing in another.
        if self.job is not None:
            self.job.clear_marks()
            self._label_tabs()

    # ---- tabs

    def _build_tabs(self):
        box = self.ids.tab_box
        box.clear_widgets()
        for i in range(len(self.job.tabs)):
            tab = Factory.DxfSizeTab()
            tab.bind(on_release=lambda w, index=i: self.show_tab(index))
            box.add_widget(tab)
        self._label_tabs()

    def _label_tabs(self):
        if self.job is None or len(self.ids.tab_box.children) != len(self.job.tabs):
            return
        formats = self.app.formats
        unit = "mm" if formats.current_format == "MM" else "in"
        # Kivy lists children newest first.
        for i, (button, tab) in enumerate(zip(reversed(self.ids.tab_box.children), self.job.tabs)):
            if tab.diameter is None:
                name = "All"
            else:
                name = f"Ø{dxf_job.length_text(tab.diameter, formats.factor, formats.current_format)} {unit}"
            button.text = f"{name}\n{len(tab.completed)} of {len(tab.holes)} done"
            button.background_color = SHOWN_TAB if i == self.job.current else (1, 1, 1, 1)
