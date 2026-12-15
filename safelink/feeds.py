"""Known-phishing lookup: OpenPhish public feed (non-commercial use, refreshed every 12 h upstream)."""

from __future__ import annotations

import asyncio
import logging
import time

import httpx

from .urls import host_of, registered_domain

LOGGER = logging.getLogger("safelink.feeds")
FEED_URL = "https://raw.githubusercontent.com/openphish/public_feed/main/feed.txt"
REFRESH_S = 3 * 3600
# Shared platforms: one bad page there says nothing about the rest of the site.
_SHARED = {"google.com", "github.io", "githubusercontent.com", "web.app", "firebaseapp.com", "vercel.app",
           "netlify.app", "pages.dev", "workers.dev", "weebly.com", "wixsite.com", "blogspot.com", "glitch.me",
           "000webhostapp.com", "onrender.com", "herokuapp.com", "ngrok-free.app", "ngrok.io", "ngrok.app",
           "square.site", "webflow.io", "framer.app", "gitbook.io", "notion.site", "canva.site", "dropbox.com",
           "amazonaws.com", "cloudfront.net", "azurewebsites.net", "windows.net", "ipfs.io", "r2.dev", "replit.app"}

_urls: set[str] = set()
_hosts: set[str] = set()
_loaded = 0.0
_lock = asyncio.Lock()


def _key(url: str) -> str:
    return url.strip().lower().split("#")[0].rstrip("/")


async def _refresh() -> None:
    global _urls, _hosts, _loaded
    try:
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
            r = await client.get(FEED_URL)
        if r.status_code == 200:
            lines = [ln.strip() for ln in r.text.splitlines() if ln.strip().startswith("http")]
            _urls = {_key(u) for u in lines}
            _hosts = {h for h in (host_of(u) for u in lines)
                      if h and registered_domain(h) not in _SHARED and h not in _SHARED}
            LOGGER.info("OpenPhish feed: %d urls, %d hosts", len(_urls), len(_hosts))
    except Exception as exc:
        LOGGER.info("OpenPhish feed refresh failed: %s", type(exc).__name__)
    _loaded = time.time()  # also after failure, so we retry later instead of on every check


async def warm() -> None:
    async with _lock:
        if time.time() - _loaded > REFRESH_S:
            await _refresh()


def lookup(*urls: str) -> str | None:
    """'url' when the exact link is listed, 'host' when its site is listed, else None."""
    for u in urls:
        if u and _key(u) in _urls:
            return "url"
    for u in urls:
        h = host_of(u) if u else ""
        if h and h in _hosts:
            return "host"
    return None
