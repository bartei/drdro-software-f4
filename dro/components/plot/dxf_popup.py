"""Review a DXF drawing before it replaces anything on the Plot.

The operator picks a file, then units, layers and datum, and sees the holes,
duplicates and skipped entities. Nothing changes until Import.
"""
import os
import unicodedata

from kivy.factory import Factory
from kivy.logger import Logger
from kivy.properties import BooleanProperty, NumericProperty, ObjectProperty, StringProperty
from kivy.uix.popup import Popup

from dro.components.plot.hole_preview import HolePreview  # noqa: F401  (used by the kv)
from dro.components.widgets.number_item import LengthItem  # noqa: F401
from dro.utils import dxf_job
from dro.utils.dxf_holes import JOIN_MM, DxfError, find_holes, read_dxf
from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)

# A wider "gap" is not a drafting error, and would join neighbouring outlines.
MAX_JOIN_MM = 2.0
load_kv(__file__)


def list_dxf(folder: str) -> list[tuple[str, bool]]:
    """(name, is_folder) for what the browser offers: folders, then DXF files,
    each ordered ignoring case. Hidden entries are left out."""
    with os.scandir(folder) as entries:
        found = [(e.name, e.is_dir()) for e in entries if not e.name.startswith(".")]

    def key(item):
        name = unicodedata.normalize("NFC", item[0])
        return not item[1], name.casefold(), name

    return sorted((i for i in found if i[1] or i[0].lower().endswith(".dxf")), key=key)


class DxfImportPopup(Popup):
    """`accepted(job)` is the only way out that changes anything."""
    accepted = ObjectProperty(None)
    folder = StringProperty("")
    marks_at_risk = NumericProperty(0)
    datum_x = NumericProperty(0.0)     # mm of drawing coordinates
    datum_y = NumericProperty(0.0)
    join_mm = NumericProperty(JOIN_MM)  # widest gap closed between drawn ends
    reviewing = BooleanProperty(False)
    can_import = BooleanProperty(False)
    heading = StringProperty("Choose a DXF file")
    report = StringProperty("")

    def __init__(self, **kwargs):
        self.drawing = None
        self.found = None
        self.units = None
        self.layers: set[str] = set()
        self.filename = ""
        super().__init__(**kwargs)
        if not os.path.isdir(self.folder):
            self.folder = os.path.expanduser("~")
        self.folder = os.path.abspath(self.folder)
        self.fill_files()

    def on_reviewing(self, instance, value):
        self.ids.pages.current = "review" if value else "files"

    # ---- browse

    def fill_files(self):
        """One finger-sized row per entry of `folder`, parent first."""
        box = self.ids.file_box
        box.clear_widgets()
        rows = []
        parent = os.path.dirname(self.folder)
        if parent != self.folder:
            rows.append(("Up one folder", parent, True))
        try:
            rows += [(name + os.sep if is_dir else name, os.path.join(self.folder, name), is_dir)
                     for name, is_dir in list_dxf(self.folder)]
        except OSError as e:
            log.warning(f"DXF import: {self.folder}: {e}")
            self.heading = f"Cannot read this folder: {e.strerror}"
        for text, path, is_dir in rows:
            row = Factory.DxfFileRow(text=text)
            row.folder = is_dir      # declared by the kv rule, so set after it applies
            row.bind(on_release=lambda _, p=path, d=is_dir: self.open_entry(p, d))
            box.add_widget(row)
        self.ids.file_scroll.scroll_y = 1

    def open_entry(self, path: str, is_dir: bool):
        if is_dir:
            self.folder = path
            self.heading = "Choose a DXF file"
            self.fill_files()
        else:
            self.load(path)

    # ---- file

    def load(self, path: str):
        try:
            drawing = read_dxf(path)
        except (DxfError, OSError) as e:
            log.warning(f"DXF import: {path}: {e}")
            self.heading = f"{os.path.basename(path)}: {e}"
            return
        self.drawing = drawing
        self.folder = os.path.dirname(os.path.abspath(path))
        self.filename = os.path.basename(path)
        self.units = drawing.units
        self.layers = set(drawing.layers)
        self.datum_x = self.datum_y = 0.0
        self.join_mm = JOIN_MM
        self.reviewing = True
        self._fill_choices()
        self.refresh()

    def choose_another(self):
        self.reviewing = self.can_import = False
        self.drawing = self.found = None
        self.heading = "Choose a DXF file"
        self.fill_files()

    def _fill_choices(self):
        for name, button in self._unit_buttons():
            button.state = "down" if name == self.units else "normal"
        box = self.ids.layer_box
        box.clear_widgets()
        for layer in self.drawing.layers:
            toggle = Factory.DxfLayerToggle(text=layer, state="down")
            toggle.bind(state=lambda w, state, name=layer: self.set_layer(name, state == "down"))
            box.add_widget(toggle)

    def _unit_buttons(self):
        return [(name, self.ids[f"unit_{name}"]) for name in ("in", "mm", "cm", "m")]

    # ---- choices

    def set_units(self, units: str):
        if units != self.units:
            # A datum picked in the old units is a different place in the new ones.
            self.datum_x = self.datum_y = 0.0
        self.units = units
        self.refresh()

    def set_layer(self, name: str, wanted: bool):
        (self.layers.add if wanted else self.layers.discard)(name)
        self.refresh()

    def set_datum(self, x: float, y: float):
        self.datum_x, self.datum_y = x, y
        self.refresh()

    def set_join(self, mm: float):
        self.join_mm = min(max(mm, 0.0), MAX_JOIN_MM)
        # Show the value in use, also when the entry was out of range.
        self.ids.join_gap.mm = self.join_mm
        self.refresh()

    def pick(self, index: int):
        """Make the tapped hole the datum."""
        hole = self.found.holes[index]
        self.set_datum(self.datum_x + hole.x, self.datum_y + hole.y)

    # ---- result

    def refresh(self, *args):
        if self.drawing is None:
            return
        self.can_import = False
        if self.units is None and self.drawing.units is None:
            self.found = None
            self.heading = f"{self.filename}: choose the drawing units"
            self.report = "The file does not say which units it uses."
            self.ids.preview.points = []
            return
        self.found = find_holes(self.drawing, units=self.units, layers=self.layers,
                                datum=(self.datum_x, self.datum_y),
                                join_tolerance=self.join_mm)
        self.heading = f"{self.filename}: {dxf_job.summary(self.found)}"
        if self.marks_at_risk:
            self.heading += f"  (replaces {dxf_job.plural(self.marks_at_risk, 'mark')})"
        formats = self.app_formats()
        self.report = dxf_job.report(self.found, formats.factor, formats.current_format)
        self.ids.preview.points = [h.point for h in self.found.holes]
        self.can_import = self.found.count > 0

    @staticmethod
    def app_formats():
        from dro.app import MainApp
        return MainApp.get_running_app().formats

    def accept(self):
        if not self.can_import:
            return
        if self.accepted is not None:
            self.accepted(dxf_job.DxfJob(self.filename, self.found))
        self.dismiss()
