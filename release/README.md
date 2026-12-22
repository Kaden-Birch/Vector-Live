# Vector Live release management

## Unsigned setup for 3.17 and later

Build with windows/build.py as described in windows/BUILD.md. When publishing a build, create a GitHub Release in Kaden-Birch/Vector-Live using a tag such as `v3.17.1` and attach `VectorLiveSetup-3.17.1-x64.exe`. Wait for the upload to finish before publishing. Use a new version for each build. For beta use `v3.17.1-beta.1`, the matching EXE and the prerelease flag. GitHub supplies the asset digest. A code push alone does not publish an installer.

The installed application checks this repository at startup and every six hours. It downloads newer installers, checks size and SHA-256, and leaves installation to the user. No signing service, release manifest or publisher pin is needed in the configured GitHub mode. Control Center → System → Updates opens the download folder.

## Optional signed distribution tools

**Local preparation only.** These commands do not call GitHub, tag commits, publish files, install Vector or enable updates. The production trust list starts empty. The normal build and CI never receive signing keys. Keep this directory out of the installed application.

## Rehearse with a private preview

Use an isolated owner workstation with Python 3.12, PowerShell 7 and the release-only dependencies. Run from the repository root. Use an existing private Windows build and its matching SHA-256 sidecar. The installer version must match VERSION.txt.

```powershell
py -3.12 -m venv ..\release-env
$python = '..\release-env\Scripts\python.exe'
& $python -m pip install -r release/requirements.txt
& $python -B release/test_metadata.py -v
'Local rehearsal only. Do not distribute.' | Set-Content ..\notes.md -Encoding utf8NoBOM
$version = (Get-Content VERSION.txt -Raw).Trim()
$installer = "..\unsigned-preview\VectorLiveSetup-$version-x64.exe"
& $python -B release/manage.py rehearse --channel stable --sequence 1 --installer $installer --notes ..\notes.md --output ..\trial-stable
& $python -B release/manage.py check-test --channel stable ..\trial-stable
& $python -B release/manage.py rehearse --channel beta --beta 1 --sequence 1 --installer $installer --notes ..\notes.md --output ..\trial-beta
& $python -B release/manage.py check-test --channel beta ..\trial-beta
```

Use a new output directory each time. Stop on any error. Rehearsal creates a one-use in-memory key and exports only its public pin in TEST-ONLY.json. The test verifier trusts this local fixture for consistency checks. Anyone can replace a fixture and its key. Never use check-test to authenticate software. No rehearsal output belongs in a release. A beta filename in rehearsal does not change the Windows installation identity.

## Production prerequisites and owner decisions

1. Resolve the open items in RELEASE-REVIEW.md. Select an owner-controlled Windows code-signing certificate, private key provider, Windows SDK SignTool and approved HTTPS RFC 3161 timestamp service. This implementation targets a code-signing identity available through CurrentUser/My. Other providers may require an adapter.
2. Use an isolated signing workstation. Verify the exact source revision, scripts, interpreter, release dependencies and tools independently before giving them access to credentials. Never run owner signing from a pull request or shared hosted runner. Review every input to the build. Run the full tests and populate the verified build cache as described in windows/BUILD.md.
3. Create **separate** stable and beta metadata keys only after owner authorization. The interactive keygen command writes encrypted PKCS#8 outside the checkout and prints a public pin. Use restricted storage, a strong unique passphrase, and a separately protected recovery copy. Never put credentials or passwords in arguments, logs or GitHub.
4. Independently verify each Ed25519 public key and its ID. Add only the printed ID-to-public-key mapping to the correct channel in trust.json. Add the lowercase SHA-256 fingerprint of the approved Windows leaf certificate to publisher_sha256. Record the review separately. A delivered manifest cannot change trusted keys.
5. Confirm the version, channel, installer identity, release notes, strictly increasing per-channel sequence and intended tag against the release ledger. Stable uses vX.Y.Z and beta uses vX.Y.Z-beta.N, starting at 1. Verify the beta-specific installation folder, shortcuts, registry identities and recovery path before public use.

Example key provisioning command for a future authorized session on a secured volume

```powershell
& $python -B release/manage.py keygen X:\VectorKeys\stable.pem
```

The production sign command asks for the metadata passphrase and explicit tag confirmation. The build consumes the verified offline cache. Authenticode signing contacts the chosen timestamp service and Windows may contact certificate services. Never run this step during a local-only rehearsal.

```powershell
& $python -B release/manage.py sign --channel stable --sequence $sequence --notes $notes --output $candidate --cache $cache --key $keyFile --publisher $fingerprint --signtool $sdkTool --timestamp-url $tsa
& $python -B release/manage.py verify --channel stable --floor $previousSequence --publisher $fingerprint --signtool $sdkTool $candidate
```

For beta, specify --channel beta in both commands and add --beta N to sign. Verify independently with the previous accepted sequence before authorizing a release. Variables above represent owner-approved paths and values. The owner tool signs and verifies the launcher before packaging, then signs and verifies the compiled installer before hashing. The detached metadata signature covers the final bytes via their digest. The NSIS uninstaller has no dedicated signing step. Confirm uninstaller handling before distribution.

## Metadata contract for the future client

- The complete asset set is the named installer, manifest.json and manifest.sig. The signature is 64 raw Ed25519 bytes over the exact manifest bytes, without a trailing newline. The JSON uses sorted keys, compact separators, ASCII escapes and no floating-point values. Notes are plain text limited to 16 KiB of UTF-8.
- Schema 1 binds Kaden-Birch/Vector-Live, windows-x64, purpose, channel, numeric version, beta number, tag, sequence, issue and expiry times, notes, artifact name, size, SHA-256 digest and key ID. The ID is SHA-256 of the raw 32-byte public key in lowercase hex. Times are UTC Unix seconds. The proposed validity window is 90 days with five minutes of future clock tolerance. Plan renewals before expiration.
- The client must carry an independently pinned channel key set. Reject rehearsal purpose, unknown keys, different channels, expired data, unsupported schema, altered bytes and unapproved publishers. Fetch assets only from the approved repository and signed tag. Verify before execution and render notes as text. The offline verifier accepts an explicit prior sequence floor. It does not persist client state.
- The local client persists per-channel sequence and digest, checks the installed numeric version and revalidates before launching. Installed builds support local snapshot recovery. The user opens the prior installed binary after restore. A user-approved recovery is separate from accepting an old network release. Preserve offline operation when checks fail.
- Rotate keys by distributing the new public pin through a release trusted by the previous client, checking adoption, switching signing keys, then retiring old pins. For suspected compromise, suspend releases, revoke compromised credentials and establish a trusted recovery path outside the compromised channel. Never trust a replacement key solely because it accompanies a download.

## Publication checklist for a later owner-approved session

Record commit, channel, version, sequence, tag, key ID, publisher fingerprint, installer digest, test results and approval. Protect version tags and verify immutable release settings before publication. Review a draft and its three assets, mark beta as a prerelease, and verify stable selection explicitly. Require separate approval before creating a tag or uploading any file. Verify the downloaded release independently afterward. Existing 3.15 installations require a manually verified bootstrap installer. The local updater remains inactive while production trust pins are empty.
