"""Per-input setup pages follow the board's scale count.

The pages are built before the board connects (4-input default); a v1.5 board then reports 5
scales. Drives the real Manager.sync_input_screens on a duck-typed manager, same approach as
test_connection_screen (Manager.__init__ needs a live app + every screen's KV tree).
"""
from types import SimpleNamespace

from dro.components.manager import Manager


class _FakeManager:
    sync_input_screens = Manager.sync_input_screens

    def __init__(self):
        self.screens = {}
        self.current = "home"
        self.previous = []

    def _make_input_screen(self, name, inp):
        return SimpleNamespace(name=name, input=inp)

    def has_screen(self, name):
        return name in self.screens

    def get_screen(self, name):
        return self.screens[name]

    def add_widget(self, screen):
        self.screens[screen.name] = screen

    def remove_widget(self, screen):
        del self.screens[screen.name]


def _inputs(n):
    return [object() for _ in range(n)]


def test_a_fifth_input_gets_its_page():
    m = _FakeManager()
    four = _inputs(4)
    m.sync_input_screens(four)
    five = four + _inputs(1)
    m.sync_input_screens(five)
    assert sorted(m.screens) == [f"input_{i}" for i in range(5)]
    assert m.get_screen("input_4").input is five[4]
    assert all(m.get_screen(f"input_{i}").input is four[i] for i in range(4))


def test_shrinking_drops_the_page_and_its_history():
    m = _FakeManager()
    m.sync_input_screens(_inputs(5))
    m.current = "input_4"
    m.previous = ["home", "setup_screen", "inputs_setup", "input_4"]
    m.sync_input_screens(_inputs(4))
    assert "input_4" not in m.screens
    assert m.current == "inputs_setup"
    assert "input_4" not in m.previous


def test_existing_pages_follow_new_input_objects():
    # Shrink + grow creates new InputDispatchers; a page must not keep editing the old one.
    m = _FakeManager()
    m.sync_input_screens(_inputs(5))
    fresh = _inputs(5)
    m.sync_input_screens(fresh)
    assert all(m.get_screen(f"input_{i}").input is fresh[i] for i in range(5))
