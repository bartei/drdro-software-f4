"""Tell the operator that the board did not take a setting."""
from kivy.uix.label import Label
from kivy.uix.popup import Popup


class WriteErrorPopup:
    """One popup, however many writes fail while it is up."""

    def __init__(self):
        self._lines: list[str] = []
        self._popup = None

    def show(self, text: str) -> None:
        if self._popup is None:
            self._lines = []
            label = Label(halign="center", valign="middle", font_size="20sp")
            label.bind(size=lambda w, size: setattr(w, "text_size", size))
            self._popup = Popup(title="The board did not accept a setting",
                                content=label, size_hint=(0.7, 0.4))
            self._popup.bind(on_dismiss=self._closed)
            self._popup.open()
        self._lines = (self._lines + [text])[-4:]
        self._popup.content.text = "\n".join(self._lines)

    def _closed(self, *args):
        self._popup = None
