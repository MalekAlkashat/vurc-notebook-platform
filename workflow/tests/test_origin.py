"""Host and browser-origin checks for local and explicitly configured access."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import patch

from notebook_workflow.server import WorkflowServer


class OriginTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        with patch.dict(os.environ, {"NOTEBOOK_PUBLIC_ORIGIN": "https://notebook.malek.buzz", "NOTEBOOK_ADMIN_USERNAME": "admin", "NOTEBOOK_ADMIN_PASSWORD": "admin-password", "NOTEBOOK_TEAM_USERNAME": "team", "NOTEBOOK_TEAM_PASSWORD": "team-password"}):
            self.server = WorkflowServer(("127.0.0.1", 0), self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def request(self, host, origin=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1])
        headers = {"Host": host, "Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        conn.request("POST", "/api/admin/login", body='{}', headers=headers)
        response = conn.getresponse()
        response.read()
        conn.close()
        return response.status

    def test_exact_host_and_origin_are_allowed(self):
        self.assertNotEqual(self.request("notebook.malek.buzz", "https://notebook.malek.buzz"), 403)
        self.assertEqual(self.request("notebook.malek.buzz", "https://other.example"), 403)
        self.assertEqual(self.request("other.example", "https://notebook.malek.buzz"), 403)
        self.assertEqual(self.request("notebook.malek.buzz", "http://notebook.malek.buzz"), 403)

    def test_tunnel_redirect_precedes_login_and_preserves_join_path(self):
        for path in ("/", "/join", "/admin", "/?settings=1"):
            conn = http.client.HTTPConnection(*self.server.server_address)
            conn.request("GET", path, headers={"Host": self.server.public_host, "X-Forwarded-Proto": "http"})
            response = conn.getresponse()
            self.assertEqual(response.status, 308)
            self.assertEqual(response.getheader("Location"), self.server.public_origin + path)
            self.assertEqual(response.read(), b"")
            conn.close()
        for host, proto, expected in ((self.server.public_host, "https", 200),
                                      ("example.invalid", "http", 403),
                                      (f"127.0.0.1:{self.server.server_address[1]}", "http", 200)):
            conn = http.client.HTTPConnection(*self.server.server_address)
            conn.request("GET", "/", headers={"Host": host, "X-Forwarded-Proto": proto})
            self.assertEqual(conn.getresponse().status, expected)
            conn.close()

    def test_plain_public_writes_do_not_redirect_or_issue_sessions(self):
        conn = http.client.HTTPConnection(*self.server.server_address)
        conn.request("POST", "/api/admin/login", json.dumps({"username": "team", "password": "team-password"}),
                     {"Host": self.server.public_host, "X-Forwarded-Proto": "http", "Content-Type": "application/json"})
        response = conn.getresponse()
        self.assertEqual(response.status, 403)
        self.assertIsNone(response.getheader("Set-Cookie"))
        self.assertIsNone(response.getheader("Location"))
        conn.close()

    def exchange(self, method, path, body=None, cookie=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1])
        headers = {"Host": "notebook.malek.buzz"}
        if body is not None:
            headers.update({"Content-Type": "application/json", "Origin": "https://notebook.malek.buzz"})
            body = json.dumps(body)
        if cookie:
            headers["Cookie"] = cookie
        conn.request(method, path, body, headers)
        response = conn.getresponse()
        payload = response.read()
        result = response.status, response.getheader("Set-Cookie"), payload
        conn.close()
        return result

    def test_sign_in_protects_data_and_admin_actions(self):
        for path in ("/api/state", "/api/health", "/api/alerts", "/api/agent-index", "/assets/example", "/artifacts/example/notebook.pdf"):
            self.assertEqual(self.exchange("GET", path)[0], 401)
        self.assertEqual(self.exchange("POST", "/api/issues", {})[0], 401)
        self.assertEqual(self.exchange("POST", "/api/admin/login", {"username": "team", "password": "wrong"})[0], 401)
        status, cookie, _ = self.exchange("POST", "/api/admin/login", {"username": "team", "password": "team-password"})
        self.assertEqual(status, 200)
        self.assertIn("Secure", cookie)
        self.assertIn("Max-Age=604800", cookie)
        self.assertEqual(self.exchange("GET", "/api/state", cookie=cookie)[0], 200)
        self.assertEqual(self.exchange("POST", "/api/members", {"display_name": "Student"}, cookie)[0], 403)
        self.assertEqual(self.exchange("GET", "/api/backups", cookie=cookie)[0], 403)
        self.assertEqual(self.exchange("GET", "/api/alerts", cookie=cookie)[0], 403)
        self.assertEqual(self.exchange("GET", "/api/health", cookie=cookie)[0], 200)
        self.assertEqual(self.exchange("POST", "/api/backups", {}, cookie)[0], 403)
        self.assertEqual(self.exchange("POST", "/api/admin/logout", {}, cookie)[0], 200)
        self.assertEqual(self.exchange("GET", "/api/state", cookie=cookie)[0], 401)
        _, admin_cookie, _ = self.exchange("POST", "/api/admin/login", {"username": "admin", "password": "admin-password"})
        self.assertEqual(self.exchange("POST", "/api/members", {"display_name": "Student"}, admin_cookie)[0], 201)
        self.assertEqual(self.exchange("GET", "/api/backups", cookie=admin_cookie)[0], 200)
        code, _, body = self.exchange("GET", "/api/alerts", cookie=admin_cookie)
        self.assertEqual(code, 200)
        self.assertIn("alerts", json.loads(body))
        self.assertEqual(self.exchange("POST", "/api/backups", {}, admin_cookie)[0], 503)

    def test_both_role_cookies_survive_http_server_restart(self):
        cookies = {}
        for username, role in (("admin", "admin"), ("team", "student")):
            code, cookie, _ = self.exchange("POST", "/api/admin/login", {"username": username, "password": username + "-password"})
            self.assertEqual(code, 200)
            cookies[role] = cookie.split(";", 1)[0]
        address = self.server.server_address
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        with patch.dict(os.environ, {"NOTEBOOK_PUBLIC_ORIGIN": "https://notebook.malek.buzz", "NOTEBOOK_ADMIN_USERNAME": "admin", "NOTEBOOK_ADMIN_PASSWORD": "admin-password", "NOTEBOOK_TEAM_USERNAME": "team", "NOTEBOOK_TEAM_PASSWORD": "team-password"}):
            self.server = WorkflowServer(address, self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        for role, cookie in cookies.items():
            code, _, payload = self.exchange("GET", "/api/state", cookie=cookie)
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(payload)["admin"], role == "admin")
        self.assertEqual(self.exchange("GET", "/api/alerts", cookie=cookies["student"])[0], 403)

    def test_student_photo_upload_serves_exact_original_and_jpeg_preview(self):
        import base64
        from io import BytesIO
        from PIL import Image

        member = self.server.store.create_member({"display_name": "Fictional photo writer"})["member_id"]
        _, cookie, _ = self.exchange("POST", "/api/admin/login", {"username": "team", "password": "team-password"})
        for format in ("HEIF", "PNG"):
            with self.subTest(format=format):
                data = BytesIO()
                Image.new("RGB", (60, 40), "red").save(data, format=format)
                original = data.getvalue()
                code, _, payload = self.exchange("POST", "/api/assets", {"member_id": member, "filename": "fictional." + format.lower(),
                    "content_base64": base64.b64encode(original).decode()}, cookie)
                self.assertEqual(code, 201)
                asset = json.loads(payload)
                self.assertEqual(self.exchange("GET", asset["url"], cookie=cookie)[2], original)
                code, _, preview = self.exchange("GET", asset["preview_url"], cookie=cookie)
                self.assertEqual(code, 200)
                with Image.open(BytesIO(preview)) as image:
                    self.assertEqual(image.format, "JPEG")
                    self.assertEqual(image.size, (60, 40))
