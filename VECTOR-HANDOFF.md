# Vector Live • project handoff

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

## Proposed 3.16 • distribution and updates

Owner goal — anyone can inspect and download the project. Only the owner authorizes official updates. Keep ordinary pushes separate from released software. No public release or automatic update is authorized by this document.

1. **Audit the current tree.** Review README.txt, BEFORE-INSTALL.txt, RELEASE-REVIEW.md, DEPENDENCIES.md, CIG-LICENSE.txt and third-party notices. Check the SDK, LAN sharing, provider costs, Qt, Chromium, Piper, voice assets and redistribution terms. Confirm support and privacy contacts, license choice and signing arrangement with the owner. Keep logos and private ship models excluded.
2. **Repository presentation and access.** Draft README.md with real screenshots, supported features, installation, telemetry setup, limitations, troubleshooting and privacy. Review collaborators, apps and workflows. Owner prefers no outside code contributions. Consider disabling pull requests while retaining bug reports. Verify actual repository settings before claiming changes.
3. **Build pipeline.** Reproduce windows/BUILD.md on a clean Windows runner with pinned dependencies. Run checks and packaging validation. Keep ordinary CI read-only. Ensure a versioned build can be tested before an owner-approved release. Never expose signing material to untrusted builds.
4. **Release workflow.** Propose GitHub Releases as the distribution source. Separate stable and opt-in beta. Bind version, channel, platform, installer hash and artifact to signed metadata. Verify in the client against a trusted public key. Plan key rotation, Windows installer signing and immutable releases. Decide how to bootstrap existing 3.15 installs.
5. **Client updates.** Put current version, release notes, check, download, install and recovery controls in Control Center. Prefer background checks with installation deferred during play. Confirm silent install policy with the owner. Preserve the profile, secrets, notes, recordings, display layouts and hardware preferences. Keep a known-good rollback path.
6. **Acceptance.** Test first install, upgrade from 3.15, offline use, rejected signature, corrupt or interrupted download, wrong channel, rollback and uninstall. Exercise a real Windows machine with touch, telemetry reconnect, haptics and voice. Verify no ordinary branch push delivers an update. Never publish a test release by accident.

## Future Atlas direction • no version commitments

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
