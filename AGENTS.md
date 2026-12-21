# Vector Live development instructions

Read VECTOR-HANDOFF.md for product decisions and roadmap context. Check the current branch, working tree and latest commits first. The handoff describes a point in time. Verify current behavior against source, tests, README.txt, ARCHITECTURE.md, RELEASE-REVIEW.md and windows/BUILD.md. Flag material conflicts before changing direction.

## Scope and releases

- Work on the version and scope the owner requests. A roadmap item is a proposal until approved. Never start the next version just because the current one is done.
- The owner controls publication. Do not push, tag, publish, change access, or distribute installers without authorization for that action. Preserve unrelated edits. Never force-push over someone else's work.
- Keep the public tree free of credentials, local profiles, logs, recordings, Atlas memory, personal models, manufacturer marks, build folders and installers. Review staged files. Do not choose a project license on the owner's behalf.
- Keep the handoff current when decisions change. Distinguish verified behavior, estimates, proposals and known gaps.

## Product boundaries

- Vector assists the player. Flight Director and forecasts provide guidance only. Do not restore autopilot, automatic takeoff or landing, input injection, joystick passthrough, Axis Lab, flight bindings or deferred execution. Any game action needs the game's permission, Vector's permission and an explicit user tap or Atlas confirmation for that action. Keep replay and previews isolated.
- Use supported telemetry. Treat missing, stale and default-valued fields carefully. Label inferred values, hide unsupported widgets and never fill gaps with plausible-looking live data.
- Keep configuration in the local Control Center. Preserve responsive, low-clutter touch displays, live changes, saved preferences and a single launcher. Keep optional hardware, cloud AI and LAN features optional. Keep credentials and administrative operations off the LAN deck.
- Preserve push-to-talk as the default. Keep open mic opt-in and paid cloud work request-driven. Never log secrets or private dialogue to diagnostics.

## Verification

- Review release-files.txt when adding, moving or removing packaged files. It controls the isolated regression copy. Check Windows packaging separately.
- With dependencies and Node.js installed and Vector closed, run `.venv\Scripts\python.exe run_checks.py` on Windows or `python run_checks.py` in an appropriate environment. Add targeted regression coverage for changed behavior.
- Check changed displays at 1920×720 and relevant tablet sizes. Test missing telemetry and replay. For Windows integration changes, distinguish simulated checks from hardware and live-game tests.
- Report changes, tests, failures, unverified areas, migration effects and anything requiring an owner decision. Never claim a release or push without verifying it.
