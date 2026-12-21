import asyncio
import sys
from types import SimpleNamespace

from freefall.audio.sources import mic_chunks


def test_microphone_device_is_selected_and_stream_closes(monkeypatch):
    streams = []

    class FakeStream:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.closed = False
            streams.append(self)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.closed = True

    monkeypatch.setitem(sys.modules, "sounddevice", SimpleNamespace(RawInputStream=FakeStream))

    async def scenario():
        source = mic_chunks(device="USB Microphone")
        pending = asyncio.create_task(anext(source))
        await asyncio.sleep(0)
        stream = streams[0]
        stream.kwargs["callback"](b"\\x01\\x00" * 480, 480, None, None)
        pcm, rate = await pending
        assert pcm == b"\\x01\\x00" * 480
        assert rate == 16_000
        await source.aclose()
        assert stream.closed

    asyncio.run(scenario())
    assert streams[0].kwargs["device"] == "USB Microphone"
