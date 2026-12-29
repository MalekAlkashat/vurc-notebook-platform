"""Append-only student source envelopes and persistent workflow job snapshots."""

from contextlib import contextmanager
from datetime import date
import json
from pathlib import Path
import shutil
import sqlite3
import threading

from notebook_poc.contracts import GROUP_IDS, ENTRY_TYPES, validate_bundle, validate_edition

from .common import WorkflowError, json_bytes, new_id, sha_bytes, text, utc_now, write_immutable
from .media import decode_asset, photo_preview
from . import synthesis
from .identity import load as load_identity

OPTIONAL_WRITING = ("domain", "design_stage", "test_question", "test_method", "test_configuration", "test_results", "decision_choice", "decision_basis")
TEAM = {"team_id": "TEST-W-TEAM", "name": "TEST ONLY Local notebook workbench"}


class Store:
    def __init__(self, data_dir, *, mode=None, team_id=None, team_name=None):
        self.root = Path(data_dir).resolve()
        self.identity = load_identity(self.root, mode=mode, team_id=team_id, team_name=team_name)
        self.test_only = self.identity["mode"] == "test"
        self.team = self.identity["team"]
        self.capture_mode = "local_workflow_test" if self.test_only else "local_workflow_team"
        self.root.mkdir(parents=True, exist_ok=True)
        self.root.chmod(0o700)
        self.database = self.root / "workflow.sqlite3"
        self.lock = threading.RLock()
        with self.connection() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS records (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, source_group TEXT NOT NULL,
                    object_id TEXT NOT NULL, revision_number INTEGER NOT NULL, payload TEXT NOT NULL,
                    UNIQUE(source_group, object_id, revision_number));
                CREATE TABLE IF NOT EXISTS assets (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, asset_id TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS captures (
                    request_id TEXT PRIMARY KEY, digest TEXT NOT NULL, payload TEXT NOT NULL,
                    entry_id TEXT, filed_by TEXT);
                CREATE TABLE IF NOT EXISTS jobs (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT UNIQUE NOT NULL,
                    status TEXT NOT NULL, payload TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS records_no_update BEFORE UPDATE ON records
                    BEGIN SELECT RAISE(ABORT, 'Source records are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS records_no_delete BEFORE DELETE ON records
                    BEGIN SELECT RAISE(ABORT, 'Source records are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS assets_no_update BEFORE UPDATE ON assets
                    BEGIN SELECT RAISE(ABORT, 'Assets are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS assets_no_delete BEFORE DELETE ON assets
                    BEGIN SELECT RAISE(ABORT, 'Assets are immutable'); END;
            """)
            synthesis.initialize(db)
            for row in db.execute("SELECT payload FROM jobs WHERE status IN ('queued','running')").fetchall():
                job = json.loads(row[0])
                job.update(status="failed", error="Rendering was interrupted by a server restart. Request a new preview or edition to retry.", finished_at=utc_now())
                db.execute("UPDATE jobs SET status=?, payload=? WHERE job_id=?", (job["status"], json.dumps(job), job["job_id"]))
        self.database.chmod(0o600)

    @contextmanager
    def connection(self):
        with self.lock:
            db = sqlite3.connect(self.database, timeout=15)
            try:
                with db:
                    yield db
            finally:
                db.close()

    @staticmethod
    def _records(db, group=None):
        query = "SELECT source_group,payload FROM records"
        parameters = ()
        if group:
            query += " WHERE source_group=?"
            parameters = (group,)
        return [(row[0], json.loads(row[1])) for row in db.execute(query + " ORDER BY sequence", parameters)]

    @staticmethod
    def _assets(db):
        return [json.loads(row[0]) for row in db.execute("SELECT payload FROM assets ORDER BY sequence")]

    def _bundle(self, db):
        bundle = {"schema_version": "0.1.0", "test_only": self.test_only, "capture_mode": self.capture_mode,
                  "notice": "TEST ONLY local workflow prototype; do not submit these artifacts for judging." if self.test_only else "Original team records; corrections preserve earlier revisions.",
                  "team": dict(self.team), **{group: [] for group in GROUP_IDS}, "assets": self._assets(db), "events": [], "editions": []}
        for group, record in self._records(db):
            bundle[group].append(record)
        return bundle

    @staticmethod
    def _current(bundle, group):
        field = GROUP_IDS[group]
        current = {}
        for record in bundle[group]:
            current[record[field]] = record
        return list(current.values())

    @staticmethod
    def _find_current(db, group, object_id):
        row = db.execute("SELECT revision_number,payload FROM records WHERE source_group=? AND object_id=? ORDER BY revision_number DESC LIMIT 1", (group, object_id)).fetchone()
        if row is None:
            raise WorkflowError(f"The selected {group[:-1] if group != 'entries' else 'entry'} is unavailable.", 404)
        return row[0], json.loads(row[1])

    def _member(self, db, data):
        member_id = text(data, "member_id", required=True, max_length=100)
        self._find_current(db, "members", member_id)
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pitboard_links'").fetchone():
            if db.execute("SELECT 1 FROM pitboard_links WHERE kind='archive_member' AND source_id=?",
                          (member_id,)).fetchone():
                raise WorkflowError("Choose an active writer. This member is retained only in the archive.", 409)
        return member_id

    def _capture_request(self, raw):
        locator = "capture-requests/" + self.new_id("request") + ".json"
        return {"path": locator, "sha256": write_immutable(self.root / locator, raw)}

    def _append(self, db, group, record, revision_number, raw):
        object_id = record[GROUP_IDS[group]]
        record["capture_request"] = self._capture_request(raw)
        directory = f"sources/{group}/{object_id}" if group == "entries" else f"sources/{group}"
        locator = f"{directory}/{record['source_revision']}.json"
        record["original_payload"] = {"path": locator, "sha256": write_immutable(self.root / locator, json_bytes(record))}
        db.execute("INSERT INTO records(source_group,object_id,revision_number,payload) VALUES(?,?,?,?)",
                   (group, object_id, revision_number, json.dumps(record, ensure_ascii=False)))
        report = validate_bundle(self._bundle(db), self.root, publication=not self.test_only)
        own_blockers = [finding for finding in report["blockers"] if finding["id"] == object_id and finding["revision"] == record["source_revision"]]
        if own_blockers:
            raise WorkflowError("Source integrity check failed: " + "; ".join(item["message"] for item in own_blockers))
        validation = {"ok": True, "blockers": [], "evidence_gaps": [finding for finding in report["evidence_gaps"] if finding["id"] == object_id and finding["revision"] == record["source_revision"]],
                      "eligible": [{"id": object_id, "revision": record["source_revision"]}], "held": []}
        return record, validation

    def new_id(self, kind):
        return new_id(kind, test_only=self.test_only)

    def _source(self, kind, object_id=None, revision=1, submitted_at=None):
        object_id = object_id or self.new_id(kind)
        receipt = utc_now()
        return {kind + "_id": object_id, "source_revision": object_id + "-r" + str(revision),
                "submitted_at": submitted_at or receipt, "revision_received_at": receipt, "test_only": self.test_only}

    def create_member(self, data, raw=None):
        name = text(data, "display_name", required=True, max_length=200)
        with self.connection() as db:
            record = self._source("member")
            record.update(display_name=name, student=True, identity_basis="Self-declared writer using the shared team or administrator account.")
            return self._append(db, "members", record, 1, raw or json_bytes(data))[0]

    def create_issue(self, data, raw=None):
        title = text(data, "title", required=True, max_length=500)
        purpose = text(data, "purpose", required=True)
        with self.connection() as db:
            member = self._member(db, data)
            record = self._source("issue")
            record.update(title=title, purpose=purpose, authors=[member], state="open", state_history=[])
            record = self._append(db, "issues", record, 1, raw or json_bytes(data))[0]
            return {**record, "entry_count": 0}

    def create_asset(self, data, raw=None):
        filename, content, mime, suffix = decode_asset(data)
        caption = text(data, "caption") if "caption" in data else ""
        with self.connection() as db:
            member = self._member(db, data)
            asset_id = self.new_id("asset")
            preview = photo_preview(content)[2] if mime.startswith("image/") else None
            locator = f"assets/{asset_id}/original{suffix}"
            record = {"asset_id": asset_id, "filename": filename, "original_locator": locator, "path": locator,
                      "mime_type": mime, "status": "verified", "sha256": write_immutable(self.root / locator, content),
                      "caption": caption, "authors": [member], "uploaded_at": utc_now(), "test_only": self.test_only,
                      "capture_request": self._capture_request(raw or json_bytes(data))}
            if preview is not None:
                path = f"assets/{asset_id}/preview.jpg"
                record["preview"] = {"path": path, "sha256": write_immutable(self.root / path, preview)}
            db.execute("INSERT INTO assets(asset_id,payload) VALUES(?,?)", (asset_id, json.dumps(record, ensure_ascii=False)))
            return self.public_asset(record)

    @staticmethod
    def public_asset(record):
        url = "/assets/" + record["asset_id"]
        return {**record, "url": url, "preview_url": url + "/preview" if record.get("preview") else None}

    def _entry_fields(self, db, data, previous=None):
        title = text(data, "title", required=True, max_length=500)
        body = text(data, "body", required=True)
        entry_type = text(data, "entry_type", required=True, max_length=40)
        if entry_type not in ENTRY_TYPES:
            raise WorkflowError("Choose update, test, decision, meeting, or competition.")
        work_date = data.get("work_date")
        if work_date is not None:
            if not isinstance(work_date, str) or len(work_date) != 10:
                raise WorkflowError("Work date must be YYYY-MM-DD or explicitly unknown.")
            try:
                if date.fromisoformat(work_date).isoformat() != work_date:
                    raise ValueError()
            except ValueError:
                raise WorkflowError("Supply a valid work date.") from None
        time_label = data.get("time_label", work_date)
        if not isinstance(time_label, str) or not time_label.strip():
            raise WorkflowError("Describe the reported timing, especially when the work date is unknown.")
        text({"time_label": time_label}, "time_label", required=True, max_length=1000)
        assets = data.get("assets", previous.get("assets", []) if previous else [])
        if not isinstance(assets, list) or len(assets) > 30 or any(not isinstance(value, str) for value in assets) or len(set(assets)) != len(assets):
            raise WorkflowError("Attachments must be a list of distinct uploaded asset IDs (up to 30).")
        existing = {asset["asset_id"]: asset for asset in self._assets(db)}
        for asset_id in assets:
            if asset_id not in existing:
                raise WorkflowError("An attachment is unavailable; upload the original file again.", 404)
        fields = {"title": title, "body": body, "entry_type": entry_type,
                  "work_time": {"precision": "date_only" if work_date else "unknown", "reported_label": time_label,
                                "start": work_date, "end": None, "timezone": None}, "late_status": "unknown", "assets": assets}
        for field in OPTIONAL_WRITING:
            if field in data:
                fields[field] = None if data[field] is None else text(data, field)
            elif previous and field in previous:
                fields[field] = previous[field]
        fields["code_references"] = [{"asset_id": asset_id, "sha256": existing[asset_id]["sha256"], "locator": existing[asset_id]["original_locator"]}
                                     for asset_id in assets if existing[asset_id]["mime_type"] == "text/plain"]
        return fields

    def create_entry(self, data, raw=None):
        with self.connection() as db:
            member = self._member(db, data)
            issue_id = text(data, "primary_issue", required=True, max_length=100)
            self._find_current(db, "issues", issue_id)
            record = self._source("entry")
            record.update(self._entry_fields(db, data), authors=[member], primary_issue=issue_id, related_issues=[], credits=[], relationships=[])
            entry, validation = self._append(db, "entries", record, 1, raw or json_bytes(data))
            return {"entry": entry, "validation": validation}

    def capture(self, data, raw=None):
        request_id = text(data, "request_id", required=True, max_length=100)
        if not request_id.isascii() or not request_id.replace("-", "").isalnum():
            raise WorkflowError("Invalid update request identifier.")
        digest = sha_bytes(json_bytes(data))
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT digest FROM captures WHERE request_id=?", (request_id,)).fetchone()
            if existing:
                if existing[0] != digest:
                    raise WorkflowError("This update was already saved with different content.", 409)
                return {"request_id": request_id}
            writer = self._member(db, data)
            body = text(data, "body", required=True)
            fields = self._entry_fields(db, {**data, "title": body.strip().splitlines()[0][:100], "entry_type": "update"})
            contributors = data.get("contributors", [])
            if not isinstance(contributors, list) or any(not isinstance(item, str) for item in contributors):
                raise WorkflowError("Choose students from the contributor list.")
            for person in contributors:
                self._find_current(db, "members", person)
            record = self._source("entry")
            record.update(fields, authors=[writer], contributors=list(dict.fromkeys(contributors)),
                          primary_issue=data.get("primary_issue"), related_issues=[], credits=[], relationships=[])
            issue = record["primary_issue"]
            original = raw or json_bytes(data)
            if issue is not None:
                self._find_current(db, "issues", text(data, "primary_issue", required=True))
                self._append(db, "entries", record, 1, original)
            else:
                record["capture_request"] = self._capture_request(original)
            db.execute("INSERT INTO captures VALUES (?,?,?,?,?)",
                       (request_id, digest, json.dumps(record), record["entry_id"] if issue else None, writer if issue else None))
            return {"request_id": request_id}

    def file_capture(self, request_id, data):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            filer = self._member(db, data)
            issue = text(data, "primary_issue", required=True)
            self._find_current(db, "issues", issue)
            row = db.execute("SELECT payload,entry_id FROM captures WHERE request_id=?", (request_id,)).fetchone()
            if not row:
                raise WorkflowError("Inbox update unavailable.", 404)
            if row[1]:
                _, existing = self._find_current(db, "entries", row[1])
                if existing["primary_issue"] != issue:
                    raise WorkflowError("Someone already filed this update under another issue.", 409)
                return {"entry_id": row[1]}
            record = json.loads(row[0])
            record["primary_issue"] = issue
            source = (self.root / record["capture_request"]["path"]).resolve()
            if not source.is_relative_to(self.root) or not source.is_file():
                raise WorkflowError("The original capture is unavailable.", 409)
            original = source.read_bytes()
            if sha_bytes(original) != record["capture_request"]["sha256"]:
                raise WorkflowError("The original capture failed verification.")
            self._append(db, "entries", record, 1, original)
            db.execute("UPDATE captures SET entry_id=?, filed_by=? WHERE request_id=?",
                       (record["entry_id"], filer, request_id))
            return {"entry_id": record["entry_id"]}

    def correct_entry(self, entry_id, data, raw=None):
        with self.connection() as db:
            member = self._member(db, data)
            revision_number, previous = self._find_current(db, "entries", entry_id)
            if data.get("expected_revision") != previous["source_revision"]:
                raise WorkflowError("This entry changed since you opened it. Reload its history before correcting it.", 409)
            reason = text(data, "reason", required=True)
            if "primary_issue" in data and data["primary_issue"] != previous["primary_issue"]:
                raise WorkflowError("A correction retains the entry's primary issue.")
            record = self._source("entry", entry_id, revision_number + 1, previous["submitted_at"])
            record.update(self._entry_fields(db, data, previous), authors=[member], primary_issue=previous["primary_issue"],
                          contributors=previous.get("contributors", []), related_issues=previous.get("related_issues", []), credits=previous.get("credits", []), correction_reason=reason,
                          relationships=[{"type": "corrects", "target_kind": "entry", "target_id": entry_id,
                                          "target_revision": previous["source_revision"], "basis": reason, "reason": reason}])
            entry, validation = self._append(db, "entries", record, revision_number + 1, raw or json_bytes(data))
            return {"entry": entry, "validation": validation}

    def history(self, entry_id):
        with self.connection() as db:
            self._find_current(db, "entries", entry_id)
            return {"entry_id": entry_id, "revisions": [record for group, record in self._records(db, "entries") if record["entry_id"] == entry_id]}

    def state(self, runtime_ready=False):
        with self.connection() as db:
            bundle = self._bundle(db)
            entries = self._current(bundle, "entries")
            issues = [{**record, "entry_count": sum(entry["primary_issue"] == record["issue_id"] for entry in entries)} for record in self._current(bundle, "issues")]
            jobs = [self.public_job(json.loads(row[0])) for row in db.execute("SELECT payload FROM jobs ORDER BY sequence DESC")]
            return {"mode": "TEST ONLY local workflow prototype." if self.test_only else "Team notebook", "team": dict(self.team),
                    "members": self._current(bundle, "members"), "issues": issues, "entries": entries,
                    "inbox": [{**json.loads(payload), "request_id": key} for key, payload in db.execute(
                        "SELECT request_id,payload FROM captures WHERE entry_id IS NULL ORDER BY rowid")],
                    "syntheses": synthesis.current(db, entries),
                    "assets": [self.public_asset(record) for record in bundle["assets"]], "editions": [job for job in jobs if job["kind"] == "edition"],
                    "jobs": jobs, "runtime_ready": runtime_ready}

    def agent_index(self):
        state = self.state()
        members = {member["member_id"]: member["display_name"] for member in state["members"]}
        assets = {asset["asset_id"]: asset for asset in state["assets"]}
        entries_by_issue = {}
        inbox = []
        for entry in state["entries"] + state["inbox"]:
            record = {
                "id": entry["entry_id"], "revision": entry["source_revision"], "title": entry["title"],
                "body": entry["body"], "type": entry["entry_type"], "issue_id": entry["primary_issue"],
                "work_time": entry["work_time"], "submitted_at": entry["submitted_at"],
                "authors": [{"id": key, "name": members.get(key, key)} for key in entry["authors"]],
                "contributors": [{"id": key, "name": members.get(key, key)} for key in entry.get("contributors", [])],
                "attachments": [assets[key] for key in entry["assets"]],
                "source": entry.get("original_payload") or entry["capture_request"],
                **{key: entry[key] for key in (*OPTIONAL_WRITING, "pitboard") if key in entry},
            }
            if entry["primary_issue"]:
                entries_by_issue.setdefault(entry["primary_issue"], []).append(record)
            else:
                inbox.append(record)
        attached = {key for entry in state["entries"] + state["inbox"] for key in entry["assets"]}
        loose = [asset for key, asset in assets.items() if "pitboard" in asset and key not in attached]
        return {"version": 1, "issues": [
            {"id": issue["issue_id"], "title": issue["title"], "purpose": issue["purpose"],
             **({"pitboard": issue["pitboard"]} if "pitboard" in issue else {}),
             "entries": entries_by_issue.get(issue["issue_id"], [])}
            for issue in state["issues"]
        ], "inbox": inbox, "standalone_files": loose}

    def create_job(self, kind, data, raw=None, *, administrator=None):
        if kind not in {"preview", "edition"}:
            raise WorkflowError("Unknown rendering request.")
        label = text(data, "label", required=True, max_length=200) if kind == "edition" else "Notebook preview"
        with self.connection() as db:
            member = f"admin:{administrator}" if administrator else self._member(db, data)
            bundle = self._bundle(db)
            if not bundle["entries"]:
                raise WorkflowError("Save an entry before generating a notebook.")
            job_id = self.new_id("job")
            created_at = utc_now()
            edition_id = self.new_id("edition" if kind == "edition" else "preview")
            selected = {group: [{"id": record[GROUP_IDS[group]], "revision": record["source_revision"]} for record in self._current(bundle, group)] for group in GROUP_IDS}
            canonical = {(item["id"], item["revision"]) for rows in selected.values() for item in rows}
            edition = {"edition_id": edition_id, "created_at": created_at, "profile": "embedded", "test_only": self.test_only, "workflow_kind": kind,
                       "label": label, "requested_by": member, "selected": selected, "assets": sorted({asset for entry in bundle["entries"] for asset in entry["assets"]}),
                       "events": [], "omissions": [{"id": record[GROUP_IDS[group]], "revision": record["source_revision"],
                                                   "reason": "Earlier source revision retained as original capture and reachable correction history."}
                                                  for group in GROUP_IDS for record in bundle[group] if (record[GROUP_IDS[group]], record["source_revision"]) not in canonical]}
            bundle["assets"] = [asset for asset in bundle["assets"] if asset["asset_id"] in edition["assets"]]
            bundle["editions"] = [edition]
            report = validate_edition(bundle, edition_id, self.root, publication=not self.test_only)
            if not report["ok"]:
                raise WorkflowError("Notebook integrity check failed: " + "; ".join(item["message"] for item in report["blockers"]))
            job_root = self.root / "jobs" / job_id
            snapshot = job_root / "input"
            snapshot.mkdir(parents=True)
            paths = {}
            drafts = synthesis.current(db, self._current(bundle, "entries"))
            for draft in drafts:
                for reference in (draft["original_payload"], draft["capture_request"]):
                    paths[reference["path"]] = reference["sha256"]
            for group in GROUP_IDS:
                for record in bundle[group]:
                    for reference in (record["original_payload"], record["capture_request"]):
                        paths[reference["path"]] = reference["sha256"]
            for asset in bundle["assets"]:
                paths[asset["original_locator"]] = asset["sha256"]
                if asset.get("preview"):
                    paths[asset["preview"]["path"]] = asset["preview"]["sha256"]
                paths[asset["capture_request"]["path"]] = asset["capture_request"]["sha256"]
            for locator in sorted(paths):
                source = (self.root / locator).resolve()
                if not source.is_relative_to(self.root):
                    raise WorkflowError("Stored capture path failed containment.")
                if not source.is_file() or sha_bytes(source.read_bytes()) != paths[locator]:
                    raise WorkflowError("Original captured source or request bytes failed their stored integrity check.", 409)
                target = snapshot / locator
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                if sha_bytes(target.read_bytes()) != paths[locator]:
                    raise WorkflowError("Snapshot copy failed its stored integrity check. Original source records are retained.", 409)
            request = self._capture_request(raw or json_bytes(data))
            target = snapshot / request["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.root / request["path"], target)
            input_sha256 = write_immutable(snapshot / "bundle.json", json_bytes(bundle))
            synthesis_sha256 = write_immutable(snapshot / "syntheses.json", json_bytes(drafts))
            job = {"job_id": job_id, "edition_id": edition_id, "kind": kind, "status": "queued", "created_at": created_at,
                   "label": label, "requested_by": member, "entry_count": len(selected["entries"]), "capture_request": request,
                   "input_bundle_sha256": input_sha256, "synthesis_sha256": synthesis_sha256, "has_synthesis": bool(drafts)}
            db.execute("INSERT INTO jobs(job_id,status,payload) VALUES(?,?,?)", (job_id, "queued", json.dumps(job)))
            return self.public_job(job)

    @staticmethod
    def public_job(job):
        # Do not disclose paths to database files or internal rendering directories.
        allowed = {"job_id", "edition_id", "kind", "status", "created_at", "started_at", "finished_at", "label", "requested_by", "entry_count", "pdf_sha256", "error", "page_count", "has_synthesis"}
        value = {key: item for key, item in job.items() if key in allowed}
        if job["status"] == "complete":
            prefix = "/artifacts/" + job["job_id"] + "/"
            value.update(pdf_url=prefix + "notebook.pdf", tex_url=prefix + "notebook.tex", manifest_url=prefix + "manifest.json", bundle_url=prefix + "source-bundle.json")
            if job.get("has_synthesis"):
                value.update(reading_url=prefix + "synthesis.pdf", synthesis_url=prefix + "syntheses.json")
        return value

    def get_job(self, job_id, public=True):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if row is None:
                raise WorkflowError("Rendering request not found.", 404)
            job = json.loads(row[0])
            return self.public_job(job) if public else job

    def next_job(self):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM jobs WHERE status='queued' ORDER BY sequence LIMIT 1").fetchone()
            if row is None:
                return None
            job = json.loads(row[0])
            job.update(status="running", started_at=utc_now())
            db.execute("UPDATE jobs SET status='running',payload=? WHERE job_id=?", (json.dumps(job), job["job_id"]))
            return job

    def finish_job(self, job_id, *, error=None, pdf_sha256=None, page_count=None):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            job = json.loads(row[0])
            job.update(status="failed" if error else "complete", finished_at=utc_now())
            if error:
                job["error"] = error
            else:
                job.update(pdf_sha256=pdf_sha256, page_count=page_count)
            db.execute("UPDATE jobs SET status=?,payload=? WHERE job_id=?", (job["status"], json.dumps(job), job_id))

    def asset_file(self, asset_id, preview=False):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
            if row is None:
                raise WorkflowError("Attachment not found.", 404)
            asset = json.loads(row[0])
            reference = asset.get("preview") if preview else {"path": asset["original_locator"], "sha256": asset["sha256"]}
            if not reference:
                raise WorkflowError("Attachment preview not found.", 404)
            path = (self.root / reference["path"]).resolve()
            if not path.is_relative_to(self.root / "assets") or not path.is_file():
                raise WorkflowError("Original attachment bytes are unavailable.", 404)
            if sha_bytes(path.read_bytes()) != reference["sha256"]:
                raise WorkflowError("Original attachment bytes failed the stored integrity check.", 409)
            return path, asset
