# Vector Live 3.17.7 | Phase 8 acceptance

**Local unsigned Windows preview.** The automated checks passed on the development PC. Live flight and physical device acceptance remain open. No release was published.

## What passed

- The isolated regression runner passed 36 scripts. The release metadata suite passed 10 tests. The build checked dependency inventory, Windows x64 binary headers, file versions and the installer SHA-256 digest.
- The packaged Windows interpreter ran the new Atlas integration test before setup compilation. It exercised isolated profile creation, synthetic 3.16 startup preferences, simulated startup entries, migration, gauge comparison, low-fuel advisory, checklist resumption, answer history limits, stale telemetry, pin isolation, rollback and retained data. No game action or cloud planner call was issued.
- Headless Chrome using local replay passed at 1920 × 720 and 768 × 1024. Checks included the alert and route strip, stale readings, answer search, pins, activity, pause, resume, gauges, comparison, refresh, retained checkmarks and Control Center assistance settings.
- Windows setup ran silently with temporary destination folders for 3.16.0 and 3.17.7. Both registered the expected uninstall locations and created the expected Start menu shortcuts. The 3.17.7 recovery shortcut was checked.
- The installed Python runtimes launched the desktop entry point with redirected temporary profiles. The harness selected a fresh profile, suppressed browser opening and automatic update checks, reached the Qt event loop and exited cleanly. The upgrade passed the 15-second health checkpoint. The fixture included a local note, a model file, a SQLite recording and a Windows-protected test credential.
- The installed launcher exercised recovery cancellation, manual rollback and rejection of an incomplete install. The first automated rollback restored the profile but the test driver timed out on a success dialog. The driver was corrected to use the actual Windows button ID. A second upgrade and rollback passed including restoration of old model and recording data, retention of newer files and preservation of the changed credential. The prior runtime reopened.
- Both test versions uninstalled. Windows registrations, shortcuts and test app directories were removed. The isolated recording remained. The user's 3.17.0 application was reopened and its runtime responded.

## Local performance observations

| Measurement | Result |
| --- | --- |
| 100 local speed questions to mocked speech queue | 0.30 ms median, 0.39 ms p95 |
| 40 local speed questions to worker idle, source | 1.01 ms median, 1.45 ms p95 |
| Same check in staged Windows runtime | 1.01 ms median, 1.26 ms p95 |
| Windows English recognition, four synthetic clips | 4 correct, 375 ms cold and 0–16 ms warm at the measurement clock resolution |
| Warm Lessac High local speed reply | First PCM buffer at 119 ms |
| Simulated 550 ms planner delay | Acknowledgement audio at 388 ms, answer audio at 1.37 s |
| Critical warning during acknowledgement | Acknowledgement interrupted and warning completed |

These observations are specific to this machine. Worker timing excludes microphone capture, recognition and playback. Voice trials used real local synthesis and a simulated audio output stream. No paid provider calls were made for these measurements.

## Before a wider rollout

Check actual push-to-talk feedback, recognition with cockpit noise, speaker latency, physical multi-display and touch behavior, live telemetry, manual controls and haptics. Confirm game launch and sign-in behavior on a dedicated profile. Validate installation on a separate clean Windows account. Optional cloud latency and downloading a published GitHub build were outside this local run.

## Artifact

VectorLiveSetup-3.17.7-x64.exe

SHA-256 `c576650862e3e5246d99aa822ec576773432ffc1bf2b1b2af9c8aa8afd469272`
