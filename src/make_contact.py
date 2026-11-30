"""Build the contact card: contact.vcf (with photo) and three QR codes that open it.

    python3 src/make_contact.py PATH/TO/portrait.png PATH/TO/logo.png

Writes qr-contact-photo.png (portrait in the middle), qr-contact-logo.png (logo in the middle)
and qr-contact-classic.png (plain black squares).

The QR code holds only the short link to contact.vcf, so it stays sparse (version 4) and can
carry the portrait in the middle: error correction level H restores the hidden modules.
Opening the link on a phone offers to add the contact.

Needs segno, pillow, numpy, scipy and zxing-cpp (the last to check that the QR code decodes,
at full size and at the sizes it is shown). No phone number, by design.
"""

import base64
import io
import sys
from pathlib import Path

import numpy as np
import segno
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
LINK = "https://sr-dash.github.io/agu2026/contact.vcf"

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

INK = (21, 23, 26)       # the page's --ink
BLUE = (31, 78, 135)     # the page's --neg
WASH = (234, 241, 250)   # light blue behind the portrait


def vcard(photo_b64=None):
    n_last, n_first = CARD["name"]
    lines = [
        "BEGIN:VCARD", "VERSION:3.0",
        f"N:{n_last};{n_first};;;", f"FN:{CARD['full']}",
        f"ORG:{CARD['org']}", f"TITLE:{CARD['title']}",
        f"EMAIL;TYPE=INTERNET,WORK:{CARD['email']}",
        f"URL:{CARD['url']}",
    ]
    for kind, url in CARD["social"]:
        # iOS and macOS read X-SOCIALPROFILE; other apps fall back to the URL lines
        lines.append(f"X-SOCIALPROFILE;TYPE={kind}:{url}")
        lines.append(f"URL;TYPE={kind}:{url}")
    lines.append(f"NOTE:{CARD['note']}")
    if photo_b64:
        lines.append(f"PHOTO;ENCODING=b;TYPE=JPEG:{photo_b64}")
    lines.append("END:VCARD")
    return "\r\n".join(lines) + "\r\n"


def photo_b64(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((240, 240))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode()


def cutout(path):
    """Remove a plain light background: near-white regions connected to the image border."""
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(float)
    white = (a.min(axis=2) > 232) & ((a.max(axis=2) - a.min(axis=2)) < 14)
    lab, _ = ndimage.label(white)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = ndimage.binary_opening(np.isin(lab, list(edge)), iterations=1)
    alpha = Image.fromarray(((~bg) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.2))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out


def head_and_shoulders(cut):
    """Square crop of the cut-out portrait: the person's full width, from just above the hair."""
    a = np.asarray(cut.getchannel("A")) > 20
    rows, cols = np.where(a)
    top, left, right = rows.min(), cols.min(), cols.max()
    w = right - left
    side = int(w * 0.92)
    cx = (left + right) // 2
    box = (cx - side // 2, max(0, top - int(side * 0.06)), cx + side // 2, max(0, top - int(side * 0.06)) + side)
    return cut.crop(box)


def logo_rgba(path):
    """The logo with its white background made transparent."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(float)
    light = a[..., :3].min(axis=2)
    alpha = np.clip((255 - light) * 1.6, 0, 255).astype("uint8")
    im.putalpha(Image.fromarray(np.minimum(alpha, a[..., 3].astype("uint8"))))
    return im.crop(im.getbbox())


def classic(qr, module=40, quiet=4):
    m = np.array(qr.matrix, dtype=bool)
    n = len(m)
    img = Image.new("RGB", ((n + 2 * quiet) * module,) * 2, "white")
    d = ImageDraw.Draw(img)
    for r in range(n):
        for c in range(n):
            if m[r, c]:
                x, y = (c + quiet) * module, (r + quiet) * module
                d.rectangle([x, y, x + module - 1, y + module - 1], fill=(0, 0, 0))
    return img


def qr_with_centre(qr, centre, ink=INK, accent=BLUE, wash=WASH, fit="fill", module=40, quiet=3, logo_frac=0.30):
    m = np.array(qr.matrix, dtype=bool)
    n = len(m)
    total = (n + 2 * quiet) * module
    img = Image.new("RGB", (total, total), "white")
    d = ImageDraw.Draw(img)
    c0 = total / 2
    r_logo = logo_frac * n * module / 2          # radius of the portrait disc
    r_clear = r_logo + 0.6 * module               # modules inside this are left out
    finders = [(0, 0), (0, n - 7), (n - 7, 0)]
    in_finder = lambda r, c: any(fr <= r < fr + 7 and fc <= c < fc + 7 for fr, fc in finders)

    # Data modules: round dots with a diagonal ink-to-blue gradient
    rad = module * 0.43
    for r in range(n):
        for c in range(n):
            if not m[r, c] or in_finder(r, c):
                continue
            cx, cy = (c + quiet + 0.5) * module, (r + quiet + 0.5) * module
            if (cx - c0) ** 2 + (cy - c0) ** 2 < r_clear ** 2:
                continue
            t = (r + c) / (2 * (n - 1))
            col = tuple(int(ink[i] + (accent[i] - ink[i]) * t) for i in range(3))
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=col)

    # Finder patterns: rounded frame in ink, rounded centre in blue
    for fr, fc in finders:
        x, y = (fc + quiet) * module, (fr + quiet) * module
        d.rounded_rectangle([x, y, x + 7 * module - 1, y + 7 * module - 1], radius=module * 2.2, fill=ink)
        d.rounded_rectangle([x + module, y + module, x + 6 * module - 1, y + 6 * module - 1], radius=module * 1.4, fill="white")
        d.rounded_rectangle([x + 2 * module, y + 2 * module, x + 5 * module - 1, y + 5 * module - 1], radius=module * 1.0, fill=accent)

    # Centre image on a light disc with a coloured ring
    ring = module * 0.35
    d.ellipse([c0 - r_logo - ring, c0 - r_logo - ring, c0 + r_logo + ring, c0 + r_logo + ring], fill=accent)
    d.ellipse([c0 - r_logo, c0 - r_logo, c0 + r_logo, c0 + r_logo], fill=wash)
    size = int(2 * r_logo)
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if fit == "fill":   # portrait: head and shoulders fill the disc, shoulders on the rim
        face = centre.resize((size, size), Image.LANCZOS)
        layer.alpha_composite(face)
    else:               # logo: whole mark inside the disc with a margin
        mark = centre.copy()
        mark.thumbnail((int(size * 0.78), int(size * 0.78)), Image.LANCZOS)
        layer.alpha_composite(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
    disc = Image.new("L", (size, size), 0)
    ImageDraw.Draw(disc).ellipse([0, 0, size - 1, size - 1], fill=255)
    layer.putalpha(Image.fromarray(np.minimum(np.asarray(layer.getchannel("A")), np.asarray(disc))))
    img.paste(layer, (int(c0 - size / 2), int(c0 - size / 2)), layer)
    return img


def check(img, expect):
    import zxingcpp
    for px in (img.width, 600, 320, 200):
        test = img.resize((px, px), Image.LANCZOS) if px != img.width else img
        found = zxingcpp.read_barcodes(test)
        assert found and found[0].text == expect, f"QR does not decode at {px}px"


def main():
    portrait, logo = Path(sys.argv[1]), Path(sys.argv[2])
    full = vcard(photo_b64(portrait))
    (ROOT / "contact.vcf").write_text(full, newline="")

    qr_h = segno.make(LINK, error="h", micro=False)   # room for a centre image
    qr_m = segno.make(LINK, error="m", micro=False)   # plain: fewer modules
    teal = (0, 128, 128)
    styles = {
        "photo": qr_with_centre(qr_h, head_and_shoulders(cutout(portrait))),
        "logo": qr_with_centre(qr_h, logo_rgba(logo), ink=(14, 59, 67), accent=teal, wash=(255, 255, 255), fit="contain"),
        "classic": classic(qr_m),
    }
    for name, img in styles.items():
        check(img, LINK)
        # 1000 px is plenty for screens and print; a palette keeps the files small
        out = img.resize((1000, 1000), Image.NEAREST if name == "classic" else Image.LANCZOS)
        out = out.quantize(colors=2 if name == "classic" else 128, method=Image.Quantize.MEDIANCUT)
        check(out.convert("RGB"), LINK)
        out.save(ROOT / f"qr-contact-{name}.png", optimize=True)
    print(f"contact.vcf {len(full)} bytes; QR version {qr_h.version} (H) and {qr_m.version} (M); all three decode at every size checked")


if __name__ == "__main__":
    main()
