"""Plot zoom step: one press changes the zoom by the configured percent."""
from types import SimpleNamespace

import pytest

from dro.components.plot.float_view import FloatView, zoom_property
from dro.dispatchers.formats import FormatsDispatcher


def _view(step):
    formats = SimpleNamespace(plot_zoom_step=step)
    return SimpleNamespace(zoom=1.0, app=SimpleNamespace(formats=formats))


def test_default_step_is_25_percent():
    assert FormatsDispatcher.plot_zoom_step.defaultvalue == 25


def test_in_then_out_returns_to_start():
    view = _view(25)
    FloatView.zoom_step(view, 1)
    assert view.zoom == pytest.approx(1.25)
    FloatView.zoom_step(view, -1)
    assert view.zoom == pytest.approx(1.0)


@pytest.mark.parametrize("step, expected", [(0, 1.01), (-50, 1.01), (1000, 3.0)])
def test_bad_step_still_zooms_the_right_way(step, expected):
    view = _view(step)
    FloatView.zoom_step(view, 1)
    assert view.zoom == pytest.approx(expected)


# ── zoom can never stick at 0 ────────────────────────────────────────
def _pinch(start, end):
    """Drive FloatView's pinch handler: finger gap goes from `start` to `end` px."""
    view = SimpleNamespace(zoom=1.0, _pinch_distance=float(start))
    a = SimpleNamespace(uid=1, x=0.0, y=0.0, grab_current=view)
    b = SimpleNamespace(uid=2, x=float(end), y=0.0, grab_current=view)
    view._pinch_touches = {1: a, 2: b}
    FloatView.on_touch_move(view, a)
    return view


def test_pinch_to_a_single_point_does_not_zero_the_zoom():
    assert _pinch(100, 0).zoom > 0


@pytest.mark.parametrize("asked, held", [(0.0, 0.125), (-3.0, 0.125), (1e9, 50.0), (2.0, 2.0)])
def test_zoom_is_held_in_range(asked, held):
    from kivy.event import EventDispatcher

    holder = type("Holder", (EventDispatcher,), {"zoom": zoom_property()})()
    holder.zoom = asked
    assert holder.zoom == held


# ── the wheel only zooms the plot the operator is looking at ─────────
def _wheel(monkeypatch, *, screen="plot", popup=False, table=False, etype="begin"):
    from dro.components.plot import float_view

    class Modal:                   # a real ModalView needs a window
        pass

    monkeypatch.setattr(float_view, "ModalView", Modal)
    children = [Modal()] if popup else []
    monkeypatch.setattr(float_view, "Window", SimpleNamespace(children=children))
    steps = []
    view = SimpleNamespace(app=SimpleNamespace(manager=SimpleNamespace(current=screen)),
                           collide_point=lambda *a: True, zoom_step=steps.append,
                           _on_table=lambda *a: table)
    window = SimpleNamespace(mouse_pos=(1, 1))
    event = SimpleNamespace(device="mouse", button="scrolldown")
    FloatView.on_motion(view, window, etype, event)
    return steps


def test_one_wheel_notch_is_one_step(monkeypatch):
    assert _wheel(monkeypatch, etype="begin") + _wheel(monkeypatch, etype="end") == [1]


def test_wheel_is_ignored_under_a_popup_or_on_another_screen(monkeypatch):
    assert _wheel(monkeypatch, popup=True) == []
    assert _wheel(monkeypatch, screen="setup_screen") == []


def test_wheel_over_the_hole_table_scrolls_it_without_zooming(monkeypatch):
    assert _wheel(monkeypatch, table=True) == []


# ── a load chooses a zoom that shows the holes ───────────────────────
@pytest.mark.parametrize("points, zoom", [
    ([(100, 0), (-50, 20)], 300 * 0.85 / 100),     # width limits
    ([(10, -80)], 200 * 0.85 / 80),                # height limits, either sign
    ([(0, 0)], 1.0),
    ([], 1.0),
    ([(1e6, 0)], 0.125),                           # held in range
    ([(0.01, 0)], 50.0),
])
def test_fit_zoom_shows_the_farthest_point(points, zoom):
    from dro.components.plot.float_view import fit_zoom

    assert fit_zoom(points, 600, 400) == pytest.approx(zoom)
