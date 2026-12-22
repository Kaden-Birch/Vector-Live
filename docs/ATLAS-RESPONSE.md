# Atlas response checks · 3.17 Phase 1

## Request handling

Atlas shows Transcribing or Thinking as soon as a request enters the worker. Common status questions use local telemetry after recognition. Windows command recognition starts preparing during microphone capture and reuses its grammar. Selecting OpenAI still sends non-silent recordings for transcription. Typed local reports use no cloud calls. Push-to-talk remains the default.

If an answer is still pending after 350 ms, the next cockpit tick can show and speak “One moment.” The tick normally runs every 55 ms. Speech can be suppressed by silent mode, a pending confirmation, another callout or a changed session. The phrase stays out of conversation history. The original question stays associated with the answer. Critical alerts can interrupt playback. The timing target starts when text is submitted or a clip enters processing. Open mic additionally waits for about 600 ms of quiet to detect an utterance boundary.

The lastResponseMs snapshot field measures processing through answer dispatch or failure. It excludes capture, the open mic silence window, synthesis and device buffering. No per-request timing log is stored.

## Voice setup

Run Install-Voice.cmd and restart Vector. In Control Center, open Hardware → Atlas audio and select Lessac High. Choose the output device and test the voice. Start at rate 0. Existing Lessac Medium installations and Windows speech remain supported. The high-quality model is an optional download of about 114 MB. Review the [model card and dataset terms](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/lessac/high/MODEL_CARD) before redistribution.

Only the fixed acknowledgement is precomputed. Answer text goes to the local synthesizer a sentence at a time. Speaking units and abbreviations does not change captions.

## Local verification

Run the isolated regression suite as described in [Development](DEVELOPMENT.md). The Atlas response test covers delayed and fast requests, microphone release, missing telemetry, silent mode, alert interference, stale failures and invalid downloads. The following measurements are observations on one Windows machine.

| Test | Observed |
| --- | --- |
| 100 local replay speed queries, dispatch to mocked speech queue | 0.29 ms median, 0.37 ms 95th percentile |
| Warm Lessac High, local speed query to first PCM buffer | 137 ms in one trial |
| Simulated 550 ms planning delay | Acknowledgement at 388 ms, spoken answer began at 1.29 s |
| Critical warning during acknowledgement | Interrupted the acknowledgement and completed |
| English Windows recognition of synthetic clips | Recognized all four inputs, including a repeated query |

The voice trials used real CPU inference with a simulated output stream. Confirm timing on the intended microphone and speakers, including a cold launch, push-to-talk release, rapid repeated questions and a long mid-sentence pause. Check wake detection in cockpit noise. Cloud latency and live-game behavior still require separate testing.

## Dependency review

The Windows runtime, test environment and release tools now use cryptography 51.0.1. The package metadata review covered 32 pinned PyPI packages. The renderer lockfile was checked with npm audit. These checks do not establish the status of individual GitHub Dependabot alerts. Production signing, repository publication and changes to a live profile are outside this phase.
