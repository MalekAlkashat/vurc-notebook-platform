"""Inspect PDF structure, preserved text and frozen source files."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def normal(text):
    return re.sub(r"\s+", "", str(text)).replace("\u00ad", "").replace("ﬁ", "fi").replace("ﬂ", "fl")


def body_texts(texts, manifest):
    """Remove only the expected running furniture before matching across page breaks."""
    edition = manifest["edition"]
    team = manifest.get("team", {}).get("name")
    label = "WORKING DRAFT" if edition.get("workflow_kind") == "preview" else "Engineering notebook"
    headers = {f"{team} | {label}", "TEST ONLY - FICTIONAL FIXTURES - NOT A STUDENT NOTEBOOK",
               "TEST ONLY - LOCAL WORKFLOW PROTOTYPE - DO NOT SUBMIT"}
    bodies = []
    for number, text in enumerate(texts, 1):
        lines = text.splitlines()
        if lines and lines[0].strip() in headers:
            lines.pop(0)
        if lines and normal(lines[-1]) == normal(edition["edition_id"] + str(number)):
            lines.pop()
        bodies.append("\n".join(lines))
    return bodies


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_edition(directory):
    from pypdf import PdfReader
    root = Path(directory)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    mapping = json.loads((root / "source-map.json").read_text(encoding="utf-8"))
    failures, checks = [], []
    reader = PdfReader(root / "notebook.pdf")
    texts = [page.extract_text() or "" for page in reader.pages]
    destinations = reader.named_destinations
    for i, text in enumerate(texts, 1):
        if manifest["test_only"] and "TEST ONLY" not in text:
            failures.append(f"Page {i}: missing fictional-fixture label")
        if not manifest["test_only"] and (not manifest.get("team", {}).get("name") or manifest["team"]["name"] not in (text.splitlines() or [""])[0]):
            failures.append(f"Page {i}: missing team header")
    for label, page in mapping["destinations"].items():
        if label.endswith("-end"):
            continue
        if label not in destinations:
            failures.append("Missing PDF destination: " + label)
        elif not 1 <= page <= len(reader.pages):
            failures.append("Out-of-range source page: " + label)
    for page in reader.pages:
        for ref in page.get("/Annots", []):
            annotation = ref.get_object()
            target = annotation.get("/Dest") or annotation.get("/A", {}).get("/D")
            if isinstance(target, str) and target not in destinations:
                failures.append("Broken PDF link: " + target)
    bodies = body_texts(texts, manifest)
    field_count, blocks = 0, 0
    for field in mapping["fields"]:
        start, end = field.get("page_start"), field.get("page_end")
        if start is None or end is None:
            failures.append("Missing page span: " + field["id"] + "/" + field["field"])
            continue
        visible = normal(" ".join(bodies[start - 1:end]))
        for text in field["text_blocks"]:
            expected = normal(text)
            if expected and expected not in visible:
                failures.append("Missing/changed source text: " + field["id"] + "/" + field["field"] + ": " + text[:70])
            blocks += 1
        field_count += 1
    for source in manifest["sources"].values():
        if sha(root / source["path"]) != source["sha256"]:
            failures.append("Changed source: " + source["path"])
    for filename, expected in manifest["fonts"].items():
        if sha(root / "fonts" / filename) != expected:
            failures.append("Changed font: " + filename)
    for filename, expected in manifest["media"].items():
        if sha(root / filename) != expected:
            failures.append("Changed media: " + filename)
    for filename, expected in manifest["renderer"]["source_files"].items():
        if sha(root / filename) != expected:
            failures.append("Changed render source: " + filename)
    for filename, expected in manifest["artifacts"].items():
        if sha(root / filename) != expected:
            failures.append("Changed artifact: " + filename)
    summary_counts = {}
    for summary in manifest["summaries"]:
        count = len(PdfReader(root / summary["file"]).pages)
        summary_counts[summary["type"]] = count
        if count != 1:
            failures.append(f"{summary['type']} summary has {count} pages; source author must shorten it")
    log = (root / "notebook.log").read_text(encoding="utf-8", errors="replace")
    if "Missing character:" in log:
        failures.append("LaTeX reported missing glyphs")
    overfull = re.findall(r"Overfull \\[hv]box[^\n]*", log)
    if overfull:
        failures.extend(overfull)
    checks = [{"id": "POC-PDF-STRUCTURE", "result": "PASS", "pages": len(texts), "destinations": len(destinations)},
              {"id": "POC-SOURCE-TEXT", "result": "PASS", "fields": field_count, "text_blocks": blocks,
               "limit": "Checks mapped source blocks for presence; does not establish student authorship."},
              {"id": "POC-SUMMARY-LENGTH", "result": "PASS", "page_counts": summary_counts},
              {"id": "POC-FROZEN-BYTES", "result": "PASS", "sources": len(manifest["sources"])},
              {"id": "POC-VISUAL-REVIEW", "result": "NOT RUN", "note": "Requires rasterization and all-page inspection."}]
    if failures:
        for check in checks:
            if check["result"] == "PASS":
                check["result"] = "CHECK FAILED; see failures"
    return {"ok": not failures, "checks": checks, "failures": failures, "page_count": len(texts),
            "summary_page_counts": summary_counts}
