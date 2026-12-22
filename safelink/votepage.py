"""Tiny event log for Phani's Merry Shipmas vote page (phani06041.github.io/vote).

The page sends: view, open (one per project), done (all three opened) and name (optional, typed by the visitor).
Visitors are a random id the page keeps in localStorage, never an IP. The stats page is behind a key that is
created on first use and read once from /api/vp/claim-key.
"""
from __future__ import annotations

import re
import secrets
import time
from html import escape

from . import store

PROJECTS = ("safelink", "citypulse", "santa")
KINDS = ("view", "open", "done", "name")


def _con():
    con = store.connect()
    con.execute("""CREATE TABLE IF NOT EXISTS vp_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, visitor TEXT NOT NULL, kind TEXT NOT NULL,
        project TEXT, src TEXT, name TEXT, show INTEGER NOT NULL DEFAULT 0)""")
    return con


def _clean(s, pat, n):
    s = re.sub(pat, "", str(s or "")).strip()
    return s[:n]


# The ?from= tags Phani hands out. Anything else people type into the link is counted as "other".
SOURCES = {"friends", "story", "whatsapp", "app", "reddit", "insta", "group", "direct"}


def record(ev: dict) -> bool:
    kind = ev.get("kind")
    visitor = _clean(ev.get("v"), r"[^A-Za-z0-9]", 32)
    if kind not in KINDS or len(visitor) < 8:
        return False
    project = ev.get("project") if ev.get("project") in PROJECTS else None
    src = _clean(str(ev.get("src") or "").lower(), r"[^a-z0-9-]", 20) or "direct"
    if src not in SOURCES:
        src = "other"
    name = _clean(ev.get("name"), r"[^\w .'-]", 24) if kind == "name" else None
    if kind == "name" and not name:
        return False
    with store._lock:
        con = _con()
        con.execute("INSERT INTO vp_events (ts, visitor, kind, project, src, name, show) VALUES (?,?,?,?,?,?,?)",
                    (time.time(), visitor, kind, project, src, name, 1 if ev.get("show") else 0))
        con.commit()
        store._sync()
    return True


def public() -> dict:
    with store._lock:
        con = _con()
        voted = con.execute("SELECT COUNT(DISTINCT visitor) FROM vp_events WHERE kind='done'").fetchone()[0]
        rows = con.execute("SELECT name, MAX(ts) t FROM vp_events WHERE kind='name' AND show=1 "
                           "GROUP BY visitor ORDER BY t DESC LIMIT 40").fetchall()
    return {"voted": voted, "wall": [r[0].split()[0] for r in rows if r[0]]}


def key(create: bool = False) -> str | None:
    k = store.get("vote_stats_key")
    if not k and create:
        k = secrets.token_urlsafe(9)
        store.put("vote_stats_key", k)
    return k


def claim_key() -> str | None:
    """Hands out the stats key exactly once (to Phani, right after deploy)."""
    if store.get("vote_stats_key_claimed"):
        return None
    k = key(create=True)
    store.put("vote_stats_key_claimed", True)
    return k


def _ist(ts: float) -> str:
    return time.strftime("%d %b, %I:%M %p", time.gmtime(ts + 5.5 * 3600))


def stats_html() -> str:
    with store._lock:
        con = _con()
        q = lambda sql, *a: con.execute(sql, a).fetchall()
        day0 = time.time() - ((time.time() + 5.5 * 3600) % 86400)
        visitors = q("SELECT COUNT(DISTINCT visitor) FROM vp_events WHERE kind='view'")[0][0]
        today = q("SELECT COUNT(DISTINCT visitor) FROM vp_events WHERE kind='view' AND ts>=?", day0)[0][0]
        done = q("SELECT COUNT(DISTINCT visitor) FROM vp_events WHERE kind='done'")[0][0]
        opens = dict(q("SELECT project, COUNT(DISTINCT visitor) FROM vp_events WHERE kind='open' GROUP BY project"))
        tags = ",".join("'%s'" % t for t in sorted(SOURCES))
        by_src = q(f"""SELECT CASE WHEN src IN ({tags}) THEN src ELSE 'other' END AS s,
                      COUNT(DISTINCT CASE WHEN kind='view' THEN visitor END),
                      COUNT(DISTINCT CASE WHEN kind='done' THEN visitor END) FROM vp_events GROUP BY s ORDER BY 2 DESC""")
        names = q("SELECT name, src, show, MAX(ts) FROM vp_events WHERE kind='name' GROUP BY visitor ORDER BY 4 DESC")
    labels = {"safelink": "🛡️ SafeLink", "citypulse": "🏙️ CityPulse", "santa": "🎅 Santa Line"}
    card = lambda n, l: f'<div class="c"><b>{n}</b><span>{l}</span></div>'
    rows_src = "".join(f"<tr><td>{escape(s)}</td><td>{v}</td><td>{d}</td></tr>" for s, v, d in by_src) or '<tr><td colspan="3">No visits yet</td></tr>'
    rows_n = "".join(f"<tr><td>{escape(n)}</td><td>{escape(s)}</td><td>{'yes' if sh else 'no'}</td><td>{_ist(t)}</td></tr>"
                     for n, s, sh, t in names) or '<tr><td colspan="4">No names yet</td></tr>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Vote page stats</title><meta http-equiv="refresh" content="60">
<style>body{{font-family:system-ui,sans-serif;background:#0F3D2E;color:#FFF4E0;margin:0;padding:24px 16px}}main{{max-width:720px;margin:auto}}
h1{{margin:0 0 4px}}p{{color:#DCD0B6}}.g{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin:16px 0}}
.c{{background:#FFF8EA;color:#2B1B12;border-radius:14px;padding:14px}}.c b{{font-size:1.8rem;display:block}}.c span{{font-size:.85rem;color:#7A6447}}
table{{width:100%;border-collapse:collapse;background:rgba(255,255,255,.06);border-radius:12px;overflow:hidden;margin:8px 0 22px}}
td,th{{padding:9px 10px;text-align:left;border-bottom:1px solid rgba(255,255,255,.08)}}th{{color:#D9B26F;font-size:.85rem}}</style></head><body><main>
<h1>Vote page stats</h1><p>phani06041.github.io/vote · refreshes every minute · an "open" means they opened the voting page, not that the email code was finished.</p>
<div class="g">{card(visitors, "visitors")}{card(today, "visitors today")}{card(done, "opened all 3")}
{"".join(card(opens.get(k, 0), labels[k] + " opened") for k in PROJECTS)}</div>
<h2>By group</h2><table><tr><th>Link (?from=)</th><th>Visitors</th><th>Opened all 3</th></tr>{rows_src}</table>
<h2>Names ({len(names)})</h2><table><tr><th>Name</th><th>Group</th><th>On wall</th><th>When (IST)</th></tr>{rows_n}</table>
</main></body></html>"""
