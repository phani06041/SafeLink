import os

os.environ.setdefault("SAFELINK_DB", "/tmp/safelink-test.db")
os.environ.pop("TURSO_DATABASE_URL", None)
os.environ.pop("LUXOR_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

import web  # noqa: E402
from safelink import store  # noqa: E402


def test_health_and_selftest_without_key():
    c = TestClient(web.app)
    h = c.get("/api/health").json()
    assert h["ok"] and h["luxor_configured"] is False
    assert c.post("/api/luxor/selftest").status_code == 503
    assert c.get("/api/luxor/selftest").json()["snapshot_ready"] is False


def test_store_roundtrip():
    store.put("x", {"a": 1})
    assert store.get("x") == {"a": 1}


def test_greeting_with_mention():
    import asyncio
    import agent
    from safelink import card
    assert asyncio.run(agent.reply_for("@safelink hi")) == card.GREETING
    assert asyncio.run(agent.reply_for("@agent1qabc Hello!")) == card.GREETING
    assert asyncio.run(agent.reply_for("thanks")) == card.THANKS
