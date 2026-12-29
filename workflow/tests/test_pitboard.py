"""One authenticated server, one notebook history, and a recoverable Pitboard."""

import base64
import http.client
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from PIL import Image

from notebook_workflow.backup import BackupManager, restore_snapshot
from notebook_workflow.common import json_bytes
from notebook_workflow.pitboard import Pitboard
from notebook_workflow.server import WorkflowServer
from notebook_workflow.stage_pitboard import combine
from notebook_workflow.store import Store


class PitboardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        with patch.dict(os.environ, NOTEBOOK_ADMIN_USERNAME="admin", NOTEBOOK_ADMIN_PASSWORD="fictional-admin",
                        NOTEBOOK_TEAM_USERNAME="team", NOTEBOOK_TEAM_PASSWORD="fictional-team", NOTEBOOK_PUBLIC_ORIGIN=""):
            self.server = WorkflowServer(("127.0.0.1", 0), self.root / "data")
        self.store = self.server.store
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": .01}, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.cookies = {}
        for name in ("team", "admin"):
            self.call("/api/admin/login", {"username": name, "password": "fictional-" + name}, role=name)

    def call(self, path, data=None, *, role="team", status=200, **headers):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=30)
        if role in self.cookies:
            headers["Cookie"] = self.cookies[role]
        method = "GET"
        if isinstance(data, bytes):
            method, headers["Content-Type"] = "PUT", "application/octet-stream"
        elif data is not None:
            method, headers["Content-Type"] = "POST", "application/json"
            data = json_bytes(data)
        try:
            conn.request(method, path, data, headers)
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(response.status, status, body[:300])
            if response.getheader("Set-Cookie"):
                self.cookies[role] = response.getheader("Set-Cookie").split(";", 1)[0]
            if response.getheader("Content-Type").startswith("application/json") and body:
                return json.loads(body)
            return body
        finally:
            conn.close()

    def board(self):
        return self.call("/api/board")["board"]

    def member(self, name="Fictional writer"):
        return self.call("/api/members", {"display_name": name}, role="admin", status=201)["member_id"]

    @staticmethod
    def log(task, rev=0, **options):
        return {"type": "log", "actor": 0, "rev": rev, "p": {
            "id": "test-log", "date": "2025-01-02", "mins": 10, "category": "Test", "task": task,
            "note": "  Two feeds.\n", "why": "  Compare gaps.", "test": "No jams.", "next": "Try again.",
            "checks": [], "files": [], "status": -1, **options}}

    def snapshot(self):
        manager = BackupManager(self.store, self.root / "snapshots")
        self.addCleanup(manager.stop)
        result = manager.run()
        self.assertIsNone(result["error"])
        return self.root / "snapshots" / result["snapshot"]

    def test_authenticated_root_and_profile_authority(self):
        self.assertIn(b"login-form", self.call("/", role=None))
        self.call("/api/board", role=None, status=401)
        self.assertIn(b"const notebookServer=true", self.call("/"))
        self.assertIn(b"app.js", self.call("/notebook"))
        self.assertEqual(self.board()["activeProfiles"], [])
        self.call("/api/board", self.log(""), status=400)
        self.call("/api/members", {"display_name": "Impostor"}, status=403)
        self.member()
        self.assertEqual(self.board()["activeProfiles"], [0])
        fake = {"oai-authenticated-user-email": "owner@notebook.internal", "oai-authenticated-user-id": "admin"}
        for path in ("/api/management", "/api/notebook/export", "/api/recovery"):
            self.call(path, status=403, **fake)
        self.call("/api/previews", {}, status=403)
        self.call("/api/file/" + "a"*24, b"test", status=403, Origin="https://example.invalid")
        self.call("/api/board", {"type": "settings", "actor": 0, "rev": 1, "p": {}}, status=403)
        self.call("/api/board", {"type": "feedback", "actor": 0, "rev": 1,
                                 "p": {"member": 0, "note": "private coaching"}}, role="admin")
        self.assertNotIn("private coaching", json.dumps(self.board()))
        self.assertNotIn("private coaching", json.dumps(self.call("/api/notebook/export", role="admin")))
        self.assertEqual(len(self.store.state()["members"]), 1)

    def test_device_boundary_and_profile(self):
        self.server.devices = True
        self.member()
        self.member("Fictional second writer")
        self.assertNotIn(b"login-form", self.call("/", role=None))
        page = self.call("/admin", role=None)
        self.assertIn(b"Admin sign-in", page)
        self.assertIn(b'aria-label="Show password"', page)
        self.assertIn(b"/access.css", page)
        self.assertIn(b".hero", self.call("/access.css", role=None))
        self.assertTrue(self.call("/pitboard-robot.png", role=None).startswith(b"\x89PNG"))
        self.call("/api/file/" + "a"*24, role=None, status=401)
        self.call("/api/admin/login", {"username": "team", "password": "fictional-team"}, role=None, status=401)
        self.call("/api/devices/invite", {}, role=None, status=403)
        invite = self.call("/api/devices/invite", {}, role="admin")
        self.call("/api/devices/enroll", invite, role="browser", Origin="https://example.org", status=403)
        self.call("/api/devices/enroll", invite, role="browser")
        self.call("/api/devices/enroll", invite, role="copy", status=403)
        page = self.call("/", role="browser")
        self.assertIn(b"deviceNavigation(links,archive,logout)", page)
        self.assertIn(b"X-Pitboard-Profile", page)
        for path in ("/api/agent-index", "/api/state", "/api/management", "/api/notebook/export",
                     "/api/backups", "/api/recovery", "/notebook", "/artifacts/job/source-bundle.json"):
            self.call(path, role="browser", status=403)
        for path in ("/api/members", "/api/editions", "/api/devices/invite", "/api/devices/revoke",
                     "/api/entries/example/corrections", "/api/backups"):
            self.call(path, {}, role="browser", status=403)
        upload = "/api/file/" + "b"*24
        self.call(upload, b"step", role="browser", status=403)
        self.call(upload, b"MZdemo", role="browser", status=400, **{"X-Pitboard-Profile": "0"})
        self.call("/api/board", self.log("", files=[{"name": "sample.lnk"}]), role="browser", status=400)
        self.call(upload, b"step", role="browser", **{"X-Pitboard-Profile": "0"})
        log = self.log("", self.call("/api/board", role="browser")["board"]["rev"])
        self.call("/api/board", {**log, "actor": None}, role="browser", status=400)
        self.call("/api/board", log, role="browser")
        self.call("/api/board", log, role="browser")
        edit = {"type": "correctLog", "actor": 1, "rev": log["rev"] + 1,
                "p": {**log["p"], "note": "Corrected", "reason": "Typo"}}
        self.call("/api/board", edit, role="browser", status=400)
        self.call("/api/board", {**edit, "actor": 0}, role="browser")
        self.assertEqual(len(self.store.state()["entries"]), 1)
        import time
        self.server.traffic["actions"].append((time.monotonic(), 180))
        self.call("/api/board", log, role="browser", status=429)
        self.call("/api/devices/revoke", {}, role="admin")
        self.call("/api/board", role="browser", status=401)

    def test_only_shared_links_reach_the_student_browser(self):
        config = self.root / "private.json"
        config.write_bytes(json_bytes({"links": {"folder": "https://example.test/shared"},
                                      "management": {"availability": [["Example", "Private schedule"]]}}))
        with patch.dict(os.environ, NOTEBOOK_PITBOARD_SETTINGS=str(config)):
            page = self.call("/")
            self.assertIn(b"https://example.test/shared", page)
            self.assertNotIn(b"Private schedule", page)
            self.assertNotIn(b"Private schedule", self.call("/", role="admin"))
            self.call("/api/management", status=403)
            self.assertEqual(self.call("/api/management", role="admin")["availability"], [["Example", "Private schedule"]])

    def test_entry_retry_correction_backup_and_restore(self):
        member = self.member()
        issue = self.store.create_issue({"member_id": member, "title": "Fictional intake", "purpose": "Check feed."})
        task = issue["issue_id"]
        self.assertEqual(self.board()["tasks"][0]["id"], task)
        data = BytesIO()
        Image.new("RGB", (12, 14), "red").save(data, format="HEIF")
        files = []
        for key, name, content, image in (("a"*24, "intake.heic", data.getvalue(), True),
                                           ("b"*24, "shim.step", b"ISO-10303-21;", False)):
            self.call("/api/file/" + key, content)
            files.append({"id": key, "name": name, "size": len(content), "image": image, "caption": name})
        log = self.log(task, files=files)
        self.call("/api/board", log)
        self.call("/api/board", log)
        self.call("/api/board", self.log(task, id="stale"), status=409)
        self.assertEqual(self.call("/api/file/" + "a"*24), data.getvalue())
        self.assertTrue(self.call("/api/file/" + "a"*24 + "/preview").startswith(b"\xff\xd8"))
        entries = self.call("/api/agent-index", role="admin")["issues"][0]["entries"]
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["body"], log["p"]["note"])
        self.assertEqual(entry["decision_basis"], log["p"]["why"])
        self.assertEqual(entry["authors"][0]["id"], member)
        self.assertEqual(entry["pitboard"]["next_step"], "Try again.")
        self.assertEqual(entry["submitted_at"], self.board()["logs"][0]["at"])
        self.assertEqual([a["mime_type"] for a in entry["attachments"]], ["image/heic", "model/step"])
        frozen = self.call("/api/notebook/export", role="admin")
        self.call("/api/board", {"type": "correctLog", "actor": 0, "rev": 1,
                                 "p": {**log["p"], "note": "Three feeds.", "reason": "Missed one."}})
        self.call("/api/board", {"type": "deleteTask", "actor": 0, "rev": 2, "p": {"id": task}}, role="admin")
        self.assertEqual(len(self.store.history(entry["id"])["revisions"]), 2)
        snapshot = self.snapshot()
        self.assertTrue((snapshot / "issues" / task / "entries" / entry["id"] / "entry.yaml").is_file())
        restore_snapshot(snapshot, self.root / "recovered")
        recovered = Store(self.root / "recovered")
        self.assertEqual(self.store.agent_index(), recovered.agent_index())
        host = Pitboard(recovered)
        self.addCleanup(host.close)
        result = host.request("GET", frozen["attachments"][0]["url"], b"", "", "admin")
        self.assertEqual(base64.b64decode(result["body"]), data.getvalue())
        result = host.request("GET", "/api/board", b"", "", "student")
        self.assertEqual(json.loads(base64.b64decode(result["body"]))["board"], self.board())

    def test_standalone_upload_retains_context_without_inventing_an_entry(self):
        member = self.member()
        task = self.store.create_issue({"member_id": member, "title": "Fictional", "purpose": "Demo"})["issue_id"]
        key = "f"*24
        self.call("/api/file/" + key, b"original")
        action = self.log(task, files=[{"id": key, "name": "shim.stl", "size": 8, "image": False}])
        action["type"] = "file"
        self.call("/api/board", action)
        index = self.call("/api/agent-index", role="admin")
        self.assertEqual(index["issues"][0]["entries"], [])
        file, = index["standalone_files"]
        self.assertEqual(file["pitboard"]["issue_id"], task)
        self.assertEqual(self.call(file["url"]), b"original")

    def test_bad_photo_rolls_back_board_and_notebook(self):
        self.member()
        key = "d"*24
        self.call("/api/file/" + key, b"bad")
        before = self.board()
        self.call("/api/board", self.log("", files=[{"id": key, "size": 3, "name": "fake.png", "image": True}]), status=400)
        self.assertEqual(self.board(), before)
        self.assertEqual(self.store.state()["issues"], [])
        self.call("/api/board", self.log(""))
        self.assertEqual(len(self.store.state()["entries"]), 1)

    def test_archive_edits_sync_and_do_not_overwrite_newer_writing(self):
        writer = self.member()
        self.board()
        issue = self.store.create_issue({"member_id": writer, "title": "Earlier task", "purpose": "Fictional"})
        fields = {"member_id": writer, "primary_issue": issue["issue_id"], "title": "Entry", "body": "Our entry",
                  "entry_type": "decision", "work_date": None, "time_label": "Unknown"}
        original = self.store.create_entry(fields)["entry"]
        board = self.board()
        self.assertTrue(board["logs"][0]["date_unknown"])
        self.store.correct_entry(original["entry_id"], {**fields, "body": "Revised", "reason": "Fix",
                                                       "expected_revision": original["source_revision"]})
        self.call("/api/board", self.log("", board["rev"]), status=409)
        self.assertEqual(self.board()["logs"][0]["note"], "Revised")
        self.assertEqual(len(self.store.history(original["entry_id"])["revisions"]), 2)
        self.assertEqual(self.call("/api/notebook/export", role="admin")["issues"][0]["entries"][0]["content"]["note"], "Revised")

    def test_portable_import_preserves_existing_writers_and_rejects_overlay(self):
        writer = self.member()
        issue = self.store.create_issue({"member_id": writer, "title": "Earlier task", "purpose": "Fictional"})
        self.store.create_entry({"primary_issue": issue["issue_id"], "member_id": writer, "body": "Prior entry",
                                 "entry_type": "update", "title": "Entry", "work_date": "2025-01-01"})
        with self.store.connection() as db:
            seed = self.server.pitboard._execute(db, {"type": "seed"})["seed"]
        seed.update(names=[f"Writer {n}" for n in range(10)], tasks=[], logs=[
            {**self.log("")["p"], "actor": 0, "at": "2025-01-02T12:00:00Z"}])
        source = self.root / "portable.json"
        source.write_bytes(json_bytes({"version": 2, "board": seed, "attachments": {}, "catImages": {}}))
        with self.assertRaisesRegex(ValueError, "Map each"):
            combine(self.store, source, {})
        with self.assertRaisesRegex(ValueError, "referenced writer"):
            combine(self.store, source, {"Fictional writer": None})
        unused = self.member("Unused roster slot")
        report = combine(self.store, source, {"Fictional writer": "Writer 0", "Unused roster slot": None})
        self.assertEqual(len(self.store.state()["members"]), 11)
        self.assertIn(unused, {m["member_id"] for m in self.store.state()["members"]})
        self.assertEqual(self.board()["activeProfiles"], list(range(10)))
        self.call("/api/issues", {"member_id": unused, "title": "Wrong slot", "purpose": "Test"}, status=409)
        self.assertEqual(report["total_entries"], 2)
        self.assertEqual(len(self.board()["logs"]), 2)
        self.assertTrue(all(e["authors"] == [writer] for e in self.store.state()["entries"]))
        with self.assertRaisesRegex(ValueError, "overlay"):
            combine(self.store, source, {})
