import hashlib

import pytest
from freefall.audio.wakeword import OpenWakeWordDetector, WakeWordUnavailable


class FakeModel:
    def __init__(self, scores):
        self.scores = iter(scores)
        self.frames = 0
        self.resets = 0

    def predict(self, audio):
        self.frames += 1
        return {"hey_freefall": next(self.scores, 0.0)}

    def reset(self):
        self.resets += 1


def make_detector(tmp_path, scores, **kwargs):
    pytest.importorskip("numpy")
    path = tmp_path / "hey_freefall.onnx"
    path.write_bytes(b"test placeholder")
    model = FakeModel(scores)
    return OpenWakeWordDetector(path, model_factory=lambda **_: model, **kwargs), model


def test_requires_custom_model(tmp_path):
    with pytest.raises(WakeWordUnavailable, match="custom 'Hey Freefall'"):
        OpenWakeWordDetector(tmp_path / "missing.onnx")


def test_validates_threshold_and_cooldown(tmp_path):
    path = tmp_path / "model.onnx"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match="threshold"):
        OpenWakeWordDetector(path, threshold=0)
    with pytest.raises(ValueError, match="cooldown"):
        OpenWakeWordDetector(path, cooldown_s=-1)


def test_buffers_30ms_chunks_into_80ms_frames(tmp_path):
    detector, model = make_detector(tmp_path, [0.9])
    chunk = b"\x00\x00" * 480
    assert not detector.process(chunk, now=10.0)
    assert not detector.process(chunk, now=10.0)
    assert detector.process(chunk, now=10.0)
    assert model.frames == 1


def test_threshold_and_cooldown(tmp_path):
    detector, model = make_detector(tmp_path, [0.74, 0.9, 0.95, 0.99], threshold=0.75, cooldown_s=2)
    frame = b"\x00\x00" * 1280
    assert not detector.process(frame, now=10.0)
    assert detector.process(frame, now=10.5)
    assert not detector.process(frame, now=11.0)
    assert detector.process(frame, now=12.6)
    assert model.frames == 4


def test_reset_clears_partial_frame_and_model_state(tmp_path):
    detector, model = make_detector(tmp_path, [0.0])
    detector.process(b"\x00\x00" * 100, now=1.0)
    detector.reset()
    assert not detector._buffer
    assert model.resets == 1


def test_rejects_odd_pcm16_bytes(tmp_path):
    detector, _ = make_detector(tmp_path, [])
    with pytest.raises(ValueError, match="whole samples"):
        detector.process(b"\x00")



def test_model_sha256_is_verified_when_configured(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    path = tmp_path / "hey_freefall.onnx"
    payload = b"test placeholder"
    path.write_bytes(payload)
    monkeypatch.setenv("FREEFALL_WAKEWORD_SHA256", hashlib.sha256(payload).hexdigest())
    detector = OpenWakeWordDetector(path, model_factory=lambda **_: FakeModel([]))
    assert detector.model_path == path


def test_model_sha256_mismatch_fails_closed(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    path = tmp_path / "hey_freefall.onnx"
    path.write_bytes(b"untrusted model")
    monkeypatch.setenv("FREEFALL_WAKEWORD_SHA256", "0" * 64)
    with pytest.raises(WakeWordUnavailable, match="SHA-256 does not match"):
        OpenWakeWordDetector(path, model_factory=lambda **_: FakeModel([]))


def test_model_sha256_format_is_validated(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    path = tmp_path / "hey_freefall.onnx"
    path.write_bytes(b"test placeholder")
    monkeypatch.setenv("FREEFALL_WAKEWORD_SHA256", "not-a-digest")
    with pytest.raises(WakeWordUnavailable, match="64-character hexadecimal"):
        OpenWakeWordDetector(path, model_factory=lambda **_: FakeModel([]))
