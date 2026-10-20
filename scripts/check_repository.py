#!/usr/bin/env python3
"""Check portable documentation links and common local-only tracked paths."""

from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
LOCAL_DIRECTORIES = {".data", ".test-output", ".local", ".venv", ".deps", ".runtime", "__pycache__", "node_modules"}


def private_paths(paths):
    findings = []
    for name in paths:
        path = Path(name)
        if (LOCAL_DIRECTORIES.intersection(path.parts)
                or path.name == ".env" or path.name.startswith(".env.")
                or path.name.lower() == "auk2.pdf"
                or path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}):
            findings.append(f"Local-only path must not be tracked: {name}")
    return findings


def document_links(root, documents):
    findings = []
    count = 0
    for document in documents:
        text = re.sub(r"^```.*?^```[^\n]*$", "", document.read_text(encoding="utf-8"), flags=re.M | re.S)
        for target in re.findall(r"\[[^\]]*\]\(([^\n)]+)\)", text):
            parsed = urlsplit(target.strip("<>"))
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            relative = Path(unquote(parsed.path))
            if relative.is_absolute():
                findings.append(f"{document.relative_to(root)}: nonportable absolute link {target}")
                continue
            destination = (document.parent / relative).resolve()
            if not destination.is_relative_to(root) or not destination.exists():
                findings.append(f"{document.relative_to(root)}: broken or outside-repository link {target}")
            count += 1
    return count, findings


def main():
    paths = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"], text=True).split("\0")
    documents = list(ROOT.glob("*.md")) + list((ROOT / "docs").rglob("*.md"))
    documents += list((ROOT / ".github").rglob("*.md"))
    documents += list((ROOT / "workflow").glob("*.md"))
    documents += [ROOT / "notebook-renderer-poc" / name for name in ("README.md", "CONTRACT.md", "fixtures/README.md")]
    documents = sorted(set(path for path in documents if path.is_file()))
    count, failures = document_links(ROOT, documents)
    failures += private_paths(name for name in paths if name)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"Repository checks passed: {count} local links in {len(documents)} documents; tracked local-only paths excluded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
