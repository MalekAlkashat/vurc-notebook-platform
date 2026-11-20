# Windows startup and recovery validation — 2026-11-20

The SPARC Windows server now runs the notebook through the **SPARC Notebook** scheduled task and a local Python supervisor. The task runs as its existing owner with limited privileges and S4U logon, without storing a Windows password. Boot delay is 15 seconds; failed task actions retry every minute, and a repeating five-minute trigger recovers exited supervisors. Overlapping task actions are ignored. Battery transitions, an absent network, and an execution time limit do not stop the task.

## Executed checks

- `workflow/scripts/install_windows_startup.ps1 -WhatIf` inspected registration without changing Windows. Actual registration required Windows administrator elevation and succeeded. The task subsequently ran under its configured noninteractive account; exported XML confirmed boot trigger, S4U, limited privileges, unlimited run time and repeating recovery trigger.
- The manually launched live server was handed to the task. Logical SHA-256 fingerprints of the entire SQLite dump matched across restart. No student records were created by validation. There were no active render jobs at handoff.
- Maintenance-marker pause and resume were exercised on the installed task. The supervisor stopped its owned notebook tree, retained its lock, and resumed with the same local data directory after the marker was removed. Logical database contents remained identical.
- Local and public sign-in pages returned HTTP 200. Both public-domain account roles authenticated correctly; administrator state was true for the admin account and false for the team account. Renderer runtime readiness was true.
- The existing Cloudflared service was running with automatic startup and service-failure restart after 20 seconds. Its metrics reported four active tunnel connections. Its shared service and unrelated routes were not restarted or changed.
- A backup prepared by the noninteractive task account completed in the configured AUK OneDrive folder. Its status reported **Backup prepared locally for OneDrive**, with no error. Read-only OneDrive directory attributes exposed a retention failure; the confined cleanup handler was corrected and pruning was exercised successfully against the installation's verified expired snapshots.
- `sh scripts/check.sh`, using the repository Python environment and Node, passed 44 renderer tests and 44 workflow tests, JavaScript syntax, whitespace, documentation links and tracked-private-data boundaries. Ten new recovery regressions cover process exit, hung HTTP, supervisor death and child cleanup, duplicate locks, missing data, occupied ports, maintenance, backup retry timing, hourly success cadence and read-only snapshot cleanup. Process tests use fictional temporary HTTP children and disposable bytes.

## Limits and follow-up

No actual reboot, sign-out, adapter disconnection or power interruption was performed. Boot-trigger configuration and noninteractive execution were verified separately from simulated process failures. No actual Internet-outage recovery was observed; interrupting the shared tunnel would also affect another service. Existing OneDrive startup remains at user sign-in, and cloud synchronization was not independently verified. No UI or PDF content changed, so PDF compilation and browser editing flows were not repeated for this work.

This change does not configure machine sleep/power policy, replace upstream connectivity, provide a second server, or certify broader operational hardening. The service remains dependent on its configured local code, Python environment, compiler/cache, credentials and data paths. Pause through the maintenance marker before updating those files; preserve the data and installation identity.

See the [operations runbook](../../workflow/OPERATIONS.md) for recovery and maintenance. Windows S4U's restrictions are documented in [Microsoft's task logon reference](https://learn.microsoft.com/en-us/windows/win32/api/taskschd/ne-taskschd-task_logon_type); tunnel connection retries are described by [Cloudflare troubleshooting](https://developers.cloudflare.com/tunnel/troubleshooting/).
