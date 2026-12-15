"""Tiny key/value store: Turso (libsql embedded replica) when configured, else local SQLite.

Day-1 scope: keeps the Luxor Chromium snapshot id and the last self-test result so they
survive Render restarts. The checks table arrives with the full pipeline.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path

LOGGER = logging.getLogger("safelink.store")
_lock = threading.RLock()
_con = None
backend = "none"


def _db_path() -> str:
    path = os.getenv("SAFELINK_DB", "data/safelink.db")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return path


def connect():
    global _con, backend
    with _lock:
        if _con is not None:
            return _con
        url = os.getenv("TURSO_DATABASE_URL", "").strip()
        if url:
            try:
                import libsql  # type: ignore

                _con = libsql.connect(_db_path().replace(".db", "-replica.db"), sync_url=url,
                                      auth_token=os.getenv("TURSO_AUTH_TOKEN", "").strip())
                _con.sync()
                backend = "turso"
            except Exception as exc:  # fall back rather than crash the service
                LOGGER.warning("Turso unavailable (%s), using local SQLite", type(exc).__name__)
                _con = None
        if _con is None:
            _con = sqlite3.connect(_db_path(), check_same_thread=False)
            backend = "sqlite"
        _con.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT NOT NULL, updated REAL NOT NULL)")
        _con.commit()
        _sync()
        return _con


def _sync() -> None:
    if backend == "turso":
        try:
            _con.sync()
        except Exception as exc:
            LOGGER.warning("Turso sync failed: %s", type(exc).__name__)


def get(key: str, default=None):
    with _lock:
        row = connect().execute("SELECT v FROM kv WHERE k = ?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(key: str, value) -> None:
    with _lock:
        con = connect()
        con.execute("INSERT OR REPLACE INTO kv (k, v, updated) VALUES (?, ?, ?)",
                    (key, json.dumps(value), time.time()))
        con.commit()
        _sync()
