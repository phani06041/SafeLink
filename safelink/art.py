"""Hand-drawn SVG art for the festive SafeLink theme: Pip the snow owl and India's most wanted scammers.

Everything is inline SVG so the page needs no image files and stays sharp at any size.
"""

from __future__ import annotations

INK = "#2B1B1E"


def owl() -> str:
    """Pip the snow owl, sitting, holding a magnifying glass. Expressions are toggled by a class on a parent:
    .owl-alarm (wide eyes, raised brows) and .owl-happy (smiling closed eyes)."""
    return f"""<svg class="owl" viewBox="0 0 180 200" role="img" aria-label="Pip the snow owl">
<defs>
 <radialGradient id="owlBody" cx="45%" cy="35%" r="70%"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#DCE6EE"/></radialGradient>
 <radialGradient id="owlLens" cx="35%" cy="30%" r="80%"><stop offset="0" stop-color="#E9FBFF" stop-opacity=".95"/><stop offset="1" stop-color="#9FD3E6" stop-opacity=".55"/></radialGradient>
</defs>
<ellipse cx="90" cy="192" rx="58" ry="7" fill="#000" opacity=".22"/>
<!-- feet -->
<path d="M68 186c-6 0-9 4-9 6h22c0-3-5-6-13-6zM112 186c-8 0-13 3-13 6h22c0-2-3-6-9-6z" fill="#E7A93B"/>
<!-- body -->
<path d="M90 30c-40 0-62 34-62 82 0 46 26 78 62 78s62-32 62-78c0-48-22-82-62-82z" fill="url(#owlBody)" stroke="#B9C7D3" stroke-width="2"/>
<!-- ear tufts -->
<path d="M44 54 34 22 66 40z" fill="#EEF3F7" stroke="#B9C7D3" stroke-width="2" stroke-linejoin="round"/>
<path d="M136 54 146 22 114 40z" fill="#EEF3F7" stroke="#B9C7D3" stroke-width="2" stroke-linejoin="round"/>
<!-- belly speckles -->
<g fill="none" stroke="#B9C7D3" stroke-width="2.2" stroke-linecap="round">
 <path d="M70 138q5 5 10 0M90 132q5 5 10 0M110 138q5 5 10 0M78 154q5 5 10 0M98 154q5 5 10 0M88 170q5 5 10 0"/>
</g>
<!-- wings -->
<path d="M32 104c-10 18-8 46 10 62 4-20 6-40 0-62z" fill="#E3EAF0" stroke="#B9C7D3" stroke-width="2"/>
<path d="M148 104c10 18 8 46-10 62-4-20-6-40 0-62z" fill="#E3EAF0" stroke="#B9C7D3" stroke-width="2"/>
<!-- face discs -->
<circle cx="66" cy="74" r="24" fill="#F6F9FB" stroke="#C9D5DF" stroke-width="2"/>
<circle cx="114" cy="74" r="24" fill="#F6F9FB" stroke="#C9D5DF" stroke-width="2"/>
<!-- eyes: normal / alarm share the whites; happy swaps them for arcs -->
<g class="eyes-open">
 <circle cx="66" cy="74" r="15" fill="#fff" stroke="#D9B26F" stroke-width="4"/>
 <circle cx="114" cy="74" r="15" fill="#fff" stroke="#D9B26F" stroke-width="4"/>
 <g class="pupils"><circle cx="69" cy="76" r="7.5" fill="{INK}"/><circle cx="117" cy="76" r="7.5" fill="{INK}"/>
 <circle cx="71.5" cy="73" r="2.4" fill="#fff"/><circle cx="119.5" cy="73" r="2.4" fill="#fff"/></g>
</g>
<g class="eyes-happy" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round">
 <path d="M55 78q11-12 22 0M103 78q11-12 22 0"/>
</g>
<g class="brows" fill="none" stroke="#8FA1B1" stroke-width="4" stroke-linecap="round">
 <path d="M50 50l26 8M130 50l-26 8"/>
</g>
<!-- beak -->
<path d="M90 86l-8 10 8 12 8-12z" fill="#E7A93B" stroke="#C88A22" stroke-width="1.5" stroke-linejoin="round"/>
<!-- cheeks -->
<ellipse cx="50" cy="96" rx="7" ry="4" fill="#F4A6A6" opacity=".6"/><ellipse cx="130" cy="96" rx="7" ry="4" fill="#F4A6A6" opacity=".6"/>
<!-- scarf -->
<path d="M44 112c26 14 66 14 92 0l4 14c-30 16-70 16-100 0z" fill="#C8323F"/>
<path d="M54 118l4 14M70 122l2 14M90 123v14M110 122l-2 14M126 118l-4 14" stroke="#D9B26F" stroke-width="3"/>
<path d="M118 126l10 40-16-2-6-34z" fill="#B02A36"/><path d="M114 150l12 2M116 158l11 1" stroke="#D9B26F" stroke-width="3"/>
<!-- magnifying glass -->
<g class="lens">
 <path d="M38 168 18 188" stroke="#7A5A2E" stroke-width="9" stroke-linecap="round"/>
 <circle cx="48" cy="156" r="18" fill="url(#owlLens)" stroke="#D9B26F" stroke-width="6"/>
 <path d="M40 148q6-6 14-3" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" opacity=".9"/>
</g>
</svg>"""


def _santa_hat(tilt: int = -8) -> str:
    return f"""<g transform="rotate({tilt} 60 40)">
<path d="M24 46c4-24 22-38 44-36 14 2 26 12 32 30-8-6-16-6-20 0z" fill="#C8323F"/>
<path d="M68 10c16-2 30 8 34 26 2 8-4 12-8 8" fill="#C8323F"/>
<circle cx="98" cy="46" r="8" fill="#FFF4E0"/>
<rect x="18" y="40" width="70" height="13" rx="6.5" fill="#FFF4E0"/>
</g>"""


def _face(skin: str, eyes: str = "shifty", mouth: str = "smirk") -> str:
    out = f'<circle cx="60" cy="70" r="33" fill="{skin}"/>'
    out += f'<ellipse cx="27" cy="72" rx="6" ry="8" fill="{skin}"/><ellipse cx="93" cy="72" rx="6" ry="8" fill="{skin}"/>'
    if eyes == "shifty":
        out += (f'<ellipse cx="47" cy="68" rx="6" ry="4.5" fill="#fff"/><ellipse cx="73" cy="68" rx="6" ry="4.5" fill="#fff"/>'
                f'<circle cx="50" cy="69" r="3" fill="{INK}"/><circle cx="76" cy="69" r="3" fill="{INK}"/>'
                f'<path d="M40 64q7-4 14 1M66 65q7-5 14-1" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    elif eyes == "wink":
        out += (f'<ellipse cx="47" cy="68" rx="6" ry="5" fill="#fff"/><circle cx="48" cy="69" r="3.2" fill="{INK}"/>'
                f'<path d="M67 69q6-5 12 0" stroke="{INK}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
                f'<path d="M40 61q7-4 14 0" stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    if mouth == "smirk":
        out += f'<path d="M48 86q10 6 22-3" stroke="{INK}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
    elif mouth == "grin":
        out += f'<path d="M45 83q15 14 30 0z" fill="{INK}"/><path d="M50 84h20" stroke="#fff" stroke-width="3"/>'
    out += f'<ellipse cx="38" cy="80" rx="5" ry="3" fill="#E0827A" opacity=".45"/><ellipse cx="82" cy="80" rx="5" ry="3" fill="#E0827A" opacity=".45"/>'
    return out


def _body(color: str) -> str:
    return f'<path d="M22 120c4-18 20-24 38-24s34 6 38 24z" fill="{color}"/>'


ROGUES = [
    {
        "key": "customs", "name": "Customs Chacha", "wanted": "Fake parcel and customs fees",
        "tell": "A real courier never texts you a link to pay a fee.", "skin": "#C68B59", "shirt": "#7A5A2E",
        "extra": ('<path d="M38 90q22 12 44 0q-8 8-22 8t-22-8z" fill="#2B1B1E"/>'  # big moustache
                  '<g transform="translate(78 88) rotate(8)"><rect width="30" height="24" rx="3" fill="#D9A66B"/>'
                  '<rect x="12" width="6" height="24" fill="#C8323F"/><text x="15" y="17" font-size="8" font-weight="800" '
                  'text-anchor="middle" fill="#fff" font-family="Inter,sans-serif">₹25</text></g>'),
        "eyes": "shifty", "mouth": "none",
    },
    {
        "key": "kyc", "name": "KYC Khiladi", "wanted": "Fake bank KYC updates",
        "tell": "Banks never ask you to update KYC through a link.", "skin": "#E1A97E", "shirt": "#2D4A7A",
        "extra": ('<rect x="35" y="61" width="22" height="13" rx="5" fill="#1B1B22"/><rect x="63" y="61" width="22" height="13" rx="5" fill="#1B1B22"/>'
                  '<path d="M57 66h6" stroke="#1B1B22" stroke-width="3"/>'
                  '<path d="M60 96v12" stroke="#D9B26F" stroke-width="2"/><rect x="48" y="106" width="24" height="14" rx="2" fill="#fff"/>'
                  '<text x="60" y="116" font-size="7" font-weight="800" text-anchor="middle" fill="#2D4A7A" font-family="Inter,sans-serif">BANK</text>'),
        "eyes": "none", "mouth": "smirk",
    },
    {
        "key": "bijli", "name": "Bijli Bandit", "wanted": "\u201cPower cut tonight\u201d bill scams",
        "tell": "Electricity boards don't send a mobile number to call.", "skin": "#B9784E", "shirt": "#3E3A4F",
        "extra": ('<path d="M30 60q30-14 60 0l-2 14q-28-8-56 0z" fill="#1B1B22"/>'
                  '<ellipse cx="47" cy="67" rx="5" ry="4" fill="#fff"/><ellipse cx="73" cy="67" rx="5" ry="4" fill="#fff"/>'
                  f'<circle cx="49" cy="68" r="2.6" fill="{INK}"/><circle cx="75" cy="68" r="2.6" fill="{INK}"/>'
                  '<path d="M92 84l-10 18h9l-6 16 16-22h-9l6-12z" fill="#F4C95D" stroke="#C88A22" stroke-width="1.5"/>'),
        "eyes": "none", "mouth": "grin",
    },
    {
        "key": "challan", "name": "Challan Chor", "wanted": "Fake traffic fines and FASTag",
        "tell": "Pay challans only on parivahan.gov.in, never a texted link.", "skin": "#D49A6A", "shirt": "#2F6B4F",
        "extra": ('<path d="M26 44q34-16 68 0v8H26z" fill="#2F3A5C"/><rect x="50" y="38" width="20" height="9" rx="2" fill="#D9B26F"/>'
                  '<g transform="translate(80 92) rotate(-10)"><rect width="26" height="20" rx="3" fill="#fff" stroke="#C8323F" stroke-width="2"/>'
                  '<text x="13" y="13" font-size="7" font-weight="800" text-anchor="middle" fill="#C8323F" font-family="Inter,sans-serif">FINE</text></g>'),
        "eyes": "shifty", "mouth": "smirk", "hat": False,
    },
    {
        "key": "lottery", "name": "Lottery Lootera", "wanted": "\u201cYou won \u20b925 lakh\u201d prizes",
        "tell": "If you never entered, you didn't win. Never pay to claim.", "skin": "#C98F63", "shirt": "#6B2E5C",
        "extra": ('<path d="M36 100q24 14 48 0" stroke="#D9B26F" stroke-width="4" fill="none"/>'
                  '<circle cx="60" cy="110" r="9" fill="#F4C95D" stroke="#C88A22" stroke-width="2"/>'
                  '<text x="60" y="114" font-size="10" font-weight="900" text-anchor="middle" fill="#7A5A2E" font-family="Inter,sans-serif">₹</text>'),
        "eyes": "wink", "mouth": "grin",
    },
    {
        "key": "otp", "name": "OTP Chor", "wanted": "Stealing one-time codes",
        "tell": "Nobody real ever needs your OTP. Not even the bank.", "skin": "#A86F48", "shirt": "#24242E",
        "extra": ('<path d="M30 76q30 22 60 0v14q-30 18-60 0z" fill="#C8323F"/>'
                  '<g transform="translate(84 88) rotate(12)"><rect width="18" height="30" rx="4" fill="#1B1B22"/>'
                  '<rect x="2" y="4" width="14" height="20" rx="2" fill="#9FE0C9"/>'
                  '<text x="9" y="17" font-size="6" font-weight="900" text-anchor="middle" fill="#14402F" font-family="Inter,sans-serif">OTP</text></g>'),
        "eyes": "shifty", "mouth": "none",
    },
]


def rogue_svg(r: dict) -> str:
    parts = [f'<svg viewBox="0 0 120 120" role="img" aria-label="{r["name"]}">', _body(r["shirt"]),
             _face(r["skin"], r.get("eyes", "shifty"), r.get("mouth", "smirk"))]
    parts.append(r["extra"])
    if r.get("hat", True):
        parts.append(_santa_hat())
    parts.append("</svg>")
    return "".join(parts)


_COURIERS = {"India Post", "Delhivery", "Blue Dart", "FedEx", "DHL", "Aramex", "Ekart", "DTDC"}
_BANKS = {"SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak", "Punjab National Bank", "Bank of Baroda", "Canara Bank",
          "Paytm", "PhonePe", "Google Pay", "BHIM / NPCI", "UIDAI / Aadhaar", "EPFO", "Income Tax Dept"}
_POWER = {"BESCOM", "TNEB / TANGEDCO", "MSEDCL", "Tata Power"}
_CHALLAN = {"FASTag / NHAI", "Parivahan / e-Challan"}


def rogues_for(row: dict) -> set[str]:
    """Which wanted-poster villains a finished SCAM / SUSPICIOUS check counts towards (can be more than one)."""
    if row.get("verdict") not in ("SCAM", "SUSPICIOUS"):
        return set()
    brand = row.get("brand") or ""
    res = row.get("result") or {}
    # Only what identifies the site itself: its address and page title. Generic reasons ("pressure words: KYC expired,
    # parcel held …") would count every scam towards every poster.
    blob = " ".join([row.get("display") or "", row.get("final_display") or "", str(res.get("title") or "")]).lower()
    asks = " ".join(r for r in (res.get("reasons") or []) if r.startswith("asks for") or "asks you to enter" in r).lower()
    out = set()
    if brand in _COURIERS or any(w in blob for w in ("parcel", "customs", "courier", "track")):
        out.add("customs")
    if brand in _BANKS or "kyc" in blob:
        out.add("kyc")
    if brand in _POWER or any(w in blob for w in ("bijli", "electric", "power-bill", "powerbill")):
        out.add("bijli")
    if brand in _CHALLAN or any(w in blob for w in ("challan", "fastag")):
        out.add("challan")
    if any(w in blob for w in ("lottery", "kbc", "prize", "winner", "lucky", "jackpot")):
        out.add("lottery")
    if "otp" in asks or "otp" in blob:
        out.add("otp")
    return out
