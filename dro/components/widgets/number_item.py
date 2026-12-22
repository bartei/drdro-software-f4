from kivy.logger import Logger
from kivy.properties import StringProperty, NumericProperty, BooleanProperty, ObjectProperty
from dro.components.popups.help_popup import HelpPopup  # noqa: F401
from kivy.uix.boxlayout import BoxLayout

from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)


class NumberItem(BoxLayout):
    value_width = NumericProperty(250)  # px of the value button; less leaves more for the name
    name = StringProperty("")
    value = NumericProperty(0.0)
    integer = BooleanProperty(False)
    help_file = StringProperty("")

    def validate(self, value):
        try:
            if isinstance(value, str) and "." in value:
                self.value = float(value)
            elif isinstance(value, float):
                self.value = float(value)
            else:
                self.value = int(value)
        except Exception as e:
            log.error(str(e))

    def on_value(self, instance, value):
        self.validate(value)


class LengthItem(NumberItem):
    """A length stored in mm, shown and typed in the selected display unit."""
    mm = NumericProperty(0.0)
    factor = ObjectProperty(1)          # app.formats.factor: display units per mm

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(mm=self._show, factor=self._show, value=self._store)
        self._show()

    def _shown(self) -> float:
        return round(float(self.mm * self.factor), 4)

    def _show(self, *args):
        self.value = self._shown()

    def _store(self, *args):
        # Only a new entry is stored: writing back the rounded display would drift mm.
        if self.value != self._shown():
            self.mm = float(self.value / self.factor)
