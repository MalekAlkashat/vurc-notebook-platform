"""Offline source integrity and edition selection; engineering judgments stay human-owned."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

VERSION = "0.1.0"
GROUP_IDS = {
    "members": "member_id", "issues": "issue_id", "entries": "entry_id",
    "credits": "credit_id", "summaries": "summary_id", "parts": "part_id",
}
KINDS = {group[:-1] if group != "entries" else "entry": group for group in GROUP_IDS}
KINDS.update({"summary": "summaries", "asset": "assets"})
RELATION_TYPES = {"follows", "tests", "informs", "changes", "retests", "corrects", "supersedes", "supports"}
ENTRY_TYPES = {"update", "test", "decision", "meeting", "competition"}
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")
RFC3339_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
INSTANT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?$")


def _is_id(value):
    return isinstance(value, str) and bool(ID_RE.fullmatch(value))


def _receipt(value):
    if not isinstance(value, str) or not RFC3339_RE.fullmatch(value):
        raise ValueError("must be an offset-bearing RFC3339 receipt")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _bound(value):
    if not isinstance(value, str):
        raise ValueError("time bound must be a string")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value)
    if INSTANT_RE.fullmatch(value):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    raise ValueError("bound must be ISO date or ISO instant, with original offset if known")


def _key(record, group):
    rid, rev = record.get(GROUP_IDS[group]), record.get("source_revision")
    return (rid if isinstance(rid, str) else None, rev if isinstance(rev, str) else None)


def _index(bundle):
    indexes = {}
    for group, field in GROUP_IDS.items():
        values = bundle.get(group, [])
        indexes[group] = {_key(r, group): r for r in values if isinstance(r, dict)} if isinstance(values, list) else {}
    indexes["assets"] = {r.get("asset_id"): r for r in bundle.get("assets", []) if isinstance(r, dict) and isinstance(r.get("asset_id"), str)} if isinstance(bundle.get("assets"), list) else {}
    indexes["events"] = {r.get("event_id"): r for r in bundle.get("events", []) if isinstance(r, dict) and isinstance(r.get("event_id"), str)} if isinstance(bundle.get("events"), list) else {}
    return indexes


def _safe_file(base_dir, locator):
    if not isinstance(locator, str) or not locator or Path(locator).is_absolute():
        raise ValueError("locator must be a nonempty relative bundle path")
    base = Path(base_dir).resolve()
    path = (base / locator).resolve()
    if not path.is_relative_to(base):
        raise ValueError("locator escapes the source bundle")
    if not path.is_file():
        raise ValueError("referenced bytes are unavailable")
    return path


def asset_locator(asset):
    """Return one canonical locator; aliases may never choose different source bytes."""
    if "original_locator" in asset and "path" in asset and asset["original_locator"] != asset["path"]:
        raise ValueError("asset path and original_locator aliases disagree")
    locator = asset.get("original_locator", asset.get("path"))
    if not isinstance(locator, str) or not locator or Path(locator).is_absolute():
        raise ValueError("asset locator must be a nonempty relative bundle path")
    if ".." in Path(locator).parts:
        raise ValueError("asset locator may not traverse outside its bundle directory")
    return locator


def _finding(code, record_id, revision, message, **extra):
    return {"code": code, "id": record_id, "revision": revision, "message": message, **extra}


def _finish(report):
    for key in ("blockers", "evidence_gaps"):
        unique = {json.dumps(item, sort_keys=True): item for item in report[key]}
        report[key] = sorted(unique.values(), key=lambda f: (str(f.get("id")), str(f.get("revision")), f["code"], f["message"]))
    report["ok"] = not report["blockers"]
    return report


def _relationship_target(link, indexes):
    if not isinstance(link, dict):
        raise ValueError("relationship must be an object")
    target_id = link.get("target_id")
    revision = link.get("target_revision")
    kind = link.get("target_kind")
    if not _is_id(target_id) or (revision is not None and not _is_id(revision)):
        raise ValueError("relationship target ID/revision must use stable string IDs")
    if kind is not None and not isinstance(kind, str):
        raise ValueError("target_kind must be a string")
    if kind is not None and kind not in KINDS:
        raise ValueError("unknown typed target_kind")
    groups = [KINDS[kind]] if kind is not None else [*GROUP_IDS, "assets"]
    found = []
    for group in groups:
        key = target_id if group == "assets" else (target_id, revision)
        if key in indexes[group]:
            found.append((group, key))
    if len(found) != 1:
        raise ValueError("relationship target ID/revision does not resolve uniquely")
    if found[0][0] != "assets" and not _is_id(revision):
        raise ValueError("versioned relationship target requires target_revision")
    if found[0][0] == "assets" and revision is not None:
        raise ValueError("assets use their immutable ID/hash, not source_revision")
    return found[0]


def _time_findings(record, bad, gap):
    time = record.get("work_time")
    if not isinstance(time, dict):
        bad("VI-time", "work_time must be an object")
        return
    precision = time.get("precision")
    if not isinstance(precision, str) or precision not in {"instant", "date_only", "range", "unknown"}:
        bad("VI-time", "invalid work_time precision")
        return
    if not isinstance(time.get("reported_label"), str) or not time["reported_label"].strip():
        bad("VI-time", "original reported_label must be retained")
    if "start" not in time or "end" not in time or "timezone" not in time:
        bad("VI-time", "start, end and timezone must be explicit, using null for unknowns")
    if time.get("timezone") is not None and not isinstance(time["timezone"], str):
        bad("VI-time", "timezone must be a string or null")
    bounds = []
    for field in ("start", "end"):
        value = time.get(field)
        if value is not None:
            try:
                bounds.append((field, _bound(value)))
            except ValueError as exc:
                bad("VI-time", str(exc))
    start, end = time.get("start"), time.get("end")
    if precision == "unknown":
        if start is not None or end is not None:
            bad("VI-time", "unknown time must not carry invented bounds")
        gap("VE-time", "Work timing is explicitly unknown; retain an undated navigation group.")
    elif precision == "date_only":
        if not isinstance(start, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", start) or end is not None:
            bad("VI-time", "date_only requires an exact date start and null end")
    elif precision == "instant":
        if not isinstance(start, str) or not INSTANT_RE.fullmatch(start) or end is not None:
            bad("VI-time", "instant requires an instant start and null end")
        elif not RFC3339_RE.fullmatch(start):
            gap("VE-time-zone", "Instant has no known offset; preserve literal clock label without assuming a zone.")
    elif not bounds:
        bad("VI-time", "range requires at least one reported bound")
    if precision == "range" and len(bounds) == 1:
        gap("VE-time-bound", "Range has one unknown bound; preserve it visibly.")
    if len(bounds) == 2:
        a, b = bounds[0][1], bounds[1][1]
        if isinstance(a, datetime) != isinstance(b, datetime):
            gap("VE-time-range", "Range bounds have mixed precision; causal duration is unassessed.")
        else:
            try:
                if a > b:
                    bad("VI-time", "range end precedes start")
            except TypeError:
                gap("VE-time-zone", "Range has mixed known/unknown offsets; preserve both literal bounds.")
    late = record.get("late_status")
    if not isinstance(late, str) or late not in {"on_time", "late", "possible_late", "unknown"}:
        bad("VI-late", "late_status must be explicit and use the pack enum")
    if late in {"unknown", "possible_late"}:
        gap("VE-late", "Late status is unconfirmed; retain the source label.")


def validate_bundle(bundle, base_dir, publication=False):
    """Capture report. Held revisions stay in the bundle; evidence gaps do not hold them."""
    report = {"ok": False, "blockers": [], "evidence_gaps": [], "eligible": [], "held": []}
    if not isinstance(bundle, dict):
        report["blockers"].append(_finding("VI-shape", None, None, "bundle must be an object"))
        return _finish(report)
    root_bad = lambda code, message: report["blockers"].append(_finding(code, None, None, message))
    if bundle.get("schema_version") != VERSION:
        root_bad("VI-schema", "unsupported schema_version")
    if type(bundle.get("test_only")) is not bool:
        root_bad("VI-shape", "test_only must be an explicit boolean")
    team = bundle.get("team")
    if not isinstance(team, dict) or not _is_id(team.get("team_id")) or not isinstance(team.get("name"), str) or not team.get("name", "").strip():
        root_bad("VI-team", "supplied team identity/name are required")
    for group in [*GROUP_IDS, "assets", "events", "editions"]:
        if not isinstance(bundle.get(group), list):
            root_bad("VI-shape", f"{group} must be an array")
    if any(f["code"] == "VI-shape" for f in report["blockers"]):
        return _finish(report)
    indexes = _index(bundle)
    if publication:
        if not isinstance(team, dict) or bundle.get("test_only") or str(team.get("team_id", "")).startswith("TEST-"):
            root_bad("VP-test-only", "TEST fixtures and unknown team identity cannot enter publication mode")
    assets_seen = set()
    asset_errors = {}
    for asset in bundle["assets"]:
        if not isinstance(asset, dict):
            root_bad("VI-shape", "asset must be an object")
            continue
        aid = asset.get("asset_id") if isinstance(asset.get("asset_id"), str) else None
        problems = []
        if not _is_id(aid):
            problems.append("asset_id must be a stable ID")
        if aid in assets_seen:
            problems.append("duplicate immutable asset_id")
        assets_seen.add(aid)
        if not isinstance(asset.get("status"), str) or asset.get("status") not in {"verified", "pending", "missing", "unreadable"}:
            problems.append("asset status must use the pack enum")
        if not isinstance(asset.get("mime_type"), str) or "/" not in asset.get("mime_type", ""):
            problems.append("asset MIME type must be explicit")
        try:
            locator = asset_locator(asset)
        except ValueError as exc:
            problems.append(str(exc))
            locator = None
        if asset.get("status") != "verified":
            problems.append("referenced asset is pending, missing or unreadable")
        else:
            try:
                path = _safe_file(base_dir, locator)
                if not isinstance(asset.get("sha256"), str) or not HASH_RE.fullmatch(asset["sha256"]):
                    raise ValueError("verified asset requires SHA256")
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != asset["sha256"]:
                    raise ValueError("asset bytes do not match declared SHA256")
                mime = asset.get("mime_type")
                if mime in {"image/heic", "image/webp", "image/avif", "image/tiff", "image/bmp", "image/gif"} or asset.get("preview") is not None:
                    if not isinstance(mime, str) or not mime.startswith("image/"):
                        raise ValueError("Only images can provide a JPEG preview")
                    preview = asset.get("preview")
                    if not isinstance(preview, dict) or preview.get("path") != f"assets/{aid}/preview.jpg":
                        raise ValueError("Image asset requires its generated JPEG preview")
                    jpg = _safe_file(base_dir, preview["path"]).read_bytes()
                    if not (jpg.startswith(b"\xff\xd8") and jpg.endswith(b"\xff\xd9")
                            and hashlib.sha256(jpg).hexdigest() == preview.get("sha256")):
                        raise ValueError("Image preview bytes failed verification")
                if mime == "image/png" and (not data.startswith(b"\x89PNG\r\n\x1a\n") or b"IEND" not in data):
                    raise ValueError("PNG asset is not a readable complete image container")
                if mime == "image/jpeg" and (not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9")):
                    raise ValueError("JPEG asset is not a readable complete image container")
                if mime == "application/pdf" and (not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]):
                    raise ValueError("PDF asset is not a readable complete document container")
                if isinstance(mime, str) and mime.startswith("text/"):
                    data.decode("utf-8")
            except (ValueError, OSError, UnicodeError) as exc:
                problems.append(str(exc))
        if publication and (str(aid).startswith("TEST-") or asset.get("test_only")):
            problems.append("TEST asset cannot enter publication mode")
        asset_errors[aid] = problems
        for message in problems:
            report["blockers"].append(_finding("VI-asset", aid, None, message))
        if asset.get("status") == "verified" and not asset.get("caption"):
            report["evidence_gaps"].append(_finding("VE-caption", aid, None, "Verified asset has no source caption; no caption is invented."))
    graph = {}
    record_groups = {}
    for group, id_field in GROUP_IDS.items():
        seen = set()
        for record in bundle[group]:
            if not isinstance(record, dict):
                root_bad("VI-shape", f"{group} record must be an object")
                continue
            rid, rev = _key(record, group)
            key = (rid, rev)
            record_groups[(group, key)] = record
            bad = lambda code, message: report["blockers"].append(_finding(code, rid, rev, message))
            gap = lambda code, message: report["evidence_gaps"].append(_finding(code, rid, rev, message))
            if not _is_id(rid) or not _is_id(rev):
                bad("VI-id", "record ID and source_revision must be stable string IDs")
            if key in seen:
                bad("VI-duplicate", "duplicate record ID/source_revision")
            seen.add(key)
            if publication and (str(rid).startswith("TEST-") or record.get("test_only")):
                bad("VP-test-only", "TEST source record cannot enter publication mode")
            try:
                submitted = _receipt(record.get("submitted_at"))
                received = _receipt(record.get("revision_received_at"))
                if received < submitted:
                    bad("VI-receipt", "revision receipt precedes original submission")
            except ValueError as exc:
                bad("VI-receipt", str(exc))
            payload = record.get("original_payload")
            try:
                if not isinstance(payload, dict) or not isinstance(payload.get("sha256"), str) or not HASH_RE.fullmatch(payload["sha256"]):
                    raise ValueError("original_payload requires relative path and SHA256")
                data = _safe_file(base_dir, payload.get("path")).read_bytes()
                if hashlib.sha256(data).hexdigest() != payload["sha256"]:
                    raise ValueError("original source bytes fail SHA256 verification")
                original = json.loads(data)
                ignored = {"original_payload", "record_status"}
                if isinstance(original, dict) and "review_flags" not in original:
                    ignored.add("review_flags")
                expected = {k: v for k, v in record.items() if k not in ignored}
                original_source = {k: v for k, v in original.items() if k not in ignored} if isinstance(original, dict) else original
                if original_source != expected:
                    raise ValueError("exported source fields differ from immutable original payload")
            except (ValueError, OSError, UnicodeError) as exc:
                bad("VI-source", str(exc))
            authors = record.get("authors", [])
            if group != "members" and (not isinstance(authors, list) or not authors):
                bad("VI-author", "nonempty source-supplied writer IDs are required")
                authors = []
            if not isinstance(authors, list):
                bad("VI-author", "authors must be an array")
                authors = []
            for author in authors:
                if not _is_id(author) or not any(member == author for member, _ in indexes["members"]):
                    bad("VI-author", "writer ID does not resolve to a supplied member")
                elif not any(member == author and source.get("student") is True for (member, _), source in indexes["members"].items()):
                    bad("VI-author", "notebook substance writers must be supplied student members")
            contributors = record.get("contributors", [])
            if not isinstance(contributors, list) or any(not _is_id(c) or not any(member == c for member, _ in indexes["members"]) for c in contributors):
                bad("VI-contributor", "contributors must resolve to supplied members independently of writers")
            if group == "members":
                if not isinstance(record.get("display_name"), str) or not record.get("display_name", "").strip():
                    bad("VI-member", "member display_name must identify the writer")
                if type(record.get("student")) is not bool:
                    bad("VI-member", "student status must be an explicit source boolean")
            elif group == "entries":
                for field in ("title", "body"):
                    if not isinstance(record.get(field), str) or not record.get(field, "").strip():
                        bad("VI-entry", f"source {field} must be nonempty text")
                if not isinstance(record.get("entry_type"), str) or record.get("entry_type") not in ENTRY_TYPES:
                    bad("VI-entry", "entry_type must use the pack enum")
                issue = record.get("primary_issue")
                if not _is_id(issue) or not any(i == issue for i, _ in indexes["issues"]):
                    bad("VI-issue", "exactly one primary issue must resolve")
                related = record.get("related_issues", [])
                if not isinstance(related, list) or any(not _is_id(i) or not any(x == i for x, _ in indexes["issues"]) for i in related):
                    bad("VI-issue", "related_issues must contain resolved issue IDs")
                elif issue in related or len(set(related)) != len(related):
                    bad("VI-issue", "related issues must be unique secondary links")
                _time_findings(record, bad, gap)
                fields = {"test": ("test_question", "test_method", "test_configuration", "test_results"), "decision": ("decision_choice", "decision_basis")}.get(record.get("entry_type") if isinstance(record.get("entry_type"), str) else "", ())
                for field in fields:
                    if field in record and record[field] is not None and not isinstance(record[field], str):
                        bad("VI-source-type", f"source {field} must be verbatim text or null")
                    if not isinstance(record.get(field), str) or not record.get(field, "").strip():
                        gap("VE-evidence", f"Source {field} is unreported; engineering completeness remains unassessed.")
            elif group == "issues":
                for field in ("title", "purpose"):
                    if not isinstance(record.get(field), str) or not record.get(field, "").strip():
                        bad("VI-issue", f"issue {field} must be source text")
                if not isinstance(record.get("state"), str) or record.get("state") not in {"open", "paused", "resolved", "abandoned"}:
                    bad("VI-issue", "issue state must use the pack enum")
                if isinstance(record.get("state"), str) and record.get("state") in {"resolved", "abandoned"} and not record.get("closure_reason"):
                    gap("VE-issue", "Issue closure reason is unreported; no engineering resolution is inferred.")
            elif group == "summaries":
                if not isinstance(record.get("summary_type"), str) or record.get("summary_type") not in {"season", "code"} or not isinstance(record.get("body"), str) or not record.get("body", "").strip():
                    bad("VI-summary", "summary requires season/code type and verbatim source body")
                highlights = record.get("highlights", [])
                if not isinstance(highlights, list):
                    bad("VI-summary", "summary highlights must be revision-pinned references")
                else:
                    for ref in highlights:
                        if not isinstance(ref, dict) or not _is_id(ref.get("entry_id", ref.get("id"))) or not _is_id(ref.get("source_revision", ref.get("revision"))) or (ref.get("entry_id", ref.get("id")), ref.get("source_revision", ref.get("revision"))) not in indexes["entries"]:
                            bad("VI-summary", "summary highlight entry/revision is unresolved")
                source_ids = record.get("source_entry_ids", [])
                if not isinstance(source_ids, list) or any(not _is_id(entry_id) or not any(rid == entry_id for rid, _ in indexes["entries"]) for entry_id in source_ids):
                    bad("VI-summary", "summary source_entry_ids must resolve supplied entry identities")
            elif group == "credits":
                if not isinstance(record.get("source"), str) or not record.get("source", "").strip():
                    bad("VI-credit", "credit identifiable source must be explicit")
                if record.get("current_use") is not None and type(record.get("current_use")) is not bool:
                    bad("VI-credit", "current_use must be boolean or null")
                if record.get("current_use") is None:
                    gap("VE-credit", "Current use is unconfirmed; preserve the historical credit.")
                note = record.get("student_use_note", record.get("use_note"))
                if not note:
                    gap("VE-credit", "Source use/adaptation note is unreported.")
                elif not isinstance(note, str):
                    bad("VI-source-type", "source use_note must be verbatim text")
            elif group == "parts":
                used = record.get("current_use", record.get("used"))
                if type(used) is not bool:
                    bad("VI-part", "part current_use status must be an explicit boolean")
                if used and (not record.get("drawings", record.get("drawing_assets")) or not record.get("design_provenance") or not record.get("construction_provenance")):
                    gap("VE-part", "Used fabricated-part documentation is incomplete; event readiness remains unassessed.")
                for field in ("design_provenance", "construction_provenance"):
                    refs = record.get(field, [])
                    if not isinstance(refs, list) or any(not isinstance(ref, dict) or not _is_id(ref.get("entry_id")) or not _is_id(ref.get("source_revision")) or (ref.get("entry_id"), ref.get("source_revision")) not in indexes["entries"] for ref in refs):
                        bad("VI-part", "part provenance must resolve exact source entry revisions")
                makers = record.get("makers", [])
                if not isinstance(makers, list) or any(not _is_id(m) or not any(member == m for member, _ in indexes["members"]) for m in makers):
                    bad("VI-part", "part maker IDs must resolve supplied members")
            for field in ("assets", "drawing_assets", "drawings"):
                references = record.get(field, [])
                if not isinstance(references, list):
                    bad("VI-asset", f"{field} must be an array of immutable asset IDs")
                    continue
                for aid in references:
                    if not _is_id(aid) or aid not in indexes["assets"]:
                        bad("VI-asset", "referenced asset ID is unresolved")
                    elif asset_errors.get(aid):
                        bad("VI-asset", f"referenced asset {aid} is not integrity-complete")
            code_references = record.get("code_references", [])
            if "code_reference" in record:
                code_references = [record["code_reference"], *code_references] if isinstance(code_references, list) else None
            if not isinstance(code_references, list):
                bad("VI-code", "code references must be exact asset reference objects")
            else:
                for ref in code_references:
                    if not isinstance(ref, dict) or not _is_id(ref.get("asset_id")) or ref["asset_id"] not in indexes["assets"]:
                        bad("VI-code", "code reference asset identity is unresolved")
                        continue
                    asset = indexes["assets"][ref["asset_id"]]
                    if ref.get("sha256") != asset.get("sha256") or asset_errors.get(ref["asset_id"]):
                        bad("VI-code", "exact code reference bytes/hash do not resolve a verified asset")
                    try:
                        locator = asset_locator(asset)
                        if any(ref[field] != locator for field in ("path", "locator") if field in ref):
                            bad("VI-code", "code reference locator disagrees with its canonical immutable asset")
                    except ValueError:
                        bad("VI-code", "code asset has divergent locator aliases")
            credit_ids = record.get("credits", [])
            if not isinstance(credit_ids, list) or any(not _is_id(c) or not any(x == c for x, _ in indexes["credits"]) for c in credit_ids):
                bad("VI-credit", "credit IDs must resolve to supplied source records")
            links = record.get("relationships", [])
            if not isinstance(links, list):
                bad("VI-link", "relationships must be an array")
                links = []
            vertex = (group, key)
            graph.setdefault(vertex, [])
            for link in links:
                if not isinstance(link, dict) or not isinstance(link.get("type"), str) or link.get("type") not in RELATION_TYPES:
                    bad("VI-link", "relationship type must use the pack vocabulary")
                    continue
                try:
                    target_group, target = _relationship_target(link, indexes)
                    if (target_group, target) == vertex:
                        bad("VI-self-link", "same-revision self relationship is prohibited")
                    elif target_group == "assets" and asset_errors.get(target):
                        bad("VI-link", "relationship asset target is not integrity-complete")
                    elif link["type"] in {"corrects", "supersedes"}:
                        graph[vertex].append((target_group, target))
                except ValueError as exc:
                    bad("VI-link", str(exc))
            for flag in record.get("review_flags", []) if isinstance(record.get("review_flags", []), list) else []:
                if isinstance(flag, dict) and isinstance(flag.get("message"), str):
                    gap(str(flag.get("code", "VE-review")), flag["message"])
    for group in GROUP_IDS:
        by_id = {}
        for (rid, revision), record in indexes[group].items():
            by_id.setdefault(rid, []).append(record)
        for rid, versions in by_id.items():
            if len({json.dumps(r.get("submitted_at"), sort_keys=True) for r in versions}) != 1:
                for record in versions:
                    report["blockers"].append(_finding("VI-receipt", rid, record.get("source_revision"), "source revisions changed the immutable original submission receipt"))
            try:
                first = min(versions, key=lambda r: _receipt(r.get("revision_received_at")))
                if _receipt(first.get("submitted_at")) != _receipt(first.get("revision_received_at")):
                    report["blockers"].append(_finding("VI-receipt", rid, first.get("source_revision"), "first captured revision receipt must equal original submission receipt"))
            except ValueError:
                pass
    visiting, visited, cyclic = [], set(), set()
    def visit(vertex):
        if vertex in visiting:
            cyclic.update(visiting[visiting.index(vertex):])
            return
        if vertex in visited:
            return
        visiting.append(vertex)
        for target in graph.get(vertex, []):
            visit(target)
        visiting.pop()
        visited.add(vertex)
    for vertex in graph:
        visit(vertex)
    for group, (rid, rev) in cyclic:
        report["blockers"].append(_finding("VI-cycle", rid, rev, "corrects/supersedes chain has a revision-level cycle"))
    event_seen = set()
    for event in bundle["events"]:
        if not isinstance(event, dict):
            root_bad("VI-event", "event must be an object")
            continue
        eid = event.get("event_id") if isinstance(event.get("event_id"), str) else None
        bad = lambda message: report["blockers"].append(_finding("VI-event", eid, None, message))
        if not _is_id(eid) or eid in event_seen:
            bad("event_id must be a unique stable ID")
        event_seen.add(eid)
        try:
            date.fromisoformat(event.get("date", ""))
        except (ValueError, TypeError):
            bad("event date must be an exact ISO date")
        for field, group, id_field in (("summary_snapshots", "summaries", "summary_id"), ("credit_snapshots", "credits", "credit_id")):
            snapshots = event.get(field, [])
            if not isinstance(snapshots, list):
                bad("event snapshots must be arrays")
            else:
                for ref in snapshots:
                    if not isinstance(ref, dict) or not _is_id(ref.get(id_field)) or not _is_id(ref.get("source_revision")) or (ref.get(id_field), ref.get("source_revision")) not in indexes[group]:
                        bad("submitted summary/credit snapshot revision is unresolved")
        recap = event.get("recap")
        if not isinstance(recap, dict) or not _is_id(recap.get("entry_id")) or not _is_id(recap.get("source_revision")) or (recap.get("entry_id"), recap.get("source_revision")) not in indexes["entries"]:
            bad("event requires its revision-pinned dated recap entry")
        artifacts = event.get("submitted_artifacts", [])
        if not isinstance(artifacts, list) or not artifacts or any(not _is_id(a) or a not in indexes["assets"] or asset_errors.get(a) for a in artifacts):
            bad("original submitted artifacts must resolve to verified immutable assets")
    held = {(f["id"], f["revision"]) for f in report["blockers"] if f["revision"] is not None}
    for group in GROUP_IDS:
        for rid, rev in sorted(indexes[group], key=lambda k: (str(k[0]), str(k[1]))):
            target = "held" if (rid, rev) in held else "eligible"
            report[target].append({"id": rid, "revision": rev})
    return _finish(report)


def select_records(bundle, edition_id):
    """Resolve an explicit frozen edition, including revision-pinned history dependencies."""
    editions = [e for e in bundle.get("editions", []) if isinstance(e, dict) and e.get("edition_id") == edition_id]
    if len(editions) != 1:
        raise ValueError("edition ID does not resolve uniquely")
    edition = editions[0]
    indexes = _index(bundle)
    selected = {group: [] for group in GROUP_IDS}
    for group in GROUP_IDS:
        for ref in edition.get("selected", {}).get(group, []):
            key = (ref["id"], ref["revision"])
            if key not in indexes[group]:
                raise ValueError(f"selected {group} ID/revision is unresolved: {key}")
            selected[group].append(indexes[group][key])
        selected["history_" + group] = []
    selected["assets"] = [indexes["assets"][aid] for aid in edition.get("assets", [])]
    selected["events"] = [indexes["events"][eid] for eid in edition.get("events", [])]
    queued = [(g, r) for g in GROUP_IDS for r in selected[g]]
    for event in selected["events"]:
        for field, group, id_field in (("summary_snapshots", "summaries", "summary_id"), ("credit_snapshots", "credits", "credit_id"), ("recap", "entries", "entry_id")):
            refs = [event[field]] if field == "recap" else event.get(field, [])
            for ref in refs:
                queued.append((group, indexes[group][(ref[id_field], ref["source_revision"])]))
    processed = set()
    while queued:
        group, record = queued.pop(0)
        key = _key(record, group)
        if (group, key) in processed:
            continue
        processed.add((group, key))
        if record not in selected[group]:
            selected["history_" + group].append(record)
        for link in record.get("relationships", []):
            target_group, target = _relationship_target(link, indexes)
            if target_group in GROUP_IDS:
                queued.append((target_group, indexes[target_group][target]))
        if group == "summaries":
            for ref in record.get("highlights", []):
                queued.append(("entries", indexes["entries"][(ref.get("entry_id", ref.get("id")), ref.get("source_revision", ref.get("revision")))]))
        if group == "parts":
            for ref in record.get("design_provenance", []) + record.get("construction_provenance", []):
                queued.append(("entries", indexes["entries"][(ref["entry_id"], ref["source_revision"])]))
    for group in GROUP_IDS:
        selected["history_" + group].sort(key=lambda r: _key(r, group))
    return selected


def validate_edition(bundle, edition_id, base_dir, publication=False):
    """Validate export dependencies; omitted held source records do not block a valid draft."""
    capture = validate_bundle(bundle, base_dir, publication=publication)
    report = {"ok": False, "blockers": [], "evidence_gaps": [], "eligible": capture["eligible"], "held": capture["held"]}
    for finding in capture["blockers"]:
        if finding["id"] is None or finding["code"] == "VI-duplicate":
            report["blockers"].append(finding)
    editions = [e for e in bundle.get("editions", []) if isinstance(e, dict) and e.get("edition_id") == edition_id] if isinstance(bundle, dict) else []
    if len(editions) != 1:
        report["blockers"].append(_finding("VI-edition", edition_id, None, "edition ID does not resolve uniquely"))
        return _finish(report)
    edition = editions[0]
    bad = lambda message: report["blockers"].append(_finding("VI-edition", edition_id, None, message))
    if edition.get("profile") not in {"embedded", "separate"}:
        bad("edition profile must be embedded or separate")
    created_at = None
    try:
        created_at = _receipt(edition.get("created_at"))
    except ValueError as exc:
        bad(str(exc))
    memberships = edition.get("selected")
    if not isinstance(memberships, dict) or any(not isinstance(memberships.get(g), list) for g in GROUP_IDS):
        bad("edition must explicitly list revision membership for every source group")
        return _finish(report)
    for group, refs in memberships.items():
        if group not in GROUP_IDS:
            bad("unknown source membership group")
            continue
        if any(not isinstance(ref, dict) or not _is_id(ref.get("id")) or not _is_id(ref.get("revision")) for ref in refs):
            bad("edition membership requires stable ID and string revision")
            return _finish(report)
        if len({ref["id"] for ref in refs}) != len(refs):
            bad("edition canonical membership cannot select multiple revisions of the same ID")
    for field in ("assets", "events"):
        values = edition.get(field)
        if not isinstance(values, list) or any(not _is_id(v) for v in values) or len(set(values)) != len(values):
            bad(f"edition {field} must be a unique array of IDs")
            return _finish(report)
    try:
        selected = select_records(bundle, edition_id)
    except (ValueError, KeyError, TypeError) as exc:
        bad(f"selected dependency failed resolution: {exc}")
        return _finish(report)
    types = [record.get("summary_type") for record in selected["summaries"] if isinstance(record.get("summary_type"), str)]
    if len(set(types)) != len(types):
        bad("edition may select at most one current season summary and one current code summary")
    included = {(r[GROUP_IDS[g]], r["source_revision"]) for g in GROUP_IDS for r in selected[g] + selected["history_" + g]}
    included_ids = {r[GROUP_IDS[g]] for g in GROUP_IDS for r in selected[g] + selected["history_" + g]}
    included_ids.update(r["asset_id"] for r in selected["assets"])
    included_ids.update(r["event_id"] for r in selected["events"])
    for finding in capture["blockers"]:
        if (finding["id"], finding["revision"]) in included or (finding["revision"] is None and finding["id"] in included_ids):
            report["blockers"].append(finding)
    report["evidence_gaps"] = [f for f in capture["evidence_gaps"] if (f["id"], f["revision"]) in included or (f["revision"] is None and f["id"] in included_ids)]
    members = {r["member_id"] for r in selected["members"]}
    student_writers = {r["member_id"] for r in selected["members"] if r.get("student") is True}
    issues = {r["issue_id"] for r in selected["issues"]}
    credits = {r["credit_id"] for r in selected["credits"]}
    assets = set(edition["assets"])
    indexes = _index(bundle)
    for group in GROUP_IDS:
        for record in selected[group] + selected["history_" + group]:
            rid, rev = _key(record, group)
            rb = lambda message: report["blockers"].append(_finding("VI-edition-dependency", rid, rev, message))
            try:
                if created_at is not None and _receipt(record.get("revision_received_at")) > created_at:
                    rb("source revision was received after this edition's frozen creation time")
            except ValueError:
                pass
            if any(a not in members for a in record.get("authors", [])) or any(a not in members for a in record.get("contributors", [])):
                rb("writer/contributor lacks an exact member version in this edition")
            if any(a not in student_writers for a in record.get("authors", [])):
                rb("selected writer identity is not a source-supplied student member")
            if group == "entries" and (record.get("primary_issue") not in issues or any(i not in issues for i in record.get("related_issues", []))):
                rb("entry issue lacks an exact version in this edition")
            if any(a not in assets for a in record.get("assets", []) + record.get("drawing_assets", []) + record.get("drawings", [])):
                rb("referenced asset is absent from frozen edition membership")
            if any(c not in credits for c in record.get("credits", [])):
                rb("historical use credit lacks an exact edition version")
            for link in record.get("relationships", []):
                try:
                    target_group, target = _relationship_target(link, indexes)
                    if target_group == "assets" and target not in assets:
                        rb("relationship asset target is absent from frozen edition membership")
                except ValueError:
                    pass
            code_refs = record.get("code_references", [])
            if isinstance(code_refs, list):
                code_refs = ([record["code_reference"]] if "code_reference" in record else []) + code_refs
                if any(isinstance(ref, dict) and (not _is_id(ref.get("asset_id")) or ref.get("asset_id") not in assets) for ref in code_refs):
                    rb("exact code asset is absent from frozen edition membership")
            if group == "summaries":
                pinned_ids = {ref.get("entry_id", ref.get("id")) for ref in record.get("highlights", []) if isinstance(ref, dict)}
                canonical_entry_ids = {entry["entry_id"] for entry in selected["entries"]}
                source_ids = record.get("source_entry_ids", [])
                if isinstance(source_ids, list) and any(not _is_id(entry_id) or entry_id not in canonical_entry_ids | pinned_ids for entry_id in source_ids):
                    rb("unqualified summary entry ID lacks an exact canonical edition revision or explicit highlight pin")
    for event in selected["events"]:
        if any(a not in assets for a in event.get("submitted_artifacts", [])):
            bad("event submitted artifact is absent from frozen edition membership")
    omissions = edition.get("omissions")
    if not isinstance(omissions, list):
        bad("edition omissions must be an explicit array")
        omissions = []
    omitted = set()
    for omission in omissions:
        if not isinstance(omission, dict) or not _is_id(omission.get("id")) or not _is_id(omission.get("revision")) or not isinstance(omission.get("reason"), str) or not omission.get("reason", "").strip():
            bad("omission must identify source ID/revision and source-linked reason")
        else:
            key = (omission["id"], omission["revision"])
            canonical = {(r[GROUP_IDS[g]], r["source_revision"]) for g in GROUP_IDS for r in selected[g]}
            if key in canonical:
                bad("edition cannot omit a revision selected for its canonical membership")
            omitted.add(key)
    for ref in capture["held"]:
        if (ref["id"], ref["revision"]) not in included | omitted:
            bad("held source revision has no explicit omission reason")
    return _finish(report)


def order_entries(entries):
    """Navigation order uses literal work date, precision lane, clock key, then receipt/ID.

    Date-only/range labels are never fabricated instants. Zoned instant keys use UTC
    within their literal work date; unzoned clocks remain a separate lane. A one-bound
    end-only range is undated because no start is known. This is not a causal order.
    """
    def navigation_key(record):
        work = record.get("work_time", {})
        start = work.get("start")
        precision = work.get("precision")
        receipt = _receipt(record["submitted_at"]).astimezone(timezone.utc).isoformat()
        identity = (record["entry_id"], record["source_revision"])
        if precision == "unknown" or start is None:
            return (1, "", 0, "", receipt, *identity)
        parsed = _bound(start)
        literal_date = start[:10]
        if precision == "date_only":
            lane, clock = 0, ""
        elif precision == "range":
            lane, clock = 1, start
        elif isinstance(parsed, datetime) and parsed.tzinfo is not None:
            lane, clock = 2, parsed.astimezone(timezone.utc).isoformat()
        else:
            lane, clock = 3, start
        return (0, literal_date, lane, clock, receipt, *identity)
    return sorted(entries, key=navigation_key)
