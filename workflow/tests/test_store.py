"""Storage boundaries that make corrections and editions trustworthy locally."""

import base64
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from notebook_workflow.common import WorkflowError, sha_bytes
from notebook_workflow.store import Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = Store(self.root)
        self.member = self.store.create_member({"display_name": "  Student Æ  "})
        self.issue = self.store.create_issue({"member_id": self.member["member_id"], "title": "Drive gap", "purpose": "Compare the observed gap."})
        self.fields = {"member_id": self.member["member_id"], "primary_issue": self.issue["issue_id"], "title": "Initial observation",
                       "entry_type": "test", "body": "Exact wording.\n  Spaces stay.\n", "work_date": "2026-10-12", "time_label": "October 12", "assets": []}

    def tearDown(self):
        self.temp.cleanup()

    def entry(self, **updates):
        return self.store.create_entry({**self.fields, **updates})

    def correction(self, entry, **updates):
        return self.store.correct_entry(entry["entry_id"], {**self.fields, "expected_revision": entry["source_revision"], "reason": "Add the omitted unit.", **updates})

    def test_file_inbox_capture_preserves_writer_receipt_and_is_retry_safe(self):
        filer = self.store.create_member({"display_name": "Other student"})["member_id"]
        data = {**self.fields, "request_id": "first-note", "primary_issue": None, "contributors": [filer]}
        self.store.capture(data)
        self.store.capture(data)
        inbox, = self.store.state()["inbox"]
        self.assertEqual(self.store.state()["entries"], [])
        destination = {"member_id": filer, "primary_issue": self.issue["issue_id"]}
        result = self.store.file_capture("first-note", destination)
        self.assertEqual(self.store.file_capture("first-note", destination), result)
        entry, = self.store.state()["entries"]
        for field in ("body", "work_time", "submitted_at", "authors", "contributors", "assets"):
            self.assertEqual(entry[field], inbox[field])
        self.assertEqual(self.store.state()["inbox"], [])
        with self.assertRaises(WorkflowError):
            self.store.capture({**data, "body": "Changed."})

    def test_agent_index_links_cad_to_its_entry_without_treating_it_as_code(self):
        cad = b"solid bracket\nendsolid bracket\n"
        asset = self.store.create_asset({"member_id": self.member["member_id"], "filename": "bracket.stl",
                                        "content_base64": base64.b64encode(cad).decode(), "caption": "Prototype"})
        entry = self.entry(assets=[asset["asset_id"]])["entry"]
        self.assertEqual(entry["code_references"], [])
        indexed, = self.store.agent_index()["issues"][0]["entries"]
        self.assertEqual(indexed["revision"], entry["source_revision"])
        self.assertEqual(indexed["attachments"], [asset])
        self.assertEqual((self.root / asset["original_locator"]).read_bytes(), cad)

    def test_exact_source_fields_and_raw_request_bytes(self):
        raw = b'{  "raw": "Spacing in this HTTP payload remains." }\n'
        result = self.store.create_entry(self.fields, raw)
        record = result["entry"]
        self.assertEqual(record["body"], self.fields["body"])
        source = json.loads((self.root / record["original_payload"]["path"]).read_text())
        self.assertEqual(source["body"], self.fields["body"])
        self.assertEqual((self.root / record["capture_request"]["path"]).read_bytes(), raw)
        self.assertEqual(record["capture_request"]["sha256"], sha_bytes(raw))
        self.assertEqual(self.member["display_name"], "  Student Æ  ")

    def test_evidence_gaps_do_not_prevent_test_capture(self):
        result = self.entry()
        self.assertTrue(result["validation"]["ok"])
        gaps = result["validation"]["evidence_gaps"]
        self.assertEqual(sum(item["code"] == "VE-evidence" for item in gaps), 4)
        self.assertEqual(result["entry"]["late_status"], "unknown")

    def test_unknown_work_date_is_not_converted_to_receipt(self):
        result = self.entry(work_date=None, time_label="Date not recorded")
        self.assertEqual(result["entry"]["work_time"], {"precision": "unknown", "start": None, "end": None, "timezone": None, "reported_label": "Date not recorded"})
        with self.assertRaises(WorkflowError):
            self.entry(work_date=None, time_label="")

    def test_correction_keeps_original_and_receipt(self):
        original = self.entry(test_method="Original method")["entry"]
        corrected = self.correction(original, body="New wording.")["entry"]
        history = self.store.history(original["entry_id"])["revisions"]
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0], original)
        self.assertEqual(corrected["submitted_at"], original["submitted_at"])
        self.assertEqual(corrected["test_method"], "Original method")
        self.assertEqual(corrected["relationships"][0]["target_revision"], original["source_revision"])
        self.assertEqual(corrected["relationships"][0]["reason"], "Add the omitted unit.")

    def test_stale_correction_cannot_overwrite_and_empty_can_clear(self):
        original = self.entry(test_method="Previously supplied")["entry"]
        self.correction(original, test_method="")
        with self.assertRaises(WorkflowError) as ctx:
            self.correction(original)
        self.assertEqual(ctx.exception.status, 409)
        self.assertEqual(len(self.store.history(original["entry_id"])["revisions"]), 2)
        self.assertEqual(self.store.state()["entries"][0]["test_method"], "")

    def test_source_database_rejects_update_delete(self):
        self.entry()
        with closing(sqlite3.connect(self.store.database)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE records SET payload='{}'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM records")

    def test_original_code_bytes_and_asset_database_immutable(self):
        content = b"// Original bytes\r\nint x = 2;\r\n"
        asset = self.store.create_asset({"member_id": self.member["member_id"], "filename": "original.cpp", "caption": " Student caption ", "content_base64": base64.b64encode(content).decode()})
        path, _ = self.store.asset_file(asset["asset_id"])
        self.assertEqual(path.read_bytes(), content)
        self.assertEqual(asset["caption"], " Student caption ")
        with closing(sqlite3.connect(self.store.database)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE assets SET payload='{}'")

    def test_job_selection_pins_request_time_and_keeps_withdrawn_history_asset(self):
        content = b"int original = 1;\n"
        asset = self.store.create_asset({"member_id": self.member["member_id"], "filename": "old.cpp", "caption": "Original source", "content_base64": base64.b64encode(content).decode()})
        first = self.entry(assets=[asset["asset_id"]])["entry"]
        second = self.correction(first, assets=[], body="Second revision.")["entry"]
        job = self.store.create_job("edition", {"member_id": self.member["member_id"], "label": "Edition B"})
        self.correction(second, body="Third revision after the request.")
        bundle = json.loads((self.root / "jobs" / job["job_id"] / "input/bundle.json").read_text())
        edition = bundle["editions"][0]
        self.assertEqual(edition["selected"]["entries"][0]["revision"], second["source_revision"])
        self.assertIn(asset["asset_id"], edition["assets"])
        self.assertEqual(len(bundle["entries"]), 2)
        self.assertEqual(bundle["summaries"], [])
        self.assertEqual(job["kind"], "edition")

    def test_preview_has_no_edition_record(self):
        self.entry()
        job = self.store.create_job("preview", {"member_id": self.member["member_id"]})
        state = self.store.state()
        self.assertEqual(state["editions"], [])
        self.assertEqual(state["jobs"][0]["job_id"], job["job_id"])

    def test_restart_reports_interrupted_job_honestly_and_keeps_sources(self):
        original = self.entry()["entry"]
        job = self.store.create_job("edition", {"member_id": self.member["member_id"], "label": "Interrupted"})
        self.store.next_job()
        restarted = Store(self.root)
        status = restarted.get_job(job["job_id"])
        self.assertEqual(status["status"], "failed")
        self.assertIn("interrupted", status["error"])
        self.assertEqual(restarted.state()["entries"][0]["body"], original["body"])

    def test_asset_tamper_detected(self):
        asset = self.store.create_asset({"member_id": self.member["member_id"], "filename": "original.txt", "caption": "", "content_base64": base64.b64encode(b"Original").decode()})
        (self.root / asset["original_locator"]).write_bytes(b"Changed")
        with self.assertRaises(WorkflowError) as ctx:
            self.store.asset_file(asset["asset_id"])
        self.assertEqual(ctx.exception.status, 409)

    def test_raw_request_tamper_cannot_enter_frozen_snapshot(self):
        entry = self.entry()["entry"]
        (self.root / entry["capture_request"]["path"]).write_bytes(b"Changed HTTP capture")
        with self.assertRaises(WorkflowError) as ctx:
            self.store.create_job("edition", {"member_id": self.member["member_id"], "label": "Rejected"})
        self.assertEqual(ctx.exception.status, 409)
        self.assertEqual(self.store.state()["editions"], [])

    def test_invalid_image_binary_and_path_filename_rejected(self):
        for filename, content in [("fake.png", b"not a PNG"), ("binary.py", b"\x00\x01"), ("../secret.txt", b"words")]:
            with self.subTest(filename=filename), self.assertRaises(WorkflowError):
                self.store.create_asset({"member_id": self.member["member_id"], "filename": filename, "caption": "", "content_base64": base64.b64encode(content).decode()})

    def test_invalid_date_or_unresolved_attachment_not_saved(self):
        for updates in [{"work_date": "2026-02-30"}, {"assets": ["TEST-W-nonexistent"]}, {"entry_type": "invented"}]:
            with self.subTest(updates=updates), self.assertRaises(WorkflowError):
                self.entry(**updates)
        self.assertEqual(self.store.state()["entries"], [])


if __name__ == "__main__":
    unittest.main()
