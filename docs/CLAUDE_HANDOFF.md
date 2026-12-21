# Claude Code Handoff — Freefall 2.0

> **Purpose:** Give Claude Code (or another repository-capable coding agent) an evidence-based project brief, ask it to independently verify every claim against the code, and then complete the remaining implementation on the existing feature branch.
>
> **Status snapshot:** 2026-12-21  
> **Repository:** [Rganeshcreations/GCAI](https://github.com/Rganeshcreations/GCAI)  
> **Working branch:** `feature/freefall-2.0-agent-foundation`  
> **Open draft PR:** [#1 — Freefall 2.0: agent architecture and cancellable voice foundation](https://github.com/Rganeshcreations/GCAI/pull/1)  
> **PR base:** `feature/persistent-hey-freefall` (do not retarget to `main`)  
> **Snapshot commit:** `408acb8a06d456ecae741f655e81599bb8d12900`

This is a handoff and work order, **not a claim that Freefall 2.0 is complete**. The source code and tests are the authority. If this document disagrees with the implementation, report the discrepancy and update this document and the delivery tracker.

---

## 1. Product vision

Freefall 2.0 is intended to be a Windows-first, cross-platform, voice-first desktop and developer agent. The desired user experience is:

1. The user says **“Hey Freefall”**.
2. A local wake-word detector recognises the phrase while idle.
3. Freefall captures the user's command and understands natural language.
4. It observes the screen and the active application, grounds targets, and creates a bounded plan.
5. It executes permitted actions through the existing native platform backends.
6. It verifies outcomes using fresh screen/application evidence.
7. If an action fails or the screen changes, it safely recovers or replans.
8. It reports what happened, what did not happen, and why.
9. It can also act as a repository-aware developer agent: inspect, plan, edit, run tests, diagnose failures, and present diffs.

Target configuration goals from the product brief:
- Autonomy target: `supervised_full`.
- Wake activation target: `always` (local wake detection while idle).
- Preserve existing macOS, Windows and Linux behavior; do not build a duplicate agent stack.

**Important:** A wake phrase is not authorization. It must never approve a sensitive action.

## 2. Existing architecture — inspect before changing

The repository already contains a substantial agent and desktop foundation. Do not replace it or create parallel implementations without proving the existing path cannot meet a requirement.

### Python agent and server

Inspect these areas first:

- `src/freefall/live/agent.py` — realtime multimodal agent, audio/frame loops, tool dispatch and lifecycle.
- `src/freefall/live/base.py`, `interactions.py` — realtime contracts and interaction types.
- `src/freefall/live/openai.py`, `gemini.py`, `qwen.py`, `fake.py` — realtime provider backends.
- `src/freefall/live/resolve.py` — UI target grounding.
- `src/freefall/server/session.py` — session lifecycle, live start/stop, modes, approval gates, task store and routines.
- `src/freefall/server/routines.py` and `src/freefall/tasks/` — delegated tasks and routines.
- `src/freefall/audio/session.py` — persistent wake-session state and cancellation.
- `src/freefall/audio/sources.py` — microphone stream source and device selection.
- `src/freefall/audio/wakeword.py` — ONNX wake detector and checksum validation.
- `src/freefall/cli.py` — CLI entry points, including `freefall listen`, `--live`, `serve`, and doctor.
- Existing brain, protocol, command parser, safety gate, native capture/input adapters and test suites.

The existing `LiveAgent` accepts PCM16 24 kHz audio through its audio queue. The persistent wake listener currently captures 16 kHz audio for local detection/STT. The live agent is started through the existing server session lifecycle and expects a session with the relevant screen-frame source. **Inspect the current code and design the handoff so there is one microphone owner/stream, correct resampling, explicit data-flow consent, and deterministic cancellation. Do not open a second competing microphone stream.**

### Native desktop app

The app is not an empty shell. Inspect the Swift implementation and tests before proposing new UI or controls:

- `app/Sources/FreefallClient/Audio.swift`
- `app/Sources/FreefallClient/LiveSupport.swift`
- `app/Sources/FreefallClient/ClientSession.swift`
- `app/Sources/FreefallClient/BrainConnection.swift`
- `app/Sources/FreefallClient/Capture.swift`
- `app/Sources/FreefallClient/Executor.swift`
- `app/Sources/FreefallCore/Protocol.swift`, `Safety.swift`, `Disclosure.swift`, `InputReadiness.swift`
- `app/Sources/FreefallApp/OnboardingView.swift`, `SettingsView.swift`, `SpeechModel.swift`, `UpdateController.swift`
- Existing tests under `app/Tests/FreefallAppTests`, `FreefallClientTests`, and `FreefallCoreTests`.

There are existing onboarding, settings, speech, update, secure-field masking, capture, input and live-session tests. Determine which requirements are already met and which have real gaps.

---

## 3. What is implemented in the current feature work

The following changes are present in the feature branch at the snapshot commit. Claude must still inspect the actual code and run tests rather than relying only on this list.

| Area | Present implementation | Limit / qualification |
|---|---|---|
| Persistent wake listener | Local wake-session loop, VAD and configured STT handoff | A production “Hey Freefall” model is not included |
| Safe default | `freefall listen` defaults to dry-run | Real actions require explicit `--live` opt-in |
| Live CLI guard | Interactive per-command confirmation; rejects fake/scripted providers; requires emergency-stop monitor | This enters the guarded planner path, not the desktop realtime LiveAgent |
| Model integrity | Optional `FREEFALL_WAKEWORD_SHA256` check for supplied ONNX model | Does not provide or validate model quality/licensing |
| Diagnostics | Wake-model readiness surfaced by `freefall doctor` | Model remains unavailable if no valid model is supplied |
| Microphone selection | `--mic-device` supports sounddevice index or exact device name | Hardware device-loss recovery is not established |
| Microphone cleanup | Microphone async generator is closed deterministically | Real hardware cancellation still requires Windows testing |
| Wake-session cancellation | Session can cancel an in-flight handler and stop | Full end-to-end emergency-stop across realtime, planner, audio and delegated work remains to be verified |
| Visible CLI state | Terminal prints mic on/off, local wake standby, listening/processing states, selected mic and configured STT | This is not a complete desktop privacy indicator/settings experience |
| Automated tests | Tests added for checksum, mic selection/cleanup, wake cancellation and live-mode prerequisites | Current CI is not green; see section 6 |

Existing repository foundations (not newly created by this feature branch) include the realtime multimodal `LiveAgent`, OpenAI/Gemini/Qwen backends, screen frame pump and resolver, action tools such as `act`, `find`, `check`, `say`, `draw` and delegated `task`, server sessions/task store, native clients and platform adapters. Verify exact behavior and safety coverage in code.

## 4. Remaining implementation and verification work

These are the known open workstreams. Claude must inspect each and split it into small PR-sized commits where practical. Do not mark a task complete merely because a class or interface exists.

### P0 — unblock correctness and CI

- [ ] Fix the current Ruff format failure in `tests/test_wakeword.py` and `tests/test_wakeword_session.py`; run `make ci-lint` and verify the entire repository passes.
- [ ] Investigate dependency-review failure. The latest observed failure is GitHub API `403 Forbidden` from dependency-review, not evidence of a vulnerable dependency. Determine whether repository permissions/configuration can be fixed safely; document if an administrator action is required.
- [ ] Wait for and inspect every CI job and CodeQL result on the latest commit. Fix code/test failures; do not treat cancelled or in-progress runs as passing.
- [ ] Run the full Python, Rust, Swift, Windows, macOS and Linux checks available in CI. Preserve existing test coverage and thresholds.

### P0 — wake-to-realtime integration

- [ ] Trace the complete `freefall listen` path and `Session.live_start/live_stop` lifecycle.
- [ ] Design and implement a single-owner microphone pipeline: local wake detection while idle, then safe handoff into realtime voice after activation.
- [ ] Correctly convert/resample captured 16 kHz PCM to the LiveAgent's expected 24 kHz format, with tests for sample count, channel format, clipping/overflow and cancellation.
- [ ] Ensure no parallel microphone streams, unbounded buffers or leaked tasks.
- [ ] Define and enforce the explicit consent/configuration gate for sending microphone audio to a remote realtime provider. Local wake detection must remain local. Never silently change the configured privacy mode.
- [ ] Return cleanly to local standby after the realtime turn ends; verify repeated activation, timeout, provider failure and user interruption.
- [ ] Use existing server/session lifecycle and provider resolution. Do not bypass safety gates or create a second realtime agent.

### P0 — safety, approvals and stop behavior

- [ ] Audit every realtime and delegated action path for a shared approval policy.
- [ ] Require explicit approval for sending/publishing, purchases/payments/financial actions, deleting or overwriting important data, installs, external sharing, credentials, security changes, Git push/merge and other consequential actions.
- [ ] A wake phrase or ordinary spoken command must never satisfy an approval prompt.
- [ ] Verify emergency stop cancels planner work, realtime tool calls, delegated tasks, audio capture/output, queued commands and future dispatch. It should prevent new work after activation and release microphone/hooks where possible.
- [ ] Verify retries/replans cannot duplicate non-idempotent actions. Use idempotency or explicit confirmation where needed.
- [ ] Test cancellation races, provider disconnect, app close, device removal and task timeout.

### P1 — perception and desktop reliability

- [ ] Validate Windows active-window/display metadata, screen capture, target grounding and coordinate mapping end-to-end.
- [ ] Reject stale frames and verify postconditions against fresh evidence.
- [ ] Audit sensitive-field masking, app exclusion and privacy redaction across all provider paths (not just one backend).
- [ ] Verify capture failure, display changes, lock screen, secure fields and permission revocation fail safely.
- [ ] Audit microphone device-loss recovery and reinitialization on Windows.

### P1 — user experience and voice

- [ ] Provide clear desktop microphone/listening/processing indicators and an always-available global disable/stop control.
- [ ] Ensure onboarding/settings clearly disclose what stays local and what is sent to which provider, and obtain consent before remote audio/screen transmission.
- [ ] Verify spoken response, interruption/barge-in, speech stop and voice settings; reuse existing speech implementation.
- [ ] Ensure the app handles missing microphone permission, unavailable devices and provider failures with actionable messages.

### P1 — developer agent

- [ ] Audit existing MCP/repository/developer-agent capabilities first.
- [ ] Implement or complete workspace-scoped repository inspection, search, planning, editing, diff review, test execution and failure diagnosis.
- [ ] Enforce filesystem/workspace authorization and prevent path traversal or access outside the approved workspace.
- [ ] Keep credentials out of logs, prompts, test artifacts and commits.
- [ ] Require approval for push, merge, publish, destructive cleanup, install, credential access and security-sensitive changes.
- [ ] Produce reproducible test evidence and a concise completion report.

### P2 — model and release readiness

- [ ] Obtain or train a legitimate “Hey Freefall” wake model with documented provenance, license and evaluation dataset. Do not invent model weights or use fabricated voice samples.
- [ ] Measure false accepts/false rejects, noise robustness, latency and CPU use across representative microphones. Document thresholds and limitations.
- [ ] Package model assets only after licensing, provenance, checksum and distribution review.
- [ ] Complete cross-platform regression, Windows-first onboarding, installer, upgrade, rollback and release acceptance.
- [ ] Test actual Windows hardware: microphone, display capture, active-window targeting, app control, interruption, emergency stop, sleep/resume and device removal.

---

## 5. Required safety and engineering rules

1. **Preserve the existing product.** Audit first; do not rewrite working systems or remove current features to make a test pass.
2. **No false completion.** Every checkbox needs code evidence, tests and CI evidence. Mark hardware/model/permission-dependent work as blocked until actually validated.
3. **No fake model.** Never fabricate or commit trained ONNX weights. Record model source, license, checksum and evaluation.
4. **Privacy by default.** Wake detection should be local. Remote audio/screen streaming requires clear disclosure and explicit user consent/configuration.
5. **Least privilege.** Operate only in the approved workspace and through existing native/safety abstractions.
6. **Approval boundaries.** Never auto-approve irreversible or sensitive actions. Never push/merge or publish without explicit user approval.
7. **Stop means stop.** Emergency stop must prevent new dispatch and cancel active work wherever possible.
8. **Cross-platform compatibility.** Do not make Windows changes that silently regress macOS or Linux.
9. **Production-quality tests.** Add unit, integration and regression tests for success, failure, cancellation and races.
10. **Small auditable commits.** Keep the existing branch and PR. Do not commit secrets, personal data, raw recordings or screenshots.

## 6. Observed GitHub validation at the snapshot

Latest observed branch head: `408acb8a06d456ecae741f655e81599bb8d12900`.

Latest observed CI run: [50789898589](https://github.com/Rganeshcreations/GCAI/actions/runs/50789898589). At the time inspected:
- schema, MSI, install, audit, gitleaks, leak-scan, workflows and Linux E2E had succeeded;
- Swift had succeeded;
- Rust Ubuntu, Python macOS, Python Ubuntu, Python Windows, Rust Windows and Rust macOS were still in progress;
- lint failed because Ruff format check found `tests/test_wakeword.py` and `tests/test_wakeword_session.py` unformatted (Ruff lint itself passed);
- dependency-review failed with GitHub API 403 Forbidden.

Latest observed CodeQL run [50789898679](https://github.com/Rganeshcreations/GCAI/actions/runs/50789898679) was queued at the time inspected.

**These are historical snapshot observations, not current CI status.** Re-check current branch head and runs before acting. Do not report the older in-progress jobs as successful.

## 7. Claude execution instructions

Claude: treat this document as a starting brief, not unquestionable truth. Your first responsibility is to independently verify it against the current repository.

### Phase A — independent audit

1. Fetch the latest branch and inspect git status, commit history, PR base/head and current CI.
2. Read the delivery tracker, README, architecture files and tests referenced above.
3. Build a table with: requirement, actual implementation path, test evidence, missing behavior, risk, status.
4. Correct this handoff and `docs/FREEFALL_2_DELIVERY_TRACKER.md` where the source code contradicts the snapshot.
5. Identify existing functionality that already satisfies requirements. Do not duplicate it.

### Phase B — implement

1. Fix P0 CI failures first and rerun the exact failing checks.
2. Implement the wake-to-realtime handoff using the existing session architecture and a single microphone stream.
3. Add safety/approval/cancellation tests before enabling autonomous behavior.
4. Continue through perception, desktop UX, developer-agent and release workstreams in priority order.
5. Keep changes small, reviewable and on `feature/freefall-2.0-agent-foundation` (or a clearly named child feature branch if the user explicitly requests one). Preserve PR #1 and its base branch.
6. Never merge, push to `main`, publish a release, change repository secrets/settings, or perform external/destructive actions without the user's explicit approval.

### Phase C — verify and report

For each completed item, record:
- files and symbols changed;
- tests added/changed;
- exact commands run and exit codes;
- CI workflow run links and final job conclusions;
- remaining risks and manual steps.

At the end, provide:
- verified completed tasks;
- remaining tasks and blockers;
- current branch/commit/PR;
- full CI/CodeQL summary;
- exact Windows system-testing checklist;
- whether the build is safe for user testing or not.

**Do not say “Freefall 2.0 complete” until all release gates pass.** Hardware validation and model evaluation must be reported separately from hosted CI.

---

## 8. Windows system-testing acceptance checklist

Only after the code and CI gates are ready, run these tests on the user's Windows machine:

- [ ] Install/upgrade/uninstall and rollback on a clean supported Windows environment.
- [ ] `freefall doctor` accurately reports permissions, microphone, providers and wake model state.
- [ ] Microphone selection by default, index and exact name.
- [ ] Local wake standby does not stream microphone audio to a remote provider.
- [ ] Wake phrase detection under quiet, noisy and multi-speaker conditions.
- [ ] Voice handoff to realtime session uses one microphone stream and correct audio format.
- [ ] Repeated wake, silence timeout, speech interruption and return to standby.
- [ ] Screen capture and active-window targeting across displays, scaling and window movement.
- [ ] Secure-field masking, app exclusion and privacy disclosures.
- [ ] Routine permitted app actions and post-action verification.
- [ ] Sensitive action prompts cannot be bypassed by wake phrase or planner.
- [ ] Emergency stop cancels active and queued work and releases audio/input resources.
- [ ] Provider/network loss, microphone removal, sleep/resume and permission revocation.
- [ ] Logs and diagnostics contain no API keys, raw audio, private screenshots or sensitive text.

Record Windows version/build, hardware and driver details, test commands, outcomes and reproducible logs (redacted). Do not mark hardware tests passed without running them.

---

## 9. Current delivery tracker

Keep the detailed tracker in [`docs/FREEFALL_2_DELIVERY_TRACKER.md`](FREEFALL_2_DELIVERY_TRACKER.md). Update it as implementation and verification progress. This handoff is the Claude-facing overview and execution contract.
