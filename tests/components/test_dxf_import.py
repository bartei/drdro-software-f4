"""The import on the Plot: per-size marks, New part, plane changes, review choices."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from dro.dispatchers import saving_dispatcher
from dro.utils.dxf_holes import find_holes, read_dxf
from dro.utils.dxf_job import DxfJob

FIXTURES = Path(__file__).parent.parent / "fixtures" / "dxf"


@pytest.fixture
def modules(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)  # import-time dispatchers
    from dro.components.plot.dxf_bar import DxfBar
    from dro.components.plot.dxf_popup import DxfImportPopup
    from dro.components.plot.float_view import FloatView
    return DxfBar, DxfImportPopup, FloatView


def _job(*sizes):
    """A job whose tabs hold `sizes` holes each."""
    from dro.utils.dxf_holes import Drawing, Shape
    shapes = tuple(Shape("CIRCLE", "0", f"{t}-{n}", centre=(10 * n, 10 * t), radius=t + 1)
                   for t, count in enumerate(sizes) for n in range(count))
    return DxfJob("part.dxf", find_holes(Drawing("mm", shapes, ())))


@pytest.fixture
def plot(modules):
    DxfBar, _, FloatView = modules
    scene = SimpleNamespace(points=[], selected_point=0, completed={})
    view = SimpleNamespace(scene_canvas=scene, active_pattern="dxf", active_points=[],
                           request_fit=lambda: None)
    bar = SimpleNamespace(job=_job(4, 2), float_view=view, _loading=False, shown=False,
                          _label_tabs=lambda: None, app=Mock())
    for name in ("show", "show_tab", "new_part", "_keep", "_plane_changed"):
        setattr(bar, name, getattr(DxfBar, name).__get__(bar))
    view.dxf_source = bar
    view.update = FloatView.update_active_points.__get__(view)

    def act(selected=None, completed=None):
        """What Scene does on a tap, followed by the property binding."""
        if selected is not None:
            scene.selected_point = selected
        if completed is not None:
            scene.completed = dict.fromkeys(completed, True)
        bar._keep(scene, None)

    bar.show()
    return bar, view, scene, act


def test_each_tab_keeps_its_selection_and_shares_marks(plot):
    bar, view, scene, act = plot             # tabs: All, 4 small, 2 large
    assert len(view.active_points) == 6 and len(view.point_diameters) == 6
    act(selected=5, completed=[0, 5])
    bar.show_tab(1)
    assert len(view.active_points) == 4 and view.point_diameters == []
    assert scene.selected_point == 0 and set(scene.completed) == {0}
    act(completed=[0, 1])
    bar.show_tab(0)
    assert scene.selected_point == 5 and set(scene.completed) == {0, 1, 5}


def test_another_pattern_does_not_overwrite_the_import(plot):
    bar, view, scene, act = plot
    act(selected=2, completed=[2])
    view.active_pattern = "circle"
    act(selected=0, completed=[])          # FloatView resets the scene for the circle
    view.active_pattern = "dxf"
    view.update()                          # FloatView restores instead of resetting
    assert scene.selected_point == 2 and set(scene.completed) == {2}


def test_new_part_clears_all_sizes_and_sends_nothing(plot):
    bar, view, scene, act = plot
    act(completed=[0, 1])
    bar.show_tab(2)
    act(completed=[0])
    bar.new_part()
    assert bar.job.marks == 0 and bar.job.current == 0
    assert scene.completed == {} and scene.selected_point == 0
    assert len(view.active_points) == 6
    assert bar.app.mock_calls == []


def test_new_part_on_another_pattern_leaves_the_import(plot):
    bar, view, scene, act = plot
    act(completed=[0])
    view.active_pattern = "rect"
    bar.new_part()
    assert bar.job.marks == 1


def test_plane_change_drops_marks_on_every_size(plot):
    bar, view, scene, act = plot
    act(completed=[0])
    bar.job.tabs[1].completed = {0}
    bar._plane_changed()
    assert bar.job.marks == 0


@pytest.fixture
def review(modules):
    _, DxfImportPopup, _ = modules
    preview = SimpleNamespace(points=[])
    popup = SimpleNamespace(drawing=read_dxf(FIXTURES / "six_hole_mm.dxf"), found=None,
                            units="mm", layers=None, filename="six.dxf", marks_at_risk=2,
                            datum_x=0.0, datum_y=0.0, join_mm=0.05, ids=SimpleNamespace(preview=preview),
                            accepted=Mock(), dismiss=Mock(),
                            app_formats=lambda: SimpleNamespace(factor=1, current_format="MM"))
    for name in ("refresh", "set_units", "set_layer", "set_datum", "pick", "accept"):
        setattr(popup, name, getattr(DxfImportPopup, name).__get__(popup))
    popup.layers = set(popup.drawing.layers)
    popup.refresh()
    return popup


def test_review_accepts_only_what_it_shows(review):
    assert "7 holes in 2 sizes" in review.heading and "replaces 2 marks" in review.heading
    review.accepted.assert_not_called()
    review.accept()
    job = review.accepted.call_args.args[0]
    assert sorted(job.tabs[0].points) == sorted(review.ids.preview.points)


def test_picked_hole_becomes_datum_and_units_reset_it(review):
    before = review.found.holes[2].point
    review.pick(2)
    assert (review.datum_x, review.datum_y) == pytest.approx(before)
    assert review.found.holes[2].point == pytest.approx((0, 0))
    review.pick(0)                                     # a second pick is relative to the first
    assert review.found.holes[0].point == pytest.approx((0, 0))
    review.set_units("in")
    assert (review.datum_x, review.datum_y) == (0, 0)


def test_nothing_to_import_cannot_be_accepted(review):
    for layer in list(review.layers):
        review.set_layer(layer, False)
    assert not review.can_import
    review.accept()
    review.accepted.assert_not_called()


def test_unknown_units_must_be_chosen(review):
    from dro.utils.dxf_holes import Drawing
    review.drawing = Drawing(None, review.drawing.shapes, review.drawing.skipped)
    review.units = None
    review.refresh()
    assert not review.can_import and "choose the drawing units" in review.heading
    review.set_units("mm")
    assert review.can_import


def test_join_gap_is_applied_and_bounded(review):
    from dro.components.plot.dxf_popup import DxfImportPopup
    review.ids.join_gap = SimpleNamespace(mm=0.05)
    review.set_join = DxfImportPopup.set_join.__get__(review)
    review.set_join(0.2)
    assert review.join_mm == 0.2
    review.set_join(50)
    assert review.join_mm == review.ids.join_gap.mm == 2.0
    review.set_join(-1)
    assert review.join_mm == 0


def test_file_list_is_casefolded_with_folders_first(tmp_path):
    from dro.components.plot.dxf_popup import list_dxf

    for folder in ("Zdir", "adir", ".hidden"):
        (tmp_path / folder).mkdir()
    for name in ("b.dxf", "A.dxf", "STRASSE2.dxf", "stra\u00dfe1.dxf", "\u00c4.DXF",
                 "notes.txt", ".secret.dxf"):
        (tmp_path / name).touch()
    assert list_dxf(str(tmp_path)) == [
        ("adir", True), ("Zdir", True), ("A.dxf", False), ("b.dxf", False),
        ("stra\u00dfe1.dxf", False), ("STRASSE2.dxf", False), ("\u00c4.DXF", False)]


@pytest.mark.parametrize("index, scroll_y, wanted", [
    (0, 1.0, 1.0),      # already in view
    (3, 1.0, 1.0),
    (9, 1.0, 0.0),      # last row: scroll to the bottom
    (0, 0.0, 1.0),      # first row: back to the top
    (5, 1.0, 1 - 2 / 6),  # just below the view: move two rows
])
def test_table_scrolls_only_as_far_as_the_selected_row(modules, index, scroll_y, wanted):
    from dro.components.plot.hole_table import scroll_to_show
    assert scroll_to_show(index, 10, 40, 160, scroll_y) == pytest.approx(wanted)


@pytest.mark.parametrize("name", ["auto", "closest"])
def test_order_buttons_keep_every_hole(modules, name):
    from dro.components.plot.dxf_order_popup import DxfOrderPopup

    popup = SimpleNamespace(points=[(30, 0), (10, 0), (20, 0)], groups=None,
                            base=[0, 1, 2], picked=[], _show=lambda: None)
    popup._sort = DxfOrderPopup._sort.__get__(popup)
    getattr(DxfOrderPopup, name)(popup)
    assert popup.base == [1, 2, 0]
