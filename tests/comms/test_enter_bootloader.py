"""Entering the bootloader over a half-duplex RS-485 link.

`update` can be lost while the board is talking or to a turnaround glitch, so it is retried
until the app acknowledges it — and never resent after `update=ready`, when the board is
already rebooting into the bootloader.
"""
import pytest

from dro.comms import updater
from dro.comms.updater import UpdaterError, _enter_bootloader

ACK = b"update=ready\ncrc=4D\n\n"
GREETING = b"bootloader=ready\ncrc=5B\n\n"
INFO = b"boot.mode=0\nbank.active=0\ncrc=73\n\n"
UNKNOWN = b"error=unknown command\ncrc=00\n\n"


class _Serial:
    """Answers each written command with the next scripted reply for it (b"" = lost)."""

    def __init__(self, **replies):
        self.replies = {cmd: list(r) for cmd, r in replies.items()}
        self.writes: list[bytes] = []
        self._rx = b""

    def write(self, data):
        self.writes.append(data)
        script = self.replies.get(data.decode().strip(), [])
        self._rx += script.pop(0) if script else b""

    def read(self, n):
        out, self._rx = self._rx[:n], self._rx[n:]
        return out

    def reset_input_buffer(self):
        self._rx = b""

    def flush(self):
        pass


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(updater, "_UPDATE_ACK_TIMEOUT", 0.02)
    monkeypatch.setattr(updater, "_BOOTLOADER_GREET_TIMEOUT", 0.05)
    monkeypatch.setattr(updater.time, "sleep", lambda s: None)


def _updates(ser):
    return [w for w in ser.writes if w == b"update\r"]


def test_enters_on_the_first_attempt():
    ser = _Serial(update=[ACK + GREETING])
    _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 1


def test_retries_an_update_that_was_lost():
    ser = _Serial(update=[b"", ACK + GREETING])
    _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 2


def test_retries_a_glitched_update():
    # A dropped first byte turns `update` into `pdate`: the app answers `unknown command`.
    ser = _Serial(update=[UNKNOWN, ACK + GREETING])
    _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 2


def test_never_resends_update_after_the_acknowledgement():
    ser = _Serial(update=[ACK, ACK + GREETING])
    with pytest.raises(UpdaterError, match="acknowledged"):
        _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 1


def test_continues_when_the_board_is_already_in_its_bootloader():
    # Left there by an interrupted attempt: the bootloader rejects `update` but has `info`.
    ser = _Serial(update=[UNKNOWN] * 3, info=[INFO])
    _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 3


def test_gives_up_when_the_board_never_acknowledges():
    ser = _Serial(update=[b""] * 3, info=[UNKNOWN] * 3)
    with pytest.raises(UpdaterError, match="did not acknowledge"):
        _enter_bootloader(ser, lambda *_: None)
    assert len(_updates(ser)) == 3
