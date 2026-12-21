# Local wake-word detection

Freefall's optional detector uses [openWakeWord](https://github.com/dscripka/openWakeWord).
Audio passed to it is processed locally.

## Custom model required

No trained "Hey Freefall" model is included. Supply a compatible custom ONNX
model yourself and set `FREEFALL_WAKEWORD_MODEL` to its path. The detector
fails closed if the model is missing; it never substitutes a different phrase.

Install the optional runtime from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[wakeword]"
```

The dependency is pinned to openWakeWord 0.6.0. On Windows it uses ONNX
Runtime. The package does not download wake-word models automatically.

## API

`OpenWakeWordDetector` in `freefall.audio.wakeword` accepts mono PCM16
audio, buffers arbitrary chunk sizes into 80 ms frames at 16 kHz, applies a
configurable threshold and cooldown, and returns a boolean detection result.
It does not open the microphone, run STT, execute computer actions, or
implement the persistent assistant lifecycle.

## Validation before persistent use

Evaluate with real positive recordings and negative audio (ordinary speech,
similar phrases, TV, music, fans and keyboard noise). Measure false
activations per hour and missed detections for the actual microphone and
environment. A wake match may only open command capture; it must never
authorize computer actions. Keep Freefall in dry-run throughout testing.
