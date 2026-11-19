"""Loopback-only HTTP interface with contained artifact serving."""

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from .common import WorkflowError, json_bytes
from .jobs import RenderWorker, runtime_ready
from .store import Store
from . import synthesis

MAX_REQUEST_BYTES = 15 * 1024 * 1024
ARTIFACTS = {"notebook.pdf": "application/pdf", "notebook.tex": "text/plain; charset=utf-8", "manifest.json": "application/json; charset=utf-8", "source-bundle.json": "application/json; charset=utf-8", "verification.json": "application/json; charset=utf-8"}
ARTIFACTS.update({"synthesis.pdf": "application/pdf", "syntheses.json": "application/json; charset=utf-8"})
ID = r"[A-Za-z0-9_.:-]+"
STATIC = {"/": "index.html", "/index.html": "index.html", "/app.js": "app.js", "/styles.css": "styles.css", "/style.css": "style.css"}
STATIC.update({"/presentation.js": "presentation.js", "/synthesis.js": "synthesis.js", "/capture.js": "capture.js", "/issue-picker.js": "issue-picker.js"})


class WorkflowServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, data_dir, static_dir=None):
        if address[0] != "127.0.0.1":
            raise ValueError("This prototype can bind only to 127.0.0.1.")
        self.store = Store(data_dir)
        self.static_dir = Path(static_dir or Path(__file__).resolve().parents[1] / "static").resolve()
        self.worker = RenderWorker(self.store)
        super().__init__(address, Handler)
        self.worker.start()

    def server_close(self):
        self.worker.stop()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = "NotebookWorkflow/0.1"
    protocol_version = "HTTP/1.0"

    def log_message(self, format, *args):
        # Avoid recording bodies, names, filenames, or student writing in HTTP logs.
        pass

    def _guard(self, mutation=False):
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host") not in hosts:
            raise WorkflowError("This prototype accepts loopback requests only.", 403)
        if mutation:
            origin = self.headers.get("Origin")
            if origin and origin not in {"http://" + host for host in hosts}:
                raise WorkflowError("This save request must come from the local notebook workbench.", 403)
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                raise WorkflowError("Cross-site save requests are not accepted.", 403)
            media_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                raise WorkflowError("Save requests must use JSON.", 415)

    def _send(self, status, content, mime, *, download_name=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob: data:; script-src 'self'; style-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if download_name:
            self.send_header("Content-Disposition", 'attachment; filename="' + download_name + '"')
        self.end_headers()
        self.wfile.write(content)

    def _json(self, status, value):
        self._send(status, json_bytes(value), "application/json; charset=utf-8")

    def _path(self):
        path = unquote(urlsplit(self.path).path)
        if "\\" in path or "\0" in path or any(part in {".", ".."} for part in path.split("/")):
            raise WorkflowError("This path is unavailable.", 404)
        return path

    def do_GET(self):
        try:
            self._guard()
            path = self._path()
            if path == "/api/agent-index":
                return self._json(200, self.server.store.agent_index())
            if path == "/api/state":
                return self._json(200, self.server.store.state(runtime_ready()))
            match = re.fullmatch(r"/api/issues/(" + ID + r")/synthesis-history", path)
            if match:
                return self._json(200, synthesis.history(self.server.store, match[1]))
            match = re.fullmatch(r"/api/entries/(" + ID + r")/history", path)
            if match:
                return self._json(200, self.server.store.history(match[1]))
            match = re.fullmatch(r"/api/jobs/(" + ID + r")", path)
            if match:
                return self._json(200, self.server.store.get_job(match[1]))
            match = re.fullmatch(r"/assets/(" + ID + r")(/preview)?", path)
            if match:
                source, asset = self.server.store.asset_file(match[1], preview=bool(match[2]))
                mime = "image/jpeg" if match[2] else asset["mime_type"]
                download = None if mime in {"image/png", "image/jpeg"} else asset["asset_id"] + source.suffix
                return self._send(200, source.read_bytes(), mime, download_name=download)
            match = re.fullmatch(r"/artifacts/(" + ID + r")/([a-z.-]+)", path)
            if match:
                job = self.server.store.get_job(match[1])
                if job["status"] != "complete" or match[2] not in ARTIFACTS:
                    raise WorkflowError("This completed artifact is unavailable.", 404)
                job_root = self.server.store.root / "jobs" / match[1]
                root = (job_root / "output").resolve()
                source = (root / match[2]).resolve()
                if not root.is_relative_to(job_root) or not source.is_relative_to(root) or not source.is_file():
                    raise WorkflowError("Artifact not found.", 404)
                return self._send(200, source.read_bytes(), ARTIFACTS[match[2]])
            if path in STATIC:
                source = (self.server.static_dir / STATIC[path]).resolve()
                if not source.is_relative_to(self.server.static_dir) or not source.is_file():
                    raise WorkflowError("The workbench interface is not available in this checkout.", 404)
                mime = mimetypes.guess_type(source.name)[0] or "application/octet-stream"
                return self._send(200, source.read_bytes(), mime + ("; charset=utf-8" if mime.startswith("text/") or source.suffix == ".js" else ""))
            raise WorkflowError("This page or record was not found.", 404)
        except WorkflowError as exc:
            self._json(exc.status, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self._json(500, {"error": "The local request failed. Your saved source records are retained."})

    def _read_json(self):
        if self.headers.get("Transfer-Encoding"):
            raise WorkflowError("Use a fixed-length JSON request.")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise WorkflowError("Save requests need a valid content length.") from None
        if length <= 0:
            raise WorkflowError("Supply a JSON request body.")
        if length > MAX_REQUEST_BYTES:
            self.close_connection = True
            raise WorkflowError("The upload request is too large. Files can be at most 10 MiB.", 413)
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise WorkflowError("The request body was interrupted.")
        try:
            def reject_duplicates(pairs):
                obj = {}
                for key, value in pairs:
                    if key in obj:
                        raise ValueError("duplicate JSON field")
                    obj[key] = value
                return obj
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicates,
                               parse_constant=lambda token: (_ for _ in ()).throw(ValueError("non-finite JSON number")))
        except (ValueError, UnicodeDecodeError):
            raise WorkflowError("Supply valid UTF-8 JSON with distinct field names.") from None
        if not isinstance(value, dict):
            raise WorkflowError("The request body must be a JSON object.")
        return value, raw

    def do_POST(self):
        try:
            self._guard(mutation=True)
            path = self._path()
            data, raw = self._read_json()
            if path == "/api/syntheses":
                return self._json(201, synthesis.save(self.server.store, data, raw))
            match = re.fullmatch(r"/api/captures/(" + ID + r")/file", path)
            if match:
                return self._json(200, self.server.store.file_capture(match[1], data))
            routes = {"/api/captures": self.server.store.capture,"/api/members": self.server.store.create_member, "/api/issues": self.server.store.create_issue,
                      "/api/assets": self.server.store.create_asset, "/api/entries": self.server.store.create_entry}
            if path in routes:
                return self._json(201, routes[path](data, raw))
            match = re.fullmatch(r"/api/entries/(" + ID + r")/corrections", path)
            if match:
                return self._json(201, self.server.store.correct_entry(match[1], data, raw))
            if path in {"/api/previews", "/api/editions"}:
                kind = "preview" if path == "/api/previews" else "edition"
                result = self.server.store.create_job(kind, data, raw)
                self.server.worker.notify()
                return self._json(202, result)
            raise WorkflowError("This save action was not found.", 404)
        except WorkflowError as exc:
            self._json(exc.status, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self._json(500, {"error": "The save failed. Previously saved sources are retained. Reload the workbench before retrying."})
