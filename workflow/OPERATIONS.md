# Team records, backups, and recovery

The local data directory is authoritative. Keep it outside the Git checkout and outside OneDrive. Updating or replacing code must reuse this exact directory. The OneDrive folder holds completed backup snapshots; students write through the web application, not by editing backup files.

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
$env:NOTEBOOK_PUBLIC_ORIGIN = 'https://notebook.malek.buzz'
.\.venv\Scripts\python.exe -m notebook_workflow --data-dir C:\NotebookData --port 6767
```

Require the configured data directory to exist in the launcher. The Cloudflare service URL is `http://127.0.0.1:6767`; its HTTP Host Header is `notebook.malek.buzz` (a hostname, not a URL). Keep credentials separate from the data and backups. This milestone does not install automatic startup after reboot.

## What backups contain

At startup and hourly while the server runs, changed notebooks receive a new snapshot. Administrators can force one with **Back up now**. SQLite's backup API captures a consistent database; original referenced files and completed edition outputs are immutable and copied from that selection. Queued/running render inputs are retained, but partial output is excluded. Restoring and restarting reports those jobs as interrupted.

Snapshots contain `workflow.sqlite3`, `installation.json`, original source/request files, assets, synthesis versions, and completed jobs. Readable YAML adds `issues/<id>/issue.yaml`, `issues/<id>/entries/<id>/entry.yaml`, every source revision, member information, inbox captures, synthesis history, asset metadata, and edition selections. YAML is an export; the database and original files are the exact restore source. Every file is checksummed, and `COMPLETE` identifies the verified manifest. Paths are validated, including on restore.

Backups are prepared and verified locally, copied into a `.pending-*` folder under the configured destination, verified again, then renamed to a timestamped snapshot. A OneDrive client can still upload the constituent files at different times: a cloud-restored snapshot is usable only when the verifier accepts it. The application says **Backup prepared locally for OneDrive**, never **synced**. Check OneDrive separately for account, quota, and sync problems; keep the backup folder locally available.

Retention keeps the latest snapshot in each of the most recent 24 backed-up UTC hours and one latest snapshot per UTC day in the last 30 days. Pruning happens only after a new snapshot verifies. Unrecognized, damaged, or different-installation folders are not pruned. Failures remain visible in Admin; server-only `backup-error.txt` contains diagnostic details. Student records continue saving locally.

## Verify and restore

Use a complete snapshot and a new destination, never the live directory:

```powershell
.\.venv\Scripts\python.exe -m notebook_workflow --verify-backup 'D:\Backups\snapshot'
.\.venv\Scripts\python.exe -m notebook_workflow --restore-backup 'D:\Backups\snapshot' --restore-to C:\NotebookRecovered --data-dir C:\NotebookData
```

Restore verifies checksums, database integrity, original-source hashes, queued input hashes, and completed edition manifests. It copies only the declared application files and verifies their bytes again. It refuses existing destinations and directories overlapping the supplied active data directory. Inspect the recovered notebook on a separate loopback port before changing the private launcher to select it. Preserve the previous directory for rollback. Supply credentials separately; sessions and passwords are not backed up.

## Validation

Run `sh scripts/check.sh`. The team/backups acceptance script uses exclusively fictional records in a **new** disposable output directory. It verifies roles, capture, attachments, corrections, previews, fixed editions, backups, restore, and reopening from a separate code directory. It can use `--public-url` when the tunnel points at its `--port`; temporarily stop the normal server first and restore it afterward. Never mix its output with team records or OneDrive backups. PDF checks still require all-page visual inspection. Real-team mode is a data-handling choice, not a certification of notebook authorship or event eligibility.
