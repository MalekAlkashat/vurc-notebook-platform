"""Read-only operational findings; no student text or filesystem paths in alerts."""

import json
import shutil
import sqlite3

from .common import utc_now


def dashboard(store, backups, renderer_ready):
    alerts = []
    def add(key, severity, title, message, action):
        alerts.append({"id": key, "severity": severity, "title": title, "message": message, "action": action})

    backup = backups.status()
    if backup.get("error"):
        add("backup-failed", "critical", "Backup needs attention", "The latest backup attempt failed. Local entries are retained, but their backup protection needs attention.", "Retry with Back up now. If it fails again, inspect the server backup error and the OneDrive folder.")
    elif not backup["enabled"]:
        add("backup-disabled", "warning" if store.test_only else "critical", "Backups are not configured", "This installation has no automatic backup destination.", "Configure a separate local backup folder before relying on this notebook for real records.")
    elif not backup.get("last_success"):
        add("backup-first", "warning" if backup.get("busy") or store.test_only else "critical", "Waiting for the first backup", "No completed verified backup is recorded yet.", "Wait for the current backup or choose Back up now.")
    if not renderer_ready:
        add("renderer-unavailable", "warning", "PDF building is unavailable", "Writing and saving can continue. The local PDF compiler is not available.", "Check the compiler setup on the server before building an edition.")
    counts = {}
    storage_ok = True
    try:
        if not (store.root / "installation.json").is_file() or not store.database.is_file():
            raise OSError("Required notebook files missing")
        with store.connection() as db:
            counts = {group: count for group, count in db.execute("SELECT source_group,COUNT(DISTINCT object_id) FROM records GROUP BY source_group")}
            inbox = db.execute("SELECT COUNT(*) FROM captures WHERE entry_id IS NULL").fetchone()[0]
            latest = {}
            for payload, in db.execute("SELECT payload FROM jobs ORDER BY sequence DESC"):
                job = json.loads(payload)
                latest.setdefault(job["kind"], job)
            for kind, job in latest.items():
                if job["status"] == "failed":
                    add("build-" + job["job_id"], "warning", "Latest " + kind + " build failed", "The PDF was not completed. Original writing and previous completed editions are retained.", "Review the build result and request a new preview or edition when ready.")
            if inbox:
                add("inbox-" + str(inbox), "warning", "Captures are waiting to be filed", f"{inbox} inbox capture(s) are not assigned to an issue.", "Open Write and file the captures when convenient.")
        free = shutil.disk_usage(store.root).free
        if free < 100 * 1024 * 1024:
            add("disk-critical", "critical", "Server storage is almost full", "Less than 100 MB is available on the notebook drive. New saves or backups may fail.", "Free space on the server without deleting notebook records, then check saving and backups.")
        elif free < 1024 * 1024 * 1024:
            add("disk-low", "warning", "Server storage is running low", "Less than 1 GB is available on the notebook drive.", "Plan to free space or expand storage before it affects saving.")
    except (OSError, sqlite3.Error, ValueError, KeyError):
        storage_ok = False
        add("storage-unavailable", "critical", "Notebook storage could not be checked", "The server could not read the configured notebook files. Saving may be affected.", "Keep unsaved writing open. Check the server data directory; do not initialize an empty replacement.")
    if backup["enabled"]:
        add("cloud-sync-unverified", "warning", "OneDrive cloud sync is not monitored", "A verified local backup does not confirm that OneDrive has uploaded it.", "Check OneDrive for sign-in, quota and sync errors. This reminder can be ignored after checking.")
    alerts.sort(key=lambda value: value["severity"] != "critical")
    return {"checked_at": utc_now(), "alerts": alerts, "backup": backup,
            "checks": {"storage_ok": storage_ok, "renderer_ready": renderer_ready, "counts": counts}}
