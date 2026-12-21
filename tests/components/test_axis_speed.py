"""Linear speed must use the same scale calibration as position."""
from fractions import Fraction

import pytest

from dro.dispatchers import saving_dispatcher
from dro.dispatchers.axis import AxisDispatcher
from dro.dispatchers.axis_transform import AxisTransform


class _Stub:
    currentOffset = 0
    abs_mode = False
    connected = False
    current_format = "MM"
    factor = Fraction(1, 1)
    metric_speed_unit = "mm/min"
    imperial_speed_unit = "in/min"

    def bind(self, **kwargs):
        pass


class _Input:
    scaled_value = 0.0
    ratioNum = 1
    ratioDen = 200  # 5 um scale
    steps_per_second = 400.0  # 2 mm/s on that scale


@pytest.fixture
def axis(tmp_path, monkeypatch):
    monkeypatch.setattr(saving_dispatcher, "SETTINGS_FOLDER", tmp_path)
    stub = _Stub()
    return AxisDispatcher(
        board=stub, formats=stub, servo=stub, offset_provider=stub,
        inputs=[_Input()], transform=AxisTransform.identity(0), id_override="x",
    )


def test_metric_speed_follows_scale_ratio(axis):
    assert axis._compute_speed(axis.inputs[0]) == pytest.approx(120.0)


def test_imperial_speed_follows_scale_ratio(axis):
    axis.formats.current_format = "IN"
    assert axis._compute_speed(axis.inputs[0]) == pytest.approx(120.0 / 25.4)


def test_reversed_scale_reverses_speed(axis):
    axis.inputs[0].ratioNum = -1
    assert axis._compute_speed(axis.inputs[0]) == pytest.approx(-120.0)
