"""Find drill positions in a DXF drawing.

The operator has a part drawing and wants its hole centres as Plot points.
`read_dxf` reads the drawing without judging it; `find_holes` applies the
operator's choice of units, layers and datum and returns centres in mm.

Invariant: an entity on a chosen layer is either part of a hole, listed as a
duplicate, or listed as skipped with a reason. Nothing is dropped silently.

A hole is a full CIRCLE, or a closed outline that `dxf_loops` finds to be a
circle: a closed polyline, or loose LINEs, ARCs and open polylines joined end
to end. Outlines are joined within a layer. Straight sides count as a circle
from `min_sides` sides up, and the diameter is that through the corners.

Only ASCII DXF model space is read. Block references are not expanded: they are
reported as skipped, so explode them in CAD first.

Pure geometry: no Kivy, no device access.
"""
import math
import os
from dataclasses import dataclass

from dro.utils.dxf_loops import Edge, Loop, NotCircle, arc, bulge_edge, circle_of, join

# mm per drawing unit
UNIT_MM = {"in": 25.4, "mm": 1.0, "cm": 10.0, "m": 1000.0}
# $INSUNITS header values we accept
_INSUNITS = {1: "in", 4: "mm", 5: "cm", 6: "m"}

TOLERANCE_MM = 0.01
MIN_SIDES = 8
# Gaps between drawn ends that are closed when joining loose segments.
JOIN_MM = 0.05


class DxfError(ValueError):
    """The file cannot be imported at all."""


@dataclass(frozen=True)
class Shape:
    """A circle or closed polyline, in drawing units, world XY."""
    kind: str                                  # "CIRCLE", "LWPOLYLINE" or "POLYLINE"
    layer: str
    handle: str
    centre: tuple[float, float] | None = None  # circles
    radius: float = 0.0                        # circles
    edges: tuple[Edge, ...] = ()               # closed polylines
    order: int = 0                             # position in the file


@dataclass(frozen=True)
class Skipped:
    kind: str
    layer: str
    handle: str
    reason: str                  # "{}" marks where each of `lengths` (mm) goes
    lengths: tuple[float, ...] = ()


@dataclass(frozen=True)
class Drawing:
    units: str | None            # from $INSUNITS; None means the operator must choose
    shapes: tuple[Shape, ...]
    skipped: tuple[Skipped, ...]
    edges: tuple[Edge, ...] = ()  # loose segments, to be joined

    @property
    def layers(self) -> list[str]:
        return sorted({e.layer for e in (*self.shapes, *self.edges, *self.skipped)})


@dataclass(frozen=True)
class Hole:
    """Centre relative to the datum, in mm. X right, Y up, as Plot draws it."""
    x: float
    y: float
    diameter: float
    layer: str
    handle: str
    source: str                  # "circle", "polygon" or "arcs"

    @property
    def point(self) -> tuple[float, float]:
        return self.x, self.y


@dataclass(frozen=True)
class Duplicate:
    hole: Hole                   # the one left out
    of: Hole                     # the one kept


@dataclass(frozen=True)
class HoleSet:
    holes: tuple[Hole, ...]      # file order
    duplicates: tuple[Duplicate, ...]
    skipped: tuple[Skipped, ...]

    @property
    def count(self) -> int:
        return len(self.holes)


@dataclass(frozen=True)
class SizeGroup:
    diameter: float              # smallest in the group, mm
    holes: tuple[Hole, ...]

    @property
    def points(self) -> list[tuple[float, float]]:
        return [h.point for h in self.holes]


# ---------------------------------------------------------------- reading

def read_dxf(path: str | os.PathLike) -> Drawing:
    with open(path, "rb") as f:
        return parse_dxf(f.read())


def parse_dxf(data: bytes) -> Drawing:
    if data.startswith(b"AutoCAD Binary DXF"):
        raise DxfError("Binary DXF is not supported; save as ASCII DXF")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    tags = _tags(text)
    units = None
    entities = None
    i = 0
    while i < len(tags):
        if tags[i] == (0, "SECTION") and i + 1 < len(tags):
            name = tags[i + 1][1]
            end = i + 2
            while end < len(tags) and tags[end] != (0, "ENDSEC"):
                end += 1
            if end == len(tags):
                raise DxfError(f"Truncated file: {name} section has no end")
            if name == "HEADER":
                units = _header_units(tags[i + 2:end])
            elif name == "ENTITIES":
                entities = tags[i + 2:end]
            i = end
        i += 1
    if entities is None:
        raise DxfError("No ENTITIES section; is this an ASCII DXF file?")
    shapes, skipped, edges = _read_entities(entities)
    return Drawing(units, tuple(shapes), tuple(skipped), tuple(edges))


def _tags(text: str) -> list[tuple[int, str]]:
    """A DXF file is pairs of lines: a group code, then its value."""
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    tags = []
    for n in range(0, len(lines) - 1, 2):
        try:
            code = int(lines[n])
        except ValueError:
            raise DxfError(f"Line {n + 1}: expected a group code") from None
        tags.append((code, lines[n + 1].strip()))
    return tags


def _header_units(tags) -> str | None:
    for i, tag in enumerate(tags[:-1]):
        if tag == (9, "$INSUNITS"):
            try:
                return _INSUNITS.get(int(tags[i + 1][1]))
            except ValueError:
                return None
    return None


def _split(tags):
    """Cut the tag list at each code 0 into (type, tags) records."""
    records = []
    for code, value in tags:
        if code == 0:
            records.append((value, []))
        elif records:
            records[-1][1].append((code, value))
    return records


def _read_entities(tags):
    shapes, skipped, edges = [], [], []
    records = _split(tags)
    i = 0
    order = 0
    while i < len(records):
        kind, body = records[i]
        i += 1
        vertices = []
        if kind == "POLYLINE":
            while i < len(records) and records[i][0] == "VERTEX":
                vertices.append(records[i][1])
                i += 1
        if kind in ("SEQEND", "VERTEX", "ATTRIB"):  # parts of a parent entity
            continue
        fields = dict(body)
        layer = fields.get(8, "0")
        handle = fields.get(5, "")
        order += 1
        about = {"kind": kind, "layer": layer, "handle": handle, "order": order}
        try:
            if fields.get(67) == "1":
                raise _Skip("paper space")
            if fields.get(60) == "1":
                raise _Skip("invisible")
            if kind == "CIRCLE":
                shapes.append(_circle(fields, about))
                continue
            if kind == "LINE":
                edges.append(Edge((_number(fields, 10), _number(fields, 20)),
                                  (_number(fields, 11), _number(fields, 21)), **about))
                continue
            if kind == "ARC":
                edges.append(_arc(fields, about))
                continue
            if kind == "LWPOLYLINE":
                closed, parts = _lwpolyline(body, fields, about)
            elif kind == "POLYLINE":
                closed, parts = _polyline(fields, vertices, about)
            elif kind == "INSERT":
                raise _Skip("block reference; explode it before import")
            else:
                raise _Skip("not a line, arc, circle or polyline")
            if not parts:
                raise _Skip("has no segments")
        except _Skip as e:
            skipped.append(Skipped(kind, layer, handle, str(e)))
        else:
            if closed:
                shapes.append(Shape(edges=parts, **about))
            else:
                edges.extend(parts)
    return shapes, skipped, edges


class _Skip(Exception):
    pass


NUMBER_LIMIT = 1e9     # no drawing for this machine is near it, in any unit


def _number(fields, code, default=None) -> float:
    value = fields.get(code, default)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise _Skip(f"missing or bad value for group {code}") from None
    if not math.isfinite(number):
        raise _Skip(f"non-finite value for group {code}")
    if abs(number) > NUMBER_LIMIT:
        # finite here, but infinite once scaled or combined
        raise _Skip(f"value out of range for group {code}")
    return number


def _x_sign(fields) -> float:
    """World X direction of the entity's own X axis.

    CAD mirroring leaves entities with extrusion (0, 0, -1); their stored X is
    negated. Any other direction is a tilted plane, which we do not project.
    """
    nx = _number(fields, 210, 0.0)
    ny = _number(fields, 220, 0.0)
    nz = _number(fields, 230, 1.0)
    length = math.hypot(nx, ny, nz)
    if length == 0 or math.hypot(nx, ny) > 1e-6 * length:
        raise _Skip("not in the XY plane")
    return math.copysign(1.0, nz)


def _circle(fields, about) -> Shape:
    sign = _x_sign(fields)
    centre = (sign * _number(fields, 10), _number(fields, 20))
    return Shape(centre=centre, radius=_radius(fields), **about)


def _radius(fields) -> float:
    radius = _number(fields, 40)
    if radius <= 0:
        raise _Skip("radius is not positive")
    return radius


def _arc(fields, about) -> Edge:
    sign = _x_sign(fields)
    centre = (sign * _number(fields, 10), _number(fields, 20))
    start, end = _number(fields, 50), _number(fields, 51)
    sweep = math.radians((end - start) % 360 or 360)
    start = math.radians(start)
    if sign < 0:  # mirrored: the same arc runs clockwise from the reflected angle
        start, sweep = math.pi - start, -sweep
    return arc(centre, _radius(fields), start, sweep, **about)


def _lwpolyline(body, fields, about):
    sign = _x_sign(fields)
    vertices = []  # [x, y, bulge]
    for code, value in body:
        if code == 10:
            vertices.append([sign * _number({10: value}, 10), None, 0.0])
        elif code == 20 and vertices:
            vertices[-1][1] = _number({20: value}, 20)
        elif code == 42 and vertices:
            vertices[-1][2] = sign * _number({42: value}, 42)
    if any(v[1] is None for v in vertices):
        raise _Skip("polyline has unpaired coordinates")
    return _outline(vertices, int(_number(fields, 70, 0)), about)


def _polyline(fields, records, about):
    flags = int(_number(fields, 70, 0))
    if flags & (16 | 64):
        raise _Skip("mesh, not a polyline")
    is_3d = bool(flags & 8)
    sign = 1.0 if is_3d else _x_sign(fields)  # 3D vertices are world coordinates
    vertices, heights = [], []
    for body in records:
        vertex = dict(body)
        if int(_number(vertex, 70, 0)) & 16:  # spline control point, not on the curve
            continue
        vertices.append((sign * _number(vertex, 10), _number(vertex, 20),
                         0.0 if is_3d else sign * _number(vertex, 42, 0.0)))
        heights.append(_number(vertex, 30, 0.0))
    if is_3d and heights and max(heights) - min(heights) > 1e-6:
        raise _Skip("not in the XY plane")
    return _outline(vertices, flags, about)


def _outline(vertices, flags, about):
    """(closed, segments) of a polyline given as (x, y, bulge) vertices."""
    points = [(v[0], v[1]) for v in vertices]
    closed = bool(flags & 1)
    repeated = len(points) > 1 and math.dist(points[0], points[-1]) <= 1e-9
    following = points[1:] + (points[:1] if closed and not repeated else [])
    parts = tuple(bulge_edge(a, b, v[2], **about)
                  for a, b, v in zip(points, following, vertices) if math.dist(a, b) > 1e-9)
    return closed or repeated, parts


# ---------------------------------------------------------------- geometry

def find_holes(drawing: Drawing, units: str | None = None, layers=None,
               datum: tuple[float, float] = (0.0, 0.0),
               tolerance: float = TOLERANCE_MM, min_sides: int = MIN_SIDES,
               join_tolerance: float = JOIN_MM) -> HoleSet:
    """Select holes and convert them to mm.

    units           overrides the drawing's own; required if the drawing states none.
    layers          names to import; None means all.
    datum           the drawing point, in mm, that becomes (0, 0).
    tolerance       how exactly a circle, or a duplicate, must match, mm.
    join_tolerance  widest gap between drawn ends that is closed, mm.
    """
    units = units or drawing.units
    if units not in UNIT_MM:
        raise DxfError("Drawing units unknown; choose in, mm, cm or m")
    scale = UNIT_MM[units]
    chosen = None if layers is None else set(layers)

    def wanted(item):
        return chosen is None or item.layer in chosen

    skipped = [s for s in drawing.skipped if wanted(s)]
    found = []  # (file order, x, y, radius, layer, handle, source)

    def judge(loop, kind):
        """A closed outline is a hole, or is listed with why not."""
        first = loop.edges[0]
        try:
            centre, radius = circle_of(loop, tolerance, min_sides)
        except NotCircle as e:
            skipped.append(Skipped(kind, first.layer, first.handle, e.reason, e.lengths))
            return
        source = "polygon" if all(e.centre is None for e in loop.edges) else "arcs"
        found.append((min(e.order for e in loop.edges), *centre, radius,
                      first.layer, first.handle, source))

    for shape in filter(wanted, drawing.shapes):
        if shape.kind == "CIRCLE":
            found.append((shape.order, shape.centre[0] * scale, shape.centre[1] * scale,
                          shape.radius * scale, shape.layer, shape.handle, "circle"))
            continue
        # A closed polyline is its own outline; its corners already meet.
        parts = [e.scaled(scale) for e in shape.edges]
        judge(Loop(tuple((e, False) for e in parts), 0.0), shape.kind)

    by_layer: dict[str, list[Edge]] = {}
    for edge in filter(wanted, drawing.edges):
        by_layer.setdefault(edge.layer, []).append(edge.scaled(scale))
    for layer, edges in by_layer.items():
        loops, rejects = join(edges, join_tolerance)
        for loop in loops:
            judge(loop, "LOOP")
        for r in rejects:
            first = min(r.edges, key=lambda e: e.order)
            lengths = r.lengths
            if len(lengths) == 3:  # gap, then a position to find it by
                lengths = (lengths[0], lengths[1] - datum[0], lengths[2] - datum[1])
            skipped.append(Skipped(r.kind, layer, first.handle, r.reason, lengths))

    holes, duplicates = [], []
    for _, x, y, radius, layer, handle, source in sorted(found, key=lambda f: f[0]):
        hole = Hole(x - datum[0], y - datum[1], 2 * radius, layer, handle, source)
        # Same place and size is one drilling operation. Same place with a
        # different size (counterbore) is two, and both are kept.
        first = next((h for h in holes
                      if math.dist(h.point, hole.point) <= tolerance
                      and abs(h.diameter - hole.diameter) <= tolerance), None)
        if first is None:
            holes.append(hole)
        else:
            duplicates.append(Duplicate(hole, first))
    return HoleSet(tuple(holes), tuple(duplicates), tuple(skipped))


def group_by_diameter(holes, tolerance: float = TOLERANCE_MM) -> list[SizeGroup]:
    """One group per tool, smallest first; holes keep their file order.

    Each group spans at most `tolerance` from its smallest member, so a run of
    slightly different sizes cannot chain into one group.
    """
    ordered = sorted(range(len(holes)), key=lambda i: holes[i].diameter)
    groups: list[list[int]] = []
    for i in ordered:
        if groups and holes[i].diameter - holes[groups[-1][0]].diameter <= tolerance:
            groups[-1].append(i)
        else:
            groups.append([i])
    return [SizeGroup(holes[g[0]].diameter, tuple(holes[i] for i in sorted(g)))
            for g in groups]
