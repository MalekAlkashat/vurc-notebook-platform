"""A synthesis can evolve without impersonating or replacing its sources."""

import json
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from notebook_workflow.store import Store
from notebook_workflow.common import WorkflowError
from notebook_workflow import synthesis


class SynthesisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = Store(self.root)
        self.writer = self.store.create_member({"display_name": "TEST writer A"})["member_id"]
        self.other = self.store.create_member({"display_name": "TEST writer B"})["member_id"]
        self.issue = self.store.create_issue({"member_id": self.writer, "title": "Test issue", "purpose": "Fictional test"})["issue_id"]
        self.fields = {"member_id": self.writer, "primary_issue": self.issue, "title": "First observation", "entry_type": "update",
                       "body": "Original first report", "work_date": "2026-01-26", "time_label": "26 January", "assets": []}
        self.first = self.store.create_entry(self.fields)["entry"]
        self.second = self.store.create_entry({**self.fields, "member_id": self.other, "body": "Original second report"})["entry"]

    def tearDown(self):
        self.temp.cleanup()

    def payload(self, **changes):
        entries = self.store.state()["entries"]
        return {"member_id": self.writer, "issue_id": self.issue, "title": "Combined account", "body": "## Development\n\nA draft based on both reports.",
                "sources": synthesis.source_refs(entries, self.issue), "authorship": "ai_assisted", "figures": [], **changes}

    def test_multiple_contributors_sources_untouched_and_restart_persists(self):
        before = self.store.state()["entries"]
        result = synthesis.save(self.store, self.payload())
        self.assertEqual(len(result["sources"]), 2)
        self.assertEqual(self.store.state()["entries"], before)
        self.assertEqual(result["status"], "draft")
        self.assertEqual(Store(self.root).state()["syntheses"][0]["body"], result["body"])

    def test_versions_preserve_history_and_ai_origin(self):
        first = synthesis.save(self.store, self.payload())
        second = synthesis.save(self.store, self.payload(expected_revision=first["source_revision"], body="Reorganized again", authorship="student_written"))
        self.assertEqual(second["authorship"], "ai_assisted")
        self.assertEqual(second["version"], 2)
        self.assertEqual(synthesis.history(self.store, self.issue)["revisions"][1], {key: value for key, value in first.items() if key != "stale"})
        with closing(sqlite3.connect(self.store.database)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE syntheses SET payload='{}'")

    def test_new_entries_and_corrections_mark_stale_without_rewriting(self):
        original = synthesis.save(self.store, self.payload())
        self.store.correct_entry(self.first["entry_id"], {**self.fields, "expected_revision": self.first["source_revision"], "reason": "Clarify", "body": "Corrected report"})
        current = self.store.state()["syntheses"][0]
        self.assertTrue(current["stale"])
        self.assertEqual(current["body"], original["body"])
        updated = synthesis.save(self.store, self.payload(expected_revision=original["source_revision"]))
        self.assertFalse(updated["stale"])
        self.store.create_entry(self.fields)
        self.assertTrue(self.store.state()["syntheses"][0]["stale"])

    def test_concurrent_source_or_synthesis_change_rejects_save(self):
        payload = self.payload()
        self.store.create_entry(self.fields)
        with self.assertRaises(WorkflowError) as error:
            synthesis.save(self.store, payload)
        self.assertEqual(error.exception.status, 409)
        synthesis.save(self.store, self.payload())
        with self.assertRaises(WorkflowError):
            synthesis.save(self.store, self.payload())

    def test_cannot_cite_missing_sources_or_unrelated_figures(self):
        for changes in ({"sources": []}, {"figures": [{"asset_id": "missing", "caption": "No image"}]}, {"body": "```unfinished"}):
            with self.subTest(changes=changes), self.assertRaises(WorkflowError):
                synthesis.save(self.store, self.payload(**changes))

    def test_fixed_edition_pins_draft_and_originals(self):
        first = synthesis.save(self.store, self.payload())
        job = self.store.create_job("edition", {"member_id": self.writer, "label": "Frozen draft"})
        synthesis.save(self.store, self.payload(expected_revision=first["source_revision"], body="Later synthesis"))
        frozen = json.loads((self.root / "jobs" / job["job_id"] / "input/syntheses.json").read_text())
        self.assertEqual(frozen[0]["body"], first["body"])
        self.assertTrue(job["has_synthesis"])


if __name__ == "__main__":
    unittest.main()
