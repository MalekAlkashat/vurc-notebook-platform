"""Versioned editorial writing, separate from the original student records."""

import json

from notebook_poc.latex import markdown_blocks

from .common import WorkflowError, json_bytes, text, utc_now, write_immutable


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS syntheses (
            issue_id TEXT NOT NULL, revision_number INTEGER NOT NULL, payload TEXT NOT NULL,
            PRIMARY KEY(issue_id, revision_number));
        CREATE TRIGGER IF NOT EXISTS syntheses_no_update BEFORE UPDATE ON syntheses
            BEGIN SELECT RAISE(ABORT, 'Synthesis versions are append-only'); END;
        CREATE TRIGGER IF NOT EXISTS syntheses_no_delete BEFORE DELETE ON syntheses
            BEGIN SELECT RAISE(ABORT, 'Synthesis versions are append-only'); END;
    """)


def source_refs(entries, issue_id):
    return [{"entry_id": entry["entry_id"], "source_revision": entry["source_revision"]}
            for entry in entries if entry["primary_issue"] == issue_id]


def reference_set(refs):
    return {(item["entry_id"], item["source_revision"]) for item in refs}


def current(db, entries):
    latest = {}
    for row in db.execute("SELECT payload FROM syntheses ORDER BY revision_number"):
        record = json.loads(row[0])
        latest[record["issue_id"]] = record
    return [{**record, "stale": reference_set(record["sources"]) != reference_set(source_refs(entries, issue_id))}
            for issue_id, record in latest.items()]


def save(store, data, raw=None):
    title = text(data, "title", required=True, max_length=300)
    body = text(data, "body", required=True, max_length=50000)
    try:
        markdown_blocks(body)
    except ValueError as exc:
        raise WorkflowError(str(exc)) from None
    issue_id = text(data, "issue_id", required=True, max_length=100)
    origin = data.get("authorship", "ai_assisted")
    if origin not in {"ai_assisted", "student_written"}:
        raise WorkflowError("Choose how this synthesis was written.")
    with store.connection() as db:
        member = store._member(db, data)
        store._find_current(db, "issues", issue_id)
        entries = store._current(store._bundle(db), "entries")
        sources = source_refs(entries, issue_id)
        if not sources:
            raise WorkflowError("Save an entry for this issue before writing a synthesis.")
        supplied = data.get("sources")
        if (not isinstance(supplied, list) or any(not isinstance(ref, dict) or
                not isinstance(ref.get("entry_id"), str) or not isinstance(ref.get("source_revision"), str) for ref in supplied)):
            raise WorkflowError("Supply the source entries and their revisions.")
        if len(supplied) != len(sources) or reference_set(supplied) != reference_set(sources):
            raise WorkflowError("The source entries changed. Reopen the synthesis and review the latest entries before saving.", 409)
        row = db.execute("SELECT revision_number,payload FROM syntheses WHERE issue_id=? ORDER BY revision_number DESC LIMIT 1", (issue_id,)).fetchone()
        previous = json.loads(row[1]) if row else None
        if data.get("expected_revision") != (previous["source_revision"] if previous else None):
            raise WorkflowError("This synthesis changed. Reopen it before saving your version.", 409)
        if previous and previous["authorship"] == "ai_assisted":
            origin = "ai_assisted"
        figures = data.get("figures", [])
        assets = {asset for entry in entries if entry["primary_issue"] == issue_id for asset in entry["assets"]}
        if not isinstance(figures, list) or len(figures) > 30:
            raise WorkflowError("Supply up to 30 figures.")
        seen = set()
        for figure in figures:
            if not isinstance(figure, dict) or not isinstance(figure.get("asset_id"), str) or figure["asset_id"] not in assets or figure["asset_id"] in seen:
                raise WorkflowError("Each figure must refer to a distinct attachment in this issue.")
            text(figure, "caption", required=True, max_length=1500)
            seen.add(figure["asset_id"])
        number = row[0] + 1 if row else 1
        record = {"issue_id": issue_id, "source_revision": issue_id + "-s" + str(number),
                  "version": number, "title": title, "body": body, "authorship": origin,
                  "status": "draft", "saved_by": member, "saved_at": utc_now(), "test_only": store.test_only,
                  "sources": sources, "figures": figures}
        record["capture_request"] = store._capture_request(raw or json_bytes(data))
        locator = "syntheses/" + record["source_revision"] + ".json"
        record["original_payload"] = {"path": locator, "sha256": write_immutable(store.root / locator, json_bytes(record))}
        db.execute("INSERT INTO syntheses VALUES(?,?,?)", (issue_id, number, json.dumps(record, ensure_ascii=False)))
        return {**record, "stale": False}


def history(store, issue_id):
    with store.connection() as db:
        store._find_current(db, "issues", issue_id)
        return {"revisions": [json.loads(row[0]) for row in db.execute(
            "SELECT payload FROM syntheses WHERE issue_id=? ORDER BY revision_number DESC", (issue_id,))]}
