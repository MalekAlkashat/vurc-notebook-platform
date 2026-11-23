"""Seven-day sessions persist only hashed tokens, outside backup selection."""

from contextlib import closing
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from notebook_workflow.sessions import Sessions, SESSION_SECONDS
from notebook_workflow.store import Store
from notebook_workflow.backup import BackupManager, verify_snapshot


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.credentials = {"admin": ("admin", "fictional-admin"), "student": ("team", "fictional-team")}
        self.sessions = Sessions(self.root / "data" / ".auth", self.credentials)

    def test_session_survives_restart_and_expires_after_seven_days(self):
        with patch("notebook_workflow.sessions.time.time", return_value=1000):
            token = self.sessions.create("student")
        restarted = Sessions(self.sessions.root, self.credentials)
        with patch("notebook_workflow.sessions.time.time", return_value=1000 + SESSION_SECONDS - 1):
            self.assertEqual(restarted.role(token), "student")
        with patch("notebook_workflow.sessions.time.time", return_value=1000 + SESSION_SECONDS):
            self.assertIsNone(restarted.role(token))

    def test_logout_and_password_change_revoke_only_relevant_sessions(self):
        student = self.sessions.create("student")
        administrator = self.sessions.create("admin")
        changed = {**self.credentials, "student": ("team", "replacement-password")}
        restarted = Sessions(self.sessions.root, changed)
        self.assertIsNone(restarted.role(student))
        self.assertEqual(restarted.role(administrator), "admin")
        restored = Sessions(self.sessions.root, self.credentials)
        self.assertIsNone(restored.role(student))  # Reusing an old password cannot revive it.
        restored.revoke(administrator)
        self.assertIsNone(restored.role(administrator))

    def test_plaintext_tokens_and_passwords_are_not_in_session_database(self):
        token = self.sessions.create("admin")
        with closing(self.sessions.connect()) as db:
            contents = "\n".join(db.iterdump())
        for secret in (token, "fictional-admin", "fictional-team"):
            self.assertNotIn(secret, contents)
        self.assertIsNone(self.sessions.role("unrecognized-token"))

    def test_authentication_files_are_excluded_from_notebook_snapshots(self):
        store = Store(self.root / "data")
        self.sessions.create("student")
        backup = BackupManager(store, self.root / "backups")
        result = backup.run()
        self.assertIsNone(result["error"])
        manifest = verify_snapshot(self.root / "backups" / result["snapshot"])
        self.assertFalse(any(".auth" in name or "sessions.sqlite3" in name or "binding.key" in name for name in manifest["files"]))
