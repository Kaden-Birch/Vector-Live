# Atlas development roadmap

Vector Live adopts **Star Citizen Atlas features.pdf** and **Star CitizenAtlas MFD ideas.html.pdf** as the product and display design references. This roadmap sets the order of work. A proposal in either document is a design goal until implemented and tested. The original PDFs remain outside the distribution.

## Onboard behavior

Atlas should understand the pilot's situation, answer the immediate question first and keep the relevant information available on the MFD. Speech should be calm, natural, concise and interruptible. Use push-to-talk by default. Wake listening and proactive assistance should be opt-in and easy to silence.

Target feedback within 100 ms of push-to-talk, local actions within 250 ms and immediate visual status. Delay spoken feedback until three seconds and give a relevant update at six seconds when useful. Aim for a useful initial cloud response in 1–3 seconds. Acknowledge longer work early and deliver the result when ready. Measure recognition, processing and spoken playback separately.

Prefer local tools and local calculations. Distinguish observations, calculations, estimates, pilot confirmations, third-party reports and unknowns. Explain uncertainty, source and age when relevant. Use a bounded telemetry snapshot for enabled Atlas requests. Keep raw frames, credentials and unrelated profile data on the PC. Keep pilot control and existing confirmation requirements for ship actions. No autopilot or unattended input.

## 3.18 adopted sequence

1. **AI-first Atlas.** Require a key and explicit enablement, supply a compact telemetry snapshot and allow one follow-up with existing read-only reports. See [Phase 1 behavior and checks](ATLAS-RESPONSE.md).
2. **Unified toolkit.** [The 3.18.1 registry](ATLAS-TOOLS.md) defines internal readings and calculations with schemas, units, freshness, costs and validation. Evaluate each new Vector feature for an accompanying Atlas tool.
3. **External data.** [Public data tools](ATLAS-TOOLS.md#public-data) cover UEX markets, routes, RSI service health and community references. Preserve source, game version where known, timestamps and uncertainty. Reported prices and demand can differ from the live market.
4. **Voice.** [Streaming speech and interruptions](ATLAS-RESPONSE.md) use Cedar by default for enabled profiles without an explicit selection as of 3.18.7 with the validated conversational planner.
5. **Situation and history.** [Rolling context](ATLAS-TOOLS.md#rolling-context) covers up to five minutes of readings, event timing and trends.
6. **Atlas MFD.** [Graphical cards and instruments](ATLAS-TOOLS.md#atlas-mfd) show trends, recorded transitions, comparisons and local what-if calculations.
7. **Objectives and planning.** [Session Plan](ATLAS-TOOLS.md#session-plan) supports personal tasks, saved objectives, pilot-approved drafts and one-shot local monitors with optional advisories.
8. **Acceptance.** [Local acceptance results](ATLAS-ACCEPTANCE.md) cover calculation accuracy, simulated latency, cost estimates, Windows upgrades and recovery.

Phases 1 through 7 are local previews. Phase 8 offline checks passed. Live acceptance and release approval remain open. Ship models, destruction and injury visualization remain deferred.

## Historical 3.17 sequence

1. Fast local replies, progress feedback and voice options.
2. Atlas MFD, answer history and pinned answers.
3. Shared situational context and read-only tools. See the preview scope below.
4. Natural conversation, interruption, personality and adaptive speech.
5. Dynamic card framework and first interactive controls.
6. Event management, active objectives and pilot-controlled proactive assistance.
7. Working memory, visual context and resuming interactions after interruption.
8. Integrated regression, latency and Windows installer testing.

### Phase 3 preview in 3.17.2

Ask “Brief me” for up to two priority items. Atlas checks missile, proximity, impact and landing warnings, then low vitals, ship integrity and fuel. Without a priority warning it checks quantum travel, the game tracker and available condition readings. This is an on-demand summary of selected signals. It cannot certify a safe flight path.

The other tools report tracked objective, quantum destination and ETA, descent, braking, reserves, integrity and vitals. “Fuel and shields” combines two reports. Local phrases work without an API key. A conversational request can also select up to three distinct reports by name. The planner receives the names and prior request topics. The PC checks the selection and supplies readings after the request returns. Tool requests containing extra keys, including actions or queued jobs, are rejected.

Reports use a single snapshot and require both a recent packet and recent frame advancement within 800 ms. Replay is labeled. Descent assumes constant vertical speed and valid radar altitude. Braking assumes constant deceleration from the existing braking model. Missing data stays unknown. The tracked objective comes from the game, with no separate goal manager yet.

### Phase 4 preview in 3.17.3

Ask “How long until we stop?” and follow with “How did you calculate that?” to hear the assumptions. Ask “And speed?” to change topic. “Check again” refreshes the last supported local report from current data. The reference holds report identifiers for 45 seconds and expires on context changes. A repeat cannot replay an action. The explanation describes the method, even when the required readings are unavailable.

Use Stop response in the conversation panel during processing or playback. A manual push-to-talk press starts a new turn when the microphone opens. The superseded worker cannot submit a late reply, propose a ship command or clear the new turn. An external request already sent may finish and incur charges. Wake listening continues to avoid listening over Atlas speech.

Professional, Military, Casual and Minimal styles shape selected spoken gauge reports. Casual and Military also adapt descent and braking estimates. Urgent tool reports keep their direct wording. Captions retain the original report. Silent suppresses playback. The installed synthesis engine and voice are unchanged.

### Phase 5 preview in 3.17.4

Open Atlas → Answers → New card. Preflight and Approach create manual checklists. Compare requests a fuel and integrity comparison. Braking asks for an estimate using the existing braking data. These requests run locally. Voice recognition may still use cloud transcription when explicitly configured.

The host selects predefined card types from validated reports. Gauge cards show fuel, integrity or pilot vitals, including combinations. Readout expands the original response. Metric cards show braking, descent or quantum progress when the necessary measurements exist. Other questions retain a text answer. The timestamp applies to the report snapshot. The status strip above it continues to use live data. Ask again to refresh the report.

Each checklist has its own answer ID, revision and manual completion flags. Check or uncheck items as you verify them. These marks never operate ship controls or trigger confirmation. “Approach checklist” is a manual card. The existing “Landing checklist” command keeps its separate behavior. Progress is available while the answer remains in session history, up to 40 local answers. Pins preserve text in the existing file format. Manual checklists cannot be pinned.

When Atlas sharing is enabled, the shared deck can see cards corresponding to visible chat and update their checklists. It cannot browse the host's pins. An outdated edit is rejected and the display fetches the latest state. No external service handles card events.

### Phase 6 preview in 3.17.5

Open Activity in the local Atlas MFD header. The tracker shows the current contract, objective, reported progress and deadline where available. A deadline passing does not establish contract failure. Stale telemetry hides the contract. The newest manual checklist becomes the active checklist. Open returns to it and Untrack clears the reference without losing checkmarks. A new checklist replaces the reference. Completing the active checklist removes it from Activity.

“What’s next?” reads the first unchecked step or, without an active checklist, the fresh tracked objective. “Catch me up” summarizes the last three session events. These requests resolve locally after recognition. The timeline keeps up to 32 recent events in memory, including flight transitions, combat and landing warnings, objective changes and checklist milestones. Forget or restarting Vector clears it. Session events do not require the flight recorder. Answers explicitly requested by the pilot follow the existing chat sharing and pin rules.

Control Center → Atlas → Proactive assistance has three modes. Off is the default. Display shows brief advisories on the local MFD. Display and voice also permits optional speech. The host watches for the following transitions.

- Quantum fuel crossing the configured low threshold during piloting.
- A tracked objective or its progress changing. Existing mission voice takes precedence when enabled.
- Crossing five minutes remaining on a tracked contract.
- Leaving quantum travel with a current tracked objective. This does not imply arrival at the objective.

The MFD gives urgent warnings and pending confirmations priority. Advisories expire after 12 seconds, allow 20 seconds between same or lower priorities and suppress repeat categories for 60 seconds. Speech waits for the microphone, conversation and pending actions to clear, with an eight-second delivery window. Silent style, system voice settings and relevant alert mutes still apply. Pause suspends the new advisories for ten minutes. Existing alarms remain independent. No paid planner request or ship input is generated by background monitoring.

### Phase 7 preview in 3.17.6

The local Atlas MFD can refer to recent reports and manual checklists. Working memory holds up to 12 card references for ten minutes each. References expire on a ship or seat change, a telemetry interruption, Forget or restart. Existing history and saved text pins retain their previous lifetimes. This adds no new profile files.

- Open a recent gauge card in Answers. Ask “Which is lowest?” or “Read this card” to hear the snapshot. “Explain this card” uses local report descriptions when available.
- Compare now or “What changed since then?” compares available percentages to fresh readings in percentage points. The original snapshot stays intact. When opened in detail, the card shows the comparison until you leave it.
- Refresh or “Refresh this card” requests the original read-only report again and opens the result. An estimate still requires its original measurements.
- “Where were we?” or Resume in chat returns to the active incomplete checklist first, otherwise the latest remembered report. “Resume checklist” and “Previous report” are explicit alternatives. Progress comes from current checklist marks. No queued job, interrupted cloud request or ship action is replayed.

Each local display reports a short-lived token and its visible card ID. Hardware push-to-talk uses recent display references when they agree. Typed and on-screen microphone questions carry the originating display. Recognition uses the card referenced when recording started. A missing or ambiguous reference prompts the pilot to select a card. Visual context covers Atlas cards only. No desktop capture or model request is required. Cloud transcription may still apply if configured. The existing shared-chat setting governs visibility of spoken or typed replies. Remote decks cannot submit local context requests or receive local card navigation events.

### Phase 8 preview in 3.17.7

[Phase 8 acceptance](ATLAS-ACCEPTANCE.md#vector-live-3177--phase-8-acceptance) records the integrated regression checks, response measurements, Windows setup and rollback results, and remaining hardware and live-flight checks.

## MFD direction

Select predefined local cards dynamically. Give each card an identity and synchronize validated state and events across displays. Touch interactions should work locally without paid inference. Preserve history and workspaces, let pilots refer to visible information in conversation and restore interrupted tasks.

The starter catalog covers quick answers, general information, checklists, decisions, confirmations, numeric input, metrics, gauges, line charts, bar charts, comparisons, recommendations, tasks, reminders, warnings, timelines, sources and memory. Introduce these incrementally.

## 3.19 · UEX trading and session continuity

UEX trading moves forward from 3.22. Keep persistent memory, event history and session continuity in 3.19. Use a saved trading run as the first complete example of how those systems work together. This is the proposed implementation sequence. No 3.19 features have shipped.

**Pilot outcome** — Ask “I have 400,000 aUEC and 96 SCU free. What should I haul from here?” Compare opportunities on the Atlas MFD, save a run to Plan, then reopen it next session. Atlas should check what changed before recommending a purchase.

### Proposed phases

1. **Atlas reliability.** Close outstanding live voice and telemetry checks, evaluate the planner replacement and measure actual response time and API costs. Preserve the 3.18.8 settings layout.
2. **Public UEX coverage.** Inventory [UEX API resources](https://uexcorp.space/api/documentation/?set_lang=en_US) against the ten existing tools. Implement every useful public read-only feed, including [UEX calculated routes](https://uexcorp.space/api/documentation/id/get_commodities_routes/?set_lang=en_US). Cover market, geography, terminal, vehicle, commodity, item and refinery data. Document remaining gaps and why. Respect per-feed caching, quotas and outages. No user account access, report submission or UEX credential setup.
3. **Memory and event history.** Store pilot-approved preferences, ship profiles, meaningful flight events and session summaries locally. Include review, correction, deletion, retention, export and recovery. Distinguish reported facts from estimates and pilot entries. Keep replay separate. Retrieve only relevant context.
4. **Trade context.** Resolve the ship, starting location, available cargo space, budget, reserves, time and risk preferences. Use fresh telemetry where supported. Ask about missing inputs. Never assume the entire hold is empty or the entire balance is available. Keep personal constraints local where possible.
5. **Route comparison.** Keep Vector's existing price-pair calculation alongside UEX recommendations. Normalize terminals, units, observation time and game versions. Recalculate each candidate against the same supply, demand, capital and cargo constraints. Support partial loads, legality filters, container and elevator fit. Explain disagreements and flag unknowns. Both methods can share the same underlying reports.
6. **Trip planning and MFD.** Compare one-way runs, return loads and multi-stop loops. Show a route diagram, investment, gross margin, time, fuel, fees, estimated net profit and profit per minute. Include risk and confidence indicators with supporting evidence. Permit manual estimates where travel data is incomplete. Withhold rankings that require unavailable inputs. Save the selected route and its steps into Plan.
7. **Monitoring and continuity.** Restore objectives, task dependencies, reminders, saved workspaces and paused runs. Offer a startup briefing. Recheck prices, ship, location and cargo before resuming. Add opt-in price and opportunity watches with explicit scope, refresh limits, pause and expiry. Keep common controls in Atlas and advanced settings collapsed. No background paid AI calls or automatic trades.
8. **Acceptance.** Verify endpoint coverage with fixtures and live public reads. Test conflicting patches, missing stock, stale quotes, duplicate terminals, partial fills, route math, quota limits, provider outages and interrupted trips. Check deletion, rollback, replay isolation, MFD layouts, voice accuracy, latency and cost.

### Release boundaries

| Release | Focus |
| --- | --- |
| 3.19 | Public UEX integration, trading recommendations and monitoring, persistent memory, event history and session continuity |
| 3.20 | Research beyond UEX, additional community and official sources, cross-source checks and patch-aware answers |
| 3.21 | General navigation and fuel planning across activities, including better travel estimates for trade runs |
| 3.22 | Financial tracking and reconciliation of actual purchases, sales, expenses and realized profit against saved estimates |
| 3.23 | Mining, equipment and ship configuration |
| 3.24 | Career analytics |
| 3.25 | Personalized proactive assistance across activities |
| 4.0 | Integrated onboard AI across voice, displays, tools and sessions |
