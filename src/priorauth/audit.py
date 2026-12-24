"""Tamper-evident audit log.

Each entry is chained to the previous one by hash, so editing or deleting a past entry is
detectable. Entries record pointers (rule IDs, note IDs, hashes, model names), never
payloads: the audit log must be safe to read without exposing chart content.
"""

import hashlib
import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from priorauth import privacy

_GENESIS = "0" * 64
_MAX_STRING_LEN = 200
_POINTER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+\-]*")
_APPEND_LOCK = Lock()


class AuditPayloadError(ValueError):
    """Raised when an audit field looks like content rather than a pointer."""


def _entry_hash(prev_hash: str, body: dict[str, Any]) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev_hash + canonical).encode()).hexdigest()


def _check_pointer(text: str) -> None:
    if len(text) > _MAX_STRING_LEN or not _POINTER.fullmatch(text) or privacy.scan(text):
        raise AuditPayloadError("audit metadata must be a short pointer without identifiers")


def _check_pointer_only(event: str, fields: dict[str, Any]) -> None:
    _check_pointer(event)
    for key, value in fields.items():
        _check_pointer(key)
        if isinstance(value, str):
            _check_pointer(value)
        elif isinstance(value, list) and all(isinstance(item, str) for item in value):
            for item in value:
                _check_pointer(item)
        elif value is None or isinstance(value, (bool, int)):
            continue
        elif not isinstance(value, float) or not math.isfinite(value):
            raise AuditPayloadError("audit fields must be pointers, counts or flat pointer lists")


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path

    def _last_hash(self) -> str:
        if not self.path.exists():
            return _GENESIS
        last = _GENESIS
        with self.path.open() as fh:
            for line in fh:
                if line.strip():
                    last = json.loads(line)["hash"]
        return last

    def append(self, event: str, **fields: Any) -> dict[str, Any]:
        _check_pointer_only(event, fields)
        # Streamlit sessions share the process and may append from different threads.
        with _APPEND_LOCK:
            prev_hash = self._last_hash()
            body = {"ts": datetime.now(UTC).isoformat(), "event": event, "fields": fields}
            entry = {**body, "prev_hash": prev_hash, "hash": _entry_hash(prev_hash, body)}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a") as fh:
                fh.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def verify(self) -> bool:
        """True if every entry's hash and chain link are intact."""
        if not self.path.exists():
            return True
        prev_hash = _GENESIS
        with self.path.open() as fh:
            for line in fh:
                if not line.strip():
                    continue
                entry = json.loads(line)
                body = {k: entry[k] for k in ("ts", "event", "fields")}
                if entry["prev_hash"] != prev_hash or entry["hash"] != _entry_hash(prev_hash, body):
                    return False
                prev_hash = entry["hash"]
        return True
