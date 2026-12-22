# Vector Live

**A Windows cockpit companion for Star Citizen.** Put your flight instruments, ship controls and approach estimates on a second screen or tablet. Step out of the pilot seat and the same display can show your suit, surroundings and tracked contract.

[Quick start](#quick-start) · [Connect the game](#connect-the-game) · [Privacy and backups](docs/PRIVACY.md) · [Troubleshooting](TROUBLESHOOTING.md)

![Atmospheric flight in replay. Three panels show the flight computer, radar altitude and vertical speed, and manual ship controls.](docs/screenshots/flight.png)

*Atmospheric flight on a 1920 × 720 display. Both screenshots on this page use simulated data from Vector Live's offline replay.*

> **3.17.7 source preview** · Development build. The Windows installer remains an unsigned private preview. This repository provides source code. Control Center includes a local updater preview. Installed copies automatically download newer Windows installers from GitHub Releases. Run setup yourself when ready.

## Quick start

You can try the cockpit without running Star Citizen, connecting flight hardware or providing an OpenAI key.

1. On **64-bit Windows**, install **64-bit Python 3.12 or 3.13**. Read [Before installing](BEFORE-INSTALL.txt) and the [included SDK terms](CIG-LICENSE.txt).
2. On GitHub, choose **Code → Download ZIP**. Extract the entire archive to a writable folder. If you already use Vector, [back up your profile](docs/PRIVACY.md#back-up-before-changing-versions) and use a separate folder.
3. Open **`Start.cmd`** in the extracted folder. Keep the console open. The first run creates a local Python environment and downloads dependencies, including Qt. Allow time for a large download.
4. In the browser's **Control Center**, open **Launch → Displays**. Under **Data source**, select **Switch to offline replay** and confirm the restart.
5. In the new Control Center, choose your display and select **Launch dashboard**. Look for **REPLAY** in the header. Use the arrows below each panel to change pages independently.

To go back, select **Switch to live game** under **Data source**. Use **System → Exit Vector Live** to stop Vector. Closing the browser leaves the host running.

## Connect the game

1. Enable the telemetry service in a Star Citizen build that supports it. Set a telemetry passphrase in the game.
2. In live mode, open **Launch → Game connection**. Enter the same **telemetry passphrase**. Never enter your RSI account password. Leave game commands disabled for a read-only setup.
3. Select **Save and reconnect**. Open **Telemetry → Active signals** to check what the game is sending. Detecting the game process alone does not confirm a connection.
4. Under **Launch → Displays**, identify the screen you want and launch the dashboard. Use **Dashboard → Studio** to customize layouts.

**You fly the ship.** Quick controls require permission in the game and in Vector. Each supported action requires a tap or an explicit Atlas confirmation. Flight Director gives guidance only. Its track can drift, and it cannot detect terrain ahead.

## What you can put on screen

| During play | What Vector shows |
| --- | --- |
| Flight and combat | Three configurable panels, shield faces, fuel, systems, weapons and status alerts. Use automatic layouts or pick pages manually. |
| Approach and landing | Radar height above ground, vertical speed, drift and estimated stopping or touchdown conditions when enough data is available. |
| Navigation | Flight Director route planning and advisory cues. Enter the route distance and capture your heading while nearly stationary. |
| Ground and grav-lev | Vehicle views with a manual override when the seat or vehicle is misidentified. |
| On foot | Health, life support, environment, location, wallet and mission information from available signals. |
| After a flight | Optional local recording, flight review and landing history. |

![On-foot replay at New Babbage with medical readings, a tracked delivery contract and atmospheric conditions.](docs/screenshots/on-foot.png)

*On foot in New Babbage. The center panel shows a simulated delivery objective and wallet balance.*

Available signals vary by game build, seat and vehicle. A manual layout can change the view, but it cannot supply missing measurements. Estimates can be wrong when telemetry is stale or conditions change.

## Optional equipment and services

- **Tablet or browser** — Use **Open browser deck** on the PC. For another device, read [LAN sharing](docs/PRIVACY.md#lan-sharing) before enabling **Launch → LAN display**. The shared deck has no login or encryption.
- **Winwing Orion 2** — Configure stick and throttle feedback under **Haptics**. Check grip selection and motor limits before testing. A test pulse moves physical hardware.
- **Atlas working memory** — Compare a recent gauge card with fresh readings, refresh a report or resume a checklist on your local display.
- **Atlas activity** — Review the tracked objective, current checklist and session events on the local MFD. Enable optional display or spoken advisories in Control Center → Atlas.
- **Atlas display cards** — Open Answers → New card for manual checklists and local comparisons. Gauge readings and estimates are timestamped snapshots.
- **Atlas local reports** — Ask “Brief me”, “Fuel and shields” or “What is my objective?” See the [Atlas roadmap](docs/ATLAS-ROADMAP.md).
- **Atlas** — Use local status queries, reminders and voice alerts. Push-to-talk is the default. Cloud requests are optional and can incur provider charges. See [Voice and cloud requests](docs/PRIVACY.md#voice-and-cloud-requests).

## Help and development

- [Operating guide](README.txt) · [Troubleshooting](TROUBLESHOOTING.md) · [Reporting a problem](CONTRIBUTING.md)
- [Architecture](ARCHITECTURE.md) · [Local checks and Windows builds](docs/DEVELOPMENT.md) · [Release review](RELEASE-REVIEW.md)
- [Dependency inventory](DEPENDENCIES.md) · [SDK terms](CIG-LICENSE.txt) · [Orion](ORION-LICENSE.txt) · [Three.js](THREE-LICENSE.txt) · [Vosk model](VOSK-MODEL-LICENSE.txt)

Vector Live is an independent, unofficial project. Cloud Imperium Games and RSI do not endorse or support it. No project-wide license has been selected. The included third-party materials retain their own terms.
