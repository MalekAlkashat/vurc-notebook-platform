"""Real-record identity, complete backups, and non-destructive recovery."""

import base64
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

from notebook_workflow.backup import BackupManager, file_hash, restore_snapshot, verify_snapshot
from notebook_workflow.common import json_bytes
from notebook_workflow.identity import initialize
from notebook_workflow.store import Store
from notebook_workflow import synthesis


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data = self.root / "data"
        initialize(self.data, "team", "SPARC", "SPARC")
        self.store = Store(self.data, mode="team", team_id="SPARC", team_name="SPARC")
        self.member = self.store.create_member({"display_name": "Fictional verification writer"})["member_id"]
        self.issue = self.store.create_issue({"member_id": self.member, "title": "Fictional verification", "purpose": "Exercise software storage."})["issue_id"]
        self.asset = self.store.create_asset({"member_id": self.member, "filename": "sample.cpp", "caption": "Fictional code",
                                             "content_base64": base64.b64encode(b"// exact original\r\nint x = 1;\r\n").decode()})
        self.fields = {"member_id": self.member, "primary_issue": self.issue, "title": "Fictional entry", "entry_type": "update",
                       "body": "Original student wording.\n  Preserve spaces.", "work_date": "2026-11-20", "time_label": "20 November",
                       "assets": [self.asset["asset_id"]]}
        self.entry = self.store.create_entry(self.fields)["entry"]
        self.manager = BackupManager(self.store, self.root / "onedrive")

    def tearDown(self):
        self.manager.stop()
        self.temp.cleanup()

    def snapshot(self):
        status = self.manager.run()
        self.assertIsNone(status["error"], (self.data / "backup-error.txt").read_text() if (self.data / "backup-error.txt").exists() else status)
        return self.root / "onedrive" / status["snapshot"]

    def test_real_identity_survives_restart_and_rejects_wrong_or_missing_directory(self):
        self.assertFalse(self.entry["test_only"])
        self.assertFalse(self.entry["entry_id"].startswith("TEST-"))
        self.assertEqual(Store(self.data).team["name"], "SPARC")
        with self.assertRaises(ValueError):
            Store(self.data, mode="test")
        with self.assertRaises(ValueError):
            Store(self.root / "missing", mode="team")
        self.assertFalse((self.root / "missing").exists())
        with self.assertRaises(ValueError):
            Store(self.data, team_name="Another team")

    def test_populated_legacy_records_cannot_be_relabelled(self):
        legacy = self.root / "legacy"
        old = Store(legacy)
        old.create_member({"display_name": "Fictional test writer"})
        (legacy / "installation.json").unlink()
        with self.assertRaises(ValueError):
            initialize(legacy, "team", "SPARC", "SPARC")
        self.assertTrue(old.state()["members"][0]["test_only"])

    def test_complete_yaml_history_original_bytes_and_restore(self):
        corrected = self.store.correct_entry(self.entry["entry_id"], {**self.fields, "body": "Corrected writing.",
                    "expected_revision": self.entry["source_revision"], "reason": "Clarify observation"})["entry"]
        synthesis.save(self.store, {"member_id": self.member, "issue_id": self.issue, "title": "Fictional summary", "body": "Student-written account.",
                       "authorship": "student_written", "sources": [{"entry_id": corrected["entry_id"], "source_revision": corrected["source_revision"]}]})
        self.store.capture({"request_id": "loosenote", "member_id": self.member, "primary_issue": None, "body": "Unfiled note.",
                            "work_date": None, "time_label": "Unknown", "assets": []})
        (self.data / "settings.ps1").write_text("private credential must not be copied")
        snapshot = self.snapshot()
        manifest = verify_snapshot(snapshot)
        self.assertNotIn("settings.ps1", manifest["files"])
        current = snapshot / "issues" / self.issue / "entries" / self.entry["entry_id"] / "entry.yaml"
        self.assertEqual(yaml.safe_load(current.read_text(encoding="utf-8"))["body"], "Corrected writing.")
        self.assertEqual(len(list(current.parent.joinpath("revisions").glob("*.yaml"))), 2)
        restored = self.root / "restored"
        restore_snapshot(snapshot, restored, active_dir=self.data)
        for relative in manifest["restore_files"]:
            self.assertEqual(file_hash(restored / relative), manifest["files"][relative])
        reopened = Store(restored)
        self.assertEqual(len(reopened.history(self.entry["entry_id"])["revisions"]), 2)
        self.assertEqual(reopened.state()["inbox"][0]["body"], "Unfiled note.")
        self.assertEqual(reopened.asset_file(self.asset["asset_id"])[0].read_bytes(), b"// exact original\r\nint x = 1;\r\n")
        self.assertEqual(len(reopened.state()["syntheses"]), 1)
        with self.assertRaises(ValueError):
            restore_snapshot(snapshot, self.data, active_dir=self.data)
        with self.assertRaises(ValueError):
            restore_snapshot(snapshot, restored)

    def test_tampering_and_incomplete_snapshots_are_rejected(self):
        snapshot = self.snapshot()
        complete = (snapshot / "COMPLETE").read_bytes()
        (snapshot / "COMPLETE").write_text("incomplete")
        with self.assertRaises(ValueError):
            verify_snapshot(snapshot)
        (snapshot / "COMPLETE").write_bytes(complete)
        original = snapshot / self.asset["original_locator"]
        original.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            verify_snapshot(snapshot)
        with self.assertRaises(ValueError):
            restore_snapshot(snapshot, self.root / "bad-restore")
        self.assertFalse((self.root / "bad-restore").exists())

    def test_lost_identity_cannot_turn_real_records_into_test_data(self):
        (self.data / "installation.json").unlink()
        with self.assertRaises(ValueError):
            Store(self.data)

    def test_changed_original_source_is_not_silently_backed_up(self):
        original = self.snapshot()
        (self.data / self.asset["original_locator"]).write_bytes(b"changed source")
        self.assertIsNotNone(self.manager.run()["error"])
        verify_snapshot(original)
        self.assertEqual(len(list((self.root / "onedrive").iterdir())), 1)

    def test_only_changed_data_is_automatically_backed_up(self):
        first = self.snapshot()
        self.manager.run(force=False)
        self.assertEqual(len(list((self.root / "onedrive").iterdir())), 1)
        self.store.create_issue({"member_id": self.member, "title": "Another issue", "purpose": "New writing."})
        self.manager.run(force=False)
        self.assertNotEqual(self.manager.status()["snapshot"], first.name)
        latest = self.root / "onedrive" / self.manager.status()["snapshot"]
        self.assertEqual(len(list((latest / "issues").iterdir())), 2)

    def test_active_job_outputs_are_excluded_and_recover_as_interrupted(self):
        job = self.store.create_job("edition", {"label": "Fictional edition", "member_id": self.member})
        self.store.next_job()
        partial = self.data / "jobs" / job["job_id"] / "output"
        partial.mkdir()
        (partial / "notebook.pdf").write_bytes(b"unfinished")
        snapshot = self.snapshot()
        self.assertFalse((snapshot / "jobs" / job["job_id"] / "output").exists())
        restore_snapshot(snapshot, self.root / "recovered")
        self.assertEqual(Store(self.root / "recovered").get_job(job["job_id"])["status"], "failed")

    def test_backup_failure_does_not_block_new_entries(self):
        destination = self.root / "blocked"
        destination.write_text("not a directory")
        broken = BackupManager(self.store, destination)
        self.assertIsNotNone(broken.run()["error"])
        self.store.create_entry({**self.fields, "title": "Still available"})
        self.assertEqual(len(self.store.state()["entries"]), 2)

    def test_retention_keeps_recent_and_daily_snapshots_and_unknown_folders(self):
        first = self.snapshot()
        destination = self.root / "onedrive"
        for hour in range(1, 28):
            directory = destination / ("historical-" + str(hour))
            shutil.copytree(first, directory)
            manifest = json.loads((directory / "manifest.json").read_text())
            manifest["created_at"] = (datetime.now(timezone.utc) - timedelta(hours=hour)).isoformat()
            (directory / "manifest.json").write_bytes(json_bytes(manifest))
            (directory / "COMPLETE").write_text(file_hash(directory / "manifest.json"))
        unknown = destination / "keep-this-folder"
        unknown.mkdir()
        self.manager._prune()
        self.assertTrue(unknown.exists())
        valid = [p for p in destination.iterdir() if p != unknown]
        self.assertGreaterEqual(len(valid), 24)
        self.assertLessEqual(len(valid), 26)
        self.assertTrue(first.exists())


if __name__ == "__main__":
    unittest.main()
