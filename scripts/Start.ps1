$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'Initialize.ps1')
$dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
$docker = if ($dockerCommand) { $dockerCommand.Source } else { 'D:\DevOpsTools\Docker\resources\bin\docker.exe' }
if (!(Test-Path -LiteralPath $docker)) { throw 'Docker CLI not found. Start Docker Desktop and reopen PowerShell.' }
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & $docker compose up --build --detach --wait --wait-timeout 180
    if ($LASTEXITCODE -ne 0) { throw 'Startup failed. Run docker compose logs to inspect the services.' }
    & $docker compose ps
    Write-Output 'Open http://localhost:8000 (or your API_PORT from .env).'
} finally { Pop-Location }
