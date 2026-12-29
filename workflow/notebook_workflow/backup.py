"""Verified, self-contained snapshots. OneDrive synchronization is external."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import stat
import threading
import time
import uuid

import yaml

from .common import json_bytes, sha_bytes, utc_now

FORMAT = "notebook-backup-v1"
TABLES = ("records", "assets", "captures", "jobs", "syntheses", "pitboard_objects")


def io_path(path):
    """Support nested edition snapshots on Windows without changing stored locators."""
    path = Path(path).absolute()
    if os.name == "nt" and not str(path).startswith("\\\\?\\"):
        return Path("\\\\?\\" + str(path))
    return path


def file_hash(path):
    with io_path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def remove_tree(path, parent):
    path, parent = Path(path), Path(parent).resolve()
    if path.is_symlink() or path.resolve().parent != parent or path.resolve() == parent:
        raise ValueError("Refusing to remove a directory outside its expected parent.")
    def retry_readonly(function, name, error):
        # OneDrive marks locally synced directories read-only on Windows.
        # Only clear that attribute inside the already confined deletion target.
        item = Path(name)
        if (os.name != "nt" or not isinstance(error[1], PermissionError)
                or not item.resolve().is_relative_to(io_path(path).resolve())
                or not (item.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)):
            raise error[1]
        os.chmod(item, item.stat().st_mode | stat.S_IWRITE)
        function(name)
    shutil.rmtree(io_path(path), onerror=retry_readonly)


def contained(root, relative):
    part = PurePosixPath(relative)
    if (not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative
            or part.is_absolute() or any(p in {".", ".."} for p in relative.split("/"))):
        raise ValueError("Unsafe backup path.")
    path = root.joinpath(*part.parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Backup path escapes its directory.")
    cursor = path
    while cursor != root:
        if cursor.is_symlink():
            raise ValueError("Symbolic links are not accepted in notebook backups.")
        cursor = cursor.parent
    return io_path(path)


def database_rows(db):
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    rows = {table: [json.loads(row[0]) for row in db.execute(f"SELECT payload FROM {table} ORDER BY rowid")]
            for table in TABLES if table != "captures" and table in tables}
    rows.setdefault("pitboard_objects", [])
    rows["captures"] = [{"request_id": row[0], "digest": row[1], "record": json.loads(row[2]),
                         "filed_entry_id": row[3], "filed_by": row[4]}
                        for row in db.execute("SELECT request_id,digest,payload,entry_id,filed_by FROM captures ORDER BY rowid")]
    return rows


def references(value):
    if isinstance(value, dict):
        if isinstance(value.get("path"), str) and isinstance(value.get("sha256"), str):
            yield value["path"], value["sha256"]
        for child in value.values():
            yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def source_references(rows):
    refs = {}
    for table in TABLES:
        for record in rows[table]:
            if table == "jobs":
                candidates = list(references(record.get("capture_request", {})))
            else:
                candidates = list(references(record))
            for path, digest in candidates:
                # User JSON is never allowed to select config, credentials or caches.
                if PurePosixPath(path).parts[0] not in {"sources", "capture-requests", "assets", "syntheses"}:
                    raise ValueError("Unexpected source file location.")
                if path in refs and refs[path] != digest:
                    raise ValueError("Conflicting stored source checksums.")
                refs[path] = digest
    return refs


def atomic_json(path, value):
    temporary = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    try:
        with temporary.open("xb") as stream:
            stream.write(json_bytes(value))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def export_yaml(root, rows):
    for directory in ("issues", "assets", "members", "inbox", "editions"):
        contained(root, directory).mkdir(exist_ok=True)
    def write(relative, value):
        path = contained(root, relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")

    latest = {}
    for record in rows["records"]:
        key = next((key for key in ("member_id", "issue_id", "entry_id") if key in record), None)
        if key is None:
            raise ValueError("Unknown source record type.")
        object_id = record[key]
        if key == "entry_id":
            directory = f"issues/{record['primary_issue']}/entries/{object_id}"
            current = directory + "/entry.yaml"
        elif key == "issue_id":
            directory = f"issues/{object_id}"
            current = directory + "/issue.yaml"
        else:
            directory = f"members/{object_id}"
            current = directory + "/member.yaml"
        write(directory + "/revisions/" + record["source_revision"] + ".yaml", record)
        latest[current] = record
    for path, record in latest.items():
        write(path, record)
    for asset in rows["assets"]:
        write("assets/" + asset["asset_id"] + "/metadata.yaml", asset)
    if rows["pitboard_objects"]:
        write("pitboard/objects.yaml", rows["pitboard_objects"])
    for capture in rows["captures"]:
        write("inbox/" + capture["request_id"] + ".yaml", capture)
    for draft in rows["syntheses"]:
        write(f"issues/{draft['issue_id']}/syntheses/{draft['source_revision']}.yaml", draft)
    for job in rows["jobs"]:
        write("editions/" + job["job_id"] + ".yaml", job)


def verify_snapshot(root):
    root = io_path(Path(root).resolve())
    if (root / "COMPLETE").read_text(encoding="utf-8").strip() != file_hash(root / "manifest.json"):
        raise ValueError("Backup is incomplete or its manifest changed.")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("format") != FORMAT or not isinstance(manifest.get("files"), dict):
        raise ValueError("Unknown notebook backup format.")
    if datetime.fromisoformat(manifest["created_at"]).tzinfo is None:
        raise ValueError("Backup timestamp has no timezone.")
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Symbolic link in backup.")
        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
    if actual != set(manifest["files"]) | {"manifest.json", "COMPLETE"}:
        raise ValueError("Backup contains missing or unexpected files.")
    for relative, expected in manifest["files"].items():
        if file_hash(contained(root, relative)) != expected:
            raise ValueError("Backup checksum mismatch: " + relative)
    restore_files = manifest.get("restore_files", [])
    if not {"workflow.sqlite3", "installation.json"}.issubset(restore_files) or not set(restore_files).issubset(manifest["files"]):
        raise ValueError("Incomplete restore file list.")
    for relative in restore_files:
        if relative not in {"workflow.sqlite3", "installation.json"} and PurePosixPath(relative).parts[0] not in {"sources", "assets", "capture-requests", "syntheses", "jobs"}:
            raise ValueError("Unexpected restore file.")
    if json.loads((root / "installation.json").read_text(encoding="utf-8")) != manifest["installation"]:
        raise ValueError("Installation identity differs from the backup manifest.")
    if any(name.startswith("jobs/") and name not in restore_files for name in manifest["files"]):
        raise ValueError("Job restore files are missing.")
    with closing(sqlite3.connect(str(root / "workflow.sqlite3"))) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Backup database integrity check failed.")
        rows = database_rows(db)
    for relative, expected in source_references(rows).items():
        if relative not in restore_files or file_hash(contained(root, relative)) != expected:
            raise ValueError("Original source checksum mismatch: " + relative)
    for job in rows["jobs"]:
        prefix = "jobs/" + job["job_id"] + "/input/"
        for name, field in (("bundle.json", "input_bundle_sha256"), ("syntheses.json", "synthesis_sha256")):
            if job.get(field) and file_hash(contained(root, prefix + name)) != job[field]:
                raise ValueError("Queued edition input checksum mismatch.")
        if job["status"] == "complete":
            from notebook_poc.verify import verify_edition
            output = contained(root, "jobs/" + job["job_id"] + "/output")
            if not verify_edition(output)["ok"]:
                raise ValueError("Completed edition failed verification.")
    return manifest


def restore_snapshot(snapshot, destination, *, active_dir=None):
    snapshot, destination = Path(snapshot).resolve(), Path(destination).resolve()
    if destination.exists() or destination.is_relative_to(snapshot) or snapshot.is_relative_to(destination):
        raise ValueError("Restore requires a new directory outside the backup.")
    if active_dir:
        active = Path(active_dir).resolve()
        if destination.is_relative_to(active) or active.is_relative_to(destination):
            raise ValueError("Restore cannot replace or nest within the running notebook.")
    manifest = verify_snapshot(snapshot)
    staging = destination.with_name(".restore-" + uuid.uuid4().hex)
    staging.mkdir(parents=True)
    try:
        for relative in manifest["restore_files"]:
            target = contained(staging, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(contained(snapshot, relative), target)
            if file_hash(target) != manifest["files"][relative]:
                raise ValueError("Restored file failed checksum verification.")
        # Never start Store while restoring: startup intentionally marks interrupted jobs failed.
        if destination.exists():
            raise ValueError("Restore destination appeared while copying.")
        staging.rename(destination)
    finally:
        if staging.exists():
            remove_tree(staging, destination.parent)
    return {"restored": True, "files": len(manifest["restore_files"]), "destination": str(destination)}


class BackupManager:
    def __init__(self, store, destination=None):
        self.store = store
        self.destination = Path(destination).resolve() if destination else None
        if self.destination and (self.destination.is_relative_to(store.root) or store.root.is_relative_to(self.destination)):
            raise ValueError("Backup destination must be separate from the live notebook.")
        self.mutex = threading.Lock()
        self.state_lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = None
        self.state_path = store.root / "backup-state.json"
        self.state = {"enabled": bool(self.destination), "busy": False, "last_success": None, "snapshot": None,
                      "error": None, "message": "Backups are not configured." if not self.destination else "Waiting for the first verified backup."}
        self.last_signature = None
        if self.destination and self.state_path.is_file():
            try:
                prior = json.loads(self.state_path.read_text(encoding="utf-8"))
                snapshot = contained(self.destination, prior["snapshot"])
                manifest = verify_snapshot(snapshot)
                self.last_signature = manifest["signature"]
                self.state.update(last_success=manifest["created_at"], snapshot=prior["snapshot"],
                                  message="Backup prepared locally for OneDrive.")
            except (OSError, ValueError, KeyError, sqlite3.Error):
                self.state.update(error="The previous backup could not be verified. A new backup will be attempted.")

    def status(self):
        with self.state_lock:
            return dict(self.state)

    def _update(self, **values):
        with self.state_lock:
            self.state.update(values)
            atomic_json(self.state_path, self.state)

    def start(self):
        if self.destination:
            self.thread = threading.Thread(target=self._schedule, name="notebook-backups", daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=2)

    def _schedule(self):
        next_run = 0
        while not self.stop_event.is_set():
            if time.monotonic() >= next_run or self.status().get("error"):
                self.run(force=False)
                next_run = time.monotonic() + 3600
            # Also notices a failed manual backup while the hourly check is not due.
            self.stop_event.wait(60)

    def request(self):
        if not self.destination:
            raise ValueError("Backups are not configured on this server.")
        if not self.mutex.acquire(blocking=False):
            return self.status()
        try:
            self._update(busy=True, message="Preparing a verified local backup…")
        except Exception:
            self.mutex.release()
            raise
        threading.Thread(target=self._requested_run, name="notebook-backup-now", daemon=True).start()
        return self.status()

    def _requested_run(self):
        try:
            self._perform(force=True)
        except Exception as exc:
            self._failed(exc)
        finally:
            self.mutex.release()

    def _failed(self, exc):
        # Details stay on this server. API status does not expose private paths.
        try:
            (self.store.root / "backup-error.txt").write_text(str(exc), encoding="utf-8")
            self._update(busy=False, error="Backup failed. Local entries are retained; check the server backup error and retry.", message="Backup needs attention.")
        except OSError:
            with self.state_lock:
                self.state.update(busy=False, error="Backup failed and its status could not be saved.")

    def run(self, *, force=True):
        if not self.destination or not self.mutex.acquire(blocking=False):
            return self.status()
        try:
            self._update(busy=True, message="Preparing a verified local backup…")
            self._perform(force=force)
        except Exception as exc:
            self._failed(exc)
        finally:
            self.mutex.release()
        return self.status()

    def _perform(self, *, force):
        staging = self.store.root.parent / (".backup-" + uuid.uuid4().hex)
        staging.mkdir()
        pending = None
        try:
            database = staging / "workflow.sqlite3"
            with self.store.connection() as source, closing(sqlite3.connect(database)) as target:
                source.backup(target)
            with closing(sqlite3.connect(database)) as db:
                # Snapshots are self-contained; WAL and SHM files are never copied.
                db.execute("PRAGMA journal_mode=DELETE")
                rows = database_rows(db)
                signature = sha_bytes(("\n".join(db.iterdump())).encode("utf-8") + json_bytes(self.store.identity))
            if not force and signature == self.last_signature and not self.status().get("error"):
                self._update(busy=False, message="No notebook changes since the last verified backup.")
                return
            shutil.copyfile(self.store.root / "installation.json", staging / "installation.json")
            restore_files = {"workflow.sqlite3", "installation.json"}
            for relative, expected in source_references(rows).items():
                source, target = contained(self.store.root, relative), contained(staging, relative)
                if file_hash(source) != expected:
                    raise ValueError("Original source failed its stored checksum: " + relative)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                restore_files.add(relative)
            for job in rows["jobs"]:
                # Inputs are immutable; outputs are included only after completion.
                for folder in ("input", "output") if job["status"] == "complete" else ("input",):
                    relative = "jobs/" + job["job_id"] + "/" + folder
                    source = contained(self.store.root, relative)
                    if not source.is_dir():
                        raise ValueError("Saved job files are missing.")
                    for path in source.rglob("*"):
                        if path.is_symlink():
                            raise ValueError("Symbolic link in saved job.")
                        if path.is_file():
                            name = relative + "/" + path.relative_to(source).as_posix()
                            target = contained(staging, name)
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(path, target)
                            restore_files.add(name)
            export_yaml(staging, rows)
            manifest = {"format": FORMAT, "created_at": utc_now(), "installation": self.store.identity,
                        "signature": signature, "restore_files": sorted(restore_files),
                        "files": {p.relative_to(io_path(staging)).as_posix(): file_hash(p) for p in sorted(io_path(staging).rglob("*")) if p.is_file()}}
            (staging / "manifest.json").write_bytes(json_bytes(manifest))
            (staging / "COMPLETE").write_text(file_hash(staging / "manifest.json") + "\n", encoding="utf-8")
            verify_snapshot(staging)
            self.destination.mkdir(parents=True, exist_ok=True)
            name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid.uuid4().hex[:8]
            pending = self.destination / (".pending-" + name)
            shutil.copytree(io_path(staging), io_path(pending))
            verify_snapshot(pending)
            pending.rename(self.destination / name)
            self._prune()
            self.last_signature = signature
            self._update(busy=False, last_success=manifest["created_at"], snapshot=name, error=None,
                         message="Backup prepared locally for OneDrive.")
        finally:
            if staging.exists():
                remove_tree(staging, self.store.root.parent)
            if pending and pending.exists():
                remove_tree(pending, self.destination)

    def _prune(self):
        candidates = []
        for directory in self.destination.iterdir():
            if not directory.is_dir() or directory.is_symlink() or directory.name.startswith("."):
                continue
            try:
                manifest = verify_snapshot(directory)
                if manifest["installation"] != self.store.identity:
                    continue
                candidates.append((datetime.fromisoformat(manifest["created_at"]), directory))
            except (OSError, ValueError, KeyError, sqlite3.Error):
                continue  # Never delete unrecognized or damaged directories.
        candidates.sort(reverse=True)
        keep = set()
        hours = set()
        for stamp, path in candidates:
            hour = stamp.replace(minute=0, second=0, microsecond=0)
            if hour not in hours and len(hours) < 24:
                keep.add(path)
                hours.add(hour)
        days = set()
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        for stamp, path in candidates:
            if stamp >= cutoff and stamp.date() not in days:
                keep.add(path)
                days.add(stamp.date())
        for _, path in candidates:
            if path not in keep and path.parent.resolve() == self.destination and not path.is_symlink():
                remove_tree(path, self.destination)
