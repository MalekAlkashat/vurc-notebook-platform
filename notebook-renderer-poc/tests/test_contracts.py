import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from notebook_poc.contracts import GROUP_IDS, asset_locator, order_entries, select_records, validate_bundle, validate_edition


class ContractsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name)
        receipt = "2026-10-01T12:00:00+03:00"
        envelope = {"source_revision": "TEST-r1", "submitted_at": receipt, "revision_received_at": receipt, "test_only": True}
        member = {**envelope, "member_id": "TEST-member", "display_name": "TEST fictional writer", "student": True}
        issue = {**envelope, "issue_id": "TEST-issue", "authors": ["TEST-member"], "title": "TEST investigation", "purpose": "TEST fictional objective", "state": "open"}
        entry = {**envelope, "entry_id": "TEST-entry", "authors": ["TEST-member"], "title": "TEST observation", "body": "TEST ONLY: observed once; units and method are unreported.", "primary_issue": "TEST-issue", "related_issues": [], "entry_type": "test", "work_time": {"precision": "date_only", "reported_label": "2026-10-01", "start": "2026-10-01", "end": None, "timezone": None}, "late_status": "unknown", "assets": [], "credits": [], "relationships": []}
        self.bundle = {"schema_version": "0.1.0", "test_only": True, "team": {"team_id": "TEST-team", "name": "TEST fictional team"}, **{group: [] for group in GROUP_IDS}, "assets": [], "events": [], "editions": []}
        for group, record in (("members", member), ("issues", issue), ("entries", entry)):
            self.bundle[group].append(record)
            self.save_source(group, record)
        self.bundle["editions"].append({"edition_id": "TEST-edition", "created_at": "2026-10-02T12:00:00+03:00", "profile": "embedded", "selected": {group: [{"id": r[field], "revision": r["source_revision"]} for r in self.bundle[group]] for group, field in GROUP_IDS.items()}, "assets": [], "events": [], "omissions": []})

    def save_source(self, group, record):
        name = record[GROUP_IDS[group]] + "-" + record["source_revision"] + ".json"
        path = self.base / name
        source = {k: v for k, v in record.items() if k != "original_payload"}
        data = (json.dumps(source, sort_keys=True, ensure_ascii=False) + "\n").encode()
        path.write_bytes(data)
        record["original_payload"] = {"path": name, "sha256": hashlib.sha256(data).hexdigest()}

    def entry(self):
        return self.bundle["entries"][0]

    def edition(self):
        return self.bundle["editions"][0]

    def report(self, publication=False):
        return validate_edition(self.bundle, "TEST-edition", self.base, publication=publication)

    def assert_blocked(self, code):
        report = self.report()
        self.assertFalse(report["ok"], report)
        self.assertIn(code, [f["code"] for f in report["blockers"]], report)

    def add_asset(self, status="verified", caption=None):
        data = b"TEST ONLY fictional textual asset.\n"
        path = self.base / "asset.txt"
        path.write_bytes(data)
        asset = {"asset_id": "TEST-asset", "original_locator": "asset.txt", "mime_type": "text/plain", "status": status, "sha256": hashlib.sha256(data).hexdigest() if status == "verified" else None, "caption": caption, "test_only": True}
        self.bundle["assets"].append(asset)
        self.entry()["assets"].append(asset["asset_id"])
        self.edition()["assets"].append(asset["asset_id"])
        self.save_source("entries", self.entry())
        return asset

    def add_entry(self, record_id="TEST-entry-two", revision="TEST-r1"):
        record = copy.deepcopy(self.entry())
        record["entry_id"], record["source_revision"] = record_id, revision
        record["assets"], record["relationships"] = [], []
        self.bundle["entries"].append(record)
        self.save_source("entries", record)
        return record

    def link(self, source, target, type="corrects"):
        source["relationships"].append({"type": type, "target_kind": "entry", "target_id": target["entry_id"], "target_revision": target["source_revision"]})
        self.save_source("entries", source)

    def test_incomplete_test_evidence_remains_eligible(self):
        report = self.report()
        self.assertTrue(report["ok"], report)
        self.assertTrue(any(f["code"] == "VE-evidence" for f in report["evidence_gaps"]))
        self.assertIn({"id": "TEST-entry", "revision": "TEST-r1"}, report["eligible"])
        self.assertEqual(report["held"], [])

    def test_verified_captionless_asset_has_nonblocking_gap(self):
        self.add_asset()
        report = self.report()
        self.assertTrue(report["ok"], report)
        self.assertIn("VE-caption", [f["code"] for f in report["evidence_gaps"]])

    def test_pending_reference_holds_source_and_selected_export(self):
        self.add_asset("pending")
        self.assert_blocked("VI-asset")
        self.assertIn({"id": "TEST-entry", "revision": "TEST-r1"}, self.report()["held"])

    def test_explicit_omission_of_pending_record_allows_other_export(self):
        self.add_asset("pending")
        self.edition()["selected"]["entries"] = []
        self.edition()["assets"] = []
        self.edition()["omissions"] = [{"id": "TEST-entry", "revision": "TEST-r1", "reason": "Referenced fictional upload is pending."}]
        self.assertTrue(self.report()["ok"], self.report())
        self.assertEqual(len(self.bundle["entries"]), 1)

    def test_held_revision_requires_disclosed_omission(self):
        self.add_asset("pending")
        self.edition()["selected"]["entries"] = []
        self.edition()["assets"] = []
        self.assert_blocked("VI-edition")

    def test_wrong_asset_hash_is_integrity_failure(self):
        asset = self.add_asset()
        asset["sha256"] = "0" * 64
        self.assert_blocked("VI-asset")

    def test_divergent_asset_locator_alias_cannot_select_other_bytes(self):
        asset = self.add_asset()
        for path in ("other.txt", "../outside.txt", "/private/tmp/outside.txt"):
            with self.subTest(path=path):
                asset["path"] = path
                self.assert_blocked("VI-asset")
                with self.assertRaises(ValueError):
                    asset_locator(asset)

    def test_equal_asset_aliases_and_single_canonical_locator_are_valid(self):
        asset = self.add_asset()
        self.assertEqual(asset_locator(asset), "asset.txt")
        asset["path"] = "asset.txt"
        self.assertEqual(asset_locator(asset), "asset.txt")
        self.assertTrue(self.report()["ok"], self.report())

    def test_relationship_only_asset_requires_frozen_asset_membership(self):
        asset = self.add_asset()
        self.entry()["assets"] = []
        self.entry()["relationships"] = [{"type": "supports", "target_kind": "asset", "target_id": asset["asset_id"]}]
        self.save_source("entries", self.entry())
        self.edition()["assets"] = []
        self.assert_blocked("VI-edition-dependency")

    def test_pending_relationship_asset_target_holds_source(self):
        asset = self.add_asset("pending")
        self.entry()["assets"] = []
        self.entry()["relationships"] = [{"type": "supports", "target_kind": "asset", "target_id": asset["asset_id"]}]
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-link")

    def test_corrupt_image_container_fails_even_with_matching_hash(self):
        asset = self.add_asset()
        asset["mime_type"] = "image/png"
        self.assert_blocked("VI-asset")

    def test_missing_asset_bytes_fail(self):
        self.add_asset()
        (self.base / "asset.txt").unlink()
        self.assert_blocked("VI-asset")

    def test_payload_edit_does_not_pass_source_hash(self):
        self.entry()["body"] = "TEST ONLY silently rewritten body."
        self.assert_blocked("VI-source")

    def test_payload_byte_change_fails_even_if_fields_still_match(self):
        path = self.base / self.entry()["original_payload"]["path"]
        path.write_bytes(path.read_bytes() + b"\n")
        self.assert_blocked("VI-source")

    def test_payload_path_cannot_escape_bundle(self):
        self.entry()["original_payload"]["path"] = "../outside.json"
        self.assert_blocked("VI-source")

    def test_unresolved_author_is_not_evidence_gap(self):
        self.entry()["authors"] = ["TEST-unknown-writer"]
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-author")

    def test_unresolved_primary_issue_blocks(self):
        self.entry()["primary_issue"] = "TEST-unknown-issue"
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-issue")

    def test_edition_must_pin_member_identity(self):
        self.edition()["selected"]["members"] = []
        self.assert_blocked("VI-edition-dependency")

    def test_nonstudent_cannot_be_notebook_substance_writer(self):
        self.bundle["members"][0]["student"] = False
        self.save_source("members", self.bundle["members"][0])
        self.assert_blocked("VI-author")

    def test_future_source_revision_cannot_be_backdated_into_edition(self):
        self.entry()["revision_received_at"] = "2026-10-03T10:00:00+03:00"
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-edition-dependency")

    def test_missing_target_revision_fails(self):
        self.entry()["relationships"] = [{"type": "supports", "target_id": "TEST-entry-two", "target_kind": "entry"}]
        self.add_entry()
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-edition")
        capture = validate_bundle(self.bundle, self.base)
        self.assertIn("VI-link", [f["code"] for f in capture["blockers"]])

    def test_same_revision_self_link_fails(self):
        self.link(self.entry(), self.entry())
        self.assert_blocked("VI-self-link")

    def test_revision_level_correction_cycle_fails(self):
        other = self.add_entry()
        self.link(self.entry(), other)
        self.link(other, self.entry(), "supersedes")
        self.assert_blocked("VI-cycle")

    def test_new_revision_can_correct_same_entry_prior_revision(self):
        older = self.entry()
        newer = self.add_entry("TEST-entry", "TEST-r2")
        newer["revision_received_at"] = "2026-10-02T10:00:00+03:00"
        newer["body"] = "TEST ONLY student correction preserves the earlier record."
        self.link(newer, older)
        self.edition()["selected"]["entries"] = [{"id": "TEST-entry", "revision": "TEST-r2"}]
        self.edition()["omissions"] = [{"id": "TEST-entry", "revision": "TEST-r1", "reason": "Old source retained in the revision history appendix."}]
        report = self.report()
        self.assertTrue(report["ok"], report)
        self.assertEqual(select_records(self.bundle, "TEST-edition")["history_entries"], [older])

    def test_revision_keeps_original_submission_receipt(self):
        newer = self.add_entry("TEST-entry", "TEST-r2")
        newer["submitted_at"] = "2026-10-02T10:00:00+03:00"
        newer["revision_received_at"] = newer["submitted_at"]
        self.save_source("entries", newer)
        self.edition()["selected"]["entries"] = [{"id": "TEST-entry", "revision": "TEST-r2"}]
        self.assert_blocked("VI-receipt")

    def test_receipts_require_zone_and_valid_calendar_date(self):
        for receipt in ("2026-10-01T12:00:00", "2026-02-30T12:00:00+03:00"):
            with self.subTest(receipt=receipt):
                self.entry()["submitted_at"] = receipt
                self.entry()["revision_received_at"] = receipt
                self.save_source("entries", self.entry())
                self.assert_blocked("VI-receipt")

    def test_unknown_zone_instant_remains_eligible(self):
        self.entry()["work_time"] = {"precision": "instant", "reported_label": "Fictional local clock 11:00; zone unknown", "start": "2026-10-01T11:00:00", "end": None, "timezone": None}
        self.save_source("entries", self.entry())
        report = self.report()
        self.assertTrue(report["ok"], report)
        self.assertIn("VE-time-zone", [f["code"] for f in report["evidence_gaps"]])

    def test_date_only_does_not_accept_fabricated_midnight(self):
        self.entry()["work_time"]["start"] = "2026-10-01T00:00:00+03:00"
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-time")

    def test_mixed_time_navigation_is_deterministic_without_changing_labels(self):
        records = []
        def add(name, precision, start, end=None):
            r = copy.deepcopy(self.entry())
            r["entry_id"] = name
            r["work_time"] = {"precision": precision, "reported_label": str(start), "start": start, "end": end, "timezone": None}
            records.append(r)
        add("TEST-zoned-early", "instant", "2026-10-01T11:00:00+03:00")
        add("TEST-date", "date_only", "2026-10-01")
        add("TEST-zoned-later", "instant", "2026-10-01T08:30:00Z")
        add("TEST-zone-unknown", "instant", "2026-10-01T07:00:00")
        add("TEST-range", "range", "2026-10-01", "2026-10-02")
        add("TEST-unknown", "unknown", None)
        add("TEST-end-only", "range", None, "2026-10-01")
        before = copy.deepcopy(records)
        first = order_entries(records)
        second = order_entries(list(reversed(records)))
        self.assertEqual(first, second)
        self.assertEqual(records, before)
        self.assertEqual([r["entry_id"] for r in first[:5]], ["TEST-date", "TEST-range", "TEST-zoned-early", "TEST-zoned-later", "TEST-zone-unknown"])
        self.assertTrue(all(r["work_time"]["start"] is None for r in first[-2:]))

    def test_source_contradiction_review_flag_is_retained(self):
        self.entry()["review_flags"] = [{"code": "VE-conflict", "message": "TEST ONLY source reviewer flagged contrary battery observations."}]
        self.save_source("entries", self.entry())
        report = self.report()
        self.assertTrue(report["ok"], report)
        self.assertIn("VE-conflict", [f["code"] for f in report["evidence_gaps"]])

    def add_event_history(self):
        self.add_asset(caption="TEST ONLY original submitted summary artifact")
        summary = {"summary_id": "TEST-summary", "source_revision": "TEST-r1", "submitted_at": "2026-10-01T12:00:00+03:00", "revision_received_at": "2026-10-01T12:00:00+03:00", "test_only": True, "authors": ["TEST-member"], "summary_type": "season", "body": "TEST ONLY original event A summary words.", "highlights": [{"entry_id": "TEST-entry", "source_revision": "TEST-r1"}]}
        newer = copy.deepcopy(summary)
        newer.update(source_revision="TEST-r2", revision_received_at="2026-10-02T10:00:00+03:00", body="TEST ONLY revised current summary words.")
        self.bundle["summaries"].extend([summary, newer])
        self.save_source("summaries", summary)
        self.save_source("summaries", newer)
        self.edition()["selected"]["summaries"] = [{"id": "TEST-summary", "revision": "TEST-r2"}]
        event = {"event_id": "TEST-event-A", "name": "TEST ONLY fictional event A", "date": "2026-10-01", "summary_snapshots": [{"summary_id": "TEST-summary", "source_revision": "TEST-r1"}], "credit_snapshots": [], "submitted_artifacts": ["TEST-asset"], "recap": {"entry_id": "TEST-entry", "source_revision": "TEST-r1"}, "test_only": True}
        self.bundle["events"].append(event)
        self.edition()["events"] = ["TEST-event-A"]
        return event, summary, newer

    def test_event_uses_old_summary_snapshot_after_current_summary_changes(self):
        event, original, newer = self.add_event_history()
        report = self.report()
        self.assertTrue(report["ok"], report)
        selected = select_records(self.bundle, "TEST-edition")
        self.assertEqual(selected["summaries"], [newer])
        self.assertEqual(selected["history_summaries"], [original])
        self.assertEqual(event["summary_snapshots"][0]["source_revision"], "TEST-r1")

    def test_multiple_current_summaries_of_same_type_fail(self):
        _, _, newer = self.add_event_history()
        duplicate_type = copy.deepcopy(newer)
        duplicate_type["summary_id"] = "TEST-other-current-summary"
        duplicate_type["source_revision"] = "TEST-r1"
        duplicate_type["submitted_at"] = duplicate_type["revision_received_at"]
        self.bundle["summaries"].append(duplicate_type)
        self.save_source("summaries", duplicate_type)
        self.edition()["selected"]["summaries"].append({"id": "TEST-other-current-summary", "revision": "TEST-r1"})
        self.assert_blocked("VI-edition")

    def test_exact_code_reference_must_match_asset_hash_and_edition(self):
        asset = self.add_asset()
        self.entry()["code_reference"] = {"asset_id": "TEST-asset", "sha256": asset["sha256"], "path": "asset.txt", "source_revision": "TEST-code-r1"}
        self.save_source("entries", self.entry())
        self.assertTrue(self.report()["ok"], self.report())
        self.entry()["code_reference"]["sha256"] = "0" * 64
        self.save_source("entries", self.entry())
        self.assert_blocked("VI-code")
        self.entry()["code_reference"]["sha256"] = asset["sha256"]
        self.entry()["assets"] = []
        self.save_source("entries", self.entry())
        self.edition()["assets"] = []
        self.assert_blocked("VI-edition-dependency")

    def test_broken_event_summary_snapshot_revision_fails(self):
        event, _, _ = self.add_event_history()
        event["summary_snapshots"][0]["source_revision"] = "TEST-absent-revision"
        self.assert_blocked("VI-edition")
        self.assertIn("VI-event", [f["code"] for f in validate_bundle(self.bundle, self.base)["blockers"]])

    def test_event_original_artifact_requires_edition_membership(self):
        self.add_event_history()
        self.edition()["assets"] = []
        self.assert_blocked("VI-edition")

    def test_duplicate_revision_is_rejected(self):
        self.bundle["entries"].append(copy.deepcopy(self.entry()))
        self.assert_blocked("VI-duplicate")

    def test_publication_rejects_all_test_fixtures(self):
        report = self.report(publication=True)
        self.assertFalse(report["ok"], report)
        self.assertIn("VP-test-only", [f["code"] for f in report["blockers"]])

    def test_types_are_actual_types_not_prose(self):
        for field, value in (("source_revision", 1), ("authors", "TEST-member"), ("entry_type", ["test"]), ("body", ["TEST words"]), ("submitted_at", [])):
            with self.subTest(field=field):
                record = copy.deepcopy(self.entry())
                self.entry()[field] = value
                self.save_source("entries", self.entry()) if field != "source_revision" else None
                self.assertFalse(self.report()["ok"])
                self.bundle["entries"][0] = record
                self.save_source("entries", record)

    def test_fixtures_and_json_schema(self):
        project = Path(__file__).resolve().parents[1]
        schema = json.loads((project / "schemas/bundle.schema.json").read_text())
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        try:
            from jsonschema import Draft202012Validator, FormatChecker
        except ImportError:
            self.skipTest("jsonschema unavailable; staged stdlib validation still runs")
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        validator.validate(self.bundle)
        invalid = copy.deepcopy(self.bundle)
        invalid["entries"][0]["authors"] = "TEST-member"
        self.assertTrue(list(validator.iter_errors(invalid)))


if __name__ == "__main__":
    unittest.main()
