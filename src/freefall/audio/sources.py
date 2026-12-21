"""Audio sources yielding mono PCM16 chunks: WAV files and live microphone."""

from __future__ import annotations

import array
import asyncio
import os
import wave
from pathlib import Path
from typing import AsyncIterator

CHUNK_MS = 30


def read_wav(path: str | Path) -> tuple[bytes, int]:
    """Return mono PCM16LE bytes and sample rate; reject incomplete frames."""
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError("only 16-bit PCM WAV is supported")
        rate, ch, frames = w.getframerate(), w.getnchannels(), w.getnframes()
        data = w.readframes(frames)
        if len(data) != frames * ch * 2:
            raise ValueError("truncated PCM WAV: audio ends before the declared frame count")
        if w.readframes(1):
            raise ValueError("truncated PCM WAV: incomplete final frame")
    if ch == 1:
        return data, rate
    samples = array.array("h")
    samples.frombytes(data)
    mono = array.array("h", (sum(samples[i : i + ch]) // ch for i in range(0, len(samples), ch)))
    return mono.tobytes(), rate


def write_wav(path: str | Path, pcm: bytes, rate: int) -> None:
    if rate <= 0:
        raise ValueError("WAV sample rate must be positive")
    if len(pcm) % 2:
        raise ValueError("PCM16 audio must contain whole samples")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def resample(pcm: bytes, src: int, dst: int) -> bytes:
    """Linear resampling of mono PCM16, good enough for speech."""
    if src <= 0 or dst <= 0:
        raise ValueError("sample rates must be positive")
    if len(pcm) % 2:
        raise ValueError("PCM16 audio must contain whole samples")
    if src == dst:
        return pcm
    s = array.array("h")
    s.frombytes(pcm)
    n = int(len(s) * dst / src)
    if src > dst > 0 and src % dst == 0:
        step = src // dst
        return s[: n * step : step].tobytes()
    out = array.array("h", [0]) * n
    if 2 * src == 3 * dst:
        out[::2] = s[:-1:3]
        for i, a, b in zip(range(1, n, 2), s[1::3], s[2::3]):
            out[i] = int((a + b) / 2)
        return out.tobytes()
    for i in range(n):
        pos = i * src / dst
        j, frac = int(pos), pos - int(pos)
        a = s[j] if j < len(s) else 0
        b = s[j + 1] if j + 1 < len(s) else a
        out[i] = int(a + (b - a) * frac)
    return out.tobytes()


async def wav_chunks(
    path: str | Path, realtime: bool = True, chunk_ms: int = CHUNK_MS
) -> AsyncIterator[tuple[bytes, int]]:
    source = Path(path).expanduser() if str(path).startswith(("~/", "~" + os.sep)) else path
    try:
        pcm, rate = read_wav(source)
    except OSError as exc:
        if exc.filename == str(source):
            exc.filename = str(path)
        raise
    step = rate * chunk_ms // 1000 * 2
    if step <= 0:
        raise ValueError("chunk duration and sample rate must produce at least one sample")
    for i in range(0, len(pcm), step):
        if realtime:
            await asyncio.sleep(chunk_ms / 1000)
        yield pcm[i : i + step], rate


async def mic_chunks(
    rate: int = 16000, chunk_ms: int = CHUNK_MS, device: int | str | None = None
) -> AsyncIterator[tuple[bytes, int]]:
    """Live microphone with a bounded newest-audio queue (never unbounded backlog).

    Device is a sounddevice input index or name; None selects the system
    default. The stream context closes when the async generator is closed.
    """
    try:
        import sounddevice as sd
    except ImportError as exc:
        raise RuntimeError("live mic needs the voice extra: pip install 'freefall[voice]'") from exc
    if rate <= 0 or chunk_ms <= 0:
        raise ValueError("microphone rate and chunk duration must be positive")
    loop = asyncio.get_running_loop()
    q: asyncio.Queue[bytes] = asyncio.Queue(maxsize=4)

    def enqueue(data: bytes) -> None:
        if q.full():
            try:
                q.get_nowait()
            except asyncio.QueueEmpty:
                pass
        q.put_nowait(data)

    def cb(indata, frames, t, status):  # pragma: no cover - requires hardware
        data = bytes(indata)
        loop.call_soon_threadsafe(enqueue, data)

    blocksize = rate * chunk_ms // 1000
    with sd.RawInputStream(
        samplerate=rate, channels=1, dtype="int16", blocksize=blocksize, device=device, callback=cb
    ):
        while True:
            yield await q.get(), rate
