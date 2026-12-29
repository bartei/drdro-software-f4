"""AxisDispatcher distanceToGo uses target - reading (delta to add to reach target)."""
from fractions import Fraction

import pytest

from dro.components.widgets.positioning_aid import PositioningAid
from dro.dispatchers import saving_dispatcher
from dro.dispatchers.axis import AxisDispatcher
from dro.dispatchers.axis_transform import AxisTransform


class _Stub:
    currentOffset = 0
    abs_mode = False
    connected = False
    current_format = "MM"
    factor = Fraction(1, 1)
    position_format = "{:.3f}"
    speed_format = "{:.1f}"
    angle_format = "{:.1f}"
    angle_speed_format = "{:.1f}"
    metric_speed_unit = "mm/min"
    imperial_speed_unit = "in/min"

    def bind(self, **kwargs):
        pass


class _Input:
    def __init__(self, scaled_value=0.0):
        self.scaled_value = scaled_value
        self.ratioNum = 1
        self.ratioDen = 200
        self.steps_per_second = 0.0


@pytest.fixture
def axis(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    stub = _Stub()
    return AxisDispatcher(
        board=stub, formats=stub, servo=stub, offset_provider=stub,
        inputs=[_Input()], transform=AxisTransform.identity(0), id_override="x",
    )


def test_distance_to_go_is_target_minus_reading_mm(axis):
    axis.set_target(10.0)
    axis.inputs[0].scaled_value = 9.5
    axis._update_position()
    assert axis.distanceToGo == pytest.approx(0.5)

    axis.inputs[0].scaled_value = 10.5
    axis._update_position()
    assert axis.distanceToGo == pytest.approx(-0.5)

    axis.inputs[0].scaled_value = 10.0
    axis._update_position()
    assert axis.distanceToGo == pytest.approx(0.0)


def test_distance_to_go_is_target_minus_reading_in(axis):
    axis.formats.current_format = "IN"
    axis.formats.factor = Fraction(10, 254)
    axis.set_target(1.0)  # 25.4 mm
    axis.inputs[0].scaled_value = 25.4 - 2.54  # 0.9 in
    axis._update_position()
    assert axis.distanceToGo == pytest.approx(0.1)

    axis.inputs[0].scaled_value = 25.4 + 2.54  # 1.1 in
    axis._update_position()
    assert axis.distanceToGo == pytest.approx(-0.1)


def test_distance_to_go_zero_when_inactive_or_spindle(axis):
    axis.inputs[0].scaled_value = 9.5
    axis._update_position()
    assert axis.distanceToGo == 0.0

    axis.set_target(10.0)
    assert axis.distanceToGo == pytest.approx(0.5)
    axis.clear_target()
    assert axis.distanceToGo == 0.0

    axis.spindleMode = True
    axis.set_target(10.0)
    assert axis.distanceToGo == 0.0


def test_positioning_aid_bar_stays_on_offset_side(axis):
    from types import SimpleNamespace

    axis.set_target(10.0)
    axis.inputs[0].scaled_value = 9.5  # below target -> dtg +0.5 -> bar left (-1)
    axis._update_position()
    aid = SimpleNamespace(value=axis.distanceToGo / float(axis.formats.factor), tolerance=0.05)
    assert PositioningAid._get_direction(aid) == -1

    axis.inputs[0].scaled_value = 10.5  # above target -> dtg -0.5 -> bar right (+1)
    axis._update_position()
    aid.value = axis.distanceToGo / float(axis.formats.factor)
    assert PositioningAid._get_direction(aid) == 1
