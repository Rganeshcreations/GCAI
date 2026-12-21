# Freefall 2.0 — delivery tracker

This tracker is intentionally evidence-based. Check an item only after the code, tests, and CI evidence exist.

## Baseline
- [ ] Capture branch head and CI job results.
- [ ] Audit the current wake-word CLI integration and all existing command argument contracts.
- [ ] Resolve Ruff formatting only in files changed by the wake-word work.
- [ ] Investigate the Windows benchmark regression without weakening benchmark thresholds.
- [ ] Verify audio stream cancellation and emergency-stop behavior.
- [ ] Verify all existing CLI, desktop, protocol, and native client workflows.

## Voice
- [ ] Versioned activation/autonomy configuration with backwards-compatible migration.
- [ ] Local wake-word model for “Hey Freefall”, licensed and checksummed.
- [ ] Model setup/status diagnostics; no model file or runtime means a clear disabled state.
- [ ] Device selection and device-loss recovery.
- [ ] Local wake-word loop, bounded buffering, VAD, STT handoff.
- [ ] Interrupt, stop, and graceful microphone release.
- [ ] Optional speech output and interruption of speech output.
- [ ] Microphone indicator and privacy controls.

## Perception
- [ ] Platform-neutral observation schema.
- [ ] Windows active-window and display metadata.
- [ ] Freshness checks and screen-change evidence.
- [ ] App exclusion and sensitive-field redaction.
- [ ] Explicit consent and local/remote data-flow disclosure.

## Execution
- [ ] Typed action plan and bounded task ledger.
- [ ] Existing native input adapters used for all input.
- [ ] Precondition and postcondition verification.
- [ ] Approval broker for sensitive actions.
- [ ] Emergency stop cancels planner and prevents further dispatch.
- [ ] Retry policy avoids duplicate non-idempotent actions.

## Developer agent
- [ ] Repository/workspace authorization.
- [ ] Read, search, edit, and test tools.
- [ ] Diff review and test evidence.
- [ ] Approval before push, publish, merge, install, or destructive cleanup.

## Release
- [ ] Windows-first UI and onboarding.
- [ ] Cross-platform regression suite.
- [ ] Privacy and security review.
- [ ] Installer, upgrade, rollback, and release validation.

## Known blocker

The current wake-word implementation expects a custom ONNX model via `FREEFALL_WAKEWORD_MODEL`. The repository state inspected for this tracker does not establish that a trained “Hey Freefall” model is available. Do not claim always-on wake detection is production-ready until a licensed model is supplied or trained, packaged, checksum-verified, and tested against false-accept/false-reject datasets.
