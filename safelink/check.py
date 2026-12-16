"""The link check: message in -> verdict, reasons, redirect chain, screenshot. Hard time budget."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
import os
import time

from . import feeds, fetchlite, rdap, rules, sandbox, store
from .urls import (RefusedURL, display_url, extract_urls, host_of, normalise, registered_domain,
                   resolves_public, strip_tracking)

LOGGER = logging.getLogger("safelink.check")
CACHE_S = 6 * 3600
DEFAULT_BUDGET_S = float(os.getenv("CHECK_BUDGET_SECONDS", "14"))


def _salt() -> bytes:
    return (os.getenv("SAFELINK_SALT") or "dev-salt").encode()


def reporter_id(channel: str, raw_id: str) -> str:
    """Salted hash of who asked. The raw sender id is never stored."""
    return "r_" + hmac.new(_salt(), f"{channel}:{raw_id}".encode(), "sha256").hexdigest()[:20]


def url_hash(url: str) -> str:
    return hmac.new(_salt(), url.encode(), hashlib.sha256).hexdigest()


def public_base() -> str:
    return (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")


def _public(row: dict) -> dict:
    """What anyone may see: no full URL, no query string, no reporter."""
    res = row.get("result") or {}
    base = public_base()
    return {
        "id": row["id"], "ref": f"SL-{row['id']}", "status": row["status"], "verdict": row.get("verdict"),
        "score": row.get("score"), "domain": row.get("display"), "final_domain": row.get("final_display"),
        "brand": row.get("brand"), "reasons": res.get("reasons", []), "chain": res.get("chain", []),
        "real_site": res.get("real_site"), "title": res.get("title"), "seconds": res.get("seconds"),
        "opened": res.get("opened"), "note": res.get("note"), "checked_at": row.get("created"),
        "screenshot_url": f"{base}/c/{row['id']}/shot.jpg" if row.get("screenshot") else None,
        "report_url": f"{base}/c/{row['id']}",
        "isolated_vm": res.get("isolated_vm"),
        "sandbox_session": res.get("sandbox_session"), "timings": res.get("timings"),
        "channel": row.get("channel"),
    }


def public_view(row: dict | None) -> dict | None:
    return _public(row) if row else None


def text_only(text: str) -> dict:
    a = rules.score_text_only(text)
    v = rules.SCAM if a.score >= 50 else rules.SUSPICIOUS if a.score >= 25 else rules.SAFE
    return {"kind": "text", "verdict": v, "score": a.score, "reasons": [f.reason for f in a.findings],
            "brand": a.brand}


async def _probe(url: str, budget_s: float) -> dict | None:
    if not sandbox.ready():
        # Backup: follow redirects and read the HTML from our server, never running the page's code.
        try:
            return await asyncio.wait_for(fetchlite.lite_probe(url, budget_s=budget_s - 1.0), timeout=budget_s)
        except asyncio.TimeoutError:
            return {"error": "page took too long", "timed_out": True, "lite": True}
    loop = asyncio.get_running_loop()
    browse_ms = int(max(3.0, min(8.0, budget_s - 5.0)) * 1000)
    try:
        return await asyncio.wait_for(loop.run_in_executor(None, lambda: sandbox.probe(url, budget_ms=browse_ms)),
                                      timeout=budget_s)
    except asyncio.TimeoutError:
        return {"error": "page took too long", "timed_out": True}
    except Exception as exc:
        LOGGER.warning("probe failed: %s: %s", type(exc).__name__, exc)
        return {"error": f"{type(exc).__name__}"}


async def check_message(text: str, *, reporter: str, channel: str, budget_s: float | None = None,
                        created: dict | None = None) -> dict:
    """Returns {"kind": "link"|"text"|"refused"|"none", ...}. Never raises for bad input."""
    started = time.perf_counter()
    budget = budget_s or DEFAULT_BUDGET_S
    raw = extract_urls(text)
    if not raw:
        if len((text or "").strip()) < 12:
            return {"kind": "none"}
        return text_only(text)
    try:
        url = strip_tracking(normalise(raw[0]))
    except RefusedURL as exc:
        return {"kind": "refused", "message": str(exc)}
    host = host_of(url)
    loop = asyncio.get_running_loop()
    public = await loop.run_in_executor(None, resolves_public, host)
    if public is False:
        return {"kind": "refused", "message": "That link points at a private network address."}

    h = url_hash(url)
    cached = store.recent_for_hash(h, CACHE_S)
    if cached:
        view = _public(cached)
        view["cached"] = True
        view["kind"] = "link"
        view["others"] = raw[1:]
        return view

    check_id = store.new_check(h, display_url(url), reporter, channel)
    if created is not None:
        created["id"] = check_id
    reg = registered_domain(host)
    probe_task = asyncio.create_task(_probe(url, budget - 0.5)) if public else None
    age_task = asyncio.create_task(rdap.domain_age_days(reg))
    feed_task = asyncio.create_task(asyncio.wait_for(feeds.warm(), timeout=4))
    probe = await probe_task if probe_task else None
    age = await age_task
    try:
        await feed_task
    except Exception:
        pass

    final_url = (probe or {}).get("final_url") or url
    final_host = host_of(final_url) or host
    final_reg = registered_domain(final_host)
    if final_reg != reg:
        left = budget - (time.perf_counter() - started)
        age = await rdap.domain_age_days(final_reg, timeout=max(0.5, min(2.5, left - 0.3))) if left > 1 else None

    lite = bool(probe and probe.get("lite"))
    opened = bool(probe and (probe.get("screenshot") or (lite and "text" in probe and not probe.get("error"))))
    a = rules.score_url(host, final_host, probe, age, message_text=text)
    listed = feeds.lookup(url, final_url)
    if listed:
        a.add(60, "listed as a known phishing site (OpenPhish)" if listed == "url"
              else "this website is on a known phishing list (OpenPhish)", "feed")
    note = None
    if public is None:
        note = "This address doesn't exist (any more), so there was nothing to open."
    elif probe is None:
        note = "The cloud browser is offline right now, so I checked the address only."
    elif lite and opened:
        note = "Checked by reading the page safely from our server (no screenshot this time)."
    elif not opened:
        note = "The page didn't finish loading in time, so I checked what I could see."
        a.add(10, "page didn't load properly (scam pages often block checkers)", "noload")
    has_strong = any(f.key in ("lookalike", "young", "sensitive", "apk", "feed") for f in a.findings)
    v = rules.verdict(a.score, opened=opened, has_strong=has_strong)

    chain = []
    for hop in (probe or {}).get("hops") or []:
        d = display_url(hop.get("url", ""), keep_path=False)
        if d and (not chain or chain[-1]["domain"] != d):
            chain.append({"domain": d, "status": hop.get("status")})
    secs = round(time.perf_counter() - started, 1)
    result = {
        "reasons": [f.reason for f in sorted(a.findings, key=lambda f: -f.points)],
        "chain": chain, "real_site": a.official or None, "title": (probe or {}).get("title"),
        "seconds": secs, "opened": opened, "note": note, "age_days": age,
        "isolated_vm": bool(probe and probe.get("session_id")),
        "timings": (probe or {}).get("timings"),
        "sandbox_session": (probe or {}).get("session_id"),
    }
    store.finish_check(check_id, verdict=v, score=a.score, final_display=display_url(final_url, keep_path=False),
                       brand=a.brand, result=result, screenshot=(probe or {}).get("screenshot_b64"))
    view = _public(store.get_check(check_id))
    view["kind"] = "link"
    view["others"] = raw[1:]
    return view
