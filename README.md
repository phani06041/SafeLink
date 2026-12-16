# SafeLink

**SafeLink opens suspicious links so you don't have to.** Send it a link (or forward the whole scam SMS). It opens the page inside a throw-away Luxor cloud VM running real Chromium, follows every redirect, takes a screenshot, checks whether the page asks for an OTP, card, UPI PIN or Aadhaar, and replies with a verdict and what to do next.

## Try it now (no login)
- **Website:** https://safelink-bar6.onrender.com (paste a link or a whole SMS)
- **Chat with the agent on ASI:One:** https://asi1.ai/ai/agent1qv7wk4493874wk87qzw4ep5thwf63jn3324tqyzyym99t389vdg66kjfkfq (handle `@safelink`)
- **Family Scam Radar** (companion dashboard built with Shelled): https://safelink-bar6.onrender.com/radar/
- **Sample report:** https://safelink-bar6.onrender.com/c/1011 (a real fake-Amazon phishing page, opened and screenshotted inside a Luxor sandbox)
- **Luxor execution proof:** https://safelink-bar6.onrender.com/api/luxor/selftest (sandbox session IDs, timings, snapshot build steps) and the screenshot it took: https://safelink-bar6.onrender.com/api/luxor/selftest.jpg

Try sending: `Is this link safe? https://aramex.track-qp.com` or a fake bank SMS. Answers usually come back in 6 to 12 seconds.

Merry Shipmas entry: Fetch.ai agent (ASI:One) + Luxor Agent Cloud + Shelled.

## Status
- `agent.py`: uAgents Chat Protocol agent + website in one process (Render free).
- `safelink/sandbox.py`: Luxor wrapper. Builds a one-time Chromium snapshot, then each check runs `probe.py` inside a fresh VM (read-only: never types, clicks or downloads) and always terminates it (`max_duration` as backup).
- `safelink/check.py`: the check. Extracts the link from any forwarded text, refuses private/local targets, runs the Luxor probe and an RDAP domain-age lookup in parallel under a 14 s budget, scores explainable red flags (`safelink/rules.py`: fake brand, asks for OTP/card/UPI PIN/Aadhaar, new domain, APK download, redirect hops, pressure words) and stores the result (Turso).
- Verdicts: SCAM ≥ 60 · SUSPICIOUS 25–59 · NO RED FLAGS · COULDN'T OPEN. Every point comes with a reason.
- Agent commands: a link or forwarded SMS · `help` · `recent` · `SL-1001`.
- API (CORS open, no login): `POST /api/check {url}` → `{id}` then poll `GET /api/checks/{id}`; `GET /api/checks?verdict=SCAM,SUSPICIOUS`; `GET /api/stats?days=7`; report page `/c/{id}`; screenshot `/c/{id}/shot.jpg`. Public views show domain + verdict only, never the full link or query string.
- `GET /api/luxor/selftest`: proof of real VM work (timings, redirect chain, page title) and `/api/luxor/selftest.jpg` (screenshot taken inside the VM).

## Run locally
```
pip install -r requirements.txt
cp .env.example .env   # fill in values
python agent.py --web-only
pytest -q
```
`LUXOR_API_KEY` lives only in the server environment, never in this repo or in client code.
