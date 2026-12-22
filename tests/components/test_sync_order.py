"""The ratio reaches the board whole, and before sync is switched on."""
from fractions import Fraction

from test_els_servo_sync import rig  # noqa: F401  (fixture)


def _scales(board):
    return [(n, v) for n, v, _ in board.writes if n.startswith("scales.")]


def test_ratio_is_sent_before_sync(rig):  # noqa: F811
    board, _, spindle, _ = rig
    board.writes.clear()
    spindle.toggle_sync()
    assert [n for n, _ in _scales(board)] == ["scales.num", "scales.den", "scales.sync"]


def test_new_ratio_is_sent_once_and_whole(rig):  # noqa: F811
    board, _, spindle, _ = rig
    spindle.set_sync_ratio(1, 5)
    board.writes.clear()
    spindle.set_sync_ratio(3, 10)
    num, den = (v for _, v in _scales(board))
    assert len(_scales(board)) == 2
    spindle._set_sync_ratio()
    assert _scales(board)[-2:] == [("scales.num", num), ("scales.den", den)]
    assert Fraction(spindle.syncRatioNum, spindle.syncRatioDen) == Fraction(3, 10)
