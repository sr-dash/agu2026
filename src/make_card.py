"""Write src/card.html, the source of card.pdf (then print it with Chrome, see README.md).

Pages:
  1. US Letter sheet of ten card fronts (the tools, QR code to the page)
  2. the matching sheet of ten backs (QR code that saves the contact, email, talk and poster,
     a "say hi" email link); print double-sided, flipping on the long edge
  3-4. one card, front and back
  5. a 4 x 3 in badge insert with both QR codes
"""

from pathlib import Path
from urllib.parse import quote

SRC = Path(__file__).resolve().parent
PAGE_QR = (SRC.parent / "qr.svg").read_text()

HI_SUBJECT = "We met at AGU26"
HI_BODY = ("Hi Soumya,\n\nWe met at AGU26 in San Francisco, and I would like to stay in touch.\n\n"
           "Name:\nInstitution:\nWhat we talked about:\n\nBest wishes,\n")
HI = f"mailto:sdash@nso.edu?subject={quote(HI_SUBJECT)}&body={quote(HI_BODY)}"

CSS = """
  :root { --ink: #15171a; --muted: #5f656b; --neg: #1f4e87; --pos: #2f6068; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif; color: var(--ink); -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  a { color: inherit; text-decoration: none; }
  @page sheet { size: 8.5in 11in; margin: 0; }
  @page single { size: 3.5in 2in; margin: 0; }
  @page badge { size: 4in 3in; margin: 0; }
  .sheet { page: sheet; width: 8.5in; height: 11in; padding: 0.5in 0.75in; display: grid; grid-template-columns: repeat(2, 3.5in); grid-auto-rows: 2in; break-after: page; }
  .sheet .card { outline: 0.4pt dashed #9aa0a6; outline-offset: -0.2pt; }
  .single { page: single; break-after: page; }
  .card { width: 3.5in; height: 2in; padding: 0.16in 0.16in 0.14in 0.2in; display: flex; gap: 0.12in; align-items: center; border-left: 0.07in solid var(--neg); background: #fff; }
  .c-text { flex: 1; min-width: 0; }
  .c-text p { margin: 0; }
  .c-name { font-weight: 700; font-size: 10.5pt; line-height: 1.15; }
  .c-role { font-size: 7pt; color: var(--muted); margin-bottom: 0.05in !important; }
  .c-tools { font-weight: 700; font-size: 9.5pt; color: var(--neg); margin-bottom: 0.03in !important; }
  .card ul { margin: 0 0 0.05in; padding-left: 0.12in; font-size: 6.6pt; line-height: 1.32; }
  .c-url { font-size: 7pt; font-weight: 600; color: var(--pos); }
  .c-qr { width: 1.12in; height: 1.12in; flex: none; }
  .c-qr svg, .c-qr img { width: 100%; height: 100%; display: block; }
  /* back */
  .back { border-left: 0; border-right: 0.07in solid var(--neg); padding: 0.14in 0.2in 0.14in 0.14in; }
  .back .c-qr { width: 1.3in; height: 1.3in; }
  .c-save { font-weight: 700; font-size: 9.5pt; color: var(--neg); margin-bottom: 0.02in !important; }
  .c-mail { font-size: 8pt; font-weight: 600; margin-bottom: 0.06in !important; }
  .c-when { font-size: 6.5pt; line-height: 1.35; margin-bottom: 0.06in !important; }
  .c-when b { color: var(--ink); }
  .c-hi { display: inline-block; font-size: 6.8pt; font-weight: 600; color: #fff; background: var(--neg); border-radius: 0.06in; padding: 0.025in 0.07in; }
  /* badge */
  .badge { page: badge; width: 4in; height: 3in; padding: 0.22in 0.26in; border-top: 0.1in solid var(--neg); display: grid; grid-template-rows: auto 1fr; gap: 0.1in; }
  .badge h1 { margin: 0 0 0.03in; font-size: 14pt; line-height: 1.1; }
  .badge .ask { margin: 0; font-size: 8.6pt; color: var(--muted); }
  .badge .qrs { display: grid; grid-template-columns: 1fr 1fr; gap: 0.18in; align-items: start; }
  .badge figure { margin: 0; text-align: center; }
  .badge .c-qr { width: 1.4in; height: 1.4in; margin: 0 auto 0.04in; }
  .badge figcaption { font-size: 7.6pt; line-height: 1.25; }
  .badge figcaption b { display: block; color: var(--neg); font-size: 8.4pt; }
"""

FRONT = f"""<div class="card">
  <div class="c-text">
    <p class="c-name">Soumyaranjan Dash</p>
    <p class="c-role">National Solar Observatory</p>
    <p class="c-tools">HelioFleet &amp; HelioField</p>
    <ul>
      <li>When are two spacecraft aligned?</li>
      <li>Where does each connect to the Sun?</li>
      <li>Which observations overlap?</li>
    </ul>
    <p class="c-url"><a href="https://sr-dash.github.io/agu2026/?utm_source=card">sr-dash.github.io/agu2026</a></p>
  </div>
  <div class="c-qr">{PAGE_QR}</div>
</div>"""

BACK = f"""<div class="card back">
  <div class="c-qr"><img src="../qr-contact-photo.png" alt="QR code that saves the contact"></div>
  <div class="c-text">
    <p class="c-save">Save my contact</p>
    <p class="c-mail"><a href="mailto:sdash@nso.edu">sdash@nso.edu</a></p>
    <p class="c-when"><b>Talk</b> SH44A-02 · Thu 10 Dec, 16:30<br>Moscone South, Room 211</p>
    <p class="c-when"><b>Poster</b> SH51D-2454 · Fri 11 Dec<br>8:30–12:00 · South Poster Hall</p>
    <a class="c-hi" href="{HI}">Say hi by email</a>
  </div>
</div>"""

BADGE = f"""<section class="badge">
  <div>
    <h1>Ask me about HelioFleet &amp; HelioField</h1>
    <p class="ask">Soumyaranjan Dash · National Solar Observatory · sdash@nso.edu</p>
  </div>
  <div class="qrs">
    <figure><div class="c-qr">{PAGE_QR}</div><figcaption><b>The tools</b>sr-dash.github.io/agu2026</figcaption></figure>
    <figure><div class="c-qr"><img src="../qr-contact-photo.png" alt="QR code that saves the contact"></div><figcaption><b>Save my contact</b>Talk Thu 16:30 · Poster Fri AM</figcaption></figure>
  </div>
</section>"""

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>AGU26 card: HelioFleet and HelioField</title>
<!-- Generated by src/make_card.py; print to card.pdf with Chrome headless (see README.md). -->
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&display=swap">
<style>{CSS}</style></head>
<body>
  <section class="sheet">{FRONT * 10}</section>
  <section class="sheet">{BACK * 10}</section>
  <section class="single">{FRONT}</section>
  <section class="single">{BACK}</section>
  {BADGE}
</body></html>
"""
(SRC / "card.html").write_text(html)
print("wrote src/card.html;", "say-hi link", len(HI), "characters")
