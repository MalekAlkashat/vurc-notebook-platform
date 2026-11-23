[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$Launcher,
    [string]$TaskName = 'SPARC Notebook',
    [string]$User = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
)
$ErrorActionPreference = 'Stop'
$Launcher = (Resolve-Path -LiteralPath $Launcher).Path
if ($Launcher.Contains('"')) { throw 'Launcher path cannot contain a quote.' }
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" `
    -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$Launcher`"" `
    -WorkingDirectory (Split-Path -Parent $Launcher)
$boot = New-ScheduledTaskTrigger -AtStartup
$boot.Delay = 'PT15S'
# Also recovers a supervisor that exits successfully or exhausts task restart attempts.
$periodic = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$principal = New-ScheduledTaskPrincipal -UserId $User -LogonType S4U -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)
$definition = New-ScheduledTask -Action $action -Trigger @($boot, $periodic) -Principal $principal `
    -Settings $settings -Description 'Local notebook supervisor. Runs before sign-in, without stored account password; no network prerequisite.'
if ($PSCmdlet.ShouldProcess($TaskName, "Register startup task for $User")) {
    Register-ScheduledTask -TaskName $TaskName -InputObject $definition -Force -ErrorAction Stop | Out-Null
    Write-Output "Registered $TaskName. Start with Start-ScheduledTask after stopping any manually launched notebook."
}
