"""Find links in a message, normalise them and refuse anything we must never open."""

from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

MAX_URLS = 2
# Two-part public suffixes common in India and nearby (enough for display + lookalike checks).
_TWO_PART = {"co.in", "net.in", "org.in", "gov.in", "nic.in", "ac.in", "edu.in", "res.in", "gen.in", "firm.in",
             "ind.in", "co.uk", "org.uk", "com.au", "co.nz", "com.sg", "com.my", "co.za", "com.br"}
_TRACKING = re.compile(r"^(utm_|fbclid$|gclid$|mc_eid$|igshid$|si$)", re.I)

# Scheme optional; also catches defanged hxxp(s):// and [.] forms people forward.
_URL_RE = re.compile(
    r"""(?ix)
    (?:(?:h(?:tt|xx)ps?)://|www\.)[^\s<>"'`]+                  # with scheme or www.
    |
    \b(?:[a-z0-9-]+(?:\.|\[\.\]))+[a-z]{2,24}(?:/[^\s<>"'`]*)?   # bare domain(/path)
    """
)
_TRAIL = ".,;:!?)]}'\"…"


class RefusedURL(ValueError):
    """A link we will not open (wrong scheme, local network, malformed)."""


def _refang(s: str) -> str:
    s = re.sub(r"(?i)^hxxp", "http", s)
    return s.replace("[.]", ".").replace("(.)", ".")


def extract_urls(text: str) -> list[str]:
    """Return up to MAX_URLS candidate links, in order, deduplicated (raw, not yet validated)."""
    out: list[str] = []
    text = text or ""
    for m in _URL_RE.finditer(text):
        if m.start() > 0 and text[m.start() - 1] in "@./":
            continue  # tail of an email address or of a longer token
        raw = _refang(m.group(0)).rstrip(_TRAIL)
        if "@" in raw.split("/")[0]:  # an email address, not a link
            continue
        host = re.sub(r"(?i)^https?://", "", raw).split("/")[0].split(":")[0]
        if "." not in host or host.replace(".", "").isdigit() and not raw.lower().startswith("http"):
            continue
        tld = host.rsplit(".", 1)[-1].lower()
        if not raw.lower().startswith(("http", "www.")) and (tld.isdigit() or tld in {"txt", "pdf", "jpg", "png"}):
            continue
        if raw not in out:
            out.append(raw)
        if len(out) >= MAX_URLS:
            break
    return out


def normalise(raw: str) -> str:
    """Add a scheme, lowercase the host, drop the fragment. Raises RefusedURL for unsafe targets."""
    raw = _refang(raw.strip())
    if not re.match(r"(?i)^[a-z][a-z0-9+.-]*://", raw):
        raw = "https://" + raw
    parts = urlsplit(raw)
    if parts.scheme.lower() not in ("http", "https"):
        raise RefusedURL(f"I only open http(s) links, not {parts.scheme}: links.")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host or " " in host:
        raise RefusedURL("That doesn't look like a web address.")
    if host == "localhost" or host.endswith((".local", ".internal", ".localhost")):
        raise RefusedURL("That link points at a private computer, not a public website.")
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip = None  # a name, not an IP
    if ip is not None and not ip.is_global:
        raise RefusedURL("That link points at a private network address.")
    netloc = host + (f":{parts.port}" if parts.port and parts.port not in (80, 443) else "")
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


def resolves_public(host: str) -> bool | None:
    """True if every DNS answer is public, False if any is private, None if it doesn't resolve."""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return None
    for info in infos:
        try:
            if not ipaddress.ip_address(info[4][0]).is_global:
                return False
        except ValueError:
            return False
    return True


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def registered_domain(host: str) -> str:
    """sbi-kyc.verify.xyz -> verify.xyz; onlinesbi.sbi -> onlinesbi.sbi; a.b.gov.in -> b.gov.in."""
    labels = [p for p in host.lower().strip(".").split(".") if p]
    if len(labels) <= 2:
        return ".".join(labels)
    if ".".join(labels[-2:]) in _TWO_PART:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def display_url(url: str, *, keep_path: bool = True) -> str:
    """Public-safe form: host (+ path), never query strings or fragments (they can hold personal tokens)."""
    parts = urlsplit(url)
    path = parts.path if keep_path and parts.path not in ("", "/") else ""
    if len(path) > 40:
        path = path[:18] + "…" + path[-18:]
    return (parts.hostname or "") + path


def strip_tracking(url: str) -> str:
    parts = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not _TRACKING.match(k)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), ""))
