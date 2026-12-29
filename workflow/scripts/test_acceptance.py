#!/usr/bin/env python3
"""Exercise source capture and frozen editions through a real local HTTP server."""

from __future__ import annotations

import argparse
import base64
from datetime import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import sys
import time
import zlib


PROJECT = Path(__file__).resolve().parents[1]
RENDERER = PROJECT.parent / "notebook-renderer-poc"


def digest(value):
    return hashlib.sha256(value).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def png_bytes():
    def chunk(kind, value):
        return struct.pack(">I", len(value)) + kind + value + struct.pack(">I", zlib.crc32(kind + value) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\x31\x56\x6a"))
            + chunk(b"IEND", b""))


class Server:
    def __init__(self, output):
        self.output = output
        self.process = None
        self.log = None
        self.port = None
        self.starts = 0
        self.cookie = None

    def start(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.starts += 1
        self.log = (self.output / f"server-{self.starts}.log").open("wb")
        self.cookie = None
        environment = os.environ.copy()
        credentials = {"username": "test-admin", "password": "test-only-publishing-password"}
        student = {"username": "test-student", "password": "test-only-team-password"}
        environment["NOTEBOOK_TEAM_USERNAME"] = student["username"]
        environment["NOTEBOOK_TEAM_PASSWORD"] = student["password"]
        environment["NOTEBOOK_ADMIN_USERNAME"] = credentials["username"]
        environment["NOTEBOOK_ADMIN_PASSWORD"] = credentials["password"]
        environment["PYTHONPATH"] = os.pathsep.join([
            str(PROJECT), str(RENDERER), str(RENDERER / ".deps"),
            environment.get("PYTHONPATH", ""),
        ])
        environment.setdefault("NOTEBOOK_TECTONIC", str(RENDERER / ".runtime/bin/tectonic"))
        environment.setdefault("TECTONIC_CACHE_DIR", str(RENDERER / ".runtime/cache"))
        environment.setdefault("XDG_CONFIG_HOME", str(RENDERER / ".runtime/config"))
        self.process = subprocess.Popen([
            sys.executable, "-m", "notebook_workflow", "--port", str(self.port),
            "--data-dir", str(self.output / "data"),
        ], cwd=PROJECT, env=environment, stdout=self.log, stderr=subprocess.STDOUT,
            start_new_session=True)
        deadline = time.monotonic() + 30
        last_error = None
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                self.log.flush()
                raise AssertionError(f"Server exited during startup; see {self.log.name}")
            try:
                status, value, _ = self.request("GET", "/api/state")
                if status == 401:
                    code, _, headers = self.request("POST", "/api/admin/login", student)
                    require(code == 200, "Team login failed")
                    self.cookie = headers["set-cookie"].split(";", 1)[0]
                    value = self.json("GET", "/api/state")
                    for endpoint in ("/api/previews", "/api/editions"):
                        self.json("POST", endpoint, {"member_id": "not-an-admin", "label": "Rejected"}, expected=403)
                    self.json("POST", "/api/members", {"display_name": "Unauthorized name"}, expected=403)
                    self.json("POST", "/api/captures", {"body": "Unsigned entry", "request_id": "unsigned"}, expected=400)
                    self.json("POST", "/api/admin/login", {**credentials, "password": "wrong"}, expected=401)
                    code, _, headers = self.request("POST", "/api/admin/login", credentials)
                    require(code == 200 and "httponly" in headers.get("set-cookie", "").lower(), "Admin session cookie missing")
                    self.cookie = headers["set-cookie"].split(";", 1)[0]
                    return value
            except (OSError, http.client.HTTPException) as exc:
                last_error = str(exc)
            time.sleep(.05)
        raise AssertionError("Server did not become ready: " + str(last_error))

    def stop(self, *, interrupt=False):
        if self.process is not None and self.process.poll() is None:
            if interrupt:
                os.killpg(self.process.pid, signal.SIGKILL)
            else:
                self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=8)
        if self.log:
            self.log.close()
        self.process = None
        self.log = None

    def request(self, method, path, data=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        supplied = {"Content-Type": "application/json"} if data is not None else {}
        if self.cookie:
            supplied["Cookie"] = self.cookie
        supplied.update(headers or {})
        body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
        try:
            connection.request(method, path, body=body, headers=supplied)
            response = connection.getresponse()
            content = response.read()
            returned_headers = {key.lower(): value for key, value in response.getheaders()}
            if returned_headers.get("content-type", "").startswith("application/json"):
                content = json.loads(content)
            return response.status, content, returned_headers
        finally:
            connection.close()

    def json(self, method, path, data=None, expected=200):
        status, value, _ = self.request(method, path, data)
        if status != expected:
            raise AssertionError(f"{method} {path}: expected {expected}, got {status}: {value!r}")
        if not isinstance(value, dict):
            raise AssertionError(f"{method} {path}: response is not a JSON object")
        return value

    def wait_job(self, job_id, *, target="complete", timeout=150):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            value = self.json("GET", "/api/jobs/" + job_id)
            if value.get("status") == target:
                return value
            if value.get("status") == "failed":
                raise AssertionError("Render job failed: " + str(value.get("error")))
            if value.get("status") == "complete" and target != "complete":
                raise AssertionError("Job completed before the interrupt test could observe running")
            time.sleep(.015 if target == "running" else .1)
        raise AssertionError(f"Job did not reach {target}: {job_id}")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def run(output):
    if output.exists():
        raise FileExistsError("Choose a new output directory; acceptance evidence is retained.")
    output.mkdir(parents=True)
    server = Server(output)
    evidence = {
        "test_only": True, "interface": "real HTTP server", "checks": [], "skips": 0,
        "visual_review": "NOT RUN: requires browser and PDF page inspection separately.",
        "started_at": datetime.now().astimezone().isoformat(), "artifacts": {},
    }

    def passed(name, details=None):
        evidence["checks"].append({"id": name, "result": "PASS", "details": details or {}})
        write_json(output / "acceptance.json", evidence)
        print("PASS " + name, flush=True)

    def artifact(job, field):
        status, value, _ = server.request("GET", job[field])
        require(status == 200, f"Artifact {field} did not open: {status}")
        return value

    def save_artifacts(job, prefix):
        pdf = artifact(job, "pdf_url")
        require(isinstance(pdf, bytes) and pdf.startswith(b"%PDF-"), "PDF endpoint did not return PDF bytes")
        bundle = artifact(job, "bundle_url")
        manifest = artifact(job, "manifest_url")
        require(isinstance(bundle, dict) and isinstance(manifest, dict), "Snapshot artifacts are not JSON")
        sys.path.insert(0, str(RENDERER / ".deps"))
        from jsonschema import Draft202012Validator, FormatChecker
        schema = json.loads((RENDERER / "schemas/bundle.schema.json").read_text())
        schema_errors = list(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(bundle))
        require(not schema_errors, "Exported source bundle violates its executable schema: "
                + "; ".join(error.message for error in schema_errors[:3]))
        require(digest(pdf) == job["pdf_sha256"], "Completed job PDF hash is wrong")
        (output / f"{prefix}.pdf").write_bytes(pdf)
        write_json(output / f"{prefix}-source-bundle.json", bundle)
        write_json(output / f"{prefix}-manifest.json", manifest)
        evidence["artifacts"][prefix] = {
            "pdf": str(output / f"{prefix}.pdf"), "sha256": digest(pdf),
            "bundle": str(output / f"{prefix}-source-bundle.json"), "job_id": job["job_id"],
            "json_schema": "PASS, including receipt formats",
        }
        return pdf, bundle, manifest

    try:
        state = server.start()
        require(state.get("runtime_ready") is True, "Local LaTeX runtime is not ready")
        require(not state["members"] and not state["entries"] and not state["editions"], "A new data directory was not empty")
        member_name = "  TEST ONLY Student A  "
        member = server.json("POST", "/api/members", {"display_name": member_name}, expected=201)
        require(member["display_name"] == member_name, "Entered student name was rewritten")
        member_id = member["member_id"]
        empty = server.json("POST", "/api/previews", {"member_id": member_id}, expected=400)
        require(bool(empty.get("error")), "Empty preview lacked useful feedback")
        passed("HTTP-EMPTY-STATE-AND-PREVIEW")

        issue = server.json("POST", "/api/issues", {
            "member_id": member_id, "title": "TEST ONLY Intake repeatability",
            "purpose": "  TEST ONLY Compare the repeated measurements.\n",
        }, expected=201)
        require(issue["purpose"] == "  TEST ONLY Compare the repeated measurements.\n", "Issue purpose was rewritten")
        require(issue["authors"] == [member_id], "Issue attribution does not match the declared writer")

        photo = png_bytes()
        caption = "  TEST ONLY Original photograph caption & note.  "
        upload = server.json("POST", "/api/assets", {
            "member_id": member_id, "filename": "original-photo.png", "caption": caption,
            "content_base64": base64.b64encode(photo).decode(),
        }, expected=201)
        require(upload["sha256"] == digest(photo), "Original upload hash changed")
        require(upload["caption"] == caption, "Supplied caption was rewritten")
        status, retained_photo, _ = server.request("GET", upload["url"])
        require(status == 200 and retained_photo == photo, "Upload download did not preserve exact original bytes")
        passed("HTTP-ORIGINAL-UPLOAD-BYTES", {"sha256": digest(photo)})

        body_r1 = "\n  TEST ONLY We recorded 3 trials & kept the original observation.\n\\input{secret} <script>sample</script> $x_1$ # literal.\n  "
        entry_fields = {
            "member_id": member_id, "primary_issue": issue["issue_id"],
            "title": "  TEST ONLY Intake trial  ", "entry_type": "test", "body": body_r1,
            "work_date": None, "time_label": "TEST ONLY Exact work date not recalled",
            "assets": [upload["asset_id"]],
        }
        captured = server.json("POST", "/api/entries", entry_fields, expected=201)
        entry_r1 = captured["entry"]
        entry_id = entry_r1["entry_id"]
        require(entry_r1["body"] == body_r1 and entry_r1["title"] == entry_fields["title"], "Entry writing was rewritten")
        require(entry_r1["authors"] == [member_id], "Entry writer was invented or lost")
        require(entry_r1["submitted_at"] == entry_r1["revision_received_at"], "Initial receipt pair differs")
        require(entry_r1["work_time"]["precision"] == "unknown" and entry_r1["work_time"]["start"] is None,
                "Unknown work date was converted to a known instant")
        require(entry_r1["work_time"]["reported_label"] == entry_fields["time_label"], "Student time label was rewritten")
        require(captured["validation"]["ok"] and captured["validation"]["evidence_gaps"], "Missing test detail did not remain eligible with review questions")
        raw_entry = (output / "data" / entry_r1["capture_request"]["path"]).read_bytes()
        expected_request = json.dumps(entry_fields, ensure_ascii=False).encode("utf-8")
        require(raw_entry == expected_request and digest(raw_entry) == entry_r1["capture_request"]["sha256"],
                "Original HTTP submission bytes were not retained exactly")
        source_entry = json.loads((output / "data" / entry_r1["original_payload"]["path"]).read_bytes())
        require(source_entry["body"] == body_r1, "Immutable source envelope changed student writing")
        passed("HTTP-VERBATIM-CAPTURE-AND-EVIDENCE-GAPS", {"original_receipt": entry_r1["submitted_at"]})

        preview_request = server.json("POST", "/api/previews", {"member_id": member_id}, expected=202)
        preview = server.wait_job(preview_request["job_id"])
        require(preview["kind"] == "preview", "Preview job was presented as an edition")
        preview_pdf, preview_bundle, _ = save_artifacts(preview, "preview")
        sys.path.insert(0, str(RENDERER / ".deps"))
        from pypdf import PdfReader
        preview_text = "\n".join(page.extract_text() or "" for page in PdfReader(output / "preview.pdf").pages)
        normalized_preview = "".join(preview_text.split())
        require("Fictionalrecordsforasoftwarerenderingexperiment" not in normalized_preview,
                "Workflow output falsely labels captured student wording fictional")
        require("FICTIONALFIXTURES" not in normalized_preview, "Workflow page headers falsely label captured writing fictional")
        require("Sourcewordingwassuppliedthroughthecaptureinterface" in normalized_preview,
                "Workflow output lacks the capture provenance notice")
        require(not server.json("GET", "/api/state")["editions"], "A preview created a frozen edition")
        require(not preview_bundle["summaries"], "Preview synthesized student summary prose")
        passed("HTTP-PREVIEW-DISTINCT-FROM-EDITION", {"sha256": digest(preview_pdf)})

        request_a = server.json("POST", "/api/editions", {"member_id": member_id, "label": "TEST ONLY Edition A"}, expected=202)
        edition_a = server.wait_job(request_a["job_id"])
        pdf_a, bundle_a, manifest_a = save_artifacts(edition_a, "edition-a")
        canonical_a = bundle_a["editions"][0]["selected"]["entries"]
        require(canonical_a == [{"id": entry_id, "revision": entry_r1["source_revision"]}], "Edition A did not pin its selected source revision")
        retained_r1 = next(row for row in bundle_a["entries"] if row["source_revision"] == entry_r1["source_revision"])
        require(retained_r1["body"] == body_r1, "Frozen source bundle changed the original writing")
        require(manifest_a["frozen"] is True and not bundle_a["summaries"], "Edition did not freeze inputs or invented summaries")
        frozen_request_hashes = manifest_a["workflow"]["capture_request_files"]
        require(frozen_request_hashes.get(entry_r1["capture_request"]["path"]) == digest(expected_request),
                "Frozen edition did not pin exact original HTTP request evidence")
        passed("HTTP-FREEZE-A-PINS-ORIGINAL", {"sha256": digest(pdf_a)})

        reason_r2 = "  TEST ONLY Corrected the recorded count from 3 to 4; preserve the earlier version.  "
        body_r2 = "\n  TEST ONLY We recorded 4 trials after checking the original notes.\n  "
        correction = {
            **entry_fields, "expected_revision": entry_r1["source_revision"], "reason": reason_r2,
            "body": body_r2, "assets": [], "work_date": "2026-10-11", "time_label": "TEST ONLY 11 October, time unknown",
        }
        correction.pop("primary_issue")
        corrected = server.json("POST", f"/api/entries/{entry_id}/corrections", correction, expected=201)
        entry_r2 = corrected["entry"]
        require(entry_r2["body"] == body_r2 and entry_r2["correction_reason"] == reason_r2, "Correction substance/reason was rewritten")
        require(entry_r2["submitted_at"] == entry_r1["submitted_at"], "Correction changed the immutable original receipt")
        require(datetime.fromisoformat(entry_r2["revision_received_at"]) > datetime.fromisoformat(entry_r1["revision_received_at"]), "Correction did not record a new revision receipt")
        require(any(link.get("type") == "corrects" and link.get("target_id") == entry_id
                    and link.get("target_revision") == entry_r1["source_revision"] for link in entry_r2["relationships"]),
                "Correction does not pin the earlier source revision")
        require(entry_r2["assets"] == [], "Explicit removal did not clear current attachment references")
        require(entry_r2["work_time"]["precision"] == "date_only" and entry_r2["work_time"]["start"] == "2026-10-11", "Date-only correction invented a clock")
        stale = server.json("POST", f"/api/entries/{entry_id}/corrections", correction, expected=409)
        require(bool(stale.get("error")), "Stale correction lacked conflict feedback")
        require(len(server.json("GET", f"/api/entries/{entry_id}/history")["revisions"]) == 2, "Rejected stale correction created a revision")
        passed("HTTP-CORRECTION-RECEIPTS-AND-STALE-CONFLICT")

        request_b = server.json("POST", "/api/editions", {"member_id": member_id, "label": "TEST ONLY Edition B"}, expected=202)
        correction_r3 = {
            **correction, "expected_revision": entry_r2["source_revision"],
            "body": "TEST ONLY A later fifth trial was added after requesting edition B.",
            "reason": "TEST ONLY Record a later observation after the B snapshot.",
        }
        entry_r3 = server.json("POST", f"/api/entries/{entry_id}/corrections", correction_r3, expected=201)["entry"]
        edition_b = server.wait_job(request_b["job_id"])
        pdf_b, bundle_b, manifest_b = save_artifacts(edition_b, "edition-b")
        canonical_b = bundle_b["editions"][0]["selected"]["entries"]
        require(canonical_b == [{"id": entry_id, "revision": entry_r2["source_revision"]}], "Edition B drifted to a revision received after its request")
        revisions_b = {row["source_revision"]: row for row in bundle_b["entries"]}
        require(entry_r1["source_revision"] in revisions_b and entry_r2["source_revision"] in revisions_b,
                "Edition B omitted reachable correction history")
        require(entry_r3["source_revision"] not in revisions_b, "Edition B captured later source writing")
        require(revisions_b[entry_r1["source_revision"]]["body"] == body_r1, "B changed historical original writing")
        require(revisions_b[entry_r2["source_revision"]]["body"] == body_r2, "B changed corrected writing")
        retained_asset = next(row for row in bundle_b["assets"] if row["asset_id"] == upload["asset_id"])
        require(retained_asset["sha256"] == digest(photo) and retained_asset["caption"] == caption, "B lost the historical original image/caption")
        require(upload["asset_id"] in bundle_b["editions"][0]["assets"], "Historical asset absent from edition membership")
        require(digest(artifact(edition_a, "pdf_url")) == digest(pdf_a), "Edition A changed after corrections and B")
        require(artifact(edition_a, "bundle_url") == bundle_a and artifact(edition_a, "manifest_url") == manifest_a,
                "Edition A source/manifest changed after B")
        require(manifest_b["frozen"] and digest(pdf_b) != digest(pdf_a), "New edition did not generate an independent artifact")
        passed("HTTP-REQUEST-TIME-PINS-HISTORY-AND-UNCHANGED-A", {"A": digest(pdf_a), "B": digest(pdf_b)})

        malformed = server.json("POST", "/api/assets", {
            "member_id": member_id, "filename": "bad.png", "caption": "TEST ONLY",
            "content_base64": "not base64!!!",
        }, expected=400)
        require(bool(malformed.get("error")), "Malformed base64 lacked feedback")
        server.json("POST", "/api/assets", {
            "member_id": member_id, "filename": "../../outside.png", "caption": "TEST ONLY",
            "content_base64": base64.b64encode(photo).decode(),
        }, expected=400)
        forged_png = b"\x89PNG\r\n\x1a\nIEND"
        server.json("POST", "/api/assets", {
            "member_id": member_id, "filename": "fake.png", "caption": "TEST ONLY",
            "content_base64": base64.b64encode(forged_png).decode(),
        }, expected=400)
        passed("HTTP-INVALID-UPLOADS-AND-SAFE-FILENAMES")

        html_bytes = b"# TEST ONLY original code snapshot\n\\input{outside-file}\n<script>alert('TEST ONLY upload')</script>\n"
        text_upload = server.json("POST", "/api/assets", {
            "member_id": member_id, "filename": "example.html", "caption": "TEST ONLY retained code bytes",
            "content_base64": base64.b64encode(html_bytes).decode(),
        }, expected=201)
        status, text_bytes, text_headers = server.request("GET", text_upload["url"])
        require(status == 200 and text_bytes == html_bytes, "Code/text original bytes changed")
        require("text/plain" in text_headers.get("content-type", "") and text_headers.get("x-content-type-options") == "nosniff",
                "An uploaded HTML-like text file can be interpreted as active browser content")
        passed("HTTP-TEXT-UPLOAD-IS-INERT-AND-EXACT")

        code_entry = server.json("POST", "/api/entries", {
            "member_id": member_id, "primary_issue": issue["issue_id"],
            "title": "TEST ONLY Code snapshot", "entry_type": "update",
            "body": "TEST ONLY Retain the attached original code without executing it.",
            "work_date": "2026-10-12", "time_label": "TEST ONLY 12 October, time unknown",
            "assets": [text_upload["asset_id"]],
        }, expected=201)["entry"]
        require(code_entry["code_references"][0]["sha256"] == digest(html_bytes), "Capture did not pin exact code bytes")
        code_preview_request = server.json("POST", "/api/previews", {"member_id": member_id}, expected=202)
        code_preview = server.wait_job(code_preview_request["job_id"])
        _, code_bundle, _ = save_artifacts(code_preview, "code-preview")
        code_text = "\n".join(page.extract_text() or "" for page in PdfReader(output / "code-preview.pdf").pages)
        normalized_code_pdf = "".join(code_text.split())
        for expected_code in (html_bytes.decode(), text_upload["caption"], digest(html_bytes)):
            require("".join(expected_code.split()) in normalized_code_pdf,
                    "Rendered notebook omitted/changed supplied code content, caption, or SHA-256")
        require(any(row["asset_id"] == text_upload["asset_id"] for row in code_bundle["assets"]),
                "Code preview did not retain its immutable source asset")
        passed("HTTP-CODE-UPLOAD-RENDERED-FAITHFULLY")

        before = len(server.json("GET", "/api/state")["issues"])
        status, rejection, _ = server.request("POST", "/api/issues", {
            "member_id": member_id, "title": "TEST ONLY external-origin attempt", "purpose": "TEST ONLY",
        }, headers={"Origin": "https://example.invalid"})
        require(status in {400, 403}, f"External-origin source write was accepted: {status}")
        require(len(server.json("GET", "/api/state")["issues"]) == before, "External-origin request mutated source records")
        status, _, _ = server.request("GET", "/api/state", headers={"Host": "example.invalid"})
        require(status in {400, 403}, "Non-loopback Host header was accepted")
        for path in (
            "/artifacts/" + edition_a["job_id"] + "/%2e%2e/%2e%2e/workflow.sqlite3",
            "/assets/%2e%2e%2fworkflow.sqlite3",
            "/%2e%2e/notebook_workflow/common.py",
        ):
            status, _, _ = server.request("GET", path)
            require(status in {400, 403, 404}, f"Traversal path unexpectedly opened: {path} ({status})")
        passed("HTTP-LOCAL-ORIGIN-AND-PATH-CONFINEMENT")

        server.stop()
        restored_state = server.start()
        require(any(row["entry_id"] == entry_id and row["source_revision"] == entry_r3["source_revision"]
                    for row in restored_state["entries"]), "Restart lost latest source revision")
        require(len(server.json("GET", f"/api/entries/{entry_id}/history")["revisions"]) == 3, "Restart lost original/correction history")
        require(digest(artifact(server.json("GET", "/api/jobs/" + edition_a["job_id"]), "pdf_url")) == digest(pdf_a), "Restart changed/lost A")
        require(digest(artifact(server.json("GET", "/api/jobs/" + edition_b["job_id"]), "pdf_url")) == digest(pdf_b), "Restart changed/lost B")
        passed("HTTP-COMPLETED-ARTIFACTS-AND-SOURCE-PERSISTENCE")

        interruption = server.json("POST", "/api/previews", {"member_id": member_id}, expected=202)
        server.wait_job(interruption["job_id"], target="running", timeout=10)
        server.stop(interrupt=True)
        server.start()
        recovered = server.json("GET", "/api/jobs/" + interruption["job_id"])
        require(recovered["status"] == "failed" and bool(recovered.get("error")),
                "Interrupted render did not become an honest failed job with retry feedback")
        require(digest(artifact(server.json("GET", "/api/jobs/" + edition_a["job_id"]), "pdf_url")) == digest(pdf_a), "Interrupted render harmed completed A")
        passed("HTTP-INTERRUPTED-RENDER-RECOVERY", {"job_id": interruption["job_id"], "error": recovered["error"]})
        evidence["ok"] = True
        evidence["completed_at"] = datetime.now().astimezone().isoformat()
        write_json(output / "acceptance.json", evidence)
        print(f"All {len(evidence['checks'])} HTTP acceptance checks passed; zero skips. Evidence: {output}", flush=True)
        return 0
    except Exception as exc:
        evidence["ok"] = False
        evidence["failure"] = {"type": type(exc).__name__, "message": str(exc)}
        evidence["completed_at"] = datetime.now().astimezone().isoformat()
        write_json(output / "acceptance.json", evidence)
        print(f"FAIL {type(exc).__name__}: {exc}\nEvidence: {output}", file=sys.stderr)
        return 1
    finally:
        server.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PROJECT / ".test-output")
    arguments = parser.parse_args()
    raise SystemExit(run(arguments.output.resolve()))


if __name__ == "__main__":
    main()
