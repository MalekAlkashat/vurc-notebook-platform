"""Fictional team-mode HTTP/PDF/backup acceptance in a new disposable directory.

An optional --public-url exercises an existing tunnel pointing at --port.
Never point --output at a live notebook. Credentials come from the environment.
"""

import argparse
import base64
from http.cookiejar import CookieJar
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPCookieProcessor, Request

from pypdf import PdfReader

from notebook_workflow.backup import file_hash, restore_snapshot, verify_snapshot
from notebook_workflow.identity import initialize
from notebook_workflow.store import Store

REPO = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--port", type=int, default=6768)
    parser.add_argument("--public-url")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    data, backups = output / "data", output / "backups"
    initialize(data, "team", "SPARC", "SPARC")
    Store(data)
    url = args.public_url.rstrip("/") if args.public_url else f"http://127.0.0.1:{args.port}"
    process = None
    log = (output / "server.log").open("w", encoding="utf-8")
    results = []

    def client():
        return build_opener(HTTPCookieProcessor(CookieJar()))

    def request(opener, path, body=None, expected=200, raw=False):
        headers = {"Origin": url, "User-Agent": "SPARC-Notebook-Verification/1.0"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = Request(url + path, data=json.dumps(body).encode() if body is not None else None, headers=headers)
        try:
            response = opener.open(req, timeout=20)
        except HTTPError as exc:
            response = exc
        content = response.read()
        if response.status != expected:
            raise AssertionError(f"{path}: HTTP {response.status}, expected {expected}: {content[:400]!r}")
        return content if raw else json.loads(content)

    def start(code):
        nonlocal process
        env = os.environ.copy()
        env.update(PYTHONPATH=str(code / "workflow") + os.pathsep + str(code / "notebook-renderer-poc") + os.pathsep + str(REPO / "notebook-renderer-poc/.deps"),
                   NOTEBOOK_MODE="team", NOTEBOOK_TEAM_ID="SPARC", NOTEBOOK_TEAM_NAME="SPARC")
        process = subprocess.Popen([sys.executable, "-m", "notebook_workflow", "--data-dir", str(data), "--port", str(args.port),
                                    "--backup-dir", str(backups)], cwd=code, env=env, stdout=log, stderr=log,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        last_error = "No response"
        for _ in range(60):
            if process.poll() is not None:
                raise AssertionError("Verification server exited; inspect its log.")
            try:
                page = request(client(), "/", raw=True)
                if b'login-form' in page:
                    return
            except (URLError, TimeoutError, AssertionError) as exc:
                last_error = str(exc)
                time.sleep(0.5)
        raise AssertionError("Verification server did not become ready: " + last_error)

    def stop():
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=20)

    def login(role):
        opener = client()
        prefix = "NOTEBOOK_ADMIN_" if role == "admin" else "NOTEBOOK_TEAM_"
        result = request(opener, "/api/admin/login", {"username": os.environ[prefix + "USERNAME"], "password": os.environ[prefix + "PASSWORD"]})
        assert result["role"] == role
        return opener

    def wait_job(admin, job):
        for _ in range(120):
            result = request(admin, "/api/jobs/" + job["job_id"])
            if result["status"] == "complete":
                return result
            if result["status"] == "failed":
                raise AssertionError(result["error"])
            time.sleep(1)
        raise AssertionError("PDF job timed out.")

    def wait_backup(admin):
        for _ in range(120):
            state = request(admin, "/api/backups")
            if state["error"]:
                raise AssertionError(state["error"])
            if not state["busy"] and state["snapshot"]:
                return backups / state["snapshot"]
            time.sleep(0.5)
        raise AssertionError("Backup timed out.")

    try:
        start(REPO)
        anonymous = client()
        request(anonymous, "/api/state", expected=401)
        admin, student = login("admin"), login("student")
        member = request(admin, "/api/members", {"display_name": "Fictional software verification writer"}, 201)["member_id"]
        request(student, "/api/members", {"display_name": "Must be denied"}, 403)
        request(student, "/api/backups", expected=403)
        request(student, "/api/backups", {}, 403)
        issue = request(student, "/api/issues", {"member_id": member, "title": "Fictional software verification",
                        "purpose": "Disposable acceptance records, not SPARC engineering evidence."}, 201)["issue_id"]
        original = b"// Fictional software fixture\r\nint fixture = 1;\r\n"
        asset = request(student, "/api/assets", {"member_id": member, "filename": "fixture.cpp", "caption": "Fictional code sample",
                        "content_base64": base64.b64encode(original).decode()}, 201)
        fields = {"member_id": member, "primary_issue": issue, "title": "Fictional fixture entry", "entry_type": "update",
                  "body": "Fictional software verification only. This paragraph checks that supplied writing is retained exactly.",
                  "work_date": "2026-11-20", "time_label": "20 November 2026", "assets": [asset["asset_id"]]}
        entry = request(student, "/api/entries", fields, 201)["entry"]
        request(student, "/api/captures", {"request_id": "fictionalinbox", "member_id": member, "primary_issue": None,
                "body": "Fictional unfiled note retained for later filing.", "work_date": None, "time_label": "Unknown", "assets": []}, 201)
        assert b"const notebookServer=true" in request(student, "/", raw=True)
        board = request(student, "/api/board")["board"]
        assert board["logs"][0]["note"] == fields["body"]
        request(student, "/api/board", {"type": "log", "actor": 0, "rev": board["rev"], "p": {
            "id": "fictional", "task": "", "date": "2025-01-02", "mins": 5, "category": "Build",
            "note": "Fictional board entry.", "why": "", "next": "", "test": "", "checks": [], "files": [], "status": -1}})
        request(student, "/api/agent-index", expected=403)
        assert request(admin, "/api/agent-index")["issues"][-1]["entries"][0]["body"] == "Fictional board entry."
        results.append("Pitboard and archive share entries and the agent index")
        assert not entry["test_only"] and not entry["entry_id"].startswith("TEST-")
        request(anonymous, asset["url"], expected=401)
        assert request(student, asset["url"], raw=True) == original
        request(student, "/api/previews", {}, 403)
        results.append("Public/local sign-in, student capture, original upload bytes, and role restrictions")
        edition_a = wait_job(admin, request(admin, "/api/editions", {"label": "Fictional acceptance A"}, 202))
        bytes_a = request(admin, edition_a["pdf_url"], raw=True)
        text_a = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(bytes_a)).pages)
        assert "SPARC" in text_a and "TEST ONLY" not in text_a
        corrected = request(student, "/api/entries/" + entry["entry_id"] + "/corrections", {**fields, "body": "Fictional corrected observation, retained as a new revision.",
                            "expected_revision": entry["source_revision"], "reason": "Exercise correction history."}, 201)["entry"]
        request(student, "/api/entries/" + entry["entry_id"] + "/corrections", {**fields, "expected_revision": entry["source_revision"], "reason": "Stale"}, 409)
        request(student, "/api/syntheses", {"member_id": member, "issue_id": issue, "title": "Fictional verification synthesis",
                "body": "Fictional student-written summary for software verification.", "authorship": "student_written",
                "sources": [{"entry_id": entry["entry_id"], "source_revision": corrected["source_revision"]}]}, 201)
        preview = wait_job(admin, request(admin, "/api/previews", {}, 202))
        draft_text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(request(admin, preview["pdf_url"], raw=True))).pages)
        assert "WORKING DRAFT" in draft_text
        edition_b = wait_job(admin, request(admin, "/api/editions", {"label": "Fictional acceptance B"}, 202))
        assert request(admin, edition_a["pdf_url"], raw=True) == bytes_a
        request(admin, "/api/backups", {}, 202)
        snapshot = wait_backup(admin)
        manifest = verify_snapshot(snapshot)
        results.append("SPARC PDF, draft and synthesis output, stale-edit rejection, and unchanged edition A after B")
        restored = output / "restored"
        restore_snapshot(snapshot, restored, active_dir=data)
        recovered = Store(restored)
        assert len(recovered.history(entry["entry_id"])["revisions"]) == 2
        assert len(recovered.state()["inbox"]) == 1
        assert recovered.asset_file(asset["asset_id"])[0].read_bytes() == original
        for name in manifest["restore_files"]:
            # Store startup is allowed to checkpoint/rewrite SQLite; frozen artifacts and sources must remain exact.
            if name != "workflow.sqlite3":
                assert file_hash(restored / name) == manifest["files"][name]
        results.append("Verified backup and restore preserve revision history, original bytes, and completed edition artifacts")
        board = request(student, "/api/board")["board"]
        assert board["logs"][0]["note"] == corrected["body"]
        before = request(student, "/api/state")
        stop()
        release = output / "updated-code"
        for relative in ("workflow/notebook_workflow", "workflow/static", "notebook-renderer-poc/notebook_poc",
                         "notebook-renderer-poc/fonts", "notebook-renderer-poc/schemas"):
            shutil.copytree(REPO / relative, release / relative, ignore=shutil.ignore_patterns("__pycache__"))
        for relative in ("pitboard/scripts/server-bridge.mjs", "pitboard/source/override.png", "pitboard/worker/index.js", "pitboard/package.json"):
            (release / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / relative, release / relative)
        start(release)
        student = login("student")
        assert request(student, "/api/board")["board"] == board
        after = request(student, "/api/state")
        assert before["entries"] == after["entries"] and before["assets"] == after["assets"]
        assert request(student, edition_a["pdf_url"], raw=True) == bytes_a
        request(student, "/api/admin/logout", {})
        request(student, "/api/state", expected=401)
        results.append("Restart from a separate code directory preserves data and edition bytes; sign-out revokes access")
        (output / "acceptance.json").write_text(json.dumps({"ok": True, "url": url, "checks": results,
                    "edition_a": edition_a["job_id"], "edition_b": edition_b["job_id"], "snapshot": snapshot.name}, indent=2), encoding="utf-8")
        print(json.dumps({"ok": True, "checks": results, "output": str(output)}), flush=True)
    finally:
        stop()
        log.close()


if __name__ == "__main__":
    main()
