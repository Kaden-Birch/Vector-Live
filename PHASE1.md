# Vector Live 3.16 preparation

## Baseline and scope

The release being maintained is 3.15.0, imported at 5e71908 with handoff at 7de0eb2. Phase 1 changes are local. No updater, release channel, signing key, installer publication or change to permissions is part of this work. Read RELEASE-REVIEW.md alongside this audit.

## Release identity

VERSION.txt is the authoritative numeric application version. Use three decimal components in the range 0 through 65535. Run the generator and build in the order in windows/BUILD.md. The generated version.h and version.nsh are disposable. Confirm the compiled EXE and installer resources, destination directory, Start menu, registry, diagnostics, tray, cockpit, Control Center and portable banner agree before shipping. Documentation headings record the release they describe and require editorial review.

Preserve 3.15.0's existing VectorLive315 startup entry, VectorLive3150 uninstall entry and 3.15 shortcut labels. Future versions use the full version in those names to avoid patch collisions. The setup315 preference, Desktop313 mutex, Show313 event and recorder schema are compatibility identifiers. Never change them just to match a release number. The bundled Python version is independent of the application version.

The existing installer recognizes exact 3.14.0 tray and game commands only. Before releasing 3.16, add and test migration from 3.15.0, including the case of a customized command. Write and verify the new value before removing the old one. Do not allow uninstall of an older copy to remove the new startup entry. Recheck startup after rollback.

## Ownership and backup requirements

| Location | Owner and handling |
| --- | --- |
| %LOCALAPPDATA%\Programs\Vector Live\<version> | Installer owns the staged app, runtime and launcher. Remove only installed files. Keep a working previous version until the new one has passed its first launch. |
| %LOCALAPPDATA%\Vector Live\Data | Installed user profile, shared across versions. Never replace or recursively remove on install or uninstall. |
| %LOCALAPPDATA%\Vector Live\atlas.dpapi | Account-level Atlas key shared with portable mode. Outside Data. Keep local and separate from configuration exports and support reports. Environment credentials are not backup files. |
| Portable folder containing Start.cmd | Application and user data coexist. Keep a complete private copy. Install a fresh portable copy into an empty folder. Never mirror a clean application tree over this folder. |
| HKCU Run and uninstall entries, current user shortcuts | Record the prior launch mode and exact target. Preserve unrelated entries. |

Close all instances before a migration or backup. Back up the complete Vector Live account folder and any portable folder privately. Test on a copy under the same Windows account. DPAPI credentials may require re-entry if the account or machine changes. Never include user backups in release inputs.

- Configuration export covers profiles, options, motion, microphone, monitors, grips, layouts, haptics and ship-handling JSON files only. Restore normalizes grip settings and disables automatic grip selection. It is not a full rollback mechanism.
- First installed launch can import those nine files, launch.json, atlas-notes.json, telemetry.dpapi, top-level models/*.glb, the Lessac medium ONNX file and its JSON, and flights.sqlite. It stages a new profile and refuses an existing destination. Preserve the source unchanged. Existing installed profiles bypass import.
- Keep recordings with SQLite WAL and SHM companions when present. The importer uses SQLite backup, migration and quick_check. A downgrade must use a compatible schema or restore the matching pre-upgrade snapshot. Preserve newer recordings separately before restoring anything.
- Keep local logos, replay settings and replay-log.sqlite, other voices, Backups and Logs in place. They are outside the portable import list. Do not import desktop.running as user data. Preserve launch, LAN, microphone, display and motor choices while respecting interruption recovery.
- Acceptance requires checking credentials by successful local use without printing them, verifying notes and flight counts, checking devices and displays, and testing failed import, rollback and uninstall using disposable profiles.

## Dependency and asset review

The Windows lock lists CPython 3.12.10 embedded and 31 wheels. All 32 names and versions match DEPENDENCIES.md after normalization. Three.js 0.170.0 and the Vosk small US English 0.15 model bring the inventory to 34 entries. The metadata check validates SHA-256 field format only. windows/inventory.py and windows/stage.py check actual archive bytes when supplied. No archive verification, binary provenance audit or vulnerability scan was performed here.

| Input | Finding and release action |
| --- | --- |
| Windows runtime | Verify the exact input archives and locally built srt wheel. Retain Python, MSVC runtime, pywin32, pygame, HID, audio, ONNX and transitive notices. Check the staged tree after exclusions. |
| Qt and Chromium | Review the shipped PySide6 modules, WebEngine resources, Chromium credits, replacement and source obligations. Test an offline launch on clean Windows. |
| Voice | Piper 1.9.2 is listed as GPL-3.0-or-later. Review integration and model terms separately. Lessac is downloaded on demand with two digest checks. Review Vosk library notices separately from VOSK-MODEL-LICENSE.txt. |
| Renderer and artwork | renderer/package-lock.json pins Three.js and esbuild 0.25.5. Rebuild and compare holo.js before release. Preserve THREE-LICENSE.txt and ORION-LICENSE.txt. Confirm icon and weapons.json provenance. Manufacturer marks and private GLBs are excluded. Local assets can still appear on displays. |
| Telemetry | Retain CIG-LICENSE.txt, schema files and telemetry.pb. Verify descriptor provenance and revision against the approved SDK. Review the free-use, data transfer, privacy and security provisions against actual features. |
| Portable | requirements.txt uses ranges. Start.cmd separately installs Vosk and Qt, and Install-Voice.cmd optionally installs Piper. Portable resolution can differ from runtime.lock. Test both environments separately. |

## Public release remains on hold

1. Verify current SDK permissions for the LAN deck, attached devices, recordings and optional paid providers. The deck has no pairing or TLS. Reachable clients may see wallet data and request local ship models. Optional Atlas sharing adds chat, PC microphone and cost exposure. Review data flows, disclosure, consent, retention and deletion before public distribution.
2. Owner decisions remain open on the project license, support and privacy contacts, signing arrangements and distribution approval. Resolve upstream notices and source obligations with qualified review. Inventory metadata alone does not establish permission.
3. Reproduce the Windows build, inspect the packaged file list and generated removal script, and validate signing and recovery. Test a clean account, upgrade, rollback, uninstall, touch at 1920 x 720, tablet, microphone, haptics and live reconnect. Keep test artifacts private.
4. Run python run_checks.py with dependencies and Node installed and Vector closed. The manifest defines the isolated test copy. windows/package.py filters that list for installed builds. Passing source checks does not test compiled Windows binaries.
