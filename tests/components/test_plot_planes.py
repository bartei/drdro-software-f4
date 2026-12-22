"""Plot planes never include a spindle, even one marked after Plot was built."""
from types import SimpleNamespace

from dro.components.plot.float_view import FloatView


class _View:
    build_plane_pairs = FloatView.build_plane_pairs
    cycle_plane = FloatView.cycle_plane
    _apply_plane = FloatView._apply_plane

    def __init__(self, names):
        self.axes = [SimpleNamespace(axis_name=n, spindleMode=False) for n in names]
        self.app = SimpleNamespace(axes=self.axes)
        self.scene_canvas = SimpleNamespace(completed={})
        self.plane_pairs, self._plane_index = [], 0
        self.plane_h_index, self.plane_v_index = 0, 1
        self.build_plane_pairs()

    def cycle(self, n):
        seen = []
        for _ in range(n):
            self.cycle_plane()
            seen.append(self.plane_label)
        return seen


def test_axis_marked_spindle_later_leaves_the_cycle():
    view = _View(["X", "Y", "S"])
    view.axes[2].spindleMode = True
    assert view.cycle(3) == ["X-Y", "X-Y", "X-Y"]


def test_rebuild_keeps_the_current_plane_and_its_marks():
    view = _View(["X", "Y", "Z", "S"])
    view.cycle_plane()                      # X-Z
    view.scene_canvas.completed = {1: True}
    view.axes[3].spindleMode = True
    view.build_plane_pairs()
    assert view.plane_label == "X-Z"
    assert view.scene_canvas.completed == {1: True}


def test_current_plane_that_gained_a_spindle_is_replaced():
    view = _View(["X", "Y", "S"])
    view.cycle_plane()                      # X-S
    view.axes[2].spindleMode = True
    view.build_plane_pairs()
    assert view.plane_label == "X-Y"
