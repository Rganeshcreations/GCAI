import asyncio
import array

import pytest

from freefall.audio import session


def voiced_and_silence(rate=16_000):
    speech = array.array("h", [5000] * (rate // 4)).tobytes()
    return speech + b"\x00\x00" * (rate * 3 // 4)


class Detector:
    def __init__(self, wake_at=1):
        self.calls, self.wake_at, self.resets = 0, wake_at, 0

    def process(self, pcm, rate, *, now=None):
        self.calls += 1
        return self.calls == self.wake_at

    def reset(self):
        self.resets += 1


def test_returns_to_standby_after_real_vad_command():
    states, commands = [], []

    async def source():
        yield b"\x00\x00" * 480, 16_000
        pcm = voiced_and_silence()
        for i in range(0, len(pcm), 960):
            yield pcm[i : i + 960], 16_000
        yield b"\x00\x00" * 480, 16_000

    async def handle(pcm, rate):
        commands.append((pcm, rate))

    runner = session.PersistentWakeSession(Detector(), handle, on_state=states.append)
    asyncio.run(runner.run(source()))
    assert len(commands) == 1 and commands[0][1] == 16_000
    assert len(commands[0][0]) > 0
    assert states == ["armed", "processing", "standby", "stopped"]


def test_stop_request_ends_session_cleanly():
    async def scenario():
        runner = session.PersistentWakeSession(Detector(wake_at=99), lambda *_: asyncio.sleep(0))

        async def source():
            yield b"\x00\x00" * 480, 16_000
            runner.stop()
            yield b"\x00\x00" * 480, 16_000

        await runner.run(source())
        assert runner.state == "stopped"

    asyncio.run(scenario())


def test_command_window_must_be_positive():
    with pytest.raises(ValueError, match="command window"):
        session.SessionConfig(command_window_s=0)


def test_rejects_sample_rate_changes():
    async def source():
        yield b"\x00\x00" * 480, 16_000
        yield b"\x00\x00" * 480, 8_000

    runner = session.PersistentWakeSession(Detector(wake_at=99), lambda *_: asyncio.sleep(0))
    with pytest.raises(ValueError, match="sample rate changed"):
        asyncio.run(runner.run(source()))


def test_handler_error_is_propagated_and_session_stops():
    async def handle(pcm, rate):
        raise RuntimeError("handler failed")

    async def source():
        yield b"\x00\x00" * 480, 16_000
        pcm = voiced_and_silence()
        for i in range(0, len(pcm), 960):
            yield pcm[i : i + 960], 16_000

    runner = session.PersistentWakeSession(Detector(), handle)
    with pytest.raises(RuntimeError, match="handler failed"):
        asyncio.run(runner.run(source()))
    assert runner.state == "stopped"


def test_source_is_drained_while_handler_runs():
    async def scenario():
        finished = asyncio.Event()

        async def handle(pcm, rate):
            await asyncio.sleep(0)
            finished.set()

        async def source():
            yield b"\x00\x00" * 480, 16_000
            pcm = voiced_and_silence()
            for i in range(0, len(pcm), 960):
                yield pcm[i : i + 960], 16_000
            # These chunks must still be consumed while the command runs.
            for _ in range(10):
                yield b"\x00\x00" * 480, 16_000

        runner = session.PersistentWakeSession(Detector(), handle)
        await runner.run(source())
        assert finished.is_set()
        assert runner.state == "stopped"

    asyncio.run(scenario())


def test_stop_cancels_in_flight_handler():
    async def scenario():
        started = asyncio.Event()
        cancelled = asyncio.Event()
        runner = session.PersistentWakeSession(Detector(), lambda *_: asyncio.sleep(0))

        async def handle(pcm, rate):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise

        async def source():
            yield b"\x00\x00" * 480, 16_000
            pcm = voiced_and_silence()
            for i in range(0, len(pcm), 960):
                yield pcm[i : i + 960], 16_000
            await started.wait()
            runner.stop()
            yield b"\x00\x00" * 480, 16_000

        runner.on_command = handle
        await runner.run(source())
        assert cancelled.is_set()
        assert runner.state == "stopped"

    asyncio.run(scenario())
