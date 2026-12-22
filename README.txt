VECTOR LIVE 3.18.10    /    WINDOWS DESKTOP PREVIEW

Read BEFORE-INSTALL.txt before starting. For help, see TROUBLESHOOTING.md.
See RELEASE-REVIEW.md and DEPENDENCIES.md before considering distribution.

ATLAS VOICE

Try "Atlas, quantum destination" or "What's my fuel situation?"
Atlas requires an enabled OpenAI key. Questions include selected telemetry.
Audio uses OpenAI transcription. Optional local neural speech prepares
the next sentence during playback. See docs/ATLAS-RESPONSE.md in the source.

STREAMING VOICE

Enable Atlas and speech, then open Atlas > Overview > Voice.
Cedar is the default for enabled Atlas without a prior voice selection.
Cedar and Marin incur OpenAI charges for answers, voice tests, progress,
reminders and spoken advisories. Choose Windows or Lessac for local speech.
Urgent warnings stay local. After three seconds Atlas can say "Checking."
At six seconds it can give a relevant update. Replay stays labeled visually.
Press your push-to-talk key to
interrupt and ask again, or tap Stop response to silence the answer.
Read the displayed answer to verify critical numbers.

ATLAS TOOLS

Ask "Check shield sectors", "How long until shields are full?" or
"How long will our fuel last?" Ask "What if I brake at half speed?"
for a hypothetical estimate. Time to stop requires a manual or learned
braking rate. Estimates assume current conditions continue.

Atlas can request up to three read-only tools together. Vector performs
the calculations on this PC and sends the selected results to OpenAI
to explain. A short sample window supports comparisons without recording
a flight. Missing readings and interrupted trends can prevent estimates.

Ask "Where can I sell gold?" or "Find a run for 64 SCU and 200000 aUEC."
Enabled Atlas can query UEX, RSI Status, Star Citizen Wiki and SC Trade
Tools on demand. Only public feed requests and public IDs go to those
sources. Verify community prices, stock and container fit before buying.
Answer timestamps show when Vector fetched the data.

ATLAS INSTRUMENTS

On the Atlas MFD, open Trends and select a reading. Drag the graph to
hold a sample. Resume to follow new readings. Events shows transitions
and incident gauges. Tools calculates stopping distance or descent time
using current or hypothetical inputs. These local controls do not call
OpenAI or operate the ship. Inspect opens a graphical answer and its text.
Refresh an answer through AI only when you want another planner request.

SESSION PLAN
On the local Atlas MFD, open Plan. Save a tracked objective or add a
personal task. Next prioritizes it. Minutes sets a deadline from now.
Monitors check one threshold or event until triggered or paused.
Try "Monitor hydrogen at or below 20 percent" and review the draft.
Use Control Center > Atlas > Assistance for display or spoken notices.
A telemetry interruption pauses watches. Resume them manually.
The plan clears on Atlas reset, Forget or shutdown. No profile changes.

SITUATION AND HISTORY

Ask "How has my speed changed in the last two minutes?" or "What happened
around the last hit?" Atlas keeps up to five minutes of selected readings
and events in memory while enabled. On-foot health and oxygen are included
when available. Answers distinguish partial coverage and mixed trends.
A seat change or telemetry break starts a new window.

ATLAS WORKING MEMORY

On this PC, open a recent Atlas gauge report under Answers. Compare now
measures changes since the snapshot. Refresh makes a new report.
Try "Which is lowest?", "Explain this card" and "Resume checklist".
Resume in chat returns to the active checklist or a recent report.
Atlas keeps references to up to 12 local reports and checklists for ten
minutes. Changing ship or seat, losing telemetry or using Forget clears
these references. Saved pins remain text. No desktop capture is used.

ATLAS ACTIVITY

On the local Atlas MFD, open Activity for your tracked contract, current
manual checklist and recent events. Ask "What's next?" or "Catch me up".
Control Center > Atlas > Proactive assistance defaults to Off. Choose
Display or Display and voice to enable advisory updates. Pause 10 min
affects only these updates. Existing flight alarms remain independent.
Session activity clears on restart or Forget. Opening Activity is local. Asking Atlas a question uses OpenAI.

ATLAS DISPLAY CARDS

Open Atlas > Answers > New card, or ask for "Fuel and shields",
"Preflight checklist" or "Approach checklist". Gauge comparisons and
estimates are snapshots. Ask again to refresh. Readout shows the text.
Checklist taps are manual marks shared with authorized Atlas displays.
They never operate the ship. Progress stays in session history only.
Pinned reports save the original text locally.

ATLAS CONVERSATION

Try "Fuel and shields", then "What about oxygen?" or "Check again".
For estimates, ask "How did you calculate that?" within 45 seconds.
Use Stop response in the conversation panel or press push-to-talk to
interrupt. A cloud request already sent may still incur a charge.
Voice style changes spoken phrasing. Silent keeps captions.

ATLAS REPORTS

Try "Brief me", "Fuel and shields", "What is my objective?",
"When do we arrive?" or "How long until touchdown?" by text or push-to-talk.
Reports use available game telemetry. Descent assumes a steady vertical speed.
Stopping time and distance require braking data and assume constant braking.
These estimates are advisory. You retain control.

SETUP GUIDE

A fresh live profile opens Launch > Setup guide. Existing profiles skip it.
The guide walks through the game connection, monitor selection, Winwing
checks, audio and a final status review. Each change saves when applied.
Exit setup to continue later. Use Launch > Setup guide to repeat any step.
To enable manual ship commands go to Launch > Game connection separately.

On first upgrade launch, Vector snapshots the shared profile before migration.
Keep the previous installation. A recognized tray or game sign-in entry
moves to the new copy. Check startup after rollback. See TROUBLESHOOTING.md.
New archives do not contain manufacturer marks. Recognized local artwork
from a previous 3.13 or 3.14 install or the current portable folder can
still display. Without it, the theme and manufacturer text are available.

INSTALLATION

For the GitHub source ZIP, extract the full folder and use Start.cmd
with Python 3.12 or 3.13 x64. Keep the console open. The following
installer instructions apply only to the separate private Windows preview.

1. Exit old copies via the tray. Back up %LOCALAPPDATA%\Vector Live
   and your portable folder with Vector closed.
   Run the matching VectorLiveSetup-<version>-x64.exe and launch that version from Start.
   This is an unsigned private test build. No separate Python is needed.
   An existing installed profile is reused automatically. Versions share
   the same data. Launch one at a time. Uninstalling one version leaves earlier apps intact.
   Without an installed profile, select Yes and choose the folder with Start.cmd
   to copy your settings, Windows-protected telemetry secret, flight history,
   Atlas notes, voice model and GLB files. Choose No for a fresh profile.
   Import preserves saved mic, game action, haptic and LAN preferences.
   The Atlas key remains shared with older builds on the same Windows account.
   Keep your previous installation until you verify the new one.

2. Control Center opens in Chrome or your default browser. Launch Vector
   again or double-click the tray icon to reopen it. Use the tray to exit,
   open the data folder or stop vibration. Use Launch > Data source for replay.
   Reopen displays is off by default. Launch your screens once and enable
   the option to reopen them at startup. Identify displays shows numbers
   for three seconds. Vector matches unique monitor serials when exposed,
   otherwise it uses Windows display names. Check names if cables change.
   Use System for service status. View Logs/vector.log in the data folder.
   Optional voice download and configuration restore are in the Vector Live
   Start menu folder. Close Vector before restoring a backup.

   Installed data is under %LOCALAPPDATA%\Vector Live\Data. Uninstalling
   through Windows removes the app and keeps this profile and saved keys.
   Put custom GLBs under Data\models. The previous portable version continues
   using its original folder. Never run both versions at the same time.

   Portable source alternative only: use Python 3.12 or 3.13 x64 and Start.cmd.
   Starting from source does not install the standalone runtime.
   See windows/BUILD.md in the source tree for packaging instructions.

3. Launch > Game connection > enter the Star Citizen telemetry secret, choose whether
   to allow game commands and select Save and reconnect. Saved secrets
   use Windows DPAPI. A blank field keeps the current saved secret.
   For Atlas, add and enable your OpenAI key. Push to talk is the default.
   Enabling open mic saves that choice. Turn it off in Atlas > Audio & controls.
4. Use Launch to choose your primary touchscreen and optional second
   screen. Click Launch dashboard. Stop dashboard closes the windows
   and leaves the host and browser deck running. System > Exit Vector Live or the
   tray exits the host. Closing Chrome alone will not exit Vector.
5. Use Dashboard for primary and secondary presets, Haptics for stick
   and throttle, Hardware for touch diagnostics, Flight
   for guidance defaults and Atlas for voice. Save or Apply sends edits
   to open displays. The dashboard retains page selection, Atlas, mode
   navigation, route entry and flight operations. Recording, active guidance
   and unsaved drafts are not restored on startup.
6. The browser flight deck starts at http://127.0.0.1:8380/ by default.
   Select Open browser deck from Launch, or append #aux for layout B.
   For iPad use Launch > LAN display > Stop and change settings, choose a private
   PC address and enable any wanted controls and Atlas. Start sharing.
   Use the displayed URL on the PC or tablet. The chosen address replaces
   the loopback listener. This selection, port and access persist.
   If Windows asks, allow private networks only. No pairing, login or TLS.
   Anyone who can reach that port can see telemetry and the visible wallet,
   request enabled actions and use enabled Atlas chat, PC mic and paid API.
   Use a trusted network only. Do not forward the port. The browser deck
   has no settings endpoints. The stream targets 20 frames per second.
   The game, network and browser may deliver fewer updates.
7. Monitor selection, web listener, game command permission and Flight
   Director defaults live in launch.json. Replay uses a separate file.
   Keep your data folder to retain these settings. Configuration backups
   exclude launch.json, credentials and logs. Do not share private URLs.

UPDATES (INSTALLED WINDOWS BUILDS)

Installed Windows copies check GitHub Releases on startup and every six
hours. Stable is the default. Choose Beta or turn off automatic downloads
in Control Center > System > Updates. Replay, recovery and portable copies
skip automatic downloads. No GitHub account or signing certificate is needed.

Vector downloads newer Windows installers and checks the SHA-256 digest
reported by GitHub. The EXE is unsigned. Choose Open download folder, back
up the profile, close the game and exit Vector before running setup.
Downloads are in %LOCALAPPDATA%\Vector Live\Data\Updates.
Keep the previous version for recovery. See TROUBLESHOOTING.md.

ATLAS DISPLAY

Tap a dashboard page name and select Atlas. Pin across modes keeps the
display in place. For a saved preset use Dashboard > Studio. Ask Atlas opens
the existing chat. Answers searches questions and replies without a cloud call.
Choose a result to keep it on the display. Latest returns to new answers.
The timestamp marks when the answer was recorded. Read the separate strip
for current alerts or the active quantum destination, distance and ETA.
Pin answer saves a copy on this PC. Recent holds 40 reports this session.
Up to 20 pins survive restarts. Forget also erases pinned answers.
Replay uses separate pins. Shared tablets only see shared session chat.

WINDOWS INTEGRATION

Under Launch > Displays, first choose the touchscreen and launch the deck.
Windows startup is optional. Sign-in choices take effect at your next login.
Manual start adds no startup entry. Start in tray loads Vector immediately.
Wait for Star Citizen starts a tray monitor that loads the full app when
StarCitizen.exe appears. Double-click the tray icon to open Vector early.
Explicitly exiting Vector stops monitoring until you relaunch or sign in again.

Enable Open saved displays when Star Citizen starts for hands-free display
launch. This takes priority over Reopen displays. Close displays after Star
Citizen exits observes about eight seconds of absence. It leaves Vector
running for the next session. Losing telemetry alone does not close displays.
Enable quiet startup to skip the browser on manual launch. These options
never control the ship or launch the game.

Atlas > Audio & controls selects the mic, channel and Windows or neural output.
For optional offline US English speech, run Install-Voice.cmd, restart Vector,
and choose Lessac High in Atlas > Overview. Try rate 0. Existing
Lessac Medium installations keep working. Installing Lessac High leaves
Medium on disk. Choose Windows voice to switch back to system speech.
Atlas gives brief spoken feedback for slower requests when speech is on.
Open mic stays optional. Without a key Atlas is off. Vector still works.
The 15-second meter is local. Saving a microphone turns off open mic. Use
Atlas > Audio & controls to enable it again. If a reconnected device still does not
appear after Refresh devices, restart Vector to refresh Windows audio.
Hardware > Devices shows per-display touch and focus information.

System > Download diagnostic report saves selected counters and service
events. CPU and memory describe the host, excluding child renderers. A
renderer failure gets one automatic dashboard restart per minute. An
interrupted installed session pauses automatic displays, network sharing,
wake listening and motor auto-connect on the next startup. Exit normally
and reopen to resume saved preferences. A Windows shutdown can also leave
this recovery marker if Vector was still open.

FLIGHT DIRECTOR

Tap Director in the flight header or Flight Director in the tablet shortcut
bar. Select Flight in the Control Center to change the default plan.
Enter your distance, climb and descent angles, cruise height, arrival height
and braking rate. Tap a number for the keypad or type directly in the editor.
Hover below 2 m/s with the ship pointed toward your intended destination.
Capture & Start records your heading and starts guidance. Fly the indicated
path yourself. Return to MFD keeps the plan open. End Route clears the plan.

This view has no flight output. You remain responsible for steering, thrust,
master mode, gear, braking and landing. The 3D map integrates reported speed,
vertical speed and heading. It has no waypoint fix. Sideways or reverse
motion, terrain changes and drift can make the displayed track inaccurate.
The guidance ball shows estimated flight path, not ship attitude. Terrain
filtering uses observations below you. It cannot see obstacles ahead.

Vector no longer includes the virtual controller, keyboard output, flight
binding editor or automated flights. First launch cleans up matching stock
3.11.1 program files only. Modified files and user configuration stay on
disk. Old control profiles are ignored. This release cannot relay a physical
joystick to the game. If you previously used passthrough, check your physical
bindings in Star Citizen. No game bindings or installed drivers are changed.

Quick controls require the game telemetry actions option and Vector's
permission. Each command needs a tap or an explicit Atlas confirmation.
Push-to-talk and 3D model motion use input only. The dashboard can still
switch pages, record flights, present reminders and play haptic effects.

CONTROL CENTER

Launch holds Displays, Game connection and LAN display. Dashboard holds
Studio and Ship profile. Set the theme, effects and wallet visibility in
Ship profile. Haptics includes Motor limits & tests. Flight holds planning,
recordings and fleet history. Hardware holds device status and touch diagnostics.
Atlas > Overview manages access, voice, volume, style and assistance.
Audio & controls includes microphone, push to talk, open mic and playback.
Alerts groups spoken warnings and thresholds. Memory & queue lets you
review saved notes, cancel instructions and manage LAN access.

The page picker skips unsupported pages. Saved presets and pins return
when their data returns. Old Braking slots use Stop profile. Beside
Atmosphere, Flight computer shows terrain closure and sink limit in
place of repeated radar and vertical speed. Expand it to see both again.
Stop, fuel and recovery estimates need flight samples.

Gunfire, shaker and resistance settings require a nonzero signal from the
current ship and seat. Reopen Haptics after receiving a new signal.
Ammo estimates also require weapon capacity.

DASHBOARD AND FORECASTS

Dashboard > select display and context. Drag tiles, adjust widths or pick
a quick layout, then Apply & save. The preview forces your selected context
with current data. It cannot send ship commands. Primary, Secondary,
Tablet 1 and Tablet 2 use the browser links /, /#aux, /#tablet1 and
/#tablet2. Bookmark the appropriate URL on each tablet. The paired-row
portrait layout keeps fixed widths to preserve instrument legibility.
Custom boards A–C are shared by the ship's displays. Dashboard JSON
contains layouts, widget selections, bar, switching and forecasts only.
Imports must be applied before they replace the saved configuration.

Forecasts are advisory and do not change control outputs. Select a page
by tapping its MFD title, or save it in Dashboard. Use Telemetry > Active signals to
check the current frame. Game-provided default zeros are possible.
* Approach projects forward travel from speed and vertical velocity.
  It assumes level ground. The colored time line below the profile shows
  the recovery window with two seconds of amber before zero clearance.
  It cannot detect rocks, obstacles or terrain ahead. Vertical recovery
  needs two usable learned deceleration samples in that environment.
* Stop profile assumes full immediate constant deceleration. Start leg
  starts an independent per-display speed integral. Turns, drift and
  climbs introduce error. A telemetry gap resets it. This is not waypoint tracking.
* Fuel range estimates hydrogen only at constant speed and consumption.
  After return projects the remaining outbound leg plus the full route
  back. Reserve is subtracted from usable range.
* Trends projects 5 or 10 seconds from a short recent slope. Abrupt
  maneuvers make these projections unreliable. Fleet comparison separates
  atmospheric and space measurements. Landing history starts in 3.11.

Automatic switching
With Auto switching enabled in Ship profile, changing an MFD with an
arrow, page picker or Atlas lasts until the flight context changes.
Tap a page title and choose Pin across modes to hold that display.
An amber pin marks a held page. Reset clears all page overrides on
this display. For a manual vehicle selection use Auto beside On foot.
Primary and secondary layouts can have different saved presets.

ATLAS KEY MANAGEMENT
Control Center > Atlas. Paste the OpenAI key and select Save & enable
OpenAI or Enable this session. No restart or console key prompt is needed.
Save uses Windows DPAPI in %LOCALAPPDATA%/Vector Live/atlas.dpapi.
The same key is available to live and replay on this Windows account.
Speech preferences are separate. Session keys temporarily override the
saved key. Remove clears the local saved key and current process key.
If OPENAI_API_KEY is set externally it can load again on next launch.
Key changes stop open mic. No verification request is made on save.
Keep the PC control center URL private. No key entry on the LAN deck.



BACKUPS

Use System > Export backup. To restore, close Vector, place a trusted
Vector-*.json backup in Backups, run Configuration.cmd and select R.
Review your motor settings after restoring. Auto-connect is turned off
on restore. Older backups can be used. Retired control settings are skipped.

FLIGHT ANALYSIS
Tap Envelope in Flight computer or Landing. Sink limit assumes learned
vertical braking and one second to react above level ground. Radar closure
uses a short filtered trend, including rising terrain. Travel to contact
assumes constant velocity and terrain trend. There is no obstacle scan.
The atmospheric ladder estimates flight-path angle from speed and vertical
speed. The game schema has no absolute pitch or roll. Readouts may differ
from where the nose points. Approach scores below 150 m consider gear,
sink and lateral speed. Touchdown scores use recent sink relative to the
selected soft landing limit. These are local estimates, not game ratings.
Record in Flight to review up to 60 seconds at a time with graphs
and a heading-based estimated ground track. Earlier logs lack heading.
Reverse, sideways, space and curved flight can distort the track.

HAPTICS
Haptics shows the computed mix and sent motor values, not sensor feedback.
Adjust the ship curve, attack, sustain, decay and effect routing, then save.
Use Motor limits & tests for device setup and Weapons for recoil tuning. Distinct
shield side losses bias left or right throttle where four faces are supplied.
Some hardware drives both sides together. Ambiguous hits stay balanced.
Weapon recoil requires a telemetry gunfire signal. RPM timing is estimated.
Engine startup builds gradually and spool, entry and exit feel different.


ON FOOT AND VEHICLES

When seated with unknown vehicle telemetry, tap On foot, Ground or Grav-lev
in the top bar. Auto restores detection. Manual selection changes the view
only. Wallet visibility is under Dashboard > Ship profile > Effects.
Select an on-foot tile for details. Use Atlas > Alerts for callouts.
