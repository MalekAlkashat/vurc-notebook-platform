"""Small shared input and immutable-file operations."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid


class WorkflowError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def new_id(kind, *, test_only=True):
    return ("TEST-W-" if test_only else "NB-") + kind + "-" + uuid.uuid4().hex


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def write_immutable(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(value)
        stream.flush()
        import os
        os.fsync(stream.fileno())
    path.chmod(0o600)
    return sha_bytes(value)


def text(data, field, *, required=False, max_length=200_000):
    value = data.get(field)
    if not isinstance(value, str):
        raise WorkflowError(f"{field.replace('_', ' ').capitalize()} must be text.")
    if required and not value.strip():
        raise WorkflowError(f"Supply {field.replace('_', ' ')}.")
    if len(value) > max_length:
        raise WorkflowError(f"{field.replace('_', ' ').capitalize()} is too long.", 413)
    if any(ord(char) < 32 and char not in "\n\r\t" for char in value):
        raise WorkflowError(f"{field.replace('_', ' ').capitalize()} contains unsupported control characters.")
    if any(0xd800 <= ord(char) <= 0xdfff for char in value):
        raise WorkflowError(f"{field.replace('_', ' ').capitalize()} contains an invalid Unicode character.")
    return value
