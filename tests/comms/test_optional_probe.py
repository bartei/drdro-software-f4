"""A question the firmware may not know: "unknown variable" is the answer."""
import asyncio

import pytest

from dro.comms import protocol_client as pc


class Port:
    """Answers every request with the same error frame."""
    def __init__(self, error):
        body = f"error={error}"
        crc = 0
        for byte in (body + "\n").encode():
            crc ^= byte
        self.reply = f"{body}\ncrc={crc:02X}\n\n".encode()
        self.sent = 0
        self.pending = b""

    def reset_input_buffer(self):
        self.pending = b""

    def write(self, data):
        self.sent += 1
        self.pending = self.reply

    def flush(self):
        pass


def ask(monkeypatch, error, **kwargs):
    port = Port(error)
    monkeypatch.setattr(pc, "_read_frame",
                        lambda ser, *_: (ser.pending.decode().splitlines()[:2], []))
    warnings = []

    async def run():
        client = pc.ProtocolClient(transport=port)
        client._log_bad_frame = lambda *a: warnings.append(a)
        return await client.get("scales.count", **kwargs)

    return asyncio.run(run()), port.sent, warnings


def test_optional_question_is_asked_once_and_quietly(monkeypatch):
    response, sent, warnings = ask(monkeypatch, "unknown variable", optional=True)
    assert response.crc_ok and response.error == "unknown variable"
    assert sent == 1 and not warnings


@pytest.mark.parametrize("error, optional", [("unknown variable", False), ("unknown command", True)])
def test_other_glitches_are_still_retried(monkeypatch, error, optional):
    _, sent, warnings = ask(monkeypatch, error, optional=optional)
    assert sent == 3 and len(warnings) == 3
