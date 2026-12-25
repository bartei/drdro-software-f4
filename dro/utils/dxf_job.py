"""An accepted DXF import, as the operator drills it.

With more than one size, the first tab, "All", holds every hole, grouped by size.
The others hold one size each, so one tool finishes before the next is fitted.
Each tab keeps its own drilling order and selected hole.

Invariant: a mark belongs to a hole, not to a tab or a position in a list. A hole
marked in one tab is marked in every tab that shows it, in any order.

Session only and pure: no Kivy, no device access.
"""
import math

from dro.utils.dxf_holes import TOLERANCE_MM, HoleSet, group_by_diameter

# Duplicates and skipped groups listed before the rest are only counted.
REPORT_LINES = 50


class SizeTab:
    def __init__(self, diameter: float | None, holes, done: set):
        self.diameter = diameter          # mm; None for the "All" tab
        self.holes = list(holes)          # drilling order
        self.done = done                  # marked holes, shared by all tabs
        self.selected = 0

    @property
    def completed(self) -> set[int]:
        """Indices into `holes` of the marked ones."""
        return {i for i, hole in enumerate(self.holes) if hole in self.done}

    @completed.setter
    def completed(self, indices):
        """Set the marks of this tab's holes; other holes keep theirs."""
        self.done.difference_update(self.holes)
        self.done.update(self.holes[i] for i in indices)

    @property
    def points(self) -> list[tuple[float, float]]:
        return [h.point for h in self.holes]

    def reorder(self, order):
        """`order` lists the current indices in their new drilling sequence."""
        if sorted(order) != list(range(len(self.holes))):
            raise ValueError("order must name every hole once")
        place = {old: new for new, old in enumerate(order)}
        self.holes = [self.holes[i] for i in order]
        self.selected = place.get(self.selected, 0)


class DxfJob:
    def __init__(self, name: str, found: HoleSet):
        if not found.holes:
            raise ValueError("no holes to import")
        self.name = name
        self.done: set = set()
        groups = group_by_diameter(found.holes)
        self.tabs = [SizeTab(g.diameter, g.holes, self.done) for g in groups]
        if len(groups) > 1:
            every = [hole for g in groups for hole in g.holes]
            self.tabs.insert(0, SizeTab(None, every, self.done))
        self.current = 0

    @property
    def tab(self) -> SizeTab:
        return self.tabs[self.current]

    @property
    def marks(self) -> int:
        return len(self.done)

    def clear_marks(self):
        self.done.clear()

    def new_part(self):
        """The same drawing again: no marks, first tab, first hole."""
        self.clear_marks()
        for tab in self.tabs:
            tab.selected = 0
        self.current = 0


def ordered(count: int, picked) -> list[int]:
    """Tapped holes first, in tap order; the others keep their order after them."""
    picked = list(dict.fromkeys(picked))
    return picked + [i for i in range(count) if i not in picked]


def closest(here, there) -> tuple:
    """Rank the next hole by straight-line distance."""
    return (round(math.dist(here, there), 6),)


def same_axis(here, there) -> tuple:
    """Rank the next hole to move one axis only: first hold X, then hold Y;
    the nearer of equals wins."""
    return (abs(there[0] - here[0]) > TOLERANCE_MM,
            abs(there[1] - here[1]) > TOLERANCE_MM,
            *closest(here, there))


def path(points, rank, picked=(), groups=None) -> list[int]:
    """Greedy drilling order: from each hole go to the best ranked one left.

    It continues from the last of the `picked` holes, or starts at the hole
    nearest the datum. With `groups` (one tool number per point) a tool's holes
    are finished before the next tool's. Greedy, so not the shortest route.
    """
    order = list(dict.fromkeys(picked))
    left = [i for i in range(len(points)) if i not in order]
    while left:
        choices = left
        if groups:
            tool = groups[order[-1]] if order else None
            if all(groups[i] != tool for i in left):
                tool = min(groups[i] for i in left)
            choices = [i for i in left if groups[i] == tool]
        here = points[order[-1]] if order else (0.0, 0.0)
        by = rank if order else closest
        best = min(choices, key=lambda i: (by(here, points[i]), i))
        order.append(best)
        left.remove(best)
    return order


# ---------------------------------------------------------------- review text

def length_text(mm: float, factor, unit: str) -> str:
    """A stored mm length in the display unit ("MM" or "IN")."""
    places = 3 if unit == "MM" else 4
    return f"{mm * float(factor):.{places}f}"


def plural(count: int, word: str, words: str | None = None) -> str:
    return f"{count} {word if count == 1 else words or word + 's'}"


def summary(found: HoleSet) -> str:
    sizes = len(group_by_diameter(found.holes))
    return (f"{plural(found.count, 'hole')} in {plural(sizes, 'size')}\n"
            f"{plural(len(found.duplicates), 'duplicate')} left out, "
            f"{plural(len(found.skipped), 'entity', 'entities')} skipped")


def report(found: HoleSet, factor, unit: str) -> str:
    """Everything that will not be imported, and the sizes that will.

    A real drawing has hundreds of lines and arcs, so skipped entities are
    counted by kind, layer and reason.
    """
    def size(mm):
        return length_text(mm, factor, unit)

    name = "mm" if unit == "MM" else "in"
    lines = ["Sizes"]
    lines += [f"  Ø{size(g.diameter)} {name}: {plural(len(g.holes), 'hole')}"
              for g in group_by_diameter(found.holes)] or ["  none"]

    lines.append("Duplicates left out")
    lines += [f"  Ø{size(d.hole.diameter)} at X {size(d.hole.x)} Y {size(d.hole.y)}"
              f" (layer {d.hole.layer}, #{d.hole.handle or '?'})"
              for d in found.duplicates[:REPORT_LINES]] or ["  none"]
    if len(found.duplicates) > REPORT_LINES:
        lines.append(f"  and {len(found.duplicates) - REPORT_LINES} more")

    groups: dict[tuple[str, str, str], int] = {}
    for s in found.skipped:
        reason = s.reason
        if s.lengths:
            reason = reason.format(*(f"{size(v)} {name}" for v in s.lengths))
        key = (s.kind, s.layer, reason)
        groups[key] = groups.get(key, 0) + 1
    lines.append("Skipped")
    lines += [f"  {count} × {kind} on {layer}: {reason}"
              for (kind, layer, reason), count in list(groups.items())[:REPORT_LINES]] or ["  none"]
    if len(groups) > REPORT_LINES:
        lines.append(f"  and {len(groups) - REPORT_LINES} more groups")
    return "\n".join(lines)
