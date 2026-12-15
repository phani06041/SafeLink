# 🛡️ SafeLink: is this link a scam?

**SafeLink opens suspicious links so you don't have to.** Send it a link, or forward the whole SMS / WhatsApp message. It follows every redirect, reads the page and tells you in seconds whether it's a scam, with the reasons and what to do next.

## What it checks
- **Fake brands:** pages pretending to be SBI, HDFC, ICICI, Paytm, PhonePe, India Post, BESCOM, Income Tax, Amazon, Flipkart and 25+ more (look-alike domains like `sbi-kyc-verify.xyz`).
- **What the page asks for:** OTP, card number, CVV, UPI PIN / MPIN, Aadhaar, PAN, passwords.
- **Domain age:** brand-new websites (days old) are a strong warning sign.
- **Known phishing lists** (OpenPhish), **APK downloads**, redirect hops, cheap web addresses and pressure words ("account blocked", "pay ₹25 now").
- Opens pages read-only in an isolated cloud browser (Luxor sandbox) when available: it never types, clicks or downloads anything.

## How to use
- `Is this safe? bit.ly/abc123`
- Paste a whole scam SMS: `Your parcel is on hold, pay Rs 25 at indiapost-redelivery.top`
- `recent`: latest scams people checked · `SL-1001`: look up a past check · `help`

## Verdicts
🚨 **SCAM** · ⚠️ **SUSPICIOUS** · ✅ **NO RED FLAGS** · ❔ **COULDN'T OPEN**. Every verdict lists its reasons. If you already entered details, call your bank and **1930** (cyber crime helpline) or report at cybercrime.gov.in.

## Privacy
Sender ids are stored only as salted hashes. Public pages show the domain and verdict, never the full link or its query string.

Website: https://safelink-bar6.onrender.com · Source: https://github.com/phani06041/SafeLink
