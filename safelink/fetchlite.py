"""Backup page check when the Luxor cloud browser is unavailable.

Follows redirects one hop at a time (checking every hop is a public address), reads at most
300 KB of the landing page's HTML and pulls out the same facts the browser probe collects.
It never runs the page's JavaScript, never submits anything and never saves downloads.
"""

from __future__ import annotations

import asyncio
import re
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

from .urls import RefusedURL, normalise, resolves_public

MAX_HOPS = 6
MAX_BYTES = 300_000
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0 Mobile Safari/537.36")
_META_REFRESH = re.compile(r"""<meta[^>]+http-equiv=["']?refresh["']?[^>]*content=["']?\s*\d+\s*;\s*url=([^"'>\s]+)""", re.I)
_JS_REDIRECT = re.compile(r"""(?:window\.|document\.)?location(?:\.href)?\s*=\s*["']([^"']{4,300})["']|location\.replace\(\s*["']([^"']{4,300})["']\s*\)""", re.I)
_APK_TYPES = ("application/vnd.android.package-archive",)


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.text: list[str] = []
        self.fields: list[dict] = []
        self.forms: list[str] = []
        self.labels: dict[str, str] = {}
        self._in: list[str] = []
        self._label_for: str | None = None
        self._label_buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in ("script", "style", "noscript", "title", "label"):
            self._in.append(tag)
        if tag == "label":
            self._label_for, self._label_buf = a.get("for"), []
        elif tag in ("input", "select", "textarea") and len(self.fields) < 40:
            typ = (a.get("type") or tag).lower()
            if typ not in ("hidden", "submit", "button", "image", "reset"):
                self.fields.append({"type": typ, "name": a.get("name", ""), "id": a.get("id", ""),
                                    "placeholder": a.get("placeholder", "") or a.get("aria-label", ""),
                                    "label": ""})
        elif tag == "form" and len(self.forms) < 10:
            self.forms.append(a.get("action", ""))

    def handle_endtag(self, tag):
        if self._in and self._in[-1] == tag:
            self._in.pop()
        if tag == "label" and self._label_for:
            self.labels[self._label_for] = " ".join(self._label_buf).strip()[:80]

    def handle_data(self, data):
        cur = self._in[-1] if self._in else None
        if cur == "title":
            self.title += data
        elif cur == "label":
            self._label_buf.append(data.strip())
            self.text.append(data)
        elif cur not in ("script", "style", "noscript"):
            self.text.append(data)

    def facts(self) -> dict:
        for f in self.fields:
            f["label"] = self.labels.get(f["id"], "")
        text = re.sub(r"\s+", " ", " ".join(self.text)).strip()
        return {"title": re.sub(r"\s+", " ", self.title).strip()[:200], "text": text[:3000],
                "fields": self.fields, "form_actions": [x for x in self.forms if x][:10]}


async def _public(host: str) -> bool | None:
    return await asyncio.get_running_loop().run_in_executor(None, resolves_public, host)


async def lite_probe(url: str, *, budget_s: float = 8.0) -> dict:
    """Same shape as the Luxor probe's output, with "lite": True and no screenshot."""
    started = time.perf_counter()
    out: dict = {"url": url, "hops": [], "download": None, "error": None, "screenshot": False, "lite": True}
    current = url
    body = b""
    try:
        async with httpx.AsyncClient(follow_redirects=False, timeout=httpx.Timeout(4.0, connect=3.0),
                                     headers={"User-Agent": UA, "Accept-Language": "en-IN,en;q=0.9"}) as client:
            for _ in range(MAX_HOPS):
                if time.perf_counter() - started > budget_s:
                    out["error"] = "page took too long"
                    break
                host = urlsplit(current).hostname or ""
                if await _public(host) is not True:
                    out["error"] = "a redirect pointed at an address that doesn't exist or isn't public"
                    break
                async with client.stream("GET", current) as resp:
                    out["hops"].append({"url": str(resp.url), "status": resp.status_code})
                    loc = resp.headers.get("location")
                    if resp.status_code in (301, 302, 303, 307, 308) and loc:
                        current = normalise(urljoin(current, loc))
                        continue
                    ctype = resp.headers.get("content-type", "").lower()
                    disp = resp.headers.get("content-disposition", "")
                    if any(t in ctype for t in _APK_TYPES) or "attachment" in disp.lower():
                        name = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', disp)
                        out["download"] = (name.group(1) if name else urlsplit(current).path.rsplit("/", 1)[-1]) or "file"
                        break
                    if "html" not in ctype and ctype:
                        break
                    body = b""
                    async for chunk in resp.aiter_bytes():
                        body += chunk
                        if len(body) >= MAX_BYTES:
                            break
                html = body.decode(errors="replace")
                nxt = _META_REFRESH.search(html) or _JS_REDIRECT.search(html[:20000])
                target = next((g for g in (nxt.groups() if nxt else ()) if g), None)
                if target and not target.lower().startswith(("javascript:", "#")):
                    try:
                        current = normalise(urljoin(current, target))
                        continue
                    except RefusedURL:
                        pass
                break
    except RefusedURL as exc:
        out["error"] = str(exc)
    except Exception as exc:
        out["error"] = type(exc).__name__
    out["final_url"] = current
    if body:
        page = _Page()
        try:
            page.feed(body.decode(errors="replace"))
        except Exception:
            pass
        out.update(page.facts())
    out["vm_ms"] = int((time.perf_counter() - started) * 1000)
    return out
