"""Plot shows and accepts the selected unit; geometry and tolerance are held in mm."""
from fractions import Fraction
from types import SimpleNamespace

import pytest

from dro.components.widgets.number_item import LengthItem
from dro.dispatchers import saving_dispatcher

MM, IN = ("MM", Fraction(1)), ("IN", Fraction(10, 254))


@pytest.mark.parametrize("unit, factor, selected, dtg", [
    (*MM, "X: 25.440", "X: 0.040"),
    (*IN, "X: 1.0016", "X: 0.0016"),
])
def test_overlay_and_tolerance_in_each_unit(tmp_path, monkeypatch, unit, factor, selected, dtg):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)   # import-time dispatchers
    from dro.components.plot.coords_overlay import CoordsOverlay
    from dro.components.plot.float_view import FloatView

    formats = SimpleNamespace(factor=factor, current_format=unit, position_tolerance=0.05)
    x, y = [SimpleNamespace(axis_name=name, scaledPosition=float(mm * factor),
                            formats=formats, spindleMode=False)
            for name, mm in [("X", 25.4), ("Y", -12.7)]]
    app = SimpleNamespace(axes=[x, y], formats=formats, manager=SimpleNamespace(current="plot"),
                          board=SimpleNamespace(connected=True))
    view = SimpleNamespace(app=app, plane_h_index=0, plane_v_index=1,
                           scene_canvas=SimpleNamespace(selected_point=0),
                           active_points=[(25.44, -12.7)])
    FloatView.update_tick(view)
    assert view.at_position
    assert view.tool_x == pytest.approx(25.4)

    labels = [SimpleNamespace(text="") for _ in range(2)]
    overlay = SimpleNamespace(app=app, plane_h_index=0, plane_v_index=1,
                              selected_x=25.44, selected_y=-12.7, _tool_labels=[],
                              _sel_labels=[(0, x, labels[0])], _dtg_labels=[(0, x, labels[1])])
    CoordsOverlay._update_values(overlay)
    assert [label.text for label in labels] == [selected, dtg]

    y.scaledPosition += float(Fraction(6, 100) * factor)        # outside 0.05 mm
    FloatView.update_tick(view)
    assert not view.at_position


def test_length_item_shows_and_accepts_inches_without_drift():
    # Duck-typed: building the widget needs a running app (its kv reads app.formats).
    class Item:
        _shown, _show, _store = LengthItem._shown, LengthItem._show, LengthItem._store
        mm, factor, value = 1.0, IN[1], 0

    item = Item()
    item._show()
    item._store()
    assert item.value == 0.0394 and item.mm == 1.0       # rounded display, exact storage
    item.value = 2.0                                      # operator types 2 in
    item._store()
    assert item.mm == pytest.approx(50.8)
