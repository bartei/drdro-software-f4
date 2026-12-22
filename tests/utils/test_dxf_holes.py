import math
from pathlib import Path

import pytest

from dro.utils.dxf_holes import (
    DxfError, find_holes, group_by_diameter, parse_dxf, read_dxf,
)

FIXTURES = Path(__file__).parent.parent / "fixtures" / "dxf"


def dxf(*entities, units=4):
    tags = [(0, "SECTION"), (2, "HEADER")]
    if units is not None:
        tags += [(9, "$INSUNITS"), (70, units)]
    tags += [(0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")]
    for entity in entities:
        tags += entity
    tags += [(0, "ENDSEC"), (0, "EOF")]
    return "".join(f"{c}\n{v}\n" for c, v in tags).encode()


def circle(x, y, r, layer="0", *extra):
    return [(0, "CIRCLE"), (8, layer), (10, x), (20, y), (40, r), *extra]


def ring(n, r=5.0, cx=10.0, cy=20.0, phase=0.3, direction=1):
    return [(cx + r * math.cos(phase + direction * 2 * math.pi * i / n),
             cy + r * math.sin(phase + direction * 2 * math.pi * i / n)) for i in range(n)]


def lwpolyline(points, flags=1, layer="0", *extra):
    body = [(0, "LWPOLYLINE"), (8, layer), (90, len(points)), (70, flags), *extra]
    for x, y in points:
        body += [(10, x), (20, y)]
    return body


def polyline(points, flags=1, vertex_flags=0, z=None):
    body = [(0, "POLYLINE"), (8, "0"), (66, 1), (10, 0), (20, 0), (30, 0), (70, flags)]
    for i, (x, y) in enumerate(points):
        body += [(0, "VERTEX"), (8, "0"), (10, x), (20, y),
                 (30, z[i] if z else 0), (70, vertex_flags)]
    return body + [(0, "SEQEND"), (8, "0")]


def holes_of(*entities, **kw):
    return find_holes(parse_dxf(dxf(*entities)), **kw)


def bolt_circle(cx, cy, diameter, count):
    """The Plot screen's own bolt circle."""
    from dro.dispatchers.circle_pattern import CirclePatternDispatcher
    pattern = CirclePatternDispatcher(id_override="dxf-test")
    pattern.origin_x, pattern.origin_y = cx, cy
    pattern.diameter, pattern.holes_count = diameter, count
    pattern.start_angle, pattern.end_angle = 0, 360
    pattern.recalculate()
    return list(pattern.points)


@pytest.mark.parametrize("name,units", [("six_hole_mm.dxf", "mm"), ("six_hole_in.dxf", "in")])
def test_six_holes_match_the_built_in_bolt_circle(name, units):
    drawing = read_dxf(FIXTURES / name)
    assert drawing.units == units
    assert drawing.layers == ["HOLES", "OUTLINE"]

    found = find_holes(drawing, layers=["HOLES"], datum=(50, 40))

    assert found.count == 6
    assert not found.duplicates and not found.skipped
    for hole, expected in zip(found.holes, bolt_circle(0, 0, 60, 6), strict=True):
        assert hole.point == pytest.approx(expected, abs=1e-6)
        assert hole.diameter == pytest.approx(6, abs=1e-6)


def test_inch_and_mm_fixtures_are_equivalent():
    mm = find_holes(read_dxf(FIXTURES / "six_hole_mm.dxf"))
    inch = find_holes(read_dxf(FIXTURES / "six_hole_in.dxf"))
    for a, b in zip(mm.holes, inch.holes, strict=True):
        assert (a.x, a.y, a.diameter) == pytest.approx((b.x, b.y, b.diameter), abs=1e-6)
    assert [len(g.holes) for g in group_by_diameter(inch.holes)] == [6, 1]


@pytest.mark.parametrize("code,scale", [(1, 25.4), (4, 1), (5, 10), (6, 1000)])
def test_header_units(code, scale):
    found = find_holes(parse_dxf(dxf(circle(1, 2, 3), units=code)))
    assert found.holes[0].point == pytest.approx((scale, 2 * scale))
    assert found.holes[0].diameter == pytest.approx(6 * scale)


@pytest.mark.parametrize("code", [None, 0, 2])
def test_unknown_units_need_a_choice(code):
    drawing = parse_dxf(dxf(circle(1, 0, 1), units=code))
    assert drawing.units is None
    with pytest.raises(DxfError, match="units"):
        find_holes(drawing)
    assert find_holes(drawing, units="in").holes[0].x == pytest.approx(25.4)


def test_chosen_units_override_the_header():
    found = holes_of(circle(1, 0, 1), units="in")
    assert found.holes[0].x == pytest.approx(25.4)


def test_layer_choice_also_limits_the_skipped_report():
    entities = (circle(0, 0, 1, "A"), circle(5, 0, 1, "B"),
                [(0, "LINE"), (8, "B")], [(0, "ARC"), (8, "A")])
    found = holes_of(*entities, layers=["A"])
    assert found.count == 1
    assert [s.kind for s in found.skipped] == ["ARC"]


def test_duplicates_are_reported_and_concentric_sizes_kept():
    found = holes_of(circle(0, 0, 3), circle(0.001, 0, 3), circle(0, 0, 5))
    assert [h.diameter for h in found.holes] == [6, 10]
    assert len(found.duplicates) == 1
    assert found.duplicates[0].of is found.holes[0]


def test_size_groups_keep_file_order_and_do_not_chain():
    found = holes_of(*(circle(10 * i, 0, r) for i, r in
                       enumerate([4, 2.008, 2.004, 2.0])))
    groups = group_by_diameter(found.holes)
    assert [[h.x for h in g.holes] for g in groups] == [[20, 30], [10], [0]]
    assert group_by_diameter([]) == []


@pytest.mark.parametrize("build", [lwpolyline, polyline])
@pytest.mark.parametrize("direction", [1, -1])
def test_regular_polygon_is_a_hole(build, direction):
    found = holes_of(build(ring(16, direction=direction)))
    hole, = found.holes
    assert hole.source == "polygon"
    assert (hole.x, hole.y, hole.diameter) == pytest.approx((10, 20, 10))


def test_repeated_first_point_closes_a_polyline():
    points = ring(12)
    assert holes_of(lwpolyline(points + points[:1], flags=0)).count == 1


def test_inch_polygon_rounded_to_four_places():
    points = [(round(x, 4), round(y, 4)) for x, y in ring(24, r=0.125, cx=1, cy=1)]
    found = find_holes(parse_dxf(dxf(lwpolyline(points), units=1)))
    assert found.holes[0].diameter == pytest.approx(6.35, abs=0.01)


def _moved(points, index, dx):
    points = list(points)
    points[index] = (points[index][0] + dx, points[index][1])
    return points


@pytest.mark.parametrize("points", [
    _moved(ring(16), 0, 0.1),                                  # one vertex off the circle
    [(10 + 1.02 * (x - 10), y) for x, y in ring(16)],          # oval
    [ring(16, r=5 if i % 2 else 3)[i] for i in range(16)],     # star
    ring(8) + ring(8),                                         # drawn twice round
    [ring(16)[i * 5 % 16] for i in range(16)],                 # vertices out of order
    ring(16)[:14],                                             # part of a circle
    [(x, 0) for x in range(16)],                               # collinear
    [(0, 0)] * 16,                                             # a point
])
def test_irregular_polygons_are_rejected(points):
    found = holes_of(lwpolyline(points))
    assert not found.holes
    assert len(found.skipped) == 1


def test_few_sides_are_a_shape_not_a_hole():
    found = holes_of(lwpolyline(ring(6)))
    assert found.skipped[0].reason == "polygon has 6 sides; needs 8"
    assert holes_of(lwpolyline(ring(6)), min_sides=6).count == 1


def test_mirrored_extrusion_negates_x():
    mirrored = (230, -1)
    found = holes_of(circle(10, 5, 1, "0", mirrored),
                     lwpolyline(ring(12), 1, "0", mirrored))
    assert found.holes[0].point == (-10, 5)
    assert found.holes[1].point == pytest.approx((-10, 20))


@pytest.mark.parametrize("entity,reason", [
    (circle(0, 0, 1, "0", (210, 1), (230, 0)), "XY plane"),
    (circle(0, 0, 0), "radius"),
    (circle(0, 0, -1), "radius"),
    (circle("nan", 0, 1), "non-finite"),
    (circle("x", 0, 1), "bad value"),
    ([(0, "CIRCLE"), (8, "0"), (10, 0), (20, 0)], "group 40"),
    (circle(0, 0, 1, "0", (67, 1)), "paper space"),
    (circle(0, 0, 1, "0", (60, 1)), "invisible"),
    ([(0, "ARC"), (8, "0"), (10, 0), (20, 0), (40, 1)], "group 50"),
    ([(0, "ARC"), (8, "0"), (10, 0), (20, 0), (40, 1), (50, 0), (51, 90)], "open"),
    ([(0, "TEXT"), (8, "0")], "not a line, arc"),
    ([(0, "INSERT"), (8, "0"), (2, "HOLE")], "explode"),
    (lwpolyline(ring(16), flags=0), "open"),
    (polyline(ring(16), flags=64), "mesh"),
    (polyline(ring(16), flags=9, z=list(range(16))), "XY plane"),
])
def test_unsupported_geometry_is_listed_with_a_reason(entity, reason):
    found = holes_of(entity, circle(50, 50, 1))
    assert found.count == 1
    skipped, = found.skipped
    assert reason in skipped.reason


def test_spline_control_points_are_ignored():
    entity = polyline(ring(16), flags=5)
    control = [(0, "VERTEX"), (10, 99), (20, 99), (70, 16)]
    found = holes_of(entity[:-2] + control + entity[-2:])
    assert found.count == 1


@pytest.mark.parametrize("data", [
    b"AutoCAD Binary DXF\r\n\x1a\x00",
    b"not a drawing\nat all\n",
    b"",
    dxf(circle(0, 0, 1))[:-30],          # cut off inside ENTITIES
])
def test_unreadable_files_are_refused(data):
    with pytest.raises(DxfError):
        parse_dxf(data)


def test_non_utf8_layer_name():
    data = dxf(circle(0, 0, 1, "BOHRUNG")).replace(b"BOHRUNG", b"L\xf6cher")
    assert parse_dxf(data).layers == ["Löcher"]


@pytest.mark.parametrize("name", ["six_hole_mm.dxf", "six_hole_in.dxf"])
def test_crlf_line_endings_read_the_same(name):
    """CAD programs write CRLF; the fixtures are stored with LF."""
    lf = (FIXTURES / name).read_bytes()
    assert b"\r" not in lf
    assert parse_dxf(lf.replace(b"\n", b"\r\n")) == parse_dxf(lf)


@pytest.mark.parametrize("entity", [
    circle(1e308, 0, 1), circle(0, -1e308, 1), circle(0, 0, 1e308),
    lwpolyline([(1e308, 0), (-1e308, 0), (0, 1e308)])])
def test_an_absurd_coordinate_is_skipped_not_a_crash(entity):
    found = holes_of(entity, circle(1, 2, 3), units="m")
    assert len(found.holes) == 1
