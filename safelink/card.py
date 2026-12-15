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
    "Send me a suspicious link, or forward the whole scam SMS or WhatsApp message.\n\n"
    "I open it in an isolated cloud browser (never on your phone), follow every redirect, take a screenshot "
    "and tell you if it's a scam: fake KYC, parcel fee, electricity bill, OTP or card theft.\n\n"
    "Try: `Is this safe? bit.ly/…` or paste the whole message.\n\n"
    "Other commands: `recent` (latest scams people checked) · `SL-1001` (look up a check)"
)


def link_card(r: dict) -> str:
    v = r.get("verdict") or rules.UNKNOWN
    head = f"{ICON.get(v, '❔')} **{v}** · {r.get('domain')}"
    if r.get("final_domain") and r["final_domain"] != (r.get("domain") or "").split("/")[0]:
        head += f" → **{r['final_domain']}**"
    parts = [head]
    if r.get("screenshot_url"):
        parts.append(f"![screenshot of the page]({r['screenshot_url']})")
    reasons = r.get("reasons") or []
    if reasons:
        parts.append("**Why:** " + " · ".join(reasons))
    elif v == rules.SAFE:
        parts.append("**Why:** no red flags found (no fake brand, no request for OTP, card or PIN).")
    if r.get("real_site"):
        parts.append(f"**Real site:** {r['real_site']}")
    if len(r.get("chain") or []) > 1:
        parts.append("**Path:** " + " → ".join(c["domain"] for c in r["chain"]))
    if r.get("note"):
        parts.append(f"_{r['note']}_")
    parts.append(ADVICE.get(v, ADVICE[rules.UNKNOWN]))
    links = [f"[Full report]({r['report_url']})"] if r.get("report_url", "").startswith("http") else []
    if r.get("others"):
        links.append(f"I checked the first link only; send `{r['others'][0]}` on its own to check it too")
    if links:
        parts.append(" · ".join(links))
    where = ("isolated Luxor cloud browser" if r.get("isolated_vm")
             else "safe page read" if r.get("opened") else "address checks only")
    cached = " · checked earlier today" if r.get("cached") else ""
    parts.append(f"`{r.get('ref', '')} · {where} · {r.get('seconds', '?')} s{cached}`")
    return "\n\n".join(p for p in parts if p)


def text_card(r: dict) -> str:
    v = r["verdict"]
    if v == rules.SAFE:
        return ("🛡️ **SafeLink**\n\nI didn't see a link in that message, and the text has no obvious scam signs.\n\n"
                "If there is a link, send it to me and I'll open it safely for you.")
    head = f"{ICON[v]} **{'LOOKS LIKE A SCAM' if v == rules.SCAM else 'SUSPICIOUS'}** (message text, no link found)"
    return "\n\n".join([head, "**Why:** " + " · ".join(r["reasons"]), ADVICE[v],
                        "If the message has a link, send it to me and I'll open it safely."])


def recent_card(rows: list[dict]) -> str:
    if not rows:
        return "🛡️ **SafeLink**\n\nNo scams checked yet. Send me a suspicious link!"
    lines = [f"{ICON.get(r['verdict'], '❔')} **{r['verdict']}** · {r['domain']}"
             + (f" (pretends to be {r['brand']})" if r.get("brand") else "") + f" · `{r['ref']}`" for r in rows]
    return "🛡️ **Latest scams people checked**\n\n" + "\n\n".join(lines)
