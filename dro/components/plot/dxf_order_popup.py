"""Choose the drilling order of one size by tapping its holes in sequence."""
from kivy.logger import Logger
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.popup import Popup

from dro.components.plot.hole_preview import HolePreview  # noqa: F401  (used by the kv)
from dro.utils import dxf_job
from dro.utils.kv_loader import load_kv

log = Logger.getChild(__name__)
load_kv(__file__)


class DxfOrderPopup(Popup):
    """accepted(order) receives current indices in their new sequence."""
    accepted = ObjectProperty(None)
    heading = StringProperty("")

    def __init__(self, points, groups=None, **kwargs):
        self.points = list(points)
        self.groups = groups    # tool number per point, when the tab mixes sizes
        self.base = list(range(len(self.points)))  # order of the untapped holes
        self.picked: list[int] = []
        super().__init__(**kwargs)
        self.ids.preview.points = self.points
        self._show()

    @property
    def order(self) -> list[int]:
        return [self.base[i] for i in dxf_job.ordered(len(self.base),
                                                      map(self.base.index, self.picked))]

    def pick(self, index: int):
        if index not in self.picked:
            self.picked.append(index)
            self._show()

    def undo_tap(self):
        if self.picked:
            self.picked.pop()
            self._show()

    def auto(self):
        self._sort(dxf_job.same_axis)

    def closest(self):
        self._sort(dxf_job.closest)

    def _sort(self, rank):
        """Tapped holes stay first; the rest follow from the last of them."""
        self.base = dxf_job.path(self.points, rank, self.picked, self.groups)
        self.picked = []
        self._show()

    def reverse(self):
        self.base = self.order[::-1]
        self.picked = []
        self._show()

    def _show(self):
        place = {hole: n + 1 for n, hole in enumerate(self.order)}
        # Before the first tap show the order as it stands; then only what was tapped.
        self.ids.preview.labels = [
            str(place[i]) if not self.picked or i in self.picked else ""
            for i in range(len(self.points))
        ]
        self.heading = (f"Tap holes in drilling order: {len(self.picked)} of {len(self.points)}."
                        " Untapped holes follow.")

    def accept(self):
        if self.accepted is not None:
            self.accepted(self.order)
        self.dismiss()
