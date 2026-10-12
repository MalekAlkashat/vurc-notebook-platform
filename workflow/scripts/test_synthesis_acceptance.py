#!/usr/bin/env python3
"""Exercise multi-student synthesis, staleness and frozen reading PDFs over HTTP."""

import argparse
import base64
import json
from pathlib import Path

from test_acceptance import Server, digest, png_bytes, require, write_json


def run(output):
    if output.exists():
        raise FileExistsError("Choose a new evidence directory.")
    output.mkdir(parents=True)
    server = Server(output)
    evidence = {"test_only": True, "checks": []}

    def passed(name):
        evidence["checks"].append({"id": name, "result": "PASS"})
        write_json(output / "acceptance.json", evidence)
        print("PASS " + name, flush=True)

    try:
        server.start()
        a = server.json("POST", "/api/members", {"display_name": "TEST source author A"}, expected=201)["member_id"]
        b = server.json("POST", "/api/members", {"display_name": "TEST source author B"}, expected=201)["member_id"]
        issue = server.json("POST", "/api/issues", {"member_id": a, "title": "Fictional synthesis test", "purpose": "API fixture"}, expected=201)["issue_id"]
        image = server.json("POST", "/api/assets", {"member_id": a, "filename": "fixture.png", "caption": "TEST image", "content_base64": base64.b64encode(png_bytes()).decode()}, expected=201)
        fields = {"member_id": a, "primary_issue": issue, "title": "First report", "entry_type": "update", "body": "TEST original A",
                  "work_date": "2026-01-26", "time_label": "January 26", "assets": [image["asset_id"]]}
        first = server.json("POST", "/api/entries", fields, expected=201)["entry"]
        second = server.json("POST", "/api/entries", {**fields, "member_id": b, "title": "Second report", "body": "TEST original B"}, expected=201)["entry"]
        sources = [{"entry_id": e["entry_id"], "source_revision": e["source_revision"]} for e in (first, second)]
        payload = {"member_id": a, "issue_id": issue, "title": "Combined TEST account", "body": "## Development\n\nTwo source authors contributed to this fictional test.",
                   "authorship": "ai_assisted", "sources": sources, "figures": [{"asset_id": image["asset_id"], "caption": "TEST fixture image"}]}
        draft = server.json("POST", "/api/syntheses", payload, expected=201)
        state = server.json("GET", "/api/state")
        require([e["body"] for e in state["entries"]] == [first["body"], second["body"]], "Synthesis changed source writing")
        require(not state["syntheses"][0]["stale"], "New synthesis was incorrectly stale")
        passed("HTTP-MULTI-STUDENT-SYNTHESIS-PRESERVES-SOURCES")
        job = server.json("POST", "/api/editions", {"member_id": a, "label": "TEST frozen synthesis"}, expected=202)
        later = server.json("POST", "/api/syntheses", {**payload, "expected_revision": draft["source_revision"], "body": "Later TEST editorial version"}, expected=201)
        job = server.wait_job(job["job_id"])
        code, pdf, _ = server.request("GET", job["reading_url"])
        require(code == 200 and pdf.startswith(b"%PDF-"), "Reading PDF did not open")
        code, snapshot, _ = server.request("GET", job["synthesis_url"])
        require(code == 200 and isinstance(snapshot, list), "Synthesis snapshot did not open")
        frozen = snapshot[0]
        require(frozen["source_revision"] == draft["source_revision"], "Edition used a later synthesis")
        manifest = server.json("GET", job["manifest_url"])
        require(digest(pdf) == manifest["artifacts"]["synthesis.pdf"], "Reading PDF failed manifest integrity")
        (output / "reading.pdf").write_bytes(pdf)
        passed("HTTP-FROZEN-READING-PDF-PINS-DRAFT-AND-IMAGES")
        corrected = server.json("POST", f"/api/entries/{first['entry_id']}/corrections", {**fields, "expected_revision": first["source_revision"], "reason": "TEST correction", "body": "TEST revised source"}, expected=201)["entry"]
        require(server.json("GET", "/api/state")["syntheses"][0]["stale"], "Corrected source did not mark synthesis stale")
        server.json("POST", "/api/syntheses", {**payload, "expected_revision": later["source_revision"]}, expected=409)
        passed("HTTP-STALE-SOURCE-REQUIRES-REVIEW")
        updated_sources = [{"entry_id": e["entry_id"], "source_revision": e["source_revision"]} for e in (corrected, second)]
        updated = server.json("POST", "/api/syntheses", {**payload, "expected_revision": later["source_revision"], "sources": updated_sources, "body": "Updated TEST account"}, expected=201)
        require(not updated["stale"], "Updated synthesis remained stale")
        history = server.json("GET", f"/api/issues/{issue}/synthesis-history")["revisions"]
        require(len(history) == 3 and history[-1]["body"] == payload["body"], "Synthesis history was lost")
        code, frozen_pdf, _ = server.request("GET", job["reading_url"])
        require(code == 200 and frozen_pdf == pdf, "Source correction altered the fixed reading PDF")
        server.stop(); server.start()
        require(server.json("GET", "/api/state")["syntheses"][0]["body"] == updated["body"], "Restart lost synthesis")
        passed("HTTP-UPDATE-HISTORY-AND-RESTART")
        evidence["ok"] = True
        write_json(output / "acceptance.json", evidence)
    finally:
        server.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output.resolve())
