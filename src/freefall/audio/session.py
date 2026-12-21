"""Persistent local wake-word session orchestration."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Literal

from .vad import EnergyVAD
from .wakeword import OpenWakeWordDetector

SessionState = Literal["standby", "armed", "processing", "stopped"]
CommandHandler = Callable[[bytes, int], Awaitable[None]]
StateHandler = Callable[[SessionState], None]


@dataclass(frozen=True)
class SessionConfig:
    command_window_s: float = 8.0

    def __post_init__(self) -> None:
        if self.command_window_s <= 0:
            raise ValueError("command window must be positive")


class PersistentWakeSession:
    """Drain audio continuously while commands run, then re-arm without stale audio.

    The source must yield mono PCM16 chunks at one stable sample rate. Microphone
    ownership, Brain construction, safety checks and emergency-stop monitoring
    remain caller-owned. A wake phrase never authorizes actions.
    """

    def __init__(
        self,
        detector: OpenWakeWordDetector,
        on_command: CommandHandler,
        *,
        config: SessionConfig | None = None,
        on_state: StateHandler | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.detector, self.on_command = detector, on_command
        self.config = config or SessionConfig()
        self.on_state, self.clock = on_state, clock
        self.state: SessionState = "standby"
        self._stop = False
        self._rate: int | None = None
        self._handler_task: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._run_task: asyncio.Task[None] | None = None

    def stop(self) -> None:
        """Request shutdown and cancel in-flight async command handling.

        This method may be called by the input-monitor thread. Cancellation is
        therefore scheduled on the event loop that owns the handler task.
        The source owner remains responsible for closing the microphone stream.
        """
        self._stop = True
        loop = self._loop
        if loop is not None:
            loop.call_soon_threadsafe(self._cancel_tasks)

    def _cancel_tasks(self) -> None:
        """Cancel the source loop and command handler on their owning loop."""
        current = asyncio.current_task()
        for task in (self._handler_task, self._run_task):
            if task is not None and task is not current and not task.done():
                task.cancel()

    def _set_state(self, state: SessionState) -> None:
        if self.state != state:
            self.state = state
            if self.on_state:
                self.on_state(state)

    async def run(self, chunks: AsyncIterator[tuple[bytes, int]]) -> None:
        self._loop = asyncio.get_running_loop()
        self._run_task = asyncio.current_task()
        vad: EnergyVAD | None = None
        armed_until = 0.0
        try:
            async for pcm, rate in chunks:
                if self._stop:
                    break
                if rate <= 0 or len(pcm) % 2:
                    raise ValueError("audio source must yield valid mono PCM16 chunks")
                if self._rate is None:
                    self._rate = rate
                elif rate != self._rate:
                    raise ValueError(f"audio sample rate changed during session ({self._rate} to {rate})")

                if self.state == "processing":
                    # Keep consuming the microphone while the handler runs. This
                    # prevents stale audio accumulating and being replayed later.
                    if self._handler_task is not None and self._handler_task.done():
                        await self._handler_task
                        self._handler_task = None
                        self.detector.reset()
                        self._set_state("standby")
                    continue

                if self.state == "standby":
                    if self.detector.process(pcm, rate, now=self.clock()):
                        self.detector.reset()
                        vad = EnergyVAD(rate=rate)
                        armed_until = self.clock() + self.config.command_window_s
                        self._set_state("armed")
                    continue

                if self.clock() > armed_until:
                    vad = None
                    self._set_state("standby")
                    self.detector.reset()
                    continue
                if vad is None:
                    vad = EnergyVAD(rate=rate)
                completed = None
                for event in vad.feed(pcm):
                    if event.kind == "end":
                        completed = event.pcm
                if completed:
                    self._set_state("processing")
                    self._handler_task = asyncio.create_task(self.on_command(completed, rate))

            if self._handler_task is not None:
                try:
                    await self._handler_task
                except asyncio.CancelledError:
                    if not self._stop:
                        raise
                finally:
                    self._handler_task = None
                self.detector.reset()
                self._set_state("standby")
        except asyncio.CancelledError:
            if not self._stop:
                raise
        finally:
            if self._handler_task is not None and not self._handler_task.done():
                self._handler_task.cancel()
                await asyncio.gather(self._handler_task, return_exceptions=True)
            self.detector.reset()
            self._run_task = None
            self._loop = None
            self._set_state("stopped")
