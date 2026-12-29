# Called only for interrupted or unhealthy releases after restoring the previous pointer.
param([Parameter(Mandatory)][string]$StateDir, [string]$TaskName='SPARC Notebook')
$ErrorActionPreference = 'Stop'
$state = Get-Content -Raw -LiteralPath (Join-Path $StateDir 'status.json') | ConvertFrom-Json
if (Test-Path -LiteralPath (Join-Path $StateDir 'maintenance')) { throw 'Operator maintenance' }
$task = Get-ScheduledTask -TaskName $TaskName
if ($state.state -eq 'stopped' -and -not (Get-Process -Id $state.supervisor_pid -ErrorAction SilentlyContinue)) {
    # The failed launcher may have exited before the new supervisor wrote its status.
    if ($task.State -eq 'Running') { throw 'Launcher start still in progress' }
    $marker = Join-Path $StateDir 'shutdown'
    if (Test-Path -LiteralPath $marker) { Remove-Item -LiteralPath $marker }
    Start-ScheduledTask -TaskName $TaskName
} else {
    & (Join-Path $PSScriptRoot 'restart.ps1') -StateDir $StateDir -TaskName $TaskName
}
