import asyncio
import os
import time

os.environ["SAFELINK_DB"] = f"/tmp/safelink-test-{os.getpid()}.db"
os.environ.pop("TURSO_DATABASE_URL", None)
os.environ["PUBLIC_BASE_URL"] = "https://safelink.test"

import pytest  # noqa: E402

from safelink import card, check, rdap, rules, sandbox, store, urls  # noqa: E402

SCAM_PROBE = {
    "final_url": "https://sbi-kyc-verify.xyz/login",
    "hops": [{"url": "https://bit.ly/kyc-upd8", "status": 301},
             {"url": "https://sbi-kyc-verify.xyz/login", "status": 200}],
    "title": "SBI KYC Update", "text": "Your SBI account will be blocked today. Update KYC.",
    "fields": [{"type": "text", "name": "otp", "label": "Enter OTP"},
               {"type": "text", "name": "cardnumber", "placeholder": "Card number"}],
    "screenshot": True, "screenshot_b64": "/9j/AA==", "session_id": "sess-1",
}


@pytest.fixture
def fake(monkeypatch):
    state = {"probe": None, "age": None, "delay": 0.0, "dns": True, "calls": 0}

    def probe(url, budget_ms=8000):
        state["calls"] += 1
        time.sleep(state["delay"])
        return dict(state["probe"]) if state["probe"] else {"error": "boom"}

    async def age(domain, timeout=3.0):
        return state["age"]

    monkeypatch.setattr(sandbox, "ready", lambda: True)
    monkeypatch.setattr(sandbox, "probe", probe)
    monkeypatch.setattr(rdap, "domain_age_days", age)
    monkeypatch.setattr(check, "resolves_public", lambda host: state["dns"])
    return state


def run(text, **kw):
    return asyncio.run(check.check_message(text, reporter="r_test", channel="test", **kw))


def test_extract_urls_handles_sms_and_defanged():
    sms = "Dear customer, your parcel is on hold. Pay Rs 25 at indiapost-redelivery.top/pay now. Mail help@post.in"
    assert urls.extract_urls(sms) == ["indiapost-redelivery.top/pay"]
    assert urls.extract_urls("hxxps://evil[.]xyz/a and bit.ly/x9 and www.c.com") == ["https://evil.xyz/a", "bit.ly/x9"]
    assert urls.extract_urls("no links here, version 1.2 ok") == []


@pytest.mark.parametrize("bad", ["file:///etc/passwd", "http://localhost:8000", "http://10.0.0.5/x",
                                 "http://127.0.0.1", "ftp://x.com", "http://printer.local"])
def test_refuses_unsafe_targets(bad):
    with pytest.raises(urls.RefusedURL):
        urls.normalise(bad)


def test_display_never_shows_query():
    assert urls.display_url("https://a.com/p?token=secret#x") == "a.com/p"
    assert urls.registered_domain("x.sbi-kyc.verify.co.in") == "verify.co.in"


def test_lookalikes():
    assert rules.lookalike("sbi-kyc-verify.xyz")[0] == "SBI"
    assert rules.lookalike("hdfcbank-rewards.top")[0] == "HDFC Bank"
    assert rules.lookalike("flipkrat.com")[0] == "Flipkart"
    assert rules.lookalike("www.onlinesbi.sbi") is None
    assert rules.lookalike("lesbianhistory.org") is None
    assert rules.lookalike("kodak.com") is None


def test_scam_page_is_scam(fake):
    fake["probe"], fake["age"] = SCAM_PROBE, 3
    r = run("Is this safe? bit.ly/kyc-upd8")
    assert r["verdict"] == rules.SCAM
    joined = " ".join(r["reasons"])
    assert "OTP" in joined and "SBI" in joined and "3 days old" in joined
    assert r["final_domain"] == "sbi-kyc-verify.xyz"
    assert [c["domain"] for c in r["chain"]] == ["bit.ly", "sbi-kyc-verify.xyz"]
    assert r["screenshot_url"].endswith(f"/c/{r['id']}/shot.jpg")
    text = card.link_card(r)
    assert "SCAM" in text and "1930" in text and "Luxor" in text


def test_real_bank_login_has_no_flags(fake):
    fake["probe"] = {"final_url": "https://www.onlinesbi.sbi/", "hops": [{"url": "https://www.onlinesbi.sbi/", "status": 200}],
                     "title": "State Bank of India", "text": "Login to SBI net banking",
                     "fields": [{"type": "password", "name": "password"}], "screenshot": True,
                     "screenshot_b64": "/9j/AA==", "session_id": "s"}
    fake["age"] = 4000
    r = run("https://www.onlinesbi.sbi")
    assert r["verdict"] == rules.SAFE and r["reasons"] == []


def test_slow_page_returns_within_budget(fake):
    fake["probe"], fake["delay"], fake["age"] = SCAM_PROBE, 5.0, None
    async def timed():
        t = time.perf_counter()
        res = await check.check_message("https://slow-example-site.com/x", reporter="r", channel="t", budget_s=2.0)
        return res, time.perf_counter() - t

    r, took = asyncio.run(timed())
    assert took < 3.0
    assert r["verdict"] in (rules.UNKNOWN, rules.SUSPICIOUS)
    assert r["note"]


def test_cache_reuses_recent_result(fake):
    fake["probe"], fake["age"] = SCAM_PROBE, 3
    first = run("https://cache-test-sbi-kyc.xyz/a")
    calls = fake["calls"]
    again = run("look: https://cache-test-sbi-kyc.xyz/a")
    assert again["id"] != first["id"] and again.get("cached") and fake["calls"] == calls  # own report, no new VM run
    assert again["verdict"] == first["verdict"]


def test_dead_domain_couldnt_open(fake):
    fake["dns"] = None
    r = run("https://this-does-not-exist-12345.com")
    assert r["verdict"] == rules.UNKNOWN and "doesn't exist" in r["note"]


def test_text_only_scam():
    r = check.text_only("Dear customer your SBI account will be blocked today. Share OTP and call 9876543210")
    assert r["verdict"] in (rules.SCAM, rules.SUSPICIOUS) and r["kind"] == "text"


def test_agent_routes(fake):
    import agent

    assert "SafeLink" in asyncio.run(agent.reply_for("help"))
    fake["probe"], fake["age"] = SCAM_PROBE, 3
    out = asyncio.run(agent.reply_for("bit.ly/agent-route-test", "agent1qtest"))
    assert "SCAM" in out
    assert "Latest scams" in asyncio.run(agent.reply_for("recent"))
    import re

    ref = re.search(r"SL-\d+", out).group(0)
    assert "SCAM" in asyncio.run(agent.reply_for(ref))


def test_web_check_flow(fake):
    from fastapi.testclient import TestClient

    import web

    fake["probe"], fake["age"] = SCAM_PROBE, 3
    c = TestClient(web.app)
    r = c.post("/api/check", json={"url": "https://web-flow-sbi-kyc.xyz"}).json()
    cid = r["id"]
    for _ in range(30):
        got = c.get(f"/api/checks/{cid}").json()
        if got["status"] == "done":
            break
        time.sleep(0.1)
    assert got["verdict"] == rules.SCAM and "token" not in str(got)
    assert c.get(f"/c/{cid}").status_code == 200
    assert c.get(f"/c/{cid}/shot.jpg").headers["content-type"] == "image/jpeg"
    assert c.post("/api/check", json={"url": "file:///etc/passwd"}).status_code == 400
    assert c.get("/").status_code == 200
    assert "verdicts" in c.get("/api/stats").json()


def test_sbi_kyc_text_with_otp_is_scam():
    from safelink import rules
    a = rules.score_url("sbi-kyc-update.top", "sbi-kyc-update.top", None, None,
                        message_text="Your SBI account will be blocked today. Update KYC and enter OTP")
    assert a.official == "onlinesbi.sbi"
    assert a.score >= 60


def test_summary_and_good_signs():
    from safelink.check import summary
    assert summary("SCAM", "Amazon", [], []).startswith("This is a fake Amazon page")
    assert "OTP" in summary("SCAM", None, ["asks for OTP + card number"], [])
    assert summary("NO RED FLAGS", None, [], ["this is the official Flipkart website"]).startswith("This looks like the real Flipkart website")
    assert "bot check" in summary("SUSPICIOUS", None, [], [], bot_wall=True)


def test_repeat_checks_are_counted():
    from safelink import store
    before = store.counters()
    store.count_repeat("SCAM")
    store.count_repeat("NO RED FLAGS")
    after = store.counters()
    assert after["links_checked"] == before["links_checked"] + 2
    assert after["scams_caught"] == before["scams_caught"] + 1


def test_signals_show_points_area_and_tip():
    from safelink import rules
    a = rules.score_text_only("Your SBI account is blocked today. Share OTP now to avoid suspension")
    sig = rules.signals(a)
    assert sig and sig[0]["points"] >= sig[-1]["points"]
    assert all(x["area"] and x["tip"] for x in sig)
    assert sum(x["points"] for x in sig) == a.score


def test_feed_moves_repeats_up_and_has_one_row_per_site():
    import time
    from safelink import store
    a = store.new_check("h-feed-a", "dup-site.example/a", "r1", "web")
    store.finish_check(a, verdict="SCAM", score=80, final_display=None, brand=None, result={"good": [], "signals": []}, screenshot=None)
    b = store.new_check("h-feed-b", "dup-site.example/b", "r1", "web")
    store.finish_check(b, verdict="SCAM", score=80, final_display=None, brand=None, result={"good": [], "signals": []}, screenshot=None)
    c = store.new_check("h-feed-c", "other-site.example", "r1", "web")
    store.finish_check(c, verdict="SCAM", score=80, final_display=None, brand=None, result={"good": [], "signals": []}, screenshot=None)
    time.sleep(0.01)
    store.count_repeat("SCAM", a)
    rows = store.list_checks(10, verdicts=("SCAM",))
    sites = [r["display"].split("/")[0] for r in rows]
    assert sites.count("dup-site.example") == 1
    assert rows[0]["id"] == a


def test_repeat_gets_its_own_report():
    from safelink import store
    a = store.new_check("h-clone", "clone-site.example", "r1", "web")
    store.finish_check(a, verdict="SCAM", score=70, final_display=None, brand="SBI",
                       result={"good": [], "signals": [], "reasons": ["x"]}, screenshot="abc")
    b = store.clone_check(store.get_check(a), "r2", "web")
    c = store.clone_check(store.get_check(b), "r3", "fetch")
    rb, rc = store.get_check(b), store.get_check(c)
    assert len({a, b, c}) == 3
    assert rb["verdict"] == "SCAM" and rb["screenshot"] == "abc" and rb["result"]["repeat_of"] == a
    assert rc["result"]["repeat_of"] == a and "reuses" not in (rc["result"].get("note") or "")


def test_well_known_site_with_a_code_field_is_not_flagged(fake):
    # v6: wikipedia.org was marked SUSPICIOUS because a form field matched "OTP".
    fake["probe"] = {"final_url": "https://www.wikipedia.org/", "hops": [{"url": "https://www.wikipedia.org/", "status": 200}],
                     "title": "Wikipedia", "text": "The Free Encyclopedia",
                     "fields": [{"type": "text", "name": "search"}, {"type": "text", "placeholder": "one-time code"}],
                     "screenshot": True, "screenshot_b64": "/9j/AA==", "session_id": "s"}
    fake["age"] = 9000
    r = run("https://www.wikipedia.org")
    assert r["verdict"] == rules.SAFE and r["reasons"] == []


def test_gone_brand_lookalike_is_scam(fake):
    # v6: a fake HDFC KYC SMS with a dead .top link was only SUSPICIOUS (55 points).
    fake["dns"] = None
    r = run("Dear customer your HDFC KYC expired, account will be blocked. Update now https://hdfc-kyc-update.top/login")
    assert r["verdict"] == rules.SCAM
    assert any(s["key"] == "dead" for s in r["signals"])
    assert "doesn't exist" in r["note"]


def test_gone_unbranded_link_stays_couldnt_open(fake):
    fake["dns"] = None
    r = run("https://this-does-not-exist-12345.com")
    assert r["verdict"] == rules.UNKNOWN


def test_report_page_recovery_matches_verdict(fake):
    # Tester feedback (SL-1046): a clean wikipedia.org report told people to block their bank card.
    from fastapi.testclient import TestClient
    import web
    fake["probe"] = {"final_url": "https://www.wikipedia.org/", "hops": [{"url": "https://www.wikipedia.org/", "status": 200}],
                     "title": "Wikipedia", "text": "The Free Encyclopedia", "fields": [], "screenshot": True,
                     "screenshot_b64": "/9j/AA==", "session_id": "s"}
    fake["age"] = 9000
    safe = run("https://www.wikipedia.org")
    html = TestClient(web.app).get(f"/c/{safe['id']}").text
    assert "Nothing to do" in html and "block" not in html.split("Opened it already?")[1][:400].lower()
    fake["dns"] = None
    scam = run("Your HDFC KYC expired, account blocked today https://hdfc-kyc-update.top/login")
    html = TestClient(web.app).get(f"/c/{scam['id']}").text
    assert "I shared an OTP or code" in html and "I only opened the page" in html


def test_progress_page_lists_versions_and_links_commits():
    from fastapi.testclient import TestClient
    import web
    html = TestClient(web.app).get("/progress").text
    assert "How SafeLink got" in html and "v6" in html and "github.com/phani06041/SafeLink/commit/956fdeb" in html


def test_progress_wall_shows_every_tester_note():
    from fastapi.testclient import TestClient
    import web
    from safelink import progress
    html = TestClient(web.app).get("/progress").text
    assert len(progress.NOTES) == progress.NOTES_TOTAL
    assert html.count('class="pc"') == progress.NOTES_TOTAL and html.count('class="rc"') == progress.NOTES_TOTAL
    assert "Fixed in v8" in html and "Thanks, @liu-5" in html


def test_site_is_calm_by_default_and_festive_on_request():
    from fastapi.testclient import TestClient
    import web
    c = TestClient(web.app)
    calm = c.get("/progress").text
    assert 'data-theme="calm"' in calm and "Festive vibes?" in calm and 'id="gsnow"' not in c.get("/").text
    c.cookies.set("sl_theme", "sankranthi")
    assert 'data-theme="sankranthi"' in c.get("/progress").text and "సంక్రాంతి" in c.get("/progress").text
    c.cookies.set("sl_theme", "xmas")
    assert 'id="gsnow"' in c.get("/").text and 'data-theme="xmas"' in c.get("/c/999999").text
    c.cookies.set("sl_theme", "<script>")
    assert 'data-theme="calm"' in c.get("/progress").text


def test_nudges_point_to_progress_and_pip_only_in_calm():
    from fastapi.testclient import TestClient
    import web
    c = TestClient(web.app)
    home = c.get("/").text
    assert 'class="newpill"' in home and 'id="pstrip"' in home and 'id="pip"' in home
    assert 'id="pip"' in c.get("/progress").text
    c.cookies.set("sl_theme", "xmas")
    xm = c.get("/").text
    assert 'class="newpill"' in xm and 'id="pip"' not in xm


def test_safe_report_hides_family_warning_buttons():
    import web
    html_safe = web.HOME
    assert "v!=='SCAM'&&v!=='SUSPICIOUS'" in html_safe


def test_brand_named_message_to_days_old_site_is_scam(fake):
    # v9 (@duc-34): the parcel SMS behind a bot check on a 2-day-old site was only SUSPICIOUS.
    fake["probe"] = {"final_url": "https://parcel-redeliver.site/", "hops": [{"url": "https://parcel-redeliver.site/", "status": 200}],
                     "title": "Just a moment...", "text": "Checking your browser", "fields": [], "screenshot": True,
                     "screenshot_b64": "/9j/AA==", "session_id": "s"}
    fake["age"] = 2
    r = run("India Post: your parcel is held, pay Rs 25 redelivery fee today https://parcel-redeliver.site/")
    assert r["verdict"] == rules.SCAM, r["signals"]
    assert any(s["key"] == "imperson" for s in r["signals"])
    from fastapi.testclient import TestClient
    import web
    fake["probe"] = {"final_url": "https://www.wikipedia.org/", "hops": [{"url": "https://www.wikipedia.org/", "status": 200}],
                     "title": "Wikipedia", "text": "The Free Encyclopedia", "fields": [], "screenshot": True,
                     "screenshot_b64": "/9j/AA==", "session_id": "s"}
    fake["age"] = 9000
    safe = run("https://www.wikipedia.org")
    assert "Warn my family" not in TestClient(web.app).get(f"/c/{safe['id']}").text


def test_vote_page_events_wall_and_private_stats():
    from fastapi.testclient import TestClient
    import web
    c = TestClient(web.app)
    v = "abcdef123456"
    for ev in ({"kind": "view", "src": "Family!"}, {"kind": "open", "project": "safelink"}, {"kind": "done"},
               {"kind": "name", "name": "Ravi <b>K</b>", "show": True}):
        assert c.post("/api/vp/event", json={"v": v, **ev}).json()["ok"]
    assert not c.post("/api/vp/event", json={"v": "x", "kind": "view"}).json()["ok"]
    pub = c.get("/api/vp/public").json()
    assert pub["voted"] >= 1 and "Ravi" in pub["wall"]
    assert c.get("/vote-stats?key=nope").status_code == 404
    k = c.get("/api/vp/claim-key").json()["key"]
    assert c.get("/api/vp/claim-key").status_code == 404
    page = c.get(f"/vote-stats?key={k}").text
    assert "family" in page and "Ravi bK" in page and "<b>K" not in page


def test_offline_scam_site_is_judged_by_link_not_chrome_error_page(fake):
    fake["probe"], fake["age"] = {"final_url": "chrome-error://chromewebdata/", "title": "This site can't be reached",
                                  "text": "aramex.track-qp.com's server IP address could not be found.",
                                  "screenshot": True, "session_id": "s"}, None
    r = run("Is this link safe? https://aramex.track-qp.com")
    assert r["verdict"] in (rules.SCAM, rules.SUSPICIOUS)
    assert r["final_domain"] != "chromewebdata" and "Aramex" in " ".join(r["reasons"])
    assert "wouldn't open" in r["note"]


def test_vote_page_unknown_from_tags_become_other(tmp_path, monkeypatch):
    from safelink import votepage
    for src in ("friends", "ialsdt", "<script>"):
        votepage.record({"v": "visitor" + str(len(src)) + "abc", "kind": "view", "src": src})
    html = votepage.stats_html()
    assert "<td>friends</td>" in html and "<td>other</td>" in html and "ialsdt" not in html
