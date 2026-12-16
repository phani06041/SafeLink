# Family Scam Radar (built with Shelled)

A mobile-first companion dashboard for SafeLink, generated end to end by [Shelled](https://app.shelled.ai) from the spec in `SHELLED_SPEC.md`.
`src/App.jsx` and `src/App.css` are Shelled's output, unchanged. We only added the Vite entry (`index.html`, `src/main.jsx`, `vite.config.js`).

Live: https://safelink-bar6.onrender.com/radar/

Screens: Check a link (live POST /api/check + polling), result detail with reasons, redirect path and "Warn my family",
Feed of recent scams plus "My family's checks" (saved on the device), and This week (verdict counts, top impersonated brands).

Rebuild: `cd dashboard && npm install && npm run build` (writes to `../static/radar`).
