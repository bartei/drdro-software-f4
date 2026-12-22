"""The Plot screen icon: a patch of grid with a hole target on it. Drawn."""
from kivy.properties import ColorProperty, NumericProperty
from kivy.uix.widget import Widget

from dro.utils.kv_loader import load_kv


class PlotIcon(Widget):
    color = ColorProperty((1, 1, 1, 1))
    unit = NumericProperty(0)
    left = NumericProperty(0)
    bottom = NumericProperty(0)
    tx = NumericProperty(0)      # centre of the target
    ty = NumericProperty(0)


load_kv(__file__)
