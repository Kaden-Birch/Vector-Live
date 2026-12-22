# Atlas 3.18 acceptance · Windows preview 3.18.6

The measurements below describe 3.18.6. The [3.18.7 speech changes](ATLAS-RESPONSE.md) deliberately delay spoken acknowledgement to three seconds and may add paid speech for cues.

**Decision — suitable for private pilot testing. Hold release approval.** The tested executable is the Phase 7 build. Phase 8 adds a source-only benchmark and review notes. No runtime, profile format or model changes were needed to test this candidate.

## Evidence and scope

- Windows x64, Python 3.12.10, Node 24.16.0. Dependency check passed. All 44 isolated regression scripts passed, including 17 Atlas scripts. The separate release metadata suite passed 10 tests. These are script counts, not independent model accuracy scores.
- Both installer digests matched their local sidecars. Candidate SHA-256 is `bc35df818b1892069289f0c9f29c3ac2ca28849e47137da8577a9bc67e4d8d7b`. Packaged application files matched the source manifest after installer exclusions. This is an unsigned private build.
- Ran both silent installers on the same Windows account in empty test folders. Verified registration and shortcuts. Started the installed desktop code with temporary profiles, updates disabled, browser launch intercepted and timed Qt exit. Clean profile and 3.17.7 → 3.18.6 upgrade passed. Canceling recovery preserved the upgraded data. Manual recovery restored the earlier database and model fixture and retained the newer model separately. The test secret remained accessible. A second upgrade and launch refusal with an incomplete-install marker passed. Uninstalled both lab copies and verified registration and shortcut removal and retained profile data.
- This did not test a clean Windows account, interactive setup, a live updater download, physical displays, the game or an actual account migration. Prior Phase 7 replay covered desktop and tablet Plan interactions.
- Run `python run_checks.py` and `python validation/atlas_acceptance.py` from the source root. The latter copies the manifest to a temporary folder, strips the API key and uses software fixtures. To include content counts, supply tiktoken 0.12.0 with o200k_base already cached and set ATLAS_COUNT_TOKENS=1. Token counting is optional and outside the application runtime.

## Accuracy

All 24 constant-deceleration cases matched both reference distance and stop time. All 16 constant-sink cases matched reference time to ground within rounding tolerance. All 23 local tools withheld values for expired telemetry. The external provider suite exercised all 15 external tools using fixtures, including market arithmetic and unavailable sources. Direct, two-round flight, UEX and draft paths passed 40 repetitions each with scripted model output.

These checks measure software behavior for known inputs. The repetitions do not establish an AI success percentage. Recognition accuracy, intent selection, unsupported claims, market freshness and spoken numbers still require live evaluation.

## Local latency in milliseconds

| Measurement | Samples | Median | p95 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Plan read and add | 100 | 0.01 | 0.01 | 0.06 |
| Direct request to idle | 40 | 1.14 | 1.58 | 2.81 |
| Flight tool request to idle | 40 | 1.17 | 1.38 | 1.72 |
| UEX fixture request to idle | 40 | 1.18 | 1.60 | 1.82 |
| Draft request to idle | 40 | 1.15 | 1.54 | 1.66 |
| Mock microphone open | 30 | 0.20 | 0.40 | 0.90 |
| Release to simulated recognition | 30 | 0.30 | 0.50 | 1.20 |
| Release to answer dispatch | 30 | 0.90 | 1.20 | 1.80 |
| Release to mock audio buffer | 30 | 1.30 | 1.80 | 2.90 |
| Delayed request to acknowledgement queued | 12 | 367.75 | 375.31 | 375.31 |

Nearest-rank p95. The acknowledgement test ran the cockpit loop against a blocked provider. All 12 queued within 500 ms. The tested local edit path stayed within 250 ms. Real press-to-feedback under 100 ms, audible acknowledgement within 500 ms and useful cloud responses in 1–3 seconds remain unverified. Synthetic audio timings exclude device, network and generation delays.

A separate warm Lessac High trial used real local synthesis and a simulated output stream. The first buffer arrived at 119 ms with an immediate scripted answer. With a simulated 550 ms planner delay, acknowledgement audio started at 389 ms and answer audio at 1.36 s. A critical warning interrupted acknowledgement playback successfully. These are single trials, excluding speaker latency.

## Estimated API spend

USD estimates use the [GPT-5.4 nano rates](https://developers.openai.com/api/docs/models/gpt-5.4-nano) of $0.20 per million uncached input tokens and $1.25 per million output tokens. Counts below tokenize message contents and scripted JSON replies. They include repeated prompts for tool calls and exclude message framing, hidden reasoning, retries and cache discounts.

| Scenario | Planner calls | Input | Mock output | USD per 1,000 turns |
| --- | ---: | ---: | ---: | ---: |
| Speed question | 1 | 2,193 | 12 | 0.45 |
| Eighth repeated speed question | 1 | 2,271 | 12 | 0.47 |
| Flight tool | 2 | 4,340 | 20 | 0.89 |
| UEX route | 2 | 4,688 | 35 | 0.98 |
| Task draft | 1 | 2,492 | 17 | 0.52 |

For 1,000 turns with 60% direct, 20% flight tool, 10% UEX and 10% draft, the planner estimate is **$0.60**. Four seconds of [transcription](https://developers.openai.com/api/docs/models/gpt-transcribe) per turn at $0.0045/minute adds $0.30. With local speech output that totals **$0.90**.

For streaming output assume 125 text input tokens, 30 text output tokens and six seconds of generated audio per answer. [Realtime mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) charges $0.60, $2.40 and $20 per million of those token types respectively. [Generated audio](https://developers.openai.com/api/docs/guides/voice-latency-cost?voice-api=realtime) uses roughly 20 tokens per second. This adds about $2.55 for **$3.45 per 1,000 fully voiced turns**. Each extra second of average streamed speech adds roughly $0.40 per 1,000 turns. These are examples, not billing caps. No paid provider calls were made.

## Before broader use

1. [OpenAI lists April 1, 2027](https://developers.openai.com/api/docs/deprecations) as the shutdown date for the configured planner and names gpt-6-luna as its replacement. Validate availability, schema compatibility, confirmation boundaries, answer quality, latency and revised costs before switching. Do not assume automatic fallback.
2. Run paired live tests against known readings and timestamped provider quotes. Include ambiguous commands, stale data, interruptions and natural speech. Score the first useful answer, incorrect numbers, invented facts and unintended actions separately. Any unconfirmed action blocks release. Compare actual billed usage and timing with this baseline.
3. Verify physical display, microphone, speaker, haptic and live-game behavior and the remaining [Windows checklist](../RELEASE-REVIEW.md). Include all new source and test files in a future authorized commit. Local results do not establish hosted CI status.

---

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
