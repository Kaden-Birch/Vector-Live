# Privacy and backups

[Back to Vector Live](../README.md)

For a local, read-only first session, leave game commands, LAN sharing, recording and cloud services off. Review these settings after importing an older profile. Saved choices can re-enable devices and sharing.

## Atlas session plan

The board stays in memory and is unavailable through the LAN deck. Direct edits and threshold checks make no planner requests. Spoken or typed requests use the configured cloud services. Asking about your plan or next step can include task text and monitor details. Activity summaries can include monitor events. These answers follow normal chat, speech, pinning and sharing settings. Do not enter secrets. Forget clears the board.

## What stays on the PC

| Data | Where to find it |
| --- | --- |
| Portable settings, notes, models, logs and recordings | Alongside `Start.cmd` in the extracted folder or its subfolders |
| Installed preview profile | `%LOCALAPPDATA%\Vector Live\Data` |
| Saved Atlas key | `%LOCALAPPDATA%\Vector Live\atlas.dpapi`, shared across versions for the same Windows account |
| Saved telemetry secret | `telemetry.dpapi` in the active profile |

Windows protects saved credentials with DPAPI. Ordinary settings, notes and recordings can contain readable personal information. Keep the **Control Center URL** private. It contains a per-run access token and may appear in browser history. Share only the browser deck address when you deliberately enable LAN access.

## LAN sharing

The default browser deck listens on the same PC at `http://127.0.0.1:8380/`. A tablet needs a private network address instead.

1. On a trusted private network, open **Launch → LAN display**. Stop the current listener to change settings.
2. Choose the PC's private address. Leave remote controls and Atlas disabled unless everyone with access to the network is trusted with those capabilities.
3. Start sharing and open the displayed deck address on the tablet. Allow only private networks if Windows prompts.
4. Stop sharing when done. Select loopback again for PC-only use. The address and access choices persist.

**There is no login, pairing or transport encryption.** Anyone who can reach the port may see telemetry, visible wallet information and the current local ship model. Enabled controls allow action requests. Shared Atlas can expose conversation content, allow PC microphone use and incur API costs. Never forward the port to the internet. Configuration and key management belong in the local Control Center.

## Atlas display

Local displays send temporary display identifiers and visible card IDs to the host. Atlas keeps up to 12 report or checklist references for ten minutes each, plus up to 32 session events. No screen capture is involved. The Activity panel and local card navigation remain on this PC. A shared Atlas session can expose spoken or typed answers in chat and allow edits to visible manual checklists. Forget clears the local activity history and working references.

The last 40 answer cards stay in session memory. Pinning saves question text, rendered answers (including any readings) and timestamps as plain text in atlas-pins.json on this PC. Replay uses demo-atlas-pins.json. Unpin removes the saved copy. Use Forget on the local Atlas window to clear all answers, notes and chat. Recovery snapshots and independent backups may still contain earlier pins. Searching or opening cards makes no AI calls. Pins are excluded from the planner and LAN responses. Enabling shared Atlas can still expose the same content in recent chat.

## Voice and cloud requests

Push-to-talk is the default. Open mic is opt-in under **Atlas → Audio & controls**. The microphone meter under **Atlas → Audio & controls** runs locally. Optional voice installation downloads a model separately.

Atlas requires an OpenAI key and explicit enablement. A saved key alone does not turn on Atlas. Existing enabled OpenAI profiles use the new telemetry behavior on their next request. Disabling Atlas or clearing the key stops wake listening and clears queued instructions and planner context. Stored notes and pins remain.

Enabled Atlas with speech on and no explicit voice selection defaults to Cedar in 3.18.7, including on upgrade. Cedar and Marin use paid OpenAI audio for answers, progress, spoken reminders, advisories and voice tests. Choose Windows or Lessac under Atlas → Overview to keep output local. The PC opens a temporary Realtime connection while planning. It sends the spoken script with voice instructions, including reminder text when due. That text may contain telemetry, public source data or details from your question. Shared Atlas users can trigger spoken answers. The speech connection receives no microphone stream or tool access. Stopping playback cannot undo submitted requests. Vector can hold up to 16 completed, fixed progress and advisory clips in process memory. It does not save them to disk. Windows and Lessac output keep speech synthesis local.

With Atlas enabled, submitted audio goes to transcription. Conversation requests include the question, up to six recent context entries, saved preferences and a compact snapshot. Fields can include live or replay status, sample age, ship class, speed, altitude, descent, gear, landing state, warnings, shields, hull, fuel, oxygen and health. Location and proximity questions can include up to five current game location labels in the first model request. Vector does not send those labels to UEX. Specific reports may include locations, destinations, objectives, active checklist information, recent events, selected card readings or local calculations. Relevant information can recur in recent dialogue. Raw packets, wallet, authentication fields and profile files are excluded from automatic snapshot collection. Stale snapshots omit readings.

Enabled Atlas can contact UEX, RSI Status, Star Citizen Wiki and SC Trade Tools when a question or report refresh calls for public data. Existing enabled profiles get this behavior. These providers see the IP address, Vector version, requested feeds and sometimes public terminal, commodity or vehicle identifiers. Search text, telemetry, budget, notes and OpenAI credentials stay out of those GET requests. Filters run on the PC. A bounded in-memory cache lasts at most the cockpit session. Selected public results go to OpenAI for the answer. Existing sharing and saved answer rules apply. Disable Atlas to prevent new Atlas lookups.

The local Atlas MFD requests readings from the PC while its instrument panel is open. Selecting gauges, holding a chart or entering hypothetical values in Tools makes no paid requests. The LAN deck cannot request these instruments. New chart and provider panels stay on the PC. Existing shared chat can still include the corresponding answer text. Recent answer graphics remain snapshots until removed from session history. Pins store text only.

A malformed request for known tools can trigger one paid correction. Each turn can include one more paid request for the model to interpret up to three [read-only tool results](ATLAS-TOOLS.md). These can include individual shield faces, suit readings, power states, location labels, hypothetical inputs and derived trends. Enabled Atlas keeps up to five minutes of selected readings and up to 96 transitions in memory, separate from the Activity panel. Questions can send the current phase, pilot and power state, objective presence, a landing warning, recent event labels with ages and short gauge changes. Requested tools can also send event summaries, adjacent incident gauge values, sampled ranges, rates and actual durations. Raw time series stay local. Changing seat, lost telemetry, disabling Atlas, Forget or restart clears this rolling history. Prior answers and pins follow their own retention rules. There is no continuous telemetry upload. Shared Atlas participants can initiate requests. Existing conversation content and pins are separate from the telemetry filter. Your own text or speech can include game information. Provider billing and retention policies may apply. Use session-only access if you do not want to save a key. An externally configured `OPENAI_API_KEY` can load again on restart.

## Update checks

Installed copies check GitHub Releases at startup and every six hours and download newer Windows installers automatically. Disable this in **System → Updates** to check and download manually. GitHub and its download hosts receive network information such as the IP address and updater user agent. No account token, telemetry or profile is included. Vector saves update preferences and download details in updates.json. Installers stay in Data/Updates. Vector checks GitHub's SHA-256 digest. Setup is unsigned and runs only when you open it.

## Back up before changing versions

1. Exit every copy of Vector. Copy the entire `%LOCALAPPDATA%\Vector Live` folder if present, plus any portable folder, to private storage.
2. Keep `flights.sqlite` with its `-wal` and `-shm` files when present. A configuration export omits recordings, credentials, Atlas notes and launch settings.
3. Keep your original copy until you verify displays, voice, controls, recordings and hardware preferences. Windows-protected credentials may need to be entered again after changing PCs or accounts.

Uninstalling the Windows preview leaves the profile and saved credentials in place. For removal guidance, see [Before installing](../BEFORE-INSTALL.txt). Remember that older versions may still use the same files. Revoke external keys through the provider if needed.

## Installed recovery snapshots

On upgrade Vector keeps a private copy of the installed Data folder under `%LOCALAPPDATA%\Vector Live\Recovery`, excluding the running marker and installer cache. This can include protected telemetry credentials, notes, logs, recordings and local artwork. Rollback retains the newer profile separately. Deleting an item in the active profile does not delete older snapshots. Backups remain after uninstall. Secure the account folder and include snapshots in any eventual data removal. See [recovery instructions](../TROUBLESHOOTING.md#recover-an-installed-profile).

## Before sharing a report

Use **System → Download diagnostic report** and inspect the file locally. A short description and replay steps are often sufficient. Keep raw telemetry, logs, screenshots containing personal details, private URLs, conversations, recordings and credentials out of public reports. See [Reporting a problem](../CONTRIBUTING.md).
