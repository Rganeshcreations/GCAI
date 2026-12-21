# Freefall 2.0 — delivery tracker

This tracker is intentionally evidence-based. Check an item only after the code, tests, and CI evidence exist.

## Existing realtime-agent foundation (audit before adding duplicates)
- [x] Confirmed existing LiveAgent realtime multimodal loop and `act` / `find` / `check` / `say` / `draw` / delegated `task` tools in `src/freefall/live/agent.py`.
- [x] Confirmed OpenAI Realtime, Gemini Live and Qwen realtime backend modules.
- [x] Confirmed existing screen-target resolver and delegated task/service infrastructure.
- [ ] Run end-to-end Windows live-session validation and close all discovered gaps.
- [ ] Verify every realtime and delegated action path shares the intended safety, approval and cancellation guarantees.

## Baseline
- [ ] Capture branch head and CI job results.
- [x] Audit the persistent wake-word CLI integration against the existing command contracts; add an explicit guarded `listen --live` path into the existing live planner.
- [ ] Resolve Ruff formatting only in files changed by the wake-word work.
- [ ] Investigate the Windows benchmark regression without weakening benchmark thresholds.
- [ ] Verify audio stream cancellation and emergency-stop behavior.
- [ ] Verify all existing CLI, desktop, protocol, and native client workflows.

## Voice
- [ ] Versioned activation/autonomy configuration with backwards-compatible migration and explicit connection from local wake detection into the existing realtime session.
- [ ] Local wake-word model for “Hey Freefall”, licensed and checksummed (no trained model or provenance supplied; optional SHA-256 pinning is implemented).
- [x] Missing model/runtime produces a clear unavailable state; optional expected SHA-256 is validated before model loading.
- [x] Explicit microphone input selection by sounddevice index or exact name; [ ] device-loss recovery.
- [x] Local wake-word loop, bounded microphone buffering, VAD and configured STT handoff are implemented and unit-tested; production model and hardware validation remain separate gates.
- [x] Wake-session cancellation, guarded live command entry and deterministic microphone generator cleanup are implemented; hardware-level device-loss and full emergency-stop validation remain open.
- [ ] Optional speech output and interruption of speech output.
- [ ] Microphone indicator and privacy controls.

## Perception
- [x] Existing platform-neutral frame and capture contracts identified.
- [x] Existing live frame pump, frame-change handling, target resolver and screen verification tools identified.
- [ ] Validate Windows active-window/display metadata and target binding end to end.
- [ ] Validate freshness, screen-change evidence, stale-frame rejection and capture failure recovery.
- [ ] Audit app exclusion and sensitive-field redaction across every realtime provider path.
- [ ] Verify explicit consent and local/remote data-flow disclosure for continuous live sessions.

## Execution
- [x] Existing command grammar, typed command parser, native input adapters and safety gate identified.
- [x] Existing live `act` tool, delegated task tool, task store and completion verifier identified.
- [ ] Verify bounded typed plans and task ledger across realtime and delegated workflows.
- [ ] Verify preconditions and postconditions are checked with fresh screen evidence.
- [ ] Verify approval broker covers sensitive actions in every live and delegated path.
- [ ] Verify emergency stop cancels realtime tools, planner work, audio streams and further dispatch.
- [ ] Verify retry/replan policy avoids duplicate non-idempotent actions.

## Developer agent
- [ ] Audit existing developer-agent and MCP/repository capabilities before adding a parallel implementation.
- [ ] Verify repository/workspace authorization and filesystem boundaries.
- [ ] Verify read, search, edit, and test tools operate only in authorized workspaces.
- [ ] Verify diff review and reproducible test evidence.
- [ ] Require approval before push, publish, merge, install, credential access, or destructive cleanup.

## Release
- [ ] Windows-first UI and onboarding.
- [ ] Cross-platform regression suite.
- [ ] Privacy and security review.
- [ ] Installer, upgrade, rollback, and release validation.

## Known blocker

The current wake-word implementation expects a custom ONNX model via `FREEFALL_WAKEWORD_MODEL`. The repository state inspected for this tracker does not establish that a trained “Hey Freefall” model is available. Do not claim always-on wake detection is production-ready until a licensed model is supplied or trained, packaged, checksum-verified, and tested against false-accept/false-reject datasets.


## Independent repository audit — 2026-12-21

- [x] Rechecked the open draft PR, feature branch head, handoff document and current CI jobs through GitHub.
- [x] Confirmed `freefall listen --live` currently transcribes the command and calls the existing `_run_async` planner path; it does **not** start the server session's realtime `LiveAgent`. Direct wake-to-realtime integration remains open.
- [x] Confirmed `Session.live_start()` already enforces provider egress and refuses remote Live audio when the local-voice-only setting is active; reuse this lifecycle rather than bypassing it.
- [x] Confirmed `LiveAgent.feed_audio()` expects PCM16 24 kHz and the wake microphone source currently yields PCM16 16 kHz. A single-stream handoff and tested resampling are still required.
- [x] Repaired Ruff's two reported formatting violations in `tests/test_wakeword.py` and `tests/test_wakeword_session.py` on the feature branch. The new lint job is running; do not mark lint resolved until it passes.
- [x] Confirmed dependency-review continues to fail with GitHub API `403 Forbidden`. This is a repository/Dependency Graph permission or availability issue; it is not evidence of a dependency vulnerability. Requires repository-side investigation if it persists.
- [ ] Full CI and CodeQL on the updated head are still pending/in progress; capture final results before release claims.

The audit above is limited to the code paths and CI evidence inspected in this pass. Remaining workstreams still require full path-by-path audit, implementation and tests; this section is not a completion declaration.


## Upstream Freefall comparison — 2026-12-21

Audited [walidboulanouar/freefall](https://github.com/walidboulanouar/freefall/tree/main), upstream main tree SHA `67d375713405aab12cea4bc5eadab121d822af71`.

### Existing upstream capabilities to reuse — not new GCAI implementation tasks
- [x] Realtime multimodal LiveAgent and OpenAI/Gemini/Qwen provider adapters: `src/freefall/live/agent.py`, `src/freefall/live/*.py`.
- [x] Live session lifecycle, provider egress checks and local-STT/remote-Live refusal: `src/freefall/server/session.py`.
- [x] Voice/STT/VAD/local speech stack: `src/freefall/audio/`.
- [x] Screen frame pipeline, capture, AX/UIA/AT-SPI grounding, action and verification tools.
- [x] Safety gates, confirmation, killswitch, delegated tasks and cancellation paths.
- [x] Privacy/private-app capture, secure-field filtering and consent mechanisms.
- [x] MCP server and task/status/stop tools.
- [x] Windows and Linux native clients, installer/package and platform E2E suites (platforms documented as preview).
- [x] macOS mic capture, device selection/fallback, Live voice, settings and privacy controls.
- [x] Codex provider and MCP connectivity for external agents.

### Genuine gaps / integration work
- [ ] Persistent local “Hey Freefall” wake-word model and evaluated always-on detection. No production wake model or wake-word session files were found in the upstream main tree inspected.
- [ ] Connect the GCAI wake detector to upstream `Session.live_start/live_stop` and existing `LiveAgent`, not just the ordinary planner path.
- [ ] Single-microphone live handoff/resampling with correct PCM16 mono 24 kHz input. Upstream macOS app MicStreamer already emits 24 kHz; upstream docs say headless Windows/Linux Live does not transmit mic audio. Do not claim generic 16->24k conversion is absent from all upstream code: `src/freefall/audio/sources.py` already has a resample helper, but the wake-to-live handoff is not implemented.
- [ ] Real-hardware Windows microphone handoff/device recovery and full GCAI integration tests.
- [ ] Verify (not rebuild) cross-platform UIA, display/multi-monitor, AT-SPI, Wayland/PipeWire and privacy behavior in target build.
- [ ] Add workspace-scoped repository inspection/edit/diff/test operations to Codex/MCP foundation. Existing Codex provider documented in README is restricted/read-only; this is not equivalent to a full coding agent.
- [ ] Full cross-entrypoint approval, cancellation, race and idempotency audit.
- [ ] Production wake model provenance, licensing and false accept/reject evaluation.
- [ ] Integrated GCAI release validation, installer/upgrade/rollback and Windows-first real-device acceptance.

### Upstream limitations to preserve in release claims
- Upstream README calls Live mode a preview and notes OpenAI Realtime had not been run against live API in the audited snapshot.
- Upstream README identifies Windows and Linux as preview. Windows docs describe display-scale assumptions and fixture-based E2E; do not treat hosted tests as physical-device validation.
- The upstream headless Live client on Windows/Linux is documented as screen-only; it does not stream mic audio.
- A local on-device STT selection disables Live when Live would send voice remotely.

This comparison identifies code presence and documented behavior only. It does not prove runtime correctness of every upstream subsystem or its integration into GCAI. Each checkbox needs target-repository test evidence.
