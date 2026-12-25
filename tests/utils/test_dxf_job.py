"""Size tabs, drilling order, marks and the review text of an accepted import."""
from fractions import Fraction
from pathlib import Path

import pytest

from dro.utils import dxf_job
from dro.utils.dxf_holes import Drawing, Shape, Skipped, find_holes, read_dxf

FIXTURES = Path(__file__).parent.parent / "fixtures" / "dxf"


def _circle(x, y, radius, handle):
    return Shape("CIRCLE", "0", handle, centre=(x, y), radius=radius)


def _found(*shapes, skipped=()):
    return find_holes(Drawing("mm", shapes, tuple(skipped)))


@pytest.fixture
def job():
    return dxf_job.DxfJob("part.dxf", _found(
        _circle(0, 0, 5, "B0"), _circle(10, 0, 3, "A0"), _circle(20, 0, 3, "A1"),
        _circle(30, 0, 3, "A2"), _circle(40, 0, 5, "B1")))


def test_all_tab_first_then_one_per_size_smallest_first(job):
    assert [t.diameter for t in job.tabs] == [None, 6, 10]
    assert job.tab is job.tabs[0]
    assert job.tabs[0].points == job.tabs[1].points + job.tabs[2].points
    assert job.tabs[1].points == [(10, 0), (20, 0), (30, 0)]


def test_a_mark_is_the_same_in_every_tab(job):
    every, small, large = job.tabs
    every.completed = {0, 3}                 # first small, first large
    assert small.completed == {0} and large.completed == {0}
    small.completed = {1}                    # leaves the large one alone
    assert every.completed == {1, 3} and job.marks == 2
    every.reorder([4, 3, 2, 1, 0])
    assert every.completed == {1, 3} and small.completed == {1} and large.completed == {0}


def test_reorder_moves_marks_and_selection_with_their_holes(job):
    tab = job.tabs[1]
    tab.completed, tab.selected = {0, 2}, 1
    tab.reorder([2, 1, 0])
    assert tab.points == [(30, 0), (20, 0), (10, 0)]
    assert tab.completed == {0, 2} and tab.selected == 1
    tab.reorder([1, 2, 0])
    assert tab.points == [(20, 0), (10, 0), (30, 0)]
    assert tab.completed == {1, 2} and tab.selected == 0


@pytest.mark.parametrize("order", [[0, 1], [0, 0, 1], [0, 1, 3]])
def test_reorder_refuses_to_lose_a_hole(job, order):
    before = job.tabs[1].points
    with pytest.raises(ValueError):
        job.tabs[1].reorder(order)
    assert job.tabs[1].points == before


def test_untapped_holes_follow_the_tapped_ones():
    assert dxf_job.ordered(4, [2, 0]) == [2, 0, 1, 3]
    assert dxf_job.ordered(3, []) == [0, 1, 2]
    assert dxf_job.ordered(3, [1, 1]) == [1, 0, 2]


def test_new_part_clears_every_size(job):
    job.tabs[1].completed, job.tabs[2].completed = {0, 1}, {1}
    job.tabs[2].selected, job.current = 1, 2
    assert job.marks == 3
    job.new_part()
    assert job.marks == 0 and job.current == 0
    assert all(t.selected == 0 for t in job.tabs)


def test_empty_import_is_refused():
    with pytest.raises(ValueError):
        dxf_job.DxfJob("empty.dxf", _found())


@pytest.mark.parametrize("name", ["six_hole_mm.dxf", "six_hole_in.dxf"])
def test_six_hole_fixtures_make_one_tab_in_either_unit(name):
    job = dxf_job.DxfJob(name, find_holes(read_dxf(FIXTURES / name)))
    # The last tab is the outline circle; choosing layers leaves it out.
    assert [len(t.holes) for t in job.tabs] == [7, 6, 1]


def test_review_text_lists_duplicates_and_counts_skipped():
    lines = [Skipped("LINE", "OUTLINE", str(n), "not a circle or closed polyline")
             for n in range(300)]
    found = _found(_circle(25.4, 0, 12.7, "A0"), _circle(25.4, 0, 12.7, "A1"), skipped=lines)
    assert dxf_job.summary(found) == "1 hole in 1 size\n1 duplicate left out, 300 entities skipped"
    text = dxf_job.report(found, Fraction(10, 254), "IN")
    assert "Ø1.0000 in: 1 hole" in text
    assert "Ø1.0000 at X 1.0000 Y 0.0000 (layer 0, #A1)" in text
    assert "300 × LINE on OUTLINE: not a circle or closed polyline" in text
    assert len(text.splitlines()) < 10


def test_long_duplicate_list_is_cut_with_a_count():
    found = _found(*[_circle(0, 0, 1, str(n)) for n in range(dxf_job.REPORT_LINES + 8)])
    assert "and 7 more" in dxf_job.report(found, 1, "MM")


# ── default drilling orders ──────────────────────────────────────────
GRID = [(x, y) for x in (10, 30) for y in (10, 20, 30)]      # 0-2 at X10, 3-5 at X30


def test_auto_finishes_a_column_before_moving_in_x():
    assert dxf_job.path(GRID, dxf_job.same_axis) == [0, 1, 2, 5, 4, 3]


def test_closest_takes_the_nearer_hole_even_off_axis():
    points = [(0, 0), (0, 50), (10, 5)]
    assert dxf_job.path(points, dxf_job.closest) == [0, 2, 1]
    assert dxf_job.path(points, dxf_job.same_axis) == [0, 1, 2]


def test_auto_holds_y_when_no_hole_shares_x():
    points = [(0, 0), (5, 9), (40, 0.005)]
    assert dxf_job.path(points, dxf_job.same_axis) == [0, 2, 1]


def test_order_continues_from_the_tapped_holes():
    assert dxf_job.path(GRID, dxf_job.same_axis, picked=[4, 5]) == [4, 5, 3, 0, 1, 2]


def test_order_finishes_one_tool_before_the_next():
    groups = [0, 1, 0, 1, 0, 1]
    order = dxf_job.path(GRID, dxf_job.closest, groups=groups)
    assert [groups[i] for i in order] == [0, 0, 0, 1, 1, 1]
    order = dxf_job.path(GRID, dxf_job.closest, picked=[5], groups=groups)
    assert [groups[i] for i in order] == [1, 1, 1, 0, 0, 0]


def test_order_of_nothing_is_empty():
    assert dxf_job.path([], dxf_job.closest) == []
