# SafeLink

**SafeLink opens suspicious links so you don't have to.** Send it a link (or forward the whole scam SMS). It opens the page inside a throw-away Luxor cloud VM running real Chromium, follows every redirect, takes a screenshot, checks whether the page asks for an OTP, card, UPI PIN or Aadhaar, and replies with a verdict and what to do next.

Merry Shipmas entry: Fetch.ai agent (ASI:One) + Luxor Agent Cloud + Shelled.

## Status (day 1)
- `agent.py`: uAgents Chat Protocol agent + website in one process (Render free).
- `safelink/sandbox.py`: Luxor wrapper. Builds a one-time Chromium snapshot, then each check runs `probe.py` inside a fresh VM (read-only: never types, clicks or downloads) and always terminates it (`max_duration` as backup).
- `GET /api/luxor/selftest`: proof of real VM work (timings, redirect chain, page title) and `/api/luxor/selftest.jpg` (screenshot taken inside the VM).

## Run locally
```
pip install -r requirements.txt
cp .env.example .env   # fill in values
python agent.py --web-only
pytest -q
```
`LUXOR_API_KEY` lives only in the server environment, never in this repo or in client code.
