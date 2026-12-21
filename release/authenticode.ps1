# Requires a Windows SDK SignTool and an owner-approved certificate in CurrentUser\My.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$File,
    [Parameter(Mandatory)][string]$SignTool,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$Fingerprint,
    [string]$TimestampUrl
)
$ErrorActionPreference = 'Stop'
$approved = (Get-Content -Raw -LiteralPath "$PSScriptRoot/trust.json" | ConvertFrom-Json).publisher_sha256
if ($Fingerprint -notin $approved) { throw 'Unapproved publisher certificate' }
$path = (Get-Item -LiteralPath $File).FullName
$tool = (Get-Item -LiteralPath $SignTool).FullName
if ($TimestampUrl) {
    if ($TimestampUrl -notmatch '^https://') { throw 'HTTPS timestamp URL required' }
    $cert = @(Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Where-Object {
        $_.HasPrivateKey -and $_.GetCertHashString('SHA256') -eq $Fingerprint
    })
    if ($cert.Count -ne 1) { throw 'Expected one approved signing identity' }
    & $tool sign /s My /sha1 $cert[0].Thumbprint /fd SHA256 /tr $TimestampUrl /td SHA256 $path
    if ($LASTEXITCODE -ne 0) { throw 'Signing failed' }
}
& $tool verify /pa /all /tw $path
if ($LASTEXITCODE -ne 0) { throw 'Windows signature verification failed' }
$sig = Get-AuthenticodeSignature -LiteralPath $path
if ($sig.Status -ne 'Valid' -or !$sig.TimeStamperCertificate -or
    $sig.SignerCertificate.GetCertHashString('SHA256') -ne $Fingerprint) {
    throw 'Missing timestamp or untrusted publisher'
}
