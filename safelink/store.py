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
        _con.execute("""CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL NOT NULL, url_hash TEXT NOT NULL,
            reporter TEXT, channel TEXT, status TEXT NOT NULL, verdict TEXT, score INTEGER,
            display TEXT, final_display TEXT, brand TEXT, result TEXT, screenshot TEXT)""")
        _con.execute("CREATE INDEX IF NOT EXISTS checks_hash ON checks (url_hash, created)")
        try:  # when someone last checked this link (repeats reuse the row)
            _con.execute("ALTER TABLE checks ADD COLUMN last_seen REAL")
        except Exception:
            pass
        _con.execute("""CREATE TABLE IF NOT EXISTS visits (
            day TEXT NOT NULL, visitor TEXT NOT NULL, page TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (day, visitor, page))""")
        _con.execute("INSERT OR IGNORE INTO sqlite_sequence (name, seq) SELECT 'checks', 1000 "
                     "WHERE NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = 'checks')")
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


_COLS = ("id", "created", "url_hash", "reporter", "channel", "status", "verdict", "score", "display",
         "final_display", "brand", "result", "screenshot", "last_seen")


def _row(r) -> dict | None:
    if not r:
        return None
    d = dict(zip(_COLS, r))
    d["result"] = json.loads(d["result"]) if d.get("result") else {}
    return d


def new_check(url_hash: str, display: str, reporter: str, channel: str) -> int:
    with _lock:
        con = connect()
        cur = con.execute("INSERT INTO checks (created, url_hash, reporter, channel, status, display) "
                          "VALUES (?, ?, ?, ?, 'checking', ?) RETURNING id", (time.time(), url_hash, reporter, channel, display))
        new_id = cur.fetchone()[0]
        con.commit()
        _sync()
        return int(new_id)


def finish_check(check_id: int, *, verdict: str, score: int, final_display: str, brand: str | None,
                 result: dict, screenshot: str | None) -> None:
    with _lock:
        con = connect()
        con.execute("UPDATE checks SET status='done', verdict=?, score=?, final_display=?, brand=?, result=?, "
                    "screenshot=? WHERE id=?", (verdict, score, final_display, brand, json.dumps(result),
                                                screenshot, check_id))
        con.commit()
        _sync()


def clone_check(src: dict, reporter: str, channel: str) -> int:
    """A repeat of a recent check: a new row (new id and time) with the earlier verdict and screenshot."""
    res = dict(src.get("result") or {})
    orig = res.get("repeat_of") or src["id"]
    res["repeat_of"] = orig
    msg = f"Same link was checked recently (SL-{orig}), so this report reuses that result."
    res["note"] = msg if not res.get("note") or "reuses that result" in res["note"] else f"{res['note']} {msg}"
    with _lock:
        con = connect()
        new_id = con.execute(
            "INSERT INTO checks (created, url_hash, reporter, channel, status, verdict, score, display, final_display, "
            "brand, result, screenshot) VALUES (?, ?, ?, ?, 'done', ?, ?, ?, ?, ?, ?, ?) RETURNING id",
            (time.time(), src["url_hash"], reporter, channel, src.get("verdict"), src.get("score"), src.get("display"),
             src.get("final_display"), src.get("brand"), json.dumps(res), src.get("screenshot"))).fetchone()[0]
        con.commit()
        _sync()
    return int(new_id)


def get_check(check_id: int) -> dict | None:
    with _lock:
        r = connect().execute(f"SELECT {', '.join(_COLS)} FROM checks WHERE id = ?", (check_id,)).fetchone()
    return _row(r)


def recent_for_hash(url_hash: str, max_age_s: float) -> dict | None:
    with _lock:
        r = connect().execute(f"SELECT {', '.join(_COLS)} FROM checks WHERE url_hash = ? AND status = 'done' "
                              "AND created > ? ORDER BY id DESC LIMIT 1", (url_hash, time.time() - max_age_s)).fetchone()
    return _row(r)


def list_checks(limit: int = 20, verdicts: tuple[str, ...] | None = None, unique: bool = True) -> list[dict]:
    """Newest first by when the link was last checked (repeats move it up). unique: one row per site."""
    q = f"SELECT {', '.join(_COLS)} FROM checks WHERE status = 'done' AND COALESCE(channel, '') != 'smoke'"
    args: list = []
    if verdicts:
        q += f" AND verdict IN ({', '.join('?' * len(verdicts))})"
        args += list(verdicts)
    q += " ORDER BY COALESCE(last_seen, created) DESC, id DESC LIMIT ?"
    args.append(limit * 5 if unique else limit)
    with _lock:
        rows = [_row(r) for r in connect().execute(q, args).fetchall()]
    if unique:
        seen, out = set(), []
        for r in rows:
            site = (r.get("display") or "").split("/")[0].lower().removeprefix("www.")
            if site in seen:
                continue
            seen.add(site)
            out.append(r)
        rows = out[:limit]
    return rows


def count_recent(reporter: str, window_s: float) -> int:
    with _lock:
        r = connect().execute("SELECT COUNT(*) FROM checks WHERE reporter = ? AND created > ?",
                              (reporter, time.time() - window_s)).fetchone()
    return int(r[0]) if r else 0


def stats(days: int = 7) -> dict:
    since = time.time() - days * 86400
    with _lock:
        con = connect()
        by_v = con.execute("SELECT verdict, COUNT(*) FROM checks WHERE status='done' AND created > ? GROUP BY verdict",
                           (since,)).fetchall()
        by_b = con.execute("SELECT brand, COUNT(*) FROM checks WHERE status='done' AND created > ? AND brand IS NOT NULL "
                           "AND verdict IN ('SCAM','SUSPICIOUS') GROUP BY brand ORDER BY 2 DESC LIMIT 5", (since,)).fetchall()
    return {"days": days, "verdicts": {v or "?": n for v, n in by_v}, "top_brands": [{"brand": b, "n": n} for b, n in by_b]}



def record_visit(visitor: str, page: str) -> None:
    """One row per (day, hashed visitor, page); n counts repeat views. No IPs or user agents are stored."""
    day = time.strftime("%Y-%m-%d", time.gmtime())
    with _lock:
        con = connect()
        con.execute("INSERT INTO visits (day, visitor, page, n) VALUES (?, ?, ?, 1) "
                    "ON CONFLICT (day, visitor, page) DO UPDATE SET n = n + 1", (day, visitor, page[:40]))
        con.commit()
        _sync()


def count_repeat(verdict: str | None, check_id: int | None = None) -> None:
    """A link checked again within the cache window reuses the earlier answer, but it is still a check
    someone ran, so count it (and count it as a scam caught when the answer was a warning)."""
    keys = ["repeat_checks"] + (["repeat_scams"] if verdict in ("SCAM", "SUSPICIOUS") else [])
    with _lock:
        con = connect()
        for k in keys:
            con.execute("INSERT INTO kv (k, v, updated) VALUES (?, '1', ?) "
                        "ON CONFLICT (k) DO UPDATE SET v = CAST(CAST(v AS INTEGER) + 1 AS TEXT), updated = excluded.updated",
                        (k, time.time()))
        if check_id is not None:
            con.execute("UPDATE checks SET last_seen = ? WHERE id = ?", (time.time(), check_id))
        con.commit()
        _sync()


def counters() -> dict:
    day = time.strftime("%Y-%m-%d", time.gmtime())
    with _lock:
        con = connect()
        v = con.execute("SELECT COUNT(DISTINCT visitor), COALESCE(SUM(n), 0) FROM visits").fetchone()
        t = con.execute("SELECT COUNT(DISTINCT visitor) FROM visits WHERE day = ?", (day,)).fetchone()
        c = con.execute("SELECT COUNT(*), SUM(CASE WHEN verdict IN ('SCAM','SUSPICIOUS') THEN 1 ELSE 0 END) "
                        "FROM checks WHERE status = 'done' AND COALESCE(channel, '') != 'smoke'").fetchone()
        rep = dict(con.execute("SELECT k, v FROM kv WHERE k IN ('repeat_checks', 'repeat_scams')").fetchall())
    return {"visitors": int(v[0] or 0), "page_views": int(v[1] or 0), "visitors_today": int(t[0] or 0),
            "links_checked": int(c[0] or 0) + int(rep.get("repeat_checks") or 0),
            "scams_caught": int(c[1] or 0) + int(rep.get("repeat_scams") or 0)}


def powerup_counts() -> dict:
    """How many checks came through the Fetch.ai agent, and how many were opened in a Luxor VM."""
    with _lock:
        con = connect()
        r = con.execute("SELECT SUM(CASE WHEN channel = 'fetch' THEN 1 ELSE 0 END), "
                        "SUM(CASE WHEN result LIKE '%\"isolated_vm\": true%' THEN 1 ELSE 0 END) "
                        "FROM checks WHERE status = 'done' AND COALESCE(channel, '') != 'smoke'").fetchone()
        last = con.execute(f"SELECT {', '.join(_COLS)} FROM checks WHERE status = 'done' AND screenshot IS NOT NULL "
                           "AND verdict IN ('SCAM','SUSPICIOUS') AND result LIKE '%\"isolated_vm\": true%' "
                           "AND COALESCE(channel, '') != 'smoke' "
                           "ORDER BY (brand IS NOT NULL) DESC, id DESC LIMIT 1").fetchone()
    return {"agent_checks": int(r[0] or 0), "luxor_checks": int(r[1] or 0), "last_luxor": _row(last)}


_CHALLENGE = ("verify you are human", "just a moment", "attention required", "access denied", "captcha")


def showcase(limit: int = 8) -> list[dict]:
    """Recent Luxor checks whose screenshot shows a real page: not blank (tiny file), not a bot challenge,
    one per domain, scams and safe sites mixed."""
    with _lock:
        rows = connect().execute(
            f"SELECT {', '.join(_COLS)} FROM checks WHERE status = 'done' AND screenshot IS NOT NULL "
            "AND LENGTH(screenshot) > 40000 AND COALESCE(channel, '') != 'smoke' "
            "AND verdict IN ('SCAM','SUSPICIOUS','NO RED FLAGS') ORDER BY id DESC LIMIT 60").fetchall()
    out, seen = [], set()
    for r in rows:
        row = _row(r)
        title = ((row.get("result") or {}).get("title") or "").lower()
        dom = (row.get("display") or "").split("/")[0]
        if any(c in title for c in _CHALLENGE) or dom in seen:
            continue
        seen.add(dom)
        out.append(row)
    scams = [r for r in out if r["verdict"] != "NO RED FLAGS"]
    safe = [r for r in out if r["verdict"] == "NO RED FLAGS"]
    mixed = []
    while (scams or safe) and len(mixed) < limit:
        for pool in (scams, scams, safe):  # about two scams for every safe site
            if pool and len(mixed) < limit:
                mixed.append(pool.pop(0))
    return mixed


def page_views(page: str) -> int:
    with _lock:
        r = connect().execute("SELECT COALESCE(SUM(n), 0) FROM visits WHERE page = ?", (page,)).fetchone()
    return int(r[0] or 0)
