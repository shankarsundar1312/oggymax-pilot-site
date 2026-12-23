# OggyMax · Voyager Missions (Student Pilot v3)

**Author:** Shankar  
**Co-Authors:** Sreenath, Suriya, Jabe, Taufiq, Tamil, Gokul, Thaneesha, Sahana, Kamali, Mercy, Sadhana, Jai Sree, Charulekha, Divya Sree and Santhosh.

This is a complete **source-code website project**, not a standalone offline HTML file. The pages require a running Python server. The ZIP is not yet a public website link; deploy it using the instructions below.

## What's new

- New **Voyager-inspired nebula banner**, no previous girl anime or anime gallery.
- **Three planet-inspired, independently colored tiles per widescreen row**, with a note on each tile and `Back to Mission` navigation.
- **Image editor:** Classic, B&W, Glow and Vintage themes; brightness, contrast, saturation, movable picture and text layers, selected-text font/size/color editing, many emojis, undo/reset, drag-to-rectangle crop (no center-square crop), PNG export. Click text once to select before changing font or size.
- **Conversions:** Server routes for image ⇄ PNG/PDF/DOCX, TXT ⇄ PDF/DOCX, DOC/DOCX → PDF/PNG, PDF → DOCX/PNG. Trip through PDF for Word→PNG. Multiple pages download as a ZIP. Conversion depends on the supplied Docker image's LibreOffice and Python packages. PDF-to-Word may lose formatting; OCR not included for scan-only PDFs.
- **Games:** Player 1/2 labels in XO and chess; generated solvable maze; functioning two-person Ludo-inspired dice race; corrected 1–100 two-player Snakes & Ladders with mapped snakes/ladders; movable jigsaw. Bingo removed. **Chess & Ludo are learning/pilot versions, not complete official rules.**
- **News rates:** Gold 999 and silver 999 Indian bulletin values, Chennai petrol/diesel snapshot, each with date, source and unit. Shankar can update them from `/admin` after verifying new bulletins, rather than displaying made-up real-time figures. Linked source pages are included.
- **Drawing:** Real independent visible square, dot and ruled guides; fountain pen, pencil, marker, eraser and shapes; image insert/move/delete; undo and PNG save.
- **Calligraphy:** Live editable text with sample phrases, selectable font/size/ink, undo and PNG download. Font rendering depends on the system's installed fonts.
- **Time:** Ten world clocks including Dubai, San Francisco, McMurdo (Antarctica), Beijing, Washington and Canberra, plus browseable month calendar.
- **Calculator:** Scientific functions and 10-entry browser-stored history, unit conversion and server-proxied latest **Frankfurter** reference FX pair rates (internet required).
- **Storybook:** Fonts, size, borders, image insert/move/remove/crop, undo/reset and PNG export.
- **Product finder:** Direct Amazon India and Flipkart search links from product keywords; no scraping or automatic price comparison.
- **20-student beta:** Central anonymous activity counts, feedback, bug reports and feature votes. Shankar's password-protected dashboard remains at `/admin`.

## Option A: Local evaluation

Install [Python 3.12](https://www.python.org/) and **LibreOffice** (for Word/PDF conversions). Extract the ZIP, then from the project folder:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY='replace-with-your-own-long-random-secret'
export ADMIN_PASSWORD='replace-with-your-private-admin-password'
python app.py
```

Windows: activate `.venv\Scripts\activate` and set environment variables in PowerShell (`$env:SECRET_KEY=...`). Open `http://127.0.0.1:5000` and `http://127.0.0.1:5000/admin`. SQLite is used for local testing only.

## Option B: One web link for 20 students

1. Extract the project and push it to a GitHub repository, preferably private.
2. Create a **persistent PostgreSQL** service and retain its connection URL. A disposable container filesystem will lose feedback.
3. In [Render](https://render.com/), deploy this repository as a **Docker web service**, using the supplied `Dockerfile` or `render.yaml`.
4. Set these private environment variables on the host: `DATABASE_URL` (PostgreSQL connection string), `ADMIN_PASSWORD` (long unique password), `SECRET_KEY` (stable long randomly generated secret).
5. Deploy. Check the `/health` endpoint. The Render-assigned HTTPS link becomes the URL to share with 20 students.
6. Privately open `/admin`; log in as Shankar. Use the rates form to update the gold, silver, petrol and diesel cards once you have checked their current sources.
7. In the student feedback mission, ask everyone to test tools, report bugs, vote and submit comments. Download CSV reports in the dashboard.

**No public URL has been created automatically.** Hosting/database accounts and configuration are needed. Render and DB providers may charge fees.

### Market-data methodology

Initial display **is a dated reference snapshot, not today's auto-updating price**:
- India Bullion and Jewellers Association (IBJA), 23 Dec 2026 bulletin reporting **22 Dec 2026 PM 999 gold ₹123,641 per 10 gram and 999 silver ₹143,680 per kg, excluding GST**: https://www.ibja.co/Upload/IBJA_Bullion%20Daily%20Report%20-%2023-12-2026.pdf
- NDTV Chennai fuel city rates dated **23 Dec 2026: petrol ₹107.77/litre and diesel ₹99.55/litre**: https://www.ndtv.com/fuel-prices
- Official IndianOil fuel checking instructions: https://iocl.com/petrol-diesel-price
- Latest currency reference FX pair API: https://frankfurter.dev/ and https://api.frankfurter.dev/v2/rate/INR/USD

Shankar must update stale prices manually using cited/verified rates in the private dashboard. Automatic grain-specific live feeds require licensed sources; currency is fetched automatically via Frankfurter when requested.

### Known limitations

- No automatic OCR for scanned PDFs. Complex import/export formatting is not guaranteed.
- Full chess game rules, official Ludo four-token rules, and multiplayer over the internet are not supported.
- Browsers may not have special calligraphy fonts, so fallbacks are used.
- No actual Amazon or Flipkart price scraping; search links only.
- Anonymous usage tracks mission opens, not unique students or time spent. One vote per browser can be reset by clearing storage.
- For a larger rollout add organization sign-in, safeguards against automated spam, request throttling, security review, moderator controls and backups. Do not ask schoolchildren to submit names or sensitive information.

## Tests

Run `python -m py_compile app.py` and `node --check static/app.js` for source correctness checks. Backend API/conversion smoke tests should be run locally before deployment. Basic sample-document/image conversions have been exercised in the development environment, but a hosted browser and Docker build still need testing.

**Visual in this file was generated with Microsoft Copilot.**
