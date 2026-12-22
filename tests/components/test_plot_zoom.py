"""Plot zoom step: one press changes the zoom by the configured percent."""
from types import SimpleNamespace

import pytest

from dro.components.plot.float_view import FloatView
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
