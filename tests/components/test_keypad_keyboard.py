"""A keypad listens to the physical keyboard only while it is open.

A handler left bound on the system keyboard meant Enter, pressed with no dialog up,
re-applied the closed keypad's last value. The suite has no window, so a stand-in supplies
what a popup needs from one, around Kivy's real Keyboard and ModalView.
"""
from types import SimpleNamespace

import pytest
from kivy.app import App
from kivy.base import EventLoop
from kivy.core import window as core_window
from kivy.lang import Builder

from dro.components.popups import keypad as keypad_module

ENTER = (13, "enter")
ESCAPE = (27, "escape")


class _FakeWindow:
    center = (0, 0)
    dpi = 96

    def __init__(self):
        self._system_keyboard = core_window.Keyboard()

    def add_widget(self, widget):
        pass

    def remove_widget(self, widget):
        pass

    def bind(self, **kwargs):
        pass

    def unbind(self, **kwargs):
        pass


@pytest.fixture
def window(monkeypatch):
    fake = _FakeWindow()
    monkeypatch.setattr(EventLoop, "ensure_window", lambda: None)
    monkeypatch.setattr(EventLoop, "window", fake)     # sp() reads its dpi
    # Drawing the default button and popup images needs a GL context, and crashes without one.
    monkeypatch.setattr(Builder, "_build_canvas", lambda *args: None)
    monkeypatch.setattr(core_window, "Window", fake)
    monkeypatch.setattr(keypad_module, "Window", fake)
    return fake


@pytest.fixture
def applied():
    return []


@pytest.fixture
def keypad(window, monkeypatch, applied):
    formats = SimpleNamespace(
        cancel_color=[1, 0, 0, 1], accept_color=[0, 1, 0, 1], font_size=24)
    app = SimpleNamespace(formats=formats, beep=lambda: None, bind=lambda **kwargs: None)
    monkeypatch.setattr(App, "_running_app", app)     # for the keypad and its kv rules
    popup = keypad_module.Keypad()
    popup.show_with_callback(applied.append)
    yield popup
    popup.dismiss(animation=False)


def press(keycode, text=None):
    core_window.Window._system_keyboard.dispatch("on_key_down", keycode, text, [])


def type_five():
    press((53, "5"), "5")


def touch_outside(popup):
    popup.auto_dismiss = True
    popup._touch_started_inside = False
    popup.on_touch_up(SimpleNamespace(pos=(-1, -1)))


CLOSE_PATHS = {
    "enter": lambda popup: press(ENTER),
    "escape": lambda popup: press(ESCAPE),
    "confirm button": lambda popup: popup.confirm(),
    "cancel button": lambda popup: popup.cancel(),
    "dismiss()": lambda popup: popup.dismiss(),
    "touch outside": touch_outside,
}


@pytest.mark.parametrize("close", CLOSE_PATHS.values(), ids=CLOSE_PATHS.keys())
def test_closed_keypad_ignores_the_keyboard(keypad, applied, close):
    type_five()
    close(keypad)
    before = list(applied)

    press((55, "7"), "7")
    press(ENTER)

    assert applied == before
    assert keypad.ids["value"].text == "5"


def test_rejected_value_keeps_the_keypad_listening(keypad, applied):
    keypad.max_value = 4
    type_five()
    press(ENTER)          # out of range: stays open
    press((8, "backspace"))
    press((51, "3"), "3")
    press(ENTER)

    assert applied == [3]


def test_reopened_keypad_listens_again(keypad, applied):
    keypad.dismiss(animation=False)
    keypad.show_with_callback(applied.append)
    type_five()
    press(ENTER)

    assert applied == [5]
