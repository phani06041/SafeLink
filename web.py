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
    return store.stats(min(max(days, 1), 30))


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


@app.get("/c/{check_id}", response_class=HTMLResponse)
def check_page(check_id: int):
    r = check.public_view(store.get_check(check_id))
    if not r:
        return HTMLResponse(_shell("Not found", "<p>No such check.</p>"), status_code=404)
    if r["status"] != "done":
        return HTMLResponse(_shell("Checking…", "<p>Still checking. Refresh in a few seconds.</p>"))
    v = r["verdict"]
    cls = {"SCAM": "scam", "SUSPICIOUS": "sus", "NO RED FLAGS": "ok"}.get(v, "unk")
    reasons = "".join(f"<li>{_esc(x)}</li>" for x in r["reasons"]) or "<li>No red flags found.</li>"
    chain = " → ".join(_esc(c["domain"]) for c in r["chain"])
    shot = f'<img class="shot" src="/c/{r["id"]}/shot.jpg" alt="screenshot of the page">' if r["screenshot_url"] else ""
    body = f"""
<div class="verdict {cls}">{_esc(v)}</div>
<p class="dom">{_esc(r['domain'])}{(' → <b>' + _esc(r['final_domain']) + '</b>') if r['final_domain'] else ''}</p>
{shot}
<h3>Why</h3><ul>{reasons}</ul>
{('<p><b>Real site:</b> ' + _esc(r['real_site']) + '</p>') if r['real_site'] else ''}
{('<p><b>Path:</b> ' + chain + '</p>') if len(r['chain']) > 1 else ''}
{('<p class="muted">' + _esc(r['note']) + '</p>') if r['note'] else ''}
<p><b>If you already entered details:</b> call your bank, then <b>1930</b> or report at
<a href="https://cybercrime.gov.in">cybercrime.gov.in</a>.</p>
<p><a class="btn" href="https://wa.me/?text={quote('⚠️ SafeLink says ' + v + ': ' + str(r['domain']) + ' - ' + str(r['report_url']))}">Warn my family on WhatsApp</a></p>
<p class="muted">{_esc(r['ref'])} · {'opened in an isolated Luxor cloud browser' if r['isolated_vm'] else 'page read safely from our server, no screenshot' if r['opened'] else 'address checks only'} · {_esc(r['seconds'])} s</p>"""
    return HTMLResponse(_shell(f"{v} · {r['domain']}", body, og_image=r["screenshot_url"]))


CSS = """body{font-family:system-ui,-apple-system,sans-serif;max-width:680px;margin:32px auto;padding:0 18px;line-height:1.5;color:#1d2430;background:#fbfaf7}
h1{font-size:2rem;margin:.2em 0}a{color:#b71c1c}.muted{color:#5b6472;font-size:.9rem}
.verdict{display:inline-block;font-weight:800;font-size:1.4rem;padding:6px 14px;border-radius:10px;color:#fff;background:#6b7280}
.scam{background:#c62828}.sus{background:#e08a00}.ok{background:#2e7d32}.dom{font-size:1.1rem;word-break:break-all}
.shot{width:100%;max-width:390px;border:1px solid #ddd;border-radius:12px;display:block;margin:12px 0}
.btn{display:inline-block;background:#1f7a3f;color:#fff!important;padding:10px 16px;border-radius:8px;text-decoration:none}
form{display:flex;gap:8px;margin:18px 0}input{flex:1;font-size:1rem;padding:12px;border:2px solid #1d2430;border-radius:10px}
button{font-size:1rem;padding:12px 18px;border:0;border-radius:10px;background:#c62828;color:#fff;font-weight:700;cursor:pointer}
.samples button{background:#eee;color:#1d2430;font-weight:500;padding:6px 10px;margin:4px 4px 0 0;font-size:.9rem}
#out{margin-top:16px}.row{padding:8px 0;border-bottom:1px solid #eee}"""


def _shell(title: str, body: str, og_image: str | None = None) -> str:
    og = f'<meta property="og:image" content="{_esc(og_image)}">' if og_image else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_esc(title)} · SafeLink</title>
<meta property="og:title" content="{_esc(title)} · SafeLink">{og}<style>{CSS}</style></head>
<body><p><a href="/">🛡️ SafeLink</a></p>{body}</body></html>"""


HOME = r"""
<h1>🛡️ SafeLink</h1>
<p><b>Got a suspicious link? Don't open it. Paste it here.</b></p>
<p>SafeLink opens the link inside a throw-away cloud computer (a Luxor sandbox running real Chromium), follows every
redirect, takes a screenshot and tells you if the page is trying to steal your OTP, card number, UPI PIN or Aadhaar.</p>
<form id="f"><input id="u" placeholder="Paste a link or the whole SMS" autocomplete="off"><button>Check</button></form>
<div class="samples">Try: <button data-u="https://example.com">example.com</button>
<button data-u="Dear customer your SBI account will be blocked today. Update KYC now, call 9876543210">a scam SMS</button></div>
<div id="out"></div>
<p>Also on ASI:One: <a href="https://asi1.ai/ai/safelink">asi1.ai/ai/safelink</a></p>
<h3>Recent scams people checked</h3><div id="recent" class="muted">Loading…</div>
<h3>How it works</h3>
<p class="muted">Your phone never opens the link. A fresh Luxor VM opens it read-only (never types, clicks or downloads), then is
destroyed. We also check the domain's age and whether it imitates a real brand. Public pages show only the domain, verdict and
screenshot, never the full link. <a href="https://github.com/phani06041/SafeLink">Source code</a></p>
<script>
const out=document.getElementById('out');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function show(r){
  if(r.kind==='text'){out.innerHTML=`<div class="verdict ${r.verdict==='SCAM'?'scam':r.verdict==='SUSPICIOUS'?'sus':'ok'}">${esc(r.verdict)}</div><p>${esc((r.reasons||[]).join(' · ')||'No scam signs in the text.')}</p><p class="muted">No link found in the text.</p>`;return}
  const cls={SCAM:'scam',SUSPICIOUS:'sus','NO RED FLAGS':'ok'}[r.verdict]||'unk';
  out.innerHTML=`<div class="verdict ${cls}">${esc(r.verdict)}</div><p class="dom">${esc(r.domain)}${r.final_domain?' → <b>'+esc(r.final_domain)+'</b>':''}</p>`+
   (r.screenshot_url?`<img class="shot" src="${esc(r.screenshot_url.replace(/^https?:\/\/[^/]+/,''))}">`:'')+
   `<ul>${(r.reasons||[]).map(x=>'<li>'+esc(x)+'</li>').join('')||'<li>No red flags found.</li>'}</ul>`+
   (r.note?`<p class="muted">${esc(r.note)}</p>`:'')+`<p><a href="/c/${r.id}">Full report</a> · <span class="muted">${esc(r.ref)} · ${esc(r.seconds)} s</span></p>`;
}
async function poll(id,t0){
  const r=await (await fetch('/api/checks/'+id)).json();
  if(r.status==='done')return show(r);
  if(Date.now()-t0>25000){out.innerHTML='<p>Taking too long. Treat the link as unsafe and try again.</p>';return}
  setTimeout(()=>poll(id,t0),1200);
}
async function go(u){
  out.innerHTML='<p>Opening it in an isolated cloud browser… (about 10–15 s)</p>';
  const res=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:u})});
  const r=await res.json();
  if(!res.ok){out.innerHTML='<p>'+esc(r.error||'Something went wrong')+'</p>';return}
  if(r.status==='checking')return poll(r.id,Date.now());
  show(r);
}
document.getElementById('f').onsubmit=e=>{e.preventDefault();const u=document.getElementById('u').value.trim();if(u)go(u)};
document.querySelectorAll('.samples button').forEach(b=>b.onclick=()=>{document.getElementById('u').value=b.dataset.u;go(b.dataset.u)});
fetch('/api/checks?limit=6&verdict=SCAM,SUSPICIOUS').then(r=>r.json()).then(d=>{
  const el=document.getElementById('recent');
  el.innerHTML=d.checks.length?d.checks.map(c=>`<div class="row"><b>${esc(c.verdict)}</b> · ${esc(c.domain)}${c.brand?' (pretends to be '+esc(c.brand)+')':''} · <a href="/c/${c.id}">report</a></div>`).join(''):'None yet.'});
</script>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return _shell("Check a suspicious link without opening it", HOME)
