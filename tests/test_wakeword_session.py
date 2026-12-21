import asyncio
from freefall.audio import session


class Detector:
    def __init__(self, wake_at=1):
        self.calls = 0
        self.wake_at = wake_at
        self.resets = 0

    def process(self, pcm, rate, *, now=None):
        self.calls += 1
        return self.calls == self.wake_at

    def reset(self):
        self.resets += 1


class VAD:
    def __init__(self, rate):
        self.rate = rate

    def feed(self, pcm):
        return [type("Event", (), {"kind": "end", "pcm": b"utterance"})()]


def test_returns_to_standby_after_command(monkeypatch):
    monkeypatch.setattr(session, "EnergyVAD", VAD)
    states, commands = [], []

    async def source():
        for _ in range(5):
            yield b"\x00\x00" * 480, 16_000

    async def handle(pcm, rate):
        commands.append((pcm, rate))

    runner = session.PersistentWakeSession(Detector(), handle, on_state=states.append)
    asyncio.run(runner.run(source()))
    assert commands == [(b"utterance", 16_000)]
    assert states == ["armed", "processing", "standby", "stopped"]


def test_stop_request_ends_session_cleanly():
    async def scenario():
        detector = Detector(wake_at=99)
        runner = session.PersistentWakeSession(detector, lambda *_: asyncio.sleep(0))

        async def source():
            yield b"\x00\x00" * 480, 16_000
            runner.stop()
            yield b"\x00\x00" * 480, 16_000

        await runner.run(source())
        assert runner.state == "stopped"

    asyncio.run(scenario())


def test_command_window_must_be_positive():
    import pytest
    with pytest.raises(ValueError, match="command window"):
        session.SessionConfig(command_window_s=0)
