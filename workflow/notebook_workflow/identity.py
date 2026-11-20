"""Persistent installation identity; changing code never changes record ownership."""

import json
from pathlib import Path
import re
import sqlite3

from .common import json_bytes, utc_now, write_immutable


def initialize(data_dir, mode, team_id=None, team_name=None):
    root = Path(data_dir).resolve()
    if mode not in {"team", "test"}:
        raise ValueError("Mode must be team or test.")
    if mode == "team" and (not team_name or not team_name.strip() or not team_id
                           or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", team_id)
                           or team_id.startswith("TEST-")):
        raise ValueError("Team mode requires a team name and a permanent, non-TEST team ID.")
    desired = {"version": 1, "mode": mode, "team": {"team_id": team_id, "name": team_name}
               if mode == "team" else {"team_id": "TEST-W-TEAM", "name": "TEST ONLY Local notebook workbench"}}
    path = root / "installation.json"
    if path.exists():
        identity = json.loads(path.read_text(encoding="utf-8"))
        if any(identity.get(k) != desired[k] for k in desired):
            raise ValueError("Installation identity differs. Use its original configuration and data directory.")
        return identity
    database = root / "workflow.sqlite3"
    if database.exists():
        db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
        try:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table in ("records", "assets", "captures", "jobs", "syntheses"):
                if table in tables:
                    count = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    if mode == "team" and count:
                        raise ValueError("Existing records have no team identity. Refusing to relabel or replace them.")
                    if mode == "test" and any(json.loads(row[0]).get("test_only") is False for row in db.execute(f"SELECT payload FROM {table}")):
                        raise ValueError("Real records have lost their installation identity. Restore it before opening this notebook.")
        finally:
            db.close()
    root.mkdir(parents=True, exist_ok=True)
    if not database.exists():
        sqlite3.connect(database).close()
    identity = {**desired, "created_at": utc_now()}
    write_immutable(path, json_bytes(identity))
    return identity


def load(data_dir, *, mode=None, team_id=None, team_name=None):
    path = Path(data_dir) / "installation.json"
    if path.is_file():
        identity = json.loads(path.read_text(encoding="utf-8"))
        if identity.get("version") != 1 or identity.get("mode") not in {"test", "team"}:
            raise ValueError("Unknown installation identity. Refusing to open the notebook.")
        if mode and mode != identity["mode"]:
            raise ValueError("Configured mode differs from the saved installation identity.")
        for key, value in (("team_id", team_id), ("name", team_name)):
            if value is not None and identity["team"].get(key) != value:
                raise ValueError("Configured team differs from the saved installation identity.")
        if identity["mode"] == "team" and not (Path(data_dir) / "workflow.sqlite3").is_file():
            raise ValueError("Team database is missing. Restore the notebook; do not initialize an empty replacement.")
        return identity
    if mode == "team":
        raise ValueError("Team installation is not initialized. Run with --initialize explicitly.")
    return initialize(data_dir, "test")
