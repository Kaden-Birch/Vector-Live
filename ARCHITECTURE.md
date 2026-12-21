# Vector Live 3.15.0

The Windows launcher starts a private Python and Qt runtime. The portable source version uses Start.cmd. One process owns the services.
The local Control Center and optional browser deck share that process.

## Data flow

- telemetry.py owns the gRPC connection, availability checks, reconnection and decoded snapshots. journey.py tracks session context. actions.py holds shared action definitions.
- services.py starts the workers, collects service status and tears them down in reverse order. The host owns one instance of each worker.
- orion.py samples flight state and drives optional haptics. flight_data.py gives the Atlas worker access to braking estimates, touchdown records, preferences and warnings without exposing motor operations in its interface.
- dashboard_state.py assembles display data for bridge.py and link38.py. The local HTTP bridge handles the Control Center. The browser deck has a separate, restricted request handler.
- Flight Director reads guide_feed.py. It provides advisory cues only. Manual commands and confirmed Atlas actions still require game permission.

## Diagnostics

Open System on the host to see worker status and recent events. A running worker does not establish that a USB device, microphone or cloud account is working. Replay reports a connection to its simulator.

runtime_events.py accepts fixed component and state labels. The last 24 notices are available through the local authenticated health endpoint. Repeated identical states within five seconds are suppressed. A worker handles subscriptions and writing Logs/vector.log, keeping three older files of up to 512 KiB each. A full queue drops notifications and increments a counter. Flight frames and commands do not pass through that queue. No conversation content, arbitrary exception text or game credentials belong in notices.

## Storage and upgrades

storage.py centralizes JSON settings writes. Each save flushes a temporary file before replacing its destination. Installed builds separate app assets from storage.DATA under the Windows account. Portable builds retain their existing paths. Keep a folder backup when upgrading. The configuration export does not contain credentials or recordings.

Opening a recorder database runs ordered migrations in one transaction. Version 1 adopts the original flights and samples tables. Version 2 adds an index on ship name and start time. Unexpected future versions are refused. Recovery from a failed migration should start with a copy of the original database and its companion files, with Vector closed.

## Verification

With the application dependencies and Node.js installed, close Vector and run
`.venv\Scripts\python.exe run_checks.py` from the program directory.
This runs the shipped Python and JavaScript scripts in a temporary copy of the release manifest files. Hardware and live-game tests are separate. On Windows verify the tray launcher, physical touch focus, motor tests, push-to-talk, live telemetry reconnect and browser deck on the intended network before relying on those integrations.

## Desktop integration

integration314.py enumerates Windows processes by executable name and monitors the host's processor time and working set. Game transitions use consecutive samples. Display mapping uses a local digest when a monitor provides a unique serial. Windows startup is opt-in via the current user's Run key. The installed launcher accepts fixed tray and game modes. Portable builds retain the normal Start.cmd entry point.

The local support endpoint requires the Control Center token. It constructs its report from service counters and fixed event labels. No raw frame, HTTP headers, preference files, microphone names or dialogue are exported. Microphone, touch and USB behavior need separate physical verification on Windows.
