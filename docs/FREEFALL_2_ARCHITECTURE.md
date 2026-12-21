# Freefall 2.0 — implementation architecture

Status: implementation contract for the 2.0 workstream. This document does not claim that the features below are already implemented.

## Product target

Freefall 2.0 is a Windows-first, cross-platform, voice-first desktop agent. A user can say “Hey Freefall”, speak a natural-language task, and let Freefall observe the authorized desktop, plan a sequence, operate approved apps, verify the outcome, recover from recoverable failures, and explain what happened.

The operating mode is **supervised_full**:
- Freefall may plan and execute ordinary, reversible desktop work within the user's configured workspace.
- A wake phrase starts a request; it is never authorization for a sensitive action.
- Sensitive, destructive, externally visible, financial, credential, installation, publication, and Git push operations require a clear approval step.
- A visible and reliable stop control must interrupt capture, planning, and action execution.

## Non-negotiable compatibility rules

1. Preserve the existing Python brain, provider adapters, configuration format, CLI commands, protocol schemas, and run logs.
2. Preserve the Rust desktop clients and their platform-specific capture/input backends. Do not replace working native code with a Python-only implementation.
3. Add new behavior behind explicit configuration and capability checks. Existing push-to-talk, typed requests, dry-run, Guide, Background, Drive, and demo flows must continue to work.
4. Keep optional runtimes optional. Missing microphone, wake-word, speech, accessibility, or model dependencies must produce actionable diagnostics, not crash unrelated workflows.
5. Never silently change a dry-run into live input injection.
6. Do not commit user credentials, recordings, screenshots, trained personal voice data, or proprietary wake-word weights.

## Existing building blocks to extend

| Responsibility | Existing code to preserve and extend |
|---|---|
| CLI and orchestration | `src/freefall/cli.py` |
| Configuration | `src/freefall/config.py` |
| Speech input adapters | `src/freefall/audio/stt.py`, `src/freefall/audio/local_speech.py` |
| Microphone/WAV streams | `src/freefall/audio/sources.py` |
| Wake detection | `src/freefall/audio/wakeword.py` |
| Persistent wake session | `src/freefall/audio/session.py` |
| Voice activity detection | `src/freefall/audio/vad.py` |
| Safety policy and kill switch | `src/freefall/safety/` |
| User interruption | `src/freefall/act/interrupt.py` |
| Screen capture | `src/freefall/capture/` |
| Desktop control | `src/freefall/act/` and `clients/` |
| Agent service / protocol | existing brain, server, protocol and client packages |

Before modifying any of these interfaces, add characterization tests for the current behavior.

## Target runtime architecture

```text
Local wake-word listener
        |
        v
Audio session -> VAD -> configured STT -> request transcript
                                      |
                                      v
                              Brain / task planner
                                      |
                         typed plan + action intents
                                      |
                                      v
                   policy + permissions + approval broker
                                      |
                                      v
                 platform capability adapter / executor
                                      |
                                      v
                      fresh screen + app state evidence
                                      |
                                      v
                  verifier -> continue / re-plan / stop
                                      |
                                      v
                       spoken + visible response
```

### Voice service

- Wake-word inference runs locally and continuously; raw microphone audio is not sent to a hosted service just to detect the wake phrase.
- Only after wake detection does the configured STT path receive the utterance. Show whether STT is local or hosted before first use.
- Support interruption, timeout, device loss, audio-device changes, and graceful shutdown.
- Keep microphone ownership in one service. Do not open competing input streams.
- Use bounded queues and explicit back-pressure; never accumulate unbounded stale audio.
- Provide an explicit microphone-active indicator and a global disable switch.

### Perception and desktop control

- Use the existing platform capture and input backends. The orchestrator must not call raw OS injection APIs directly.
- Every observation carries timestamp, display identity, dimensions, and capture provenance.
- Every action is checked against current permissions and safety policy immediately before dispatch.
- After a state-changing action, obtain fresh evidence before deciding the next step.
- On Windows, capability detection must distinguish normal and elevated target windows. Do not request administrator privileges by default.

### Planner and execution

- Convert a natural-language request into a bounded, typed task plan with explicit success conditions.
- Each step has a stable ID, preconditions, action, expected postcondition, risk level, timeout, and retry policy.
- Execute one step at a time unless the action adapter explicitly declares safe concurrency.
- On mismatch, take a new observation and re-plan within a bounded retry budget. Never blindly replay a possibly completed click, payment, send, or delete.
- Keep the existing model-provider abstraction; model choice is configuration, not hard-coded into the agent.

### Safety and approvals

Default automatic actions: read permitted screen state, search/browse, open ordinary apps, navigate, type into non-sensitive fields, and edit files inside an explicitly authorized workspace.

Require approval: sending/publishing, purchases/payments/trades, deleting or overwriting important data, installing software, changing security settings, entering credentials, sharing private data, pushing Git commits, merging PRs, or any action whose impact is unclear.

Approval must show the exact action, target, and consequence. Approval is scoped to that action only, expires, and cannot be inherited from the wake phrase or a previous unrelated task.

Emergency stop must:
- cancel pending planner work;
- stop new tool dispatch immediately;
- cancel the active action where the backend supports cancellation;
- close microphone streams and release input hooks;
- leave a local audit event without recording secrets.

## Configuration contract

Add a versioned configuration section rather than changing existing defaults implicitly:

```toml
[agent]
autonomy = "supervised_full"
platform_priority = "windows"
verify_actions = true
max_replans = 2

[voice]
activation = "always"
wakeword_model = ""
wakeword_threshold = 0.75
stt = "off"
speak_replies = false
local_wakeword_only = true
microphone_indicator = true

[privacy]
screen_capture = "on_request"
retain_audio = false
retain_screenshots = false
redact_secrets = true
```

These values are proposed defaults, not an assertion that this schema is already supported. Migration must preserve old configuration files and reject unknown unsafe autonomy values.

## Phased delivery and acceptance gates

### Phase 0 — baseline and branch integrity
- Record the current branch head and CI baseline.
- Fix only failures introduced by the wake-word branch; do not reformat unrelated files.
- Verify Windows, macOS, Linux, Rust, Swift, packaging, dependency, secret-scan, and workflow checks.
- Confirm the feature branch history and keep the unrelated `main` history untouched.

Gate: baseline tests are repeatable and existing workflows are unchanged.

### Phase 1 — persistent voice lifecycle
- Complete local wake model packaging/training provenance and model integrity checks.
- Add explicit voice activation configuration, microphone device selection, state events, and clean cancellation.
- Add unit tests for wake detection, no-speech, timeouts, handler failures, device failures, stop during idle, and stop during processing.

Gate: local wake detection and voice command capture work on supported Windows hardware; no audio leaves the device before STT is invoked.

### Phase 2 — desktop observation
- Add a platform-neutral observation contract over existing capture backends.
- Identify active app/window and display; attach timestamps and freshness.
- Add redaction/exclusion policy and privacy indicator.

Gate: capture works on Windows with permission/capability diagnostics and no screen is transmitted without the configured consent.

### Phase 3 — safe action execution
- Add typed action intents and route them through existing safety gates and native clients.
- Add approval broker and action cancellation.
- Add precondition and postcondition verification.

Gate: dry-run remains non-injecting; live execution is opt-in; risky actions are blocked until approved.

### Phase 4 — autonomous task loop
- Add bounded planner state, step ledger, retries, evidence-based completion checks, and replanning.
- Keep task state local and redact secrets from logs.

Gate: deterministic integration fixtures prove task success, recovery, stop, and no duplicate non-idempotent actions.

### Phase 5 — developer agent
- Add repository-scoped inspect/edit/test workflows using the same plan, permission, and approval contracts.
- Run tests and lint in a sandboxed workspace; show diffs before Git push or PR merge.
- Require approval for external publication and destructive Git operations.

Gate: a fixture repository task can be inspected, changed, tested, and summarized without modifying unrelated files.

### Phase 6 — desktop experience and release
- Add Windows-first voice status, task timeline, approvals, history, settings, privacy controls, and emergency stop.
- Keep native macOS and Linux experiences functional.
- Add signed/reproducible release and upgrade/rollback checks.

Gate: clean-machine install, permission onboarding, offline wake-word path, upgrade, and rollback pass on Windows; cross-platform CI remains green.

## Required engineering evidence

Every phase must include:
- unit tests for normal and failure paths;
- platform integration tests or documented hardware limitations;
- security/privacy review for new data flows;
- CI evidence linked to the commit;
- user-facing documentation and migration notes;
- a list of features not yet supported.

A feature is not complete because its code compiles. It is complete only when its acceptance gate passes on the target platform.
