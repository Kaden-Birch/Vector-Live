# Atlas tools · Vector Live 3.18.10

Enable OpenAI in Control Center → Atlas. Ask a question normally. Vector supplies recognized reports with the question. For missing information, Atlas can request one additional batch of up to three different tools. Vector runs local calculations, looks up any requested public data and sends selected results back for the final answer. A tool lookup normally uses two planner requests. Atlas can ask the model once to correct a malformed request for recognized read-only tools, bringing the maximum to three. Speech can incur separate charges.

For location and proximity questions, Atlas includes up to five fresh location labels in the initial request when available. For nearby commodity questions, Atlas can request `location` and `uex_prices` together. A spoken origin clarification within 45 seconds can reuse the previous price query with updated location data. The summary counts quotes across systems before trimming the visible list and flags quotes with unknown systems. A seller supplies goods to the pilot, so the price side is `buy`. Vector compares fresh location labels locally with the public UEX terminal directory before limiting the results to four. A shared city, moon, planet or system does not establish distance. If the directory or telemetry is unavailable, global quotes may still be shown. Check stock and report age before flying.

## Session plan

Open **Plan** on the local Atlas MFD. Atlas needs an enabled account with a key. Direct plan edits and monitoring run locally.

- **Tasks** shows the tracked contract, objective, progress and deadline when reported. Save as task copies the objective as it stands. Later tracker changes leave the copy alone. Mark it done yourself. Next moves an open task to the front. Edit changes the text or timer. Clear the minutes to remove a timer. Reopening clears its timer.
- **Timers** start at acceptance or manual entry. Set 1–1,440 whole minutes. +10 min extends a future deadline or starts ten minutes from now for an overdue or untimed task. Atlas checks for one minute remaining on longer tasks and for the deadline during fresh telemetry. A timer can expire during a gap.
- **Monitors** checks at or above or at or below your threshold, including the first fresh reading. Choose hydrogen, quantum fuel, estimated hydrogen minutes at recent burn, shields, hull, oxygen, health, speed, radar height or altitude. Missing readings and unsupported estimates wait for evidence. Event choices are quantum entry or exit, liftoff, touchdown, hit, shields down and objective update.
- **Control Center → Atlas → Assistance** controls interruptions. Off keeps results in Plan and Activity. Display adds a notice and Display and voice permits speech. Urgent warnings, muted categories, cooldown and Pause alerts can suppress a notice. Pause alerts lasts ten minutes. Pause a monitor individually to stop checking it. Each match fires once. Review the recorded reading before rearming.
- **Ask Atlas** to “Monitor hydrogen at or below 20 percent” or “Create a plan to collect the cargo and refuel before departure.” Review up to four proposed items and accept or discard the whole draft. “What's next?” includes the first open task. “My monitors” and “My plan” request summaries. Long lists may be abbreviated. Open Plan for the full list.
- **Limits** are 16 items including completed tasks and up to eight monitors. Remove old entries to free space. Telemetry loss or a ship or seat change pauses active watches and clears pending drafts. Resume manually with fresh telemetry. Personal tasks survive these changes. Forget, Atlas reset and shutdown clear the plan.

Plan is separate from Queue and the game tracker. It cannot issue commands, change contracts or execute steps. No provider polling or paid planning runs in the background. See [privacy](PRIVACY.md) for the handling of conversation and activity.

## Try in the cockpit

| Ask Atlas | What to expect |
| --- | --- |
| “Check shield sectors.” | A bubble, front and rear, or four faces according to the reported layout. Missing sectors stay unknown. |
| “How long until we stop?” | A stop time and distance if the current flight profile supplies a braking rate. |
| “What if I cut my speed in half before braking?” | A hypothetical calculation. At 100 m/s and 5 m/s², stopping takes 20 s and 1,000 m. At 50 m/s it takes 10 s and 250 m. Neither establishes obstacle clearance. |
| “Check again.” | For an active half-speed report, use half the latest measured speed. An explicit speed override stays fixed. |
| “How much hydrogen have we used in the last 30 seconds?” | Net change in percentage points and the actual interval available. A refuel can affect that change. |
| “How long until shields are full?” | A projection from recent overall recovery when the trend supports it. |

## Catalog

| Tool | Returns |
| --- | --- |
| `brief` | Up to two priority concerns or a situation summary |
| `ship` | Vehicle class, gear, landed state, shields and hull |
| `flight` | Speed and vertical speed in m/s, sea level and radar altitude in metres |
| `shields` | Reported face percentages. These cannot establish projectile direction or precise hull damage. |
| `integrity` | Overall shield and hull percentages |
| `reserves` | Hydrogen and quantum fuel percentages |
| `systems` | Available power switches and VTOL state |
| `vitals` | Health and oxygen percentages |
| `environment` | Available temperature, heart rate, food, thirst and atmosphere readings |
| `location` | Up to five reported place labels |
| `warnings` | Supported annunciators and landing warning |
| `objective` | Tracked title, objective and validated progress counts |
| `transit` | Quantum destination, state and available ETA and distance |
| `braking` | Constant-rate stop time and distance. Optional speed in m/s or multiplier. |
| `descent` | Time to ground at steady descent over level terrain, with optional sink rate in m/s |
| `compare` | Net change across comparable fuel, shield and hull readings |
| `endurance` | Estimated seconds to empty at the recent hydrogen burn rate |
| `recovery` | Estimated seconds to full at the recent overall shield recharge rate |

## Atlas MFD

With Atlas enabled, select Atlas on a dashboard panel. Use Trends or Tools in its header, or open Answers → New card. These instruments operate locally. Asking Atlas a question or using Refresh · AI uses the conversational planner.

- **Trends** opens Systems, Flight or Pilot history. Choose 30 seconds, one, two or five minutes. Select a gauge to see its sampled range, direction and net rate. The plot rescales to the observed range. Each small chart has its own scale. The label pp means percentage points. Dashed lines mark recent recorded events inside the plot interval.
- **Hold** freezes this view. Drag the chart to hold the nearest reading. Left and right arrows move between samples while the chart is focused. Resume returns to the latest readings. The underlying history continues to advance. Unheld views refresh about once per second while visible. Stale telemetry clears current values. Partial coverage can reflect a shorter interval or missing metrics.
- **Events** shows up to ten recent transitions and the most recent recorded hit, hull loss or shield depletion in that interval. Before and at-event gauges compare adjacent frames. They cannot identify the cause of a hit.
- **Tools** opens Braking and Descent. Enter a speed or positive sink rate in m/s and choose Calculate. The override remains fixed while other readings refresh. Reset returns to measured inputs. Braking requires a measured or manually configured deceleration. Descent requires usable radar altitude and assumes level ground. These estimates never change ship controls.
- **Answer cards** appear automatically for supported results. Try “Shield trend”, “Event history” or “Last hit report”. Compare produces signed bars. UEX price and route results show community reports and estimated gross profit. RSI status shows reported service states. Inspect opens the captured card and answer text. A trend card also links to the separate live view. Snapshots preserve bucket extremes in up to 50 points per series. Full instrument plots use up to 301 samples. Card graphics stay in recent session history. Pins save text only.

Run test_atlas_scope.py and test_atlas_scope.js for the projection, validation, display and sharing checks.

## Rolling context

Ask “How much hydrogen did we use in the last three minutes?”, “What happened around the last hit?” or “Has my oxygen been falling or fluctuating?” A fresh snapshot includes the reported flight or personal state, pilot activity, selected power states, landing warning and whether an objective is tracked when known. It can include up to three events from the past 30 seconds and gauge changes of at least 0.1 percentage points across up to ten seconds. Older warnings may have cleared. A descent alone does not establish landing intent.

| History tool | Evidence |
| --- | --- |
| flight_trend | Speed and vertical speed in m/s, altitude and radar height in meters |
| systems_trend | Shield, hull, hydrogen and quantum fuel percentages |
| vitals_trend | Health and oxygen percentages, heart rate in bpm |
| event_history | Up to ten newest recorded transitions, elapsed times and truncation status |
| incident | Latest reported hit, shield depletion or hull loss, including available shield, hull and health percentages immediately before and at the event |

The five tools default to 60 seconds. Request 5–300 seconds with windowSeconds. A trend needs at least four seconds of continuous readings. It reports start, end, sampled low and high, net change and net change per second. A rising then falling series is mixed even if its net change is zero. Short coverage or missing metrics produce a partial result. No interpolation fills missing data. Percentages change in percentage points. Neither the sequence of events nor a gauge drop establishes the cause, attacker or impact location.

While enabled, Vector keeps up to 301 approximately one-second samples and 96 event records from the last five minutes. Event comparisons also use the previous processed frame. Fixed labels cover flight, quantum travel, combat, power, landing warnings and selected objective or fuel updates. Events may be missed or combined. Old samples expire on advancing frames. Changing telemetry context, interruption, disabling Atlas, Forget or restart clears the rolling window. The separate Activity display keeps its existing session log. Replay is labeled. No flight recording is required.

## Public data

Try “Where can I sell gold near Lorville?”, “Find a trade run from Daymar with 64 SCU and 200,000 aUEC”, “How big a box can a Hull A take?” or “Is the PU down?” Public lookups can run without fresh ship readings. A repeat reuses the same filters and may reuse cached data. The display shows the retrieval time in UTC. Provider updates can be much older. Data from community sources may be incomplete or reflect another patch.

| Provider | Read-only tools | Cache lifetime |
| --- | --- | --- |
| [UEX](https://uexcorp.space/api/documentation/) | uex_commodity, uex_terminals, uex_refineries, uex_vehicles, uex_versions | 15–60 minutes |
| [UEX market](https://uexcorp.space/api/documentation/id/get_commodities_prices_all/?set_lang=en_US) | uex_prices, uex_routes, uex_history, uex_items, uex_dealers | 3 minutes for commodity quotes and routes, 10 for history, 15 for items and dealers |
| [RSI Status](https://status.robertsspaceindustries.com/index.json) | rsi_status | 60 seconds |
| [Star Citizen Wiki](https://api.star-citizen.wiki/developers) | wiki_vehicle via UEX UUID, wiki_patches for Comm-Link headlines | 60 and 30 minutes respectively |
| [SC Trade Tools](https://sc-trade.tools/v3/api-docs) | sct_boxes for single-box size, sct_locations for place type | 60 minutes |

Buy and sell use the player's perspective. Routes pair positive quotes at different terminals for the same commodity. The calculation skips zero or missing reported quantities and known conflicting patches. Whole SCU are limited by supply, demand, optional cargo space and budget divided by unit cost. Gross profit equals SCU multiplied by the sale price minus the purchase price per SCU. Both legs updated within 24 hours rank first. Within each group, rank by gross profit with constraints or spread per SCU otherwise. Three candidates at most are returned. A provider modification timestamp may differ from the last observation. The LIVE version listing cannot establish a quote's patch.

These are trade candidates. Check legality, access, ship fit, stock and demand in game. Vector does not calculate travel time, fuel, fees or risk here. Broader place searches fall back to matching public terminal IDs when desk labels do not match.

### Adding a source

Declare a Provider and fixed HTTPS Feed paths in an adapter. Set byte and cache limits. Use batch.read with public catalog identifiers only. Filter locally and return a bounded Result with allowlisted fields, units, timestamps and limitations. Register external tools through atlas_core.REGISTRY and include the module in release-files.txt. Update privacy notes and test fixtures. No provider needs access to cockpit objects or the OpenAI key.

Requests share a 14-second lookup budget, up to ten uncached GETs, six seconds per socket operation and a per-provider limit of 30 attempts per minute. Redirects are disabled. Rate limiting triggers a one-minute cooldown. Expired results are never used as a fallback. The cockpit lock is released during lookups. Local tools sample once afterwards. A model receiving provider results can only return a reply.

## Evidence and limits

Local telemetry requires an advancing frame and recent packet, both less than 800 ms old. Each batch uses one snapshot. Results include source, sample age, units, status, assumptions and selected values. Replay is labeled. Missing data never becomes a fabricated zero. Measured gauge values can legitimately be zero.

Braking uses the manual or learned local deceleration. Time is speed divided by deceleration. Distance is half the starting speed multiplied by the stopping time. Descent uses radar height divided by positive downward speed. The landing limit is advisory. Hypothetical inputs never change the vehicle or stored profile.

Comparison uses up to 60 seconds, with at least four seconds of coverage. Endurance requires at least 15 seconds of consistent net burn. Recovery uses four to ten seconds. Both projections require more than 0.1 percentage points of movement and recent progress. Missing samples, reversals or a gap over two seconds can prevent estimates. Raw history stays local. Forget, disabling Atlas, lost telemetry and a seat change clear the sample window. This does not require a flight recording.

## Implementation and checks

`atlas_registry.py` owns the request schema, validation, tool metadata and execution limits. `atlas_core.REGISTRY` is the fixed catalog. The model sees descriptions generated from the same definitions. A valid request can combine simple names and parameterized calls.

```json
{"tools":["shields",{"name":"braking","args":{"speedFactor":0.5}}]}
```

Supported overrides are `speedMps` (0–10,000), `speedFactor` (0–10), `sinkMps` (0.21–10,000) and `windowSeconds` (5–60 for compare, 5–300 for the five history tools). These bounds validate inputs and do not specify vehicle capabilities. Only one argument per local tool is accepted. Unknown names, duplicate tools, booleans, nonfinite numbers, extra arguments and mixed actions are rejected. A follow-up response may only supply a reply. Local control confirmations remain separate.

Run `test_atlas_registry.py` for deterministic examples and `run_checks.py` for the isolated suite. The Windows staged smoke test also exercises the two-request path with a simulated provider. Run test_atlas_sources.py for the offline provider and mixed-batch checks.
