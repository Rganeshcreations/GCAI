# Local wake-word detection

Freefall's optional detector uses [openWakeWord](https://github.com/dscripka/openWakeWord). Audio passed to it is processed locally.

## Custom model required

No trained "Hey Freefall" model is included. Set `FREEFALL_WAKEWORD_MODEL` to the path of a compatible custom ONNX model. The detector fails closed if the variable is unset, the model is missing, or the model cannot be loaded; it never substitutes a different phrase.

Install the optional runtime and microphone support from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[wakeword,voice]"
```

The wake-word dependency is pinned to openWakeWord 0.6.0. The package does not download wake-word models automatically.

## Persistent listener

After installing the dependencies and supplying a trained model:

```powershell
$env:FREEFALL_WAKEWORD_MODEL = "C:\models\hey-freefall.onnx"
freefall listen
```

Optional settings include `--wake-threshold` (default 0.75), `--stt`, `--stt-language`, `--provider`, and `--decider`. The listener is dry-run only. Each recognized command starts a fresh Freefall run; no live input injection is exposed by this command. Press Ctrl+C to stop.

## Validation

Evaluate with real positive recordings and negative audio (ordinary speech, similar phrases, TV, music, fans and keyboard noise). Measure false activations per hour and missed detections for the actual microphone and environment. A wake match may only open command capture; it must never authorize computer actions.

`PersistentWakeSession` consumes audio continuously while a command is processed, so the microphone queue does not build up stale audio. It requires stable-rate mono PCM16 chunks and invokes the callback only after a wake detection and a complete EnergyVAD utterance. The microphone source uses a bounded newest-audio queue.

The caller owns microphone lifecycle, Brain and SafetyGate construction, and emergency-stop monitoring. The CLI listener currently stops with Ctrl+C; the standard per-command Freefall run retains its existing safety monitor and confirmation behavior. Do not treat wake detection as authorization for actions.
