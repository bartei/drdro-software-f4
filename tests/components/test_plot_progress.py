"""Marking points done on the Plot screen."""
from types import SimpleNamespace

import pytest

from dro.dispatchers import saving_dispatcher


def test_marks_are_explicit_reversible_and_do_not_advance():
    from dro.components.plot.scene import Scene

    scene = SimpleNamespace(selected_point=0, points=[(0, 0), (0, 0)], completed={})
    Scene.toggle_completed(scene)
    assert scene.selected_point == 0
    assert scene.completed == {0: True}
    assert "Undo mark" in Scene._progress_label(scene)
    scene.selected_point = 1
    assert "Mark done" in Scene._progress_label(scene)
    Scene.toggle_completed(scene)
    assert len(scene.completed) == 2
    Scene.toggle_completed(scene)
    assert scene.completed == {0: True}
    scene.points = []
    Scene.toggle_completed(scene)
    assert scene.completed == {0: True}


def test_new_geometry_or_plane_clears_marks(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    from dro.components.plot.float_view import FloatView

    scene = SimpleNamespace(selected_point=2, completed={2: True})
    view = SimpleNamespace(scene_canvas=scene, active_pattern="line",
                           line_pattern=SimpleNamespace(points=[(1, 2)]),
                           plane_pairs=[(0, 2)], _plane_index=0, plane_h_index=0, plane_v_index=1,
                           app=SimpleNamespace(axes=[SimpleNamespace(axis_name=n) for n in "XYZ"]))
    FloatView.update_active_points(view)
    assert scene.selected_point == 0 and not scene.completed
    scene.completed = {0: True}
    FloatView._apply_plane(view)
    assert not scene.completed
