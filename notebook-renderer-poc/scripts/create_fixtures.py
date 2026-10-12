#!/usr/bin/env python3
"""Generate deterministic TEST ONLY notebook renderer inputs and synthetic assets."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw, ImageFont


PROJECT = Path(__file__).resolve().parents[1]
FIXTURES = PROJECT / "fixtures"
PACK_FIXTURES = PROJECT.parent / "audited-source/notebook-standard/evidence/test-only"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source(record: dict, group: str) -> dict:
    """Preserve an exact, independently hashed payload without a recursive locator."""
    raw = copy.deepcopy(record)
    raw.pop("original_payload", None)
    filename = f"sources/{group}/{record['source_revision']}.json"
    path = FIXTURES / filename
    write_json(path, raw)
    record["original_payload"] = {"path": filename, "sha256": digest(path)}
    return record


def envelope(record_id: str, timestamp: str, revision: int = 1, submitted: str | None = None) -> dict:
    return {
        "source_revision": f"{record_id}-r{revision}",
        "submitted_at": submitted or timestamp,
        "revision_received_at": timestamp,
        "test_only": True,
    }


def font(size: int) -> ImageFont.ImageFont:
    path = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size=size)


def synthetic_image(filename: str, size: tuple[int, int], orientation: str) -> Path:
    path = FIXTURES / "assets" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(canvas)
    width, height = size
    draw.rectangle((10, 10, width - 10, height - 10), outline="#404040", width=4)
    draw.text((35, 32), "TEST ONLY — SYNTHETIC LAYOUT IMAGE", fill="black", font=font(32))
    draw.text((35, 82), "Fictional diagram; not a photograph or robot evidence", fill="black", font=font(24))
    draw.text((35, 122), f"{orientation}; {width} × {height} pixels", fill="black", font=font(24))
    if orientation == "portrait":
        draw.rectangle((100, 240, width - 100, height - 180), outline="#4b6278", width=12)
        for y in range(320, height - 200, 160):
            draw.line((100, y, width - 100, y), fill="#9c9c9c", width=3)
        draw.text((125, height - 150), "No engineering claim", fill="black", font=font(26))
    elif orientation == "multiview":
        views = [(90, 255, "TOP"), (650, 255, "FRONT"), (1170, 255, "SIDE")]
        for x, y, label in views:
            draw.text((x + 70, y - 70), label, fill="black", font=font(30))
            draw.rectangle((x, y, x + 300, y + 220), outline="#264f71", width=5)
            draw.ellipse((x + 60, y + 65, x + 105, y + 110), outline="#264f71", width=4)
            draw.ellipse((x + 195, y + 65, x + 240, y + 110), outline="#264f71", width=4)
            draw.line((x, y + 255, x + 300, y + 255), fill="black", width=3)
            draw.text((x + 60, y + 280), "60 mm (fictional)", fill="black", font=font(24))
        draw.text((70, 690), "Drawing revision TEST-PART-DRAWING-r1; educational fixture only", fill="black", font=font(25))
    else:
        draw.line((80, height // 2, width - 80, height // 2), fill="#264f71", width=10)
        for x in range(140, width - 130, 250):
            draw.ellipse((x - 40, height // 2 - 40, x + 40, height // 2 + 40), outline="#264f71", width=8)
        draw.text((60, height - 90), "Wide aspect ratio stress fixture — no measured result", fill="black", font=font(26))
    canvas.save(path)
    return path


def image_asset(asset_id: str, filename: str, caption: str | None, orientation: str, size: tuple[int, int]) -> dict:
    path = synthetic_image(filename, size, orientation)
    return {
        "asset_id": asset_id,
        "original_locator": f"assets/{filename}",
        "path": f"assets/{filename}",
        "sha256": digest(path),
        "status": "verified",
        "mime_type": "image/png",
        "caption": caption,
        "credit_id": None,
        "test_only": True,
        "fixture_notice": "Synthetic fictional drawing. This is not real robot evidence.",
    }


def work_date(date: str) -> dict:
    return {"precision": "date_only", "reported_label": date, "start": date, "end": None, "timezone": None}


def relation(kind: str, target_id: str, revision: str | None, target_kind: str = "entry", reason: str = "TEST ONLY literal fixture relationship") -> dict:
    out = {"type": kind, "target_id": target_id, "target_kind": target_kind, "basis": reason}
    if revision is not None:
        out["target_revision"] = revision
    return out


def entry(entry_id: str, title: str, body: str, date: str, issue: str = "TEST-issue-roller", entry_type: str = "update", **extra: object) -> dict:
    record = {
        "entry_id": entry_id,
        **envelope(entry_id, f"{date}T18:00:00+03:00"),
        "record_status": "eligible",
        "title": title,
        "authors": ["TEST-member-A"],
        "contributors": [],
        "primary_issue": issue,
        "related_issues": [],
        "entry_type": entry_type,
        "work_time": work_date(date),
        "late_status": "on_time",
        "body": body,
        "assets": [],
        "credits": [],
        "relationships": [],
    }
    record.update(extra)
    return record


def refs(records: list[dict], id_field: str) -> list[dict]:
    return [{"id": r[id_field], "revision": r["source_revision"]} for r in records]


def build() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    imported = FIXTURES / "imported-originals"
    imported.mkdir(exist_ok=True)
    original = json.loads((PACK_FIXTURES / "fixtures.json").read_text())
    shutil.copyfile(PACK_FIXTURES / "fixtures.json", imported / "pack-fixtures.json")
    shutil.copyfile(PACK_FIXTURES / "TEST-photo.jpg", imported / "TEST-photo.jpg")
    for walkthrough, records in original["walkthroughs"].items():
        for record in records:
            write_json(imported / f"{record['source_revision']}.json", record)

    members = [
        source({"member_id": f"TEST-member-{label}", **envelope(f"TEST-member-{label}", "2026-10-01T12:00:00+03:00"), "display_name": f"Fictional Writer {label}", "student": True}, "members")
        for label in "ABC"
    ]
    issue_r1 = {
        "issue_id": "TEST-issue-roller", **envelope("TEST-issue-roller", "2026-10-02T12:00:00+03:00"),
        "title": original["issues"][0]["title"], "authors": ["TEST-member-A"],
        "purpose": original["issues"][0]["purpose"], "state": "open", "state_history": [],
        "fixture_notice": "The imported issue lacks capture metadata. This separate fictional record adds it; the imported original stays untouched.",
    }
    issue_r2 = copy.deepcopy(issue_r1)
    issue_r2.update(envelope("TEST-issue-roller", "2026-10-07T18:00:00+03:00", revision=2, submitted=issue_r1["submitted_at"]))
    issue_r2.update({"state": "resolved", "closure_reason": "TEST ONLY: three clear passes were recorded for object A; other objects remain untested.", "state_history": [{"from": "open", "to": "resolved", "at": "2026-10-07T18:00:00+03:00", "authors": ["TEST-member-A"], "reason": "TEST ONLY close the initial object-A question."}]})
    issue_r3 = copy.deepcopy(issue_r2)
    issue_r3.update(envelope("TEST-issue-roller", "2026-10-10T18:00:00+03:00", revision=3, submitted=issue_r1["submitted_at"]))
    issue_r3["state"] = "open"
    issue_r3["state_history"].append({"from": "resolved", "to": "open", "at": "2026-10-10T18:00:00+03:00", "authors": ["TEST-member-A", "TEST-member-B"], "reason": "TEST ONLY: a different fictional object jammed; reopen for a new configuration."})
    planning_issue = {"issue_id": "TEST-issue-planning", **envelope("TEST-issue-planning", "2026-10-01T12:00:00+03:00"), "title": "TEST ONLY team planning", "authors": ["TEST-member-A", "TEST-member-B"], "purpose": "TEST ONLY document fictional meetings and event recaps.", "state": "open", "state_history": []}
    code_issue = {"issue_id": "TEST-issue-code", **envelope("TEST-issue-code", "2026-10-01T12:00:00+03:00"), "title": "TEST ONLY controller timing", "authors": ["TEST-member-C"], "purpose": "TEST ONLY compare fictional controller versions and exact code attachments.", "state": "open", "state_history": []}
    issues = [source(r, "issues") for r in [issue_r1, issue_r2, issue_r3, planning_issue, code_issue]]

    assets = [
        image_asset("TEST-wide-image", "wide-layout.png", "TEST ONLY synthetic landscape diagram. The original supplied caption deliberately spans several sentences to check wrapping without detached labels or hidden content. It contains no photograph, observation, or claim about an actual team. The same drawing is used to test whether the renderer scales a very wide image within printable page margins and keeps this entire student-text fixture caption attached to the correct stable asset ID.", "landscape", (1600, 650)),
        image_asset("TEST-portrait-image", "portrait-layout.png", "TEST ONLY synthetic portrait diagram, not real robot evidence.", "portrait", (800, 1400)),
        image_asset("TEST-part-drawing", "part-multiview.png", "TEST ONLY fictional part, drawing revision TEST-PART-DRAWING-r1. Top, front and side views are illustrated; dimensions are fictional.", "multiview", (1600, 800)),
        image_asset("TEST-captionless-image", "captionless-layout.png", None, "landscape", (1100, 430)),
    ]
    assets.append({"asset_id": "TEST-F1-photo", "original_locator": "assets/TEST-photo.jpg", "path": "assets/TEST-photo.jpg", "sha256": original["walkthroughs"]["F1"][0]["assets"][0]["sha256"], "status": "verified", "mime_type": "image/jpeg", "caption": "Left roller next to the rail.", "credit_id": None, "test_only": True, "fixture_flags": ["Deliberate original fixture caption/bytes mismatch: this JPEG depicts no robot. Caption is preserved exactly as supplied, not validated as real evidence."]})
    shutil.copyfile(PACK_FIXTURES / "TEST-photo.jpg", FIXTURES / "assets/TEST-photo.jpg")
    assets.append({"asset_id": "TEST-F3-photo", "original_locator": "not-uploaded.jpg", "path": "assets/not-uploaded.jpg", "sha256": None, "status": "pending", "mime_type": "image/jpeg", "caption": None, "test_only": True})

    code_path = FIXTURES / "assets/fictional-controller.cpp"
    code = '''// TEST ONLY: synthetic source; not a competition robot program.
#include <array>
#include <cstddef>

struct Sample {
    double seconds;
    double target;
};

constexpr std::array<Sample, 5> samples{{
    {0.0, 0.0},
    {0.5, 0.25},
    {1.0, 0.50},
    {1.5, 0.75},
    {2.0, 1.00}
}};

double clamp_target(double requested) {
    if (requested < 0.0) return 0.0;
    if (requested > 1.0) return 1.0;
    return requested;
}

int main() {
    double last = 0.0;
    for (const auto& sample : samples) {
        last = clamp_target(sample.target);
    }
    return last == 1.0 ? 0 : 1;
}
'''
    code_path.write_text(code, encoding="utf-8")
    code_asset = {"asset_id": "TEST-code-file", "original_locator": "assets/fictional-controller.cpp", "path": "assets/fictional-controller.cpp", "sha256": digest(code_path), "status": "verified", "mime_type": "text/x-c++src", "caption": "TEST ONLY exact synthetic source attachment, TEST-CODE-r1.", "credit_id": None, "test_only": True}
    assets.append(code_asset)
    code_reference = {"asset_id": "TEST-code-file", "path": code_asset["path"], "sha256": code_asset["sha256"], "source_revision": "TEST-CODE-r1", "locator": "assets/fictional-controller.cpp"}

    entries = []
    for walkthrough in ["F1", "F2", "F3"]:
        for imported_record in original["walkthroughs"][walkthrough]:
            record = copy.deepcopy(imported_record)
            record["assets"] = [a["asset_id"] for a in record["assets"]]
            record["test_only"] = True
            record["fixture_notice"] = "Original pack fixture wording preserved exactly. This is fictional, AI-created test evidence; it must never enter a real notebook."
            record["record_status"] = "captured" if record["entry_id"] == "TEST-F3-E1" else "eligible"
            for link in record["relationships"]:
                link["target_kind"] = "asset" if "photo" in link["target_id"] else "entry"
            entries.append(record)

    correction = copy.deepcopy(next(e for e in entries if e["entry_id"] == "TEST-F3-E0"))
    correction.update(envelope("TEST-F3-E0", "2026-10-11T18:00:00+03:00", revision=2, submitted=correction["submitted_at"]))
    correction["body"] = "TEST ONLY correction: The battery indicator was amber during the run. I wrote green in the original record; my fictional paper note says amber. This correction does not establish the battery charge or explain the stall."
    correction["relationships"] = [relation("corrects", "TEST-F3-E0", "TEST-F3-E0-r1", reason="TEST ONLY writer A corrects the recorded indicator color; keep the earlier green claim visible.")]
    correction["correction_reason"] = "TEST ONLY indicator color transcription correction."
    entries.append(correction)
    late_revision = copy.deepcopy(next(e for e in entries if e["entry_id"] == "TEST-F3-E1"))
    late_revision.update(envelope("TEST-F3-E1", "2026-10-11T18:30:00+03:00", revision=2, submitted=late_revision["submitted_at"]))
    late_revision["record_status"] = "eligible"
    late_revision["assets"] = []
    late_revision["fixture_notice"] = "TEST ONLY fictional revision withdraws the unuploaded photograph reference. Original narrative is unchanged; the pending original remains preserved and omitted."
    late_revision["withdrawn_asset_references"] = [{"asset_id": "TEST-F3-photo", "reason": "TEST ONLY I cannot supply that photograph, so I withdraw the reference rather than invent an image."}]
    entries.append(late_revision)

    entries.append(entry("TEST-MEETING-E1", "TEST ONLY planning meeting", "TEST ONLY fictional meeting: Writer A proposed a gap retest; Writer B recorded the fixture schedule. Writer C contributed to the discussion but did not write this record. We assigned no actual students or real event work.", "2026-10-01", issue="TEST-issue-planning", entry_type="meeting", authors=["TEST-member-A", "TEST-member-B"], contributors=["TEST-member-C"], meeting_topics=["TEST ONLY gap retest fixture", "TEST ONLY submission archive fixture"], work_time={"precision": "instant", "reported_label": "2026-10-01 09:00 UTC", "start": "2026-10-01T09:00:00+00:00", "end": None, "timezone": "+00:00"}))
    entries.append(entry("TEST-CODE-E1", "TEST ONLY exact controller attachment", "TEST ONLY synthetic code exercise. The attached source sets five fictional targets over two seconds. The symbol θ labels an angle, Δt labels an interval, and μ is a fictional parameter; no measured motor response is claimed. The literal text \\input{untrusted_file}, 50% duty, gain_1, A&B, #1 and $5 must print as source text.\n\nThe code remains an exact attachment; the renderer must not rewrite it.", "2026-10-02", issue="TEST-issue-code", authors=["TEST-member-C"], assets=["TEST-code-file"], code_reference=code_reference, work_time={"precision": "instant", "reported_label": "2026-10-02 07:30 -05:00", "start": "2026-10-02T07:30:00-05:00", "end": None, "timezone": "-05:00"}))
    entries.append(entry("TEST-DESIGN-E1", "TEST ONLY initial bracket design", "TEST ONLY fictional design v1: the diagram shows a rectangular bracket with two mounting holes. We have not evaluated strength. The portrait image is a layout stress fixture, not an engineering photograph.", "2026-10-03", assets=["TEST-portrait-image"], credits=["TEST-credit-historical"]))
    entries.append(entry("TEST-DESIGN-E2", "TEST ONLY superseded bracket", "TEST ONLY fictional design v2 supersedes TEST-DESIGN-E1-r1. The multiview drawing records a hypothetical 60 mm part. We chose the second fixture version to exercise a supersession link; no physical part was made and no performance improvement is claimed.", "2026-10-07", assets=["TEST-part-drawing"], relationships=[relation("supersedes", "TEST-DESIGN-E1", "TEST-DESIGN-E1-r1")], work_time={"precision": "range", "reported_label": "2026-10-06 through 2026-10-07", "start": "2026-10-06", "end": "2026-10-07", "timezone": None}))
    entries.append(entry("TEST-COMP-E1", "TEST ONLY first event recap", "TEST ONLY fictional event A recap. We saved the exact season summary, code summary and current-use credits listed in TEST-EVENT-A. The summaries are retained as the event snapshot; later revisions must not replace these submitted versions.", "2026-10-08", issue="TEST-issue-planning", entry_type="competition", authors=["TEST-member-A", "TEST-member-B"], competition_context="TEST-EVENT-A, fictional event on 2026-10-08", relationships=[relation("supports", "TEST-season-A", "TEST-season-A-r1", "summary"), relation("supports", "TEST-code-summary-A", "TEST-code-summary-A-r1", "summary")]))
    rows = ["| Run | Fixture condition | Fictional displacement (mm) |", "| --- | --- | --- |"]
    rows += [f"| {i:02d} | synthetic configuration {1 + ((i - 1) % 3)} | {i % 7}.0 |" for i in range(1, 56)]
    entries.append(entry("TEST-STRESS-E1", "TEST ONLY long-table test", "TEST ONLY all 55 observations below are invented layout stress values. No actual experiment was conducted.\n\n" + "\n".join(rows), "2026-10-09", entry_type="test", assets=["TEST-wide-image", "TEST-captionless-image"], test_question="TEST ONLY does a 55-row fixture table paginate legibly?", test_method="TEST ONLY fabricate a numbered table for renderer testing; no engineering method is asserted.", test_configuration="TEST ONLY synthetic configuration labels 1–3.", test_results="TEST ONLY fictional values in the 55-row body table; mm column units are printed."))
    entries.append(entry("TEST-UNKNOWN-E1", "TEST ONLY undated research note", "TEST ONLY fictional research note. I do not remember when this discussion occurred. This explicit uncertainty must remain undated; the renderer may not assign midnight or invent a work date. The external fixture source has unknown current-use status.", "2026-10-09", authors=["TEST-member-B"], credits=["TEST-credit-unknown"], work_time={"precision": "unknown", "reported_label": "I do not remember when", "start": None, "end": None, "timezone": None}, late_status="unknown"))
    entries.append(entry("TEST-COMP-E2", "TEST ONLY second event recap", "TEST ONLY fictional event B recap. This event uses revised summaries and an updated current-use credit record. Event A retains its earlier versions. The new issue overview records reopening; the first closure remains in the issue history.", "2026-10-12", issue="TEST-issue-planning", entry_type="competition", authors=["TEST-member-B", "TEST-member-C"], competition_context="TEST-EVENT-B, fictional event on 2026-10-12", relationships=[relation("supports", "TEST-season-B", "TEST-season-B-r1", "summary"), relation("supports", "TEST-code-summary-B", "TEST-code-summary-B-r1", "summary"), relation("follows", "TEST-COMP-E1", "TEST-COMP-E1-r1")]))
    entries = [source(r, "entries") for r in entries]

    credit_current = {"credit_id": "TEST-credit-current", **envelope("TEST-credit-current", "2026-10-02T18:00:00+03:00"), "authors": ["TEST-member-C"], "source": "TEST ONLY fictional controller tutorial; no real external source is asserted.", "student_use_note": "TEST ONLY we used the idea of clamping a requested target to a range in the synthetic controller fixture.", "current_use": True, "related_entry_ids": ["TEST-CODE-E1"]}
    credit_current_r2 = copy.deepcopy(credit_current)
    credit_current_r2.update(envelope("TEST-credit-current", "2026-10-11T18:00:00+03:00", revision=2, submitted=credit_current["submitted_at"]))
    credit_current_r2["student_use_note"] = "TEST ONLY the same fictional tutorial remains used in synthetic controller version TEST-CODE-r1; this attribution adds the exact attachment ID TEST-code-file."
    historical_credit = {"credit_id": "TEST-credit-historical", **envelope("TEST-credit-historical", "2026-10-03T18:00:00+03:00"), "authors": ["TEST-member-A"], "source": "TEST ONLY fictional former bracket sketch source.", "student_use_note": "TEST ONLY this synthetic source informed the earlier design fixture; it is no longer used.", "current_use": False, "related_entry_ids": ["TEST-DESIGN-E1"]}
    unknown_credit = {"credit_id": "TEST-credit-unknown", **envelope("TEST-credit-unknown", "2026-10-09T18:00:00+03:00"), "authors": ["TEST-member-B"], "source": "TEST ONLY fictional undated discussion source.", "student_use_note": "TEST ONLY source credited for the undated research fixture; current use has not been confirmed.", "current_use": None, "related_entry_ids": ["TEST-UNKNOWN-E1"]}
    credits = [source(r, "credits") for r in [credit_current, credit_current_r2, historical_credit, unknown_credit]]

    summaries = []
    for label, date, text, ids in [
        ("A", "2026-10-08", "TEST ONLY fictional season summary for event A. We observed a rail rub, recorded two jams in three runs, changed the gap, and recorded three clear passes for the same object. Other objects remain untested. This short narrative tests layout and snapshots; it is not real student work.", ["TEST-F1-E1", "TEST-F2-E1", "TEST-F2-E2", "TEST-F2-E3", "TEST-F2-E4"]),
        ("B", "2026-10-12", "TEST ONLY fictional season summary for event B. The earlier gap sequence is preserved. The issue is reopened for a different fictional object. A dated correction changes the recorded battery indicator color and a late observation retains its uncertainty. No cause of the fictional stall has been established.", ["TEST-F2-E4", "TEST-F3-E0", "TEST-F3-E1", "TEST-STRESS-E1"]),
    ]:
        highlights = [{"entry_id": entry_id, "source_revision": entry_id + ("-r2" if label == "B" and entry_id in {"TEST-F3-E0", "TEST-F3-E1"} else "-r1")} for entry_id in ids]
        summaries.append(source({"summary_id": f"TEST-season-{label}", **envelope(f"TEST-season-{label}", f"{date}T15:00:00+03:00"), "summary_type": "season", "authors": ["TEST-member-A", "TEST-member-B"], "body": text, "source_entry_ids": ids, "highlights": highlights, "code_references": []}, "summaries"))
        summaries.append(source({"summary_id": f"TEST-code-summary-{label}", **envelope(f"TEST-code-summary-{label}", f"{date}T15:00:00+03:00"), "summary_type": "code", "authors": ["TEST-member-C"], "body": f"TEST ONLY fictional code summary for event {label}. The exact attachment TEST-code-file contains a synthetic target clamp and five timed values. We have not measured physical robot performance. This fixture demonstrates student-text preservation and a pinned code reference.", "source_entry_ids": ["TEST-CODE-E1"], "highlights": [{"entry_id": "TEST-CODE-E1", "source_revision": "TEST-CODE-E1-r1"}], "code_references": [code_reference]}, "summaries"))

    part = source({"part_id": "TEST-part-bracket", **envelope("TEST-part-bracket", "2026-10-07T18:00:00+03:00"), "authors": ["TEST-member-A"], "makers": ["TEST-member-B"], "title": "TEST ONLY fictional bracket", "current_use": True, "drawings": ["TEST-part-drawing"], "drawing_revision": "TEST-PART-DRAWING-r1", "design_provenance": [{"entry_id": "TEST-DESIGN-E2", "source_revision": "TEST-DESIGN-E2-r1"}], "construction_provenance": [{"entry_id": "TEST-DESIGN-E2", "source_revision": "TEST-DESIGN-E2-r1"}], "body": "TEST ONLY hypothetical fabricated-part record. Authors and makers are fictional; no physical fabrication occurred. The multiview drawing and source links exist solely to test conditional section rendering."}, "parts")

    snapshot_assets = []
    events = []
    for label, date, credit_revision in [("A", "2026-10-08", "TEST-credit-current-r1"), ("B", "2026-10-12", "TEST-credit-current-r2")]:
        event_id = f"TEST-EVENT-{label}"
        payload = {"notice": "TEST ONLY fictional saved event submission snapshot, JSON not an official submission PDF.", "event_id": event_id, "season_summary": f"TEST-season-{label}-r1", "code_summary": f"TEST-code-summary-{label}-r1", "current_use_credit": credit_revision}
        path = FIXTURES / f"assets/event-{label}-submission-snapshot.json"
        write_json(path, payload)
        asset_id = f"TEST-event-{label}-snapshot"
        snapshot_assets.append({"asset_id": asset_id, "original_locator": f"assets/{path.name}", "path": f"assets/{path.name}", "sha256": digest(path), "status": "verified", "mime_type": "application/json", "caption": f"TEST ONLY exact fictional event {label} snapshot source; not an official event submission.", "test_only": True})
        events.append({"event_id": event_id, "test_only": True, "name": f"TEST ONLY fictional event {label}", "date": date, "summary_snapshots": [{"summary_id": f"TEST-season-{label}", "source_revision": f"TEST-season-{label}-r1"}, {"summary_id": f"TEST-code-summary-{label}", "source_revision": f"TEST-code-summary-{label}-r1"}], "credit_snapshots": [{"credit_id": "TEST-credit-current", "source_revision": credit_revision}], "submitted_artifacts": [asset_id], "recap": {"entry_id": f"TEST-COMP-E{1 if label == 'A' else 2}", "source_revision": f"TEST-COMP-E{1 if label == 'A' else 2}-r1"}})
    assets.extend(snapshot_assets)

    a_entries = [e for e in entries if e["revision_received_at"] < "2026-10-09" and e["record_status"] == "eligible"]
    b_entries = [e for e in entries if e["source_revision"] not in {"TEST-F3-E0-r1", "TEST-F3-E1-r1"}]
    a_assets = sorted({aid for e in a_entries for aid in e["assets"]} | {"TEST-part-drawing", "TEST-event-A-snapshot"})
    b_assets = [a["asset_id"] for a in assets if a["status"] == "verified"]
    a_selected = {"members": refs(members, "member_id"), "issues": refs([issue_r2, planning_issue, code_issue], "issue_id"), "entries": refs(a_entries, "entry_id"), "credits": refs([credit_current, historical_credit], "credit_id"), "summaries": refs(summaries[:2], "summary_id"), "parts": refs([part], "part_id")}
    b_selected = {"members": refs(members, "member_id"), "issues": refs([issue_r3, planning_issue, code_issue], "issue_id"), "entries": refs(b_entries, "entry_id"), "credits": refs([credit_current_r2, historical_credit, unknown_credit], "credit_id"), "summaries": refs(summaries[2:], "summary_id"), "parts": refs([part], "part_id")}
    editions = [
        {"edition_id": "TEST-EDITION-A", "created_at": "2026-10-08T20:00:00+03:00", "profile": "embedded", "test_only": True, "selected": a_selected, "assets": a_assets, "events": ["TEST-EVENT-A"], "omissions": [{"id": e["entry_id"], "revision": e["source_revision"], "reason": "TEST ONLY captured after edition A; pending uploads remain excluded."} for e in entries if e not in a_entries]},
        {"edition_id": "TEST-EDITION-B", "created_at": "2026-10-12T20:00:00+03:00", "profile": "embedded", "test_only": True, "selected": b_selected, "assets": b_assets, "events": ["TEST-EVENT-A", "TEST-EVENT-B"], "omissions": [{"id": "TEST-F3-E0", "revision": "TEST-F3-E0-r1", "reason": "Historical original remains reachable through correction link; canonical stream selects r2."}, {"id": "TEST-F3-E1", "revision": "TEST-F3-E1-r1", "reason": "Pending photograph blocks original inclusion; r2 explicitly withdraws the reference."}]},
    ]
    dataset = {"schema_version": "0.1.0", "test_only": True, "notice": "ALL CONTENT IS FICTIONAL TEST DATA. Original pack fixtures and additional AI-created examples must never enter a real notebook or judging submission.", "team": {"team_id": "TEST-VURC", "name": "TEST ONLY Fictional Notebook Team"}, "members": members, "issues": issues, "entries": entries, "assets": assets, "credits": credits, "summaries": summaries, "parts": [part], "events": events, "editions": editions}
    write_json(FIXTURES / "baseline.json", dataset)
    overflow = copy.deepcopy(dataset)
    overflow_summary = next(s for s in overflow["summaries"] if s["summary_id"] == "TEST-season-B")
    overflow_summary["body"] = "TEST ONLY deliberately overlong summary for negative layout test.\n\n" + "\n\n".join(["TEST ONLY fictional overflow paragraph. This repeated paragraph exists solely to exceed the one-page season summary budget. It does not claim actual engineering work. " * 7 for _ in range(15)])
    overflow_summary.pop("original_payload", None)
    path = FIXTURES / "sources/negative/TEST-season-B-r1-overflow.json"
    write_json(path, overflow_summary)
    overflow_summary["original_payload"] = {"path": str(path.relative_to(FIXTURES)), "sha256": digest(path)}
    overflow["notice"] += " NEGATIVE TEST: season summary must fail the one-page budget after rendering."
    write_json(FIXTURES / "negative-overlong-summary.json", overflow)
    print(f"Generated {len(entries)} entry revisions, {len({e['entry_id'] for e in entries})} entry IDs, {len(assets)} assets and 2 editions.")


if __name__ == "__main__":
    build()
