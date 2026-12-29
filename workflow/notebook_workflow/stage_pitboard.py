"""Rehearse a trusted v12 portable export or combine it with a pre-Pitboard notebook snapshot."""

import argparse
import base64
import json
from pathlib import Path
import re
import tempfile

from .backup import restore_snapshot
from .common import WorkflowError, json_bytes, sha_bytes
from .pitboard import Pitboard
from .store import Store


def require(ok, message):
    if not ok:
        raise ValueError(message)


def distinct(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate field in the backup.")
    return result


def load_uploads(host, db, backup, board):
    for kind, key, files in (
        ("files", "attachments", board["files"]),
        ("cats", "catImages", [x for x in board.get("cats", {}).get("uploads", []) if not x.get("url")]),
    ):
        uploads = backup.get(key, {})
        require(len(files) == len(uploads) and set(uploads) == {x["id"] for x in files},
                "Missing or unexpected uploads in the backup.")
        for file in files:
            ident = file["id"]
            require(re.fullmatch("[0-9a-f]{24}", ident), "Invalid upload identifier.")
            header, _, encoded = uploads[ident].partition(",")
            require(header.startswith("data:") and header.endswith(";base64"), "Invalid upload format.")
            content = base64.b64decode(encoded, validate=True)
            metadata = {}
            if kind == "files":
                require(0 < len(content) == file["size"] <= 25_000_000, "Incorrect file length.")
            else:
                mime = file["mime"]
                require(mime in {"image/jpeg", "image/png", "image/gif", "image/webp"} and
                        header == f"data:{mime};base64" and 0 < len(content) <= 8_000_000, "Incorrect image type or size.")
                metadata = {"contentType": mime}
            host._put(db, kind + "/" + ident, content, metadata)


def combine(store, source, mapping):
    raw = Path(source).read_bytes()
    backup = json.loads(raw, object_pairs_hook=distinct)
    board = backup["board"]
    require(backup["version"] == 2 and board["workshopVersion"] == 3 and "notebookSource" not in board,
            "Expected a Pitboard v12 portable JSON backup (version 2).")
    require(len(board["names"]) == len(set(board["names"])) == len(board["roles"]) == 10,
            "Expected ten distinct profiles.")
    for group in ("tasks", "logs", "files", "steps", "runs"):
        ids = [item["id"] for item in board[group]]
        require(len(ids) == len(set(ids)) and all(re.fullmatch("[a-zA-Z0-9_-]{1,70}", key) for key in ids),
                "Invalid or duplicate Pitboard record ID.")
    tasks = {task["id"] for task in board["tasks"]}
    for item in board["logs"] + board["files"]:
        require(type(item["actor"]) is int and 0 <= item["actor"] < 10, "Unmapped writer.")
        require(not item["task"] or item["task"] in tasks, "Unknown task reference.")
    for log in board["logs"]:
        require(set(log["files"]) <= set(backup["attachments"]), "A log attachment is missing.")

    host = Pitboard(store)
    try:
        with store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            require(not db.execute("SELECT 1 FROM pitboard_objects").fetchone(),
                    "The notebook snapshot already has a Pitboard. Refusing to overlay a second board.")
            members = store._current(store._bundle(db), "members")
            require(set(mapping) <= {m["display_name"] for m in members}, "Unknown notebook name in the mapping.")
            for member in members:
                name = member["display_name"]
                target = mapping.get(name, name)
                if target is None:
                    # Explicit archive-only selection. Never infer this from a missing match.
                    ident = member["member_id"]
                    for table in ("records", "assets", "captures", "syntheses", "jobs"):
                        skip = " AND source_group != 'members'" if table == "records" else ""
                        used = db.execute(f"SELECT 1 FROM {table} WHERE instr(payload, ?) > 0" + skip,
                                          (ident,)).fetchone()
                        require(not used, "A referenced writer needs a Pitboard profile.")
                    require(not db.execute("SELECT 1 FROM captures WHERE filed_by=?", (ident,)).fetchone(),
                            "A filing writer needs a Pitboard profile.")
                    host._link(db, "archive_member", ident, ident, sha_bytes(json_bytes(name)))
                    continue
                require(target in board["names"], "Map each notebook display name to a Pitboard name with --profile-map.")
                index = board["names"].index(target)
                require(not host._linked(db, "profile", index), "Two notebook profiles map to one writer.")
                host._link(db, "profile", index, member["member_id"], sha_bytes(json_bytes(target)))
            load_uploads(host, db, backup, board)
            host._put(db, "imports/v12.json", raw)
            board["activeProfiles"] = list(range(10))
            host._put(db, "board.json", json_bytes(board))
            # Include existing notebook records in the board before writing the imported rows.
            host._bootstrap(db)
            combined = json.loads(host._object(db, "board.json", True))
            host._mirror(db, combined, json_bytes({"type": "import", "backup_sha256": sha_bytes(raw)}))
            for log in board["logs"]:
                link = host._linked(db, "log", log["id"])
                _, entry = store._find_current(db, "entries", link[0])
                require(entry["body"] == log["note"] and entry["submitted_at"] == log["at"]
                        and entry["work_time"]["start"] == log["date"]
                        and entry["authors"] == [host._linked(db, "profile", log["actor"])[0]]
                        and entry["assets"] == [host._linked(db, "file", k)[0] for k in log["files"]],
                        "Imported entry did not match its source.")
            for file in board["files"]:
                asset_id = host._linked(db, "file", file["id"])[0]
                record = json.loads(db.execute("SELECT payload FROM assets WHERE asset_id=?", (asset_id,)).fetchone()[0])
                require(record["sha256"] == host._object(db, "files/" + file["id"])["sha256"],
                        "Imported asset did not match its source.")
        return {"pitboard_revision": board["rev"], "profiles": len(board["names"]), "tasks": len(board["tasks"]),
                "verified_logs": len(board["logs"]), "verified_files": len(board["files"]),
                "interface_images": len(backup.get("catImages", {})), "total_entries": len(store.state()["entries"])}
    finally:
        host.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--notebook-snapshot", type=Path)
    parser.add_argument("--profile-map", type=Path, help="Private JSON mapping full notebook names to exact board names")
    parser.add_argument("--destination", type=Path, help="New directory only. Omit for a temporary rehearsal.")
    args = parser.parse_args()
    dest = args.destination
    if dest and (dest.exists() or dest.is_symlink() or not args.notebook_snapshot):
        parser.error("Staging requires a new destination and a verified notebook snapshot.")
    if dest and dest.resolve().is_relative_to(args.notebook_snapshot.resolve()):
        parser.error("Use a destination outside the snapshot.")
    with tempfile.TemporaryDirectory(dir=dest.parent if dest else None) as temp:
        data = Path(temp) / "data"
        if args.notebook_snapshot:
            restore_snapshot(args.notebook_snapshot, data)
        mapping = json.loads(args.profile_map.read_bytes(), object_pairs_hook=distinct) if args.profile_map else {}
        report = combine(Store(data), args.source, mapping)
        if dest:
            if dest.exists() or dest.is_symlink():
                raise ValueError("Destination appeared during staging.")
            data.rename(dest)
        print(json.dumps({"staged": bool(dest), **report}))


if __name__ == "__main__":
    try:
        main()
    except (WorkflowError, ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit(f"Staging failed: {exc}") from None
