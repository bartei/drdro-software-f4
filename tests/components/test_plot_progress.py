"""Marking points done on the Plot screen."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from dro.dispatchers import saving_dispatcher
from dro.dispatchers.circle_pattern import CirclePatternDispatcher


@pytest.fixture
def circle(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    return CirclePatternDispatcher(origin_x=3, origin_y=-2, diameter=10, holes_count=4)


def _marking_scene(count, **kwargs):
    from dro.components.plot.scene import Scene

    scene = SimpleNamespace(selected_point=0, points=[(0, 0)] * count, completed={},
                            app=Mock(), **kwargs)
    return scene, lambda: Scene.done_and_next(scene)


def test_done_and_next_skips_marked_points_and_chimes_once_at_the_end():
    scene, press = _marking_scene(4)
    scene.completed = {1: True, 2: True}
    press()
    assert scene.selected_point == 3 and scene.app.mock_calls == []
    press()                                     # the last unmarked one
    assert set(scene.completed) == {0, 1, 2, 3} and scene.selected_point == 3
    scene.app.chime.assert_called_once()
    scene.app.buzz.assert_not_called()


def test_done_on_a_marked_point_buzzes_and_moves_to_unmarked_work():
    scene, press = _marking_scene(3)
    scene.completed = {0: True, 1: True}
    press()
    assert scene.selected_point == 2 and set(scene.completed) == {0, 1}
    scene.app.buzz.assert_called_once()
    scene.completed = {0: True, 1: True, 2: True}
    press()
    assert scene.selected_point == 2 and scene.app.buzz.call_count == 2
    scene.app.chime.assert_not_called()


def test_done_and_next_on_an_empty_pattern_is_silent():
    scene, press = _marking_scene(0)
    press()
    assert scene.selected_point == 0 and not scene.completed and scene.app.mock_calls == []


def test_new_geometry_or_plane_clears_marks(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    from dro.components.plot.float_view import FloatView

    scene = SimpleNamespace(selected_point=2, completed={2: True})
    view = SimpleNamespace(scene_canvas=scene, active_pattern="line",
                           line_pattern=SimpleNamespace(points=[(1, 2)]),
                           plane_pairs=[(0, 2)], _plane_index=0, plane_h_index=0, plane_v_index=1,
                           request_fit=lambda: None,
                           app=SimpleNamespace(axes=[SimpleNamespace(axis_name=n) for n in "XYZ"]))
    FloatView.update_active_points(view)
    assert scene.selected_point == 0 and not scene.completed
    scene.completed = {0: True}
    FloatView._apply_plane(view)
    assert not scene.completed


def _new_part_scene(points, completed, selected):
    # A Mock app records any board, axis (datum/offset) or format access.
    return SimpleNamespace(points=points, completed=completed, selected_point=selected,
                           zoom=2.5, tool_x=1.0, tool_y=-4.0, app=Mock())


def test_new_part_repeats_an_identical_part(circle):
    from dro.components.plot.scene import Scene

    circle.holes_count = 6
    circle.recalculate()
    points = list(circle.points)
    geometry = (circle.origin_x, circle.origin_y, circle.diameter, circle.holes_count)
    scene = _new_part_scene(points, {}, 0)
    for _part in range(2):
        for i in range(6):
            scene.selected_point = i
            scene.completed[scene.selected_point] = True
        assert len(scene.completed) == 6
        Scene.new_part(scene)
        assert scene.completed == {} and scene.selected_point == 0
    assert scene.points == points == circle.points
    assert (circle.origin_x, circle.origin_y, circle.diameter, circle.holes_count) == geometry


def test_new_part_clears_partial_marks_and_changes_nothing_else():
    from dro.components.plot.scene import Scene

    points = [(i, 0) for i in range(6)]
    scene = _new_part_scene(points, {0: True, 1: True, 3: True}, 4)
    before = dict(vars(scene))
    Scene.new_part(scene)
    assert vars(scene) == {**before, "completed": {}, "selected_point": 0}
    assert scene.points is points
    assert scene.app.mock_calls == []  # no board command, no datum or offset change


def test_new_part_on_empty_pattern_does_nothing():
    from dro.components.plot.scene import Scene

    scene = _new_part_scene([], {}, 0)
    before = dict(vars(scene))
    Scene.new_part(scene)
    Scene.new_part(scene)
    assert vars(scene) == before
    assert scene.app.mock_calls == []


# ── holding a done row removes that one mark ─────────────────────────
def _held_row(monkeypatch, *, state="down", index_now=1, travelled=0.0):
    from dro.components.plot import hole_table
    HoleRow = hole_table.HoleRow
    monkeypatch.setattr(hole_table, "dp", lambda v: v)   # real dp needs a window

    table = Mock()
    row = SimpleNamespace(table=table, state=state, index=index_now, _hold=object(),
                          travel=lambda touch: travelled)
    HoleRow._held(row, object(), 1)
    return table


def test_holding_still_unmarks_the_pressed_row(monkeypatch):
    _held_row(monkeypatch).unmark.assert_called_once_with(1)


@pytest.mark.parametrize("changed", [{"state": "normal"}, {"index_now": 5}, {"travelled": 200.0}])
def test_release_recycle_or_drag_does_not_unmark(monkeypatch, changed):
    _held_row(monkeypatch, **changed).unmark.assert_not_called()


def test_unmark_removes_one_mark_and_selects_it():
    from dro.components.plot.hole_table import HoleTable

    scene = SimpleNamespace(completed={0: True, 2: True}, selected_point=0)
    table = SimpleNamespace(float_view=SimpleNamespace(scene_canvas=scene), app=Mock())
    HoleTable.unmark(table, 2)
    assert scene.completed == {0: True} and scene.selected_point == 2
    HoleTable.unmark(table, 1)                  # not marked: nothing happens
    assert scene.completed == {0: True} and scene.selected_point == 2
