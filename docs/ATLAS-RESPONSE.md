# Streaming speech · 3.18.7

Enable Atlas and speech. In Control Center → Hardware → Atlas audio, select Marin or Cedar and use Test current voice. Both generate AI speech and can incur additional charges. Select the Neural / OpenAI device, start at rate 0 and adjust volume to taste. Windows and optional Lessac remain local options. Enabled profiles with no explicit voice choice now default to Cedar. This applies separately to live and replay. A prior Windows, Lessac or Marin selection survives upgrades. Replay is labeled in the UI and the spoken answer omits the automatic prefix.

The validated planner still owns every answer, tool call and action request. A separate [OpenAI Realtime WebSocket](https://developers.openai.com/api/docs/guides/voice-websockets) opens while Atlas plans. It uses gpt-realtime-2.1-mini to read the final answer in one turn. No microphone audio, tools or action permissions go to this connection. Audio plays as mono 24 kHz PCM arrives, in blocks of at most 20 ms. Speech can vary from the script. Check the displayed answer for exact figures.

- Hold push-to-talk to interrupt and start a new capture. Stop response cancels without recording. A new typed question can replace audio after the prior answer appears.
- Critical warnings interrupt streamed speech and use local audio. Confirmations and commands remain local. Progress, reminders and spoken advisories use the selected voice. For streamed speech these can incur additional charges. Fixed completed cues are cached in memory by voice and speed, up to 16 entries. Arbitrary answers and reminder messages are never cached. Open mic remains opt-in, pauses wake detection during playback and waits for about 500 ms of quiet after speech.
- Failure before the first successful write uses local speech. A later failure leaves the caption without replaying the start. Silent mode suppresses playback. The control center shows connection failures beside the selected voice.
- In responseTiming, voiceConnectedMs marks connection setup, voiceRequestedMs marks the speech request, voiceFirstDeltaMs marks initial decoded audio and voicePcmMs marks the first completed device write. Times start at push-to-talk release or typed submission. Device buffering and physical sound latency require separate measurement.

Run test_atlas_voice.py for simulated streaming, priority, network failures and interruptions. For live acceptance compare the caption to both voices on short telemetry reports and long market answers. Interrupt during planning and playback, change seats and disconnect the network. Verify no late speech or action, then compare timings and charges. Live acceptance remains outstanding.

## Atlas response checks · 3.18 Phase 1

This records the 3.18.0 baseline. The [Phase 2 tool catalog](ATLAS-TOOLS.md) supersedes the original eight-report list.

## AI-first requests

Atlas is optional. In Control Center → Atlas choose Save & enable OpenAI or Enable this session. Save key alone leaves it off. Existing enabled OpenAI profiles resume if the key loads. Legacy Windows-only profiles stay off until explicitly enabled. No migration rewrites profiles. Without Atlas, cockpit instruments, manual controls and local warning generation remain available.

- A typed question or recognized clip uses the model even for “fuel” and “how fast are we going?”. Audio uses OpenAI transcription with a fixed vocabulary hint. Local stop, confirmation, cancellation, explicit display operations, manual checklists, preference changes and emergency warnings remain deterministic.
- Atlas sends a bounded snapshot, recent conversational context and any relevant report to the planner. See [privacy](PRIVACY.md#voice-and-cloud-requests). The model writes the answer. There is no scripted conversational fallback on connection failure.
- The model may ask for one batch of up to three distinct reports from brief, objective, transit, descent, braking, reserves, integrity and vitals. Vector validates names, samples again and sends results for a final answer. Additional rounds and actions in that answer are rejected. Local measurements populate cards. A changed vehicle or cancelled turn invalidates pending work.
- Each conversational question can incur one or two planning requests plus transcription for audio. Direct confirmations stay local. Usage counters include follow-ups. No background polling of OpenAI or UEX.
- The original acknowledgement was eligible after 350 ms. In 3.18.7 Atlas shows immediate status, waits three seconds before speaking “Checking” and can give one relevant market, calculation, plan or history update at six seconds. Windows speech and optional local Piper remain output choices. Piper prepares one sentence ahead. The planner response is validated before playback. Phase 4 adds the optional streaming voices described above.

### Reading timings

Inspect the local cockpit snapshot’s responseTiming object. Only the latest turn's elapsed milliseconds are retained in memory. No recording, transcript, device name or credential is included. Absent values mean that stage was not observed. Timings belong to a single request even when audio outlives processing.

| Field | Measurement |
| --- | --- |
| micOpenMs, captureMs | Time inside microphone start and length of capture up to release. Automatic capture includes its quiet window. |
| workerQueuedMs | From release or typed submission at the cockpit to scheduling recognition or processing. |
| recognizedMs | Elapsed from release to receiving recognized text. Includes clip preparation. |
| dispatchMs | Elapsed to answer dispatch, including recognition. Subtract recognizedMs for post-recognition processing. |
| ackPcmMs, answerPcmMs | Elapsed to the first neural buffer handed to the output stream for each utterance. |
| ackSapiSubmitMs, answerSapiSubmitMs | Elapsed to Windows accepting the asynchronous speech request. Windows does not report audible onset here. |

The legacy lastResponseMs remains processing time. None of these measurements establish physical speaker latency. Verify that separately with a synchronized external recording of the push-to-talk release and audible response on the intended setup. Use synthetic questions and avoid recording private dialogue.

### Verification

Run run_checks.py with the Windows dependencies and Node installed. The integration suite uses an offline provider fixture, synthetic telemetry and temporary profiles. Test real recognition, physical output, live telemetry, network latency, API billing and response quality separately. The 3.17 timings below do not predict cloud performance.

## Historical 3.17 Phase 1 baseline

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
