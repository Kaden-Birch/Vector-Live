# Vector Live • project handoff

## 3.18.10 local Atlas preview

After the pilot reported repeated origin questions, proximity requests now supply fresh location labels on the first model turn. Short origin clarifications can refresh a recent commodity query. UEX quote results include terminal geography, all priced matches by system and the number of unmapped quotes. An isolated dashboard simulation covered the titanium question and three follow-ups. Public UEX checks with a synthetic Nyx I origin found only Stanton sellers at test time. The game hierarchy contains labels and can be empty. Distance and shortest route remain unverified. Test with a live game and microphone before release. No migration.

## 3.18.9 local Atlas preview

The generic rephrase message came from a validation exception. The original model output is unknown. Atlas now allows one correction for malformed calls to known read-only tools, requires a reply-only schema after tool use and can prioritize UEX quotes by shared location. See [Atlas tools](docs/ATLAS-TOOLS.md) for limitations and costs. Test the nearest titanium seller question with fresh, missing and replay telemetry. Live game and paid OpenAI behavior still need verification. No profile migration.

## Continue on another Windows PC

The 3.18.8 source and [Windows preview](https://github.com/Kaden-Birch/Vector-Live/releases/tag/v3.18.8) are the handoff baseline. Install the EXE to use the app. For development, clone the repository separately and open its root in Codex.

```powershell
git clone https://github.com/Kaden-Birch/Vector-Live.git
Set-Location Vector-Live
git status -sb
```

Read AGENTS.md and the [3.19 roadmap](docs/ATLAS-ROADMAP.md#319--uex-trading-and-session-continuity). Follow [windows/BUILD.md](windows/BUILD.md) to recreate the Python environment and run the isolated suite with Node. The first build can download its locked dependencies. The optional tokenizer is only needed for the extra cost analysis. Start with replay before connecting a game or hardware.

Local checks passed for the 44 regression scripts, staged upgrade and rollback, desktop and tablet Atlas settings, and the no-key setup path. Live provider quality, speech latency and physical hardware still require pilot testing. Begin 3.19 with the reliability work once authorized. Keep the ten UEX tools and local route calculation as the baseline for the public API expansion.

Profiles, game telemetry credentials, OpenAI keys, notes, recordings and local voice models are outside Git. Reconfigure the game connection and Atlas key on the new PC. See [privacy and backups](docs/PRIVACY.md) before transferring personal settings privately. The 3.18.8 publication authorization applies only to this preview.

## 3.19 · planning update

The owner moved the proposed public UEX trading features into 3.19 alongside persistent memory and session continuity. See the [revised roadmap](docs/ATLAS-ROADMAP.md#319--uex-trading-and-session-continuity) for proposed phases and release boundaries. Compare UEX recommendations with Vector’s existing local calculation. No UEX account features or submissions. Implementation has not started.

## 3.18.8 · Atlas settings preview

Atlas configuration now lives in the local Control Center. Overview combines silent output and speech into one switch. Enabling speech from legacy Silent mode returns to Professional. Audio & controls, Alerts and Memory & queue use the existing local preferences and endpoints, plus a local-only saved note view. The cockpit opens the relevant dashboard page. The setup guide retains microphone setup and LAN permissions remain tied to the existing sharing flow. No profile migration.

## 3.18.7 · Atlas speech refinements

Cedar is the default on enabled profiles with a key and no earlier explicit selection. Legacy device-only saves with an empty cloudVoice qualify. Existing Windows, Lessac and Marin choices remain available. Progress and routine reminders or advisories can incur paid speech usage. Replay remains visible while spoken answers omit the label. Critical alerts and command confirmations remain local. See [streaming speech](docs/ATLAS-RESPONSE.md) and [privacy](docs/PRIVACY.md). This supersedes the 3.18.6 timing targets. Verify live speech, paid usage and device routing in the pilot environment. No public release authorized.

## 3.18 Phase 8 · local acceptance of 3.18.6

See [measured results and limits](docs/ATLAS-ACCEPTANCE.md). All 44 isolated regression scripts passed. Windows installer, 3.17.7 upgrade, recovery, second upgrade, incomplete install guard and uninstall passed with lab profiles. The optional source benchmark is validation/atlas_acceptance.py. The executable and runtime version are unchanged. No paid requests, hosted CI, push or publication. Include the untracked manifest entries in the next authorized source commit. The current planner is scheduled to shut down April 1, 2027. Verify a replacement, real-world answer quality, costs, speech timing and physical gameplay separately.

## 3.18 Phase 7 · local preview 3.18.6

[Session Plan](docs/ATLAS-TOOLS.md#session-plan) lives in atlas_plan.py and atlas_plan.js. The cockpit owns a versioned in-memory board. Planner proposals require explicit local review. Advisory delivery uses existing Activity settings and priority rules. The command queue is separate. No profile migration, scheduled cloud work or persistent task storage. The tracker deadline may change between packets, so only title, objective and progress changes invalidate edits.

Run test_atlas_plan.py and test_atlas_plan.js through run_checks.py. Verify Plan against replay on desktop and tablet. Live game timing, physical touch, paid planner phrasing and spoken delivery remain acceptance work for Phase 8. No release authorized.

## 3.18 Phase 6 · local preview 3.18.5

[Atlas MFD](docs/ATLAS-TOOLS.md#atlas-mfd) adds Trends and Tools to the local display. atlas_scope.py projects registry results into trusted cards, validates instrument requests and bounds plotted samples. atlas_scope.js handles display-only inspection and calculators. Snapshot graphics are session-only. Chat sharing strips new panels. Test with test_atlas_scope.py, test_atlas_scope.js, run_checks.py and an isolated replay at 1920×720 and 768×1024. Check physical touch, live gameplay and model tool selection separately. No profile migration. Phase 7 is objectives and planning.

## 3.18 Phase 5 · local preview 3.18.4

Atlas now has 23 internal and 15 external tools. atlas_history.py keeps selected gauges, immediate frame comparisons and fixed event labels in memory. copilot.py updates it on advancing frames while enabled. atlas_core.py adds bounded situation context to the planner. See [rolling context](docs/ATLAS-TOOLS.md#rolling-context) and test_atlas_history.py. Replay, live and on-foot contexts are isolated by cockpit and telemetry identity. The separate Activity panel retains its 32-item session log. There is no profile or recorder migration. Verify with real flight, interruptions and a paid planner separately. Phase 6 covers MFD presentation.

## 3.18 Phase 4 · local preview 3.18.3

See [streaming voice checks](docs/ATLAS-RESPONSE.md). atlas_voice.py reads validated conversational answers over an output-only Realtime WebSocket. copilot.py owns turn lifetimes, priority, microphone capture and the local fallback. Control Center → Hardware → Atlas audio selects cloudVoice in existing voice preferences. Existing profiles keep local output. No migration or background listening change. Test with test_atlas_voice.py and run_checks.py. The staged runtime imports the pinned WebSocket client. Offline simulations cannot establish paid API availability, voice fidelity, hardware latency or costs. Check figures against captions. Phase 5 is situation and history.

## 3.18 Phase 3 · local preview 3.18.2

The [Atlas catalog](docs/ATLAS-TOOLS.md) now includes 15 external tools. atlas_sources.py owns the provider interface and per-cockpit memory cache. atlas_uex.py joins UEX market reports locally. atlas_reference.py covers RSI service health, Star Citizen Wiki and SC Trade Tools. Test with test_atlas_sources.py using simulated providers. Public endpoint spot checks are separate from end-to-end testing with a paid key and live game. Check schemas, cold latency, stock coverage and patch accuracy before relying on trades. No new provider keys, profile migration or publication. Voice is Phase 4.

## 3.18 Phase 2 · local preview 3.18.1

See the [tool catalog](docs/ATLAS-TOOLS.md). atlas_registry.py validates read-only calls. atlas_core.py registers 18 internal tools. Atlas can request one batch of up to three results. The host supplies a current snapshot and bounded gauge samples, validates parameters and preserves what-if inputs when refreshing an answer. No new credentials, database migration or external provider. Exercise test_atlas_registry.py, run_checks.py and the staged Windows smoke test. UEX remains Phase 3.

## 3.18 Phase 1 · local source preview

Atlas is the current priority. See [voice checks](docs/ATLAS-RESPONSE.md) and the [revised sequence](docs/ATLAS-ROADMAP.md). This supersedes prior local-only conversation decisions. Require an enabled OpenAI key for Atlas. Send selected telemetry on conversational requests, allow one batch of validated report requests and retain local Lessac and SAPI output. Preserve independent cockpit alerts. The unified registry and UEX integration are future phases. A single in-memory timing record follows each request through the speech queue. There is no profile migration. The Spooner visuals are deferred. No 3.18 installer, publication or GitHub push in this phase.

Snapshot of 21 December 2026. This is a curated history of decisions and plans. The owner has not authorized starting 3.16 by requesting this handoff.

## Start here

- Public repository [Kaden-Birch/Vector-Live](https://github.com/Kaden-Birch/Vector-Live). The hyphen in the owner name matters.
- Verified initial main commit [5e71908](https://github.com/Kaden-Birch/Vector-Live/commit/5e719084606d4ae955f2a16f7cb0fc692d26ff55), version 3.15.0, 125 files. The 25 regression scripts passed at handoff. The owner pushed from Windows using Git after the chat connector returned 403. Check current access independently.
- The source is public. The Windows installer remains an unsigned preview. Publishing a supported binary and enabling updates are separate decisions. No general project license was selected. Preserve upstream notices and review current release requirements.
- First Codex task suggested for review only. Compare this document with the current checkout, identify gaps and propose a staged 3.16 plan. Do not implement or publish until asked.

## What Vector is for

A Windows companion for Star Citizen. The original hardware is a 1920×720 touch panel below the main monitor, Winwing Orion 2 stick and dual throttle, and an external microphone. Users should also be able to use a browser or tablet, skip optional peripherals and run without an OpenAI key. The priorities are low distraction, responsive controls, honest telemetry, continuity between sessions and no interference with the player's controls.

## 3.15 baseline and design intent

| Area | Behavior to preserve or verify |
| --- | --- |
| Windows host | One launcher, tray, first-run guide, saved display selection, optional startup, replay, diagnostics and recovery. Installed builds bundle Python and Qt. Portable entry is Start.cmd. |
| Control Center | Local browser administration for telemetry secret, displays, layouts, sound, Atlas key, microphone, alerts, hardware, haptics and preferences. Edits should reach open displays live. Keep configuration out of the cockpit. |
| Cockpit | Three independently selectable MFDs with corner navigation, compact persistent status strip, per-context presets, manual selection and automatic switching. Keep manufacturer themes and graceful text fallback. Local artwork only. |
| Browser deck | Primary, secondary and two tablet profiles. Target 20 Hz where source and device permit. Measure before promising a rate. Test landscape, portrait, reconnect and parity with desktop. LAN sharing is opt-in. No pairing on a trusted LAN was a deliberate choice. Document exposure, especially optional controls and cloud spending. |
| Situational displays | Landing, atmosphere, quantum and normal flight contexts. Radar AGL is the main atmosphere altitude, MSL the smaller secondary value. Preserve the rear/top ship view and subtle motion where available. Show actual available shield faces only. |
| Suit and vehicles | Distinct interactive on-foot display. Wallet visible by default was requested. Show only available suit, environment and inventory data. Unknown seated state needs one-tap On foot, Ground, Grav-lev and Auto controls. |
| Flight tools | Flight Director, approach and stopping forecasts, route estimates, flight history and replay. Keep measured and predicted data distinct. Preserve direct numeric entry and touch keypad. |
| Atlas | Optional conversational assistant with local functions, mic selection, push-to-talk, opt-in open mic, configurable voice and alerts, notes and explicit action confirmation. The owner finds it insufficiently useful today. Prioritize reliability and persistent visual answers. |
| Haptics | Optional Winwing feedback with effect routing, strength curves and tests. Preserve G-load and space preferences, acceleration, braking, boost, shield loss, proximity, touchdown, quantum and weapon effects where supported. |

## Lessons from field testing

- Earlier builds moved the pointer or stole focus during touchscreen use, especially in the game's pause menu. Verify native touch, duplicate mouse events, multi-monitor offsets, focus and cancellation on physical hardware.
- An Auxilia sometimes reported a Spartan driver seat and Pilot role without a vehicle frame. Nursa detection also failed. A seat identifier can suggest a view but cannot create missing speed or position data. Preserve manual overrides.
- Flight Director starts with the ship aimed at the destination and nearly stationary. Capture heading, route distance, climb and descent angles, cruise and arrival heights and braking rate. Keep route map and guidance ball advisory. The integrated track can drift. It cannot locate a waypoint or see terrain ahead. A flight-path estimate is different from attitude. Respect AGL versus MSL and smooth terrain changes.
- Automated flight, vJoy routing, button output and flight binding UI were retired in 3.11.2. Earlier F8, pitch pulse, continuous hold, cross-check, slope probe, calibration and automatic landing discussions are historical. Do not revive them. Learning for advisory estimates is appropriate.
- A prior request to queue gear or quantum commands is superseded by manual confirmation. Use reminders or suggested actions. Never execute unattended sequences.
- Both throttle halves vibrating together was acceptable on the owner's hardware. Recoil needs a reported firing signal. RPM-derived cadence is approximate. Avoid promising individual shots from ammo data alone. The desired shield collapse feel is a strong impact fading over roughly one to two seconds.
- Recheck selected mic, channel, Windows speech availability, local wake detection, audio unlock after a gesture, push-to-talk and independently disabled alert groups. Prior symptoms are regression cases, not a claim that all remain broken.
- Real telemetry coverage varies by game version. Use active signal diagnostics and capture anonymized fixtures when available. Avoid duplicate pages and permanent placeholders for absent features.

## Local Phase 1 review

See PHASE1.md for the 3.15.0 baseline, profile boundaries and remaining distribution gates. VERSION.txt drives application and build metadata. Run the version generator in windows/BUILD.md before compiling. The isolated suite now has 26 scripts, including release metadata checks. Simulated frame timing in the Atlas and cockpit tests is deterministic. No updater or 3.15 startup migration has been implemented.

## Local Phase 2 documentation

README.md is the public entry point. Keep README.txt usable inside the Windows package. The screenshots in docs/screenshots are 1920 x 720 browser captures from isolated offline replay. Review public documentation and the bug report template before publication. Repository settings, issue availability and private reporting channels have not been verified or changed in this local phase.

## Local Phase 3 pipeline

See windows/BUILD.md and .github/workflows/windows.yml. Branch pushes and pull requests run regression checks. Main pushes and manual runs also validate the unsigned Windows installer after tests pass. No upload, signing, release creation or update delivery is configured. The workflow needs an owner-authorized push and a successful hosted run before enabling required checks. The srt archive now replaces the locally built wheel. Keep checks.lock synchronized with runtime.lock.

## Local Phase 4 signing preparation

See release/README.md. Production pins are empty by design. Use separate Ed25519 keys for stable and opt-in beta metadata. Rehearsals use ephemeral keys and test-only manifests. Authenticode requires an approved publisher certificate and timestamp service. The Windows build CLI and Actions remain unsigned. No GitHub tag, immutable-release setting, upload, signing identity or client updater was created. The signed manifest format and its expiry and sequence policies are proposed until owner review and client integration.

## Local Phase 5 Control Center updater

System > Updates is served by the authenticated local bridge only. updater.py shares update_manifest.py with the release tools. Only release/trust.json ships from the release directory. Empty production pins, portable mode, replay and interrupted-session recovery block downloads and checks. Stable is default. Startup checks are opt-in. Downloads and installation require separate approval. The helper waits for the launcher mutex to disappear, then verifies and starts the interactive installer if the game is absent.

The sealed metadata sequence and digest allow an identical release to be retried. Discovery considers the first 100 GitHub releases. Each channel requires a strictly newer numeric Windows version than the installed app. Same-version beta promotion and side-by-side identities need a policy before public betas. Phase 6 must address migration, cache cleanup, rollback and the 3.15 startup entry. No real production release, signing certificate or installation has been exercised.

## Local Phase 6 migration and recovery

The installed launcher owns the existing desktop mutex. recovery.py snapshots Data before upgrade, validates settings and databases and journals restore directory swaps. A 15-second Qt event-loop checkpoint or a clean exit completes the trial. A pending trial rolls back at the next recovery-capable startup. Explicit recovery is available in System > Updates and through the Recover profile shortcut. The operator opens the previous version afterward. Recovery retains newer files and preserves the current telemetry credential and updater counters. The Atlas key stays outside Data.

BUILD_ID.txt distinguishes numbered beta installations. Beta-to-stable promotion uses the same numeric PE version with distinct folders, Run entries and shortcuts. Only exact sign-in commands move. Installed versions share Data. Keep the previous app installed. Older legacy binaries cannot enforce the recovery journal. Do not open them until recovery completes. See the [Phase 7 Windows test report](docs/WINDOWS-ACCEPTANCE.md) for installation, credential and rollback results. Windows sign-in and hardware acceptance remain pending.

## Proposed 3.16 • distribution and updates

Owner goal — anyone can inspect and download the project. Only the owner authorizes official updates. Keep ordinary pushes separate from released software. No public release or automatic update is authorized by this document.

1. **Audit the current tree.** Review README.txt, BEFORE-INSTALL.txt, RELEASE-REVIEW.md, DEPENDENCIES.md, CIG-LICENSE.txt and third-party notices. Check the SDK, LAN sharing, provider costs, Qt, Chromium, Piper, voice assets and redistribution terms. Confirm support and privacy contacts, license choice and signing arrangement with the owner. Keep logos and private ship models excluded.
2. **Repository presentation and access.** Draft README.md with real screenshots, supported features, installation, telemetry setup, limitations, troubleshooting and privacy. Review collaborators, apps and workflows. Owner prefers no outside code contributions. Consider disabling pull requests while retaining bug reports. Verify actual repository settings before claiming changes.
3. **Build pipeline.** Reproduce windows/BUILD.md on a clean Windows runner with pinned dependencies. Run checks and packaging validation. Keep ordinary CI read-only. Ensure a versioned build can be tested before an owner-approved release. Never expose signing material to untrusted builds.
4. **Release workflow.** Propose GitHub Releases as the distribution source. Separate stable and opt-in beta. Bind version, channel, platform, installer hash and artifact to signed metadata. Verify in the client against a trusted public key. Plan key rotation, Windows installer signing and immutable releases. Decide how to bootstrap existing 3.15 installs.
5. **Client updates.** Put current version, release notes, check, download, install and recovery controls in Control Center. Prefer background checks with installation deferred during play. Confirm silent install policy with the owner. Preserve the profile, secrets, notes, recordings, display layouts and hardware preferences. Keep a known-good rollback path.
6. **Acceptance.** Test first install, upgrade from 3.15, offline use, rejected signature, corrupt or interrupted download, wrong channel, rollback and uninstall. Exercise a real Windows machine with touch, telemetry reconnect, haptics and voice. Verify no ordinary branch push delivers an update. Never publish a test release by accident.

## Current Windows distribution · 3.17

The owner chose unsigned Windows setup and automatic GitHub Release downloads. This supersedes the earlier signing requirement. Use a versioned EXE attached to a public release. See release/README.md. Download only, with manual installation. Keep ordinary source pushes separate.

## 3.17 Phase 1 • Atlas response and voice

Local development version 3.17.0. See [Atlas response checks](docs/ATLAS-RESPONSE.md).
Prioritize fast acknowledgement, a useful local answer when possible and natural
speech. The optional local voice is Lessac High. Preserve saved speech and mic
choices.

## 3.17 Phase 2 • Atlas display

3.17.1 is the second local preview, with a distinct Windows installation
folder for upgrades from 3.17.0. Page 25 is Atlas. Use Dashboard Studio
or the live page picker to select it. Defaults and older page IDs remain
unchanged. atlas317.js reads the local answer list when its revision changes.
The display keeps timestamped reports separate from current warnings and
quantum destination, distance and ETA. No itinerary is inferred.

Only explicit pins persist. See docs/PRIVACY.md for limits and recovery
copies. Shared decks have access only to existing shared chat when enabled.
Windows handoff tests use their own mutex and never close a live instance.
The [Atlas roadmap](docs/ATLAS-ROADMAP.md) records both adopted design references and the revised delivery sequence.

### 3.17 Phase 8 local preview (3.17.7)

See [Phase 8 acceptance](docs/ATLAS-ACCEPTANCE.md#vector-live-3177--phase-8-acceptance). The offline build now runs test_atlas_integration.py with the staged Windows runtime. The Atlas display avoids repeated history merges on each dashboard frame. Windows clean profile, 3.16 upgrade, rollback and removal were exercised with temporary installs. Physical device and live-flight acceptance remain open. The installer is unsigned and local. No GitHub push or release.

### 3.17 Phase 7 local preview (3.17.6)

See the [Atlas roadmap](docs/ATLAS-ROADMAP.md) for card references, comparisons and resumption. atlas_context.py keeps bounded references to existing answer IDs and trusted local report descriptors. The browser supplies a local display token and selected card ID. A missed heartbeat expires after five seconds. No new persisted data or migration. Test with test_atlas_context.py and run_checks.py. Replay browser checks cover comparison, refresh and resumed checkmarks on desktop and tablet layouts. Physical controls, live flight and multi-monitor hardware need real-world verification.

### 3.17 Phase 6 local preview (3.17.5)

See [Atlas roadmap](docs/ATLAS-ROADMAP.md) for activity lifetime, objective selection and advisory priority. atlas_activity.py consumes validated cockpit frames and existing monitor events under the cockpit lock. The local Activity panel requests details only while open. Control Center persists assistance in options with Off as the default. Existing profiles need no migration. Verify via test_atlas_activity.py and run_checks.py. Replay checks cover Control Center and local browser layouts at 1920×720 and 768×1024. Live flight, device audio and physical touch remain unverified.

### 3.17 Phase 5 local preview (3.17.4)

See [Atlas roadmap](docs/ATLAS-ROADMAP.md) for the initial dynamic cards. atlas_widgets.py builds trusted gauge, metric and checklist payloads. atlas317.js renders these beside existing text answers. The host validates manual edits under the cockpit lock. Shared deck access follows the Atlas sharing flag and current chat window. The existing pin schema is unchanged. Run test_atlas_widgets.py and run_checks.py. Replay browser checks cover 1920×720 and 768×1024. Physical touchscreen and live game tests remain open.

### 3.17 Phase 4 local preview (3.17.3)

See [Atlas roadmap](docs/ATLAS-ROADMAP.md) for short-lived report references, speech styles and interruption behavior. atlas_dialogue.py resolves supported follow-ups locally. Cockpit checks session generation and worker ownership before applying delayed responses. No profile migration. test_atlas_dialogue.py covers refreshed readings, seat changes, overlap and manual capture. Verify actual device interruption and naturalness in flight before release.

### 3.17 Phase 3 local preview (3.17.2)

atlas_core.py provides eight read-only reports. Cockpit.answer routes local phrases and checks conversational report selections before rendering from fresh telemetry. The existing command and confirmation path remains separate. Run test_atlas_core.py and the isolated run_checks.py suite. Verify live recognition and flight behavior on Windows before release.

## Future Atlas direction

- **Visual copilot.** Dedicate an MFD to persistent answer cards, pins, recent answers, route progress and high-priority warnings. Keep ordinary information quiet. Reserve a brief red pulse for critical, actionable events with cooldowns and an accessibility option. A user should be able to revisit an answer twenty minutes later without another API call.
- **Voice and cost.** Improve latency, speech quality, device selection and visible listening state. Handle deterministic status queries locally where possible. Use paid inference on request. Ask a concise follow-up when a crucial value is missing.
- **Memory.** Explore a local searchable history with explicit remembered facts, session summaries and timestamped events such as deaths, wallet changes, jumps and combat cues. Keep observations separate from inferred causes. Retrieve relevant excerpts only. Design review, correction, deletion, retention and export controls before collecting extensive history.
- **Community knowledge.** Prefer permitted structured APIs. Track sources, game patch, timestamps, freshness and confidence. Cache results. Treat fetched text as untrusted data. Keep credentials and raw personal telemetry out of external lookups. Verify orbital motion, station positions, jurisdiction boundaries and data availability before making navigation claims.
- **Trading example.** Plan a lower-risk Stanton circuit with at most five locations, ranked by expected profit per minute. Use confirmed wallet, available cargo capacity, starting point, reserve and commodity availability. Ask for missing inputs. Display buy and sell quantities, estimated margin, travel and handling time, fuel stops and jurisdiction warnings. Mark arrival from reliable location changes. Ask before marking a transaction complete. Never fly or trade for the player.
- **Mining and item searches.** Recommend nearby resource locations, identify where an item is obtainable and retain the answer on the MFD. Include source freshness and uncertainty. Defer Home Assistant work.

## Code map and verification

- Connection and state — telemetry.py, journey.py, actions.py, services.py, dashboard_state.py.
- Host and displays — desktop.py, host39.py, bridge.py, link38.py, center38.html, center38.js, panel.html, tablet38.js, touchpanel.py.
- Guidance and history — guide_feed.py, director.js, flight.py, prediction.py, forecast311.js, logbook.py, replay.py.
- Assistant and devices — atlas.py, copilot.py, microphone.py, speech27.py, orion.py, flight_data.py.
- Packaging — release-files.txt, run_checks.py, windows/BUILD.md, windows/runtime.lock and windows/setup.nsi. Check actual imports and call sites before editing.

Run the shipped regression runner in an environment with the project dependencies and Node.js. Do not substitute passing automated tests for Windows hardware validation. Close Vector and back up the Windows profile before migration testing. Keep diagnostics free of user content.
