"""Run meaningful source, rendering and immutable-edition checks."""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from notebook_poc.build import build, digest, write_json
from notebook_poc.verify import verify_edition
from pypdf import PdfReader


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    parser.add_argument("--offline", action="store_true", help="Use only already-cached TeX support files")
    args = parser.parse_args()
    tests = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    result = unittest.TextTestRunner(verbosity=1).run(tests)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit("Unit checks failed or required schema check was skipped")
    output = args.output or Path(tempfile.mkdtemp(prefix="demo-", dir=ROOT / "artifacts/test-only"))
    output = output.resolve(); output.mkdir(parents=True, exist_ok=True)
    bundle_path = ROOT / "fixtures/baseline.json"
    a = build(bundle_path, "TEST-EDITION-A", output / "edition-a", offline=args.offline)
    a_hash = digest(a / "notebook.pdf")
    b = build(bundle_path, "TEST-EDITION-B", output / "edition-b", offline=args.offline)
    assert digest(a / "notebook.pdf") == a_hash
    checks = [{"id": "UNIT", "result": "PASS", "tests": result.testsRun, "skipped": 0},
              {"id": "A-UNCHANGED-AFTER-B", "result": "PASS", "sha256": a_hash}]
    try:
        build(bundle_path, "TEST-EDITION-A", a, offline=True)
    except FileExistsError:
        checks.append({"id": "FROZEN-REPLACEMENT-REJECTED", "result": "PASS"})
    else:
        raise AssertionError("Frozen edition replacement was accepted")
    a2 = build(a / "source-bundle.json", "TEST-EDITION-A", output / "edition-a-rebuilt", offline=True)
    mapping_a = json.loads((a / "source-map.json").read_text())
    mapping_a2 = json.loads((a2 / "source-map.json").read_text())
    assert mapping_a == mapping_a2
    assert (a / "notebook.tex").read_bytes() == (a2 / "notebook.tex").read_bytes()
    assert [p.extract_text() for p in PdfReader(a / "notebook.pdf").pages] == [p.extract_text() for p in PdfReader(a2 / "notebook.pdf").pages]
    checks.append({"id": "SELF-CONTAINED-REBUILD", "result": "PASS", "byte_identical_pdf": digest(a / "notebook.pdf") == digest(a2 / "notebook.pdf")})
    btext = "\n".join(p.extract_text() for p in PdfReader(b / "notebook.pdf").pages)
    assert "Revision received:" in btext and "Historical source revision." in btext
    assert "The battery indicator was green during the run." in btext
    checks.append({"id": "CORRECTION-HISTORY-VISIBLE", "result": "PASS"})
    for subject in ("media", "fonts"):
        changed = output / ("tamper-" + subject)
        shutil.copytree(a, changed)
        candidate = next(p for p in (changed / subject).iterdir() if p.is_file() and p.suffix != ".txt")
        candidate.write_bytes(candidate.read_bytes() + b"tamper")
        assert not verify_edition(changed)["ok"]
        checks.append({"id": "TAMPER-" + subject.upper() + "-REJECTED", "result": "PASS"})
        shutil.rmtree(changed)
    bundle = json.loads(bundle_path.read_text())
    separate = deepcopy(bundle["editions"][1]); separate["edition_id"] += "-SEPARATE"; separate["profile"] = "separate"
    bundle["editions"].append(separate)
    # The derived profile keeps original source paths relative to the fixture tree.
    temporary_input = Path(tempfile.mkstemp(prefix=".separate-", suffix=".json", dir=ROOT / "fixtures")[1])
    write_json(temporary_input, bundle)
    try:
        build(temporary_input, separate["edition_id"], output / "edition-b-separate", offline=True)
    finally:
        temporary_input.unlink()
    checks.append({"id": "BOTH-SUMMARY-PROFILES", "result": "PASS"})
    try:
        build(ROOT / "fixtures/negative-overlong-summary.json", "TEST-EDITION-B", output / "overlong", offline=True)
    except ValueError as error:
        if "summary has" not in str(error):
            raise
        checks.append({"id": "OVERLONG-SUMMARY-REJECTED", "result": "PASS"})
    else:
        raise AssertionError("Overlong summary was accepted")
    report = {"ok": True, "checks": checks, "editions": {"a": str(a), "b": str(b)},
              "visual_review": "NOT RUN: inspect rasterized pages before presenting final PDFs as reviewed",
              "limits": ["Fictional inputs do not prove real student authorship or event compliance.",
                         "This is an offline renderer; no student capture application is implemented."]}
    write_json(output / "acceptance.json", report)
    print("Running prototype and checks saved to", output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
