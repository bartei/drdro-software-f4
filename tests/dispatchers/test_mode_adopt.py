"""Adopting board state on connect must not write servo.mode back."""
from test_servo import servo  # noqa: F401  (fixture)


def _mode_writes(board):
    return [w for w in board.writes if w[0] == "servo.mode"]


def test_connect_adopts_mode_without_writing(servo):  # noqa: F811
    servo.board.writes.clear()
    servo.on_connected(None, True)
    assert servo.servoEnable == 1
    assert _mode_writes(servo.board) == []


def test_offline_toggle_leaves_nothing_pending(servo):  # noqa: F811
    servo.on_connected(None, True)
    servo.board.connected = False
    servo.board.writes.clear()
    servo.toggle_enable()
    assert servo.servoEnable == 0
    assert _mode_writes(servo.board) == []
    assert servo._expected_mode is None


def test_connect_forgets_a_command_from_the_old_link(servo):  # noqa: F811
    servo.servoEnable = 1
    servo.on_connected(None, True)
    assert servo._expected_mode is None
