# Windows installation and recovery checks for 3.16.0

These results cover the unsigned Windows x64 preview. For a repeat run use a disposable Windows account, close the game and all copies of Vector, and keep production profiles and keys out of the test.

## Test environment

The local run used silent NSIS setup with separate version folders under a test directory. Windows created real per-user Start menu shortcuts and uninstall registrations. Test launches inherited isolated LOCALAPPDATA and APPDATA directories. The installed Python runtime ran desktop_boot.py with automated first-run responses, suppressed browser opening and a timed Qt exit. Recovery ran through VectorLive.exe with automated dialog responses. The interruption test terminated only the newly launched test process tree.

The 3.15.0 baseline came from 7de0eb2. Its application and launcher were unchanged. The test build used current runtime staging for the cached srt archive and Windows separators for the NSIS input glob and output path. This is a reconstruction, not a previously distributed installer.

## Results

| Procedure | Observed result |
| --- | --- |
| Install 3.16.0 with no profile, select a fresh profile and exit | Desktop event loop ran. The profile became active without a rollback point. |
| Mark installation incomplete and launch | Startup stopped with exit code 42. |
| Uninstall the clean copy | The version folder, menu and uninstall registration disappeared. The profile remained. |
| Install 3.15.0 and seed a profile with a SQLite table, model fixture and Windows-protected test secret | The legacy desktop ran and decrypted its own credential. |
| Install 3.16.0 alongside 3.15.0 and run beyond the trial interval | An upgrade snapshot was created. The model and credential survived. The new version became active. |
| Change the database, model and protected credential, then cancel recovery | The newer model and active version remained in place. |
| Confirm recovery with the game closed | The old model and original SQLite row returned. Recovery retained the newer model separately. The old build decrypted the latest credential and started successfully. |
| Interrupt a subsequent upgrade while the trial is pending and launch the new version again | Automatic restoration completed. The interrupted model was retained separately. The old version reopened the restored profile. |
| Repeat setup into the occupied 3.16.0 directory | Setup returned 2 and the launcher hash stayed unchanged. |
| Uninstall only 3.16.0 | The 3.15.0 registration, shortcut, installation and restored profile remained. |

The isolated suite passed all 28 regression scripts, including 14 recovery and 15 updater cases. Ten release metadata tests passed separately. Offline and invalid update paths used test fixtures. No production update was requested.

## Remaining release checks

Use an approved signed candidate for interactive default-path setup, actual Windows sign-out and sign-in, and end-to-end update delivery. Test hardware, touch, microphone, voice, game telemetry and reconnection separately. Terminating the desktop during migration does not simulate a power failure or disk loss. Keep independent backups.
