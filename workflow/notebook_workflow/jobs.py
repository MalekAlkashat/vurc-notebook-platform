"""A single local render worker; source selection happens before queueing."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import threading

from notebook_poc.build import PROJECT, build, write_json
from notebook_poc.contracts import GROUP_IDS

from .common import utc_now
from .reading_pdf import build_reading_pdf


def runtime_ready():
    candidate = os.environ.get("NOTEBOOK_TECTONIC") or shutil.which("tectonic")
    return bool((candidate and Path(candidate).is_file()) or (PROJECT / ".runtime/bin/tectonic").is_file())


class RenderWorker:
    def __init__(self, store):
        self.store = store
        self.wake = threading.Event()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, name="notebook-render-worker", daemon=True)

    def start(self):
        self.thread.start()

    def notify(self):
        self.wake.set()

    def stop(self):
        self.stop_event.set()
        self.wake.set()
        # A renderer already in progress may finish. If the process exits instead,
        # Store's next startup reports that interrupted job as failed.
        if self.thread.is_alive():
            self.thread.join(timeout=2)

    def _run(self):
        while not self.stop_event.is_set():
            job = self.store.next_job()
            if job is None:
                self.wake.wait(timeout=0.5)
                self.wake.clear()
                continue
            try:
                self._render(job)
            except Exception as exc:
                # Renderer exceptions can contain internal paths. Preserve details
                # locally for debugging, and give the interface a useful public error.
                directory = self.store.root / "jobs" / job["job_id"]
                (directory / "error.txt").write_text(str(exc), encoding="utf-8")
                message = "Notebook rendering failed. Your entries and original files are retained. Review the build error before requesting a new preview."
                if not runtime_ready():
                    message = "The local LaTeX runtime is unavailable. Run the renderer setup, then request a new preview. Your source entries are retained."
                elif "Missing/changed source text" in str(exc) or "PDF verification failed" in str(exc):
                    message = "The PDF did not pass source or layout verification. Your writing and original files are retained. The layout may need a renderer fix; request a new build after the problem is resolved."
                self.store.finish_job(job["job_id"], error=message)

    def _render(self, job):
        directory = self.store.root / "jobs" / job["job_id"]
        snapshot = directory / "input"
        input_bytes = (snapshot / "bundle.json").read_bytes()
        if hashlib.sha256(input_bytes).hexdigest() != job["input_bundle_sha256"]:
            raise ValueError("Queued source bundle changed after request-time selection.")
        bundle = json.loads(input_bytes)
        drafts = []
        if job.get("synthesis_sha256"):
            draft_bytes = (snapshot / "syntheses.json").read_bytes()
            if hashlib.sha256(draft_bytes).hexdigest() != job["synthesis_sha256"]:
                raise ValueError("Queued synthesis changed after request-time selection.")
            drafts = json.loads(draft_bytes)
        requests = [record["capture_request"] for group in GROUP_IDS for record in bundle[group]]
        requests += [asset["capture_request"] for asset in bundle["assets"]]
        requests.append(job["capture_request"])
        for draft in drafts:
            requests.extend([draft["capture_request"], draft["original_payload"]])
        for reference in requests:
            path = (snapshot / reference["path"]).resolve()
            if not path.is_relative_to(snapshot.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != reference["sha256"]:
                raise ValueError("Queued original request bytes changed after capture.")
        output = build(snapshot / "bundle.json", job["edition_id"], directory / "output", offline=True, publication=False)
        reading_check = None
        if drafts:
            shutil.copy2(snapshot / "syntheses.json", output / "syntheses.json")
            shutil.copytree(snapshot / "syntheses", output / "syntheses")
            reading_check = build_reading_pdf(output, bundle, drafts)
        # Preserve exact HTTP JSON bytes as additional frozen capture evidence.
        # Baseline renderer snapshots are untouched; this job's files are still
        # private to the worker until the database marks the job complete.
        request_hashes = {}
        source = snapshot / "capture-requests"
        if source.is_dir():
            target = output / "capture-requests"
            shutil.copytree(source, target)
            for path in sorted(target.iterdir()):
                request_hashes[str(path.relative_to(output))] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path = output / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if drafts:
            manifest["synthesis_versions"] = [{"issue_id": draft["issue_id"], "revision": draft["source_revision"],
                                                "sources": draft["sources"], "stale": draft["stale"]} for draft in drafts]
            for name in ("synthesis.pdf", "synthesis.tex", "syntheses.json"):
                manifest["artifacts"][name] = hashlib.sha256((output / name).read_bytes()).hexdigest()
        manifest["workflow"] = {"kind": job["kind"], "job_id": job["job_id"], "label": job["label"],
                                "capture_request_files": request_hashes, "capture_mode": bundle["capture_mode"],
                                "identity": "Self-declared student identity, not authenticated",
                                "completed_at": utc_now()}
        write_json(manifest_path, manifest)
        verification_path = output / "verification.json"
        verification = json.loads(verification_path.read_text(encoding="utf-8"))
        if any(hashlib.sha256((output / locator).read_bytes()).hexdigest() != digest for locator, digest in request_hashes.items()):
            raise ValueError("Frozen capture request bytes changed.")
        verification["checks"].append({"id": "WORKFLOW-RAW-CAPTURE", "result": "PASS", "files": len(request_hashes)})
        if reading_check:
            verification["checks"].append({"id": "WORKFLOW-SYNTHESIS-TEXT", **reading_check})
        write_json(verification_path, verification)
        # verification.json wasn't listed in the renderer's manifest at build time;
        # include the final workflow check rather than leaving an untracked result.
        manifest["artifacts"]["verification.json"] = hashlib.sha256(verification_path.read_bytes()).hexdigest()
        write_json(manifest_path, manifest)
        if self.stop_event.is_set():
            self.store.finish_job(job["job_id"], error="Rendering was interrupted while the server was closing. Request a new preview or edition to retry.")
            return
        self.store.finish_job(job["job_id"], pdf_sha256=hashlib.sha256((output / "notebook.pdf").read_bytes()).hexdigest(), page_count=verification["page_count"])
