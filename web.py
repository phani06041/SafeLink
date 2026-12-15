"""SafeLink website + JSON API (day-1 skeleton: health, Luxor self-test, landing page)."""

from __future__ import annotations

import base64
import os
import threading
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response

from safelink import sandbox, store

app = FastAPI(title="SafeLink")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
_STARTED = time.time()
SELFTEST_COOLDOWN_S = 120
_last_selftest_trigger = 0.0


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


@app.get("/api/luxor/selftest.jpg")
def selftest_screenshot():
    b64 = store.get("luxor_last_screenshot")
    if not b64:
        return JSONResponse({"error": "no screenshot yet"}, status_code=404)
    return Response(base64.b64decode(b64), media_type="image/jpeg")


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SafeLink · Check a suspicious link without opening it</title>
<style>body{font-family:system-ui,sans-serif;max-width:640px;margin:48px auto;padding:0 20px;line-height:1.5;color:#1d2430}
h1{font-size:2rem;margin-bottom:.2em}.muted{color:#5b6472}code{background:#f1f3f6;padding:2px 6px;border-radius:4px}
a.btn{display:inline-block;background:#c62828;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none}</style>
</head><body>
<h1>🛡️ SafeLink</h1>
<p><b>Got a suspicious link? Don't open it. Send it here.</b></p>
<p>SafeLink opens the link inside a throw-away cloud computer (Luxor), follows every redirect,
takes a screenshot and tells you if the page is trying to steal your OTP, card number or UPI PIN.</p>
<p class="muted">The full checker is being built this week. Proof that the cloud browser runs:
<a href="/api/luxor/selftest">latest Luxor self-test</a> · <a href="/api/luxor/selftest.jpg">its screenshot</a>.</p>
</body></html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE
