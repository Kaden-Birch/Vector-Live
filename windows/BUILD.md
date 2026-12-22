# Windows x64 preview builds

Before compiling setup, the offline build runs test_atlas_integration.py with the staged embedded interpreter. It checks clean profile initialization, simulated upgrade and rollback, simulated AI answers, interruption recovery and checklist continuity with a temporary profile and simulated startup entries. No hardware, registry edits or cloud endpoint is required. Test Windows setup and uninstall separately on an idle machine.

Use a clean Windows x64 machine with Python 3.12.10, Node.js 24.16.0,
PowerShell and Windows tar.exe. Close Vector. Run these commands individually
from the repository root in PowerShell and stop on the first error.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r windows/checks.lock
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe run_checks.py
.\.venv\Scripts\python.exe -B windows/build.py --cache ..\build-cache --output ..\unsigned-preview
```

Use a fresh output folder. The build leaves a private, unsigned installer and
a SHA-256 sidecar there. It never installs Vector, signs, tags or publishes.
The checksum detects changes to the file. It cannot establish who built it.

For a disconnected build, populate the cache first with
`python windows/fetch.py ..\build-cache`. Add `--offline` to the build command.
For offline test setup add `--no-index --find-links ..\build-cache` to pip install.
An invalid cached input stops the build. Investigate it before replacing that
file from the verified source. Never update a lock just to pass a failed check.

## What runs

- The [workflow](../.github/workflows/windows.yml) runs regression checks on
  branch pushes, pull requests and manual dispatch. Successful pushes to main
  and manual runs also build an installer on a fresh Windows runner. Tag pushes
  do not trigger this workflow. It has read-only repository access, no signing
  credentials and no artifact upload. The runner discards the installer.
- The local build reads only release-files.txt entries into a temporary source
  tree. It generates resource headers from VERSION.txt, compiles the launcher,
  regenerates and compares DEPENDENCIES.md, stages the runtime and writes a
  removal list. It checks embedded imports before compiling the NSIS installer.
- windows/runtime.lock pins embedded Python, 31 wheels and the srt source
  archive. Only srt.py, its metadata and license are copied. No source setup
  script runs. windows/checks.lock is the hashed test subset for CPython 3.12 x64.
- windows/fetch.py pins Zig 0.13.0, NSIS 3.11 and Debian nsis-common 3.11-1.
  The latter supplies the amd64 Unicode stub and matching System and nsDialogs
  plugins missing from the Windows ZIP. Review those tools and licensing with
  the runtime notices before approving distribution.
- Both executable versions must match VERSION.txt. The installed launcher
  waits for the Python worker. Exit code 33 switches live and replay modes.
  A second launch signals the current worker to open Control Center.

## Side-by-side upgrade testing

Add `--beta 1` to the local build command for a numbered beta in a new output directory. BUILD_ID.txt is generated in the temporary tree and packaged. The numeric PE file version stays equal to VERSION.txt. The installer filename, app folder, shortcuts, sign-in entry and uninstall identity distinguish betas from stable builds. Never install a test fixture over an existing installation.

Test upgrades with the previous version still installed. Check the two startup modes and disabled startup, custom entries, interrupted startup and both restore entry points. See TROUBLESHOOTING.md. Exercise real installations only on a disposable test account.

## Owner signing

The normal build command and Actions jobs always produce unsigned previews.
Only the separate release/manage.py tool in the source checkout can opt into
the signing callback. It signs the launcher before staging and the installer
after compilation. Follow release/README.md in the checkout for the local
rehearsal, production prerequisites and release gates.

## Acceptance still required

Inspect the hosted run after the owner approves pushing the workflow. Do not
require a branch check until GitHub has reported that check successfully.
Use a disposable Windows account for install, upgrade, rollback and uninstall
tests. Follow [RELEASE-REVIEW.md](../RELEASE-REVIEW.md) for profile, hardware,
permissions, signing and distribution checks.
