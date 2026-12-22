"""Join loose lines and arcs into loops, and say which loops are circles.

Many drawings have no CIRCLE entities: a hole is eight LINEs, or two ARCs, in
any order and direction, with ends that only nearly meet. Circles are judged
only after joining.

1. `join`: drop segments drawn twice, merge ends that coincide, then close the
   gaps between ends still loose, nearest pair first, up to the join tolerance.
   A tight fit always wins over a generous tolerance, and an end that already
   meets another is never moved. The result does not depend on the order or
   direction in which the segments were drawn.
2. `circle_of`: reject by bounding box, then require every point on one circle,
   no straight side wider than a `min_sides` polygon's, and one turn around.

Every segment given to `join` comes back in exactly one loop or one reject.
All lengths are mm. Pure geometry.
"""
import math
from collections import defaultdict
from dataclasses import dataclass, replace

# Ends closer than this were written as the same point.
EXACT_MM = 1e-6
# Lines further apart than this are two lines, however wide gaps may be closed.
SAME_MM = 0.05
TURN = 2 * math.pi
# A polygon of 8 or more sides fills a box at least this close to square.
BOX_SLACK = 0.1


@dataclass(frozen=True)
class Edge:
    """A straight segment, or an arc when `centre` is set."""
    p0: tuple[float, float]
    p1: tuple[float, float]
    centre: tuple[float, float] | None = None
    radius: float = 0.0
    sweep: float = 0.0           # radians from p0 to p1, counterclockwise positive
    kind: str = "LINE"
    layer: str = "0"
    handle: str = ""
    order: int = 0               # position in the file

    @property
    def length(self) -> float:
        if self.centre is None:
            return math.dist(self.p0, self.p1)
        return self.radius * abs(self.sweep)

    def scaled(self, k: float) -> "Edge":
        def at(p):
            return None if p is None else (p[0] * k, p[1] * k)
        return replace(self, p0=at(self.p0), p1=at(self.p1), centre=at(self.centre),
                       radius=self.radius * k)

    def point(self, t: float) -> tuple[float, float]:
        """The point a fraction `t` of the way from p0 to p1."""
        if self.centre is None:
            return (self.p0[0] + t * (self.p1[0] - self.p0[0]),
                    self.p0[1] + t * (self.p1[1] - self.p0[1]))
        a = _angle(self.centre, self.p0) + t * self.sweep
        return (self.centre[0] + self.radius * math.cos(a),
                self.centre[1] + self.radius * math.sin(a))


def arc(centre, radius: float, start: float, sweep: float, **kw) -> Edge:
    def at(a):
        return centre[0] + radius * math.cos(a), centre[1] + radius * math.sin(a)
    return Edge(at(start), at(start + sweep), centre, radius, sweep, **kw)


def bulge_edge(p0, p1, bulge: float, **kw) -> Edge:
    """A polyline segment; `bulge` is tan(sweep / 4), zero for a straight one."""
    chord = math.dist(p0, p1)
    if bulge == 0 or chord == 0:
        return Edge(p0, p1, **kw)
    # Distance of the centre from the chord, to its left, as a fraction of the chord.
    off = (1 - bulge * bulge) / (4 * bulge)
    centre = ((p0[0] + p1[0]) / 2 - off * (p1[1] - p0[1]),
              (p0[1] + p1[1]) / 2 + off * (p1[0] - p0[0]))
    radius = chord * (1 + bulge * bulge) / (4 * abs(bulge))
    return Edge(p0, p1, centre, radius, 4 * math.atan(bulge), **kw)


def _angle(centre, p) -> float:
    return math.atan2(p[1] - centre[1], p[0] - centre[0])


def _wrap(a: float) -> float:
    return math.remainder(a, TURN)


# ---------------------------------------------------------------- joining

@dataclass(frozen=True)
class Loop:
    path: tuple[tuple[Edge, bool], ...]  # edges in walking order; True = walked p1 to p0
    gap: float                           # widest gap closed to make it

    @property
    def edges(self) -> list[Edge]:
        return [e for e, _ in self.path]


@dataclass(frozen=True)
class Reject:
    edges: tuple[Edge, ...]
    reason: str                          # "{}" marks where each of `lengths` goes
    lengths: tuple[float, ...] = ()
    kind: str = "CHAIN"


class _Grid:
    """Points by cell, so that neighbours are found without comparing all pairs."""

    def __init__(self, reach: float):
        self.cell = max(reach, EXACT_MM)
        self.cells = defaultdict(list)

    def _key(self, p):
        return math.floor(p[0] / self.cell), math.floor(p[1] / self.cell)

    def add(self, p, item):
        self.cells[self._key(p)].append(item)

    def near(self, p):
        """Everything within `reach` of p, and some things further away."""
        cx, cy = self._key(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                yield from self.cells.get((cx + dx, cy + dy), ())


class _Sets:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def _same(a: Edge, b: Edge, tolerance: float) -> bool:
    reach = max(EXACT_MM, min(tolerance, SAME_MM, a.length / 4, b.length / 4))
    ends = ((math.dist(a.p0, b.p0) <= reach and math.dist(a.p1, b.p1) <= reach)
            or (math.dist(a.p0, b.p1) <= reach and math.dist(a.p1, b.p0) <= reach))
    return ends and math.dist(a.point(0.5), b.point(0.5)) <= reach


def _unrepeated(edges, tolerance):
    kept, rejects = [], []
    grid = _Grid(min(tolerance, SAME_MM))
    for e in sorted(edges, key=lambda e: e.order):
        middle = e.point(0.5)
        if e.length <= EXACT_MM:
            rejects.append(Reject((e,), "zero length", kind=e.kind))
        elif any(_same(e, other, tolerance) for other in grid.near(middle)):
            rejects.append(Reject((e,), "drawn twice", kind=e.kind))
        else:
            kept.append(e)
            grid.add(middle, e)
    return kept, rejects


def _nodes(edges, tolerance):
    """Return (node of each end, node positions, widest gap closed at each node).

    End 2i is edges[i].p0 and end 2i+1 is edges[i].p1.
    """
    ends = [p for e in edges for p in (e.p0, e.p1)]
    sets = _Sets(len(ends))

    grid = _Grid(EXACT_MM)
    for i, p in enumerate(ends):
        for j in grid.near(p):
            if math.dist(p, ends[j]) <= EXACT_MM:
                sets.union(i, j)
        grid.add(p, i)

    members = defaultdict(list)
    for i in range(len(ends)):
        members[sets.find(i)].append(i)
    loose = [m[0] for m in members.values() if len(m) == 1]

    grid = _Grid(tolerance)
    pairs = []
    for i in loose:
        for j in grid.near(ends[i]):
            gap = math.dist(ends[i], ends[j])
            # A short straight stub must not be folded onto itself.
            stub = i // 2 == j // 2 and edges[i // 2].centre is None
            if gap <= tolerance and not stub:
                pairs.append((gap, *sorted((ends[i], ends[j])), i, j))
        grid.add(ends[i], i)

    gaps = {}
    free = set(loose)
    for gap, _, _, i, j in sorted(pairs):
        if i in free and j in free:
            free -= {i, j}
            sets.union(i, j)
            gaps[sets.find(i)] = gap

    node = [sets.find(i) for i in range(len(ends))]
    positions = {}
    for i, n in enumerate(node):
        positions.setdefault(n, []).append(ends[i])
    positions = {n: (sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps))
                 for n, ps in positions.items()}
    return node, positions, gaps


def _components(ids, node):
    """Group edge indices that share a node."""
    sets = _Sets(len(node))
    for i in ids:
        sets.union(node[2 * i], node[2 * i + 1])
    out = defaultdict(list)
    for i in ids:
        out[sets.find(node[2 * i])].append(i)
    return list(out.values())


def _adjacent(ids, node):
    """node -> [edge index, ...], a self-loop listed twice."""
    at = defaultdict(list)
    for i in ids:
        at[node[2 * i]].append(i)
        at[node[2 * i + 1]].append(i)
    return at


def _walk(ids, node, edges, gaps) -> Loop:
    at = _adjacent(ids, node)
    path, used = [], set()
    i = min(ids, key=lambda k: edges[k].order)
    here = node[2 * i]
    gap = 0.0
    while i is not None:
        used.add(i)
        backwards = node[2 * i] != here
        path.append((edges[i], backwards))
        here = node[2 * i] if backwards else node[2 * i + 1]
        gap = max(gap, gaps.get(here, 0.0))
        i = next((k for k in at[here] if k not in used), None)
    return Loop(tuple(path), gap)


def join(edges, tolerance: float) -> tuple[list[Loop], list[Reject]]:
    edges, rejects = _unrepeated(edges, tolerance)
    node, positions, gaps = _nodes(edges, tolerance)
    loops = []

    def all_of(ids):
        return tuple(edges[i] for i in ids)

    def near(n):
        return positions[n]

    for ids in _components(range(len(edges)), node):
        at = _adjacent(ids, node)
        ends = sorted((n for n, k in at.items() if len(k) == 1), key=near)
        branched = any(len(k) > 2 for k in at.values())
        if not ends and not branched:
            loops.append(_walk(ids, node, edges, gaps))
        elif not branched:
            a, b = near(ends[0]), near(ends[1])
            rejects.append(Reject(
                all_of(ids), f"open, {len(ids)} segment(s): ends {{}} apart, one at X {{}} Y {{}}",
                (math.dist(a, b), *a)))
        else:
            # Trim spurs (a centre line touching a hole, say), then look again.
            left = set(ids)
            stack = list(ends)
            while stack:
                n = stack.pop()
                live = [i for i in at[n] if i in left]
                if len(live) == 1:
                    i = live[0]
                    left.remove(i)
                    stack += [node[2 * i], node[2 * i + 1]]
            spurs = [i for i in ids if i not in left]
            if spurs:
                rejects.append(Reject(all_of(spurs), f"spur leading nowhere, {len(spurs)} segment(s)"))
            for part in _components(sorted(left), node):
                if all(len(k) == 2 for k in _adjacent(part, node).values()):
                    loops.append(_walk(part, node, edges, gaps))
                else:
                    rejects.append(Reject(
                        all_of(part), f"{len(part)} segments branch; no single outline"))
    return loops, rejects


# ---------------------------------------------------------------- circles

class NotCircle(Exception):
    def __init__(self, reason: str, lengths: tuple[float, ...] = ()):
        super().__init__(reason)
        self.reason, self.lengths = reason, lengths


def _extent(loop: Loop) -> tuple[float, float]:
    points = []
    for e in loop.edges:
        points += [e.p0, e.p1]
        if e.centre is None:
            continue
        start = _angle(e.centre, e.p0)
        for quarter in range(4):
            a = quarter * math.pi / 2
            if ((a - start) * math.copysign(1, e.sweep)) % TURN <= abs(e.sweep):
                points.append((e.centre[0] + e.radius * math.cos(a),
                               e.centre[1] + e.radius * math.sin(a)))
    return (max(p[0] for p in points) - min(p[0] for p in points),
            max(p[1] for p in points) - min(p[1] for p in points))


def _fit(points):
    """Least-squares circle (centre, radius), or None for a line or a point."""
    n = len(points)
    mx = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    shifted = [(x - mx, y - my) for x, y in points]
    suu = sum(u * u for u, _ in shifted)
    svv = sum(v * v for _, v in shifted)
    suv = sum(u * v for u, v in shifted)
    det = suu * svv - suv * suv
    if det <= 1e-9 * (suu + svv) ** 2:
        return None
    a = sum(u * (u * u + v * v) for u, v in shifted) / 2
    b = sum(v * (u * u + v * v) for u, v in shifted) / 2
    uc, vc = (a * svv - b * suv) / det, (b * suu - a * suv) / det
    return (mx + uc, my + vc), math.sqrt(uc * uc + vc * vc + (suu + svv) / n)


def circle_of(loop: Loop, tolerance: float, min_sides: int):
    """Return ((x, y), radius) or raise NotCircle with why not.

    A polygon's radius is that of the circle through its corners.
    """
    edges = loop.edges
    straight = all(e.centre is None for e in edges)
    if straight and len(edges) < min_sides:
        raise NotCircle(f"polygon has {len(edges)} sides; needs {min_sides}")

    width, height = _extent(loop)
    box = NotCircle(f"not round, {len(edges)} segments in a {{}} × {{}} box", (width, height))
    if abs(width - height) > BOX_SLACK * max(width, height):
        raise box
    points = [e.point(t) for e in edges
              for t in ((0, 1) if e.centre is None else (0, 0.25, 0.5, 0.75, 1))]
    fitted = _fit(points)
    if fitted is None:
        raise box
    centre, radius = fitted
    # Closed gaps may leave ends that far off; small holes are held tighter.
    slack = min(tolerance + loop.gap, 0.01 * radius)
    if any(abs(math.dist(p, centre) - radius) > slack for p in points):
        raise box
    if any(e.centre is not None and
           (math.dist(e.centre, centre) > 2 * slack or abs(e.radius - radius) > 2 * slack)
           for e in edges):
        raise box

    turned = 0.0
    steps = []
    widest = TURN / min_sides + 2 * slack / radius
    previous = None
    for e, backwards in (*loop.path, loop.path[0]):
        first, last = (e.p1, e.p0) if backwards else (e.p0, e.p1)
        if previous is not None:
            turned += _wrap(_angle(centre, first) - previous)
        if len(steps) == len(loop.path):   # back at the start
            break
        if e.centre is None:
            step = _wrap(_angle(centre, last) - _angle(centre, first))
            if abs(step) > widest:
                raise NotCircle(f"has a straight side too long for a {min_sides}-sided circle")
        else:
            step = -e.sweep if backwards else e.sweep
        steps.append(step)
        turned += step
        previous = _angle(centre, last)
    way = math.copysign(1, turned)
    if abs(abs(turned) - TURN) > 0.1 or any(s * way < -2 * slack / radius for s in steps):
        raise NotCircle("does not go once around a circle")
    return centre, radius
