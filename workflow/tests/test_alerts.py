"""Operational severities use actual findings without exposing private details."""

import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from notebook_workflow.alerts import dashboard
from notebook_workflow.store import Store
from notebook_workflow.backup import BackupManager


class AlertTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "fictional")
        self.backups = Mock()
        self.backups.status.return_value = {"enabled": True, "busy": False, "error": None, "last_success": "2026-11-20T00:00:00+00:00", "message": "Verified locally"}
        self.disk = patch("notebook_workflow.alerts.shutil.disk_usage", return_value=Mock(free=10 * 1024**3))
        self.disk.start()
        self.addCleanup(self.disk.stop)

    def findings(self, ready=True):
        return dashboard(self.store, self.backups, ready)

    def test_unchanged_old_backup_is_not_reported_as_failure(self):
        self.assertEqual([a["id"] for a in self.findings()["alerts"]], ["cloud-sync-unverified"])
        self.assertTrue(self.findings()["checks"]["storage_ok"])

    def test_failed_backup_is_critical_without_private_diagnostics(self):
        self.backups.status.return_value["error"] = "Backup failed."
        findings = self.findings()
        self.assertEqual(findings["alerts"][0]["id"], "backup-failed")
        self.assertEqual(findings["alerts"][0]["severity"], "critical")
        self.assertNotIn(str(self.store.root), json.dumps(findings))

    def test_real_notebook_requires_backup_but_test_notice_is_optional(self):
        self.backups.status.return_value["enabled"] = False
        self.assertEqual(self.findings()["alerts"][0]["severity"], "warning")
        self.store.test_only = False
        self.assertEqual(self.findings()["alerts"][0]["severity"], "critical")

    def test_first_backup_in_progress_is_notice(self):
        self.backups.status.return_value.update(last_success=None, busy=True)
        self.store.test_only = False
        self.assertEqual(self.findings()["alerts"][0]["severity"], "warning")
        self.backups.status.return_value["busy"] = False
        self.assertEqual(self.findings()["alerts"][0]["severity"], "critical")

    def test_backup_retry_preserves_failure_until_verified_success(self):
        manager = BackupManager(self.store, Path(self.temp.name) / "backups")
        manager._update(error="Previous attempt failed")
        with patch.object(manager, "_perform", side_effect=lambda **kwargs: self.assertEqual(manager.status()["error"], "Previous attempt failed")):
            manager.run()
        self.assertEqual(manager.status()["error"], "Previous attempt failed")
        manager.run()
        self.assertIsNone(manager.status()["error"])

    def test_storage_failure_and_disk_capacity_have_distinct_severities(self):
        with patch.object(self.store, "connection", side_effect=sqlite3.OperationalError("private database path")):
            result = self.findings()
        self.assertFalse(result["checks"]["storage_ok"])
        self.assertEqual(result["alerts"][0]["id"], "storage-unavailable")
        self.assertNotIn("private database path", json.dumps(result))
        with patch("notebook_workflow.alerts.shutil.disk_usage", return_value=Mock(free=50 * 1024**2)):
            self.assertEqual(self.findings()["alerts"][0]["id"], "disk-critical")
        with patch("notebook_workflow.alerts.shutil.disk_usage", return_value=Mock(free=500 * 1024**2)):
            self.assertIn("disk-low", [a["id"] for a in self.findings()["alerts"]])

    def test_compiler_is_notice_and_successful_retry_resolves_build_alert(self):
        self.assertIn("renderer-unavailable", [a["id"] for a in self.findings(False)["alerts"]])
        with self.store.connection() as db:
            for job_id, status in (("failed-one", "failed"),):
                db.execute("INSERT INTO jobs(job_id,status,payload) VALUES(?,?,?)", (job_id, status, json.dumps({"job_id": job_id, "status": status, "kind": "preview"})))
        self.assertIn("build-failed-one", [a["id"] for a in self.findings()["alerts"]])
        with self.store.connection() as db:
            db.execute("INSERT INTO jobs(job_id,status,payload) VALUES(?,?,?)", ("successful-retry", "complete", json.dumps({"job_id": "successful-retry", "status": "complete", "kind": "preview"})))
        self.assertNotIn("build-failed-one", [a["id"] for a in self.findings()["alerts"]])
