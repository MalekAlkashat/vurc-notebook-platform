[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$StateDir,
    [string]$TaskName = 'SPARC Notebook'
)
$ErrorActionPreference = 'Stop'
$StateDir = (Resolve-Path -LiteralPath $StateDir).Path
$requestedAt = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0
$marker = Join-Path $StateDir 'shutdown'
New-Item -ItemType File -Path $marker -Force | Out-Null
$deadline = (Get-Date).AddSeconds(60)
do {
    Start-Sleep -Seconds 1
    $state = Get-Content -LiteralPath (Join-Path $StateDir 'status.json') -Raw | ConvertFrom-Json
    if ($state.state -eq 'stopped' -and $state.updated_at -ge $requestedAt) { break }
    if ((Get-Date) -ge $deadline) { throw 'Supervisor did not confirm shutdown. The shutdown marker remains; inspect its status and logs.' }
} while ($true)
# Stop-Task alone can leave detached descendants. Wait for cooperative shutdown first.
Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$deadline = (Get-Date).AddSeconds(15)
while ((Get-ScheduledTask -TaskName $TaskName).State -eq 'Running') {
    if ((Get-Date) -ge $deadline) { throw 'Task has not stopped. Shutdown marker remains.' }
    Start-Sleep -Seconds 1
}
Remove-Item -LiteralPath $marker
Start-ScheduledTask -TaskName $TaskName -ErrorAction Stop
Write-Output 'Launcher restarted. Check status.json and local/public HTTP before assuming startup succeeded.'
