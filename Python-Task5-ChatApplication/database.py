"""
SQLite storage for users, rooms and message history.

Passwords are never stored in plain text: each is hashed with
``hashlib.scrypt`` using a per-user random salt, and verified with a
constant-time comparison. Chat messages are stored per room so history can be
replayed when a user joins.

The module is thread-safe (a single connection guarded by a lock) so the
threaded server can share one instance. It is unit tested with a temporary / in
-memory database.

Author: Sathwik Guntakala
"""

import hashlib
import hmac
import os
import sqlite3
import threading
import time

# scrypt cost parameters (CPU/memory hardness).
_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_KEYLEN = 32


class AuthError(Exception):
    """Raised for registration/login problems (duplicate user, bad login)."""


def hash_password(password, salt=None):
    """Return a storable string: ``scrypt$<salt_hex>$<hash_hex>``."""
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt,
                            n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=_KEYLEN)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    """Check ``password`` against a stored ``scrypt$salt$hash`` string."""
    try:
        scheme, salt_hex, hash_hex = stored.split("$")
    except (ValueError, AttributeError):
        return False
    if scheme != "scrypt":
        return False
    candidate = hashlib.scrypt(password.encode("utf-8"),
                               salt=bytes.fromhex(salt_hex),
                               n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=_KEYLEN)
    return hmac.compare_digest(candidate.hex(), hash_hex)


class Database:

    def __init__(self, path="chat.db"):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username   TEXT PRIMARY KEY,
                    pw_hash    TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS rooms (
                    name       TEXT PRIMARY KEY,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    room     TEXT NOT NULL,
                    username TEXT NOT NULL,
                    text     TEXT NOT NULL,
                    ts       REAL NOT NULL
                );
                """
            )
        # A default room so new users always have somewhere to go.
        self.ensure_room("general")

    # -- users -------------------------------------------------------------- #

    def register_user(self, username, password):
        username = (username or "").strip()
        if not username or not password:
            raise AuthError("Username and password are required.")
        with self._lock, self._conn:
            exists = self._conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone()
            if exists:
                raise AuthError("That username is already taken.")
            self._conn.execute(
                "INSERT INTO users (username, pw_hash, created_at) VALUES (?, ?, ?)",
                (username, hash_password(password), time.time()),
            )

    def verify_user(self, username, password):
        with self._lock:
            row = self._conn.execute(
                "SELECT pw_hash FROM users WHERE username = ?", (username,)
            ).fetchone()
        return bool(row) and verify_password(password, row["pw_hash"])

    # -- rooms -------------------------------------------------------------- #

    def ensure_room(self, name):
        name = (name or "").strip()
        if not name:
            raise AuthError("Room name cannot be empty.")
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR IGNORE INTO rooms (name, created_at) VALUES (?, ?)",
                (name, time.time()),
            )
        return name

    def list_rooms(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT name FROM rooms ORDER BY name"
            ).fetchall()
        return [r["name"] for r in rows]

    # -- messages ----------------------------------------------------------- #

    def save_message(self, room, username, text, ts=None):
        ts = time.time() if ts is None else ts
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO messages (room, username, text, ts) VALUES (?, ?, ?, ?)",
                (room, username, text, ts),
            )
        return ts

    def get_history(self, room, limit=50):
        """Return up to ``limit`` most recent messages for ``room``, oldest first."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT username, text, ts FROM messages WHERE room = ? "
                "ORDER BY id DESC LIMIT ?",
                (room, limit),
            ).fetchall()
        return [{"username": r["username"], "text": r["text"], "ts": r["ts"]}
                for r in reversed(rows)]

    def close(self):
        with self._lock:
            self._conn.close()
