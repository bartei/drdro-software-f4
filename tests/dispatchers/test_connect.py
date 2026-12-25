"""The board counts as connected only after its status and settings were read."""
import asyncio

from test_board import _frame, _make_board


class _Conn:
    kind = "serial"
    description = "fake"
    connected = True

    def __init__(self, sta_ok=True, settings_ok=True):
        self.sta_ok, self.settings_ok = sta_ok, settings_ok
        self.sta_lines = ["servo.mode=0"]

    def _reply(self, ok, lines):
        r = _frame(lines)
        r.crc_ok = ok
        return r

    async def set(self, name, value, idx=None):
        return self._reply(True, [])

    async def sta(self):
        return self._reply(self.sta_ok, self.sta_lines)

    async def settings(self):
        return self._reply(self.settings_ok, ["scales.sync=0,0,0,0", "scales.count=4"])

    async def command(self, name):
        return self._reply(True, ["version=v9.9.9"])

    async def get(self, name, optional=False):
        return self._reply(True, [])


def _board(conn):
    b = _make_board(transport="serial", port="/dev/null")
    b.connection = conn
    return b


def test_bad_status_after_resume_stays_disconnected():
    b = _board(_Conn(sta_ok=False))
    b.resume()
    asyncio.run(b.poll_once())
    assert b.connected is False


def test_failed_settings_read_stays_disconnected_then_retries():
    conn = _Conn()
    b = _board(conn)
    asyncio.run(b.poll_once())
    b.resume()
    conn.settings_ok = False
    asyncio.run(b.poll_once())
    assert b.connected is False
    assert b.cached("scales.sync", 0) is None      # no stale snapshot
    conn.settings_ok = True
    asyncio.run(b.poll_once())
    assert b.connected is True


def test_one_bad_status_does_not_drop_a_healthy_link():
    conn = _Conn()
    b = _board(conn)
    asyncio.run(b.poll_once())
    conn.sta_ok = False
    asyncio.run(b.poll_once())
    assert b.connected is True


def test_crc_valid_error_reply_keeps_the_last_positions():
    """A turnaround glitch can turn `sta` into a CRC-valid `unknown command` reply. Mapping it
    would read every position as 0 for a frame (and index past a 4-entry default on a
    5-scale board), so the last good data must stay and the link must stay up."""
    conn = _Conn()
    b = _board(conn)
    conn.sta_lines = ["scales.pos=10,20,30,40", "scales.speed=1,2,3,4"]
    asyncio.run(b.poll_once())
    assert b.connected is True
    good = b.fast_data_values
    conn.sta_lines = ["error=unknown command"]
    asyncio.run(b.poll_once())
    assert b.fast_data_values is good
    assert b.connected is True


def test_status_is_sized_to_the_board_scale_count():
    conn = _Conn()
    b = _board(conn)
    b._apply_scale_count(5)
    conn.sta_lines = ["scales.pos=10,20,30,40,50"]
    asyncio.run(b.poll_once())
    assert len(b.fast_data_values["scaleSpeed"]) == 5
