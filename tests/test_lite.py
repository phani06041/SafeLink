import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

os.environ.setdefault("SAFELINK_DB", f"/tmp/safelink-test-{os.getpid()}.db")
os.environ.pop("TURSO_DATABASE_URL", None)

from safelink import check, feeds, fetchlite, rdap, rules, sandbox  # noqa: E402

PAGE = (b'<html><head><title>SBI KYC Update</title><script>var x="ignore me"</script></head><body>'
        b'<p>Your SBI account will be blocked today.</p><form action="https://evil.example/collect">'
        b'<label for="o">Enter OTP</label><input id="o" name="otp"><input name="card" placeholder="Card number">'
        b'<input type="hidden" name="t"></form></body></html>')


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/short":
            self.send_response(302)
            self.send_header("Location", "/meta")
            self.end_headers()
            return
        if self.path == "/meta":
            body = b'<meta http-equiv="refresh" content="0; url=/kyc">'
        elif self.path == "/apk":
            self.send_response(200)
            self.send_header("Content-Type", "application/vnd.android.package-archive")
            self.send_header("Content-Disposition", 'attachment; filename="sbi-kyc.apk"')
            self.end_headers()
            self.wfile.write(b"PK")
            return
        else:
            body = PAGE
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def _server():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test_lite_follows_redirects_and_reads_fields(monkeypatch):
    srv = _server()
    monkeypatch.setattr(fetchlite, "resolves_public", lambda h: True)
    monkeypatch.setattr(fetchlite, "normalise", lambda u: u)
    base = f"http://127.0.0.1:{srv.server_port}"
    out = asyncio.run(fetchlite.lite_probe(base + "/short"))
    assert [h["status"] for h in out["hops"]] == [302, 200, 200]
    assert out["final_url"].endswith("/kyc") and out["title"] == "SBI KYC Update"
    assert {f["name"] for f in out["fields"]} == {"otp", "card"}
    assert out["fields"][0]["label"] == "Enter OTP" and "ignore me" not in out["text"]
    apk = asyncio.run(fetchlite.lite_probe(base + "/apk"))
    assert apk["download"] == "sbi-kyc.apk"
    srv.shutdown()


def test_lite_refuses_private_hops():
    out = asyncio.run(fetchlite.lite_probe("http://127.0.0.1:9/x"))
    assert out["error"] and not out["hops"]


def test_check_uses_lite_and_feed_when_browser_off(monkeypatch):
    async def fake_lite(url, budget_s=8.0):
        return {"url": url, "hops": [{"url": url, "status": 200}], "final_url": url, "title": "Parcel",
                "text": "India Post parcel on hold, pay Rs 25", "fields": [], "lite": True, "screenshot": False,
                "error": None}

    async def age(domain, timeout=3.0):
        return 2

    async def warm():
        return None

    monkeypatch.setattr(sandbox, "ready", lambda: False)
    monkeypatch.setattr(fetchlite, "lite_probe", fake_lite)
    monkeypatch.setattr(rdap, "domain_age_days", age)
    monkeypatch.setattr(check, "resolves_public", lambda h: True)
    monkeypatch.setattr(feeds, "warm", warm)
    monkeypatch.setattr(feeds, "_urls", {"https://indiapost-redeliver.top/pay"})
    r = asyncio.run(check.check_message("https://indiapost-redeliver.top/pay", reporter="r", channel="t"))
    assert r["verdict"] == rules.SCAM and r["opened"] and not r["isolated_vm"]
    assert any("OpenPhish" in x for x in r["reasons"]) and "no screenshot" in r["note"]
