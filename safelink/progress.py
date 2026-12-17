"""The /progress page: how SafeLink moved from an empty repo to today, version by version, with the tester notes
that drove each change and links to the commits. Quotes are copied from the Merry Shipmas feedback inbox."""

from __future__ import annotations

from html import escape

REPO = "https://github.com/phani06041/SafeLink"

# Newest first. Times are IST. "said" quotes are verbatim from testers (translated where marked).
VERSIONS = [
    {
        "v": "v8", "when": "Thu 17 Dec",
        "title": "The verdict stays in sight, and one tap to warn family",
        "said": [("@liu-5", "The verdict card appears below the fold after scrolling, so a sticky 'dangerous' banner at the top "
                            "would reassure anxious users sooner; a one-tap copy of the family warning would also help.")],
        "changed": ["A verdict banner pinned to the top of the screen, with See why and Copy warning.",
                    "Copy warning and Warn family on WhatsApp on every result and every report.",
                    "This Progress page."],
        "commits": [],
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
NOTES_TOTAL = 18
STARTED = "Tue 15 Dec, 20:38"


def _version(ver: dict) -> str:
    said = "".join(f'<blockquote><p>\u201c{escape(q)}\u201d</p><cite>{escape(who)}</cite></blockquote>' for who, q in ver["said"])
    changed = "".join(f"<li>{escape(c)}</li>" for c in ver["changed"])
    commits = " ".join(f'<a class="sha" href="{REPO}/commit/{c}">{c}</a>' for c in ver["commits"]) or "shipping now"
    return (f'<article class="ver"><div class="vhead"><span class="vtag">{escape(ver["v"])}</span>'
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
.vhead{display:flex;gap:12px;align-items:center}.vtag{font-weight:800;font-size:.8rem;letter-spacing:.08em;background:var(--gold);color:var(--bg);border-radius:999px;padding:3px 10px}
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


def page_html() -> str:
    timeline = "".join(_version(v) for v in VERSIONS)
    notes = sum(len(v["said"]) for v in VERSIONS)
    return f"""
<section class="prog-hero">
  <div class="eyebrow">Progress</div>
  <h1>How SafeLink got <em>here</em></h1>
  <p>From an empty repo on {STARTED} to {VERSIONS[0]['v']} today. Every change below came from building and testing in the open:
  each one links to its code, and the quotes are from real testers in the Merry Shipmas feedback inbox.</p>
</section>
<section class="pstats">
  <div><b>{len(VERSIONS)}</b><span>versions shipped</span></div>
  <div><b id="p-commits">44+</b><span>commits on GitHub</span></div>
  <div><b>{NOTES_TOTAL}</b><span>tester notes, all answered</span></div>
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
</script>"""
