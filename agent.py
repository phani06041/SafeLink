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
import logging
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

INTRO = (
    "🛡️ **SafeLink**\n\n"
    "Send me a suspicious link, or forward the whole scam SMS.\n\n"
    "I open it in an isolated cloud browser, follow every redirect, take a screenshot and tell you "
    "if it's a scam (fake KYC, parcel fee, electricity bill, OTP or card theft).\n\n"
    "The link checker goes live this week. Try again soon!"
)


def reply_for(text: str) -> str:
    return INTRO


def extract_user_text(content_items) -> str:
    parts = [i.text.strip() for i in content_items
             if getattr(i, "type", "") == "text" and isinstance(getattr(i, "text", None), str) and i.text.strip()]
    return "\n".join(parts).strip()


def create_uagent():
    from uagents import Agent, Context, Protocol
    from uagents_core.contrib.protocols.chat import (
        ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec,
    )

    seed = os.getenv("AGENT_SEED", "").strip()
    if not seed:
        raise ValueError("Set AGENT_SEED (Render generates it from render.yaml).")
    agent = Agent(
        name=os.getenv("AGENT_NAME", "safelink"),
        seed=seed,
        port=int(os.getenv("AGENT_PORT", "8001")),
        mailbox=os.getenv("AGENT_MAILBOX", "true").lower() == "true",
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
                                           content=[TextContent(type="text", text=reply_for(text)),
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
    args = ap.parse_args()
    store.connect()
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
