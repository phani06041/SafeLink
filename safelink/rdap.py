"""Domain age from RDAP (public registry data, no key). Never blocks a check for long."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

import httpx

LOGGER = logging.getLogger("safelink.rdap")
_cache: dict[str, tuple[float, int | None]] = {}


async def domain_age_days(domain: str, *, timeout: float = 3.0) -> int | None:
    """Days since registration, or None if unknown (no RDAP for that TLD, slow, or not found)."""
    hit = _cache.get(domain)
    if hit and time.time() - hit[0] < 86400:
        return hit[1]
    age = None
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True,
                                     headers={"Accept": "application/rdap+json"}) as client:
            r = await client.get(f"https://rdap.org/domain/{domain}")
        if r.status_code == 200:
            for ev in r.json().get("events", []):
                if ev.get("eventAction") == "registration" and ev.get("eventDate"):
                    born = datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00"))
                    age = max(0, (datetime.now(timezone.utc) - born).days)
                    break
    except Exception as exc:
        LOGGER.info("rdap %s: %s", domain, type(exc).__name__)
    _cache[domain] = (time.time(), age)
    return age
