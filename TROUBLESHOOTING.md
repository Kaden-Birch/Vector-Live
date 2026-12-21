# Vector Live 3.16 troubleshooting

## First run

**GitHub source ZIP** — Extract the whole archive into a writable folder. Install 64-bit Python 3.12 or 3.13 and run `Start.cmd`. Keep the console open. If the first run stops, check the Python version, network access for dependency downloads and the first error in the console. The source ZIP contains no Windows installer.

**Private Windows preview** — If you already have the private installer ZIP, extract it and run VectorLiveSetup-3.15.0-x64.exe. Select **Vector Live 3.15** in Start. The browser is your Control Center. The separate native window is the dashboard. Use the tray icon to reopen the browser. Opening the launcher twice brings up the existing instance.

A new live profile opens **Launch → Setup guide**. With existing settings, open the same guide manually. Each Apply or Save takes effect immediately. Back and Exit do not roll back changes. Hardware is optional. For a dry run, choose **Launch → Displays → Switch to offline replay**. Return to the live game from that same page.

## Connection and display

| Symptom | What to check |
|---|---|
| Game detected but telemetry waiting | Enable the telemetry service in the game. Under Launch → Game connection save the same telemetry passphrase. Never enter an RSI password. A running game process alone does not prove the stream is active. |
| Missing values in a ground vehicle | Inspect Telemetry → Active signals. Use the manual seated vehicle selection if identification is missing. Selecting a mode cannot supply speed or instruments absent from the stream. |
| Dashboard opens on the wrong screen | Stop displays, select Identify displays, then launch the correct screen again. A cable or dock change can alter Windows display names. |
| Dashboard takes focus | Use the native window. Tap a page arrow, then inspect Hardware → Devices for touch counts, filtered copies and focus. A browser tab uses normal browser focus. |
| Setup opens after an interruption | Review the recovery notice and exit from the tray once before restarting. A stale session marker can pause automatic hardware, displays, LAN and open mic. |
| Gray or missing ship graphic | Check graphics acceleration, the current vehicle identifier and optional local GLB file. The manufacturer theme still works without a local logo. |

## Hardware

- **No vibration** — select the installed grips, apply the selection and try one motor pulse. Check for another application holding the USB device. If a pulse works but firing does not, inspect the gunfire signal. Both throttle halves can vibrate together.
- **No microphone level** — select the correct Windows input and channel, save, then test for 15 seconds. Try the other channel of a stereo interface. Check Windows desktop microphone permissions. Saving an input turns open mic off.
- **No speech** — check Atlas speech, conversation style, volume and output selection. Try the Windows voice before testing the optional neural voice.
- **Tablet cannot connect** — use the address shown under Launch → LAN display. 127.0.0.1 only works on the PC. Check the PC address, port and private network firewall. No pairing is required. Stop sharing when finished.

## System → Updates

- **No trusted release configured** — The local preview has no approved signing keys. This is expected. Do not import keys from a downloaded release. Portable copies require a manual upgrade. In replay or recovery, restart in normal live mode.
- **Check failed** — Confirm network access to GitHub, the selected channel and Windows date and time. Retry later. The app remains usable offline. A failed check does not mean you have the latest release.
- **Download or verification failed** — Check free space, discard the selected download and retry. Never run an installer that failed verification. Interrupted transfers restart from the beginning.
- **Installation paused** — Exit Star Citizen and wait for Windows detection. If setup stops, reopen your existing copy and check again. Installation never resumes automatically. Do not rely on the configuration export as a full backup.

## Recover an installed profile

Close Star Citizen and other copies of Vector. Before upgrading, privately back up the entire `%LOCALAPPDATA%\Vector Live` folder. Keep the previous version installed. Versions use separate program folders and share one active Data folder.

- **Setup interrupted before first launch** — First launch performs migration. If setup never completed, keep the previous installation and verify the new version folder before retrying. The installer refuses to overwrite a populated directory. A leftover install.pending marker blocks incomplete builds.
- **First upgrade launch interrupted** — Start the new version again. A pending upgrade triggers profile recovery before services open. Wait for the result and open the previous version from Start. If the recovery itself is interrupted, launch the newer recovery-capable version again to finish it.
- **Restore after a successful launch** — Open **System → Updates → Backup and recovery** and confirm **Exit and restore**. If the dashboard will not open, exit Vector completely and choose **Recover profile** from the new version’s Start menu folder. Recovery uses the most recent upgrade snapshot. Keep the old executable installed. Close the game before confirming.
- **After restore** — Open the previous version manually. Review sign-in, display, microphone, LAN and haptic choices. A recovery marker pauses automatic services for one session. Exit normally and reopen to resume saved preferences.
- **Where did my newer data go?** The replaced profile stays under `%LOCALAPPDATA%\Vector Live\Recovery\<id>\retained`. Keep recordings with their SQLite sidecars. Do not merge databases or replace the active Data folder while Vector is open. Latest update counters and current telemetry credentials carry forward. The shared Atlas key stays outside Data.
- **Recovery stops** — Close applications holding profile files, check free space and preserve the whole account folder. Do not delete state.json, move folders mid-recovery or launch a legacy version against a partially restored profile. Missing previous installations, invalid snapshots and linked folders can prevent recovery.

For portable copies keep the original folder intact. Installed rollback never modifies the portable source folder. A configuration export alone is insufficient for rollback.

## Recovery and reports

Use System → Download diagnostic report. Review the JSON before sharing it. Include your Windows version, steps to reproduce and whether the issue occurs in replay. Leave out the private URL, raw telemetry, credentials and saved conversations.

Keep recovery copies and exports private. The automatic snapshot is local to this Windows account and cannot protect against disk loss.
