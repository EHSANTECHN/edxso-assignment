$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$secretRoot = Join-Path $projectRoot '.secrets'
New-Item -ItemType Directory -Path $secretRoot -Force | Out-Null
foreach ($name in @('db_admin_password.txt', 'db_app_password.txt', 'db_worker_password.txt', 'grafana_password.txt', 'synthetic_password.txt')) {
    $secretPath = Join-Path $secretRoot $name
    if (!(Test-Path -LiteralPath $secretPath)) {
        $bytes = New-Object byte[] 32
        $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
        $secret = [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
        [IO.File]::WriteAllText($secretPath, $secret, (New-Object Text.UTF8Encoding $false))
    }
}
if (!(Test-Path -LiteralPath (Join-Path $projectRoot '.env'))) {
    Copy-Item -LiteralPath (Join-Path $projectRoot '.env.example') -Destination (Join-Path $projectRoot '.env')
}
Write-Output 'Local configuration initialized. Existing passwords were preserved. Secret values were not displayed.'
