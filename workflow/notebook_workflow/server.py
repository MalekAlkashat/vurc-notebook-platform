"""Loopback-only HTTP interface with contained artifact serving."""

import base64
import hashlib
import json
import mimetypes
import os
import secrets
import threading
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from .common import WorkflowError, json_bytes, text
from .jobs import RenderWorker, runtime_ready
from .store import Store
from . import synthesis
from .backup import BackupManager
from .alerts import dashboard
from .sessions import Sessions, SESSION_SECONDS
from .pitboard import Pitboard

MAX_REQUEST_BYTES = 15 * 1024 * 1024
ARTIFACTS = {"notebook.pdf": "application/pdf", "notebook.tex": "text/plain; charset=utf-8", "manifest.json": "application/json; charset=utf-8", "source-bundle.json": "application/json; charset=utf-8", "verification.json": "application/json; charset=utf-8"}
ARTIFACTS.update({"synthesis.pdf": "application/pdf", "syntheses.json": "application/json; charset=utf-8"})
ID = r"[A-Za-z0-9_.:-]+"
STATIC = {"/": "index.html", "/index.html": "index.html", "/app.js": "app.js", "/styles.css": "styles.css", "/style.css": "style.css"}
STATIC.update({"/presentation.js": "presentation.js", "/synthesis.js": "synthesis.js", "/capture.js": "capture.js", "/issue-picker.js": "issue-picker.js"})
STATIC["/alerts.js"] = "alerts.js"
STATIC["/drafts.js"] = "drafts.js"
STATIC["/favicon.svg"] = "favicon.svg"
STATIC.update({"/drawing.js":"drawing.js", "/drawing-data.js":"drawing-data.js", "/vendor/signature-pad.js":"vendor/signature-pad.js"})


class WorkflowServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, data_dir, static_dir=None, *, mode=None, team_id=None, team_name=None, backup_dir=None):
        if address[0] != "127.0.0.1":
            raise ValueError("This prototype can bind only to 127.0.0.1.")
        self.admin_username = os.environ.get("NOTEBOOK_ADMIN_USERNAME", "")
        self.admin_password = os.environ.get("NOTEBOOK_ADMIN_PASSWORD", "")
        self.team_username = os.environ.get("NOTEBOOK_TEAM_USERNAME", "")
        self.team_password = os.environ.get("NOTEBOOK_TEAM_PASSWORD", "")
        self.public_origin = os.environ.get("NOTEBOOK_PUBLIC_ORIGIN", "").strip()
        if self.public_origin:
            public = urlsplit(self.public_origin)
            if (public.scheme != "https" or not public.hostname or public.username or public.password
                    or public.path or public.query or public.fragment or public.netloc != public.hostname):
                raise ValueError("NOTEBOOK_PUBLIC_ORIGIN must be an HTTPS origin with a hostname and no path or port.")
            self.public_host = public.hostname
        else:
            self.public_host = None
        self.admin_session = ("", 0)
        self.admin_lock = threading.Lock()
        self.login_failures = []
        self.store = Store(data_dir, mode=mode, team_id=team_id, team_name=team_name)
        self.pitboard = Pitboard(self.store)
        self.sessions = Sessions(self.store.root / ".auth", {
            "admin": (self.admin_username, self.admin_password),
            "student": (self.team_username, self.team_password),
        })
        self.backups = BackupManager(self.store, backup_dir)
        self.static_dir = Path(static_dir or Path(__file__).resolve().parents[1] / "static").resolve()
        self.worker = RenderWorker(self.store)
        super().__init__(address, Handler)
        self.worker.start()
        self.backups.start()

    def server_close(self):
        self.backups.stop()
        self.worker.stop()
        with self.store.lock:
            self.pitboard.close()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = "NotebookWorkflow/0.1"
    protocol_version = "HTTP/1.0"

    def log_message(self, format, *args):
        # Avoid recording bodies, names, filenames, or student writing in HTTP logs.
        pass

    def _guard(self, mutation=False, content_type="application/json"):
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host")
        if host not in hosts and (not self.server.public_host or host != self.server.public_host):
            raise WorkflowError("This hostname is not configured for this notebook.", 403)
        if mutation:
            origin = self.headers.get("Origin")
            allowed_origin = self.server.public_origin if host == self.server.public_host else "http://" + host
            if origin and origin != allowed_origin:
                raise WorkflowError("This save request must come from the local notebook workbench.", 403)
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                raise WorkflowError("Cross-site save requests are not accepted.", 403)
            media_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            if media_type != content_type:
                raise WorkflowError("Save requests must use JSON.", 415)

    def _send(self, status, content, mime, *, download_name=None, cookie=None, policy=None, disposition=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Content-Security-Policy", policy or "default-src 'self'; img-src 'self' blob: data:; script-src 'self'; style-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if download_name:
            self.send_header("Content-Disposition", 'attachment; filename="' + download_name + '"')
        if disposition:
            self.send_header("Content-Disposition", disposition)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(content)

    def _json(self, status, value, *, cookie=None):
        self._send(status, json_bytes(value), "application/json; charset=utf-8", cookie=cookie)

    def _admin_cookie_name(self):
        return f"notebook_admin_{self.server.server_address[1]}"

    def _admin_cookie(self, token, max_age):
        secure = "; Secure" if self.headers.get("Host") == self.server.public_host and self.server.public_host else ""
        return f"{self._admin_cookie_name()}={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}{secure}"

    def _role(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return False
        candidate = cookie.get(self._admin_cookie_name())
        if not candidate:
            return None
        return self.server.sessions.role(candidate.value)

    def _is_admin(self):
        return self._role() == "admin"

    def _admin_login(self, data):
        username = text(data, "username", required=True, max_length=200)
        password = text(data, "password", required=True, max_length=1024)
        with self.server.admin_lock:
            now = time.monotonic()
            self.server.login_failures = [t for t in self.server.login_failures if t > now - 300]
            if len(self.server.login_failures) >= 10:
                raise WorkflowError("Too many sign-in attempts. Try again in five minutes.", 429)
            role = None
            for name, expected_user, expected_password in (("admin", self.server.admin_username, self.server.admin_password),
                                                            ("student", self.server.team_username, self.server.team_password)):
                if expected_user and expected_password and secrets.compare_digest(username.encode(), expected_user.encode()) and secrets.compare_digest(password.encode(), expected_password.encode()):
                    role = name
                    break
            if role is None:
                self.server.login_failures.append(now)
                raise WorkflowError("Incorrect username or password.", 401)
            self.server.login_failures.clear()
            token = self.server.sessions.create(role)
        return self._json(200, {"admin": role == "admin", "role": role}, cookie=self._admin_cookie(token, SESSION_SECONDS))


    def _path(self):
        path = unquote(urlsplit(self.path).path)
        if "\\" in path or "\0" in path or any(part in {".", ".."} for part in path.split("/")):
            raise WorkflowError("This path is unavailable.", 404)
        return path

    @staticmethod
    def _pitboard_path(path):
        return path in {"/api/board", "/api/management", "/api/recovery-page", "/backup-check"} or path.startswith(
            ("/api/file/", "/api/cats/", "/api/recovery", "/api/notebook/"))

    def _serve_pitboard(self, method, body=b""):
        role = self._role()
        if not role:
            raise WorkflowError("Sign in to access Pitboard.", 401)
        parsed = urlsplit(self.path)
        path = ("/" if parsed.path == "/index.html" else parsed.path) + ("?" + parsed.query if parsed.query else "")
        result = self.server.pitboard.request(method, path, body, self.headers.get("Content-Type", ""), role)
        headers = result["headers"]
        content = base64.b64decode(result["body"])
        policy = headers.get("content-security-policy")
        if parsed.path in {"/", "/index.html"} and result["status"] == 200:
            nonce = secrets.token_urlsafe(24)
            content = content.replace(b"<script>", f'<script nonce="{nonce}">'.encode(), 1)
            policy = (f"default-src 'self'; script-src 'nonce-{nonce}'; style-src 'self' 'unsafe-inline'; "
                      "img-src 'self' data: blob: https:; frame-ancestors 'none'; base-uri 'none'; "
                      "object-src 'none'; form-action 'self'")
        return self._send(result["status"], content,
                          headers.get("content-type", "application/octet-stream"),
                          policy=policy,
                          disposition=headers.get("content-disposition"))

    def do_PUT(self):
        try:
            path = self._path()
            supplied = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
            expected = supplied if path.startswith("/api/cats/") and supplied in {"image/png", "image/jpeg", "image/gif", "image/webp"} else "application/octet-stream"
            self._guard(mutation=True, content_type=expected)
            if not self._role():
                raise WorkflowError("Sign in to upload files.", 401)
            if not re.fullmatch(r"/api/(?:file|cats)/[a-f0-9]{24}", path):
                raise WorkflowError("Upload route unavailable.", 404)
            if self.headers.get("Transfer-Encoding"):
                raise WorkflowError("Supply a fixed-length upload.", 400)
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                raise WorkflowError("Supply the upload length.", 400) from None
            if not 0 < length <= 25_000_000:
                self.close_connection = True
                raise WorkflowError("Choose a file up to 25 MB.", 413)
            content = self.rfile.read(length)
            if len(content) != length:
                raise WorkflowError("Upload was interrupted.", 400)
            return self._serve_pitboard("PUT", content)
        except WorkflowError as exc:
            self._json(exc.status, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self._json(500, {"error": "The upload could not finish. Retry this file."})

    def do_GET(self):
        try:
            self._guard()
            path = self._path()
            if path in {"/", "/index.html"} and not self._role():
                source = self.server.static_dir / "login.html"
                return self._send(200, source.read_bytes(), "text/html; charset=utf-8")
            if path == "/favicon.svg":
                return self._send(200, (self.server.static_dir / STATIC[path]).read_bytes(), "image/svg+xml")
            if path in {"/login.js", "/style.css", "/styles.css"}:
                source = self.server.static_dir / ("login.js" if path == "/login.js" else STATIC[path])
                return self._send(200, source.read_bytes(), "application/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8")
            if not self._role():
                raise WorkflowError("Sign in to access the notebook.", 401)
            if path in {"/", "/index.html"}:
                return self._serve_pitboard("GET")
            if path == "/notebook":
                source = self.server.static_dir / "index.html"
                return self._send(200, source.read_bytes(), "text/html; charset=utf-8")
            preview = re.fullmatch(r"/api/file/([a-f0-9]{24})/preview", path)
            if preview:
                source = self.server.pitboard.preview(preview[1])
                mime = mimetypes.guess_type(source.name)[0] or "image/jpeg"
                return self._send(200, source.read_bytes(), mime)
            if self._pitboard_path(path):
                return self._serve_pitboard("GET")
            if path == "/api/health":
                return self._json(200, {"ok": True})
            if path == "/api/alerts":
                if not self._is_admin():
                    raise WorkflowError("Administrator access is required for operational alerts.", 403)
                return self._json(200, dashboard(self.server.store, self.server.backups, runtime_ready()))
            if path == "/api/backups":
                if not self._is_admin():
                    raise WorkflowError("Administrator access is required for backups.", 403)
                return self._json(200, self.server.backups.status())
            if path == "/api/agent-index":
                return self._json(200, self.server.store.agent_index())
            if path == "/api/state":
                role = self._role()
                username = self.server.admin_username if role == "admin" else self.server.team_username
                scope = hashlib.sha256(json_bytes([self.server.store.identity, role, username])).hexdigest()
                return self._json(200, {**self.server.store.state(runtime_ready()), "admin": role == "admin", "draft_scope": scope})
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
            if path == "/api/admin/login":
                return self._admin_login(data)
            if path == "/api/admin/logout":
                cookie = SimpleCookie(self.headers.get("Cookie", ""))
                candidate = cookie.get(self._admin_cookie_name())
                if candidate:
                    self.server.sessions.revoke(candidate.value)
                return self._json(200, {"admin": False}, cookie=self._admin_cookie("", 0))
            if not self._role():
                raise WorkflowError("Sign in to access the notebook.", 401)
            if path == "/api/backups":
                if not self._is_admin():
                    raise WorkflowError("Administrator access is required for backups.", 403)
                try:
                    return self._json(202, self.server.backups.request())
                except ValueError as exc:
                    raise WorkflowError(str(exc), 503) from None
            if self._pitboard_path(path):
                return self._serve_pitboard("POST", raw)
            if path == "/api/syntheses":
                return self._json(201, synthesis.save(self.server.store, data, raw))
            match = re.fullmatch(r"/api/captures/(" + ID + r")/file", path)
            if match:
                return self._json(200, self.server.store.file_capture(match[1], data))
            if path == "/api/members":
                if not self._is_admin():
                    raise WorkflowError("Sign in as admin to add student names.", 403)
                return self._json(201, self.server.pitboard.add_member(data, raw))
            routes = {"/api/captures": self.server.store.capture, "/api/issues": self.server.store.create_issue,
                      "/api/assets": self.server.store.create_asset, "/api/entries": self.server.store.create_entry}
            if path in routes:
                return self._json(201, routes[path](data, raw))
            match = re.fullmatch(r"/api/entries/(" + ID + r")/corrections", path)
            if match:
                return self._json(201, self.server.store.correct_entry(match[1], data, raw))
            if path in {"/api/previews", "/api/editions"}:
                if not self._is_admin():
                    raise WorkflowError("Sign in as admin to publish.", 403)
                kind = "preview" if path == "/api/previews" else "edition"
                result = self.server.store.create_job(kind, data, raw, administrator=self.server.admin_username)
                self.server.worker.notify()
                return self._json(202, result)
            raise WorkflowError("This save action was not found.", 404)
        except WorkflowError as exc:
            self._json(exc.status, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self._json(500, {"error": "The save failed. Previously saved sources are retained. Reload the workbench before retrying."})
