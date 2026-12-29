"""Render preserved source fields using a deliberately small Markdown vocabulary."""

from __future__ import annotations

import hashlib
import re


ID_FIELDS = {"entries": "entry_id", "issues": "issue_id", "summaries": "summary_id",
             "credits": "credit_id", "parts": "part_id", "members": "member_id",
             "events": "event_id"}


def anchor(group, record):
    key = f"{group}:{record[ID_FIELDS[group]]}:{record['source_revision']}"
    return "record-" + hashlib.sha256(key.encode()).hexdigest()[:20]


def escape(text):
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%",
                    "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
                    "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(replacements.get(char, char) for char in str(text))


def inline(text):
    pattern = r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^\)]+\))"
    chunks = re.split(pattern, str(text))
    result = []
    for chunk in chunks:
        if chunk.startswith("`") and chunk.endswith("`"):
            result.append(r"\texttt{" + breakable(chunk[1:-1]) + "}")
        elif chunk.startswith("**") and chunk.endswith("**"):
            result.append(r"\textbf{" + escape(chunk[2:-2]) + "}")
        elif re.fullmatch(r"\[[^\]]+\]\([^\)]+\)", chunk):
            match = re.fullmatch(r"\[([^\]]+)\]\(([^\)]+)\)", chunk)
            # Source link text and address stay visible; source HTML/TeX is never executed.
            result.append(escape(match[1]) + " (" + breakable(match[2]) + ")")
        else:
            # Bare URLs and long identifiers need legal line breaks too.
            result.append("".join(breakable(part) if len(part) >= 36 and not part.isspace()
                                  else escape(part) for part in re.split(r"(\s+)", chunk)))
    return "".join(result)


def breakable(text):
    return r"\allowbreak{}".join(escape(char) for char in str(text))


def markdown_blocks(text):
    lines = str(text).splitlines()
    blocks, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            code, i = [], i + 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            if i == len(lines):
                raise ValueError("Unclosed Markdown code fence")
            blocks.append(("code", code)); i += 1
        elif (i + 1 < len(lines) and "|" in line
              and re.fullmatch(r"[\s|:\-]+", lines[i + 1]) and "-" in lines[i + 1]):
            rows = [line.strip().strip("|").split("|")]; i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(lines[i].strip().strip("|").split("|")); i += 1
            rows = [[cell.strip() for cell in row] for row in rows]
            if not 1 <= len(rows[0]) <= 6 or any(len(row) != len(rows[0]) for row in rows):
                raise ValueError("Tables must have 1–6 columns with consistent row widths")
            blocks.append(("table", rows))
        elif line.startswith("#"):
            blocks.append(("heading", re.sub(r"^#+\s*", "", line))); i += 1
        elif line.startswith(("- ", "* ")):
            items = []
            while i < len(lines) and lines[i].startswith(("- ", "* ")):
                items.append(lines[i][2:]); i += 1
            blocks.append(("list", items))
        else:
            paragraph = [line]; i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "```", "- ", "* ")):
                if i + 1 < len(lines) and "|" in lines[i] and re.fullmatch(r"[\s|:\-]+", lines[i + 1]):
                    break
                paragraph.append(lines[i]); i += 1
            blocks.append(("paragraph", " ".join(paragraph)))
    return blocks


def block_texts(text):
    texts = []
    for kind, value in markdown_blocks(text):
        if kind in ("paragraph", "heading"):
            texts.append(displayed_inline_text(value))
        elif kind == "code":
            texts.extend(value)
        elif kind == "list":
            texts.extend(displayed_inline_text(item) for item in value)
        elif kind == "table":
            texts.extend(displayed_inline_text(cell) for row in value for cell in row)
    return texts


def displayed_inline_text(value):
    chunks = re.split(r"(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^\)]+\))", str(value))
    output = []
    for chunk in chunks:
        if chunk.startswith("`") and chunk.endswith("`"):
            output.append(chunk[1:-1])
        elif chunk.startswith("**") and chunk.endswith("**"):
            output.append(chunk[2:-2])
        elif re.fullmatch(r"\[[^\]]+\]\([^\)]+\)", chunk):
            match = re.fullmatch(r"\[([^\]]+)\]\(([^\)]+)\)", chunk)
            output.append(match[1] + " (" + match[2] + ")")
        else:
            output.append(chunk)
    return "".join(output)


def code_block(lines):
    output = ["{\\small\\ttfamily\n\\begin{longtable}{>{\\raggedright\\arraybackslash}p{.95\\linewidth}}\n"
              "\\endfirsthead\n{\\normalfont\\small Code snapshot continued}\\\\\n\\endhead\n"
              "{\\normalfont\\small Code continues on next page}\\\\\n\\endfoot\n\\endlastfoot\n"]
    for line in lines:
        spaces = len(line) - len(line.lstrip(" "))
        output.append(r"\hspace*{" + str(spaces * .48) + "em}" + (breakable(line.lstrip(" ")) or r"\strut") + r" \\" + "\n")
    output.append("\\end{longtable}}\n")
    return "".join(output)


def reference_text(value):
    if isinstance(value, dict):
        identity = value.get("entry_id", value.get("target_id", value.get("id")))
        revision = value.get("source_revision", value.get("target_revision", value.get("revision")))
        if identity is not None:
            return str(identity) + (" / " + str(revision) if revision is not None else "")
        return "; ".join(f"{key}: {reference_text(item)}" for key, item in value.items())
    if isinstance(value, list):
        return "; ".join(reference_text(item) for item in value)
    return str(value)


def markdown(text):
    output = []
    for kind, value in markdown_blocks(text):
        if kind == "paragraph":
            output.append(inline(value) + "\n\\par\n")
        elif kind == "heading":
            output.append(r"\subsubsection*{" + inline(value) + "}\n")
        elif kind == "list":
            output.append("\\begin{itemize}\n" + "\n".join(r"\item " + inline(item) for item in value) + "\n\\end{itemize}\n")
        elif kind == "code":
            output.append(code_block(value))
        else:
            n = len(value[0]); width = f"{1 / n:.5f}\\linewidth-2\\tabcolsep"
            columns = "".join(r">{\raggedright\arraybackslash}p{\dimexpr " + width + r"\relax}" for _ in range(n))
            header = " & ".join(r"\textbf{" + inline(cell) + "}" for cell in value[0]) + r" \\"
            output.append("{\\small\n\\begin{longtable}{" + columns + "}\n\\toprule\n" + header + "\n\\midrule\\endfirsthead\n" + header + "\n\\midrule\\endhead\n")
            output.append(r"\multicolumn{" + str(n) + r"}{r}{\small Continued on next page}\\\endfoot" + "\n\\bottomrule\\endlastfoot\n")
            output.extend(" & ".join(inline(cell) for cell in row) + r" \\" + "\n" for row in value[1:])
            output.append("\\end{longtable}}\n")
    return "".join(output)


PREAMBLE = r"""\documentclass[11pt,a4paper]{article}
\usepackage[margin=22mm,headheight=15pt]{geometry}
\usepackage{fontspec,graphicx,longtable,booktabs,array,xcolor,fancyhdr,hyperref,needspace}
\makeatletter
\renewcommand*\l@subsection{\@dottedtocline{2}{1.5em}{3.3em}}
\makeatother
\setmainfont{DejaVuSerif.ttf}[Path=fonts/,BoldFont=DejaVuSerif-Bold.ttf,ItalicFont=DejaVuSerif-Italic.ttf]
\setmonofont{DejaVuSansMono.ttf}[Path=fonts/,BoldFont=DejaVuSansMono-Bold.ttf]
\definecolor{ink}{HTML}{243D48}
\hypersetup{colorlinks=true,linkcolor=ink,urlcolor=ink}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\setlength{\tabcolsep}{4pt}\renewcommand{\arraystretch}{1.2}
\emergencystretch=2em
\hyphenpenalty=10000\exhyphenpenalty=10000
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\scriptsize TEST ONLY - FICTIONAL FIXTURES - NOT A STUDENT NOTEBOOK}
\fancyfoot[L]{\scriptsize EDITIONLABEL}\fancyfoot[R]{\thepage}
\newcommand{\recordstart}[1]{\hypertarget{#1}{}\label{#1}}
\newcommand{\recordend}[1]{\label{#1-end}}
\begin{document}
"""


class Writer:
    def __init__(self, bundle, selected, edition, asset_paths, report):
        self.bundle, self.selected, self.edition = bundle, selected, edition
        self.asset_paths, self.report, self.parts, self.source_map = asset_paths, report, [], []
        self.history = False
        self.members = {row["member_id"]: row["display_name"] for row in selected["members"]}
        self.records = {}
        for group in ID_FIELDS:
            for row in selected.get(group, []) + selected.get("history_" + group, []):
                if "source_revision" in row:
                    self.records[(row[ID_FIELDS[group]], row["source_revision"])] = (group, row)

    def add(self, text):
        self.parts.append(text)

    def metadata_text(self, text):
        if self.bundle.get("capture_mode") in {"local_workflow_test", "local_workflow_team"}:
            return " ".join(breakable(token) if len(token) > 24 else escape(token) for token in str(text).split(" "))
        return escape(text)

    def preamble(self, edition):
        value = PREAMBLE.replace("EDITIONLABEL", escape(edition["edition_id"]))
        if self.bundle.get("capture_mode") in {"local_workflow_team", "local_workflow_test"}:
            # Keep literal punctuation and allow short final lines without adding hyphens.
            value = value.replace("ItalicFont=", "Mapping=,ItalicFont=")
            value = value.replace(r"\emergencystretch=2em", r"\emergencystretch=6em")
        if not self.bundle["test_only"]:
            label = "WORKING DRAFT" if edition.get("workflow_kind") == "preview" else "Engineering notebook"
            value = value.replace("TEST ONLY - FICTIONAL FIXTURES - NOT A STUDENT NOTEBOOK", escape(self.bundle["team"]["name"] + " | " + label))
        elif self.bundle.get("capture_mode") == "local_workflow_test":
            value = value.replace("TEST ONLY - FICTIONAL FIXTURES - NOT A STUDENT NOTEBOOK", "TEST ONLY - LOCAL WORKFLOW PROTOTYPE - DO NOT SUBMIT")
        return value

    def map_text(self, group, row, field, value, blocks=None):
        self.source_map.append({"kind": group, "id": row[ID_FIELDS[group]], "revision": row["source_revision"],
                                "field": field, "source_text_sha256": hashlib.sha256(value.encode()).hexdigest(),
                                "anchor": anchor(group, row), "text_blocks": block_texts(value) if blocks is None else blocks})

    def field(self, group, row, field, label=None):
        value = row.get(field)
        if value is None or value == "" or value == []:
            return
        if not isinstance(value, str):
            value = reference_text(value)
        self.map_text(group, row, field, value)
        if label:
            self.add(r"\textbf{" + escape(label) + "}\n")
        self.add(markdown(value))

    def ref(self, target_id, revision):
        group, row = self.records[(target_id, revision)]
        target = anchor(group, row)
        return r"\hyperlink{" + target + "}{" + self.metadata_text(target_id) + r" (p.\,\pageref{" + target + "})}"

    def start(self, group, row, heading=True):
        target = anchor(group, row)
        self.add(r"\needspace{10\baselineskip}" + "\n")
        if heading:
            self.add(r"\subsection{" + escape(row.get("title", row[ID_FIELDS[group]])) + "}\n")
        self.add(r"\recordstart{" + target + "}\n")
        if self.history:
            self.add("Historical source revision.\\par\n")
        if row.get("title"):
            self.map_text(group, row, "title", row["title"], [row["title"]])
        names = ", ".join(self.members.get(member, member) for member in row.get("authors", []))
        meta = f"{row[ID_FIELDS[group]]} / {row['source_revision']} | Writers: {names}"
        self.add("{\\small " + self.metadata_text(meta) + "\\par}\n")
        if row.get("contributors"):
            contributors = ", ".join(self.members.get(member, member) for member in row["contributors"])
            self.add("{\\small " + escape("Contributors: " + contributors) + "\\par}\n")
        if row.get("makers"):
            makers = ", ".join(self.members.get(member, member) for member in row["makers"])
            self.add("{\\small " + escape("Makers: " + makers) + "\\par}\n")
        if group == "entries":
            timing = row["work_time"]; work = timing["reported_label"]
            self.add("{\\small " + self.metadata_text(f"Work: {work} ({timing['precision']}); receipt: {row['submitted_at']}; status: {row['late_status']}") + "\\par}\n")
            if row["revision_received_at"] != row["submitted_at"]:
                self.add("{\\small " + self.metadata_text("Revision received: " + row["revision_received_at"]) + "\\par}\n")
            self.add("{\\small " + self.metadata_text("Primary issue: " + row["primary_issue"]) + "\\par}\n")
        flags = [flag for flag in self.report.get("evidence_gaps", []) if flag.get("id") == row[ID_FIELDS[group]] and flag.get("revision") == row["source_revision"]]
        for flag in flags:
            self.add("{\\small\\color{ink} " + escape("Review question: " + flag["message"]) + "\\par}\n")

    def end(self, group, row):
        self.add(r"\recordend{" + anchor(group, row) + "}\n")

    def figure(self, asset_id, group=None, row=None):
        asset = next(row for row in self.bundle["assets"] if row["asset_id"] == asset_id)
        path = self.asset_paths.get(asset_id)
        if not path or not asset.get("mime_type", "").startswith("image/"):
            return
        self.add("\\begin{center}\\begin{minipage}{\\linewidth}\\centering\n\\includegraphics[width=\\linewidth,height=.48\\textheight,keepaspectratio]{" + path + "}\n\\par\n")
        caption = asset.get("caption")
        self.add("{\\small " + escape(asset_id) + "\\par}\n")
        if caption:
            self.add("{\\small " + inline(caption) + "\\par}\n")
            if group and row:
                self.map_text(group, row, f"assets[{asset_id}].caption", caption)
        else:
            self.add("{\\small Student caption not supplied.\\par}\n")
        for flag in asset.get("fixture_flags", []):
            self.add("{\\small " + escape(str(flag)) + "\\par}\n")
        self.add("\\end{minipage}\\end{center}\n")

    def code_info(self, group, row, code, field):
        for key, label in (("asset_id", "Code asset"), ("source_revision", "Code version"),
                           ("locator", "Code source locator"), ("sha256", "Code SHA-256")):
            value = code.get(key, code.get("path") if key == "locator" else None)
            if value:
                separator = r"\par " if key == "sha256" else " "
                self.add("{\\small " + escape(label + ":") + separator + breakable(value) + "\\par}\n")
                self.map_text(group, row, field + "." + key, value, [value])

    def credit(self, row):
        self.start("credits", row)
        state = "unknown" if row.get("current_use") is None else str(row["current_use"]).lower()
        self.add("Current use: " + escape(state) + "\\par\n")
        self.field("credits", row, "source", "Source")
        self.field("credits", row, "student_use_note", "Student use note")
        self.end("credits", row)

    def issue_history(self, row):
        self.field("issues", row, "closure_reason", "Recorded closure reason")
        for index, transition in enumerate(row.get("state_history", [])):
            writers = ", ".join(self.members.get(member, member) for member in transition.get("authors", []))
            label = f"{transition.get('from', 'unknown')} → {transition.get('to', 'unknown')}; {transition.get('at', 'unknown')}; writers: {writers}"
            self.add("{\\small " + escape(label) + "\\par}\n")
            reason = transition.get("reason")
            if reason:
                self.add(markdown(reason))
                self.map_text("issues", row, f"state_history[{index}].reason", reason)

    def entry(self, row):
        self.start("entries", row)
        for credit_id in row.get("credits", []):
            credit = next(record for record in self.selected["credits"] if record["credit_id"] == credit_id)
            self.add("Credit at use: " + self.ref(credit_id, credit["source_revision"]) + "\\par\n")
            self.add("Source: " + markdown(credit["source"]))
            self.map_text("entries", row, f"credits[{credit_id}].source", credit["source"])
        for name, label in [("body", None), ("test_question", "Test question"), ("test_method", "Test method"),
                            ("test_configuration", "Configuration"), ("test_results", "Recorded results"),
                            ("decision_choice", "Decision"), ("decision_basis", "Basis"),
                            ("meeting_topics", "Meeting topics"), ("competition_context", "Event context"),
                            ("uncertainties", "Uncertainty"), ("next_steps", "Next steps")]:
            self.field("entries", row, name, label)
        code_refs = [("code_reference", row["code_reference"])] if row.get("code_reference") else []
        code_refs.extend((f"code_references[{index}]", code) for index, code in enumerate(row.get("code_references", [])))
        for field, code in code_refs:
            self.code_info("entries", row, code, field)
            asset = next(r for r in self.bundle["assets"] if r["asset_id"] == code["asset_id"])
            path = self.asset_paths.get(asset["asset_id"])
            if path:
                from pathlib import Path
                self.add("\\textbf{Exact code snapshot}\n")
                code_text = (Path(self.output_root) / path).read_text(encoding="utf-8")
                if asset.get("caption"):
                    self.add("{\\small " + inline(asset["caption"]) + "\\par}\n")
                    self.map_text("entries", row, f"assets[{asset['asset_id']}].caption", asset["caption"])
                self.add(code_block(code_text.splitlines()))
                self.map_text("entries", row, field + ".exact_source", code_text, code_text.splitlines())
        for asset_id in row.get("assets", []):
            asset = next(item for item in self.bundle["assets"] if item["asset_id"] == asset_id)
            if asset["mime_type"].startswith("model/") or asset["mime_type"] in {"application/acad", "application/dxf"}:
                self.add(r"\textbf{CAD attachment} " + escape(asset.get("filename", asset_id)) + r"\par" + "\n")
            else:
                self.figure(asset_id, "entries", row)
        for index, rel in enumerate(row.get("relationships", [])):
            self.add(r"\needspace{5\baselineskip}" + "\n")
            revision = rel.get("target_revision")
            if revision and (rel["target_id"], revision) in self.records:
                self.add(escape(rel["type"]) + ": " + self.ref(rel["target_id"], revision) + "\\par\n")
            elif rel["target_id"] in self.asset_paths:
                asset = next(record for record in self.bundle["assets"] if record["asset_id"] == rel["target_id"])
                self.add(escape(rel["type"] + ": " + rel["target_id"]) + "\\par\n")
                self.add("{\\small SHA-256:\\par " + breakable(asset["sha256"]) + "\\par}\n")
            if rel.get("basis"):
                self.add("Basis: " + markdown(rel["basis"]))
                self.map_text("entries", row, f"relationships[{index}].basis", rel["basis"])
        self.field("entries", row, "correction_reason", "Correction reason")
        for index, withdrawal in enumerate(row.get("withdrawn_asset_references", [])):
            self.add("Withdrawn asset: " + escape(withdrawal["asset_id"]) + "\\par\n")
            if withdrawal.get("reason"):
                self.add(markdown(withdrawal["reason"]))
                self.map_text("entries", row, f"withdrawn_asset_references[{index}].reason", withdrawal["reason"])
        self.end("entries", row)

    def summary(self, row):
        self.start("summaries", row)
        self.field("summaries", row, "body")
        for index, code in enumerate(row.get("code_references", [])):
            self.code_info("summaries", row, code, f"code_references[{index}]")
        if row.get("highlights"):
            for ref in row["highlights"]:
                entry_id = ref.get("entry_id", ref.get("id"))
                revision = ref.get("source_revision", ref.get("revision"))
                self.add(self.ref(entry_id, revision) + "\\par\n")
        else:
            for entry_id in row.get("source_entry_ids", []):
                entry = next((r for r in self.selected["entries"] if r["entry_id"] == entry_id), None)
                if entry:
                    self.add(self.ref(entry_id, entry["source_revision"]) + "\\par\n")
        self.end("summaries", row)


def render_notebook(bundle, selected, edition, asset_paths, report):
    from .contracts import order_entries
    w = Writer(bundle, selected, edition, asset_paths, report)
    w.output_root = asset_paths.get("__output_root__", ".")
    w.add(w.preamble(edition))
    w.add(r"\section*{" + escape(bundle["team"]["name"]) + "}\n")
    w.add(w.metadata_text(bundle["team"]["team_id"] + " | VURC 2026–27 | " + edition["edition_id"]) + "\\par\n")
    if bundle.get("capture_mode") == "local_workflow_test":
        w.add("TEST ONLY local workflow prototype. Source wording was supplied through the capture interface.\\par\n")
    elif bundle["test_only"]:
        w.add("Fictional records for a software rendering experiment.\\par\n")
    else:
        w.add("Original team records. Earlier revisions remain available in the source history.\\par\n")
    w.add("\\tableofcontents\\clearpage\n")
    if edition["profile"] == "embedded":
        for summary_type in ("season", "code"):
            for row in selected["summaries"]:
                if row["summary_type"] == summary_type:
                    w.add(r"\section{" + summary_type.title() + " summary}\n")
                    w.summary(row); w.add("\\clearpage\n")
    if selected["credits"]:
        w.add("\\section{Credit register}\n")
        for row in selected["credits"]:
            w.credit(row)
        w.add("\\clearpage\n")
    w.add("\\section{Issue directory}\n")
    for row in selected["issues"]:
        w.start("issues", row)
        w.field("issues", row, "purpose")
        w.add("State: " + escape(row["state"]) + "\\par\n")
        for field, label in (("constraints", "Constraints"), ("criteria", "Criteria")):
            w.field("issues", row, field, label)
        w.issue_history(row)
        for entry in order_entries(selected["entries"]):
            if row["issue_id"] in [entry["primary_issue"]] + entry.get("related_issues", []):
                w.add(w.ref(entry["entry_id"], entry["source_revision"]) + "\\par\n")
        w.end("issues", row)
    w.add("\\clearpage\\section{Chronological entries}\n")
    undated_started = False
    for row in order_entries(selected["entries"]):
        if not undated_started and (row["work_time"]["precision"] == "unknown" or row["work_time"].get("start") is None):
            w.add("\\needspace{14\\baselineskip}\\subsection*{Undated work}\n")
            undated_started = True
        w.entry(row)
    if selected["parts"]:
        w.add("\\clearpage\\section{Fabricated-part fixture evidence}\n")
        for row in selected["parts"]:
            w.start("parts", row)
            w.field("parts", row, "body")
            w.field("parts", row, "design_provenance", "Design provenance")
            w.field("parts", row, "construction_provenance", "Construction provenance")
            for asset_id in row["drawings"]:
                w.figure(asset_id, "parts", row)
            w.end("parts", row)
    w.add("\\clearpage\\section{Source history and event summary archive}\n")
    for group in ("entries", "issues", "summaries", "credits", "parts"):
        rows = selected.get("history_" + group, [])
        if group == "summaries" and edition["profile"] == "separate":
            rows = rows + selected["summaries"]
        w.history = True
        for row in rows:
            if group == "entries":
                w.entry(row)
            elif group == "summaries":
                w.summary(row)
            elif group == "credits":
                w.credit(row)
            else:
                w.start(group, row)
                for field in ("body", "purpose", "source", "student_use_note", "design_provenance", "construction_provenance"):
                    w.field(group, row, field)
                if group == "issues":
                    w.add("State: " + escape(row["state"]) + "\\par\n")
                    w.issue_history(row)
                w.end(group, row)
        w.history = False
    for event in sorted(selected.get("events", []), key=lambda row: row.get("date", "")):
        w.add(r"\subsection{" + escape(event.get("name", event["event_id"])) + "}\n")
        w.add(escape(str(event.get("date", ""))) + "\\par\n")
        for ref in event.get("summary_snapshots", []) + event.get("credit_snapshots", []):
            target_id = ref.get("summary_id") or ref.get("credit_id")
            revision = ref["source_revision"]
            if (target_id, revision) in w.records:
                w.add(w.ref(target_id, revision) + "\\par\n")
        recap = event.get("recap")
        if recap:
            w.add("Dated recap: " + w.ref(recap["entry_id"], recap["source_revision"]) + "\\par\n")
        for asset_id in event.get("submitted_artifacts", []):
            asset = next(record for record in bundle["assets"] if record["asset_id"] == asset_id)
            w.add("Submitted snapshot: " + escape(asset_id) + "\\par\n")
            w.add("{\\small SHA-256: " + breakable(asset["sha256"]) + "\\par}\n")
    w.add("\\clearpage\\section{Edition and integrity record}\n")
    w.add(escape("Created: " + edition["created_at"]) + "\\par\n")
    w.add("The companion manifest pins source revisions, original bytes, fonts and renderer.\\par\n")
    for omission in edition.get("omissions", []):
        if bundle.get("capture_mode") == "local_workflow_test":
            w.add("Earlier source revision: " + w.metadata_text(omission["revision"]) + "\\par\n")
            w.add(w.metadata_text(omission["reason"]) + "\\par\n")
        else:
            w.add(escape("Omitted " + omission["id"] + ": " + omission["reason"]) + "\\par\n")
    w.add("\\end{document}\n")
    return "".join(w.parts), w.source_map


def render_summary(bundle, selected, edition, row):
    w = Writer(bundle, selected, edition, {}, {})
    w.add(w.preamble(edition))
    w.add(r"\section*{" + escape(row["summary_type"].title() + " summary") + "}\n")
    w.start("summaries", row, heading=False)
    w.field("summaries", row, "body")
    for index, code in enumerate(row.get("code_references", [])):
        w.code_info("summaries", row, code, f"code_references[{index}]")
    w.end("summaries", row)
    w.add("\\end{document}\n")
    return "".join(w.parts), w.source_map


def render_credits(bundle, selected, edition):
    w = Writer(bundle, selected, edition, {}, {})
    w.add(w.preamble(edition))
    w.add("\\section*{Current-use credit summary}\n")
    for row in selected["credits"]:
        if row.get("current_use"):
            w.start("credits", row, heading=False)
            w.field("credits", row, "source", "Source")
            w.field("credits", row, "student_use_note", "Student use note")
            w.end("credits", row)
    w.add("\\end{document}\n")
    return "".join(w.parts), w.source_map
