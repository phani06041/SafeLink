"""Turn a check result into the reply people read (ASI:One markdown)."""

from __future__ import annotations

from . import rules

ICON = {rules.SCAM: "🚨", rules.SUSPICIOUS: "⚠️", rules.SAFE: "✅", rules.UNKNOWN: "❔"}
ADVICE = {
    rules.SCAM: ("**What to do:** don't open it and don't enter anything. If you already did, call your bank now, "
                 "then call **1930** (cyber crime helpline) or report at cybercrime.gov.in. "
                 "You can also report the SMS on Sanchar Saathi (Chakshu)."),
    rules.SUSPICIOUS: ("**What to do:** don't enter an OTP, PIN, card or Aadhaar number there. "
                       "If it claims to be your bank or a company, open their official app or website yourself instead."),
    rules.SAFE: ("**What to do:** nothing looked wrong, but still never share an OTP or PIN with anyone. "
                 "Banks never ask for them by SMS or link."),
    rules.UNKNOWN: ("**What to do:** treat it as unsafe until you can check it. Don't enter any details."),
}
HELP = (
    "🛡️ **SafeLink**\n\n"
    "Got a weird link by SMS or WhatsApp? Don't tap it. Send it to me first.\n\n"
    "I check it for you, away from your phone: I follow every redirect, read the page without running it, "
    "check how old the website is and whether it's pretending to be a bank or brand. "
    "Then I tell you **SCAM**, **SUSPICIOUS** or **NO RED FLAGS**, with the reasons.\n\n"
    "**Try one now:** https://aramex.track-qp.com (a real phishing link, safe to send me)\n\n"
    "You can also paste the whole message. Other things I understand: *recent* (latest scams people checked) "
    "and *SL-1001* (look up an old check)."
)
GREETING = "👋 Hi! I'm SafeLink, your scam-link checker.\n\n" + HELP.split("\n\n", 1)[1]
THANKS = "🛡️ Glad to help. Stay safe, and send me the next weird link you get before you tap it."


def link_card(r: dict) -> str:
    v = r.get("verdict") or rules.UNKNOWN
    head = f"{ICON.get(v, '❔')} **{v}** · {r.get('domain')}"
    if r.get("final_domain") and r["final_domain"] != (r.get("domain") or "").split("/")[0]:
        head += f" → **{r['final_domain']}**"
    parts = [head]
    if r.get("summary"):
        parts.append(f"**{r['summary']}**")
    if r.get("screenshot_url"):
        parts.append(f"![screenshot of the page]({r['screenshot_url']})")
    reasons = r.get("reasons") or []
    sig = r.get("signals") or []
    if sig:
        parts.append(_why(sig, r.get("score")))
    elif reasons:
        parts.append("**Why:** " + " · ".join(reasons))
    elif v == rules.SAFE:
        parts.append("**Why:** no red flags found (no fake brand, no request for OTP, card or PIN).")
    if r.get("good"):
        parts.append("**Good signs:** " + " · ".join(r["good"]))
    if r.get("real_site"):
        parts.append(f"**Real site:** {r['real_site']}")
    if len(r.get("chain") or []) > 1:
        parts.append("**Path:** " + " → ".join(c["domain"] for c in r["chain"]))
    if r.get("note"):
        parts.append(f"_{r['note']}_")
    parts.append(ADVICE.get(v, ADVICE[rules.UNKNOWN]))
    links = [f"[Full report]({r['report_url']})"] if r.get("report_url", "").startswith("http") else []
    if r.get("others"):
        links.append(f"I checked the first link only; send {r['others'][0]} on its own to check it too")
    if links:
        parts.append(" · ".join(links))
    where = ("isolated Luxor cloud browser" if r.get("isolated_vm")
             else "safe page read" if r.get("opened") else "address checks only")
    cached = " · checked earlier today" if r.get("cached") else ""
    parts.append(f"_{r.get('ref', '')} · {where} · {r.get('seconds', '?')} s{cached}_")
    return "\n\n".join(p for p in parts if p)


def _why(sig: list[dict], score) -> str:
    total = score if score is not None else sum(x["points"] for x in sig)
    lines = [f"**Why (risk score {min(100, int(total))}/100):**"]
    lines += [f"- **+{x['points']}** {x['area']}: {x['reason']}" for x in sig]
    tips = [x["tip"] for x in sig if x.get("tip")][:2]
    if tips:
        lines.append("\n**Next time, look for:** " + " ".join(tips))
    return "\n".join(lines)


def text_card(r: dict) -> str:
    v = r["verdict"]
    if v == rules.SAFE:
        return ("🛡️ **SafeLink**\n\nI didn't see a link in that message, and the text has no obvious scam signs.\n\n"
                "If there is a link, send it to me and I'll open it safely for you.")
    head = f"{ICON[v]} **{'LOOKS LIKE A SCAM' if v == rules.SCAM else 'SUSPICIOUS'}** (message text, no link found)"
    why = _why(r["signals"], r.get("score")) if r.get("signals") else "**Why:** " + " · ".join(r["reasons"])
    return "\n\n".join([head, why, ADVICE[v],
                        "If the message has a link, send it to me and I'll open it safely."])


def recent_card(rows: list[dict]) -> str:
    if not rows:
        return "🛡️ **SafeLink**\n\nNo scams checked yet. Send me a suspicious link!"
    lines = [f"{ICON.get(r['verdict'], '❔')} **{r['verdict']}** · {r['domain']}"
             + (f" (pretends to be {r['brand']})" if r.get("brand") else "") + f" · {r['ref']}" for r in rows]
    return "🛡️ **Latest scams people checked**\n\n" + "\n\n".join(lines)
