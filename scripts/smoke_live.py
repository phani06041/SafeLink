"""Live smoke test: sends the ASI:One starter prompts to the running SafeLink and checks the answers.

Runs from GitHub Actions 4 times a day (.github/workflows/live-smoke.yml), or by hand:
    python scripts/smoke_live.py https://safelink-bar6.onrender.com
Uses only the standard library. Exits 1 if any check fails, and writes a table to the job summary.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("SAFELINK_URL", "https://safelink-bar6.onrender.com")).rstrip("/")
UA = {"User-Agent": "safelink-smoke-test/1.0", "Content-Type": "application/json"}

# The three starter prompts shown on the @safelink profile (agent.STARTER_PROMPTS), plus a greeting and a known-good site.
PROMPTS = [
    ("Starter 1: parcel scam link", "Is this link safe? https://aramex.track-qp.com", ("SCAM", "SUSPICIOUS")),
    ("Starter 2: fake SBI KYC SMS",
     "Dear customer your SBI account will be blocked today. Update KYC now at https://sbi-kyc-update.top/login and enter OTP",
     ("SCAM", "SUSPICIOUS")),
    ("Starter 3: recent scams", "recent scams", ("Latest scams",)),
    ("Greeting", "@safelink hi", ("SafeLink",)),
    ("Known-good site", "https://www.flipkart.com", ("NO RED FLAGS",)),
]


def call(method: str, path: str, body: dict | None = None, timeout: float = 60) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def wake() -> tuple[bool, float]:
    """Render's free plan sleeps; give it up to 3 minutes to wake."""
    t0 = time.time()
    while time.time() - t0 < 180:
        try:
            code, h = call("GET", "/api/health", timeout=30)
            if code == 200:
                return True, time.time() - t0
        except Exception:
            pass
        time.sleep(5)
    return False, time.time() - t0


def main() -> int:
    rows, failed = [], 0
    ok, waited = wake()
    rows.append(("Site is up", "PASS" if ok else "FAIL", f"{waited:.0f} s to answer /api/health"))
    if not ok:
        failed += 1
    else:
        for name, text, expect in PROMPTS:
            t0 = time.time()
            try:
                code, r = call("POST", "/api/agent/try", {"text": text}, timeout=45)
                reply = (r.get("reply") or "") if code == 200 else f"HTTP {code}"
            except Exception as exc:
                reply = f"{type(exc).__name__}: {exc}"
            good = any(e in reply for e in expect)
            slow = time.time() - t0 > 15
            failed += 0 if good else 1
            first = reply.strip().splitlines()[0][:90] if reply.strip() else "(empty)"
            rows.append((name, ("PASS" if good else "FAIL") + (" (slow)" if good and slow else ""),
                         f"{time.time() - t0:.1f} s · {first}"))
        code, p = call("GET", "/api/powerups")
        lux = (p.get("luxor") or {}) if code == 200 else {}
        rows.append(("Luxor sandbox ready", "PASS" if lux.get("snapshot_ready") else "WARN",
                     f"{lux.get('checks', '?')} pages opened in Luxor VMs so far"))

    lines = ["| Check | Result | Detail |", "|---|---|---|"] + [f"| {a} | {b} | {c.replace('|', '/')} |" for a, b, c in rows]
    report = f"### SafeLink live smoke test · {BASE}\n\n" + "\n".join(lines) + "\n"
    print(report)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
