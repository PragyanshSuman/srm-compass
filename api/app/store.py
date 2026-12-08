"""Session storage.

A session maps an opaque token (given to the browser/app) to the student's
Academia cookies. Only a SHA-256 hash of the token is stored, and the cookies
are encrypted with Fernet. Passwords are never stored.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from .config import settings


@dataclass
class Session:
    id: str  # hash of the token
    net_id: str
    cookies: dict[str, str]
    created_at: float
    last_used: float
    device: str


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class SessionStore:
    def __init__(self, path, key: bytes, ttl_seconds: int):
        self._fernet = Fernet(key)
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                net_id TEXT NOT NULL,
                cookies BLOB NOT NULL,
                created_at REAL NOT NULL,
                last_used REAL NOT NULL,
                device TEXT NOT NULL DEFAULT ''
            )"""
        )
        self._db.execute("CREATE INDEX IF NOT EXISTS sessions_net_id ON sessions(net_id)")
        self._db.commit()

    def create(self, net_id: str, cookies: dict[str, str], device: str = "") -> str:
        token = secrets.token_urlsafe(32)
        now = time.time()
        blob = self._fernet.encrypt(json.dumps(cookies).encode())
        with self._lock:
            self._db.execute(
                "INSERT INTO sessions VALUES (?,?,?,?,?,?)",
                (_hash(token), net_id, blob, now, now, device[:200]),
            )
            self._db.commit()
        return token

    def get(self, token: str) -> Session | None:
        sid = _hash(token)
        with self._lock:
            row = self._db.execute(
                "SELECT id, net_id, cookies, created_at, last_used, device FROM sessions WHERE id=?",
                (sid,),
            ).fetchone()
        if not row:
            return None
        if time.time() - row[3] > self._ttl:
            self.delete_id(sid)
            return None
        try:
            cookies = json.loads(self._fernet.decrypt(row[2]))
        except InvalidToken:
            self.delete_id(sid)
            return None
        return Session(row[0], row[1], cookies, row[3], row[4], row[5])

    def touch(self, sid: str, cookies: dict[str, str] | None = None) -> None:
        with self._lock:
            if cookies is not None:
                blob = self._fernet.encrypt(json.dumps(cookies).encode())
                self._db.execute(
                    "UPDATE sessions SET last_used=?, cookies=? WHERE id=?", (time.time(), blob, sid)
                )
            else:
                self._db.execute("UPDATE sessions SET last_used=? WHERE id=?", (time.time(), sid))
            self._db.commit()

    def list_for(self, net_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._db.execute(
                "SELECT id, created_at, last_used, device FROM sessions WHERE net_id=? ORDER BY last_used DESC",
                (net_id,),
            ).fetchall()
        return [
            {"id": r[0][:16], "createdAt": r[1], "lastUsed": r[2], "device": r[3]} for r in rows
        ]

    def delete_id(self, sid: str) -> None:
        with self._lock:
            self._db.execute("DELETE FROM sessions WHERE id=?", (sid,))
            self._db.commit()
        cache.drop(sid)

    def delete_by_prefix(self, net_id: str, prefix: str) -> bool:
        with self._lock:
            rows = self._db.execute(
                "SELECT id FROM sessions WHERE net_id=? AND id LIKE ?", (net_id, prefix + "%")
            ).fetchall()
        if len(rows) != 1:
            return False
        self.delete_id(rows[0][0])
        return True


class Cache:
    """Per-session in-memory cache of fetched student data."""

    def __init__(self, ttl: int):
        self._ttl = ttl
        self._data: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            hit = self._data.get(key)
        if hit and time.time() - hit[0] < self._ttl:
            return hit[1]
        return None

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = (time.time(), value)

    def drop(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)


class PendingLogins:
    """Sign-ins that hit Academia's session limit, waiting for the student to
    choose "Terminate all sessions". Kept in memory only, for a few minutes."""

    def __init__(self, ttl: int = 300):
        self._ttl = ttl
        self._data: dict[str, tuple[float, str, dict[str, str]]] = {}
        self._lock = threading.Lock()

    def add(self, net_id: str, cookies: dict[str, str]) -> str:
        pid = secrets.token_urlsafe(24)
        now = time.time()
        with self._lock:
            self._data = {k: v for k, v in self._data.items() if now - v[0] < self._ttl}
            self._data[pid] = (now, net_id, cookies)
        return pid

    def pop(self, pid: str) -> tuple[str, dict[str, str]] | None:
        with self._lock:
            hit = self._data.pop(pid, None)
        if not hit or time.time() - hit[0] >= self._ttl:
            return None
        return hit[1], hit[2]


class RateLimiter:
    def __init__(self, per_minute: int):
        self._per_minute = per_minute
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        with self._lock:
            hits = [t for t in self._hits.get(key, []) if now - t < 60]
            if len(hits) >= self._per_minute:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True


cache = Cache(settings.cache_ttl_seconds)
sessions = SessionStore(
    settings.data_dir / "sessions.db", settings.secret_key, settings.session_ttl_days * 86400
)
login_limiter = RateLimiter(settings.login_rate_per_minute)
pending_logins = PendingLogins()
