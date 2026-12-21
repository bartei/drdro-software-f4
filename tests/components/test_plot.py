"""Exercise pattern editing and navigation without a machine or a Kivy window."""
import math
from types import SimpleNamespace

import pytest

from dro.components.plot.plot_toolbar import PlotToolbar
from dro.dispatchers import saving_dispatcher
from dro.dispatchers.circle_pattern import CirclePatternDispatcher


@pytest.fixture
def circle(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    return CirclePatternDispatcher(origin_x=3, origin_y=-2, diameter=10, holes_count=4)


def test_full_circle_visits_each_hole_once(circle):
    circle.recalculate()
    assert len(circle.points) == 4
    for actual, expected in zip(circle.points, [(8, -2), (3, 3), (-2, -2), (3, -7)]):
        assert actual == pytest.approx(expected)


@pytest.mark.parametrize("direction", [1, -1])
def test_four_holes_include_both_arc_ends(circle, direction):
    circle.end_angle = direction * 180
    y = -2 + direction * 5 * math.sqrt(3) / 2
    assert len(circle.points) == 4
    for actual, expected in zip(circle.points, [(8, -2), (5.5, y), (0.5, y), (-2, -2)]):
        assert actual == pytest.approx(expected)


def test_single_hole_at_start(circle):
    circle.start_angle = 90
    circle.holes_count = 1
    assert len(circle.points) == 1
    assert circle.points[0] == pytest.approx((3, 3))


@pytest.mark.parametrize("sweep", [180, -180, 360, -360])
def test_legacy_pattern_preserves_positions_across_restarts(tmp_path, monkeypatch, sweep):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    path = tmp_path / "CirclePatternDispatcher-0.yaml"
    saving_dispatcher.write_settings(path, {
        "holes_count": 4, "diameter": 2, "start_angle": 30, "end_angle": 30 + sweep,
    })
    expected_count = 4 if abs(sweep) == 360 else 5
    for _ in range(2):
        pattern = CirclePatternDispatcher(id_override="0")
        pattern.recalculate()
        assert pattern.holes_count == len(pattern.points) == expected_count
        for i, point in enumerate(pattern.points):
            angle = math.radians(30 + i * sweep / 4)
            assert point == pytest.approx((math.cos(angle), math.sin(angle)))


def test_new_arc_keeps_entered_count(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    CirclePatternDispatcher(id_override="0", holes_count=4, end_angle=180)
    assert CirclePatternDispatcher(id_override="0").holes_count == 4


@pytest.mark.parametrize("count", [0, -1, 2.5])
def test_invalid_count_clears_points_and_allows_recovery(circle, count):
    circle.end_angle = 180
    circle.holes_count = count
    assert circle.points == []
    circle.holes_count = 3.0
    assert len(circle.points) == 3


def test_empty_then_wrap_both_ways():
    scene = SimpleNamespace(points=[], selected_point=0)
    bar = SimpleNamespace(float_view=SimpleNamespace(scene_canvas=scene))
    PlotToolbar.step_point(bar, 1)
    assert scene.selected_point == 0
    scene.points = [(0, 0), (1, 0), (2, 0)]
    PlotToolbar.step_point(bar, -1)
    assert scene.selected_point == 2
    PlotToolbar.step_point(bar, 1)
    assert scene.selected_point == 0
