"""Holes drawn as loose lines, arcs and polylines."""
import math
import random
import time
from pathlib import Path

import pytest

from dro.utils.dxf_holes import find_holes, parse_dxf, read_dxf
from dro.utils.dxf_job import report

FIXTURES = Path(__file__).parent.parent / "fixtures" / "dxf"


def dxf(entities):
    tags = [(0, "SECTION"), (2, "HEADER"), (9, "$INSUNITS"), (70, 4), (0, "ENDSEC"),
            (0, "SECTION"), (2, "ENTITIES")]
    for entity in entities:
        tags += entity
    tags += [(0, "ENDSEC"), (0, "EOF")]
    return "".join(f"{c}\n{v}\n" for c, v in tags).encode()


def holes_of(entities, **kw):
    return find_holes(parse_dxf(dxf(entities)), **kw)


def line(a, b, layer="0"):
    return [(0, "LINE"), (8, layer), (10, a[0]), (20, a[1]), (11, b[0]), (21, b[1])]


def arc(cx, cy, r, start, end, *extra, layer="0"):
    return [(0, "ARC"), (8, layer), (10, cx), (20, cy), (40, r), (50, start), (51, end), *extra]


def lwpolyline(vertices, flags=1):
    """vertices: (x, y) or (x, y, bulge)."""
    body = [(0, "LWPOLYLINE"), (8, "0"), (70, flags)]
    for x, y, *bulge in vertices:
        body += [(10, x), (20, y)] + [(42, b) for b in bulge]
    return body


def ring(n, r=5.0, cx=10.0, cy=20.0, phase=0.3):
    return [(cx + r * math.cos(phase + 2 * math.pi * i / n),
             cy + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]


def chain(points, closed=True):
    ends = points[1:] + points[:1] if closed else points[1:]
    return [line(a, b) for a, b in zip(points, ends)]


def one(found, x=10, y=20, d=10):
    assert found.count == 1, found
    hole = found.holes[0]
    assert (hole.x, hole.y, hole.diameter) == pytest.approx((x, y, d), abs=0.05)
    return hole


def test_timcam_five_spot():
    """OpenSCAD output: no units, five octagon holes, a square and a rounded outline."""
    drawing = read_dxf(FIXTURES / "11_5spot.dxf")
    assert drawing.units is None
    assert len(drawing.edges) == 56 and not drawing.shapes and not drawing.skipped

    found = find_holes(drawing, units="mm")

    assert sorted((round(h.x, 3), round(h.y, 3)) for h in found.holes) == [
        (-12.5, -12.5), (-12.5, 12.5), (0, 0), (12.5, -12.5), (12.5, 12.5)]
    assert all(h.diameter == pytest.approx(7, abs=1e-4) for h in found.holes)
    assert not found.duplicates
    assert sorted(s.reason for s in found.skipped) == [
        "not round, 12 segments in a {} × {} box", "polygon has 4 sides; needs 8"]


@pytest.mark.parametrize("seed", range(5))
def test_order_and_direction_do_not_matter(seed):
    drawing = read_dxf(FIXTURES / "11_5spot.dxf")
    data = (FIXTURES / "11_5spot.dxf").read_text()
    head, rest = data.split("  0\nLINE\n", 1)
    body, tail = rest.split("  0\nENDSEC\n", 1)
    blocks = [b.split("\n") for b in body.split("  0\nLINE\n")]
    rng = random.Random(seed)
    rng.shuffle(blocks)
    for i, b in enumerate(blocks):
        if rng.random() < 0.5:  # swap ends: values are on lines 3, 5, 7, 9
            b[3], b[5], b[7], b[9] = b[7], b[9], b[3], b[5]
    text = head + "".join("  0\nLINE\n" + "\n".join(b).rstrip("\n") + "\n" for b in blocks)
    shuffled = parse_dxf((text + "  0\nENDSEC\n" + tail).encode())
    assert len(shuffled.edges) == len(drawing.edges)

    def places(d):
        found = find_holes(d, units="mm")
        return sorted((round(h.x, 6), round(h.y, 6), round(h.diameter, 6)) for h in found.holes)

    assert places(shuffled) == places(drawing)


def gapped(gap, n=16):
    """A polygon of loose lines, each starting `gap` short of its neighbour."""
    points = ring(n)
    lines = []
    for a, b in zip(points, points[1:] + points[:1]):
        u = gap / math.dist(a, b)
        lines.append(line((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])), b))
    return lines


def test_gaps_within_the_tolerance_are_closed():
    one(holes_of(gapped(0.02)))
    one(holes_of(gapped(0.3), join_tolerance=0.4))


def test_wider_gaps_are_reported_not_closed():
    entities = chain(ring(16))[:-1]  # one side missing
    found = holes_of(entities)
    skipped, = found.skipped
    assert not found.holes and skipped.kind == "CHAIN" and skipped.reason.startswith("open, 15")
    assert skipped.lengths[0] == pytest.approx(math.dist(*ring(16)[:2]))
    assert f"ends {skipped.lengths[0]:.3f} mm apart" in report(found, 1, "MM")

    found = holes_of(gapped(0.2))  # every joint open
    assert not found.holes and len(found.skipped) == 16


def test_a_generous_tolerance_does_not_steal_a_tight_joint():
    # A stray line starts 0.3 mm from a corner that is already closed.
    corner = ring(16)[0]
    stray = line((corner[0] + 0.3, corner[1]), (corner[0] + 5, corner[1]))
    found = holes_of(chain(ring(16)) + [stray], join_tolerance=1.0)
    one(found)
    assert [s.kind for s in found.skipped] == ["CHAIN"]


@pytest.mark.parametrize("entities", [
    [arc(10, 20, 5, 0, 180), arc(10, 20, 5, 180, 0)],
    [arc(10, 20, 5, 30, 100), arc(10, 20, 5, 250, 30), arc(10, 20, 5, 100, 250)],
    [arc(10, 20, 5, 0, 360)],
    [arc(-10, 20, 5, 0, 180, (230, -1)), arc(10, 20, 5, 180, 0)],   # mirrored half
    [lwpolyline([(5, 20, 1), (15, 20, 1)])],                        # two bulges
    [lwpolyline([(15, 20, 1), (5, 20)], flags=0), arc(10, 20, 5, 180, 0)],
])
def test_circles_made_of_arcs(entities):
    assert one(holes_of(entities)).source == "arcs"


def test_arcs_and_chords_together():
    points = [(10 + 5 * math.cos(math.radians(a)), 20 + 5 * math.sin(math.radians(a)))
              for a in (180, 210, 250, 290, 330, 360)]
    one(holes_of([arc(10, 20, 5, 0, 180)] + chain(points, closed=False)))


def test_segments_split_across_entities():
    points = ring(12)
    entities = ([lwpolyline(points[:5], flags=0)] + chain(points[4:9], closed=False)
                + [lwpolyline(points[8:] + points[:1], flags=0)])
    assert one(holes_of(entities)).source == "polygon"


def rounded_slot(length):
    return [arc(0, 0, 3, 90, 270), arc(length, 0, 3, 270, 90),
            line((0, -3), (length, -3)), line((length, 3), (0, 3))]


@pytest.mark.parametrize("entities,reason", [
    (chain([(0, 0), (8, 0), (8, 8), (0, 8)]), "4 sides"),
    (chain(ring(6)), "6 sides"),
    (chain([(x, y) for x in (0, 2, 4, 6) for y in (0,)] + [(6, 2), (6, 4), (6, 6), (4, 6),
            (2, 6), (0, 6), (0, 4), (0, 2)]), "not round"),       # a square cut into 12
    (rounded_slot(10), "not round"),
    (rounded_slot(0.2), "not round"),                             # nearly round
    (chain([(10 + 1.03 * (x - 10), y) for x, y in ring(16)]), "not round"),
    (chain([ring(16)[i * 5 % 16] for i in range(16)]), "too long"),
    ([arc(0, 0, 5, 0, 180), line((-5, 0), (5, 0))], "not round"),
    ([arc(0, 0, 5, 0, 180), arc(0, 0, 5, 0, 180, layer="0"),
      arc(0, 2, math.hypot(5, 2), 201.8, 338.2)], "not round"),   # two different radii
])
def test_shapes_that_are_not_holes(entities, reason):
    found = holes_of(entities)
    assert not found.holes, found.holes
    assert any(reason in s.reason for s in found.skipped), found.skipped


def test_lines_drawn_twice_are_reported_once_each():
    found = holes_of(chain(ring(8)) + chain(ring(8)[::-1]))
    one(found)
    assert [s.reason for s in found.skipped] == ["drawn twice"] * 8


def test_a_spur_touching_a_hole_does_not_hide_it():
    corner = ring(16)[0]
    found = holes_of(chain(ring(16)) + [line(corner, (30, 30))])
    one(found)
    assert [s.reason for s in found.skipped] == ["spur leading nowhere, 1 segment(s)"]


def test_outlines_sharing_a_corner_are_reported():
    a = [(0, 0), (4, 0), (4, 4), (0, 4)]
    b = [(4, 4), (8, 4), (8, 8), (4, 8)]
    found = holes_of(chain(a) + chain(b))
    assert not found.holes and "branch" in found.skipped[0].reason


def test_layers_are_joined_separately():
    points = ring(8)
    entities = chain(points)
    entities[0] = line(points[0], points[1], layer="other")
    found = holes_of(entities)
    assert not found.holes and len(found.skipped) == 2


def test_zero_length_and_short_stubs_are_listed():
    found = holes_of([line((0, 0), (0, 0)), line((5, 5), (5.01, 5))])
    assert sorted(s.reason.split(",")[0] for s in found.skipped) == ["open", "zero length"]


def test_hole_order_follows_the_file():
    entities = chain(ring(8, cx=50)) + [[(0, "CIRCLE"), (8, "0"), (10, 0), (20, 0), (40, 1)]] \
        + chain(ring(8, cx=-50))
    assert [round(h.x) for h in holes_of(entities).holes] == [50, 0, -50]


def test_a_few_thousand_segments_are_quick():
    entities = [s for i in range(20) for j in range(15)
                for s in chain(ring(16, r=2, cx=10 * i, cy=10 * j))]
    drawing = parse_dxf(dxf(entities))
    assert len(drawing.edges) == 4800
    start = time.perf_counter()
    found = find_holes(drawing)
    elapsed = time.perf_counter() - start
    print(f"4800 segments: {elapsed:.3f} s")
    assert found.count == 300 and elapsed < 5
