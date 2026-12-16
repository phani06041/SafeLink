"""Luxor sandbox wrapper: every link is opened in a throw-away cloud VM, never on our server.

- build_snapshot(): one-time. Fresh Ubuntu VM -> install Playwright + Chromium -> snapshot.
  The snapshot id is saved in the store so later checks start with Chromium ready.
- probe(url): VM from that snapshot -> run PROBE_SCRIPT (navigate read-only, record the
  redirect chain, collect page facts, screenshot) -> read results -> always terminate.
- selftest(): timed run that proves a real VM did real work (used for the Luxor spike).

LUXOR_API_KEY is read from the environment by the SDK; it never leaves the server.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import threading
import time

from . import store

LOGGER = logging.getLogger("safelink.sandbox")
HOME = "/home/tenki"  # files must live under the session home (the SDK can't read /tmp)
VENV = f"{HOME}/pw"
SNAPSHOT_KEY = "luxor_chromium_snapshot"
SELFTEST_KEY = "luxor_last_selftest"
VM_MAX_SECONDS = 120  # backup teardown if our own close() never runs

_job_lock = threading.Lock()
_job = {"name": None, "started": None}

# Runs INSIDE the VM. Read-only: never types, clicks, submits or keeps downloads.
PROBE_SCRIPT = r'''
import json, sys, time
from playwright.sync_api import sync_playwright

url = sys.argv[1]
budget_ms = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
out = {"url": url, "hops": [], "download": None, "error": None}
FIELD_JS = """() => [...document.querySelectorAll('input,select,textarea')].slice(0, 40).map(e => {
  const lab = (e.labels && e.labels[0] && e.labels[0].innerText) || '';
  return {type: e.type || e.tagName.toLowerCase(), name: e.name || '', id: e.id || '',
          placeholder: e.placeholder || '', label: lab.slice(0, 80)};
})"""
FORM_JS = "() => [...document.forms].map(f => f.action).filter(Boolean).slice(0, 10)"
t0 = time.time()
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--disable-gpu"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 780}, device_scale_factor=2, is_mobile=True, has_touch=True,
        accept_downloads=False,
        user_agent=("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"))
    page = ctx.new_page()
    def on_response(r):
        if r.request.is_navigation_request() and r.request.frame == page.main_frame:
            out["hops"].append({"url": r.url, "status": r.status})
    page.on("response", on_response)
    page.on("download", lambda d: out.__setitem__("download", d.suggested_filename))
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=budget_ms)
    except Exception as e:
        out["error"] = type(e).__name__ + ": " + str(e)[:200]
    # Give the page time to paint before the screenshot: wait for 'load', then until it shows text or images.
    deadline = t0 + budget_ms / 1000.0
    try:
        page.wait_for_load_state("load", timeout=max(300, min(2000, int((deadline - time.time() - 1.5) * 1000))))
    except Exception:
        pass
    painted = "() => !!document.body && (document.body.innerText.trim().length > 20 || document.images.length > 0)"
    paint_until = min(deadline - 1.2, time.time() + 1.5)
    while time.time() < paint_until:
        try:
            if page.evaluate(painted):
                break
        except Exception:
            pass
        page.wait_for_timeout(300)
    page.wait_for_timeout(500)
    try:
        out["final_url"] = page.url
        out["title"] = page.title()[:200]
        out["text"] = page.inner_text("body", timeout=1500)[:3000]
        out["fields"] = page.evaluate(FIELD_JS)
        out["form_actions"] = page.evaluate(FORM_JS)
        page.screenshot(path="/home/tenki/shot.jpg", type="jpeg", quality=60)
        out["screenshot"] = True
    except Exception as e:
        out["screenshot"] = False
        out["error"] = out["error"] or (type(e).__name__ + ": " + str(e)[:200])
    browser.close()
out["vm_ms"] = int((time.time() - t0) * 1000)
print(json.dumps(out))
'''

_APT = ("export DEBIAN_FRONTEND=noninteractive; "
        "printf 'Acquire::Retries \"8\";\\nAcquire::http::Timeout \"30\";\\n' > /etc/apt/apt.conf.d/80safelink; ")
INSTALL_STEPS = [
    ("root", _APT + "apt-get update -qq && apt-get install -y -qq python3-venv"),
    (None, f"python3 -m venv {VENV} && {VENV}/bin/pip install -q playwright"),
    # Ubuntu's mirror sometimes refuses a few packages (seen: 403): refresh the index and retry.
    ("root", _APT + "for i in 1 2 3 4; do apt-get update -qq; "
             f"{VENV}/bin/playwright install-deps chromium && exit 0; "
             "[ $i -ge 2 ] && sed -i -e 's|http://archive.ubuntu.com|https://mirrors.edge.kernel.org|g' "
             "-e 's|http://security.ubuntu.com|https://mirrors.edge.kernel.org|g' "
             "/etc/apt/sources.list.d/*.sources /etc/apt/sources.list 2>/dev/null; sleep $((i*5)); done; exit 1"),
    (None, f"{VENV}/bin/playwright install chromium"),
]


def configured() -> bool:
    return bool(os.getenv("LUXOR_API_KEY", "").strip())


def ready() -> bool:
    """Key set and the Chromium snapshot exists, so a check can open pages."""
    return configured() and bool(snapshot_id())


def snapshot_id() -> str | None:
    snap = store.get(SNAPSHOT_KEY)
    return snap.get("id") if snap else None


def busy() -> dict | None:
    return dict(_job) if _job["name"] else None


def _create(**kw):
    from luxor_ai import Sandbox

    return Sandbox.create(name=f"safelink-{int(time.time())}", max_duration=VM_MAX_SECONDS, **kw)


def build_snapshot() -> dict:
    """One-time: Ubuntu VM + Playwright Chromium, saved as a snapshot. Takes a few minutes."""
    from luxor_ai import Sandbox

    started = time.time()
    log = []
    sb = Sandbox.create(name="safelink-chromium-build", max_duration=1800)
    try:
        for user, cmd in INSTALL_STEPS:
            t = time.time()
            res = sb.exec("bash", "-lc", cmd, user=user, timeout=900, max_output_bytes=20000)
            log.append({"cmd": cmd.split("&&")[-1].strip()[:80], "ok": res.ok, "s": round(time.time() - t, 1),
                        "err": (res.stderr + res.stdout).decode(errors="replace")[-900:] if not res.ok else ""})
            if not res.ok:
                raise RuntimeError(f"install step failed: {log[-1]}")
        sb.fs.write_text(f"{HOME}/probe.py", PROBE_SCRIPT)
        snap = sb.snapshot(name="safelink-chromium", timeout=900)
        result = {"id": snap.id, "built_at": time.time(), "build_s": round(time.time() - started, 1),
                  "expires_at": snap.expires_at.isoformat() if getattr(snap, "expires_at", None) else None,
                  "steps": log}
        store.put(SNAPSHOT_KEY, result)
        return result
    finally:
        sb.close()


def probe(url: str, *, budget_ms: int = 8000) -> dict:
    """Open url in a fresh VM from the Chromium snapshot. Always tears the VM down."""
    snap = snapshot_id()
    if not snap:
        raise RuntimeError("no Chromium snapshot yet: run the Luxor self-test first")
    timings = {}
    t = time.time()
    sb = _create(snapshot_id=snap)
    timings["create_s"] = round(time.time() - t, 2)
    try:
        t = time.time()
        sb.fs.write_text(f"{HOME}/probe.py", PROBE_SCRIPT)  # always the current script, even on an older snapshot
        res = sb.exec(f"{VENV}/bin/python", f"{HOME}/probe.py", url, str(budget_ms),
                      timeout=budget_ms / 1000 + 12, max_output_bytes=200000)
        timings["exec_s"] = round(time.time() - t, 2)
        lines = [ln for ln in res.stdout_text.splitlines() if ln.startswith("{")]
        data = json.loads(lines[-1]) if lines else {"error": res.stderr.decode(errors="replace")[-300:]}
        if data.get("screenshot"):
            t = time.time()
            data["screenshot_b64"] = base64.b64encode(sb.fs.read_bytes(f"{HOME}/shot.jpg")).decode()
            timings["read_s"] = round(time.time() - t, 2)
        data["session_id"] = sb.id
    finally:
        t = time.time()
        try:
            sb.close()
        except Exception as exc:
            LOGGER.warning("teardown failed (max_duration will reap it): %s", type(exc).__name__)
        timings["close_s"] = round(time.time() - t, 2)
    data["timings"] = timings
    return data


def selftest(url: str = "https://example.com") -> dict:
    """Spike: build the snapshot if missing, then time one real probe. Single-flight."""
    if not _job_lock.acquire(blocking=False):
        return {"status": "busy", **(busy() or {})}
    try:
        out = {"started": time.time()}
        if not snapshot_id():
            _job.update(name="building Chromium snapshot (one time, a few minutes)", started=time.time())
            out["snapshot"] = build_snapshot()
        _job.update(name=f"probing {url}", started=time.time())
        t = time.time()
        res = probe(url)
        out["total_s"] = round(time.time() - t, 2)
        out["probe"] = {k: v for k, v in res.items() if k not in ("screenshot_b64", "text")}
        out["screenshot_bytes"] = len(base64.b64decode(res.get("screenshot_b64", "") or ""))
        out["status"] = "ok"
        if res.get("screenshot_b64"):
            store.put("luxor_last_screenshot", res["screenshot_b64"])
    except Exception as exc:
        LOGGER.exception("selftest failed")
        out["status"] = "error"
        out["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
    finally:
        _job.update(name=None, started=None)
        _job_lock.release()
    out["finished"] = time.time()
    store.put(SELFTEST_KEY, out)
    return out


INSPECT_KEY = "luxor_last_inspect"
INSPECT_CMD = ("set +e; cat /etc/os-release | head -2; whoami; echo HOME=$HOME; "
               "for b in chromium chromium-browser google-chrome google-chrome-stable chrome headless_shell node python3 pip3; "
               "do printf '%s: ' $b; command -v $b || echo -; done; "
               "ls -d ~/.cache/ms-playwright/* /ms-playwright/* /opt/* 2>/dev/null | head -20; "
               "python3 -c 'import playwright; print(\"py-playwright ok\")' 2>&1 | tail -1; "
               "for u in http://archive.ubuntu.com/ubuntu/ https://mirrors.edge.kernel.org/ubuntu/ "
               "https://cdn.playwright.dev/ https://playwright.download.prss.microsoft.com/ https://example.com/ "
               "https://www.google.com/ https://bit.ly/ https://pypi.org/simple/ https://dl.google.com/; "
               "do printf '%s -> ' $u; timeout 6 curl -s -o /dev/null -w '%{http_code}\\n' $u || echo fail; done")


def inspect_image(image: str | None) -> dict:
    """Diagnostics: what a Luxor image has (browsers, python, playwright) and which mirrors answer."""
    if not _job_lock.acquire(blocking=False):
        return {"status": "busy", **(busy() or {})}
    out: dict = {"image": image or "(default)", "started": time.time()}
    try:
        _job.update(name=f"inspecting image {image or 'default'}", started=time.time())
        t = time.time()
        kw = {"image": image} if image else {}
        sb = _create(**kw)
        out["create_s"] = round(time.time() - t, 2)
        out["session_id"] = sb.id
        try:
            out["network_mode"] = str(getattr(sb, "network_mode", "?"))
            out["network_restriction_reason"] = str(getattr(sb, "network_restriction_reason", "?"))
            out["egress"] = repr(getattr(sb, "egress", None))[:600]
        except Exception as exc:
            out["egress_err"] = type(exc).__name__
        try:
            res = sb.exec("bash", "-lc", INSPECT_CMD, timeout=60, max_output_bytes=20000)
            out["output"] = (res.stdout + res.stderr).decode(errors="replace")[-3000:]
        finally:
            sb.close()
        out["status"] = "ok"
    except Exception as exc:
        out["status"] = "error"
        out["error"] = f"{type(exc).__name__}: {str(exc)[:400]}"
    finally:
        _job.update(name=None, started=None)
        _job_lock.release()
    store.put(INSPECT_KEY, out)
    return out
