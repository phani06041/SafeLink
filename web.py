"""SafeLink website + JSON API (day-1 skeleton: health, Luxor self-test, landing page)."""

from __future__ import annotations

import base64
import os
import threading
import time

import asyncio
import re
from urllib.parse import quote, unquote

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
    rows = store.list_checks(min(max(limit, 1), 50) + 10, verdicts=vs)
    if vs and set(vs) <= {"SCAM", "SUSPICIOUS"}:
        # v6: drop old false alarms on well-known sites (e.g. wikipedia.org) from the public scam list
        rows = [r for r in rows if not rules.trusted(r.get("final_display") or r.get("display") or "")]
    return {"checks": [check.public_view(r) for r in rows[:min(max(limit, 1), 50)]]}


@app.get("/api/stats")
def api_stats(days: int = 7):
    return {**store.stats(min(max(days, 1), 30)), "counters": store.counters()}


SHELLED_COMMIT = "7c445d4"
AGENT_ADDRESS = "agent1qv7wk4493874wk87qzw4ep5thwf63jn3324tqyzyym99t389vdg66kjfkfq"
ASI_URL = f"https://asi1.ai/ai/{AGENT_ADDRESS}"


@app.get("/api/powerups")
def api_powerups():
    """Live proof for each power-up: the Fetch.ai agent, the Luxor sandbox, the Shelled-built app."""
    pc = store.powerup_counts()
    st = store.get(sandbox.SELFTEST_KEY) or {}
    probe = st.get("probe") or {}
    addr = store.get("agent_address") or AGENT_ADDRESS
    return {
        "fetch": {"address": addr, "handle": "@safelink", "checks": pc["agent_checks"],
                  "asi_url": f"https://asi1.ai/ai/{addr}" if addr else "https://asi1.ai/ai/safelink",
                  "agentverse_url": f"https://agentverse.ai/agents/details/{addr}/profile" if addr else None},
        "luxor": {"checks": pc["luxor_checks"], "snapshot_ready": bool(sandbox.snapshot_id()),
                  "selftest": {"session_id": probe.get("session_id"), "total_s": st.get("total_s"),
                               "timings": probe.get("timings"), "finished": st.get("finished")},
                  "last_check": check.public_view(pc["last_luxor"])},
        "shelled": {"app_url": "/radar/", "commit": SHELLED_COMMIT,
                    "commit_url": f"https://github.com/phani06041/SafeLink/commit/{SHELLED_COMMIT}"},
    }


class AgentTry(BaseModel):
    text: str


@app.post("/api/agent/try")
async def api_agent_try(body: AgentTry, request: Request):
    """Runs the exact reply code the @safelink agent uses on ASI:One, for the scheduled smoke test.
    Same per-sender hourly limit as the agent."""
    from agent import reply_for  # lazy: agent.py imports this module's neighbours, not web

    text = (body.text or "")[:2000]
    sender = "try-" + _ip_reporter(request)
    t0 = time.perf_counter()
    reply = await reply_for(text, sender=sender, channel="smoke")
    return {"reply": reply, "seconds": round(time.perf_counter() - t0, 2)}


@app.get("/api/showcase")
def api_showcase():
    """Real checks with a clean Luxor screenshot, for the home page slideshow."""
    return {"checks": [check.public_view(r) for r in store.showcase()]}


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


REPORT_BLOCK_HTML = '''<div class="rblock"><h3>Report and block it</h3><ol>
 <li><b>Block the sender</b> and delete the message. Don't reply, not even "STOP".</li>
 <li><b>Report it to the government:</b> <a href="https://sancharsaathi.gov.in/sfc/" target="_blank" rel="noopener">Sanchar Saathi → Chakshu</a> (takes 2 minutes, helps get the number cut off).</li>
 <li><b>Lost money or shared an OTP?</b> Call <a href="tel:1930">1930</a> right away, then report at <a href="https://cybercrime.gov.in" target="_blank" rel="noopener">cybercrime.gov.in</a>. The first hour matters most.</li></ol></div>'''


def _tips_html(sig: list) -> str:
    """'What to look for next time': tips for the signals found, plus the sender check."""
    if not sig:
        return ""
    from safelink.rules import SENDER_TIP
    tips = list(dict.fromkeys(x["tip"] for x in sig if x.get("tip")))[:3]
    if not any(x.get("key") == "phone" for x in sig):
        tips.append(SENDER_TIP)
    return '<div class="tips"><h3>Next time, look for</h3><ul>' + "".join(f"<li>{_esc(t)}</li>" for t in tips) + "</ul></div>"


def _esc(s) -> str:
    import html

    return html.escape(str(s or ""))




VERDICT_STYLE = {"SCAM": ("scam", "🚨", "Don't open it"), "SUSPICIOUS": ("sus", "⚠️", "Be careful"),
                 "NO RED FLAGS": ("ok", "✅", "Looks clean"), "COULDN'T OPEN": ("unk", "❔", "Couldn't open it")}


STAMP_WORDS = {"SCAM": ("Booby-trapped", "Don't open it"), "SUSPICIOUS": ("Handle with care", "Don't type anything into it"),
               "NO RED FLAGS": ("No red flags", "Still, never share an OTP"), "COULDN'T OPEN": ("Couldn't open", "Treat it as unsafe")}


def _ago(ts) -> str:
    if not ts:
        return ""
    d = max(0, int(time.time() - float(ts)))
    return "just now" if d < 60 else f"{d // 60} min ago" if d < 3600 else f"{d // 3600} h ago" if d < 86400 else f"{d // 86400} days ago"


def _recovery_html(v: str | None, cls: str) -> str:
    """'What happened?' recovery steps, matched to what the person actually did (tester feedback, SL-1046)."""
    if v == "NO RED FLAGS":
        return ('<section class="card help ok"><h2>Opened it already?</h2><p>Nothing to do: we found no signs of a scam on this page. '
                'Still, never share an OTP, PIN or card number with anyone who asks for it in a message.</p></section>')
    opt = lambda title, steps: ('<details class="what"><summary>' + title + '</summary><ol>'
                                + ''.join('<li>' + x + '</li>' for x in steps) + '</ol></details>')
    return (f'<section class="card help {cls}"><h2>Already tapped it? What happened?</h2>'
            '<p class="muted small">Pick the one that matches. Each opens its own steps.</p>'
            + opt("I only opened the page", [
                "Close the tab. Opening a page alone usually doesn't take money.",
                "Don't type anything into it, and don't install any app it offers.",
                "If a file or app (.apk) downloaded, delete it without opening it."])
            + opt("I shared an OTP or code", [
                "Call your bank right away on the number printed on your card and tell them a code was shared.",
                "Call <a href=\"tel:1930\"><b>1930</b></a> (Cyber Crime helpline). The first hour matters most.",
                "If it was a login code, change that account's password now."])
            + opt("I entered card, bank or UPI details", [
                "Block the card or freeze UPI in your bank app, or call the number printed on your card.",
                "Call <a href=\"tel:1930\"><b>1930</b></a> and report at <a href=\"https://cybercrime.gov.in\">cybercrime.gov.in</a>.",
                "Check your recent transactions and keep screenshots of the message and the page."])
            + '</section>')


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
    sig = r.get("signals") or []
    if sig:
        reasons = "".join(f'<li><span class="pts">+{x["points"]}</span><span><span class="area">{_esc(x["area"])}</span>'
                          f'{_esc(x["reason"])}</span></li>' for x in sig)
    else:
        reasons = "".join(f'<li><span class="dot"></span>{_esc(x)}</li>' for x in r["reasons"]) \
            or '<li><span class="dot ok"></span>No red flags found.</li>'
    hops = r["chain"] or []
    chain = "".join(f'<span class="hop">{_esc(c["domain"])}</span>' for c in hops)
    how = ("opened in an isolated Luxor cloud browser" if r["isolated_vm"]
           else "page read safely from our server" if r["opened"] else "address checks only")
    shot = (f'<figure class="phone"><img src="/c/{r["id"]}/shot.jpg" alt="screenshot of the page"></figure>'
            if r["screenshot_url"] else "")
    t = r.get("timings") or {}
    vm = ""
    if r["isolated_vm"]:
        bits = ["Opened in a Luxor VM"]
        if r.get("sandbox_session"):
            bits.append("session " + str(r["sandbox_session"])[:8] + "…")
        if t.get("create_s") is not None:
            bits.append(f"VM boot {t['create_s']} s")
        if t.get("exec_s") is not None:
            bits.append(f"browse {t['exec_s']} s")
        vm = '<div class="vmline">' + "".join(f"<span>{_esc(b)}</span>" for b in bits) + "</div>"
    share = quote(f"{icon} SafeLink says {v}: {r['domain']}\nDon't open it before checking: {r['report_url']}")
    body = f"""
<section class="hero-v {cls}">
  <div class="gauge" style="--p:{score}"><div><b>{score}</b><small>risk</small></div></div>
  <div class="hv-text">
    <div class="verdict-stamp {cls}">{_esc(STAMP_WORDS.get(v, STAMP_WORDS["COULDN'T OPEN"])[0])}<small>{_esc(STAMP_WORDS.get(v, STAMP_WORDS["COULDN'T OPEN"])[1])}</small></div>
    <h1 class="domain">{_esc(r['domain'])}</h1>
    {('<p class="lands">lands on <b>' + _esc(r['final_domain']) + '</b></p>') if r['final_domain'] else ''}
    <p class="tag">{_esc(r.get('summary') or tag)}</p>
  </div>
</section>
<section class="stats3">
  <div><b class="num" data-n="{views}">{views}</b><span>{"person" if views == 1 else "people"} viewed this report</span></div>
  <div><b>{_esc(r['seconds'])} s</b><span>to check</span></div>
  <div><b>{_esc(r['ref'])}</b><span>{_ago(r.get('checked_at'))}</span></div>
</section>
<div class="grid2">
  <section class="card">
    <h2>Why</h2><ul class="reasons">{reasons}</ul>{_tips_html(sig)}{REPORT_BLOCK_HTML if r.get('verdict') in ('SCAM', 'SUSPICIOUS') else ''}
    {('<h3>Good signs</h3><ul class="goods">' + ''.join('<li>' + _esc(g) + '</li>' for g in r.get('good') or []) + '</ul>') if r.get('good') else ''}
    {('<p class="real">✔ Real site: <b>' + _esc(r['real_site']) + '</b></p>') if r['real_site'] else ''}
    {('<h3>Where the link goes</h3><div class="chain">' + chain + '</div>') if len(hops) > 1 else ''}
    {('<p class="muted">' + _esc(r['note']) + '</p>') if r['note'] else ''}
    {vm}
  </section>
  {shot}
</div>
{_recovery_html(v, cls)}
<div class="actions">
  <a class="btn wa" href="https://wa.me/?text={share}">Warn my family on WhatsApp</a>
  <button type="button" class="btn copy" data-t="{_esc(unquote(share))}" onclick="(async b=>{{try{{await navigator.clipboard.writeText(b.dataset.t)}}catch(e){{}}b.textContent='Warning copied'}})(this)">Copy warning</button>
  <a class="btn ghost" href="/">Check another link</a>
</div>
<p class="muted small">{_esc(how)} · SafeLink never stores or shows the part of a link after "?".</p>"""
    return HTMLResponse(_shell(f"{v} · {r['domain']}", body, og_image=r["screenshot_url"]))


CSS = r"""
:root{--bg:#0a0b0f;--bg2:#111319;--panel:#14161d;--line:rgba(255,255,255,.08);--line2:rgba(255,255,255,.14);
--ink:#f3efe6;--mute:#9a9688;--dim:#6d6a61;--gold:#d9b26f;--gold2:#f0d9a8;
--scam:#e5484d;--sus:#e8a33d;--ok:#3dbb7e;--unk:#8b8a85;--serif:"Instrument Serif","Fraunces",Georgia,serif}
*{box-sizing:border-box}html{background:var(--bg);scroll-behavior:smooth}
body{margin:0;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);line-height:1.55;min-height:100vh;
background:radial-gradient(1100px 600px at 50% -220px,rgba(217,178,111,.13),transparent 70%),var(--bg);-webkit-font-smoothing:antialiased}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.035;
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence baseFrequency='.9'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
.wrap{max-width:1080px;margin:0 auto;padding:0 22px 70px}
a{color:var(--gold2);text-decoration:none}a:hover{text-decoration:underline}
nav{position:sticky;top:0;z-index:20;display:flex;align-items:center;justify-content:space-between;padding:16px 0;
background:linear-gradient(var(--bg) 60%,transparent);backdrop-filter:blur(6px)}
.logo{display:flex;align-items:center;gap:10px;font-family:var(--serif);font-size:1.6rem;color:var(--ink)!important;letter-spacing:.01em}
.logo img{width:30px;height:30px;border-radius:8px}
.navlinks{display:flex;align-items:center;gap:22px;font-size:.88rem}.navlinks a{color:var(--mute)}.navlinks a:hover{color:var(--ink);text-decoration:none}
.navlinks a.cta{color:var(--bg);background:var(--ink);padding:8px 14px;border-radius:999px;font-weight:600}
h1,h2,h3{font-weight:400;line-height:1.08;margin:.2em 0 .4em}
h1{font-family:var(--serif)}h2{font-family:var(--serif);font-size:clamp(1.9rem,4vw,2.7rem);letter-spacing:-.01em}
h3{font-size:.78rem;text-transform:uppercase;letter-spacing:.16em;color:var(--mute);font-weight:600;margin-top:1.4em}
em{font-style:italic;color:var(--gold2)}
.muted{color:var(--mute)}.small{font-size:.84rem}.center{text-align:center}.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.82rem}
.eyebrow{font-size:.75rem;text-transform:uppercase;letter-spacing:.2em;color:var(--gold)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:26px;margin:16px 0}
.btn{display:inline-flex;align-items:center;gap:8px;padding:12px 20px;border-radius:999px;font-weight:600;color:var(--bg)!important;
background:var(--ink);border:0;cursor:pointer;font-size:.95rem;text-decoration:none!important;transition:transform .15s}
.btn:hover{transform:translateY(-1px)}.btn.wa{background:#25d366;color:#04210f!important}
.btn.ghost{background:transparent;color:var(--ink)!important;border:1px solid var(--line2)}.btn.gold{background:var(--gold)}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}
section.block{padding:70px 0 10px;border-top:1px solid var(--line);margin-top:60px}
.sechead{display:flex;justify-content:space-between;align-items:end;gap:20px;flex-wrap:wrap;margin-bottom:26px}
.sechead p{max-width:440px;margin:0;color:var(--mute)}
/* hero */
.hero{display:grid;grid-template-columns:1.25fr .75fr;gap:48px;align-items:center;padding:56px 0 20px}
.hero h1{font-size:clamp(2.8rem,7vw,5.2rem);letter-spacing:-.025em;margin:.25em 0 .2em}
.hero p.lead{color:var(--mute);font-size:1.12rem;max-width:560px;margin:0}
.box{display:flex;gap:8px;margin:30px 0 12px;padding:7px;border-radius:16px;background:var(--panel);border:1px solid var(--line2);
box-shadow:0 30px 80px rgba(0,0,0,.45),0 0 0 6px rgba(217,178,111,.05)}
.box textarea{flex:1;resize:none;height:54px;background:transparent;border:0;color:var(--ink);font:inherit;font-size:1rem;padding:14px;outline:none}
.box textarea::placeholder{color:var(--dim)}
.box button{padding:0 24px;min-width:160px;border-radius:11px;border:0;font-weight:700;font-size:.98rem;color:var(--bg);cursor:pointer;background:var(--gold)}
.samples{display:flex;flex-wrap:wrap;gap:8px;color:var(--dim);font-size:.85rem;align-items:center}
.samples button{background:transparent;border:1px solid var(--line2);color:var(--mute);border-radius:999px;padding:5px 12px;cursor:pointer;font:inherit}
.samples button:hover{color:var(--ink);border-color:var(--gold)}
.box.ready{box-shadow:0 30px 80px rgba(0,0,0,.45),0 0 0 3px rgba(217,178,111,.55)}
.sumline{font-size:1.15rem;font-weight:600;margin:12px 0 4px;line-height:1.4}.result.scam .sumline{color:#ffb3b5}.result.ok .sumline{color:#a6efc9}.result.sus .sumline{color:#ffd79a}
.goods{list-style:none;padding:0;margin:8px 0 0}.goods li{padding:6px 0 6px 24px;position:relative;color:var(--mute)}.goods li:before{content:"✓";position:absolute;left:4px;color:var(--ok)}
.trust{display:flex;gap:18px;flex-wrap:wrap;margin-top:22px;color:var(--mute);font-size:.84rem}.trust span:before{content:"✓ ";color:var(--gold)}
.showcase{position:relative;justify-self:center}
.showcase .phone{width:270px;position:relative;aspect-ratio:1/2;overflow:hidden}
.showcase .phone img{position:absolute;inset:9px;width:calc(100% - 18px);height:calc(100% - 18px);object-fit:cover;object-position:top;opacity:0;transition:opacity .8s}.showcase .phone img.on{opacity:1}
.showcase .tagv,.showcase .cap{transition:opacity .4s}.showcase .tagv.ok{background:var(--ok);color:#03210f;box-shadow:0 12px 30px rgba(61,187,126,.35)}.showcase .tagv.sus{background:var(--sus);color:#201400}
.dots{display:flex;gap:6px;justify-content:center;margin-top:14px}.dots i{width:6px;height:6px;border-radius:50%;background:var(--line2)}.dots i.on{background:var(--gold)}.showcase .tagv{position:absolute;left:-28px;top:34px;background:var(--scam);color:#fff;font-weight:800;
font-size:.78rem;letter-spacing:.12em;padding:8px 12px;border-radius:10px;box-shadow:0 12px 30px rgba(229,72,77,.4)}
.showcase .cap{position:absolute;right:-40px;color:var(--ink)!important;text-decoration:none!important;bottom:40px;background:var(--panel);border:1px solid var(--line2);border-radius:12px;padding:10px 14px;
font-size:.8rem;width:230px;box-shadow:0 20px 40px rgba(0,0,0,.5)}.showcase .cap b{display:block;font-size:.95rem;word-break:break-all}
/* counters */
.counters{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:18px;margin:46px 0 0;overflow:hidden}
.counters div{padding:24px 20px;border-right:1px solid var(--line)}.counters div:last-child{border:0}
.counters b{display:block;font-family:var(--serif);font-weight:400;font-size:clamp(2.2rem,5vw,3.2rem);line-height:1;font-variant-numeric:tabular-nums}
.counters span{color:var(--mute);font-size:.82rem}.counters .c-scam b{color:var(--scam)}.counters .c-ok b{color:var(--gold2)}
.live{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--ok);margin-right:7px;vertical-align:middle;animation:pulse 1.8s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(61,187,126,.6)}70%{box-shadow:0 0 0 9px rgba(61,187,126,0)}100%{box-shadow:0 0 0 0 rgba(61,187,126,0)}}
/* power-ups */
.pu{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.pu article{background:var(--panel);border:1px solid var(--line);border-radius:20px;padding:26px;display:flex;flex-direction:column;gap:12px;position:relative;overflow:hidden}
.pu article:after{content:"";position:absolute;inset:0 0 auto 0;height:2px;background:linear-gradient(90deg,transparent,var(--gold),transparent);opacity:.5}
.pu .num{font-family:var(--serif);font-size:1rem;color:var(--gold)}.pu h4{font-family:var(--serif);font-weight:400;font-size:1.75rem;margin:0;line-height:1.1}
.pu h4 small{display:block;font-family:Inter,system-ui,sans-serif;font-size:.74rem;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);margin-bottom:6px}
.pu p{margin:0;color:var(--mute);font-size:.93rem}
.proof{border:1px dashed var(--line2);border-radius:14px;padding:14px;font-size:.84rem;background:rgba(255,255,255,.015)}
.proof .k{color:var(--dim);font-size:.7rem;text-transform:uppercase;letter-spacing:.14em;display:block;margin-bottom:4px}
.proof .row2{display:flex;justify-content:space-between;gap:10px;padding:4px 0;border-bottom:1px solid var(--line)}.proof .row2:last-child{border:0}
.proof .row2 b{font-weight:600;color:var(--ink);text-align:right;word-break:break-all;white-space:nowrap}
.chat{display:flex;flex-direction:column;gap:8px;font-size:.84rem}
.chat .me{align-self:flex-end;background:#26303f;border-radius:14px 14px 4px 14px;padding:8px 12px;max-width:88%}
.chat .bot{align-self:flex-start;background:rgba(229,72,77,.12);border:1px solid rgba(229,72,77,.3);border-radius:14px 14px 14px 4px;padding:8px 12px;max-width:92%}
.thumb{display:flex;gap:12px;align-items:center}.thumb img{width:74px;height:110px;object-fit:cover;object-position:top;border-radius:10px;border:1px solid var(--line2)}
.minis{width:100%;height:300px;border:0;border-radius:14px;background:#fff}
.pu .links{margin-top:auto;display:flex;gap:14px;flex-wrap:wrap;font-size:.86rem}
/* flow */
.flow{display:grid;grid-template-columns:repeat(4,1fr);gap:0;border:1px solid var(--line);border-radius:18px;overflow:hidden}
.flow div{padding:24px;border-right:1px solid var(--line);position:relative}.flow div:last-child{border:0}
.flow i{font-style:normal;font-family:var(--serif);color:var(--gold);font-size:1.5rem}.flow b{display:block;margin:8px 0 4px;font-weight:600}
.flow span{color:var(--mute);font-size:.88rem}.flow .who{display:table;margin-top:12px;font-size:.7rem;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);border:1px solid rgba(217,178,111,.35);border-radius:999px;padding:3px 9px}
/* feed */
.feed .row{display:flex;align-items:center;gap:14px;padding:14px 0;border-bottom:1px solid var(--line)}
.feed .row:last-child{border:0}.feed .row a{margin-left:auto;font-size:.86rem}
.mini{font-size:.68rem;font-weight:800;letter-spacing:.06em;padding:4px 9px;border-radius:999px;white-space:nowrap}
.mini.scam{background:rgba(229,72,77,.15);color:var(--scam)}.mini.sus{background:rgba(232,163,61,.15);color:var(--sus)}
.mini.ok{background:rgba(61,187,126,.15);color:var(--ok)}.mini.unk{background:rgba(139,138,133,.2);color:var(--unk)}
#out:empty{display:none}
.result{border-radius:18px;padding:22px;margin:18px 0;border:1px solid var(--line2);background:var(--panel);animation:pop .35s ease}
@keyframes pop{from{transform:translateY(8px);opacity:0}}
.result.scam{border-color:rgba(229,72,77,.6)}.result.sus{border-color:rgba(232,163,61,.6)}.result.ok{border-color:rgba(61,187,126,.55)}
.resgrid{display:grid;grid-template-columns:1fr auto;gap:18px;align-items:start}.resgrid img{width:170px;border-radius:14px;border:1px solid var(--line2)}
.scanning{display:flex;align-items:center;gap:14px;color:var(--mute)}
.spinner{width:24px;height:24px;border-radius:50%;border:2px solid var(--line2);border-top-color:var(--gold);animation:spin 1s linear infinite;margin:0 auto}
.scanning .spinner{margin:0}@keyframes spin{to{transform:rotate(360deg)}}
/* progress */
.progress .ptop{display:flex;align-items:center;gap:12px}.progress .ptop .spinner{margin:0}.progress .ptop span{margin-left:auto;font-variant-numeric:tabular-nums}
.pbar{height:4px;border-radius:4px;background:rgba(255,255,255,.08);margin:14px 0 6px;overflow:hidden}.pbar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--gold),var(--gold2));transition:width .2s}
#topprog{position:fixed;left:0;right:0;top:0;z-index:999;background:#15130f;border-bottom:1px solid var(--line2);padding:8px 14px 10px;font-size:.85rem;color:var(--text,#eee);cursor:pointer;transform:translateY(-110%);transition:transform .25s}
#topprog.on{transform:none}#topprog span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#topprog i{position:absolute;left:0;bottom:0;height:3px;width:0;background:linear-gradient(90deg,var(--gold),var(--gold2));transition:width .2s}
.what{margin:8px 0;border:1px solid var(--line2);border-radius:10px;padding:8px 12px}.what summary{cursor:pointer;font-weight:600}.what ol{margin:8px 0 2px;padding-left:20px}.what li{margin:4px 0}
.rblock{margin-top:16px;padding:14px 16px;border:1px solid rgba(255,90,90,.35);border-radius:12px;background:rgba(255,90,90,.06)}
.rblock h3{margin:0 0 8px}.rblock ol{margin:0;padding-left:20px}.rblock li{margin:6px 0;font-size:.92rem}.rblock a{color:var(--gold)}
.psteps{list-style:none;padding:0;margin:10px 0}.psteps li{padding:5px 0 5px 26px;position:relative;color:var(--dim);font-size:.92rem}
.psteps li:before{content:"";position:absolute;left:4px;top:11px;width:9px;height:9px;border-radius:50%;border:1px solid var(--line2)}
.psteps li.now{color:var(--ink)}.psteps li.now:before{background:var(--gold);border-color:var(--gold);animation:pulse 1.4s infinite}
.psteps li.done{color:var(--mute)}.psteps li.done:before{content:"✓";border:0;top:4px;left:3px;width:auto;height:auto;color:var(--ok);font-size:.85rem}
/* trust */
.trust3{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.trust3 div{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:22px}
.trust3 b{display:block;font-family:var(--serif);font-weight:400;font-size:1.35rem;margin-bottom:6px}.trust3 p{margin:0;color:var(--mute);font-size:.9rem}
.trust3 ul{margin:8px 0 0;padding-left:18px;color:var(--mute);font-size:.88rem}.trust3 li{margin:3px 0}
@media (max-width:860px){.trust3{grid-template-columns:1fr}}
/* report */
.hero-v{display:flex;gap:30px;align-items:center;padding:32px;border-radius:22px;border:1px solid var(--line2);margin-top:20px;background:var(--panel)}
.hero-v.scam{background:linear-gradient(135deg,rgba(229,72,77,.18),var(--panel) 60%);border-color:rgba(229,72,77,.45)}
.hero-v.sus{background:linear-gradient(135deg,rgba(232,163,61,.16),var(--panel) 60%);border-color:rgba(232,163,61,.45)}
.hero-v.ok{background:linear-gradient(135deg,rgba(61,187,126,.15),var(--panel) 60%);border-color:rgba(61,187,126,.4)}
.gauge{--c:var(--unk);flex:none;width:140px;height:140px;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(var(--c) calc(var(--p)*1%),rgba(255,255,255,.07) 0)}
.scam .gauge{--c:var(--scam)}.sus .gauge{--c:var(--sus)}.ok .gauge{--c:var(--ok)}
.gauge>div{width:116px;height:116px;border-radius:50%;background:var(--bg2);display:grid;place-items:center;align-content:center}
.gauge b{font-family:var(--serif);font-weight:400;font-size:2.8rem;line-height:1}.gauge small{color:var(--mute);text-transform:uppercase;letter-spacing:.16em;font-size:.64rem}
.pill{display:inline-block;font-weight:800;font-size:.8rem;letter-spacing:.12em;padding:7px 14px;border-radius:999px;color:#fff;background:var(--unk)}
.pill.scam{background:var(--scam)}.pill.sus{background:var(--sus);color:#201400}.pill.ok{background:var(--ok);color:#03210f}
.domain{font-family:var(--serif);font-size:clamp(1.8rem,5vw,2.8rem);word-break:break-all;margin:.3em 0 .1em}.lands{color:var(--mute);margin:0}
.tag{font-size:1.05rem;font-weight:600;margin:.4em 0 0}
.stats3{display:grid;grid-template-columns:repeat(3,1fr);border:1px solid var(--line);border-radius:18px;margin:16px 0;overflow:hidden}
.stats3 div{padding:18px;border-right:1px solid var(--line)}.stats3 div:last-child{border:0}
.stats3 b{display:block;font-family:var(--serif);font-weight:400;font-size:clamp(1.3rem,4vw,1.9rem);white-space:nowrap}.stats3 span{color:var(--mute);font-size:.82rem}
.grid2{display:grid;grid-template-columns:1fr auto;gap:16px;align-items:start}.grid2 .card{margin:0}
.reasons{list-style:none;padding:0;margin:0}.reasons li{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-bottom:1px solid var(--line)}
.reasons li:last-child{border:0}.pts{flex:none;min-width:44px;text-align:center;font-weight:700;font-size:.85rem;padding:2px 8px;border-radius:99px;background:rgba(239,68,68,.15);color:var(--scam);margin-top:2px}.area{display:block;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;opacity:.6;margin-bottom:2px}.tips{margin-top:16px;padding:14px 16px;border:1px solid var(--line);border-radius:12px}.tips h3{margin:0 0 8px;font-size:1rem}.tips ul{margin:0;padding-left:18px}.tips li{margin:4px 0}.dot{flex:none;width:8px;height:8px;border-radius:50%;background:var(--scam);margin-top:9px}.dot.ok{background:var(--ok)}
.real{background:rgba(61,187,126,.08);border:1px solid rgba(61,187,126,.3);padding:10px 14px;border-radius:12px}
.chain{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.hop{padding:5px 10px;border-radius:8px;background:rgba(255,255,255,.06);font-size:.88rem}
.hop+.hop:before{content:"→ ";color:var(--mute)}
.phone{margin:0;width:250px;border-radius:34px;padding:9px;background:#000;border:1px solid var(--line2);box-shadow:0 40px 90px rgba(0,0,0,.6),0 0 0 1px rgba(255,255,255,.04) inset}
.phone img,.phone iframe{width:100%;border-radius:26px;display:block}
.vmline{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.vmline span{font-size:.74rem;border:1px solid var(--line2);border-radius:999px;padding:3px 10px;color:var(--mute)}
.help.scam{border-color:rgba(229,72,77,.35)}.help ol{margin:0;padding-left:20px}.help li{margin:6px 0}
.demo-frame{position:relative;aspect-ratio:16/9;border-radius:18px;overflow:hidden;background:#000;border:1px solid var(--line2);box-shadow:0 30px 80px rgba(0,0,0,.5)}
.demo-frame iframe,.demo-frame video{position:absolute;inset:0;width:100%;height:100%;border:0;display:block}
footer .credits{line-height:1.7}footer .credits a{color:var(--gold)}
footer{margin-top:70px;padding-top:26px;border-top:1px solid var(--line);color:var(--dim);font-size:.82rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
@media (max-width:860px){.hero{grid-template-columns:1fr;gap:30px}.pu{grid-template-columns:1fr}.flow{grid-template-columns:1fr 1fr}
.flow div:nth-child(2){border-right:0}.flow div{border-bottom:1px solid var(--line)}.navlinks a:not(.cta){display:none}}
@media (max-width:640px){.counters{grid-template-columns:1fr 1fr}.counters div:nth-child(2){border-right:0}.counters div{border-bottom:1px solid var(--line)}
.grid2,.resgrid{grid-template-columns:1fr}.hero-v{flex-direction:column;text-align:center}.phone{margin:0 auto}.box{flex-direction:column}.box button{padding:14px}
.flow{grid-template-columns:1fr}.flow div{border-right:0}.showcase .tagv{left:-6px}.showcase .cap{right:-6px}}
/* ===== v8 theme: North Pole Parcel X-Ray ===== */
:root{--bg:#0F1E33;--bg2:#0B1728;--panel:#152843;--line:rgba(210,225,245,.10);--line2:rgba(210,225,245,.2);
--ink:#EEF3F8;--mute:#A6B6C8;--dim:#7A8DA3;--gold:#C8955C;--gold2:#E9CBA0;--paper:#F2E8D5;--paperink:#1D2636;
--xray:#62E3D3;--airred:#D7322E;--airblue:#2D55B4;--scam:#EF5148;--sus:#EDA93F;--ok:#45C585;--unk:#97A3B1;
--serif:"Big Shoulders Stencil Display","Big Shoulders Display",Impact,sans-serif;--sans:"Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
html{background:var(--bg)}
body{font-family:var(--sans);background:radial-gradient(900px 520px at 78% -120px,rgba(98,227,211,.12),transparent 70%),linear-gradient(var(--bg),var(--bg2) 1400px);background-color:var(--bg2)}
body:before{opacity:.025}
h1,h2,.logo,.domain,.counters b,.stats3 b,.gauge b,.pu h4,.trust3 b,.flow i{font-family:var(--serif);font-weight:800;letter-spacing:.01em}
h2{font-size:clamp(2rem,4.4vw,3rem)}
em{font-style:normal;color:inherit}
.eyebrow{text-transform:none;letter-spacing:0;font-size:.9rem;font-weight:600;color:var(--gold2)}
h3{text-transform:none;letter-spacing:0;font-size:.95rem;color:var(--gold2)}
a{color:var(--xray)}
:focus-visible{outline:3px solid var(--xray);outline-offset:3px;border-radius:6px}
.calmbtn{background:transparent;border:1px solid var(--line2);color:var(--mute);border-radius:999px;padding:6px 12px;font:inherit;font-size:.84rem;cursor:pointer}
.calmbtn:hover{color:var(--ink);border-color:var(--xray)}
.navlinks a.cta{background:var(--paper);color:var(--paperink)}
nav{background:linear-gradient(var(--bg) 60%,transparent)}
/* snow: three CSS layers, no script */
.snow{position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.55;
background-image:radial-gradient(2px 2px at 20px 30px,#fff,transparent),radial-gradient(1.5px 1.5px at 120px 80px,#fff,transparent),radial-gradient(2.5px 2.5px at 200px 150px,#ffffffcc,transparent),radial-gradient(1.5px 1.5px at 60px 190px,#fff,transparent),radial-gradient(2px 2px at 160px 240px,#ffffffaa,transparent);
background-size:240px 260px;animation:snow 22s linear infinite;mask:linear-gradient(#000,transparent 75%);-webkit-mask:linear-gradient(#000,transparent 75%)}
@keyframes snow{to{background-position:60px 260px}}
.wrap{position:relative;z-index:1}
/* hero */
.hero{grid-template-columns:1.1fr .9fr;gap:44px;padding:40px 0 10px}
.hero h1{font-size:clamp(3.3rem,8.4vw,6.4rem);line-height:.9;text-transform:uppercase;letter-spacing:.01em;margin:.15em 0 .25em}
.hero h1 span{display:block;color:var(--xray)}
.today{color:var(--mute);font-size:.9rem;margin:0}
.hero p.lead{font-size:1.1rem;max-width:520px;color:#C3D0DE}
.label{margin:26px 0 14px;padding:8px;border-radius:14px;
background:repeating-linear-gradient(135deg,var(--airred) 0 14px,var(--paper) 14px 22px,var(--airblue) 22px 36px,var(--paper) 36px 44px);box-shadow:0 26px 70px rgba(0,0,0,.5)}
.label-in{background:var(--paper);border-radius:8px;padding:12px 12px 12px 16px;display:grid;grid-template-columns:1fr auto;gap:4px 14px;align-items:end}
.label-in label{grid-column:1/-1;color:#7A6447;font-size:.8rem;font-weight:700}
.label-in textarea{background:transparent;border:0;border-bottom:2px dashed rgba(29,38,54,.28);color:var(--paperink);font:inherit;font-size:1.04rem;resize:none;height:58px;outline:none;padding:4px 0}
.label-in textarea::placeholder{color:#8C8170}
.label-in textarea:focus{border-bottom-color:var(--airblue)}
.label-in button{background:var(--paperink);color:var(--xray);font-family:var(--serif);font-weight:900;font-size:1.45rem;letter-spacing:.04em;text-transform:uppercase;border:0;border-radius:10px;padding:12px 22px;cursor:pointer;min-width:160px;line-height:1}
.label-in button:hover{background:#0A1422}
.label.ready{outline:3px solid var(--xray);outline-offset:4px}
.samples{gap:12px;color:var(--mute)}
.samples .stamp{--t:var(--paper);background:var(--t);color:var(--paperink);border:0;border-radius:2px;padding:9px 13px;font:inherit;font-size:.86rem;font-weight:700;cursor:pointer;
display:inline-flex;align-items:center;gap:7px;outline:3px dotted var(--bg);outline-offset:-2px;transform:rotate(var(--r,0deg));transition:transform .15s;box-shadow:0 6px 14px rgba(0,0,0,.35)}
.samples .stamp:hover{transform:rotate(0) translateY(-2px);border:0;color:var(--paperink)}
.samples .stamp:focus-visible{outline:3px solid var(--xray);outline-offset:2px}
.trust span:before{color:var(--xray)}
/* the X-ray machine */
.xray{position:relative;justify-self:stretch;max-width:430px;width:100%;margin-left:auto}
.monitor{position:relative;border-radius:18px;padding:12px;background:#08121F;border:1px solid var(--line2);box-shadow:0 34px 90px rgba(0,0,0,.6),inset 0 0 0 1px rgba(98,227,211,.1)}
.monitor .head{display:flex;justify-content:space-between;align-items:center;font-size:.76rem;color:var(--xray);padding:0 4px 9px}
.monitor .head i{width:8px;height:8px;border-radius:50%;background:var(--xray);box-shadow:0 0 10px var(--xray);display:inline-block;margin-right:6px}
.screen{position:relative;aspect-ratio:5/6;border-radius:10px;overflow:hidden;background:#061019}
.screen img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top;opacity:0;transition:opacity .6s}
.screen img.on{opacity:1}
.screen:after{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(98,227,211,.07) 0 2px,transparent 2px 4px),linear-gradient(rgba(98,227,211,.12),rgba(98,227,211,.03))}
.screen .msg{position:absolute;inset:0;display:grid;place-items:center;text-align:center;padding:24px;color:var(--xray);font-weight:600;background:#061019;z-index:1}
.sweep{position:absolute;left:12px;right:12px;top:40px;height:3px;border-radius:3px;background:var(--xray);box-shadow:0 0 18px 5px rgba(98,227,211,.55);opacity:0;z-index:2}
.scan .sweep{opacity:1;animation:sweep 1.3s ease-in-out infinite alternate}
@keyframes sweep{from{top:40px}to{top:calc(100% - 16px)}}
.stampv{position:absolute;right:-10px;top:58px;z-index:3;font-family:var(--serif);font-weight:900;text-transform:uppercase;font-size:1.7rem;line-height:1;letter-spacing:.03em;
padding:9px 13px 7px;border:4px solid currentColor;border-radius:6px;background:rgba(8,18,31,.82);box-shadow:inset 0 0 0 2px rgba(8,18,31,.82),inset 0 0 0 4px currentColor;transform:rotate(-9deg);opacity:0}
.stampv.on{opacity:1;animation:slam .45s cubic-bezier(.2,1.5,.4,1)}
.stampv.scam{color:var(--scam)}.stampv.sus{color:var(--sus)}.stampv.ok{color:var(--ok)}.stampv.unk{color:var(--unk)}
@keyframes slam{from{transform:scale(1.9) rotate(-9deg);opacity:0}}
.xcap{display:block;margin:12px 4px 0;font-size:.86rem;color:var(--mute);min-height:2.6em}
.xcap b{color:var(--ink);word-break:break-all}.xcap a{color:inherit;text-decoration:none!important}.xcap a:hover b{color:var(--xray)}
.line{position:relative;height:92px;margin-top:12px}
.belt{position:absolute;left:0;right:0;bottom:6px;height:16px;border-radius:10px;background:repeating-linear-gradient(90deg,#2B3D58 0 14px,#1B2A41 14px 28px);box-shadow:inset 0 2px 0 rgba(255,255,255,.08),0 6px 14px rgba(0,0,0,.4)}
.scan .belt{animation:belt .55s linear infinite}@keyframes belt{to{background-position:28px 0}}
.tunnel{position:absolute;left:36%;width:32%;bottom:6px;height:76px;border-radius:12px 12px 0 0;background:#08121F;border:1px solid var(--line2);border-bottom:0;display:flex;gap:3px;padding:7px 7px 0;z-index:2}
.tunnel i{flex:1;border-radius:3px 3px 0 0;background:linear-gradient(rgba(98,227,211,.3),rgba(98,227,211,.06))}
.tunnel b{position:absolute;top:-21px;left:0;right:0;text-align:center;font-weight:600;font-size:.72rem;color:var(--xray)}
.scan .tunnel{box-shadow:0 0 26px rgba(98,227,211,.35)}
.parcel{position:absolute;bottom:22px;left:5%;width:60px;height:46px;border-radius:4px;background:var(--gold);z-index:1;
box-shadow:inset 0 -7px 0 rgba(0,0,0,.14),0 4px 8px rgba(0,0,0,.35);transition:left 1.3s cubic-bezier(.6,0,.3,1)}
.parcel:before{content:"";position:absolute;left:26px;top:0;bottom:0;width:8px;background:var(--airred)}
.parcel:after{content:"";position:absolute;left:21px;top:-9px;width:18px;height:10px;border:3px solid var(--airred);border-radius:50% 50% 0 0;border-bottom:0}
.scan .parcel{left:calc(52% - 30px)}
.done .parcel{left:calc(100% - 66px)}
.station{margin:4px 2px 0;font-size:.84rem;color:var(--xray);min-height:1.3em}
/* progress as conveyor stations */
.result{background:var(--panel)}
.progress .ptop b{font-family:var(--serif);font-size:1.5rem;font-weight:800;letter-spacing:.02em}
.progress .psteps{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;counter-reset:st;margin:16px 0 6px}
.progress .psteps li{position:relative;padding:36px 4px 0;text-align:center;font-size:.8rem;line-height:1.35;color:var(--dim)}
.progress .psteps li:before{counter-increment:st;content:counter(st);position:absolute;left:50%;top:4px;transform:translateX(-50%);width:26px;height:26px;border-radius:50%;
border:2px solid var(--line2);display:grid;place-items:center;font-size:.78rem;font-weight:800;color:var(--dim);background:var(--panel);animation:none}
.progress .psteps li:after{content:"";position:absolute;top:16px;left:calc(50% + 16px);right:calc(-50% + 13px);height:2px;background:var(--line2)}
.progress .psteps li:last-child:after{display:none}
.progress .psteps li.now{color:var(--ink)}.progress .psteps li.now:before{border-color:var(--xray);color:var(--xray);box-shadow:0 0 0 5px rgba(98,227,211,.15)}
.progress .psteps li.done{color:var(--mute)}.progress .psteps li.done:before{content:"✓";top:4px;left:50%;width:26px;height:26px;border:0;background:var(--xray);color:var(--paperink)}
.progress .psteps li.done:after{background:var(--xray)}
.pbar i{background:linear-gradient(90deg,var(--xray),#B8F4EC)}
/* verdict stamp in the result card and report page */
.verdict-stamp{display:inline-block;font-family:var(--serif);font-weight:900;text-transform:uppercase;font-size:clamp(2rem,5.4vw,3rem);line-height:.95;letter-spacing:.03em;
padding:10px 16px 8px;border:4px solid currentColor;border-radius:8px;box-shadow:inset 0 0 0 3px var(--panel),inset 0 0 0 5px currentColor;transform:rotate(-3deg);margin:4px 0 6px;animation:slam .45s cubic-bezier(.2,1.5,.4,1)}
.verdict-stamp small{display:block;font-family:var(--sans);font-weight:700;font-size:.82rem;letter-spacing:0;text-transform:none;margin-top:5px}
.verdict-stamp.scam{color:var(--scam)}.verdict-stamp.sus{color:var(--sus)}.verdict-stamp.ok{color:var(--ok)}.verdict-stamp.unk{color:var(--unk)}
.found{margin:0;text-align:center}.found img{width:190px;border-radius:12px;border:2px solid rgba(98,227,211,.55);box-shadow:0 0 0 6px rgba(98,227,211,.08),0 20px 40px rgba(0,0,0,.45);display:block}
.found figcaption{font-size:.8rem;color:var(--xray);margin-top:8px}
.resgrid img{width:auto}
.btn{background:var(--paper);color:var(--paperink)!important}.btn.gold{background:var(--xray);color:var(--paperink)!important}
.btn.copy{background:transparent;color:var(--ink)!important;border:1px solid var(--line2)}
/* pinned verdict */
#pin{position:fixed;left:0;right:0;top:0;z-index:998;display:flex;align-items:center;gap:10px;padding:10px 14px;font-weight:700;font-size:.92rem;color:#fff;
background:var(--unk);box-shadow:0 10px 30px rgba(0,0,0,.45);transform:translateY(-110%);transition:transform .25s}
#pin.on{transform:none}#pin.scam{background:#B92F28}#pin.sus{background:#B97A1C}#pin.ok{background:#1F7D51}
#pin span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#pin button{flex:none;background:rgba(255,255,255,.16);color:#fff;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:6px 12px;font:inherit;font-size:.82rem;cursor:pointer}
#pin button.x{padding:6px 10px}
#topprog{background:#0A1422;color:var(--ink)}#topprog i{background:linear-gradient(90deg,var(--xray),#B8F4EC)}
/* rest of page */
.pu article,.trust3 div,.card,.hero-v{background:var(--panel)}
.pu article:after{background:repeating-linear-gradient(90deg,var(--airred) 0 18px,var(--paper) 18px 26px,var(--airblue) 26px 44px,var(--paper) 44px 52px);height:4px;opacity:.85}
.pu .num,.flow i{color:var(--xray)}
.counters .c-ok b{color:var(--xray)}
.flow .who{color:var(--gold2);border-color:rgba(200,149,92,.4)}
.mini{border-radius:3px;text-transform:uppercase;font-family:var(--serif);font-size:.85rem;font-weight:800;letter-spacing:.04em;border:2px solid currentColor;background:transparent!important;padding:2px 7px}
#out{scroll-margin-top:78px}
.navlinks .calmbtn,.navlinks a.cta{white-space:nowrap}
@media (max-width:520px){.navlinks{gap:8px}.navlinks .calmbtn{padding:6px 10px;font-size:.78rem}.navlinks a.cta{padding:7px 11px;font-size:.8rem}.logo{font-size:1.4rem}}
body.calm .snow{display:none}
body.calm *,body.calm *:before,body.calm *:after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){.snow{display:none}*,*:before,*:after{animation:none!important;transition:none!important}}
@media (max-width:860px){.hero{grid-template-columns:1fr;gap:26px}.xray{margin:0 auto}.navlinks .calmbtn{display:inline-block}}
@media (max-width:640px){.label-in{grid-template-columns:1fr}.label-in button{width:100%;padding:14px}
.progress .psteps{grid-template-columns:1fr;gap:2px}.progress .psteps li{text-align:left;padding:6px 0 6px 38px}
.progress .psteps li:before{left:0;top:3px;transform:none;width:24px;height:24px}.progress .psteps li.done:before{left:0;width:24px;height:24px}.progress .psteps li:after{display:none}
.screen{aspect-ratio:4/3}.stampv{font-size:1.35rem;right:-4px}.found img{width:100%;max-width:260px;margin:0 auto}
#pin{font-size:.84rem;padding:9px 10px}#pin .why{display:none}}
"""


CALM_JS = r"""<script>(function(){const b=document.getElementById('calm');let on=false;try{on=localStorage.getItem('slCalm')==='1'}catch(e){}
function set(v){on=v;document.body.classList.toggle('calm',on);if(b){b.setAttribute('aria-pressed',on);b.textContent=on?'Festive view':'Calm view'}try{localStorage.setItem('slCalm',on?'1':'0')}catch(e){}}
set(on);if(b)b.onclick=()=>set(!on)})()</script>"""


def _shell(title: str, body: str, og_image: str | None = None) -> str:
    og = f'<meta property="og:image" content="{_esc(og_image)}">' if og_image else \
        '<meta property="og:image" content="/static/banner.png">'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_esc(title)} · SafeLink</title>
<link rel="icon" href="/static/avatar.png"><meta name="theme-color" content="#0F1E33">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Stencil+Display:wght@700;800;900&family=Public+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<meta property="og:title" content="{_esc(title)} · SafeLink">{og}<style>{CSS}</style></head>
<body><div class="snow" aria-hidden="true"></div><div class="wrap"><nav><a class="logo" href="/"><img src="/static/avatar.png" alt="">SafeLink</a>
<div class="navlinks"><a href="/#how">How it works</a><a href="/#powerups">Power-ups</a><a href="/#trust">Trust</a><a href="/radar/">Family Radar</a>
<a href="https://github.com/phani06041/SafeLink">Code</a><button type="button" class="calmbtn" id="calm" aria-pressed="false">Calm view</button><a class="cta" href="{ASI_URL}">Ask @safelink</a></div></nav>
{body}
<footer><span class="credits">Built for Merry Shipmas 2026 — Fetch.ai × Shelled AI × Luxor Agent Cloud.<br>Family Radar built with Shelled AI. Agent code: <a href="https://github.com/phani06041/SafeLink">github.com/phani06041/SafeLink</a> · Agent profile: <a href="{AGENTVERSE_PROFILE}">Agentverse</a></span>
<span>Visitor counts use a salted hash, never your IP. We never store or show the part of a link after "?".</span></footer></div>{CALM_JS}</body></html>"""


HOME = r"""
<section class="hero">
  <div>
    <p class="today"><span class="live"></span><span id="today">–</span> here today</p>
    <h1>Don't unwrap it.<span>We will.</span></h1>
    <p class="lead">Got a weird link or SMS? SafeLink opens it inside a sealed cloud computer, far from your phone,
    and shows you what was inside: fake bank pages, OTP traps, card forms.</p>
    <form class="label" id="f"><div class="label-in"><label for="u">Suspicious link or SMS</label>
      <textarea id="u" placeholder="Paste the link or the whole SMS" autocomplete="off"></textarea><button>X-ray it</button></div></form>
    <div class="samples">No scam handy? Try one:
      <button type="button" class="stamp" style="--t:#E9CBA0;--r:-2deg" data-u="Your Aramex parcel is on hold. Confirm address: https://aramex.track-qp.com">📦 Parcel fee</button>
      <button type="button" class="stamp" style="--t:#C9D8F2;--r:1.5deg" data-u="Dear customer your SBI account will be blocked today. Update KYC now at https://sbi-kyc-update.top/login and enter OTP">🏦 Fake SBI KYC</button>
      <button type="button" class="stamp" style="--t:#F4DE9C;--r:-1deg" data-u="Dear consumer your electricity power will be disconnected tonight at 9.30pm because your previous month bill was not update. Please immediately contact our electricity officer 9876543210">💡 Power cut</button>
      <button type="button" class="stamp" style="--t:#BFE8D3;--r:2deg" data-u="https://www.flipkart.com">🛒 flipkart.com</button>
    </div>
    <div class="trust"><span>No app, no login</span><span>Opened in an isolated Luxor VM</span><span>Also on ASI:One</span></div>
  </div>
  <div class="xray" id="xray" aria-label="X-ray desk: real pages SafeLink opened in a sealed Luxor VM">
    <div class="monitor"><div class="head"><span><i></i>Live from the sealed chamber</span><span id="xref"></span></div>
      <div class="screen" id="showcase"><div class="msg">Loading real catches…</div></div><div class="sweep"></div><div class="stampv" id="stampv"></div></div>
    <span class="xcap" id="xcap"></span>
    <div class="line"><div class="tunnel"><b>Sealed Luxor VM</b><i></i><i></i><i></i><i></i><i></i></div><div class="parcel"></div><div class="belt"></div></div>
    <p class="station" id="station">Waiting for a parcel. Paste one on the left.</p>
  </div>
</section>
<div id="out"></div>
<section class="counters">
  <div><b class="num" data-k="visitors">0</b><span>visitors</span></div>
  <div><b class="num" data-k="page_views">0</b><span>page visits</span></div>
  <div class="c-ok"><b class="num" data-k="links_checked">0</b><span>links checked</span></div>
  <div class="c-scam"><b class="num" data-k="scams_caught">0</b><span>scams caught</span></div>
</section>

<section class="block" id="powerups">
  <div class="sechead"><div><div class="eyebrow">Built on three power-ups</div><h2>Every piece is <em>live</em>.<br>Here's the proof.</h2></div>
  <p>These cards read from the running system: the real agent address, the last real Luxor VM session and the app Shelled built.</p></div>
  <div class="pu">
    <article>
      <span class="num">01</span><h4><small>Fetch.ai · Agentverse · ASI:One</small>The agent you talk to</h4>
      <p>@safelink is a uAgent on the Chat Protocol, registered on Agentverse. Forward it a link or a whole SMS on ASI:One and it answers with a verdict card in a few seconds.</p>
      <div class="chat"><div class="me">Is this link safe? https://aramex.track-qp.com</div>
      <div class="bot">🚨 <b>SCAM</b>: aramex.track-qp.com<br>Pretends to be Aramex · registered days ago · asks for card details</div></div>
      <div class="proof"><span class="k">Live from the agent</span>
        <div class="row2"><span>Address</span><b class="mono" id="f-addr">…</b></div>
        <div class="row2"><span>Checks via ASI:One</span><b id="f-n">…</b></div></div>
      <div class="links"><a id="f-asi" href="#">Chat on ASI:One →</a><a id="f-av" href="#">Agentverse profile →</a></div>
    </article>
    <article>
      <span class="num">02</span><h4><small>Luxor · cloud sandbox</small>The disposable browser</h4>
      <p>Each link opens in a fresh Luxor VM running headless Chromium. It follows every redirect, reads the page, takes a screenshot, then the VM is destroyed. Your phone never touches it.</p>
      <div class="thumb" id="l-thumb"></div>
      <div class="proof"><span class="k">Last real sandbox session</span>
        <div class="row2"><span>Session</span><b class="mono" id="l-sess">…</b></div>
        <div class="row2"><span>Boot · browse · read</span><b id="l-tim">…</b></div>
        <div class="row2"><span>Pages opened in VMs</span><b id="l-n">…</b></div></div>
      <div class="links"><a href="/api/luxor/selftest">Raw self-test →</a><a href="/api/luxor/selftest.jpg">Self-test screenshot →</a></div>
    </article>
    <article>
      <span class="num">03</span><h4><small>Shelled · AI app builder</small>The family dashboard</h4>
      <p>Family Scam Radar was built in Shelled from a spec: a feed of what your family checked, a check screen and a detail view, all wired to SafeLink's live API.</p>
      <iframe class="minis" src="/radar/" title="Family Scam Radar" loading="lazy"></iframe>
      <div class="links"><a href="/radar/">Open Family Radar →</a><a id="s-commit" href="#">Shelled export commit →</a></div>
    </article>
  </div>
</section>

<section class="block" id="how">
  <div class="sechead"><div><div class="eyebrow">How a check works</div><h2>From weird SMS to <em>clear answer</em></h2></div>
  <p>Usually 6 to 12 seconds end to end, depending on how slow the page is. Nothing on the page can run on your device, and we never store the part of a link after "?".</p></div>
  <div class="flow">
    <div><i>i.</i><b>You paste or forward</b><span>The link or the whole message, here or to @safelink on ASI:One.</span><span class="who">Fetch.ai agent</span></div>
    <div><i>ii.</i><b>A throwaway VM opens it</b><span>Fresh Chromium, every redirect followed, page text and screenshot captured.</span><span class="who">Luxor sandbox</span></div>
    <div><i>iii.</i><b>We weigh the signals</b><span>Domain age, lookalike brands, OTP / card / PIN boxes, known-phishing lists.</span><span class="who">SafeLink rules</span></div>
    <div><i>iv.</i><b>You get a verdict</b><span>SCAM, SUSPICIOUS or NO RED FLAGS, with reasons and a link to warn family.</span><span class="who">Shelled radar</span></div>
  </div>
</section>

<!--DEMO_VIDEO-->

<section class="block" id="trust">
  <div class="sechead"><div><div class="eyebrow">Why you can trust it</div><h2>Open, private, and <em>honest</em> about limits</h2></div>
  <p>SafeLink is a second opinion, not a guarantee. Here is exactly what it does with what you send.</p></div>
  <div class="trust3">
    <div><b>Your phone stays out of it</b><p>The link opens in a fresh Luxor virtual machine that is destroyed after each check. Nothing from the page can run on your device, and we never type into it.</p></div>
    <div><b>What we keep</b><ul><li>Only the site address, the verdict and the reasons</li><li>Never the part after "?" (where personal tokens hide) or your message text</li><li>Visitors are counted with a salted hash, never your IP</li></ul></div>
    <div><b>How it decides</b><ul><li>Known-phishing lists (OpenPhish)</li><li>How old the domain is (RDAP)</li><li>Lookalike brands, free website builders</li><li>Pages asking for OTP, card, UPI PIN or Aadhaar</li></ul></div>
  </div>
  <p class="muted small" style="margin-top:16px">"No red flags" means none of these signals fired, not that a site is safe for sure. The code is public on <a href="https://github.com/phani06041/SafeLink">GitHub</a>, and the same 5 test prompts run against the live agent several times a day.</p>
</section>

<section class="block feed"><div class="sechead"><div><div class="eyebrow">Live</div><h2>Latest scams people checked</h2></div></div>
<div id="recent" class="muted">Loading…</div></section>
<script>
const $=s=>document.querySelector(s),out=$('#out');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rel=u=>String(u||'').replace(/^https?:\/\/[^/]+/,'');
const SENDER_TIP="Check who sent it: real banks and couriers text from short sender IDs (like AX-SBIINB), not a personal mobile number.";
const CLS={SCAM:'scam',SUSPICIOUS:'sus','NO RED FLAGS':'ok'},ICON={SCAM:'🚨',SUSPICIOUS:'⚠️','NO RED FLAGS':'✅'};
function countUp(el,to){const from=+el.dataset.v||0;if(from===to){el.textContent=to.toLocaleString('en-IN');return}
  const t0=performance.now(),d=1100;el.dataset.v=to;
  (function f(t){const p=Math.min(1,(t-t0)/d),e=1-Math.pow(1-p,3);el.textContent=Math.round(from+(to-from)*e).toLocaleString('en-IN');if(p<1)requestAnimationFrame(f)})(t0)}
function loadCounters(){fetch('/api/counters').then(r=>r.json()).then(c=>{
  document.querySelectorAll('.num[data-k]').forEach(el=>countUp(el,c[el.dataset.k]||0));const n=c.visitors_today||1;$('#today').textContent=n.toLocaleString('en-IN')+(n===1?' person':' people')})}
function loadPowerups(){fetch('/api/powerups').then(r=>r.json()).then(p=>{
  const a=p.fetch.address||'';$('#f-addr').textContent=a?a.slice(0,12)+'…'+a.slice(-6):'@safelink';$('#f-n').textContent=p.fetch.checks;
  $('#f-asi').href=p.fetch.asi_url;$('#f-av').href=p.fetch.agentverse_url||'https://agentverse.ai';
  const s=p.luxor.selftest||{},t=s.timings||{},lc=p.luxor.last_check;
  $('#l-sess').textContent=s.session_id?s.session_id.slice(0,8)+'…'+s.session_id.slice(-4):'–';
  $('#l-tim').textContent=t.create_s!=null?`${t.create_s}s · ${t.exec_s}s · ${t.read_s}s`:'–';$('#l-n').textContent=p.luxor.checks;
  $('#s-commit').href=p.shelled.commit_url;
  if(lc){$('#l-thumb').innerHTML=`<img src="${esc(rel(lc.screenshot_url))}" alt=""><div class="small"><span class="mini ${CLS[lc.verdict]||'unk'}">${esc(lc.verdict)}</span><br><b>${esc(lc.domain)}</b><br><span class="muted">opened in a Luxor VM in ${esc(lc.seconds)} s</span><br><a href="/c/${lc.id}">See report →</a></div>`;
}})}
const STEPS=[[0,'Starting a sealed Luxor cloud browser'],[1.2,'Opening the link inside it, not on your phone'],[3,'Following every redirect and reading the page'],[5.5,'Checking phishing lists and the domain\'s age'],[7.5,'Stamping the verdict']];
const STAMP={SCAM:['Booby-trapped',"Don't open it"],SUSPICIOUS:['Handle with care',"Don't type anything into it"],'NO RED FLAGS':['No red flags','Still, never share an OTP'],"COULDN'T OPEN":["Couldn't open",'Treat it as unsafe']};
const stampOf=v=>STAMP[v]||STAMP["COULDN'T OPEN"];
let busy=false;
function scene(state,text){const x=$('#xray');if(!x)return;x.classList.remove('scan','done');if(state)x.classList.add(state);if(text!=null)$('#station').textContent=text}
function setStamp(v,on){const st=$('#stampv');if(!st)return;st.className='stampv '+(CLS[v]||'unk');st.textContent=stampOf(v)[0];if(on){void st.offsetWidth;st.classList.add('on')}}
function warnText(r){const d=r.domain?String(r.domain).split('/')[0]:'this message',url=r.id?location.origin+'/c/'+r.id:location.origin;
  if(r.verdict==='SCAM')return '⚠️ Scam alert: don\'t open '+d+'. '+(r.summary||'')+' Checked by SafeLink: '+url;
  if(r.verdict==='SUSPICIOUS')return '⚠️ Careful with '+d+'. '+(r.summary||'')+' Checked by SafeLink: '+url;
  if(r.verdict==='NO RED FLAGS')return '✅ SafeLink found no red flags on '+d+'. Still, never share an OTP or PIN. Report: '+url;
  return 'SafeLink couldn\'t open '+d+'. Treat it as unsafe until you know who sent it. '+url}
async function copyWarn(r,btn){const t=warnText(r);try{await navigator.clipboard.writeText(t)}catch(e){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy')}catch(_){}a.remove()}
  if(btn){const o=btn.dataset.o||btn.textContent;btn.dataset.o=o;btn.textContent='Warning copied';setTimeout(()=>btn.textContent=o,2200)}}
let lastR=null;
function pin(r){let b=$('#pin');if(!b){b=document.createElement('div');b.id='pin';b.setAttribute('role','status');document.body.appendChild(b)}
  if(!r){b.classList.remove('on');return}
  const v=r.verdict,cls=CLS[v]||'unk',d=r.domain?String(r.domain).split('/')[0]:'this message';
  b.className=cls;b.innerHTML='<span>'+(ICON[v]||'❔')+' '+esc(stampOf(v)[0])+': '+esc(d)+'. '+esc(stampOf(v)[1])+'</span><button type="button" class="why">See why</button><button type="button" class="cp">Copy warning</button><button type="button" class="x" aria-label="Close">×</button>';
  b.querySelector('.why').onclick=()=>out.scrollIntoView({behavior:'smooth',block:'start'});b.querySelector('.cp').onclick=e=>copyWarn(r,e.target);b.querySelector('.x').onclick=()=>b.classList.remove('on');
  void b.offsetWidth;b.classList.add('on')}
const REPORT_BLOCK=`<div class="rblock"><h3>Report and block it</h3><ol>
 <li><b>Block the sender</b> and delete the message. Don't reply, not even "STOP".</li>
 <li><b>Report it to the government:</b> <a href="https://sancharsaathi.gov.in/sfc/" target="_blank" rel="noopener">Sanchar Saathi → Chakshu</a> (takes 2 minutes, helps get the number cut off).</li>
 <li><b>Lost money or shared an OTP?</b> Call <a href="tel:1930">1930</a> right away, then report at <a href="https://cybercrime.gov.in" target="_blank" rel="noopener">cybercrime.gov.in</a>. The first hour matters most.</li></ol></div>`;
let ptimer=null;
function topbar(on,label,pct){let b=$('#topprog');if(!b){b=document.createElement('div');b.id='topprog';b.innerHTML='<i></i><span></span>';b.onclick=()=>out.scrollIntoView({behavior:'smooth',block:'center'});document.body.appendChild(b)}
  b.classList.toggle('on',!!on);if(label!=null)b.querySelector('span').textContent=label;if(pct!=null)b.querySelector('i').style.width=pct+'%'}
function startProgress(){const t0=performance.now();
  busy=true;pin(null);scene('scan','Step 1 of 5: '+STEPS[0][1]);const st0=$('#stampv');if(st0)st0.className='stampv';
  const scr=$('#showcase');if(scr){scr.querySelectorAll('img').forEach(i=>i.classList.remove('on'));let m=scr.querySelector('.msg');if(!m){m=document.createElement('div');m.className='msg';scr.appendChild(m)}m.textContent='Opening it inside the sealed chamber…';m.style.display=''}$('#xref').textContent='';$('#xcap').textContent='';
  out.innerHTML=`<div class="result progress"><div class="ptop"><div class="spinner"></div><b>X-raying your parcel</b><span class="muted small" id="pel">0.0 s</span></div>
   <div class="pbar"><i id="pfill"></i></div><ol class="psteps">${STEPS.map(s=>'<li>'+s[1]+'</li>').join('')}</ol>
   <p class="muted small">Usually 6 to 12 seconds. Nothing from the page can reach your phone.</p></div>`;
  clearInterval(ptimer);ptimer=setInterval(()=>{const e=(performance.now()-t0)/1000;const el=$('#pel');if(!el){clearInterval(ptimer);return}
    el.textContent=e.toFixed(1)+' s';$('#pfill').style.width=Math.min(95,100*(1-Math.exp(-e/5)))+'%';
    let cur=0;document.querySelectorAll('.psteps li').forEach((li,i)=>{li.className=e>=STEPS[i][0]?((i+1<STEPS.length&&e>=STEPS[i+1][0])?'done':'now'):'';if(e>=STEPS[i][0])cur=i});
    const bt=$('#f button');if(bt)bt.textContent=['Starting…','Opening…','Following…','Checking…','Stamping…'][cur];
    $('#station').textContent=`Step ${cur+1} of ${STEPS.length}: ${STEPS[cur][1]}`;
    topbar(1,`Step ${cur+1} of ${STEPS.length}: ${STEPS[cur][1]} (${e.toFixed(0)} s)`,Math.min(95,100*(1-Math.exp(-e/5))))},100)}
function show(r){
  clearInterval(ptimer);topbar(0,null,100);const bt=$('#f button');if(bt)bt.textContent='X-ray it';lastR=r;
  const v=r.verdict,cls=CLS[v]||'unk',ic=ICON[v]||'❔';
  const sig=r.signals||[];
  const reasons=sig.length?sig.map(x=>'<li><span class="pts">+'+x.points+'</span><span><span class="area">'+esc(x.area)+'</span>'+esc(x.reason)+'</span></li>').join('')
    :(r.reasons||[]).map(x=>'<li><span class="dot"></span>'+esc(x)+'</li>').join('');
  const tl=[...new Set(sig.map(x=>x.tip).filter(Boolean))].slice(0,3);
  if(sig.length&&!sig.some(x=>x.key==='phone'))tl.push(SENDER_TIP);
  const rb=(v==='SCAM'||v==='SUSPICIOUS')?REPORT_BLOCK:'';
  const tips=tl.length?'<div class="tips"><h3>Next time, look for</h3><ul>'+tl.map(t=>'<li>'+esc(t)+'</li>').join('')+'</ul></div>':'';
  const [sw,ss]=stampOf(v),stampH=`<div class="verdict-stamp ${cls}">${esc(sw)}<small>${esc(ss)}</small></div>`;
  const wa='https://wa.me/?text='+encodeURIComponent(warnText(r));
  const share=`<button type="button" class="btn copy" id="cpw">Copy warning</button><a class="btn wa" href="${wa}" target="_blank" rel="noopener">Warn family on WhatsApp</a>`;
  scene('done','Stamped in '+(r.seconds||'a few')+' s. '+(r.ref?'Report '+r.ref+'.':''));setStamp(v,true);
  const scr=$('#showcase');if(scr){const m=scr.querySelector('.msg');scr.querySelectorAll('img').forEach(i=>i.classList.remove('on'));
    if(r.screenshot_url){let im=scr.querySelector('img.mine');if(!im){im=document.createElement('img');im.className='mine';scr.appendChild(im)}im.alt='What was inside: '+(r.domain||'');im.src=rel(r.screenshot_url);im.classList.add('on');if(m)m.style.display='none'}
    else if(m){m.style.display='';m.textContent=r.kind==='text'?'No link in this one, so we read the words.':(r.note||'Nothing could be opened.')}}
  $('#xref').textContent=r.ref||'';$('#xcap').innerHTML=r.domain?`<b>${esc(String(r.domain).split('/')[0])}</b> ${esc(r.brand?'pretends to be '+r.brand:(r.summary||''))}`:esc(r.summary||'');
  pin(r);setTimeout(()=>{const c=$('#cpw');if(c)c.onclick=e=>copyWarn(r,e.target)},0);
  if(r.kind==='text'){out.innerHTML=`<div class="result ${cls}">${stampH}
   <ul class="reasons" style="margin-top:12px">${reasons||'<li><span class="dot ok"></span>No scam signs in the text.</li>'}</ul>${tips}${rb}
   <div class="actions">${share}</div><p class="muted small">No link found, so only the words were checked.</p></div>`;out.scrollIntoView({behavior:'smooth',block:'start'});loadCounters();return}
  out.innerHTML=`<div class="result ${cls}"><div class="resgrid"><div>${stampH}
   <p class="sumline">${esc(r.summary||'')}</p>
   <h2 class="domain" style="font-size:2rem">${esc(r.domain)}${r.final_domain&&r.final_domain!==r.domain?' <span class="muted" style="font-size:1.1rem">→ '+esc(r.final_domain)+'</span>':''}</h2>
   <ul class="reasons">${reasons||'<li><span class="dot ok"></span>No red flags found.</li>'}</ul>${tips}${rb}
   ${(r.good||[]).length?'<h3>Good signs</h3><ul class="goods">'+r.good.map(g=>'<li>'+esc(g)+'</li>').join('')+'</ul>':''}
   ${r.note?'<p class="muted small">'+esc(r.note)+'</p>':''}
   ${r.real_site?'<p class="real">✔ Real site: <b>'+esc(r.real_site)+'</b></p>':''}
   <div class="actions"><a class="btn gold" href="/c/${r.id}">Open full report</a>${share}</div>
   <p class="muted small">${esc(r.ref)}, checked in ${esc(r.seconds)} s${r.isolated_vm?', opened in a sealed Luxor VM':''}</p></div>
   ${r.screenshot_url?`<figure class="found"><img src="${esc(rel(r.screenshot_url))}" alt="Screenshot of what the link opened"><figcaption>What was inside</figcaption></figure>`:''}</div></div>`;
  out.scrollIntoView({behavior:'smooth',block:'start'});
  loadCounters();loadRecent();loadPowerups();
}
async function poll(id,t0){const r=await (await fetch('/api/checks/'+id)).json();
  if(r.status==='done')return show(r);
  if(Date.now()-t0>25000){clearInterval(ptimer);topbar(0);scene(null,'That parcel took too long. Try again.');$('#f button').textContent='X-ray it';out.innerHTML='<div class="result">Taking too long. Treat the link as unsafe and try again.</div>';return}
  setTimeout(()=>poll(id,t0),1200)}
async function go(u){
  startProgress();
  out.scrollIntoView({behavior:'smooth',block:'center'});
  const res=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:u})});
  const r=await res.json();
  if(!res.ok){clearInterval(ptimer);topbar(0);scene(null,'Waiting for a parcel. Paste one on the left.');$('#f button').textContent='X-ray it';out.innerHTML='<div class="result">'+esc(r.error||'Something went wrong')+'</div>';return}
  if(r.status==='checking')return poll(r.id,Date.now());show(r)}
$('#f').onsubmit=e=>{e.preventDefault();const u=$('#u').value.trim();if(u)go(u)};
$('#u').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#f').requestSubmit()}};
document.querySelectorAll('.samples button').forEach(b=>b.onclick=()=>{const u=$('#u');u.value=b.dataset.u;u.focus();u.setSelectionRange(u.value.length,u.value.length);$('#f').classList.add('ready');setTimeout(()=>$('#f').classList.remove('ready'),1200)});
function ago(t){if(!t)return'';const d=Math.max(0,Date.now()/1000-t);return d<60?'just now':d<3600?Math.floor(d/60)+' min ago':d<86400?Math.floor(d/3600)+' h ago':Math.floor(d/86400)+' d ago'}
function loadRecent(){fetch('/api/checks?limit=6&verdict=SCAM,SUSPICIOUS').then(r=>r.json()).then(d=>{
  $('#recent').innerHTML=d.checks.length?d.checks.map(c=>`<div class="row"><span class="mini ${CLS[c.verdict]||'unk'}">${esc(c.verdict)}</span>
   <span>${esc(c.domain)}${c.brand?' <span class="muted">· pretends to be '+esc(c.brand)+'</span>':''}</span><span class="muted small">${esc(ago(c.last_checked_at))}${c.isolated_vm?' · Luxor VM':''}</span><a href="/c/${c.id}">report →</a></div>`).join(''):'None yet.'})}
let slides=[],si=0,st=null;
function loadShowcase(){fetch('/api/showcase').then(r=>r.json()).then(d=>{slides=d.checks||[];if(!slides.length||busy){if(!slides.length&&!busy)$('#showcase').innerHTML='<div class="msg">Paste a link to see what\'s inside.</div>';return}
  $('#showcase').innerHTML='<div class="msg" style="display:none"></div>'+slides.map((c,i)=>`<img src="${esc(rel(c.screenshot_url))}" alt="Real screenshot from a Luxor VM: ${esc(c.domain)}" class="${i?'':'on'}">`).join('');
  si=0;paint();clearInterval(st);st=setInterval(()=>{if(busy)return;si=(si+1)%slides.length;paint()},4200)})}
function paint(){if(busy)return;const c=slides[si];
  document.querySelectorAll('#showcase img').forEach((im,i)=>im.classList.toggle('on',i===si));setStamp(c.verdict,true);
  $('#xref').textContent=c.ref||'';
  $('#xcap').innerHTML=`<a href="/c/${c.id}"><b>${esc(c.domain.split('/')[0])}</b> ${esc(c.verdict==='NO RED FLAGS'?'no red flags found':(c.brand?'pretends to be '+c.brand:(c.reasons||[])[0]||'caught as a scam'))}<br><span>Opened in a real Luxor VM, ${esc(ago(c.last_checked_at||c.checked_at))}</span></a>`}
loadCounters();loadRecent();loadPowerups();loadShowcase();setInterval(()=>{loadCounters();loadRecent()},15000);
</script>"""



AGENTVERSE_PROFILE = ("https://agentverse.ai/agents/details/"
                      "agent1qv7wk4493874wk87qzw4ep5thwf63jn3324tqyzyym99t389vdg66kjfkfq/profile")
# Demo video: a YouTube link in DEMO_VIDEO_URL (or DEFAULT_DEMO_VIDEO) wins; otherwise the mp4 in static/demo/.
DEFAULT_DEMO_VIDEO = ""


def _youtube_id(url: str) -> str:
    m = re.search(r"(?:youtu\.be/|[?&]v=|/(?:embed|shorts|live)/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else ""


def _demo_video() -> str:
    vid = _youtube_id(os.environ.get("DEMO_VIDEO_URL", DEFAULT_DEMO_VIDEO))
    player = (f'<iframe src="https://www.youtube-nocookie.com/embed/{vid}?rel=0" title="SafeLink demo video" loading="lazy" '
              'allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe>'
              if vid else
              '<video controls playsinline preload="none" poster="/static/demo/safelink-demo-poster.jpg">'
              '<source src="/static/demo/safelink-demo.mp4" type="video/mp4"></video>')
    return ('<section class="block" id="demo"><div class="sechead"><div><div class="eyebrow">Demo</div>'
            '<h2>See it catch a <em>scam</em></h2></div>'
            '<p>Real checks on the live site: a phishing link opened in a Luxor VM, the verdict, and the same answer on ASI:One.</p></div>'
            f'<div class="demo-frame">{player}</div></section>')


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    _count_visit(request, "home")
    return _shell("Check a suspicious link without opening it", HOME.replace("<!--DEMO_VIDEO-->", _demo_video(), 1))
