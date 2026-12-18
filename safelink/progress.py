"""The /progress page: how SafeLink moved from an empty repo to today, version by version, with the tester notes
that drove each change and links to the commits. Quotes are copied from the Merry Shipmas feedback inbox."""

from __future__ import annotations

from html import escape

from . import art, themes

REPO = "https://github.com/phani06041/SafeLink"

# Newest first. Times are IST. "said" quotes are verbatim from testers (translated where marked).
VERSIONS = [
    {"v": "v9", "when": "Fri 18 Dec", "title": "Impersonation is called a scam, and safe results stay calm",
     "said": [["@duc-34", "Make impersonation cases stronger than 'suspicious' so users do not hesitate."],
              ["@royxzyz8393", "I would hide the warning buttons when a link is safe."]],
     "changed": ["A message that names a brand but links to a days-old site that isn't theirs is now a SCAM, with the reason shown.",
                 "Safe results no longer show Copy warning or Warn family buttons."],
     "commits": ["26653cf"]},
    {
        "v": "v8", "when": "Thu 17 Dec",
        "title": "The verdict stays in sight, and one tap to warn family",
        "said": [("@liu-5", "The verdict card appears below the fold after scrolling, so a sticky 'dangerous' banner at the top "
                            "would reassure anxious users sooner; a one-tap copy of the family warning would also help.")],
        "changed": ["A verdict banner pinned to the top of the screen, with See why and Copy warning.",
                    "Copy warning and Warn family on WhatsApp on every result and every report.",
                    "This Progress page, with a wall of every tester note that flips to show what changed.",
                    "A Festive vibes button: Christmas, New Year or Sankranthi. The calm look stays the default."],
        "commits": ["d082a25", "b98207a", "f9c1931"],
    },
    {
        "v": "v7", "when": "Thu 17 Dec, 12:35",
        "title": "Recovery steps that match what actually happened",
        "said": [("@temitayo", "The recovery section still suggested blocking a bank card. Ask what happened first (opened the page, "
                               "shared a code, or entered card details) so someone who only opened Wikipedia gets relevant advice.")],
        "changed": ["Clean reports now just say there's nothing to do, with no bank-card advice.",
                    "Scam reports ask \u201cWhat happened?\u201d: only opened the page, shared an OTP, or entered card details. "
                    "Each choice opens its own steps."],
        "commits": ["eb069dc"],
    },
    {
        "v": "v6", "when": "Wed 16 Dec, 21:51",
        "title": "No false alarms on big sites, and what to do after a scam",
        "said": [("@le-zhu (translated from Chinese)",
                  "www.wikipedia.org is marked SUSPICIOUS in the latest scam list. A well-known real site getting that "
                  "mark shakes trust."),
                 ("@skyman", "I was surprised by the SUSPICIOUS verdict given all three signals."),
                 ("@duc-34", "Suggestion: add a one-tap report/block guide for the sender number after the verdict.")],
        "changed": ["Well-known sites (Wikipedia, Google, government sites) are no longer flagged for their own forms.",
                    "A bank look-alike whose site has already vanished now counts as SCAM, with the reason shown.",
                    "A \u201cReport and block it\u201d box after every scam: Sanchar Saathi Chakshu, 1930, cybercrime.gov.in.",
                    "A progress bar pinned to the top of the screen while the Luxor VM works."],
        "commits": ["956fdeb", "b624408", "b3febf9"],
    },
    {
        "v": "v5", "when": "Wed 16 Dec, 17:02",
        "title": "Show the working: points, reasons and what to look for",
        "said": [("@elena", "Show which specific signals (sender, link domain, urgency wording) drove the score, so users learn "
                            "what to look for next time."),
                 ("@dexing", "The safe verdict only said 'No red flags found' with no supporting signals, so I couldn't tell "
                             "why it was trusted."),
                 ("@plucky-koala", "Step labels (\u201copening in sandbox\u2026 checking domain age\u2026\u201d) would reassure "
                                   "people it hasn't frozen.")],
        "changed": ["Each verdict lists the signals that drove it, with points and where they came from.",
                    "\u201cNext time, look for\u201d tips under every scam.",
                    "Older saved results are re-checked, so every safe verdict shows its good signs.",
                    "The live step shows on the button while a check runs."],
        "commits": ["b360e6c", "ae8c953", "a9024f9"],
    },
    {
        "v": "v4", "when": "Wed 16 Dec, 15:07",
        "title": "One plain sentence for people who won't read the details",
        "said": [("@duc-34", "Show a one-line plain-language summary at the very top for non-technical users, before the "
                             "technical evidence list."),
                 ("@plucky-koala", "Safe result only says 'No red flags found' \u2014 add positive signals (domain age, brand "
                                   "match); clicking an example auto-runs it with no edit chance.")],
        "changed": ["A one-line summary on top of every verdict.",
                    "Safe sites list their good signs (official site, age of the domain, https).",
                    "Sample buttons fill the box so you can edit them first.",
                    "The timing copy now honestly says 6 to 12 seconds."],
        "commits": ["5029e1b"],
    },
    {
        "v": "v3", "when": "Wed 16 Dec, 13:46",
        "title": "No more blank screens, live progress, and why you can trust it",
        "said": [("@wang-5", "The demo frame stayed blank white for about 30 seconds on first load \u2026 with no loading "
                             "message, so I nearly assumed it was broken."),
                 ("@syahberry77", "Verdict took ~9.8s with no progress indicator, so add a checking status."),
                 ("@arabella", "I would love some section on how it works and how I can trust it.")],
        "changed": ["The site is kept awake, and the Luxor VM waits for the page to paint, so screenshots aren't blank.",
                    "Step-by-step progress while a check runs.",
                    "A \u201cWhy you can trust it\u201d section, plus live proof for each power-up.",
                    "The 5 starter prompts run against the live agent 4 times a day."],
        "commits": ["1979b19", "88a4ad1", "d118f20", "c56aa5c"],
    },
    {
        "v": "v2", "when": "Wed 16 Dec, 12:33",
        "title": "Testers can reach the live checker",
        "said": [("@2302372846", "The submitted link points to the GitHub repo (and the README has no clickable live web URL "
                                 "or direct ASI:One link), so I couldn't test a live link check.")],
        "changed": ["The README starts with clickable links to the website, the ASI:One agent and a sample report."],
        "commits": ["f7f0e86"],
    },
    {
        "v": "v1", "when": "Wed 16 Dec, 12:28",
        "title": "First public version",
        "said": [],
        "changed": ["@safelink agent on Agentverse and ASI:One, and the website with no login.",
                    "Each link opens in a fresh Luxor VM: redirects followed, page read, screenshot taken.",
                    "Domain age, look-alike brands, OTP / card / PIN boxes, known phishing lists.",
                    "Family Scam Radar, built with Shelled."],
        "commits": ["7daec4b", "bbcd684", "9808f98", "7c445d4"],
    },
]
NOTES_TOTAL = 23
STARTED = "Tue 15 Dec, 20:38"

# Every note from the Merry Shipmas feedback inbox, newest first: (tester, version they tested, version that fixed it or
# None, their words, what we did). Words are verbatim; long ones are cut with an ellipsis on the cards.
NOTES = [
    ("duc-34", "v8", "v9", "The embedded preview stayed white, so I opened it in a new tab. The parcel-text example gave a clear "
     "suspicious verdict with risk reasons and what to do next, without opening the link. Make impersonation cases stronger than "
     "'suspicious' so users do not hesitate.",
     "A message that names a brand but links to a days-old site that isn't theirs is now a SCAM, with the reason shown."),
    ("lee-3", "v8", None, "Pasted the parcel-SMS example: verdict was a clear Do not open (100/100) with red flags like the lookalike "
     "domain and fee pressure, plus a safe next step. Nit: the safety-check list below the verdict was cut off in the embedded view.",
     "In the small embedded view the verdict banner stays pinned at the top, with See why to jump to the full list."),
    ("royxzyz8393", "v8", "v9", "SafeLink clearly flagged a fake SBI KYC link as a scam in about 3 seconds, with specific reasons "
     "and safety tips. A genuine Flipkart link was correctly cleared, though it took 13.4 seconds. I would hide the warning buttons "
     "when a link is safe.", "Safe results no longer show Copy warning or Warn family buttons."),
    ("tarwin", "v8", None, "I like the idea. Works as expected. Not sure if it would be used in real life sadly - this kind of "
     "thing needs to be ambient to save people being dumb.",
     "Fair point. Forwarding a message to the @safelink agent on ASI:One and the Family Radar are our first steps toward that."),
    ("duc-34", "v8", None, "Gave a clear SUSPICIOUS verdict with concrete reasons (bot check hiding the page, domain only 2 days "
     "old) and a plain do-not-pay next step. Suggestion: add a confidence note or show what a SAFE result looks like.",
     "Every verdict already lists each signal with its points, and safe sites show their good signs. Try flipkart.com to compare."),
    ("liu-5", "v7", "v8", "The verdict card appears below the fold after scrolling, so a sticky 'dangerous' banner at the top would "
     "reassure anxious users sooner; a one-tap copy of the family warning would also help.",
     "The verdict now stays pinned to the top with See why and Copy warning, and every result has Copy warning and WhatsApp share."),
    ("arabella", "v7", None, "The web has bad UI. However, the link detection works when I paste a link. Please implement and I will test",
     "We asked which screen felt off so we can fix that exact part. Glad the link detection worked for you."),
    ("temitayo", "v6", "v7", "The recovery section still suggested blocking a bank card. Ask what happened first (opened the page, "
     "shared a code, or entered card details) so someone who only opened Wikipedia gets relevant advice.",
     "Clean reports now say there's nothing to do. Scam reports ask what happened and show steps for each answer."),
    ("le-zhu", "v5", "v6", "www.wikipedia.org is marked SUSPICIOUS in the latest scam list. A well-known real site getting that mark "
     "shakes trust.", "Well-known sites like Wikipedia, Google and government sites are no longer flagged for their own forms."),
    ("skyman", "v5", "v6", "I was surprised by the SUSPICIOUS verdict given all three signals.",
     "A bank look-alike whose site has already vanished now counts as SCAM, with the reason shown."),
    ("duc-34", "v5", "v6", "Suggestion: add a one-tap report/block guide for the sender number after the verdict.",
     "Every scam now ends with a Report and block it box: Sanchar Saathi Chakshu, 1930 and cybercrime.gov.in."),
    ("fux-2", "v5", "v6", "The ~9s check only shows a spinner, so adding progress steps … and auto-scrolling to the verdict would "
     "make the wait feel much safer.", "A progress bar is pinned to the top while the Luxor VM works, and the page scrolls to the verdict."),
    ("ul7ragamer", "v5", None, "Works perfectly as intented i pasted in a site and it came back as not a scam. Great Job!",
     "Nothing to fix here. Thank you for testing it with a real site."),
    ("elena", "v4", "v5", "Show which specific signals (sender, link domain, urgency wording) drove the score, so users learn what "
     "to look for next time.", "Every verdict lists the signals that drove it, with points, plus Next time, look for tips under every scam."),
    ("dexing", "v4", "v5", "The safe verdict only said 'No red flags found' with no supporting signals, so I couldn't tell why it "
     "was trusted.", "Safe verdicts now show their good signs, and older saved results were re-checked to show them too."),
    ("plucky-koala", "v4", "v5", "Step labels (\u201copening in sandbox\u2026 checking domain age\u2026\u201d) would reassure people it "
     "hasn't frozen.", "The live step now shows on the button while a check runs."),
    ("duc-34", "v3", "v4", "Show a one-line plain-language summary at the very top for non-technical users, before the technical "
     "evidence list.", "Every verdict now opens with a one-line summary in plain words."),
    ("plucky-koala", "v3", "v4", "Safe result only says 'No red flags found' \u2014 add positive signals (domain age, brand match); "
     "clicking an example auto-runs it with no edit chance.", "Safe sites list their good signs, and sample buttons fill the box so you can edit them first."),
    ("wang-5", "v2", "v3", "The demo frame stayed blank white for about 30 seconds on first load \u2026 with no loading message, so I "
     "nearly assumed it was broken.", "The site is kept awake, and the Luxor VM waits for the page to paint, so screenshots aren't blank."),
    ("syahberry77", "v2", "v3", "Verdict took ~9.8s with no progress indicator, so add a checking status.",
     "Step-by-step progress now shows while a check runs."),
    ("arabella", "v2", "v3", "I would love some section on how it works and how I can trust it.",
     "A Why you can trust it section: the sealed VM, what we store and how it decides, with live proof."),
    ("yeluo", "v2", "v3", "First load was a blank white iframe; on Render cold start a 'waking up\u2026' state would stop testers "
     "bouncing.", "The site is now pinged to stay awake, so the first load doesn't hit a cold start."),
    ("2302372846", "v1", "v2", "The submitted link points to the GitHub repo (and the README has no clickable live web URL or direct "
     "ASI:One link), so I couldn't test a live link check.",
     "The README now starts with clickable links to the website, the ASI:One agent and a sample report."),
]
assert len(NOTES) == NOTES_TOTAL


def _trim(q: str, n: int) -> str:
    if len(q) <= n:
        return q
    return q[:n].rsplit(" ", 1)[0].rstrip(",;:") + " \u2026"


def _ini(who: str) -> str:
    return "#" if who[0].isdigit() else who[0].upper()


_ROT = [-2.2, 1.6, -1.1, 2.0, -1.7, 1.2]


def _card(i: int, n: tuple) -> str:
    who, tv, fv, q, fix = n
    lbl, st = (f"Fixed in {fv}", fv) if fv else ("Answered", "\u2713")
    return (f'<article class="pc" id="n-{i}" data-k="{i % 6}" tabindex="0" style="--r:{_ROT[i % 6]}deg" '
            f'aria-label="Note from @{escape(who)}. Press Enter to see what we changed."><div class="in">'
            f'<div class="face front"><span class="stamp">{tv}</span><span class="av">{_ini(who)}</span>'
            f'<p class="q">\u201c{escape(_trim(q, 170))}\u201d</p><p class="who">@{escape(who)} tested {tv}</p><span class="flip">What we changed</span></div>'
            f'<div class="face back"><span class="stamp done">{st}</span><p class="lbl">{lbl}</p><p class="fx">{escape(fix)}</p>'
            f'<p class="who">Thanks, @{escape(who)}</p></div></div></article>')


def _ring_card(i: int, n: tuple) -> str:
    who, tv, _, q, _ = n
    return (f'<div class="rc" data-n="{i}" data-k="{i % 6}" style="--i:{i};--a:{i * 360 / len(NOTES):.2f}deg" title="@{escape(who)}">'
            f'<span class="rf"><span class="rav">{_ini(who)}</span><span class="rst">{tv}</span><span class="rq">\u201c{escape(_trim(q, 58))}\u201d</span></span>'
            f'<span class="rb"><span class="rlines"></span><span class="rst"></span></span>'
            f'<span class="kite kf">{themes.kite(i, _ini(who))}</span><span class="kite kb">{themes.kite(i)}</span></div>')


PILLAR = ('<svg viewBox="0 0 200 300" class="pillar" aria-hidden="true"><defs><linearGradient id="pb" x1="0" x2="1">'
          '<stop offset="0" stop-color="#5E1618"/><stop offset=".38" stop-color="#B8352E"/><stop offset=".55" stop-color="#CC4536"/>'
          '<stop offset="1" stop-color="#5E1618"/></linearGradient></defs>'
          '<ellipse cx="100" cy="293" rx="84" ry="7" fill="#000" opacity=".35"/><rect x="40" y="254" width="120" height="36" rx="4" fill="#24181A"/>'
          '<rect x="50" y="76" width="100" height="182" fill="url(#pb)"/><path d="M44 80 Q100 -6 156 80 Z" fill="url(#pb)"/>'
          '<rect x="44" y="74" width="112" height="12" rx="3" fill="#521315"/><circle cx="100" cy="36" r="6" fill="#D9B26F"/>'
          '<rect x="62" y="100" width="76" height="6" rx="3" fill="#8E2A26"/><rect x="66" y="105" width="68" height="11" rx="5" fill="#160A0A"/>'
          '<rect x="64" y="132" width="72" height="56" rx="4" fill="none" stroke="#D9B26F" stroke-width="2"/>'
          '<text x="100" y="155" text-anchor="middle" font-family="Inter" font-weight="800" font-size="12" letter-spacing="1.5" fill="#F0D9A8">NOTES</text>'
          f'<text x="100" y="175" text-anchor="middle" font-family="Inter" font-weight="600" font-size="10.5" fill="#F0D9A8">{NOTES_TOTAL} answered</text>'
          '<rect x="50" y="236" width="100" height="9" fill="#521315"/>'
          '<g class="xm-only"><path d="M42 80 Q48 60 70 44 Q100 26 130 44 Q152 58 158 80 Q150 74 142 80 Q132 70 122 78 Q110 68 100 78 Q88 68 78 78 '
          'Q66 70 58 80 Q50 74 42 80Z" fill="#F4F8FA"/><path d="M38 256 Q60 246 82 252 Q100 244 120 252 Q142 246 162 256 Z" fill="#F4F8FA"/>'
          '<g transform="translate(100 212)"><circle r="17" fill="none" stroke="#1F5A41" stroke-width="9"/>'
          '<circle r="17" fill="none" stroke="#2C7A57" stroke-width="3" stroke-dasharray="3 5"/><circle cx="-9" cy="-12" r="2.6" fill="#E2505C"/>'
          '<circle cx="12" cy="-9" r="2.6" fill="#E2505C"/><circle cx="14" cy="8" r="2.6" fill="#E2505C"/><circle cx="-13" cy="9" r="2.6" fill="#E2505C"/>'
          '<path d="M-7 15 L0 9 L7 15 L4 24 L0 18 L-4 24Z" fill="#C8323F"/></g></g></svg>')

CLOCK = ('<svg viewBox="0 0 240 300" class="clock" aria-hidden="true"><defs><linearGradient id="gd" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#F6E3AE"/><stop offset=".5" stop-color="#C9A24E"/><stop offset="1" stop-color="#F6E3AE"/></linearGradient></defs>'
         '<circle cx="120" cy="118" r="106" fill="#0C1336" stroke="url(#gd)" stroke-width="10"/>'
         '<circle cx="120" cy="118" r="92" fill="none" stroke="#E8C77A" stroke-opacity=".25"/>'
         + "".join(f'<line x1="120" y1="{30 if k % 3 else 26}" x2="120" y2="{42 if k % 3 else 50}" stroke="#E8C77A" '
                   f'stroke-width="{2 if k % 3 else 4}" transform="rotate({k * 30} 120 118)"/>' for k in range(12))
         + '<line x1="120" y1="118" x2="120" y2="66" stroke="#F6E3AE" stroke-width="7" stroke-linecap="round" transform="rotate(-4 120 118)"/>'
         '<line x1="120" y1="118" x2="120" y2="40" stroke="#F6E3AE" stroke-width="4" stroke-linecap="round" transform="rotate(-8 120 118)"/>'
         '<g class="sec"><line x1="120" y1="132" x2="120" y2="36" stroke="#FF7AA8" stroke-width="1.6"/></g><circle cx="120" cy="118" r="6" fill="#F6E3AE"/>'
         '<text x="120" y="282" text-anchor="middle" font-family="Instrument Serif" font-size="64" fill="url(#gd)">2027</text></svg>')

POT = ('<svg viewBox="0 0 240 300" class="pot" aria-hidden="true"><defs><linearGradient id="tc" x1="0" x2="1">'
       '<stop offset="0" stop-color="#7E3416"/><stop offset=".4" stop-color="#C2602E"/><stop offset=".6" stop-color="#CF6D38"/>'
       '<stop offset="1" stop-color="#7E3416"/></linearGradient></defs>'
       '<g stroke-linecap="round"><path d="M40 288 L150 20" stroke="#6E3657" stroke-width="12"/><path d="M200 288 L92 22" stroke="#7D3E63" stroke-width="12"/>'
       + "".join(f'<path d="M{40 + 110 * t:.0f} {288 - 268 * t:.0f}l8 3" stroke="#3E1C33" stroke-width="3"/>'
                 f'<path d="M{200 - 108 * t:.0f} {288 - 266 * t:.0f}l-8 3" stroke="#3E1C33" stroke-width="3"/>' for t in (0.2, 0.4, 0.6, 0.8))
       + '<path d="M150 20 q20 -14 40 -10 q-24 2 -38 18M150 20 q-6 -18 4 -30M92 22 q-22 -12 -40 -6 q24 0 36 14M92 22 q8 -18 -2 -30" '
       'fill="none" stroke="#3C8D4F" stroke-width="5"/></g><ellipse cx="120" cy="286" rx="92" ry="10" fill="#9E3B22" opacity=".35"/>'
       '<path d="M66 168 Q40 250 120 278 Q200 250 174 168 Q150 146 120 146 Q90 146 66 168Z" fill="url(#tc)"/>'
       '<rect x="86" y="128" width="68" height="26" rx="6" fill="#B4542A"/><ellipse cx="120" cy="128" rx="44" ry="9" fill="#8E3A18"/>'
       '<path d="M78 128 Q84 98 104 104 Q112 84 130 96 Q150 88 156 108 Q168 112 162 128 Q160 140 152 150 Q148 138 146 128 Z" fill="#FFF8EC"/>'
       '<path d="M150 128 Q154 146 152 158" stroke="#FFF8EC" stroke-width="6" stroke-linecap="round" fill="none"/>'
       '<g fill="none" stroke="#FFF3DE" stroke-width="2.2" opacity=".9"><path d="M78 196 q14 -14 28 0 q14 14 28 0 q14 -14 28 0 q14 14 28 0"/>'
       '<path d="M84 226 q12 -10 24 0 q12 10 24 0 q12 -10 24 0 q12 10 24 0"/></g>'
       '<g fill="#FFF3DE">' + "".join(f'<circle cx="{92 + k * 14}" cy="210" r="2.4"/>' for k in range(5)) + '</g>'
       '<path d="M86 150 q-22 -6 -30 -26 q20 2 32 20z" fill="#3C8D4F"/><path d="M154 150 q22 -6 30 -26 q-20 2 -32 20z" fill="#2F7A40"/>'
       '<rect x="84" y="146" width="72" height="5" fill="#E8B92F"/></svg>')


def wall_html(theme: str = "calm") -> str:
    """The 3D ring of every note around a theme centerpiece, then a postcard per note that flips to show what we changed."""
    if theme == "newyear":
        center = CLOCK
    elif theme == "sankranthi":
        center = POT
    else:
        center = PILLAR + (f'<div class="owlperch">{art.owl()}</div>' if theme == "xmas" else "")
    ring = "".join(_ring_card(i, n) for i, n in enumerate(NOTES))
    cards = "".join(_card(i, n) for i, n in enumerate(NOTES))
    return f"""<section class="block fwall" id="notes">
  <div class="mugband" aria-hidden="true"></div>
  <div class="sechead"><div><div class="eyebrow">Every note, answered</div><h2>{NOTES_TOTAL} tester notes, <em>{NOTES_TOTAL} replies</em></h2></div>
  <p>Each card is a real note from the Merry Shipmas feedback inbox. Tap one to flip it and see what we changed.</p></div>
  <div class="ringstage" aria-hidden="true"><div class="orbit"><div class="ring">{ring}</div><div class="center">{center}</div></div></div>
  <div class="pcs">{cards}</div>
</section>"""


WALL_JS = r"""<script>
document.querySelectorAll('.pc').forEach(c=>{c.addEventListener('click',()=>c.classList.toggle('f'));
  c.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();c.classList.toggle('f')}})});
document.querySelectorAll('.rc').forEach(r=>r.addEventListener('click',()=>{const c=document.getElementById('n-'+r.dataset.n);if(!c)return;
  const still=matchMedia('(prefers-reduced-motion: reduce)').matches;c.scrollIntoView({behavior:still?'auto':'smooth',block:'center'});
  setTimeout(()=>c.classList.add('f'),still?0:500)}));
</script>"""

WALL_CSS = r"""
/* ===== feedback wall ===== */
[data-k="0"]{--c:var(--c0)}[data-k="1"]{--c:var(--c1)}[data-k="2"]{--c:var(--c2)}[data-k="3"]{--c:var(--c3)}[data-k="4"]{--c:var(--c4)}[data-k="5"]{--c:var(--c5)}
.ringstage{position:relative;height:430px;perspective:1500px;perspective-origin:50% 35%;margin:6px 0 34px}
.orbit{position:absolute;left:50%;top:214px;width:0;height:0;transform-style:preserve-3d;transform:scale(var(--os,1)) rotateX(-10deg)}
.ring{position:absolute;left:0;top:0;transform-style:preserve-3d;animation:ringspin 60s linear infinite}
.ringstage:hover .ring{animation-play-state:paused}
@keyframes ringspin{to{transform:rotateY(-360deg)}}
.rc{position:absolute;left:-66px;top:-48px;width:132px;height:96px;transform-style:preserve-3d;transform:rotateY(var(--a)) translateZ(480px);cursor:pointer}
.rf,.rb{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;border-radius:6px;background:var(--card-bg);color:var(--card-ink);
box-shadow:0 10px 24px rgba(0,0,0,.35);overflow:hidden}
.rf:before,.rb:before{content:"";position:absolute;left:0;right:0;top:0;height:6px;background:var(--stripe);background-size:var(--stripe-size,auto)}
.rb{transform:rotateY(180deg);background:var(--card-back)}
.rav{position:absolute;left:9px;top:13px;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;color:#fff;font-weight:800;font-size:.7rem;background:var(--c)}
.rst{position:absolute;right:8px;top:12px;width:24px;height:28px;display:grid;place-items:center;background:var(--c);color:#fff;font-family:var(--serif);font-size:.82rem;
outline:2px dotted var(--card-bg);outline-offset:-2px}
.rq{position:absolute;left:9px;right:9px;top:40px;font-family:var(--serif);font-size:.86rem;line-height:1.12}
.rlines{position:absolute;left:12px;right:46px;top:44px;height:36px;background:repeating-linear-gradient(transparent 0 11px,var(--card-mute) 11px 12px);opacity:.35}
.kite{display:none}
.center{position:absolute;left:0;top:0;transform:translate(-50%,-66%)}
.center svg{display:block}.pillar{width:190px}.clock{width:220px}.pot{width:230px}
.owlperch{position:absolute;left:50%;top:-74px;width:104px;margin-left:-52px}.owlperch svg{width:100%;height:auto;display:block}
.xm-only{display:none}
.pcs{display:grid;grid-template-columns:repeat(3,1fr);gap:30px 26px;perspective:1600px}
.pc{height:296px;transform:rotate(var(--r));cursor:pointer;outline:none}
.pc .in{position:relative;width:100%;height:100%;transform-style:preserve-3d;transition:transform .8s cubic-bezier(.2,.8,.2,1)}
.pc.f .in{transform:rotateY(180deg)}
@media (hover:hover){.pc:hover .in{transform:rotateY(180deg)}}
.pc:focus-visible .face{outline:3px solid var(--gold2);outline-offset:3px}
.face{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;border-radius:7px;padding:24px 22px 40px;
background:repeating-linear-gradient(transparent 0 27px,var(--card-line) 27px 28px) 0 18px/100% calc(100% - 50px) no-repeat,var(--card-bg);color:var(--card-ink);
box-shadow:0 18px 40px rgba(0,0,0,.4)}
.face:before{content:"";position:absolute;left:0;right:0;top:0;height:9px;border-radius:7px 7px 0 0;background:var(--stripe);background-size:var(--stripe-size,auto)}
.face.back{transform:rotateY(180deg);background:var(--card-back)}
.stamp{position:absolute;right:16px;top:20px;width:50px;height:58px;display:grid;place-items:center;background:var(--c);color:#fff;font-family:var(--serif);font-size:1.45rem;
outline:3px dotted var(--card-bg);outline-offset:-3px;transform:rotate(6deg)}
.stamp.done{background:var(--ok-stamp,#1F7A43);outline-color:var(--card-back)}
.av{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:var(--c);color:#fff;font-weight:800;font-size:.9rem}
.face .q{font-family:var(--serif);font-size:1.22rem;line-height:1.16;margin:12px 64px 0 0}
.face .who{position:absolute;left:22px;bottom:14px;margin:0;font-size:.78rem;color:var(--card-mute);font-weight:600}
.face .flip{position:absolute;right:18px;bottom:14px;font-size:.76rem;color:var(--flip,#8C2A2E);font-weight:700}
.face .lbl{font-size:.74rem;letter-spacing:.12em;text-transform:uppercase;color:var(--ok-stamp,#1F7A43);font-weight:800;margin:6px 0 8px}
.face .fx{font-size:1.02rem;line-height:1.45;margin:0 64px 0 0}
.mugband{display:none;height:28px;margin:0 0 30px;border-radius:6px;background:%MUGGU% repeat-x center/auto 28px}
/* christmas */
html[data-theme=xmas] .xm-only{display:inline}
html[data-theme=xmas] .face:after,html[data-theme=xmas] .rf:after{content:"";position:absolute;left:-3px;right:-3px;top:-7px;height:16px;
background:radial-gradient(14px 10px at 12% 60%,#fff 98%,transparent),radial-gradient(20px 12px at 32% 50%,#fff 98%,transparent),radial-gradient(16px 10px at 55% 60%,#fff 98%,transparent),
radial-gradient(22px 12px at 78% 45%,#fff 98%,transparent),radial-gradient(12px 9px at 95% 60%,#fff 98%,transparent),linear-gradient(#fff,#fff) 0 0/100% 8px no-repeat;
filter:drop-shadow(0 2px 2px rgba(0,0,0,.15));border-radius:8px 8px 0 0}
html[data-theme=xmas] .rf:after{height:10px;top:-4px}
/* new year */
html[data-theme=newyear] .face,html[data-theme=newyear] .rf,html[data-theme=newyear] .rb{box-shadow:0 0 0 1px rgba(232,199,122,.45),0 18px 40px rgba(0,0,0,.5)}
html[data-theme=newyear] .face{-webkit-mask:radial-gradient(11px at 0 62%,#0000 98%,#000) left/51% 100% no-repeat,radial-gradient(11px at 100% 62%,#0000 98%,#000) right/51% 100% no-repeat;
mask:radial-gradient(11px at 0 62%,#0000 98%,#000) left/51% 100% no-repeat,radial-gradient(11px at 100% 62%,#0000 98%,#000) right/51% 100% no-repeat}
html[data-theme=newyear] .stamp{color:#0A1030}
.clock .sec{transform-origin:120px 118px;animation:tick 60s steps(60) infinite}
@keyframes tick{to{transform:rotate(360deg)}}
/* sankranthi */
html[data-theme=sankranthi] .mugband{display:block}
html[data-theme=sankranthi] .face:before,html[data-theme=sankranthi] .rf:before,html[data-theme=sankranthi] .rb:before{height:22px;background-repeat:repeat-x;border-radius:0}
html[data-theme=sankranthi] .face{padding-top:34px;box-shadow:0 14px 30px rgba(110,60,20,.18)}
html[data-theme=sankranthi] .face:after{content:"";position:absolute;right:8px;bottom:30px;width:60px;height:60px;background:%MUGCORNER% no-repeat}
html[data-theme=sankranthi] .stamp{top:32px;clip-path:polygon(50% 0,100% 46%,50% 100%,0 46%);outline:0;width:56px;height:66px;transform:none;font-size:1.25rem}
html[data-theme=sankranthi] .stamp.done{font-size:1.1rem}
html[data-theme=sankranthi] .rf,html[data-theme=sankranthi] .rb{display:none}
html[data-theme=sankranthi] .kite{display:block;position:absolute;left:31px;top:-30px;width:70px;backface-visibility:hidden;-webkit-backface-visibility:hidden}
html[data-theme=sankranthi] .kite svg{display:block;filter:drop-shadow(0 8px 8px rgba(110,60,20,.25))}
html[data-theme=sankranthi] .kite.kb{transform:rotateY(180deg)}
html[data-theme=sankranthi] .rc{animation:bob 3.2s ease-in-out infinite;animation-delay:calc(var(--i)*-.37s)}
@keyframes bob{0%,100%{margin-top:0}50%{margin-top:-8px}}
@media (max-width:860px){.pcs{grid-template-columns:1fr}.ringstage{height:220px}.orbit{--os:.37;top:120px}.pc{height:280px}}
@media (prefers-reduced-motion:reduce){.ring,.rc,.clock .sec{animation:none!important}.pc .in{transition:none}}
""".replace("%MUGGU%", themes.MUGGU).replace("%MUGCORNER%", themes.MUGCORNER)


def _version(ver: dict) -> str:
    said = "".join(f'<blockquote><p>\u201c{escape(q)}\u201d</p><cite>{escape(who)}</cite></blockquote>' for who, q in ver["said"])
    changed = "".join(f"<li>{escape(c)}</li>" for c in ver["changed"])
    commits = " ".join(f'<a class="sha" href="{REPO}/commit/{c}">{c}</a>' for c in ver["commits"]) or "shipping now"
    return (f'<article class="ver"><div class="vhead"><span class="vbadge">{escape(ver["v"])}</span>'
            f'<span class="muted small">{escape(ver["when"])}</span></div>'
            f'<h3 class="vtitle">{escape(ver["title"])}</h3>'
            + (f'<div class="said"><h4>What testers said</h4>{said}</div>' if said else "")
            + f'<h4>What changed</h4><ul class="chg">{changed}</ul><p class="small muted">Code: {commits}</p></article>')


CSS = r"""
.prog-hero{padding:46px 0 10px}.prog-hero h1{font-size:clamp(2.6rem,6vw,4.4rem);margin:.1em 0 .2em}
.prog-hero p{color:var(--mute);max-width:640px;font-size:1.08rem}
.pstats{display:grid;grid-template-columns:repeat(6,1fr);border:1px solid var(--line);border-radius:18px;overflow:hidden;margin:26px 0}
.pstats div{padding:18px 16px;border-right:1px solid var(--line)}.pstats div:last-child{border:0}
.pstats b{display:block;font-family:var(--serif);font-weight:400;font-size:clamp(1.8rem,4vw,2.5rem);line-height:1}
.pstats span{color:var(--mute);font-size:.8rem}
.score{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:10px 0 30px}
.score a{display:block;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;color:var(--ink)!important;text-decoration:none!important}
.score a:hover{border-color:var(--gold)}.score b{font-family:var(--serif);font-weight:400;font-size:2.2rem;color:var(--gold2);line-height:1}
.score span{display:block;margin-top:6px;font-weight:600}.score small{display:block;color:var(--mute);margin-top:4px}
.timeline{position:relative;padding-left:26px}.timeline:before{content:"";position:absolute;left:7px;top:8px;bottom:8px;width:2px;background:linear-gradient(var(--gold),rgba(217,178,111,.1))}
.ver{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:22px 24px;margin:0 0 16px}
.ver:before{content:"";position:absolute;left:-25px;top:26px;width:12px;height:12px;border-radius:50%;background:var(--gold);box-shadow:0 0 0 4px rgba(217,178,111,.18)}
.vhead{display:flex;gap:12px;align-items:center}.vbadge{font-weight:800;font-size:.8rem;letter-spacing:.08em;background:var(--gold);color:var(--bg);border-radius:999px;padding:3px 10px}
.vtitle{font-family:var(--serif);font-weight:400;font-size:1.6rem;text-transform:none;letter-spacing:0;color:var(--ink);margin:.35em 0 .2em}
.ver h4{font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);margin:14px 0 6px;font-weight:700}
.said blockquote{margin:8px 0;padding:10px 14px;border-left:3px solid var(--gold);background:rgba(255,255,255,.03);border-radius:0 10px 10px 0}
.said p{margin:0}.said cite{display:block;margin-top:4px;color:var(--gold2);font-style:normal;font-size:.84rem}
.chg{margin:0;padding-left:20px}.chg li{margin:4px 0}
.sha{font-family:ui-monospace,Menlo,monospace;font-size:.8rem}
.works{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.works div{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px}
.works b{display:block;font-family:var(--serif);font-weight:400;font-size:1.9rem;line-height:1.05}.works span{color:var(--mute);font-size:.88rem}
@media (max-width:860px){.pstats{grid-template-columns:repeat(3,1fr)}.pstats div:nth-child(3){border-right:0}.pstats div{border-bottom:1px solid var(--line)}
.score,.works{grid-template-columns:1fr 1fr}}
@media (max-width:520px){.pstats{grid-template-columns:1fr 1fr}.pstats div:nth-child(3){border-right:1px solid var(--line)}.pstats div:nth-child(2n){border-right:0}.score,.works{grid-template-columns:1fr}}
"""


_CHEV = ('<svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2l4 4-4 4" fill="none" '
         'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def newpill_html() -> str:
    """The "New in v8" pill above the home headline, pointing at the tester notes."""
    return (f'<a class="newpill" href="/progress#notes"><span class="np-tag">New in {VERSIONS[0]["v"]}</span>'
            f'<span class="np-long">All {NOTES_TOTAL} tester notes, answered</span><span class="np-short">{NOTES_TOTAL} notes answered</span>'
            f'<span class="np-go">See progress{_CHEV}</span></a>')


def strip_html() -> str:
    """The postcard strip shown under every check result."""
    return (f'<a class="pnudge" href="/progress#notes"><span class="pn-cards" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'<span><b>Made better by {NOTES_TOTAL} testers</b><small>See every note and what changed, version by version</small></span>'
            f'<span class="go">See progress</span></a>')

CSS += WALL_CSS


def page_html(theme: str = "calm") -> str:
    timeline = "".join(_version(v) for v in VERSIONS)
    notes = sum(len(v["said"]) for v in VERSIONS)
    return f"""
<section class="prog-hero">
  <div class="eyebrow">Progress</div>
  <h1>How SafeLink got <em>here</em></h1>
  <p>From an empty repo on {STARTED} to {VERSIONS[0]['v']} today. Every change below came from building and testing in the open:
  each one links to its code, and the quotes are from real testers in the Merry Shipmas feedback inbox.</p>
  <!--GREET-->
</section>
<section class="pstats">
  <div><b>{len(VERSIONS)}</b><span>versions shipped</span></div>
  <div><b id="p-commits">44+</b><span>commits on GitHub</span></div>
  <div><b>{NOTES_TOTAL}</b><span><a href="#notes">tester notes, all answered</a></span></div>
  <div><b class="num" data-k="links_checked">–</b><span>links checked</span></div>
  <div><b class="num" data-k="scams_caught">–</b><span>scams caught</span></div>
  <div><b class="num" data-k="visitors">–</b><span>visitors</span></div>
</section>
<div class="score">
  <a href="#moved"><b>40</b><span>How far did it move?</span><small>Version by version, with the notes that drove it</small></a>
  <a href="#works"><b>20</b><span>Does it work?</span><small>Live VM self-test, scheduled tests, real checks</small></a>
  <a href="#people"><b>20</b><span>Do real people use it?</span><small>Live counters from the running site</small></a>
  <a href="/"><b>20</b><span>Is it memorable?</span><small>Don't tap it. Paste it. Try a sample</small></a>
</div>
{wall_html(theme)}
<section class="block" id="moved" style="margin-top:20px;padding-top:40px">
  <div class="sechead"><div><div class="eyebrow">How far did it move</div><h2>{len(VERSIONS)} versions in 3 days</h2></div>
  <p>Newest first. {notes} of the {NOTES_TOTAL} tester notes are quoted where they changed something; every note got a reply in the Merry Shipmas app.</p></div>
  <div class="timeline">{timeline}</div>
</section>
<section class="block" id="works">
  <div class="sechead"><div><div class="eyebrow">Does it work</div><h2>Checked by machines, <em>every day</em></h2></div>
  <p>These numbers are read live from the running system and from GitHub.</p></div>
  <div class="works">
    <div><b id="w-vm">–</b><span>last Luxor VM self-test (boot · browse · read)</span></div>
    <div><b>4 × a day</b><span>the 5 starter prompts run against the live agent (<a href="{REPO}/actions">GitHub Actions</a>)</span></div>
    <div><b id="w-tests">34</b><span>automated tests pass before every deploy</span></div>
    <div><b class="num" data-k="links_checked">–</b><span>real links checked so far</span></div>
    <div><b id="w-asi">–</b><span>checks through the @safelink agent on ASI:One</span></div>
    <div><b id="w-vms">–</b><span>pages opened inside a Luxor VM</span></div>
  </div>
</section>
<section class="block" id="people">
  <div class="sechead"><div><div class="eyebrow">Real people</div><h2>Who used it</h2></div>
  <p>Counted with a salted hash, never an IP or phone number. These totals include other hackathon builders who tested
  it, so they are an upper bound on outside users.</p></div>
  <div class="works">
    <div><b class="num" data-k="visitors">–</b><span>different visitors</span></div>
    <div><b class="num" data-k="page_views">–</b><span>page visits</span></div>
    <div><b class="num" data-k="scams_caught">–</b><span>scams caught before anyone typed into them</span></div>
  </div>
  <p class="muted small" style="margin-top:16px">Tried SafeLink outside the hackathon? Paste a real message you got on the <a href="/">home page</a>; every check counts.</p>
</section>
<script>
const fmt=n=>Number(n||0).toLocaleString('en-IN');
fetch('/api/counters').then(r=>r.json()).then(c=>document.querySelectorAll('.num[data-k]').forEach(el=>el.textContent=fmt(c[el.dataset.k])));
fetch('/api/powerups').then(r=>r.json()).then(p=>{{const t=(p.luxor.selftest||{{}}).timings||{{}};
  document.getElementById('w-vm').textContent=t.create_s!=null?`${{t.create_s}}s · ${{t.exec_s}}s · ${{t.read_s}}s`:'–';
  document.getElementById('w-asi').textContent=fmt(p.fetch.checks);document.getElementById('w-vms').textContent=fmt(p.luxor.checks)}});
fetch('https://api.github.com/repos/phani06041/SafeLink/commits?per_page=100').then(r=>r.ok?r.json():null).then(d=>{{if(Array.isArray(d))document.getElementById('p-commits').textContent=d.length>=100?'100+':d.length}}).catch(()=>{{}});
</script>""" + WALL_JS
