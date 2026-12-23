"""The board counts as connected only after its status and settings were read."""
import asyncio

from test_board import _frame, _make_board


class _Conn:
    kind = "serial"
    description = "fake"
    connected = True

    def __init__(self, sta_ok=True, settings_ok=True):
        self.sta_ok, self.settings_ok = sta_ok, settings_ok

    def _reply(self, ok, lines):
        r = _frame(lines)
        r.crc_ok = ok
        return r

    async def set(self, name, value, idx=None):
        return self._reply(True, [])

    async def sta(self):
        return self._reply(self.sta_ok, ["servo.mode=0"])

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
