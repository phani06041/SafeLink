"""
SafeLink uAgent (Fetch.ai / ASI:One) + website in ONE process (same shape as CityPulse).

Day-1 skeleton: the agent registers, acknowledges at once and answers with an intro. The link
check itself (Luxor cloud browser) lands next.

Run:   python agent.py              # agent + website
       python agent.py --web-only   # just the website
Never change AGENT_SEED after the agent is registered: the address comes from the seed.
Never run a local agent while Render is up (they share the mailbox).
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import time
import os
import threading
from datetime import datetime, timezone
from uuid import uuid4

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from fetch_users_ping import track_shipmas_user
from safelink import store

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(name)s: %(message)s")
LOGGER = logging.getLogger("safelink.agent")

AGENT_RATE_PER_HOUR = 10


async def reply_for(text: str, sender: str = "local-tester", channel: str = "fetch") -> str:
    """Route one ChatMessage to help / recent / lookup / a link check. Always returns text in time."""
    import re

    from safelink import card, check, rules

    # ASI:One passes the @mention along ("@safelink hi", "@agent1q… hi"): drop it before routing.
    t = re.sub(r"^(\s*@[\w.-]+[\s,:]*)+", "", (text or "")).strip()
    low = re.sub(r"[!.?,\s]+$", "", t.lower())
    m = re.fullmatch(r"(?i)\s*sl-?(\d{4,7})\s*", t)
    if m:
        row = check.public_view(store.get_check(int(m.group(1))))
        return card.link_card(row) if row and row.get("status") == "done" else f"I can't find SL-{m.group(1)}."
    if low in ("recent", "latest", "recent scams"):
        rows = [check.public_view(r) for r in store.list_checks(5, verdicts=(rules.SCAM, rules.SUSPICIOUS))]
        return card.recent_card(rows)
    if low in ("", "help", "start", "?", "menu") or re.fullmatch(
            r"(what can you do|what do you do|who are you|how (does this|do you) work|what is (this|safelink))", low):
        return card.HELP
    if re.fullmatch(r"(hi+|hii+|hello+|hey+|hola|namaste|namaskar|yo|hai|good (morning|afternoon|evening)|"
                    r"(hi|hello|hey) (there|safelink))( safelink)?", low):
        return card.GREETING
    if re.fullmatch(r"(thanks?|thank you|thx|ty|ok(ay)?|cool|great|nice|👍)( (so much|a lot|safelink))?", low):
        return card.THANKS
    reporter = check.reporter_id(channel, sender)
    if store.count_recent(reporter, 3600) >= AGENT_RATE_PER_HOUR:
        return "🛡️ **SafeLink**\n\nYou've checked a lot of links this hour. Please try again in a little while."
    sla = float(os.getenv("AGENT_SLA_SECONDS", "15") or 15)
    started = time.perf_counter()
    try:
        r = await asyncio.wait_for(check.check_message(t, reporter=reporter, channel=channel, budget_s=sla - 1.5),
                                   timeout=sla)
    except asyncio.TimeoutError:
        return ("🛡️ **SafeLink**\n\n❔ The page took too long to check, so I stopped instead of making you wait. "
                "Treat the link as unsafe for now and send it again in a minute.\n\n"
                f"_fallback_timeout · {time.perf_counter() - started:.1f} s_")
    except Exception as exc:
        LOGGER.exception("check failed")
        return f"🛡️ **SafeLink**\n\nSomething went wrong on my side ({type(exc).__name__}). Please try again."
    kind = r.get("kind")
    if kind == "link":
        return card.link_card(r)
    if kind == "text":
        return card.text_card(r)
    if kind == "refused":
        return f"🛡️ **SafeLink**\n\n{r['message']}"
    return card.HELP


def extract_user_text(content_items) -> str:
    parts = [i.text.strip() for i in content_items
             if getattr(i, "type", "") == "text" and isinstance(getattr(i, "text", None), str) and i.text.strip()]
    return "\n".join(parts).strip()


# Shown on the Agentverse / ASI:One profile. Sent with every registration, because a registration
# without them clears the list. scripts/smoke_live.py sends the same prompts 4 times a day.
STARTER_PROMPTS = [
    "Is this link safe? https://aramex.track-qp.com",
    "Dear customer your SBI account will be blocked today. Update KYC now at "
    "https://sbi-kyc-update.top/login and enter OTP",
    "recent scams",
]


def create_uagent():
    from uagents import Agent as _Agent, Context, Protocol

    class Agent(_Agent):
        def _build_registration_profile(self):
            profile = super()._build_registration_profile()
            return profile.model_copy(update={"starter_prompts": STARTER_PROMPTS})
    from uagents_core.contrib.protocols.chat import (
        ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec,
    )

    _base = (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")
    seed = os.getenv("AGENT_SEED", "").strip()
    if not seed:
        raise ValueError("Set AGENT_SEED (Render generates it from render.yaml).")
    agent = Agent(
        name=os.getenv("AGENT_NAME", "safelink"),
        seed=seed,
        port=int(os.getenv("AGENT_PORT", "8001")),
        mailbox=os.getenv("AGENT_MAILBOX", "true").lower() == "true",
        handle=os.getenv("AGENT_HANDLE", "safelink") or None,
        description=("Send a suspicious link or SMS. I open it safely, follow redirects and tell you in seconds "
                     "if it's a scam (fake KYC, parcel fee, OTP or card theft), with reasons and what to do."),
        readme_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "AGENT_README.md"),
        avatar_url=f"{_base}/static/avatar.png" if _base else None,
        banner_url=f"{_base}/static/banner.png" if _base else None,
        metadata={"geolocation": {"latitude": 20.5937, "longitude": 78.9629, "radius": 1500000}},
    )
    chat_proto = Protocol(spec=chat_protocol_spec)

    @chat_proto.on_message(ChatMessage)
    async def on_chat_message(ctx: Context, sender: str, msg: ChatMessage):
        await ctx.send(sender, ChatAcknowledgement(timestamp=datetime.now(timezone.utc),
                                                   acknowledged_msg_id=msg.msg_id))
        text = extract_user_text(msg.content)
        if not text:
            return
        track_shipmas_user(sender)
        await ctx.send(sender, ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
                                           content=[TextContent(type="text", text=await reply_for(text, sender)),
                                                    EndSessionContent(type="end-session")]))

    @chat_proto.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        ctx.logger.debug("ack %s", msg.acknowledged_msg_id)

    agent.include(chat_proto, publish_manifest=True)
    return agent


def connect_mailbox_in_background() -> None:
    """Create/refresh this agent's Agentverse mailbox without the local inspector.

    uAgents only accepts /connect from 127.0.0.1, so we call it from inside the process,
    using AGENTVERSE_API_KEY (an Agentverse API key Phani pastes into Render).
    """
    token = os.getenv("AGENTVERSE_API_KEY", "").strip()
    if not token:
        LOGGER.info("AGENTVERSE_API_KEY not set: mailbox must be connected via the inspector")
        return

    def _run() -> None:
        import json
        import time
        import urllib.request

        url = f"http://127.0.0.1:{int(os.getenv('AGENT_PORT', '8001'))}/connect"
        body = json.dumps({"user_token": token, "agent_type": "mailbox"}).encode()
        for attempt in range(10):
            time.sleep(5)
            try:
                req = urllib.request.Request(url, data=body, method="POST",
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    LOGGER.info("mailbox connect: HTTP %s %s", resp.status, resp.read()[:200])
                    return
            except Exception as exc:
                LOGGER.warning("mailbox connect attempt %d failed: %s", attempt + 1, type(exc).__name__)

    threading.Thread(target=_run, daemon=True).start()


def start_web_thread() -> None:
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    threading.Thread(target=uvicorn.run, args=("web:app",),
                     kwargs={"host": "0.0.0.0", "port": port, "log_level": "warning"}, daemon=True).start()
    LOGGER.info("website on :%d", port)


def main() -> None:
    ap = argparse.ArgumentParser(description="SafeLink agent")
    ap.add_argument("--web-only", action="store_true")
    ap.add_argument("--local-test", type=str, default=None)
    args = ap.parse_args()
    store.connect()
    if args.local_test is not None:
        print(asyncio.run(reply_for(args.local_test)))
        return
    if args.web_only:
        import uvicorn

        uvicorn.run("web:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
        return
    start_web_thread()
    agent = create_uagent()
    store.put("agent_address", str(agent.address))
    print(f"Starting {agent.name}: {agent.address}")
    print(f"Agentverse profile: https://agentverse.ai/agents/details/{agent.address}/profile")
    connect_mailbox_in_background()
    agent.run()


if __name__ == "__main__":
    main()
