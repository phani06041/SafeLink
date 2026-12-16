"""SafeLink website + JSON API (day-1 skeleton: health, Luxor self-test, landing page)."""

from __future__ import annotations

import base64
import os
import threading
import time

import asyncio
import re
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response

from pydantic import BaseModel

from safelink import check, rules, sandbox, store

app = FastAPI(title="SafeLink")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
_STARTED = time.time()
SELFTEST_COOLDOWN_S = 120
_last_selftest_trigger = 0.0


from fastapi.staticfiles import StaticFiles  # noqa: E402

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")),
          name="static")
# Family Scam Radar: the companion dashboard built with Shelled (source in dashboard/, built into static/radar).
app.mount("/radar", StaticFiles(directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "radar"),
                                html=True), name="radar")


@app.get("/api/health")
def health():
    return {"ok": True, "service": "safelink", "uptime_s": int(time.time() - _STARTED),
            "luxor_configured": sandbox.configured(), "db": store.backend,
            "agent_address": store.get("agent_address")}


@app.get("/api/luxor/selftest")
def selftest_status():
    """Last real Luxor VM run: timings, redirect chain, page title. No secrets."""
    return {"running": sandbox.busy(), "snapshot_ready": bool(sandbox.snapshot_id()),
            "last": store.get(sandbox.SELFTEST_KEY)}


@app.post("/api/luxor/selftest")
def selftest_start():
    """Start one self-test in the background (open https://example.com in a fresh Luxor VM)."""
    global _last_selftest_trigger
    if not sandbox.configured():
        return JSONResponse({"error": "LUXOR_API_KEY is not set on the server"}, status_code=503)
    if sandbox.busy():
        return {"status": "busy", "running": sandbox.busy()}
    if time.time() - _last_selftest_trigger < SELFTEST_COOLDOWN_S:
        return JSONResponse({"status": "cooldown", "retry_in_s": int(SELFTEST_COOLDOWN_S - (time.time() - _last_selftest_trigger))},
                            status_code=429)
    _last_selftest_trigger = time.time()
    threading.Thread(target=sandbox.selftest, daemon=True).start()
    return {"status": "started", "poll": "/api/luxor/selftest"}


_last_inspect_trigger = 0.0


@app.post("/api/luxor/inspect")
def inspect_start(image: str = "luxor/anchor:stable"):
    """Diagnostics for picking the browser image (one at a time, 60 s cooldown)."""
    global _last_inspect_trigger
    if not sandbox.configured():
        return JSONResponse({"error": "LUXOR_API_KEY is not set on the server"}, status_code=503)
    if sandbox.busy() or time.time() - _last_inspect_trigger < 60:
        return JSONResponse({"status": "busy", "running": sandbox.busy()}, status_code=429)
    if image not in ("luxor/anchor:stable", "default"):
        return JSONResponse({"error": "unknown image"}, status_code=400)
    _last_inspect_trigger = time.time()
    threading.Thread(target=sandbox.inspect_image, args=(None if image == "default" else image,), daemon=True).start()
    return {"status": "started", "poll": "/api/luxor/inspect"}


@app.get("/api/luxor/inspect")
def inspect_status():
    return {"running": sandbox.busy(), "last": store.get(sandbox.INSPECT_KEY)}


@app.get("/api/luxor/selftest.jpg")
def selftest_screenshot():
    b64 = store.get("luxor_last_screenshot")
    if not b64:
        return JSONResponse({"error": "no screenshot yet"}, status_code=404)
    return Response(base64.b64decode(b64), media_type="image/jpeg")



WEB_RATE_PER_HOUR = 30
_tasks: set = set()


class CheckIn(BaseModel):
    url: str
    group: str | None = None


def _ip_reporter(request: Request) -> str:
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    return check.reporter_id("web", ip or "unknown")


@app.post("/api/check")
async def api_check(body: CheckIn, request: Request):
    """Start a check. Returns at once with an id; poll GET /api/checks/{id} until status is 'done'."""
    reporter = _ip_reporter(request)
    if store.count_recent(reporter, 3600) >= WEB_RATE_PER_HOUR:
        return JSONResponse({"error": "Too many checks from here this hour. Try again later."}, status_code=429)
    text = (body.url or "").strip()[:2000]
    from safelink.urls import RefusedURL, extract_urls, normalise

    if re.match(r"(?i)^[a-z][a-z0-9+.-]*:", text) and not re.match(r"(?i)^(https?|hxxps?)://", text) \
            and not re.match(r"(?i)^[a-z0-9-]+(\.[a-z0-9-]+)+(:\d+)?(/|$)", text):
        return JSONResponse({"error": "I only open http(s) links."}, status_code=400)
    urls = extract_urls(text)
    if not urls:
        r = check.text_only(text) if len(text) >= 12 else None
        if not r:
            return JSONResponse({"error": "Paste a link, like bit.ly/abc or https://example.com"}, status_code=400)
        return {"status": "done", "kind": "text", **r}
    try:
        normalise(urls[0])
    except RefusedURL as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    holder: dict = {}

    async def run():
        holder["result"] = await check.check_message(text, reporter=reporter, channel="web", created=holder)

    task = asyncio.create_task(run())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    # Wait briefly: cached/static answers come back at once; otherwise hand back the id to poll.
    for _ in range(20):
        await asyncio.sleep(0.1)
        if task.done():
            break
    if task.done() and holder.get("result"):
        res = holder["result"]
        if res.get("kind") == "refused":
            return JSONResponse({"error": res["message"]}, status_code=400)
        return res
    for _ in range(50):  # the row exists once DNS + cache lookup finish (well under a second)
        if holder.get("id"):
            break
        await asyncio.sleep(0.1)
    return {"status": "checking", "id": holder.get("id")}


@app.get("/api/checks/{check_id}")
def api_check_get(check_id: int):
    row = store.get_check(check_id)
    if not row:
        return JSONResponse({"error": "not found"}, status_code=404)
    return check.public_view(row)


@app.get("/api/checks")
def api_checks(limit: int = 20, verdict: str | None = None):
    vs = tuple(v.strip().upper() for v in verdict.split(",")) if verdict else None
    return {"checks": [check.public_view(r) for r in store.list_checks(min(max(limit, 1), 50), verdicts=vs)]}


@app.get("/api/stats")
def api_stats(days: int = 7):
    return {**store.stats(min(max(days, 1), 30)), "counters": store.counters()}


@app.get("/api/counters")
def api_counters():
    return store.counters()


_BOTS = re.compile(r"(?i)bot|crawl|spider|uptime|monitor|preview|curl|python|httpx|go-http|render|headless|whatsapp|facebookexternalhit")


def _count_visit(request: Request, page: str) -> None:
    """Count a page view in the background, keyed by a salted hash of IP + browser. Bots and link previews are skipped."""
    ua = request.headers.get("user-agent", "")
    if not ua or _BOTS.search(ua):
        return
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    visitor = check.reporter_id("visit", f"{ip}|{ua[:120]}")

    def run():
        try:
            store.record_visit(visitor, page)
        except Exception:
            pass

    threading.Thread(target=run, daemon=True).start()


@app.get("/c/{check_id}/shot.jpg")
def check_shot(check_id: int):
    row = store.get_check(check_id)
    if not row or not row.get("screenshot"):
        return JSONResponse({"error": "no screenshot"}, status_code=404)
    return Response(base64.b64decode(row["screenshot"]), media_type="image/jpeg",
                    headers={"Cache-Control": "public, max-age=86400"})


def _esc(s) -> str:
    import html

    return html.escape(str(s or ""))




VERDICT_STYLE = {"SCAM": ("scam", "🚨", "Don't open it"), "SUSPICIOUS": ("sus", "⚠️", "Be careful"),
                 "NO RED FLAGS": ("ok", "✅", "Looks clean"), "COULDN'T OPEN": ("unk", "❔", "Couldn't open it")}


def _ago(ts) -> str:
    if not ts:
        return ""
    d = max(0, int(time.time() - float(ts)))
    return "just now" if d < 60 else f"{d // 60} min ago" if d < 3600 else f"{d // 3600} h ago" if d < 86400 else f"{d // 86400} days ago"


@app.get("/c/{check_id}", response_class=HTMLResponse)
def check_page(check_id: int, request: Request):
    r = check.public_view(store.get_check(check_id))
    if not r:
        return HTMLResponse(_shell("Not found", '<section class="card"><h2>No such check.</h2>'
                                   '<p><a class="btn" href="/">Check a link</a></p></section>'), status_code=404)
    if r["status"] != "done":
        return HTMLResponse(_shell("Checking…", '<section class="card center"><div class="spinner"></div>'
                                   '<h2>Still checking…</h2><p class="muted">This page refreshes itself.</p></section>'
                                   '<script>setTimeout(()=>location.reload(),2500)</script>'))
    _count_visit(request, f"c/{check_id}")
    views = store.page_views(f"c/{check_id}") + 1
    v = r["verdict"] or "COULDN'T OPEN"
    cls, icon, tag = VERDICT_STYLE.get(v, ("unk", "❔", ""))
    score = max(0, min(100, int(r.get("score") or 0)))
    reasons = "".join(f'<li><span class="dot"></span>{_esc(x)}</li>' for x in r["reasons"]) \
        or '<li><span class="dot ok"></span>No red flags found.</li>'
    hops = r["chain"] or []
    chain = "".join(f'<span class="hop">{_esc(c["domain"])}</span>' for c in hops)
    how = ("opened in an isolated Luxor cloud browser" if r["isolated_vm"]
           else "page read safely from our server" if r["opened"] else "address checks only")
    shot = (f'<figure class="phone"><img src="/c/{r["id"]}/shot.jpg" alt="screenshot of the page"></figure>'
            if r["screenshot_url"] else "")
    share = quote(f"{icon} SafeLink says {v}: {r['domain']}\nDon't open it before checking: {r['report_url']}")
    body = f"""
<section class="hero-v {cls}">
  <div class="gauge" style="--p:{score}"><div><b>{score}</b><small>risk</small></div></div>
  <div class="hv-text">
    <div class="pill {cls}">{icon} {_esc(v)}</div>
    <h1 class="domain">{_esc(r['domain'])}</h1>
    {('<p class="lands">lands on <b>' + _esc(r['final_domain']) + '</b></p>') if r['final_domain'] else ''}
    <p class="tag">{_esc(tag)}</p>
  </div>
</section>
<section class="stats3">
  <div><b class="num" data-n="{views}">{views}</b><span>{"person" if views == 1 else "people"} viewed this report</span></div>
  <div><b>{_esc(r['seconds'])} s</b><span>to check</span></div>
  <div><b>{_esc(r['ref'])}</b><span>{_ago(r.get('checked_at'))}</span></div>
</section>
<div class="grid2">
  <section class="card">
    <h2>Why</h2><ul class="reasons">{reasons}</ul>
    {('<p class="real">✔ Real site: <b>' + _esc(r['real_site']) + '</b></p>') if r['real_site'] else ''}
    {('<h3>Where the link goes</h3><div class="chain">' + chain + '</div>') if len(hops) > 1 else ''}
    {('<p class="muted">' + _esc(r['note']) + '</p>') if r['note'] else ''}
  </section>
  {shot}
</div>
<section class="card help {cls}">
  <h2>Already tapped it or typed something?</h2>
  <ol><li>Call your bank on the number printed on your card and block it.</li>
  <li>Call <a href="tel:1930"><b>1930</b></a> (Cyber Crime helpline) or report at <a href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</li>
  <li>Report the SMS on <a href="https://sancharsaathi.gov.in">Sanchar Saathi (Chakshu)</a>.</li></ol>
</section>
<div class="actions">
  <a class="btn wa" href="https://wa.me/?text={share}">Warn my family on WhatsApp</a>
  <a class="btn ghost" href="/">Check another link</a>
</div>
<p class="muted small">{_esc(how)} · SafeLink never shows the full link, only the domain.</p>"""
    return HTMLResponse(_shell(f"{v} · {r['domain']}", body, og_image=r["screenshot_url"]))


CSS = r"""
:root{--bg:#070b18;--bg2:#0e1530;--card:rgba(255,255,255,.06);--line:rgba(255,255,255,.12);--ink:#eef2ff;--mute:#9aa6c4;
--scam:#ff4d5e;--sus:#ffb020;--ok:#2fd27a;--unk:#8b95ad;--acc:#7c5cff;--acc2:#22d3ee}
*{box-sizing:border-box}html{background:var(--bg)}
body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);line-height:1.5;min-height:100vh;
background:radial-gradient(900px 500px at 10% -10%,rgba(124,92,255,.35),transparent 60%),
radial-gradient(800px 500px at 100% 0%,rgba(34,211,238,.22),transparent 60%),var(--bg)}
.wrap{max-width:960px;margin:0 auto;padding:18px 18px 60px}
a{color:var(--acc2)}nav{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:1.15rem;color:var(--ink);text-decoration:none}
.logo img{width:34px;height:34px;border-radius:9px}.navlinks a{color:var(--mute);text-decoration:none;margin-left:16px;font-size:.92rem}
h1,h2,h3{line-height:1.15;margin:.2em 0 .4em}h2{font-size:1.25rem}h3{font-size:1rem;color:var(--mute);margin-top:1.2em}
.muted{color:var(--mute)}.small{font-size:.85rem}.center{text-align:center}
.card{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:22px;backdrop-filter:blur(10px);margin:16px 0}
.btn{display:inline-flex;align-items:center;gap:8px;padding:13px 20px;border-radius:14px;font-weight:700;text-decoration:none;
color:#fff!important;background:linear-gradient(135deg,var(--acc),#5b8cff);border:0;cursor:pointer;font-size:1rem}
.btn.wa{background:linear-gradient(135deg,#1faa59,#25d366)}.btn.ghost{background:transparent;border:1px solid var(--line)}
.actions{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
/* home */
.hero{text-align:center;padding:34px 0 10px}
.badge{display:inline-block;padding:6px 12px;border-radius:999px;border:1px solid var(--line);color:var(--mute);font-size:.85rem;background:rgba(255,255,255,.04)}
.hero h1{font-size:clamp(2.1rem,6vw,3.6rem);letter-spacing:-.02em;margin:.35em 0 .25em}
.grad{background:linear-gradient(90deg,#fff,var(--acc2) 40%,var(--acc));-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p.lead{color:var(--mute);font-size:1.1rem;max-width:620px;margin:0 auto}
.box{display:flex;gap:10px;max-width:720px;margin:26px auto 10px;padding:8px;border-radius:20px;background:rgba(255,255,255,.07);
border:1px solid var(--line);box-shadow:0 20px 60px rgba(124,92,255,.25)}
.box textarea{flex:1;resize:none;height:56px;background:transparent;border:0;color:var(--ink);font:inherit;font-size:1.05rem;padding:14px;outline:none}
.box button{padding:0 26px;border-radius:14px;border:0;font-weight:800;font-size:1.05rem;color:#fff;cursor:pointer;
background:linear-gradient(135deg,var(--scam),#ff7a45)}
.samples{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;color:var(--mute);font-size:.9rem;align-items:center}
.samples button{background:rgba(255,255,255,.06);border:1px solid var(--line);color:var(--ink);border-radius:999px;padding:6px 12px;cursor:pointer;font:inherit}
.counters{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:30px 0}
.counters div,.stats3 div{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px 14px;text-align:center}
.counters b,.stats3 b{display:block;font-size:clamp(1.6rem,4.5vw,2.4rem);font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.counters span,.stats3 span{color:var(--mute);font-size:.85rem}
.counters .c-scam b{color:var(--scam)}.counters .c-ok b{color:var(--acc2)}
.live{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ok);margin-right:6px;box-shadow:0 0 0 0 rgba(47,210,122,.7);animation:pulse 1.6s infinite}
@keyframes pulse{70%{box-shadow:0 0 0 10px rgba(47,210,122,0)}100%{box-shadow:0 0 0 0 rgba(47,210,122,0)}}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.steps div{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px}
.steps i{font-style:normal;font-size:1.6rem}.steps b{display:block;margin:6px 0 2px}
.feed .row{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid var(--line)}
.feed .row:last-child{border:0}.feed .row a{margin-left:auto;font-size:.9rem}
.mini{font-size:.72rem;font-weight:800;padding:3px 8px;border-radius:999px;white-space:nowrap}
.mini.scam{background:rgba(255,77,94,.18);color:var(--scam)}.mini.sus{background:rgba(255,176,32,.18);color:var(--sus)}
.mini.ok{background:rgba(47,210,122,.18);color:var(--ok)}.mini.unk{background:rgba(139,149,173,.2);color:var(--unk)}
#out:empty{display:none}
.result{border-radius:20px;padding:20px;margin:18px auto;max-width:720px;border:1px solid var(--line);background:var(--card);animation:pop .35s ease}
@keyframes pop{from{transform:translateY(8px);opacity:0}}
.result.scam{border-color:var(--scam);box-shadow:0 0 40px rgba(255,77,94,.25)}.result.sus{border-color:var(--sus);box-shadow:0 0 40px rgba(255,176,32,.2)}
.result.ok{border-color:var(--ok);box-shadow:0 0 40px rgba(47,210,122,.18)}
.scanning{display:flex;align-items:center;gap:14px;justify-content:center;color:var(--mute)}
.spinner{width:28px;height:28px;border-radius:50%;border:3px solid var(--line);border-top-color:var(--acc2);animation:spin 1s linear infinite;margin:0 auto}
.scanning .spinner{margin:0}@keyframes spin{to{transform:rotate(360deg)}}
/* report */
.hero-v{display:flex;gap:26px;align-items:center;padding:26px;border-radius:24px;border:1px solid var(--line);margin-top:6px;
background:linear-gradient(135deg,rgba(255,255,255,.08),rgba(255,255,255,.02))}
.hero-v.scam{background:linear-gradient(135deg,rgba(255,77,94,.28),rgba(255,77,94,.05));border-color:rgba(255,77,94,.5)}
.hero-v.sus{background:linear-gradient(135deg,rgba(255,176,32,.25),rgba(255,176,32,.04));border-color:rgba(255,176,32,.5)}
.hero-v.ok{background:linear-gradient(135deg,rgba(47,210,122,.22),rgba(47,210,122,.04));border-color:rgba(47,210,122,.45)}
.gauge{--c:var(--unk);flex:none;width:140px;height:140px;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(var(--c) calc(var(--p)*1%),rgba(255,255,255,.1) 0)}
.scam .gauge{--c:var(--scam)}.sus .gauge{--c:var(--sus)}.ok .gauge{--c:var(--ok)}
.gauge>div{width:108px;height:108px;border-radius:50%;background:var(--bg2);display:grid;place-items:center;align-content:center}
.gauge b{font-size:2.3rem;line-height:1}.gauge small{color:var(--mute);text-transform:uppercase;letter-spacing:.1em;font-size:.7rem}
.pill{display:inline-block;font-weight:900;letter-spacing:.04em;padding:7px 14px;border-radius:999px;color:#fff;background:var(--unk)}
.pill.scam{background:var(--scam)}.pill.sus{background:var(--sus);color:#201400}.pill.ok{background:var(--ok);color:#03210f}
.domain{font-size:clamp(1.5rem,4.5vw,2.3rem);word-break:break-all;margin:.35em 0 .1em}.lands{color:var(--mute);margin:0}
.tag{font-size:1.1rem;font-weight:700;margin:.4em 0 0}
.stats3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}.stats3 b{font-size:clamp(1.05rem,4vw,1.5rem);white-space:nowrap}
.grid2{display:grid;grid-template-columns:1fr auto;gap:16px;align-items:start}.grid2 .card{margin:0}
.reasons{list-style:none;padding:0;margin:0}.reasons li{display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-bottom:1px dashed var(--line)}
.reasons li:last-child{border:0}.dot{flex:none;width:10px;height:10px;border-radius:50%;background:var(--scam);margin-top:7px}.dot.ok{background:var(--ok)}
.real{background:rgba(47,210,122,.12);border:1px solid rgba(47,210,122,.35);padding:10px 12px;border-radius:12px}
.chain{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.hop{padding:5px 10px;border-radius:10px;background:rgba(255,255,255,.08);font-size:.9rem}
.hop+.hop:before{content:"→ ";color:var(--mute)}
.phone{margin:0;width:240px;border-radius:28px;padding:10px;background:#000;border:1px solid var(--line);box-shadow:0 20px 50px rgba(0,0,0,.5)}
.phone img{width:100%;border-radius:20px;display:block}
.help.scam{border-color:rgba(255,77,94,.45)}.help ol{margin:0;padding-left:20px}.help li{margin:6px 0}
footer{margin-top:40px;color:var(--mute);font-size:.85rem;text-align:center}
@media (max-width:720px){.counters{grid-template-columns:repeat(2,1fr)}.steps{grid-template-columns:1fr}.grid2{grid-template-columns:1fr}
.hero-v{flex-direction:column;text-align:center}.phone{margin:0 auto}.box{flex-direction:column}.box button{padding:14px}}
"""


def _shell(title: str, body: str, og_image: str | None = None) -> str:
    og = f'<meta property="og:image" content="{_esc(og_image)}">' if og_image else \
        '<meta property="og:image" content="/static/banner.png">'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_esc(title)} · SafeLink</title>
<link rel="icon" href="/static/avatar.png"><meta name="theme-color" content="#070b18">
<meta property="og:title" content="{_esc(title)} · SafeLink">{og}<style>{CSS}</style></head>
<body><div class="wrap"><nav><a class="logo" href="/"><img src="/static/avatar.png" alt="">SafeLink</a>
<div class="navlinks"><a href="/radar/">Family Radar</a><a href="https://asi1.ai/ai/safelink">ASI:One</a><a href="https://github.com/phani06041/SafeLink">Code</a></div></nav>
{body}
<footer>Built for Merry Shipmas 2026 · Visitor counts use a salted hash, never your IP.</footer></div></body></html>"""


HOME = r"""
<section class="hero">
  <span class="badge"><span class="live"></span><span id="today">–</span> here today</span>
  <h1>Got a weird link?<br><span class="grad">Don't tap it. Paste it.</span></h1>
  <p class="lead">SafeLink checks the link for you, without it ever touching your phone. It follows every redirect, reads
  the page and tells you in seconds if it's after your OTP, card, UPI PIN or Aadhaar.</p>
  <form class="box" id="f"><textarea id="u" placeholder="Paste a link or the whole SMS…" autocomplete="off"></textarea><button>Check it</button></form>
  <div class="samples">Try:
    <button data-u="https://www.flipkart.com">flipkart.com</button>
    <button data-u="Dear customer your SBI account will be blocked today. Update KYC now at https://sbi-kyc-update.top/login and enter OTP">fake SBI KYC SMS</button>
    <button data-u="Your parcel is on hold. Pay Rs 25 redelivery fee, call 9876543210">parcel scam text</button>
  </div>
</section>
<div id="out"></div>
<section class="counters">
  <div><b class="num" data-k="visitors">0</b><span>visitors</span></div>
  <div><b class="num" data-k="page_views">0</b><span>page visits</span></div>
  <div class="c-ok"><b class="num" data-k="links_checked">0</b><span>links checked</span></div>
  <div class="c-scam"><b class="num" data-k="scams_caught">0</b><span>scams caught</span></div>
</section>
<section class="card feed"><h2>🚨 Latest scams people checked</h2><div id="recent" class="muted">Loading…</div></section>
<h2 style="margin-top:28px">How it works</h2>
<section class="steps">
  <div><i>📋</i><b>1. Paste</b><span class="muted">The link or the whole SMS. Or message @safelink on ASI:One.</span></div>
  <div><i>🧪</i><b>2. We open it, not you</b><span class="muted">Our server follows redirects and reads the page without running its code. No clicks, no typing.</span></div>
  <div><i>🛡️</i><b>3. Clear answer</b><span class="muted">SCAM, SUSPICIOUS or NO RED FLAGS, with reasons and a link to warn your family.</span></div>
</section>
<script>
const $=s=>document.querySelector(s),out=$('#out');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const CLS={SCAM:'scam',SUSPICIOUS:'sus','NO RED FLAGS':'ok'},ICON={SCAM:'🚨',SUSPICIOUS:'⚠️','NO RED FLAGS':'✅'};
function countUp(el,to){const from=+el.dataset.v||0;if(from===to){el.textContent=to.toLocaleString('en-IN');return}
  const t0=performance.now(),d=900;el.dataset.v=to;
  (function f(t){const p=Math.min(1,(t-t0)/d),e=1-Math.pow(1-p,3);el.textContent=Math.round(from+(to-from)*e).toLocaleString('en-IN');if(p<1)requestAnimationFrame(f)})(t0)}
function loadCounters(){fetch('/api/counters').then(r=>r.json()).then(c=>{
  document.querySelectorAll('.num[data-k]').forEach(el=>countUp(el,c[el.dataset.k]||0));const n=c.visitors_today||1;$('#today').textContent=n.toLocaleString('en-IN')+(n===1?' person':' people')})}
function show(r){
  const v=r.verdict,cls=CLS[v]||'unk',ic=ICON[v]||'❔';
  if(r.kind==='text'){out.innerHTML=`<div class="result ${cls}"><span class="pill ${cls}">${ic} ${esc(v)}</span>
   <ul class="reasons" style="margin-top:12px">${(r.reasons||[]).map(x=>'<li><span class="dot"></span>'+esc(x)+'</li>').join('')||'<li><span class="dot ok"></span>No scam signs in the text.</li>'}</ul>
   <p class="muted small">No link found, so only the words were checked.</p></div>`;return}
  out.innerHTML=`<div class="result ${cls}"><span class="pill ${cls}">${ic} ${esc(v)}</span>
   <h2 class="domain" style="font-size:1.5rem">${esc(r.domain)}${r.final_domain?' <span class="muted">→ '+esc(r.final_domain)+'</span>':''}</h2>
   ${r.screenshot_url?`<img style="max-width:260px;border-radius:16px" src="${esc(r.screenshot_url.replace(/^https?:\/\/[^/]+/,''))}">`:''}
   <ul class="reasons">${(r.reasons||[]).map(x=>'<li><span class="dot"></span>'+esc(x)+'</li>').join('')||'<li><span class="dot ok"></span>No red flags found.</li>'}</ul>
   ${r.real_site?'<p class="real">✔ Real site: <b>'+esc(r.real_site)+'</b></p>':''}
   <div class="actions"><a class="btn" href="/c/${r.id}">Open full report</a><span class="muted small" style="align-self:center">${esc(r.ref)} · ${esc(r.seconds)} s</span></div></div>`;
  loadCounters();loadRecent();
}
async function poll(id,t0){const r=await (await fetch('/api/checks/'+id)).json();
  if(r.status==='done')return show(r);
  if(Date.now()-t0>25000){out.innerHTML='<div class="result">Taking too long. Treat the link as unsafe and try again.</div>';return}
  setTimeout(()=>poll(id,t0),1200)}
async function go(u){
  out.innerHTML='<div class="result"><div class="scanning"><div class="spinner"></div>Following redirects and reading the page…</div></div>';
  const res=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:u})});
  const r=await res.json();
  if(!res.ok){out.innerHTML='<div class="result">'+esc(r.error||'Something went wrong')+'</div>';return}
  if(r.status==='checking')return poll(r.id,Date.now());show(r)}
$('#f').onsubmit=e=>{e.preventDefault();const u=$('#u').value.trim();if(u)go(u)};
$('#u').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#f').requestSubmit()}};
document.querySelectorAll('.samples button').forEach(b=>b.onclick=()=>{$('#u').value=b.dataset.u;go(b.dataset.u)});
function loadRecent(){fetch('/api/checks?limit=6&verdict=SCAM,SUSPICIOUS').then(r=>r.json()).then(d=>{
  $('#recent').innerHTML=d.checks.length?d.checks.map(c=>`<div class="row"><span class="mini ${CLS[c.verdict]||'unk'}">${esc(c.verdict)}</span>
   <span>${esc(c.domain)}${c.brand?' <span class="muted">· pretends to be '+esc(c.brand)+'</span>':''}</span><a href="/c/${c.id}">report →</a></div>`).join(''):'None yet.'})}
loadCounters();loadRecent();setInterval(loadCounters,20000);
</script>"""


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    _count_visit(request, "home")
    return _shell("Check a suspicious link without opening it", HOME)
