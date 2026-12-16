# Family Scam Radar Mobile-First React

Build "Family Scam Radar", a mobile-first React + TypeScript web app (single page, no login) that is the companion dashboard for SafeLink, a scam-link checker for people in India. All data comes from SafeLink's live public JSON API (CORS is open, no API key):

BASE = https://safelink-bar6.onrender.com

API (real, already live):
- POST {BASE}/api/check  body {"url": "<link or whole SMS text>"}
  -> either a finished result (status "done") or {"status":"checking","id":1234}. Text with no link returns {"status":"done","kind":"text","verdict":...,"reasons":[...]}. Bad input returns HTTP 400 {"error": "..."}; rate limit returns 429.
- GET {BASE}/api/checks/{id}  -> poll every 1.5 s until status == "done" (give up after 25 s).
- GET {BASE}/api/checks?limit=20&verdict=SCAM,SUSPICIOUS  -> {"checks":[...]} newest first.
- GET {BASE}/api/stats?days=7 -> {"verdicts":{"SCAM":n,...},"top_brands":[{"brand":"SBI","n":3}]}
A finished check looks like: {"id":1004,"ref":"SL-1004","status":"done","verdict":"SCAM"|"SUSPICIOUS"|"NO RED FLAGS"|"COULDN'T OPEN","score":85,"domain":"aramex.track-qp.com","final_domain":"...","brand":"SBI"|null,"reasons":["listed as a known phishing site (OpenPhish)", "..."],"chain":[{"domain":"bit.ly","status":301},{"domain":"x.xyz","status":200}],"real_site":"onlinesbi.sbi"|null,"title":"...","seconds":2.0,"opened":true,"note":"..."|null,"checked_at":1797353231.1,"screenshot_url":null|"https://...jpg","report_url":"https://.../c/1004"}

Screens (bottom tab bar on mobile, side nav on desktop):
1. Check a link: big paste box + "Check" button + 3 sample chips ("example.com", a fake SBI KYC SMS, "https://www.amazon.in"). States: idle -> validating (empty input error inline) -> checking (animated step list: "Following redirects", "Reading the page", "Checking domain age", "Checking phishing lists"; steps tick as time passes) -> result card -> error (API down banner with Retry; 400 message shown inline; 429 "too many checks, try later"). Timeout after 25 s shows "Treat it as unsafe" with Retry.
2. Result / Check detail: verdict badge (SCAM red, SUSPICIOUS amber, NO RED FLAGS green, COULDN'T OPEN grey), domain -> final_domain, screenshot if screenshot_url (placeholder if null), "Why" list from reasons (show "No red flags found" if empty), "Real site" if real_site, redirect chain as a horizontal step diagram, note in small text, "SL-1004 · 2.0 s". Buttons: "Warn my family" (opens https://wa.me/?text=... with verdict, domain and report_url), "Report" (links to https://cybercrime.gov.in and tel:1930), "I already clicked it" (expands a checklist: call your bank, block card/UPI, change UPI PIN, call 1930, save screenshots; checkboxes persist in localStorage per check id).
3. Feed: "Recent scams people checked" from /api/checks (filter chips: All, SCAM, SUSPICIOUS; pull to refresh button). Plus "My family's checks": every check done from this browser is saved in localStorage with who checked it (member name picked from a small family member list the user manages: add/rename/remove, default "Me"). Filters: member, last 24 h / 7 days. Empty states for both lists ("No links checked yet - paste one in Check"). Tapping a row opens Check detail (fetch by id).
4. This week: cards with counts per verdict from /api/stats and top impersonated brands as a bar list; empty state when zero.

Rules/edge cases: long URLs truncate in the middle; never show query strings; all text in plain simple English; works offline-friendly (cached last feed shown with "offline" banner); dark and light mode; accessible contrast; no login; no API keys. Keep state in a small store (React context or Zustand) with clear loading/error states per request.
