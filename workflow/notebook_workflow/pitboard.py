"""Host Pitboard rules inside the notebook's authenticated, transactional storage boundary."""

import base64
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import threading

from .common import WorkflowError, json_bytes, sha_bytes, text, write_immutable
from .media import CAD_TYPES, PHOTO_SUFFIXES, TEXT_SUFFIXES, photo_preview

PROJECT = Path(__file__).resolve().parents[2]
BRIDGE = PROJECT / "pitboard/scripts/server-bridge.mjs"


class Pitboard:
    def __init__(self, store):
        self.store = store
        self.process = None
        self.messages = None
        with store.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pitboard_objects (
                    object_key TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS pitboard_links (
                    kind TEXT NOT NULL, pitboard_id TEXT NOT NULL, source_id TEXT NOT NULL,
                    digest TEXT NOT NULL, PRIMARY KEY(kind,pitboard_id));
            """)

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            process.stdin.close()
            process.stdout.close()

    def _start(self):
        if self.process is not None and self.process.poll() is None:
            return
        self.close()
        executable = os.environ.get("NOTEBOOK_NODE") or shutil.which("node")
        if not executable:
            raise WorkflowError("Pitboard needs Node.js 22 or later. Configure NOTEBOOK_NODE and restart.", 503)
        self.messages = queue.Queue()
        try:
            self.process = subprocess.Popen(
                [executable, str(BRIDGE)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1,
            )
        except OSError as exc:
            raise WorkflowError("Cannot start Pitboard. Check NOTEBOOK_NODE.", 503) from exc
        process, messages = self.process, self.messages

        def read_messages():
            try:
                for line in process.stdout:
                    messages.put(line)
            finally:
                messages.put(None)

        threading.Thread(target=read_messages, daemon=True).start()

    def _send(self, value):
        self.process.stdin.write(json.dumps(value, ensure_ascii=False) + "\n")
        self.process.stdin.flush()

    def _execute(self, db, command):
        self._start()
        try:
            self._send(command)
            while True:
                line = self.messages.get(timeout=60)
                if line is None:
                    raise RuntimeError("Pitboard runtime stopped.")
                message = json.loads(line)
                if message["type"] == "result":
                    return message
                if message["type"] != "storage":
                    raise RuntimeError("Pitboard runtime rejected the request.")
                try:
                    result = self._storage(db, message)
                except Exception:
                    self._send({"type": "storage-result", "id": message["id"],
                                "error": "Notebook storage operation failed."})
                    raise
                self._send({"type": "storage-result", "id": message["id"], "result": result})
        except Exception as exc:
            self.close()
            if isinstance(exc, WorkflowError):
                raise
            raise WorkflowError("Pitboard could not finish this request. Saved records are retained. Retry after checking the server.", 503) from exc

    def _retained(self, content):
        digest = sha_bytes(content)
        locator = f"sources/pitboard/objects/{digest[:2]}/{digest}"
        path = self.store.root / locator
        if path.exists():
            if sha_bytes(path.read_bytes()) != digest:
                raise WorkflowError("Pitboard source bytes failed verification.", 409)
        else:
            write_immutable(path, content)
        return {"path": locator, "sha256": digest, "size": len(content)}

    def _object(self, db, key, content=False):
        row = db.execute("SELECT payload FROM pitboard_objects WHERE object_key=?", (key,)).fetchone()
        if row is None:
            return None
        record = json.loads(row[0])
        if content:
            source = (self.store.root / record["path"]).resolve()
            if not source.is_relative_to(self.store.root / "sources/pitboard"):
                raise WorkflowError("Pitboard source path failed containment.", 409)
            data = source.read_bytes()
            if sha_bytes(data) != record["sha256"] or len(data) != record["size"]:
                raise WorkflowError("Pitboard source bytes failed verification.", 409)
            return data
        return record

    def _put(self, db, key, content, metadata=None, condition=None):
        old = self._object(db, key)
        condition = condition or {}
        if ((condition.get("etagDoesNotMatch") == "*" and old)
                or (condition.get("etagMatches") and (not old or old["etag"] != condition["etagMatches"]))):
            return None
        record = {**self._retained(content), "key": key, "etag": sha_bytes(content),
                  "httpMetadata": metadata or {}}
        db.execute("INSERT INTO pitboard_objects VALUES (?,?) ON CONFLICT(object_key) DO UPDATE SET payload=excluded.payload",
                   (key, json.dumps(record)))
        return record

    def _storage(self, db, message):
        op, key = message["op"], message.get("key")
        if op == "list":
            prefix = message.get("prefix", "")
            rows = db.execute("SELECT object_key FROM pitboard_objects ORDER BY object_key")
            return {"objects": [{"key": row[0]} for row in rows if row[0].startswith(prefix)], "truncated": False}
        if not isinstance(key, str) or len(key) > 300 or "\\" in key or any(part in {"", ".", ".."} for part in key.split("/")):
            raise WorkflowError("Invalid Pitboard storage key.")
        if op in {"get", "head"}:
            record = self._object(db, key)
            if record is not None and op == "get":
                return {**record, "body": base64.b64encode(self._object(db, key, True)).decode("ascii")}
            return record
        if op == "put":
            options = message.get("options", {})
            return self._put(db, key, base64.b64decode(message["body"], validate=True),
                             options.get("httpMetadata"), options.get("onlyIf"))
        if op == "delete":
            db.execute("DELETE FROM pitboard_objects WHERE object_key=?", (key,))
            return None
        raise WorkflowError("Unknown Pitboard storage operation.")

    @staticmethod
    def _linked(db, kind, key):
        row = db.execute("SELECT source_id,digest FROM pitboard_links WHERE kind=? AND pitboard_id=?", (kind, str(key))).fetchone()
        return row

    @staticmethod
    def _link(db, kind, key, source_id, digest):
        db.execute("INSERT INTO pitboard_links VALUES (?,?,?,?) ON CONFLICT(kind,pitboard_id) "
                   "DO UPDATE SET source_id=excluded.source_id,digest=excluded.digest",
                   (kind, str(key), source_id, digest))

    def _append(self, db, group, source_id, fields, raw):
        row = db.execute("SELECT revision_number,payload FROM records WHERE source_group=? AND object_id=? "
                         "ORDER BY revision_number DESC LIMIT 1", (group, source_id)).fetchone()
        previous = json.loads(row[1]) if row else None
        revision = row[0] + 1 if row else 1
        kind = {"members": "member", "issues": "issue", "entries": "entry"}[group]
        record = self.store._source(kind, source_id, revision, previous["submitted_at"] if previous else None)
        if not previous and fields.get("pitboard", {}).get("receipt_time"):
            record["submitted_at"] = record["revision_received_at"] = fields["pitboard"]["receipt_time"]
        record.update(fields)
        return self.store._append(db, group, record, revision, raw)[0]

    @staticmethod
    def _sequence(db):
        return str(db.execute("SELECT COALESCE(MAX(sequence),0) FROM records").fetchone()[0])

    def _checkpoint(self, db):
        self._link(db, "sync", "records", self._sequence(db), "")

    def _bootstrap(self, db):
        """Reflect notebook writes, including inbox filing, before serving the next board revision."""
        cursor = self._linked(db, "sync", "records")
        if cursor and cursor[0] == self._sequence(db):
            if not self._object(db, "board.json"):
                raise WorkflowError("Pitboard data unavailable. Check the notebook backup.", 409)
            return
        existing = self._object(db, "board.json", True)
        if existing:
            board = json.loads(existing)
        else:
            board = self._execute(db, {"type": "seed"})["seed"]
            # Never turn the source package's example schedule or roster into student records.
            for group in ("tasks", "logs", "files", "history", "shifts", "parts", "steps", "runs", "tokens", "claims", "notes"):
                board[group] = []
            board["names"] = [f"Open slot {i+1}" for i in range(10)]
            board["activeProfiles"] = []

        links = {(kind, source): key for kind, key, source in db.execute(
            "SELECT kind,pitboard_id,source_id FROM pitboard_links")}
        actors = {source: int(key) for (kind, source), key in links.items() if kind == "profile"}
        changes = {}
        for group, key, payload in db.execute(
                "SELECT source_group,object_id,payload FROM records WHERE sequence>? ORDER BY sequence",
                (int(cursor[0]) if cursor else 0,)):
            changes[group, key] = json.loads(payload)
        tasks = {task["id"]: task for task in board["tasks"]}
        logs = {log["id"]: log for log in board["logs"]}
        for (group, key), record in changes.items():
            if group != "members" or key in actors or ("archive_member", key) in links:
                continue
            free = set(range(10)) - set(actors.values())
            if not free:
                raise WorkflowError("Pitboard supports ten profiles. Check the roster before importing.", 409)
            actor = min(free)
            name = record["display_name"]
            actors[key] = actor
            board["names"][actor] = name
            board["activeProfiles"].append(actor)
            self._link(db, "profile", actor, key, sha_bytes(json_bytes(name)))

        for (group, key), record in changes.items():
            if group != "issues" or ("task", key) in links:
                continue
            actor = actors[record["authors"][0]]
            task = {"id": key, "title": record["title"], "proof": record["purpose"],
                    "g": 3 if 6 <= actor <= 8 else 2, "owner": actor, "partner": -1,
                    "start": record["submitted_at"][:10], "due": record["submitted_at"][:10],
                    "deadline_known": False, "est": 1, "status": 3 if record["state"] == "resolved" else 0,
                    "done": "", "block": "", "deps": [], "legacy_source": record["source_revision"]}
            if key in tasks:
                raise WorkflowError("Conflicting task ID in Pitboard and notebook.", 409)
            tasks[key] = task
            board["tasks"].append(task)
            self._link(db, "task", key, key, sha_bytes(json_bytes(task)))

        for (group, key), record in changes.items():
            if group != "entries":
                continue
            log_id = links.get(("log", key), key)
            issue = record["primary_issue"]
            task_id = links.get(("task", issue), issue)
            log = logs.get(log_id)
            if log is None:
                log = {"id": log_id, "mins": 0, "category": "Notebook", "next": "", "checks": []}
                board["logs"].append(log)
            elif ("log", key) not in links:
                raise WorkflowError("Conflicting log ID in Pitboard and notebook.", 409)
            date = record["work_time"]["start"]
            log.update(actor=actors[record["authors"][0]], task=task_id if task_id in tasks else "",
                       date=(date or record["submitted_at"])[:10], date_unknown=not date, at=record["submitted_at"],
                       note=record["body"], why=record.get("decision_basis") or "", test=record.get("test_results") or "",
                       files=[], legacy_source=record["source_revision"])
            for asset_id in record["assets"]:
                if ("file", asset_id) not in links:
                    file_id = sha_bytes(asset_id.encode())[:24]
                    source, asset = self.store.asset_file(asset_id)
                    self._put(db, "files/" + file_id, source.read_bytes())
                    file = {"id": file_id, "name": asset["filename"], "size": source.stat().st_size,
                            "image": asset["mime_type"].startswith("image/"), "mime": asset["mime_type"],
                            "caption": asset.get("caption", ""), "actor": actors[asset["authors"][0]],
                            "date": log["date"], "task": log["task"], "category": "Evidence", "at": asset["uploaded_at"]}
                    board["files"].append(file)
                    self._link(db, "file", file_id, asset_id, sha_bytes(json_bytes(file)))
                    links["file", asset_id] = file_id
                log["files"].append(links["file", asset_id])
            self._link(db, "log", log_id, key, sha_bytes(json_bytes(log)))
        if existing:
            self._execute(db, {"type": "import", "board": board})
        else:
            self._put(db, "board.json", json_bytes(board))
        self._checkpoint(db)

    def add_member(self, data, raw):
        with self.store.lock:
            members = self.store.state()["members"]
            if len(members) >= 10:
                raise WorkflowError("All ten Pitboard profiles are in use.", 409)
            name = text(data, "display_name", required=True, max_length=200).strip().casefold()
            if any(m["display_name"].strip().casefold() == name for m in members):
                raise WorkflowError("That name is already on the roster.", 409)
            return self.store.create_member(data, raw)

    def _members(self, db, board, raw):
        members = {}
        for index, name in enumerate(board["names"]):
            if index not in board["activeProfiles"]:
                continue
            digest = sha_bytes(json_bytes(name))
            link = self._linked(db, "profile", index)
            if not link or digest != link[1]:
                source_id = link[0] if link else self.store.new_id("member")
                self._append(db, "members", source_id, {
                    "display_name": name, "student": True,
                    "identity_basis": "Self-declared Pitboard profile. Individual identity is unverified.",
                }, raw)
                self._link(db, "profile", index, source_id, digest)
            members[index] = self._linked(db, "profile", index)[0]
        return members

    def _asset(self, db, file, author, raw):
        digest = sha_bytes(json_bytes(file))
        link = self._linked(db, "file", file["id"])
        if link:
            return link[0]
        content = self._object(db, "files/" + file["id"], True)
        if content is None or len(content) != file["size"]:
            raise WorkflowError("Pitboard attachment bytes are unavailable.", 409)
        asset_id = self.store.new_id("asset")
        suffix = Path(file["name"]).suffix.lower()
        if len(suffix) > 12 or any(char not in ".abcdefghijklmnopqrstuvwxyz0123456789" for char in suffix):
            suffix = ".bin"
        mime, preview = "application/octet-stream", None
        if suffix in PHOTO_SUFFIXES or file.get("image"):
            mime, _, preview = photo_preview(content)
        elif suffix in CAD_TYPES:
            mime = CAD_TYPES[suffix]
        elif suffix in TEXT_SUFFIXES:
            try:
                content.decode("utf-8")
                if b"\0" not in content:
                    mime = "text/plain"
            except UnicodeDecodeError:
                pass
        locator = f"assets/{asset_id}/original{suffix or '.bin'}"
        task = self._linked(db, "task", file["task"]) if file["task"] else None
        asset = {"asset_id": asset_id, "filename": file["name"], "original_locator": locator, "path": locator,
                 "mime_type": mime, "status": "verified", "sha256": write_immutable(self.store.root / locator, content),
                 "caption": file.get("caption", ""), "authors": [author], "uploaded_at": file["at"],
                 "pitboard": {"file_id": file["id"], "task_id": file["task"] or None,
                              "issue_id": task[0] if task else None, "work_date": file["date"], "category": file["category"]},
                 "test_only": self.store.test_only, "capture_request": self.store._capture_request(raw)}
        if preview:
            path = f"assets/{asset_id}/preview.jpg"
            asset["preview"] = {"path": path, "sha256": write_immutable(self.store.root / path, preview)}
        db.execute("INSERT INTO assets(asset_id,payload) VALUES (?,?)", (asset_id, json.dumps(asset)))
        self._link(db, "file", file["id"], asset_id, digest)
        return asset_id

    def _mirror(self, db, board, raw):
        members = self._members(db, board, raw)
        action = json.loads(raw)
        for task in board["tasks"]:
            link = self._linked(db, "task", task["id"])
            digest = sha_bytes(json_bytes(task))
            if link and digest == link[1]:
                continue
            source_id = link[0] if link else self.store.new_id("issue")
            previous = self.store._find_current(db, "issues", source_id)[1] if link else None
            # Imported shared tasks have no identified creator. Defer until a writer contributes.
            writer = next((log["actor"] for log in board["logs"] if log["task"] == task["id"]), None)
            actor = task["owner"] if task["owner"] >= 0 else writer
            if action.get("type") in {"task", "assign"} and action["p"]["id"] == task["id"]:
                actor = action["actor"]
            if not previous and actor not in members:
                continue
            self._append(db, "issues", source_id, {
                "title": task["title"], "purpose": task["proof"],
                "authors": previous["authors"] if previous else [members[actor]],
                "state": "resolved" if task["status"] == 3 else "open",
                "state_history": previous["state_history"] if previous else [],
                "pitboard": {"task_id": task["id"], "owner_id": members.get(task["owner"]),
                             "cad": task.get("cad"), "cad_revision": task.get("revision"),
                             "attribution": (previous or {}).get("pitboard", {}).get("attribution") or
                             ("task creator" if action.get("type") == "task" else "owner or contributor")},
            }, raw)
            self._link(db, "task", task["id"], source_id, digest)
        assets = {file["id"]: self._asset(db, file, members[file["actor"]], raw) for file in board["files"]}
        for log in board["logs"]:
            # Removing a task changes its board label, not the student's original entry or filing.
            digest = sha_bytes(json_bytes(log))
            link = self._linked(db, "log", log["id"])
            if link and digest == link[1]:
                continue
            if link and action.get("type") == "deleteTask":
                self._link(db, "log", log["id"], link[0], digest)
                continue
            source_id = link[0] if link else self.store.new_id("entry")
            previous = self.store._find_current(db, "entries", source_id)[1] if link else None
            task_link = self._linked(db, "task", log["task"]) if log["task"] else None
            if not previous and task_link is None:
                task_link = self._linked(db, "general", "workshop")
                if task_link is None:
                    issue_id = self.store.new_id("issue")
                    self._append(db, "issues", issue_id, {"title": "General workshop entries", "purpose": "Work recorded without a specific task.",
                                                         "authors": [members[log["actor"]]], "state": "open", "state_history": []}, raw)
                    self._link(db, "general", "workshop", issue_id, "")
                    task_link = (issue_id, "")
            submitted = action.get("p", {}) if action.get("type") in {"log", "correctLog"} else {}
            if submitted.get("id") != log["id"]:
                submitted = {}
            body = submitted.get("note") or log["note"]
            if not body.strip():
                body = log["note"]
            fields = self.store._entry_fields(db, {
                "title": previous["title"] if previous else body.strip().splitlines()[0][:100],
                "body": body,
                "entry_type": previous["entry_type"] if previous else
                              {"Test": "test", "Practice": "test", "Meeting": "meeting"}.get(log["category"], "update"),
                "work_date": None if log.get("date_unknown") else log["date"],
                "time_label": "Date unknown" if log.get("date_unknown") else log["date"],
                "assets": [assets[key] for key in log["files"]],
                "decision_basis": submitted.get("why", log["why"]), "test_results": submitted.get("test", log["test"]),
            }, previous)
            context = {"log_id": log["id"], "next_step": submitted.get("next", log["next"]),
                       "receipt_time": log["at"], "category": log["category"], "minutes": log["mins"],
                       "task_id": log.get("task") or (previous or {}).get("pitboard", {}).get("task_id"),
                       "source": "backup" if action.get("type") == "import" else "board"}
            fields.update(authors=previous["authors"] if previous else [members[log["actor"]]],
                          primary_issue=previous["primary_issue"] if previous else task_link[0],
                          related_issues=[], credits=[], contributors=[], relationships=[], pitboard=context)
            if previous:
                reason = log["correction"]["reason"]
                context["corrected_by"] = members[log["correction"]["actor"]]
                for field in ("credits", "contributors", "related_issues"):
                    fields[field] = previous.get(field, [])
                fields.update(correction_reason=reason,
                              relationships=[{"type": "corrects", "target_kind": "entry", "target_id": source_id,
                                              "target_revision": previous["source_revision"], "basis": reason,
                                              "reason": reason}])
            # Only the matching log is evidence for an imported entry, never the private backup.
            request = json_bytes(log) if action.get("type") == "import" else raw
            record = self._append(db, "entries", source_id, fields, request)
            self._link(db, "log", log["id"], record["entry_id"], digest)
        self._checkpoint(db)

    @staticmethod
    def _check_uploads(body):
        action = json.loads(body)
        if action.get("type") not in ("file", "log"):
            return
        payload = action.get("p")
        files = payload.get("files") if isinstance(payload, dict) else None
        if not isinstance(files, list) or len(files) > 6:
            raise WorkflowError("Check the attached files.")
        for file in files:
            name = file.get("name") if isinstance(file, dict) else None
            if (not isinstance(name, str) or not name or name.endswith((" ", "."))
                    or any(c in name for c in "/\\:") or any(ord(c) < 32 for c in name)):
                raise WorkflowError("Choose a safe filename.")
            if Path(name).suffix.lower() in {
                ".exe", ".dll", ".msi", ".com", ".scr", ".pif", ".cmd", ".bat", ".ps1", ".vbs",
                ".vbe", ".wsf", ".lnk", ".url", ".hta", ".reg", ".jar", ".svg", ".iso", ".msp",
            }:
                raise WorkflowError("Executable attachments and shortcuts are not accepted.")

    def request(self, method, path, body, content_type, role, *, devices=False):
        if method == "POST" and path.split("?")[0] == "/api/board":
            self._check_uploads(body)
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self._bootstrap(db)
            if method == "POST" and path.split("?")[0] == "/api/recovery/restore":
                raise WorkflowError("Restore the complete notebook snapshot offline to keep both histories together.", 409)
            before = self._object(db, "board.json")
            db.execute("SAVEPOINT pitboard_action")
            result = self._execute(db, {"type": "fetch", "method": method, "path": path, "contentType": content_type,
                                        "body": base64.b64encode(body).decode("ascii") if body else None, "role": role, "devices": devices})
            if result["status"] >= 400:
                db.execute("ROLLBACK TO pitboard_action")
            elif self._object(db, "board.json") != before:
                self._mirror(db, json.loads(self._object(db, "board.json", True)), body)
            db.execute("RELEASE pitboard_action")
            return result

    def preview(self, file_id):
        with self.store.connection() as db:
            link = self._linked(db, "file", file_id)
            if link is None:
                raise WorkflowError("Photo preview unavailable.", 404)
            source, asset = self.store.asset_file(link[0])
            if asset.get("preview"):
                return self.store.asset_file(link[0], preview=True)[0]
            if asset["mime_type"] in {"image/png", "image/jpeg"}:
                return source
            raise WorkflowError("Photo preview unavailable.", 404)
