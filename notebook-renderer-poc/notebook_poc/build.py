"""Validate, render and freeze a self-contained local edition."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from datetime import datetime

from .latex import render_notebook, render_summary, render_credits, ID_FIELDS, anchor


PROJECT = Path(__file__).resolve().parents[1]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def runtime(compiler=None):
    candidate = compiler or os.environ.get("NOTEBOOK_TECTONIC") or shutil.which("tectonic")
    if not candidate:
        local = PROJECT / ".runtime/bin/tectonic"
        candidate = str(local) if local.exists() else None
    if not candidate:
        raise RuntimeError("No LaTeX compiler found. Run scripts/setup_runtime.py or set NOTEBOOK_TECTONIC.")
    candidate = str(Path(candidate).resolve())
    env = os.environ.copy()
    env["TECTONIC_UNTRUSTED_MODE"] = "1"
    env["SOURCE_DATE_EPOCH"] = "1791792000"
    cache = Path(env.get("TECTONIC_CACHE_DIR", PROJECT / ".runtime/cache")).resolve()
    config = Path(env.get("XDG_CONFIG_HOME", PROJECT / ".runtime/config")).resolve()
    cache.mkdir(parents=True, exist_ok=True); config.mkdir(parents=True, exist_ok=True)
    env["TECTONIC_CACHE_DIR"] = str(cache)
    env["XDG_CACHE_HOME"] = str(cache)
    env["XDG_CONFIG_HOME"] = str(config)
    version = subprocess.check_output([candidate, "--version"], env=env, text=True).strip()
    return candidate, env, version


def compile_tex(tex_path, executable, env, offline=True):
    cmd = [executable, "-X", "compile", "--untrusted", "--keep-logs", "--keep-intermediates"]
    if offline:
        cmd.append("--only-cached")
    cmd += ["--outdir", str(tex_path.parent), tex_path.name]
    result = subprocess.run(cmd, cwd=tex_path.parent, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=120)
    tex_path.with_suffix(".compiler.txt").write_text(result.stdout + result.stderr, encoding="utf-8")
    if result.returncode or not tex_path.with_suffix(".pdf").exists():
        raise RuntimeError("LaTeX compilation failed: " + (result.stdout + result.stderr)[-1800:])
    return tex_path.with_suffix(".pdf")


def page_map(aux_path, source_map):
    text = aux_path.read_text(encoding="utf-8") if aux_path.exists() else ""
    labels = {}
    for match in re.finditer(r"\\newlabel\{([^}]+)\}\{\{[^}]*\}\{(\d+)\}", text):
        labels[match[1]] = int(match[2])
    for field in source_map:
        field["page_start"] = labels.get(field["anchor"])
        field["page_end"] = labels.get(field["anchor"] + "-end", field["page_start"])
    return labels


def build(input_path, edition_id, output_dir, *, compiler=None, offline=True, publication=False):
    from .contracts import validate_edition, select_records, asset_locator
    input_path = Path(input_path).resolve(); base = input_path.parent
    bundle = json.loads(input_path.read_text(encoding="utf-8"))
    report = validate_edition(bundle, edition_id, base, publication=publication or bundle.get("test_only") is False)
    if not report["ok"]:
        raise ValueError(json.dumps(report["blockers"], indent=2))
    edition = next(row for row in bundle["editions"] if row["edition_id"] == edition_id)
    selected = select_records(bundle, edition_id)
    destination = Path(output_dir).resolve()
    if destination.exists():
        raise FileExistsError("Frozen output already exists; choose a new output directory/edition.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    executable, env, version = runtime(compiler)
    staging = Path(tempfile.mkdtemp(prefix=".edition-", dir=destination.parent))
    try:
        shutil.copytree(PROJECT / "fonts", staging / "fonts")
        shutil.copytree(PROJECT / "notebook_poc", staging / "render-source/notebook_poc", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(PROJECT / "schemas", staging / "render-source/schemas")
        media = staging / "media"; media.mkdir()
        (staging / "sources").mkdir()
        frozen_bundle = dict(bundle)
        omitted_keys = {(r["id"], r["revision"]) for r in edition.get("omissions", [])}
        for group, id_field in ID_FIELDS.items():
            rows = selected.get(group, []) + selected.get("history_" + group, [])
            rows += [r for r in bundle.get(group, []) if (r[id_field], r.get("source_revision")) in omitted_keys]
            latest_receipt = {}
            for row in rows:
                if row.get("revision_received_at"):
                    receipt = datetime.fromisoformat(row["revision_received_at"])
                    latest_receipt[row[id_field]] = max(receipt, latest_receipt.get(row[id_field], receipt))
            rows += [r for r in bundle.get(group, []) if r.get("revision_received_at")
                     and r[id_field] in latest_receipt
                     and datetime.fromisoformat(r["revision_received_at"]) <= latest_receipt[r[id_field]]]
            unique = {(r[id_field], r.get("source_revision")): r for r in rows}
            frozen_bundle[group] = list(unique.values())
        frozen_bundle["editions"] = [edition]
        asset_ids = set(edition.get("assets", []))
        for row in frozen_bundle["entries"]:
            asset_ids.update(row.get("assets", []))
        frozen_bundle["assets"] = [r for r in bundle["assets"] if r["asset_id"] in asset_ids]
        asset_paths = {"__output_root__": str(staging)}
        media_hashes = {}
        for row in frozen_bundle["assets"]:
            if row["status"] != "verified":
                continue
            locator = asset_locator(row)
            source = (base / locator).resolve()
            if not source.is_relative_to(base) or digest(source) != row["sha256"]:
                raise ValueError("Asset containment/hash changed during build: " + row["asset_id"])
            retained = staging / locator
            retained.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, retained)
            if row["mime_type"] == "image/heic":
                preview = row["preview"]
                source = (base / preview["path"]).resolve()
                if not source.is_relative_to(base) or digest(source) != preview["sha256"]:
                    raise ValueError("HEIC preview changed during build: " + row["asset_id"])
                retained_preview = staging / preview["path"]
                retained_preview.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, retained_preview)
                media_hashes[preview["path"]] = digest(retained_preview)
            target = media / (hashlib.sha256(row["asset_id"].encode()).hexdigest()[:12] + source.suffix.lower())
            shutil.copy2(source, target)
            asset_paths[row["asset_id"]] = "media/" + target.name
            media_hashes["media/" + target.name] = digest(target)
            media_hashes[locator] = digest(retained)
        source_hashes = {}
        for group in ID_FIELDS:
            seen = set()
            for row in frozen_bundle[group]:
                key = (row[ID_FIELDS[group]], row.get("source_revision"))
                if key in seen:
                    continue
                seen.add(key)
                payload = row.get("original_payload")
                if not payload:
                    continue
                source = (base / payload["path"]).resolve()
                if not source.is_relative_to(base) or digest(source) != payload["sha256"]:
                    raise ValueError("Source payload changed during build: " + row[ID_FIELDS[group]])
                target = staging / payload["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                source_hashes["/".join(key)] = {"path": payload["path"], "sha256": digest(source)}
        write_json(staging / "source-bundle.json", frozen_bundle)
        write_json(staging / "validation.json", report)
        tex, spans = render_notebook(bundle, selected, edition, asset_paths, report)
        tex_path = staging / "notebook.tex"; tex_path.write_text(tex, encoding="utf-8", newline="\n")
        compile_tex(tex_path, executable, env, offline)
        labels = page_map(staging / "notebook.aux", spans)
        write_json(staging / "source-map.json", {"fields": spans, "destinations": labels,
                                                   "normalization": "Markdown syntax, escaping and layout whitespace only"})
        summaries = []
        for row in selected["summaries"]:
            filename = "summary-" + row["summary_type"]
            summary_tex, _ = render_summary(bundle, selected, edition, row)
            path = staging / (filename + ".tex"); path.write_text(summary_tex, encoding="utf-8", newline="\n")
            pdf = compile_tex(path, executable, env, offline)
            summaries.append({"id": row["summary_id"], "revision": row["source_revision"], "type": row["summary_type"], "file": pdf.name})
        credits_tex, _ = render_credits(bundle, selected, edition)
        credits_path = staging / "summary-credit.tex"; credits_path.write_text(credits_tex, encoding="utf-8", newline="\n")
        compile_tex(credits_path, executable, env, offline)
        fonts = {p.name: digest(p) for p in (staging / "fonts").iterdir() if p.is_file()}
        render_sources = {str(p.relative_to(staging)): digest(p) for p in (staging / "render-source").rglob("*") if p.is_file()}
        artifacts = {p.name: digest(p) for p in staging.iterdir() if p.is_file() and p.suffix in (".pdf", ".tex", ".json")}
        manifest = {"edition": edition, "schema_version": bundle["schema_version"], "test_only": bundle["test_only"],
                    "input_bundle_sha256": digest(input_path), "sources": source_hashes, "fonts": fonts,
                    "media": media_hashes,
                    "renderer": {"name": version, "binary_sha256": digest(executable), "offline": offline,
                                 "source_date_epoch": env["SOURCE_DATE_EPOCH"], "source_files": render_sources,
                                 "profile": {"paper": "A4", "margin_mm": 22, "body_pt": 11}}, "artifacts": artifacts,
                    "summaries": summaries, "frozen": True}
        if not bundle["test_only"]:
            manifest["team"] = bundle["team"]
        write_json(staging / "manifest.json", manifest)
        from .verify import verify_edition
        verification = verify_edition(staging)
        write_json(staging / "verification.json", verification)
        if not verification["ok"]:
            raise ValueError("PDF verification failed: " + json.dumps(verification["failures"]))
        staging.rename(destination)
    except Exception:
        failed = destination.parent / (destination.name + "-failed")
        if failed.exists():
            shutil.rmtree(failed)
        staging.rename(failed)
        raise
    return destination
