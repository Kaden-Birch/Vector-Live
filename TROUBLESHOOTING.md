# Vector Live 3.15 troubleshooting

## First run

Extract the installer ZIP and run VectorLiveSetup-3.15.0-x64.exe. Select **Vector Live 3.15** in Start. The browser is your Control Center. The separate native window is the dashboard. Use the tray icon to reopen the browser. Opening the launcher twice brings up the existing instance.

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

## Recovery and reports

Use System → Download diagnostic report. Review the JSON before sharing it. Include your Windows version, steps to reproduce and whether the issue occurs in replay. Leave out the private URL, raw telemetry, credentials and saved conversations.

For a complete rollback, close both versions. Back up the current profile before restoring your pre-upgrade folder. Start the older version and review Windows sign-in and hardware preferences again. Configuration export alone does not restore recordings, launch settings or credentials.
