# Inspecting and testing Vector Live

[README](../README.md) · [Architecture](../ARCHITECTURE.md) · [Release review](../RELEASE-REVIEW.md)

## Run the offline checks

Use a fresh extracted copy on Windows with 64-bit Python 3.12.10 and Node.js 24.16.0 on PATH. Close Vector first. From PowerShell in the repository root, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r windows/checks.lock
.\.venv\Scripts\python.exe -m pip check
node --version
.\.venv\Scripts\python.exe run_checks.py
```

Dependency installation needs internet access. The regression runner copies [manifest files](../release-files.txt) to a temporary folder and runs the Python and JavaScript test scripts there. A complete run ends with a count of passed checks. If a script fails, record its name and the assertion before rerunning. Remove private paths and data from any report.

Use [offline replay](../README.md#quick-start) to inspect the interface. Check the REPLAY label before trying commands. Simulated checks cannot confirm physical touch focus, USB motor behavior, voice quality or live telemetry coverage.

## Follow a reading through the app

1. [telemetry.py](../telemetry.py) connects to the game and decodes snapshots. [journey.py](../journey.py) tracks session context.
2. [services.py](../services.py) owns the workers. [dashboard_state.py](../dashboard_state.py) assembles display state.
3. [bridge.py](../bridge.py) serves the local controls. [link38.py](../link38.py) provides the separate browser deck. [panel.html](../panel.html) draws the cockpit.
4. [replay.py](../replay.py) supplies simulated frames for development. [storage.py](../storage.py) defines settings and flight-log migrations.

## Build boundaries

[VERSION.txt](../VERSION.txt) supplies the application version. Follow [Windows build instructions](../windows/BUILD.md) for the private bundle, including version generation before compilation. The Windows build downloads hash-pinned inputs or uses a verified offline cache. Source checks alone do not validate the installed runtime.

The source archive, portable profile and staged Windows package contain different files. Keep private profiles, local ship models, manufacturer artwork, recordings, tokens and build output out of the repository. Only the project owner authorizes official releases. A branch update does not deliver an application update.
