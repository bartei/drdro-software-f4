"""An accepted DXF import, as the operator drills it.

Holes are split into one tab per size, so one tool finishes before the next is
fitted. Each tab keeps its own drilling order, marks and selected hole.

Invariant: a mark belongs to a hole, not to a position in the list. Reordering a
tab moves the mark with its hole.

Session only and pure: no Kivy, no device access.
"""
from dro.utils.dxf_holes import HoleSet, group_by_diameter

# Duplicates and skipped groups listed before the rest are only counted.
REPORT_LINES = 50


class SizeTab:
    def __init__(self, diameter: float, holes):
        self.diameter = diameter          # mm
        self.holes = list(holes)          # drilling order
        self.completed: set[int] = set()  # indices into holes
        self.selected = 0

    @property
    def points(self) -> list[tuple[float, float]]:
        return [h.point for h in self.holes]

    def reorder(self, order):
        """`order` lists the current indices in their new drilling sequence."""
        if sorted(order) != list(range(len(self.holes))):
            raise ValueError("order must name every hole once")
        place = {old: new for new, old in enumerate(order)}
        self.holes = [self.holes[i] for i in order]
        self.completed = {place[i] for i in self.completed}
        self.selected = place.get(self.selected, 0)


class DxfJob:
    def __init__(self, name: str, found: HoleSet):
        if not found.holes:
            raise ValueError("no holes to import")
        self.name = name
        self.tabs = [SizeTab(g.diameter, g.holes) for g in group_by_diameter(found.holes)]
        self.current = 0

    @property
    def tab(self) -> SizeTab:
        return self.tabs[self.current]

    @property
    def marks(self) -> int:
        return sum(len(t.completed) for t in self.tabs)

    def clear_marks(self):
        for tab in self.tabs:
            tab.completed = set()

    def new_part(self):
        """The same drawing again: no marks, first size, first hole."""
        self.clear_marks()
        for tab in self.tabs:
            tab.selected = 0
        self.current = 0


def ordered(count: int, picked) -> list[int]:
    """Tapped holes first, in tap order; the others keep their order after them."""
    picked = list(dict.fromkeys(picked))
    return picked + [i for i in range(count) if i not in picked]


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
