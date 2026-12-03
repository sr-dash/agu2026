# Soumyaranjan Dash at AGU26

A one-page site for AGU26 in San Francisco: my talk (SH44A-02) and the poster with Tom Schad (SH51D-2454),
a sneak peek of the talk, a calendar to book time, and three one-minute demos of
[HelioFleet](https://sr-dash.github.io/heliofleet/) and [HelioField](https://sr-dash.github.io/heliofield/),
with links that open each view, a QR code and a printable card.

Live at **https://sr-dash.github.io/agu2026/**. This repository is temporary and can be deleted after the meeting.

## Files

- `index.html`: the page (no build step; served as is by GitHub Pages).
- `media/`: the three demo clips (MP4, H.264) with their poster images, and `og.jpg`, the social preview (EUI/FSI 174 Å with the talk's magnetofrictional field lines).
- `media/peek-solo.mp4`, `media/peek-los.mp4` (with `.jpg` posters): the talk's sneak peek, built from the talk's own figure frames by `src/make_peek.py`.
- `cal/`: `.ics` files for the talk, the poster and both together.
- `qr.svg`, `qr.png`: QR code for `https://sr-dash.github.io/agu2026/?utm_source=qr`.
- `contact.vcf`: the contact card (name, NSO, email, website and profiles, with photo; no phone number).
- `qr-contact-photo.png`, `qr-contact-logo.png`, `qr-contact-classic.png`: three styles of QR code for the link to `contact.vcf` (photo or logo in the middle, or plain); scanning one offers to add the contact.
- `media/portrait.jpg`: the photo on the contact card.
- `card.pdf`: business cards on US Letter, ten fronts (the tools and the page QR code) and ten matching backs (the contact QR code, email, talk and poster, and a clickable "say hi" email link); print double-sided, flipping on the long edge. Then one card front and back, and a 4 × 3 in badge insert with both QR codes.
- `src/`: `make_card.py` (writes `card.html`, the source of `card.pdf`), `og.html` and `og-bg-talk.jpg` for `og.jpg`, and `make_contact.py`, which writes the contact card and its QR code.

## Calendar

The `#meet` section reads two attributes on its `<section>` tag:

- `data-gcal-id`: the Calendar ID of a public Google Calendar (Settings, Integrate calendar, Calendar ID). When set, the page embeds it for the AGU week (week view; agenda view on phones) and shows a Subscribe button.
- `data-booking-url`: the link to a Google Calendar appointment schedule. When set, the main button books a slot there; Google hides slots that are already taken or busy.

With both empty, the section shows the fixed talk and poster times and an email button.

## Rebuilding

The sneak-peek clips (needs `numpy`, `scipy`, `scikit-image`, `pillow` and `ffmpeg`; the argument is the folder with the talk's build frames):

```bash
python3 src/make_peek.py path/to/agu_frames
```

```bash
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
python3 src/make_card.py
"$CH" --headless=new --no-pdf-header-footer --virtual-time-budget=5000 --allow-file-access-from-files --print-to-pdf=card.pdf "file://$PWD/src/card.html"
"$CH" --headless=new --hide-scrollbars --window-size=1200,630 --virtual-time-budget=5000 --allow-file-access-from-files --screenshot=/tmp/og.png "file://$PWD/src/og.html"
python3 -c "from PIL import Image; Image.open('/tmp/og.png').convert('RGB').save('media/og.jpg', quality=86, optimize=True, progressive=True)"
```

The contact card and its QR codes (needs `segno`, `pillow`, `numpy`, `scipy` and `zxing-cpp`; the script removes the photo's plain background and checks that every QR code decodes at several sizes):

```bash
python3 src/make_contact.py path/to/portrait.png path/to/logo.png
```

`sitemap.xml` lists the page with its images and clips; submit `https://sr-dash.github.io/agu2026/sitemap.xml` in Search Console and Bing Webmaster Tools.

Analytics: the page sends GA4 events for booking, add-to-calendar, calendar subscribe and downloads, abstract opens, clip selection and completion, tool links, contact saves, QR choices and the first view of each section (content group `agu2026`).

Links from the page carry `utm_source=agu2026` and the QR code `utm_source=qr`, so visits from AGU show up in analytics.
