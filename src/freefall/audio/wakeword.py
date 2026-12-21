"""Optional local wake-word detection using openWakeWord and a custom ONNX model."""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from pathlib import Path
from typing import Any

from .sources import resample

SAMPLE_RATE = 16_000
FRAME_SAMPLES = 1_280
MODEL_ENV = "FREEFALL_WAKEWORD_MODEL"
SHA256_ENV = "FREEFALL_WAKEWORD_SHA256"


class WakeWordUnavailable(RuntimeError):
    """The optional wake-word runtime or configured model is unavailable."""


class OpenWakeWordDetector:
    """Detect a configured phrase from mono PCM16 audio; never opens a microphone."""

    def __init__(
        self,
        model_path: str | Path | None = None,
        *,
        threshold: float = 0.75,
        cooldown_s: float = 2.0,
        model_factory: Any | None = None,
    ) -> None:
        if not 0.0 < threshold <= 1.0:
            raise ValueError("wake-word threshold must be greater than 0 and at most 1")
        if cooldown_s < 0:
            raise ValueError("wake-word cooldown cannot be negative")
        configured = model_path if model_path is not None else os.environ.get(MODEL_ENV)
        if not configured:
            raise WakeWordUnavailable(f"set {MODEL_ENV} to a trained custom 'Hey Freefall' ONNX model path")
        self.model_path = Path(configured).expanduser()
        if not self.model_path.is_file():
            raise WakeWordUnavailable(
                f"wake-word model not found: {self.model_path}. Train or obtain a compatible custom 'Hey Freefall' ONNX model first."
            )
        expected_sha256 = os.environ.get(SHA256_ENV, "").strip().lower()
        if expected_sha256:
            if len(expected_sha256) != 64 or any(ch not in "0123456789abcdef" for ch in expected_sha256):
                raise WakeWordUnavailable(f"{SHA256_ENV} must be a 64-character hexadecimal SHA-256 digest")
            digest = hashlib.sha256()
            try:
                with self.model_path.open("rb") as model_file:
                    for block in iter(lambda: model_file.read(1024 * 1024), b""):
                        digest.update(block)
            except OSError as exc:
                raise WakeWordUnavailable(f"could not read wake-word model for checksum: {exc}") from exc
            if not hmac.compare_digest(digest.hexdigest(), expected_sha256):
                raise WakeWordUnavailable(f"wake-word model SHA-256 does not match {SHA256_ENV}")
        if model_factory is None:
            try:
                from openwakeword.model import Model
            except ImportError as exc:
                raise WakeWordUnavailable(
                    "wake-word detection needs the optional dependency: pip install 'freefall[wakeword]'"
                ) from exc
            model_factory = Model
        try:
            self._model = model_factory(wakeword_models=[str(self.model_path)], inference_framework="onnx")
        except Exception as exc:
            raise WakeWordUnavailable(f"could not load wake-word model: {type(exc).__name__}") from exc
        try:
            import numpy as np
        except ImportError as exc:
            raise WakeWordUnavailable("wake-word detection needs NumPy; install freefall[wakeword]") from exc
        self._np = np
        self.threshold, self.cooldown_s = threshold, cooldown_s
        self._buffer = bytearray()
        self._last_detection = float("-inf")

    def process(self, pcm16: bytes, sample_rate: int = SAMPLE_RATE, *, now: float | None = None) -> bool:
        if sample_rate <= 0:
            raise ValueError("sample rate must be positive")
        if len(pcm16) % 2:
            raise ValueError("PCM16 audio must contain whole samples")
        if not pcm16:
            return False
        self._buffer.extend(resample(pcm16, sample_rate, SAMPLE_RATE))
        frame_bytes = FRAME_SAMPLES * 2
        detected = False
        clock = time.monotonic() if now is None else now
        while len(self._buffer) >= frame_bytes:
            frame = bytes(self._buffer[:frame_bytes])
            del self._buffer[:frame_bytes]
            scores = self._model.predict(self._np.frombuffer(frame, dtype=self._np.int16))
            score = max((float(value) for value in scores.values()), default=0.0)
            if score >= self.threshold and clock - self._last_detection >= self.cooldown_s:
                self._last_detection = clock
                detected = True
        return detected

    def reset(self) -> None:
        self._buffer.clear()
        reset = getattr(self._model, "reset", None)
        if callable(reset):
            reset()
