"""Connecting or changing display units must not rewrite the board's ratios."""
from fractions import Fraction

from test_els_servo_sync import rig  # noqa: F401  (fixture)


def test_connect_writes_nothing(rig):  # noqa: F811
    board, _, spindle, _ = rig
    board.writes.clear()
    spindle._init_connection()
    assert board.writes == []


def test_unit_change_does_not_subscribe_a_ratio_push(tmp_path, rig):  # noqa: F811
    from test_els_servo_sync import _Fmt, _Input, _OffsetProvider
    from dro.dispatchers.axis import AxisDispatcher
    from dro.dispatchers.axis_transform import AxisTransform

    board, servo, _, _ = rig
    bound = []

    class Fmt(_Fmt):
        factor = Fraction(1)

        def bind(self, **kwargs):
            bound.extend(f.__name__ for f in kwargs.values())

    AxisDispatcher(board=board, formats=Fmt(), servo=servo, offset_provider=_OffsetProvider(),
                   inputs=[_Input()], transform=AxisTransform.identity(0), id_override="x")
    assert "_set_sync_ratio" not in bound
    assert "_update_position" in bound
