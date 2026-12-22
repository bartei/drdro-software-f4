"""Find drill positions in a DXF drawing.

The operator has a part drawing and wants its hole centres as Plot points.
`read_dxf` reads the drawing without judging it; `find_holes` applies the
operator's choice of units, layers and datum and returns centres in mm.

Invariant: an entity on a chosen layer is either returned as a hole, listed as
a duplicate of one, or listed as skipped with a reason. Nothing is dropped
silently.

A hole is a full CIRCLE, or a closed straight-sided polyline whose vertices are
those of a regular polygon with at least `min_sides` sides. The diameter of a
polygon is that of the circle through its vertices.

Only ASCII DXF model space is read. Block references are not expanded: they are
reported as skipped, so explode them in CAD first.

Pure geometry: no Kivy, no device access.
"""
import cmath
import math
import os
from dataclasses import dataclass

# mm per drawing unit
UNIT_MM = {"in": 25.4, "mm": 1.0, "cm": 10.0, "m": 1000.0}
# $INSUNITS header values we accept
_INSUNITS = {1: "in", 4: "mm", 5: "cm", 6: "m"}

TOLERANCE_MM = 0.01
MIN_SIDES = 12


class DxfError(ValueError):
    """The file cannot be imported at all."""


@dataclass(frozen=True)
class Shape:
    """A circle or polyline candidate, in drawing units, world XY."""
    kind: str                                  # "CIRCLE" or "POLYLINE"
    layer: str
    handle: str
    centre: tuple[float, float] | None = None  # circles
    radius: float = 0.0                        # circles
    vertices: tuple[tuple[float, float], ...] = ()  # closed polylines


@dataclass(frozen=True)
class Skipped:
    kind: str
    layer: str
    handle: str
    reason: str


@dataclass(frozen=True)
class Drawing:
    units: str | None            # from $INSUNITS; None means the operator must choose
    shapes: tuple[Shape, ...]
    skipped: tuple[Skipped, ...]

    @property
    def layers(self) -> list[str]:
        return sorted({e.layer for e in (*self.shapes, *self.skipped)})


@dataclass(frozen=True)
class Hole:
    """Centre relative to the datum, in mm. X right, Y up, as Plot draws it."""
    x: float
    y: float
    diameter: float
    layer: str
    handle: str
    source: str                  # "circle" or "polygon"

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
    shapes, skipped = _read_entities(entities)
    return Drawing(units, tuple(shapes), tuple(skipped))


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
    shapes, skipped = [], []
    records = _split(tags)
    i = 0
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
        try:
            if fields.get(67) == "1":
                raise _Skip("paper space")
            if fields.get(60) == "1":
                raise _Skip("invisible")
            if kind == "CIRCLE":
                shape = _circle(fields, layer, handle)
            elif kind == "LWPOLYLINE":
                shape = _lwpolyline(body, fields, layer, handle)
            elif kind == "POLYLINE":
                shape = _polyline(fields, vertices, layer, handle)
            elif kind == "INSERT":
                raise _Skip("block reference; explode it before import")
            else:
                raise _Skip("not a circle or closed polyline")
        except _Skip as e:
            skipped.append(Skipped(kind, layer, handle, str(e)))
        else:
            shapes.append(shape)
    return shapes, skipped


class _Skip(Exception):
    pass


def _number(fields, code, default=None) -> float:
    value = fields.get(code, default)
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise _Skip(f"missing or bad value for group {code}") from None
    if not math.isfinite(number):
        raise _Skip(f"non-finite value for group {code}")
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


def _circle(fields, layer, handle) -> Shape:
    sign = _x_sign(fields)
    centre = (sign * _number(fields, 10), _number(fields, 20))
    radius = _number(fields, 40)
    if radius <= 0:
        raise _Skip("radius is not positive")
    return Shape("CIRCLE", layer, handle, centre=centre, radius=radius)


def _lwpolyline(body, fields, layer, handle) -> Shape:
    sign = _x_sign(fields)
    xs, ys = [], []
    for code, value in body:
        if code == 10:
            xs.append(sign * _number({10: value}, 10))
        elif code == 20:
            ys.append(_number({20: value}, 20))
        elif code == 42 and _number({42: value}, 42) != 0:
            raise _Skip("polyline has arc segments")
    if len(xs) != len(ys):
        raise _Skip("polyline has unpaired coordinates")
    return _closed(list(zip(xs, ys)), int(_number(fields, 70, 0)), layer, handle)


def _polyline(fields, vertices, layer, handle) -> Shape:
    flags = int(_number(fields, 70, 0))
    if flags & (16 | 64):
        raise _Skip("mesh, not a polyline")
    is_3d = bool(flags & 8)
    sign = 1.0 if is_3d else _x_sign(fields)  # 3D vertices are world coordinates
    points, heights = [], []
    for body in vertices:
        vertex = dict(body)
        if int(_number(vertex, 70, 0)) & 16:  # spline control point, not on the curve
            continue
        if _number(vertex, 42, 0.0) != 0:
            raise _Skip("polyline has arc segments")
        points.append((sign * _number(vertex, 10), _number(vertex, 20)))
        heights.append(_number(vertex, 30, 0.0))
    if is_3d and heights and max(heights) - min(heights) > 1e-6:
        raise _Skip("not in the XY plane")
    return _closed(points, flags, layer, handle)


def _closed(points, flags, layer, handle) -> Shape:
    repeated = len(points) > 1 and math.dist(points[0], points[-1]) <= 1e-9
    if repeated:
        points = points[:-1]
    if not (flags & 1 or repeated):
        raise _Skip("polyline is not closed")
    return Shape("POLYLINE", layer, handle, vertices=tuple(points))


# ---------------------------------------------------------------- geometry

def regular_polygon(vertices, tolerance: float) -> tuple[tuple[float, float], float] | None:
    """Return (centre, circumradius) if every vertex lies within `tolerance`
    of the matching vertex of one regular polygon, else None.

    Comparing against an ideal polygon checks radius, spacing and vertex order
    together. Stars, rectangles, ovals and doubled outlines all fail.
    """
    n = len(vertices)
    if n < 3:
        return None
    points = [complex(*p) for p in vertices]
    centre = sum(points) / n
    spokes = [p - centre for p in points]
    for direction in (1, -1):
        turns = [cmath.exp(direction * 2j * math.pi * k / n) for k in range(n)]
        first = sum(s / t for s, t in zip(spokes, turns)) / n
        radius = abs(first)
        if radius > tolerance and all(abs(s - first * t) <= tolerance
                                      for s, t in zip(spokes, turns)):
            return (centre.real, centre.imag), radius
    return None


def find_holes(drawing: Drawing, units: str | None = None, layers=None,
               datum: tuple[float, float] = (0.0, 0.0),
               tolerance: float = TOLERANCE_MM, min_sides: int = MIN_SIDES) -> HoleSet:
    """Select holes and convert them to mm.

    units   overrides the drawing's own; required if the drawing states none.
    layers  names to import; None means all.
    datum   the drawing point, in mm, that becomes (0, 0).
    """
    units = units or drawing.units
    if units not in UNIT_MM:
        raise DxfError("Drawing units unknown; choose in, mm, cm or m")
    scale = UNIT_MM[units]
    chosen = None if layers is None else set(layers)

    holes, duplicates = [], []
    skipped = [s for s in drawing.skipped if chosen is None or s.layer in chosen]
    for shape in drawing.shapes:
        if chosen is not None and shape.layer not in chosen:
            continue

        def skip(reason):
            skipped.append(Skipped(shape.kind, shape.layer, shape.handle, reason))

        if shape.kind == "CIRCLE":
            centre = (shape.centre[0] * scale, shape.centre[1] * scale)
            radius = shape.radius * scale
            source = "circle"
        else:
            sides = len(shape.vertices)
            if sides < min_sides:
                skip(f"polygon has {sides} sides; needs {min_sides}")
                continue
            points = [(x * scale, y * scale) for x, y in shape.vertices]
            # A small polygon must not pass just because it is small.
            size = max(math.dist(points[0], p) for p in points)
            found = regular_polygon(points, min(tolerance, 0.005 * size))
            if found is None:
                skip("not a regular polygon")
                continue
            centre, radius = found
            source = "polygon"

        hole = Hole(centre[0] - datum[0], centre[1] - datum[1], 2 * radius,
                    shape.layer, shape.handle, source)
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
