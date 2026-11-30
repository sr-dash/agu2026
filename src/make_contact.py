"""Build the contact card: contact.vcf (with photo) and qr-contact.svg / .png (scan to save).

    python3 src/make_contact.py PATH/TO/portrait.png

Needs segno, pillow and zxing-cpp (the last to check that the QR code decodes back to the
vCard). No phone number, by design.
"""

import base64
import io
import sys
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent.parent

CARD = {
    "name": ("Dash", "Soumyaranjan"),
    "full": "Soumyaranjan Dash",
    "title": "Brinson Postdoctoral Fellow",
    "org": "National Solar Observatory",
    "email": "sdash@nso.edu",
    "url": "https://sr-dash.github.io/",
    "social": [  # (vCard type, URL)
        ("linkedin", "https://www.linkedin.com/in/soumya-theory"),
        ("x", "https://x.com/soumyatheory"),
        ("github", "https://github.com/sr-dash"),
        ("orcid", "https://orcid.org/0000-0003-0103-6569"),
    ],
    "note": "Solar physicist. HelioFleet and HelioField: sr-dash.github.io/agu2026",
}


def vcard(photo_b64=None, compact=False):
    n_last, n_first = CARD["name"]
    lines = [
        "BEGIN:VCARD", "VERSION:3.0",
        f"N:{n_last};{n_first};;;", f"FN:{CARD['full']}",
        f"ORG:{CARD['org']}",
        *([] if compact else [f"TITLE:{CARD['title']}"]),
        f"EMAIL;TYPE=INTERNET,WORK:{CARD['email']}",
        f"URL:{CARD['url']}",
    ]
    # The QR code holds a short card (fewer modules, easier to scan); the file holds them all
    for kind, url in (CARD["social"][:2] if compact else CARD["social"]):
        if compact:
            lines.append(f"URL;TYPE={kind}:{url}")
        else:
            # iOS and macOS read X-SOCIALPROFILE; other apps fall back to the URL lines
            lines.append(f"X-SOCIALPROFILE;TYPE={kind}:{url}")
            lines.append(f"URL;TYPE={kind}:{url}")
    if not compact:
        lines.append(f"NOTE:{CARD['note']}")
    if photo_b64:
        lines.append(f"PHOTO;ENCODING=b;TYPE=JPEG:{photo_b64}")
    lines.append("END:VCARD")
    return "\r\n".join(lines) + "\r\n"


def photo(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im.thumbnail((240, 240))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode()


def fancy_svg(qr, dark="#15171a", accent="#1f4e87", light="#ffffff", module=10, quiet=3):
    """Rounded dots for data modules, rounded squares for the three finder patterns."""
    m = qr.matrix
    size = len(m)
    total = (size + 2 * quiet) * module
    finders = [(0, 0), (0, size - 7), (size - 7, 0)]

    def in_finder(r, c):
        return any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in finders)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" width="{total}" height="{total}" role="img">',
           f'<rect width="{total}" height="{total}" rx="{module * 2}" fill="{light}"/>']
    r_dot = module * 0.44
    for r, row in enumerate(m):
        for c, v in enumerate(row):
            if v and not in_finder(r, c):
                cx = (c + quiet + 0.5) * module
                cy = (r + quiet + 0.5) * module
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_dot:.2f}" fill="{dark}"/>')
    for fr, fc in finders:
        x, y = (fc + quiet) * module, (fr + quiet) * module
        out.append(f'<rect x="{x + module / 2}" y="{y + module / 2}" width="{6 * module}" height="{6 * module}" rx="{module * 1.6}" fill="none" stroke="{dark}" stroke-width="{module}"/>')
        out.append(f'<rect x="{x + 2 * module}" y="{y + 2 * module}" width="{3 * module}" height="{3 * module}" rx="{module * 0.9}" fill="{accent}"/>')
    out.append("</svg>")
    return "\n".join(out)


def fancy_png(qr, dark=(21, 23, 26), accent=(31, 78, 135), module=24, quiet=3):
    """The same design as fancy_svg, drawn with Pillow (for print and for the decode check)."""
    from PIL import Image, ImageDraw
    m = qr.matrix
    size = len(m)
    total = (size + 2 * quiet) * module
    img = Image.new("RGB", (total, total), "white")
    d = ImageDraw.Draw(img)
    finders = [(0, 0), (0, size - 7), (size - 7, 0)]
    in_finder = lambda r, c: any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in finders)
    rad = module * 0.44
    for r, row in enumerate(m):
        for c, v in enumerate(row):
            if v and not in_finder(r, c):
                cx, cy = (c + quiet + 0.5) * module, (r + quiet + 0.5) * module
                d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=dark)
    for fr, fc in finders:
        x, y = (fc + quiet) * module, (fr + quiet) * module
        d.rounded_rectangle([x, y, x + 7 * module - 1, y + 7 * module - 1], radius=module * 2, fill=dark)
        d.rounded_rectangle([x + module, y + module, x + 6 * module - 1, y + 6 * module - 1], radius=module * 1.2, fill="white")
        d.rounded_rectangle([x + 2 * module, y + 2 * module, x + 5 * module - 1, y + 5 * module - 1], radius=module * 0.9, fill=accent)
    return img


def main():
    portrait = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    full = vcard(photo(portrait) if portrait else None)
    (ROOT / "contact.vcf").write_text(full, newline="")

    compact = vcard(compact=True)
    qr = segno.make(compact, error="m", micro=False)
    svg = fancy_svg(qr)
    (ROOT / "qr-contact.svg").write_text(svg)

    import zxingcpp
    img = fancy_png(qr)
    img.quantize(colors=8).save(ROOT / "qr-contact.png", optimize=True)  # about 20 kB
    found = zxingcpp.read_barcodes(img)
    assert found and found[0].text.replace("\r\n", "\n") == compact.replace("\r\n", "\n"), "QR does not decode to the vCard"
    print(f"contact.vcf {len(full)} bytes; QR version {qr.version}, {len(compact)} bytes, decodes OK")


if __name__ == "__main__":
    main()
