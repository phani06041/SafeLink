"""Explainable scam scoring. Every point added comes with a plain-English reason."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .urls import registered_domain

# brand -> (names people see in text, official registered domains)
BRANDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "SBI": (("sbi", "state bank of india", "yono"), ("sbi", "onlinesbi.sbi", "sbi.co.in", "onlinesbi.com", "sbicard.com", "sbi.bank.in")),
    "HDFC Bank": (("hdfc",), ("hdfcbank.com", "hdfc.com", "hdfcbank.bank.in")),
    "ICICI Bank": (("icici",), ("icicibank.com", "icici.bank.in")),
    "Axis Bank": (("axis bank", "axisbank"), ("axisbank.com", "axis.bank.in")),
    "Kotak": (("kotak",), ("kotak.com", "kotak.bank.in")),
    "Punjab National Bank": (("pnb", "punjab national"), ("pnbindia.in", "pnb.bank.in")),
    "Bank of Baroda": (("bank of baroda", "bankofbaroda", "bob world"), ("bankofbaroda.in", "bankofbaroda.bank.in")),
    "Canara Bank": (("canara",), ("canarabank.com", "canarabank.bank.in")),
    "Paytm": (("paytm",), ("paytm.com", "paytm.in", "paytmbank.com")),
    "PhonePe": (("phonepe",), ("phonepe.com",)),
    "Google Pay": (("google pay", "gpay"), ("google.com", "pay.google.com", "g.co")),
    "BHIM / NPCI": (("bhim", "npci"), ("npci.org.in", "bhimupi.org.in")),
    "India Post": (("india post", "indiapost", "speed post"), ("indiapost.gov.in", "ippbonline.com")),
    "Income Tax Dept": (("income tax", "incometax", "itr refund"), ("incometax.gov.in", "incometaxindia.gov.in")),
    "UIDAI / Aadhaar": (("aadhaar", "aadhar", "uidai"), ("uidai.gov.in", "myaadhaar.uidai.gov.in")),
    "EPFO": (("epfo", "provident fund"), ("epfindia.gov.in",)),
    "BESCOM": (("bescom",), ("bescom.co.in", "bescom.karnataka.gov.in")),
    "TNEB / TANGEDCO": (("tneb", "tangedco"), ("tnebltd.gov.in", "tangedco.gov.in", "tnpdcl.org")),
    "MSEDCL": (("msedcl", "mahadiscom", "mahavitaran"), ("mahadiscom.in",)),
    "Tata Power": (("tata power",), ("tatapower.com", "tatapower-ddl.com")),
    "Amazon": (("amazon",), ("amazon.in", "amazon.com", "amzn.to", "amzn.in", "amazon", "primevideo.com", "aws.amazon.com", "amazonpay.in")),
    "Flipkart": (("flipkart",), ("flipkart.com", "fkrt.it")),
    "Delhivery": (("delhivery",), ("delhivery.com",)),
    "Blue Dart": (("bluedart", "blue dart"), ("bluedart.com",)),
    "FedEx": (("fedex",), ("fedex.com",)),
    "DHL": (("dhl",), ("dhl.com", "dhl.co.in")),
    "Aramex": (("aramex",), ("aramex.com",)),
    "FASTag / NHAI": (("fastag", "nhai"), ("nhai.gov.in", "ihmcl.co.in", "npci.org.in")),
    "Parivahan / e-Challan": (("parivahan", "e-challan", "echallan", "traffic challan"), ("parivahan.gov.in",)),
    "Netflix": (("netflix",), ("netflix.com",)),
    "WhatsApp": (("whatsapp",), ("whatsapp.com", "wa.me", "whatsapp.net")),
    "Instagram": (("instagram",), ("instagram.com", "instagr.am")),
    "Facebook": (("facebook",), ("facebook.com", "fb.com", "fb.me", "meta.com", "messenger.com")),
    "Microsoft": (("microsoft", "outlook", "office 365"), ("microsoft.com", "live.com", "office.com", "microsoftonline.com", "microsoft", "office365.com", "sharepoint.com", "onedrive.com", "onedrive.live.com", "skype.com", "bing.com", "msn.com", "xbox.com", "azure.com", "windows.net", "microsoft365.com", "outlook.com")),
    "Apple": (("apple id", "icloud"), ("apple.com", "icloud.com", "apple", "apps.apple.com", "me.com")),
    "Jio": (("jio",), ("jio.com", "jiocinema.com", "jiohotstar.com")),
    "Airtel": (("airtel",), ("airtel.in", "airtel.com")),
}
OFFICIAL = {d for _, doms in BRANDS.values() for d in doms}
# A few well-known sites with no brand above, so a plain visit to them reads as "no red flags".
KNOWN_GOOD = OFFICIAL | {"google.com", "youtube.com", "wikipedia.org", "github.com", "example.com", "gov.in",
                         "india.gov.in", "cybercrime.gov.in", "sancharsaathi.gov.in", "rbi.org.in", "irctc.co.in",
                         "google", "youtube", "gmail.com", "google.co.in", "zoom.us", "slack.com", "linkedin.com", "x.com",
                         "twitter.com", "openai.com", "chatgpt.com", "claude.ai", "anthropic.com", "notion.so", "dropbox.com",
                         "paytm.com", "phonepe.com", "swiggy.com", "zomato.com", "hotstar.com", "spotify.com"}

NOT_LOOKALIKE = {"amazonaws.com", "cloudfront.net", "googleusercontent.com", "gstatic.com", "googleapis.com"}
SHORTENERS = {"bit.ly", "tinyurl.com", "cutt.ly", "is.gd", "t.ly", "t.co", "rb.gy", "shorturl.at", "tiny.cc",
              "rebrand.ly", "s.id", "ow.ly", "buff.ly", "bitly.ws", "goo.su", "v.gd", "shorturl.asia", "clck.ru"}
RISKY_TLDS = {"xyz", "top", "icu", "click", "live", "buzz", "cyou", "rest", "shop", "sbs", "cfd", "lol", "monster",
              "quest", "online", "site", "fun", "work", "support", "info", "vip", "gq", "tk", "ml", "cf", "ga", "pw"}
FREE_HOSTS = ("web.app", "firebaseapp.com", "vercel.app", "netlify.app", "pages.dev", "workers.dev", "glitch.me",
              "github.io", "ngrok-free.app", "ngrok.io", "ngrok.app", "000webhostapp.com", "weebly.com", "wixsite.com",
              "blogspot.com", "sites.google.com", "onrender.com", "repl.co", "trycloudflare.com", "herokuapp.com")

SENSITIVE_FIELDS = {
    "OTP": r"\botp\b|one[\s-]?time|verification code",
    "card number": r"card\s*(no|num)|cardnumber|\bccnum|\bcc[-_]?no\b|debit card|credit card",
    "CVV": r"\bcvv\b|\bcvc\b|security code",
    "card expiry": r"expir|\bexp[-_ ]?(date|month|year)?\b|\bmm\s*/\s*yy",
    "UPI PIN / MPIN": r"upi\s*pin|\bmpin\b|\bupipin\b|\bm-pin\b",
    "ATM PIN": r"atm\s*pin|\bpin\b",
    "net banking password": r"password|passcode|\bpwd\b",
    "Aadhaar number": r"aadh?aar|\buid\b",
    "PAN": r"\bpan\b|pan\s*(no|card|number)",
}
URGENCY = r"(urgent|immediately|within 24 ?h|today only|last (warning|chance|reminder)|account (will be )?(blocked|suspended|deactivated)|kyc (update|expired|pending)|disconnect(ed|ion)? (tonight|today)|power (will be )?cut|parcel (is )?(on hold|held|undelivered)|redeliver|pay (rs\.?|₹|inr)\s?\d+|reward points|refund (approved|pending)|you (have )?won|lottery|lucky draw|work from home|part[- ]time job|earn ₹?\d|loan approved|electricity bill)"
APK = r"\.apk\b|install (the )?app|download (the )?app"
PHONE = r"(call|whatsapp|contact)[^\n]{0,20}(\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}"


@dataclass
class Finding:
    points: int
    reason: str
    key: str


@dataclass
class Assessment:
    findings: list[Finding] = field(default_factory=list)
    brand: str | None = None
    official: str | None = None

    def add(self, points: int, reason: str, key: str) -> None:
        if not any(f.key == key for f in self.findings):
            self.findings.append(Finding(points, reason, key))

    @property
    def score(self) -> int:
        return sum(f.points for f in self.findings)


# Where each signal comes from, and what to look for next time.
SIGNAL_INFO = {
    "imperson": ("Who it claims to be", "A message that names a bank, courier or shop but links to a site made days ago is pretending to be them."),
    "lookalike": ("Link address", "Read the address right to left: the real brand name sits just before .com / .in, not in front of a dash."),
    "tld": ("Link address", "Banks and big shops use their own .com or .in address, not cheap endings like .top or .xyz."),
    "freehost": ("Link address", "A brand page on a free site builder (blogspot, gitbook, weebly) is never the real company."),
    "young": ("Link address", "Real brand sites are years old. A site made last month that asks you to log in is a red flag."),
    "redirects": ("Link address", "A link that bounces through several sites is trying to hide where it really goes."),
    "nohttps": ("Link address", "Never type details into a page without the padlock (https)."),
    "sensitive": ("The page", "No real bank or courier asks for OTP, card, PIN or Aadhaar on a page you reached from a message."),
    "apk": ("The page", "Only install apps from the Play Store or App Store, never from a link in a message."),
    "download": ("The page", "Don't open files that download by themselves from a message link."),
    "urgency": ("Message wording", "Pressure words like 'blocked today' or 'pay now' are there to stop you thinking. Slow down."),
    "sensitive_msg": ("Message wording", "A message asking for OTP, PIN or card details is always a scam."),
    "secret": ("Message wording", "Nobody real ever needs your OTP, PIN or password. Not even the bank."),
    "apk_text": ("Message wording", "A message telling you to install an app is a common way to take over phones."),
    "phone": ("Sender / contact", "Banks text from short sender IDs (like AX-SBIINB), not 10-digit mobile numbers or WhatsApp."),
    "feed": ("Known lists", "If a link is already on a phishing list, the page has fooled people before. Never type anything into it."),
    "dead": ("Link address", "A brand look-alike that has already vanished was almost certainly a scam. The next one will look the same."),
    "brand": ("Message wording", "Scams name a big brand to look trustworthy. Check on the brand's own app instead."),
}
SENDER_TIP = "Check who sent it: real banks and couriers text from short sender IDs (like AX-SBIINB), not a personal mobile number."


def signals(a: "Assessment") -> list[dict]:
    """Each signal with its points, where it came from and a tip, biggest first."""
    out = []
    for f in sorted(a.findings, key=lambda f: -f.points):
        area, tip = SIGNAL_INFO.get(f.key, ("Other", ""))
        out.append({"points": f.points, "reason": f.reason, "area": area, "tip": tip, "key": f.key})
    return out


def _lev(a: str, b: str) -> int:
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def official_site(brand: str) -> str:
    """The official domain to show people: the first one that looks like a web address."""
    doms = BRANDS[brand][1]
    return next((d for d in doms if "." in d), doms[0])


def official_brand(host: str) -> str | None:
    """The brand whose official site this is, if any."""
    host = (host or "").lower()
    for brand, (_, doms) in BRANDS.items():
        if any(host == d or host.endswith("." + d) for d in doms):
            return brand
    return None


def is_official(host: str) -> bool:
    host = host.lower()
    return any(host == d or host.endswith("." + d) for d in OFFICIAL)


# Pages anyone can publish on a big company's address (forms, shared docs). Never trusted, however popular.
USER_CONTENT = ("docs.google.com", "forms.gle", "sites.google.com", "drive.google.com", "forms.office.com",
                "forms.cloud.microsoft", "sharepoint.com", "1drv.ms", "onedrive.live.com", "dropbox.com",
                "notion.site", "canva.site", "linktr.ee", "t.me", "telegra.ph", "wa.me", "bit.ly")
# Company-owned endings: only that company can register under them.
BRAND_TLDS = {"microsoft", "google", "apple", "amazon", "youtube", "android", "chrome", "gmail", "windows", "xbox",
              "bing", "azure", "office", "skype", "aws", "kindle", "prime", "audible", "netflix", "sony", "samsung",
              "bmw", "audi", "hsbc", "barclays", "citi", "visa", "dell", "ibm", "intel", "nike", "jio", "tata", "airtel", "sbi"}


def _load_popular():
    import pathlib
    p = pathlib.Path(__file__).with_name("data") / "popular.txt"
    try:
        return {l.strip() for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")}
    except OSError:
        return set()


POPULAR = _load_popular()


def user_content(host: str) -> bool:
    host = (host or "").lower()
    return any(host == d or host.endswith("." + d) for d in USER_CONTENT + FREE_HOSTS)


def trusted(host: str) -> bool:
    """Official brand sites, company-owned endings, and the ~8,000 most-visited sites.

    Their own forms (search boxes, logins) are normal. Pages anyone can publish (forms, free hosting) never count.
    """
    host = (host or "").lower().rstrip(".")
    if not host or user_content(host):
        return False
    if is_official(host) or any(host == d or host.endswith("." + d) for d in KNOWN_GOOD):
        return True
    if host.rsplit(".", 1)[-1] in BRAND_TLDS:
        return True
    from .urls import registered_domain
    return registered_domain(host) in POPULAR


def brand_in_text(text: str) -> str | None:
    t = (text or "").lower()
    for brand, (names, _) in BRANDS.items():
        if any(re.search(rf"(?<![a-z]){re.escape(n)}(?![a-z])", t) for n in names):
            return brand
    return None


def lookalike(host: str) -> tuple[str, str] | None:
    """(brand, real domain) when host borrows a brand name or is 1-2 letters off a real domain."""
    host = host.lower()
    if is_official(host) or registered_domain(host) in NOT_LOOKALIKE:
        return None
    reg = registered_domain(host)
    label = reg.split(".")[0]
    if host.startswith("xn--") or ".xn--" in host:
        return ("a brand (uses look-alike letters)", "")
    for brand, (names, doms) in BRANDS.items():
        for d in doms:
            core = d.split(".")[0]
            if len(core) >= 6 and core != label and _lev(label, core) <= (1 if len(core) < 8 else 2):
                return brand, d
        tokens = [t for t in re.split(r"[-.]", host) if t]
        for n in names:
            key = n.replace(" ", "")
            if len(key) >= 5 and key in host.replace("-", "").replace(".", ""):
                return brand, official_site(brand)
            if len(key) >= 3 and any(t == key or t.startswith(key) or t.endswith(key) for t in tokens):
                return brand, official_site(brand)
    return None


def score_url(url_host: str, final_host: str | None, probe: dict | None, age_days: int | None,
              message_text: str = "") -> Assessment:
    a = Assessment()
    final_host = (final_host or url_host).lower()
    final_reg = registered_domain(final_host)
    page_text = " ".join(str((probe or {}).get(k) or "") for k in ("title", "text"))
    hops = (probe or {}).get("hops") or []

    la = lookalike(final_host) or lookalike(url_host)
    if la:
        a.brand, a.official = la
        real = f" (real site: {la[1]})" if la[1] else ""
        a.add(35, f"pretends to be {la[0]}{real}", "lookalike")

    brand_seen = brand_in_text(page_text)
    if brand_seen and not trusted(final_host) and not a.brand:
        a.brand = brand_seen
        a.official = official_site(brand_seen)

    fields = (probe or {}).get("fields") or []
    blob = " ".join(" ".join(str(f.get(k, "")) for k in ("name", "id", "placeholder", "label", "type")) for f in fields).lower()
    asked = [label for label, rx in SENSITIVE_FIELDS.items() if re.search(rx, blob)]
    if any(f.get("type") == "password" for f in fields) and "net banking password" not in asked:
        asked.append("password")
    if asked and not trusted(final_host):
        a.add(50, "asks for " + " + ".join(asked[:3]), "sensitive")
    elif asked and trusted(final_host):
        pass  # the real bank asking for a password is normal
    if not asked and not trusted(final_host) and (a.brand or a.score):
        in_msg = [label for label in ("OTP", "CVV", "UPI PIN / MPIN", "Aadhaar number")
                  if re.search(SENSITIVE_FIELDS[label], message_text or "", re.I)]
        if in_msg:
            a.add(20, "the message asks you to enter your " + " / ".join(in_msg), "sensitive_msg")

    if age_days is not None and age_days < 30 and not trusted(final_host):
        a.add(25, "website was registered today" if age_days == 0
              else f"website is only {age_days} day{'s' if age_days != 1 else ''} old", "young")
    elif age_days is not None and age_days < 180 and not trusted(final_host) and (a.brand or asked):
        a.add(10, f"website is only {age_days // 30} months old", "young")

    dl = (probe or {}).get("download")
    if dl and str(dl).lower().endswith(".apk"):
        a.add(40, f"tries to install an Android app ({dl})", "apk")
    elif dl:
        a.add(15, f"starts a file download ({dl})", "download")
    if re.search(APK, page_text, re.I) and not trusted(final_host):
        a.add(15, "tells you to install an app from outside the Play Store", "apk_text")

    hosts = []
    for h in hops:
        hh = (h.get("url") or "").split("/")[2:3]
        if hh and hh[0] not in hosts:
            hosts.append(hh[0])
    if len(hosts) >= 3 and not trusted(final_host):
        a.add(15, f"bounces through {len(hosts) - 1} other sites before landing", "redirects")

    tld = final_reg.rsplit(".", 1)[-1]
    if tld in RISKY_TLDS and (a.brand or asked):
        a.add(10, f"uses a cheap .{tld} address for a {a.brand or 'login'} page", "tld")
    if any(final_host == fh or final_host.endswith("." + fh) for fh in FREE_HOSTS) and (a.brand or asked):
        a.add(10, "hosted on a free website builder, not a company site", "freehost")

    final_url = (probe or {}).get("final_url") or ""
    if final_url.startswith("http://") and asked:
        a.add(15, "asks for details over an unencrypted (http) page", "nohttps")

    if re.search(URGENCY, page_text + " " + message_text, re.I):
        a.add(10, "uses pressure words (blocked, pay now, KYC expired, parcel held …)", "urgency")
    if re.search(PHONE, message_text, re.I):
        a.add(5, "asks you to call or WhatsApp a mobile number", "phone")
    return a


def score_text_only(text: str) -> Assessment:
    a = Assessment()
    if re.search(URGENCY, text, re.I):
        a.add(25, "uses pressure words (blocked, pay now, KYC expired, parcel held …)", "urgency")
    b = brand_in_text(text)
    if b:
        a.brand = b
        a.add(10, f"mentions {b}", "brand")
    if re.search(APK, text, re.I):
        a.add(25, "tells you to install an app", "apk_text")
    if re.search(PHONE, text, re.I):
        a.add(15, "asks you to call or WhatsApp a mobile number", "phone")
    if re.search(r"\b(otp|cvv|upi pin|mpin|password)\b", text, re.I):
        a.add(25, "asks for an OTP, PIN or password", "secret")
    return a


SCAM, SUSPICIOUS, SAFE, UNKNOWN = "SCAM", "SUSPICIOUS", "NO RED FLAGS", "COULDN'T OPEN"


def verdict(score: int, *, opened: bool, has_strong: bool) -> str:
    if score >= 60:
        return SCAM
    if score >= 25:
        return SUSPICIOUS
    if not opened:
        return UNKNOWN if not has_strong else SUSPICIOUS
    return SAFE
