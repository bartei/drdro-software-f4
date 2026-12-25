"""The display follows scales.sync from sta, without writing it back."""
from dro.comms.protocol_client import parse_response, xor8
from dro.dispatchers.board import map_sta
from test_els_servo_sync import rig  # noqa: F401  (fixture)


def _frame(lines):
    body = "".join(line + "\n" for line in lines)
    return parse_response(lines + [f"crc={xor8(body.encode()):02X}"])


def _tick(board, spindle, flags):
    board.fast_data_values["scaleSync"] = flags
    spindle._on_update_tick()


def test_map_sta_reports_sync_or_unknown():
    assert map_sta(_frame(["scales.sync=0,1,0,0"]))["scaleSync"] == [0, 1, 0, 0]
    assert map_sta(_frame([]))["scaleSync"] is None             # older firmware
    assert map_sta(_frame(["scales.sync=0,1"]))["scaleSync"] is None


def test_board_change_is_shown_without_a_write(rig):  # noqa: F811
    board, _, spindle, _ = rig
    board.writes.clear()
    _tick(board, spindle, [1, 0, 0, 0])
    assert spindle.syncEnable is True
    _tick(board, spindle, [0, 0, 0, 0])
    assert spindle.syncEnable is False
    assert board.writes == []


def test_old_reply_keeps_the_last_state(rig):  # noqa: F811
    board, _, spindle, _ = rig
    _tick(board, spindle, [1, 0, 0, 0])
    _tick(board, spindle, None)
    assert spindle.syncEnable is True


def test_late_reply_does_not_undo_a_toggle(rig):  # noqa: F811
    board, _, spindle, _ = rig
    spindle.toggle_sync()
    _tick(board, spindle, [0, 0, 0, 0])         # sent before the board saw the command
    assert spindle.syncEnable is True
    _tick(board, spindle, [1, 0, 0, 0])         # confirmed
    _tick(board, spindle, [0, 0, 0, 0])         # now a real board-side change
    assert spindle.syncEnable is False


def test_unconfirmed_toggle_gives_way_to_the_board(rig):  # noqa: F811
    board, _, spindle, _ = rig
    spindle.toggle_sync()
    for _ in range(31):
        _tick(board, spindle, [0, 0, 0, 0])
    _tick(board, spindle, [0, 0, 0, 0])
    assert spindle.syncEnable is False
