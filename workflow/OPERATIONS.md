# Team records, backups, and recovery

The local data directory is authoritative. Keep it outside the Git checkout and outside OneDrive. Updating or replacing code must reuse this exact directory. The OneDrive folder holds completed backup snapshots; students write through the web application, not by editing backup files.

## Pitboard cutover

Follow the [staging and cutover guide](PITBOARD.md) before combining a Pitboard export with existing data. The same notebook launcher runs Pitboard. Install Node.js 24 and set `NOTEBOOK_NODE` in the private launcher if Node is absent from the service PATH. For [approved browsers](PITBOARD.md#password-free-student-access), enable NOTEBOOK_DEVICE_ACCESS=1 and use /admin to manage device links. An HTTP landing page alone does not verify that Node can load the board. Sign in and check `/api/board` after a release.

## Initialize and start

Install the pinned Python dependencies and Tectonic as described in the workflow README. For a new installation, explicitly initialize an empty directory:

```powershell
$env:PYTHONPATH = 'workflow;notebook-renderer-poc'
.\.venv\Scripts\python.exe -m notebook_workflow --initialize --mode team --team-id SPARC --team-name SPARC --data-dir C:\NotebookData
```

Initialization persists `installation.json`. Team ID, name, and mode cannot silently change afterward. Team initialization rejects existing records without an identity; it never relabels old test records. A missing identity or database requires recovery, not an automatic empty replacement. The developer default is a separate test installation. Do not point test tooling at live records.

Configure the server environment (or a private launcher outside Git):

```powershell
$env:NOTEBOOK_MODE = 'team'
$env:NOTEBOOK_TEAM_ID = 'SPARC'
$env:NOTEBOOK_TEAM_NAME = 'SPARC'
$env:NOTEBOOK_BACKUP_DIR = Join-Path $env:OneDriveCommercial 'SPARC Notebook Backups'
# Supply the existing private admin/team credentials and NOTEBOOK_TECTONIC here.
$env:NOTEBOOK_PUBLIC_ORIGIN = 'https://notebook.example.org'
.\.venv\Scripts\python.exe -m notebook_workflow --data-dir C:\NotebookData --port 6767
```

Require the configured data directory to exist in the launcher. Replace the example origin with the team's HTTPS URL. Point Cloudflare at `http://127.0.0.1:6767` and forward the matching public hostname as Host. Have the proxy set `X-Forwarded-Proto` from the visitor connection. Public HTTP page requests redirect to the configured HTTPS origin and HTTP writes are rejected. After a domain change, restart the launcher and issue new browser approval links from the new HTTPS hostname. Keep credentials separate from the data and backups.

## Windows startup and failure recovery

The SPARC installation uses a **SPARC Notebook** scheduled task. It starts 15 seconds after boot, before sign-in, and runs the private launcher under the existing notebook owner's account with limited privileges. S4U stores no Windows password; it cannot access authenticated network shares or encrypted files. Live records, dependencies, renderer caches, credentials, and the OneDrive backup destination must be readable local paths. Set the backup destination to its absolute path, without depending on the noninteractive session's OneDrive environment variables. OneDrive itself retains its existing user sign-in startup task; cloud uploads may wait for sign-in and connectivity.

After setting the usual private environment variables, the launcher should invoke the supervisor and propagate its exit status:

```powershell
& $python -u -m notebook_workflow.supervisor --port 6767 --data-dir $dataDir --state-dir $stateDir
exit $LASTEXITCODE
```

Keep `$stateDir` outside Git and outside the live data directory. Register from an **administrator PowerShell**, specifying the existing owner's account if elevation uses another account:

```powershell
.\workflow\scripts\install_windows_startup.ps1 -Launcher 'C:\NotebookLocal\start-workbench.ps1' -User 'COMPUTER\owner'
Start-ScheduledTask -TaskName 'SPARC Notebook'
```

The installer supports `-WhatIf`; it does not stop a running server. Stop any manually launched notebook during the initial handoff. The task ignores overlapping launches, permits battery operation, has no run time or network prerequisite, and retries a failed launcher every minute. A five-minute repeating trigger also recovers an exited supervisor. Do not run the server as an administrator or SYSTEM solely to avoid configuring this task.

The supervisor holds an OS file lock, refuses missing identity/database files, and waits if another process occupies the port. It never kills that process. Every 15 seconds it requests the local sign-in page, checking the notebook's server header with a five-second timeout. After a 90-second startup allowance, three consecutive failures restart its own process tree; successful checks reset the failure count. Exits retry after 10 seconds, increasing to at most 60 seconds for repeated startup failures. On Windows, a kill-on-close Job Object prevents orphaned Python/renderer descendants if the supervisor exits or crashes. Recovery uses the same data directory; interrupted render jobs are reported as failed on reopening and can be submitted again. Already completed editions remain fixed. This is a process/HTTP liveness check, not a complete storage or renderer audit.

`$stateDir\status.json` records state, PIDs and update time. `supervisor.log` rotates at approximately 2 MB with five retained files and includes child process diagnostics. Keep those files private. Inspect with `Get-ScheduledTask`, `Get-ScheduledTaskInfo`, and `Get-Content`; a running task alone does not prove healthy HTTP service.

For maintenance or code/dependency updates, create `$stateDir\maintenance`, wait until `status.json` reports `maintenance`, then update code. Removing the marker resumes the server. The marker persists across reboots. For a complete shutdown or launcher restart, use the separate shutdown procedure below. Do not delete or reinitialize live data when startup reports a configuration failure.

Environment/credential changes require restarting the launcher as well as the notebook child. After editing private settings, use the cooperative restart helper below; stopping the Windows task alone can leave detached supervisor descendants running with the old environment. The helper creates a persistent `shutdown` marker, waits for a fresh `stopped` status after child cleanup, stops the task, removes that marker and starts a new launcher. On timeout it retains the marker and reports failure. A `maintenance` marker, if present, continues to pause the newly launched notebook.

```powershell
.\workflow\scripts\restart_windows_notebook.ps1 -StateDir 'C:\NotebookLocal\service'
```

For permanent shutdown, create `shutdown`, wait for a fresh `stopped` status, then disable the task. Leave the marker until intentionally resuming service. For the SPARC installation, private `settings.ps1` contains `NOTEBOOK_TEAM_USERNAME` and `NOTEBOOK_TEAM_PASSWORD`; these control the shared student login, independently of the persisted SPARC notebook identity. Keep this file outside Git. Sessions last seven days from sign-in and survive restarts through private `data/.auth/` storage. This stores hashed tokens and a credential-binding key, not plaintext passwords. Protect it with the same operating-system access restrictions as the private data directory. Changing either role's login credentials invalidates that role's sessions when the server restarts; logout revokes the current session. Authentication files are excluded from backups, so restoring a notebook requires fresh sign-in. The first upgrade from the older in-memory session implementation also requires fresh sign-in.

```powershell
New-Item -ItemType File -Path 'C:\NotebookLocal\service\maintenance' -Force
Get-Content 'C:\NotebookLocal\service\status.json'
# Once state is maintenance, update code/dependencies, then:
Remove-Item -LiteralPath 'C:\NotebookLocal\service\maintenance'
```

Cloudflared is a separate automatic Windows service with service-failure restart enabled. It reconnects its tunnel when connectivity returns; notebook HTTP checks do not depend on the public URL or Internet. Do not restart the notebook for a DNS, Internet, Cloudflare, or OneDrive outage. Local saves continue, and failed local backup preparations retry every minute; successful unchanged-data checks remain hourly. Check the tunnel/service separately if local HTTP works but public access does not. Recovery cannot make the website available during a power or Internet outage. Actual reboot, sign-out, and network-disconnection tests must be reported separately from simulated process failures; registration alone is not evidence of an observed reboot.

The [Windows recovery validation report](../docs/reports/2026-11-20-windows-recovery.md) records the installed configuration, executed tests and remaining limits.

## What backups contain

At startup and hourly while the server runs, changed notebooks receive a new snapshot. Administrators can force one with **Back up now**. SQLite's backup API captures a consistent database; original referenced files and completed edition outputs are immutable and copied from that selection. Queued/running render inputs are retained, but partial output is excluded. Restoring and restarting reports those jobs as interrupted.

Snapshots contain `workflow.sqlite3`, `installation.json`, original source/request files, assets, synthesis versions, and completed jobs. Readable YAML adds `issues/<id>/issue.yaml`, `issues/<id>/entries/<id>/entry.yaml`, every source revision, member information, inbox captures, synthesis history, asset metadata, and edition selections. YAML is an export; the database and original files are the exact restore source. Every file is checksummed, and `COMPLETE` identifies the verified manifest. Paths are validated, including on restore.

Backups are prepared and verified locally, copied into a `.pending-*` folder under the configured destination, verified again, then renamed to a timestamped snapshot. A OneDrive client can still upload the constituent files at different times: a cloud-restored snapshot is usable only when the verifier accepts it. The application says **Backup prepared locally for OneDrive**, never **synced**. Check OneDrive separately for account, quota, and sync problems; keep the backup folder locally available.

Retention keeps the latest snapshot in each of the most recent 24 backed-up UTC hours and one latest snapshot per UTC day in the last 30 days. Pruning happens only after a new snapshot verifies. Unrecognized, damaged, or different-installation folders are not pruned. Failures remain visible in Admin; server-only `backup-error.txt` contains diagnostic details. Failed preparations retry in one minute without restarting the server. Student records continue saving locally.

## Verify and restore

Use a complete snapshot and a new destination, never the live directory:

```powershell
.\.venv\Scripts\python.exe -m notebook_workflow --verify-backup 'D:\Backups\snapshot'
.\.venv\Scripts\python.exe -m notebook_workflow --restore-backup 'D:\Backups\snapshot' --restore-to C:\NotebookRecovered --data-dir C:\NotebookData
```

Restore verifies checksums, database integrity, original-source hashes, queued input hashes, and completed edition manifests. It copies only the declared application files and verifies their bytes again. It refuses existing destinations and directories overlapping the supplied active data directory. Inspect the recovered notebook on a separate loopback port before changing the private launcher to select it. Preserve the previous directory for rollback. Supply credentials separately; sessions and passwords are not backed up.

## Validation

Run `sh scripts/check.sh`. The team/backups acceptance script uses exclusively fictional records in a **new** disposable output directory. It verifies roles, capture, attachments, corrections, previews, fixed editions, backups, restore, and reopening from a separate code directory. It can use `--public-url` when the tunnel points at its `--port`; temporarily stop the normal server first and restore it afterward. Never mix its output with team records or OneDrive backups. PDF checks still require all-page visual inspection. Real-team mode is a data-handling choice, not a certification of notebook authorship or event eligibility.

## Automatic Windows deployment from main

For installations with the pull deployer enabled, pushing or merging to `main` starts the existing Checks workflow. A separate Windows task checks for a new tip every two minutes and at sign-in. Only trusted maintainers should have push rights. Merged application code runs with the notebook account's access to private data. A failed check leaves the last working version live.

The controller reads the public repository without a GitHub token. It requires a successful push run on the exact main commit and a successful quick-check step. It rejects rewritten history. It extracts the application to a separate release directory, assembles the Pitboard worker from source, and starts a fictional loopback test server. The last stage forces a verified backup, checks the branch tip and CI again, switches the launcher pointer, and restarts the existing supervisor. A failed startup or local access check reselects the previous release and quarantines the failed commit. Deployments assume backward-compatible storage. Schedule incompatible migrations separately. Rollback changes code only.

The installed controller stays outside the repository. Keep its reviewed copies of `windows_deploy.py`, `probe.ps1`, `resume.ps1` and `restart_windows_notebook.ps1` (installed as `restart.ps1`) together under the private launcher's `cd` folder. The local `config.json` pins the Git, Python and Node executables and the baseline commit. The launcher reads `active.json` and records its selected SHA in `launched.txt`. Code pushes do not update the installed controller. A change to the Python dependency lock, CI workflow or quick-check script requires local review and a baseline update after testing. Keep the previous environment available for rollback.

- Inspect `cd/status.json`, `cd/last-success.json` and `cd/events.jsonl` for release state. Verify the scheduled task's last run time if the status is stale. An interactive task runs while locked and catches up after sign-in.
- Create `cd/pause` before manual maintenance and wait for any in-flight deployment to finish. Remove that marker to resume. The `cd/dry-run` marker permits staging only. Existing supervisor maintenance and active render jobs defer the cutover.
- For a bad release, revert the change on main via a new commit. For urgent manual recovery, pause deployments, preserve any new writes, copy `previous.json` over `active.json` in the private folder, and use the cooperative launcher restart procedure. Resolve the bad main tip before resuming.
- Investigate `pending.json` if recovery keeps failing. Preserve the data directory, previous release and backups. A later poll attempts interrupted rollback before contacting GitHub. Review old release folders periodically, retaining the active, previous and any pending targets.
