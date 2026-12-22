"""A `set` the board does not take is reported, not saved, and read back."""
import asyncio

import pytest

from tests.dispatchers.test_board import _frame, _make_board


class Link:
    def __init__(self, set_reply, have="720"):
        self.set_reply, self.have, self.calls = set_reply, have, []

    async def set(self, name, value, idx=None):
        self.calls.append("set")
        return self.set_reply

    async def get(self, name):
        self.calls.append("get")
        return _frame([f"{name}={self.have}"])

    async def save(self):
        self.calls.append("save")
        return _frame([])


def run(reply, value=200000, have="720", idx=None, name="servo.max"):
    board = _make_board(transport="serial", port="/dev/null", save_debounce=0)
    board.connection = link = Link(reply, have)
    board._settings = _frame([f"{name}=1"])
    said = []
    board.bind(write_error=lambda _, text: said.append(text))

    async def go():
        await board._set_then_save(name, value, idx)
        if board._save_task:
            await board._save_task

    asyncio.run(go())
    return board, link, said


def test_accepted_is_saved_quietly():
    _, link, said = run(_frame([]))
    assert link.calls == ["set", "save"] and said == []


def test_refused_is_reported_not_saved_and_read_back():
    board, link, said = run(_frame(["error=value out of range"]))
    assert link.calls == ["set", "get"]
    assert said == ["servo.max = 200000 was refused: value out of range. It still has 720."]
    assert board.cached("servo.max") == "720"
    assert board.write_rejections == 1
    assert board.servo.maxSpeed == 720


def test_a_lost_reply_that_took_effect_is_quiet():
    silent = _frame([])
    silent.crc_ok = False
    _, link, said = run(silent, value=720)
    assert link.calls == ["set", "get", "save"] and said == []


@pytest.mark.parametrize("have", ["1,720,3,4"])
def test_array_values_are_compared_by_index(have):
    _, _, said = run(_frame(["error=busy"]), value=9, have=have, idx=1, name="scales.num")
    assert said == ["scales.num 1 = 9 was refused: busy. It still has 720."]


def test_older_firmware_without_the_variable_stays_quiet():
    _, link, said = run(_frame(["error=unknown variable"]))
    assert link.calls == ["set"] and said == []
