param([Parameter(Mandatory)][ValidateSet('health','backup')][string]$Mode)
$ErrorActionPreference = 'Stop'
$config = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'config.json') | ConvertFrom-Json
. (Join-Path (Split-Path $PSScriptRoot -Parent) 'settings.ps1')
& $config.python -I -B (Join-Path $PSScriptRoot 'windows_deploy.py') probe $Mode
exit $LASTEXITCODE
