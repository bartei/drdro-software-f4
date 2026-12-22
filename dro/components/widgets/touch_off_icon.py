"""The "touch off" icon. Drawn, so it needs no font glyph or image file."""
from kivy.properties import ColorProperty, NumericProperty
from kivy.uix.widget import Widget

from dro.utils.kv_loader import load_kv


class TouchOffIcon(Widget):
    color = ColorProperty((1, 1, 1, 1))
    unit = NumericProperty(0)
    line_y = NumericProperty(0)


load_kv(__file__)
