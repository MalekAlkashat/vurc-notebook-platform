"""Restart-safe, revocable sessions and one-use device invitations; only token hashes are stored."""

from contextlib import closing
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time

DEVICE_SECONDS = 180 * 24 * 60 * 60
SESSION_SECONDS = 7 * 24 * 60 * 60


class Sessions:
    def __init__(self, root, credentials):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.root.chmod(0o700)
        self.credentials = credentials
        key = self.root / "binding.key"
        try:
            with key.open("xb") as stream:
                stream.write(secrets.token_bytes(32))
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            pass
        key.chmod(0o600)
        self.key = key.read_bytes()
        if len(self.key) != 32:
            raise ValueError("Session binding key is invalid. Check private authentication storage.")
        self.database = self.root / "sessions.sqlite3"
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, role TEXT NOT NULL, expires REAL NOT NULL, binding TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS invites (digest TEXT PRIMARY KEY, expires REAL NOT NULL)")
            for role in ("admin", "student"):
                db.execute("DELETE FROM sessions WHERE role=? AND binding<>?", (role, self.binding(role) or ""))
        self.database.chmod(0o600)

    def connect(self):
        return sqlite3.connect(self.database, timeout=10)

    def binding(self, role):
        credential = self.credentials.get(role)
        if not credential or not all(credential):
            return None
        return hmac.new(self.key, json.dumps(credential).encode(), hashlib.sha256).hexdigest()

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def create(self, role):
        binding = self.binding(role)
        if not binding:
            raise ValueError("This account is not configured.")
        token = secrets.token_urlsafe(32)
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM sessions WHERE expires <= ?", (time.time(),))
            db.execute("INSERT INTO sessions VALUES (?,?,?,?)", (self.digest(token), role, time.time() + SESSION_SECONDS, binding))
        return token

    def role(self, token):
        if not isinstance(token, str) or len(token) > 128:
            return None
        with closing(self.connect()) as db:
            row = db.execute("SELECT role,expires,binding FROM sessions WHERE digest=?", (self.digest(token),)).fetchone()
        if row and row[1] > time.time() and self.binding(row[0]) and hmac.compare_digest(row[2], self.binding(row[0])):
            return row[0]
        return None

    def invite(self):
        token = secrets.token_urlsafe(32)
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM invites WHERE expires<=?", (time.time(),))
            db.execute("INSERT INTO invites VALUES (?,?)", (self.digest(token), time.time() + 900))
        return token

    def enroll(self, invitation):
        token = secrets.token_urlsafe(32)
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
            cursor = db.execute("DELETE FROM invites WHERE digest=? AND expires>?",
                                (self.digest(invitation), time.time()))
            if not cursor.rowcount:
                return None
            db.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                       (self.digest(token), "student", time.time() + DEVICE_SECONDS, self.binding("student")))
        return token

    def revoke_devices(self):
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM sessions WHERE role='student'")
            db.execute("DELETE FROM invites")

    def revoke(self, token):
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM sessions WHERE digest=?", (self.digest(token),))
