# 3.18 release review

**Private Windows preview. Public distribution remains on hold.** Installed builds check GitHub Releases at startup and every six hours. They download newer unsigned installers and verify the GitHub asset digest. Installation is manual. Disable automatic downloads in System → Updates. No automatic bug submission or remote analytics is included.

## Data flow and retention

- The desktop bridge reads the local telemetry service and serves Control Center on loopback. A per-run token gates settings. Local browser history may contain its private URL. Separate LAN display routes expose no configuration, diagnostic export or key-management endpoint.
- The browser deck defaults to loopback. A selected private IP exposes the deck without pairing or TLS. The user can allow manual actions and shared Atlas. Anyone able to reach that port gets the selected access. Do not use untrusted networks. Confirm permission for telemetry transfers and limits before wider release.
- Enabled Atlas defaults to paid Cedar speech for profiles without a voice choice. Windows and Lessac provide local output. Spoken reminders and advisories may send their text to OpenAI. Requests may include submitted audio, user prompts, recent replies, notes, selected telemetry and local calculations. User-entered text itself can disclose game information. A model download is separate. No claim of provider-side deletion is made.
- Settings, learned values, notes and enabled recordings remain in the profile until edited or deleted. Service logs rotate at 512 KiB plus three archives. Diagnostic export uses selected labels and numeric counters. Keep backups and portable folders private. See BEFORE-INSTALL.txt for removal.
- On detected interruption automatic hardware, listening and sharing are paused on the next installed start. This is a recovery aid, not protection against all failure modes.

## Dependencies and assets

See DEPENDENCIES.md for inventory and windows/runtime.lock in the source package for SHA-256 pins. The installed runtime includes extracted package notices. No automated vulnerability scan, signing certificate, independent security audit or legal clearance is claimed.

- Read CIG-LICENSE.txt before integration. The protocol descriptors in telemetry.pb represent the supplied schema. Vector adds its own decoder, presentation, operating-system integrations and action gating. Verify SDK revision, notices, local storage and network permissions against the release in use. Confirm the project's distribution and provider-cost model.
- Manufacturer logos are excluded from newly built archives. The app can display recognized copies already present locally. Do not commit prior folders or personal ship models. Logo-sources.txt records attribution only.
- Review Qt and Chromium notices, replacement and source obligations, Python and Microsoft runtime terms, the Piper GPL-3.0-or-later integration and voice model licensing before public distribution. Review the Vosk model, Three.js renderer and Orion attribution separately. No project-wide license has been chosen here.
- Before public release supply a maintained support and privacy contact, document unsigned installer warnings, resolve dependency obligations, check official integration permissions and complete physical tests below.

## Windows acceptance checklist

1. On a clean Windows x64 account without Python, install, launch, skip optional hardware and complete setup. Relaunch and check the guide stays dismissed.
2. Back up a separate 3.16 or earlier 3.17 profile. Install beside it. Confirm the telemetry secret, display list, USB preferences, recordings and notes remain usable. Verify a previously enabled Windows sign-in command targets the new installation only.
3. Start and close Star Citizen, interrupt telemetry briefly, disconnect the second display and reconnect it. Check window placement, game focus and physical touch routing at 1920 × 720.
4. Check voice and haptic paths on physical devices. Verify live telemetry, manual-only guidance, ship rendering and the tablet on a trusted network.
5. Uninstall and verify the user profile remains. Repeat a clean setup and a portable profile import. Confirm no duplicate sign-in command remains.
