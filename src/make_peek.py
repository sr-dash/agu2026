"""Sneak-peek clips for the talk, built from the talk's own build frames (16:9, aligned within a sequence).

    python3 src/make_peek.py /path/to/ARMHD-Cryo/figures/agu_frames

1. media/peek-solo.mp4: Solar Orbiter view. PHI B_r, then the potential-field lines trace in from their
   positive footpoints, then the magnetofrictional lines, then the background turns into EUI/FSI 174.
2. media/peek-los.mp4: the line-of-sight build for the magnetofrictional skeleton + CROBAR plasma
   (observed B_par, field lines, layer means, emission share, layer terms, forward model).

Field lines are revealed pixel by pixel from the difference between a frame and the one before it:
each line is picked out by its colour, split into connected pieces, and ordered by the distance along
the piece from the end that sits on positive B_r, so it grows like a trace.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.graph import MCP_Geometric

W, H = 1920, 1080
FPS = 30
ROOT = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "ARMHD-Cryo/figures/agu_frames"


def load(p):
    return np.asarray(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), np.float32)


def palette(n):
    """Same colours as the tube renders (agu_tubes.py)."""
    import colorsys
    hues = np.linspace(0, 1, n, endpoint=False)
    hues = (0.17 + hues * (1 - 0.17 + 0.03)) % 1.0
    order = np.r_[0:n:2, 1:n:2]
    return np.array([colorsys.hsv_to_rgb(h, 0.85 if k % 2 else 0.65, 1.0 if k % 2 else 0.95)
                     for k, h in enumerate(hues[order])]) * 255


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def geodesic(cost, start, ys, xs, y0, x0):
    d, _ = MCP_Geometric(cost).find_costs([start])
    dv = d[ys - y0, xs - x0]
    dv[~np.isfinite(dv)] = np.nan
    return dv


def trace_order(bg, fg, boxes, ncol=24):
    """Per-pixel reveal time t in [0, 1] for the pixels that change from bg to fg; NaN = unchanged.
    Pixels inside `boxes` (x0, y0, x1, y1 as fractions) are crossfaded instead (t = -1)."""
    diff = np.abs(fg - bg).max(-1) > 20
    t = np.full(diff.shape, np.nan, np.float32)
    fade = np.zeros_like(diff)
    for x0, y0, x1, y1 in boxes:
        fade[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = True
    t[diff & fade] = -1
    lines = diff & ~fade
    chroma = fg / (fg.sum(-1, keepdims=True) + 1e-3)
    pal = palette(ncol)
    pch = pal / pal.sum(-1, keepdims=True)
    lab = np.argmin(((chroma[..., None, :] - pch[None, None]) ** 2).sum(-1), -1)
    gray = bg.mean(-1)

    def bright(yy, xx):
        return gray[max(yy - 6, 0):yy + 7, max(xx - 6, 0):xx + 7].mean()

    for c in range(ncol):
        mc = lines & (lab == c)
        comp, n = ndimage.label(ndimage.binary_dilation(mc, iterations=3))
        for k in range(1, n + 1):
            piece = mc & (comp == k)
            ys, xs = np.nonzero(piece)
            if len(ys) < 40:
                t[piece] = 0.5
                continue
            y0, x0 = ys.min(), xs.min()
            cost = np.where(comp[y0:ys.max() + 1, x0:xs.max() + 1] == k, 1.0, np.inf)
            far = np.argmax((ys - ys.mean()) ** 2 + (xs - xs.mean()) ** 2)
            dv = geodesic(cost, (ys[far] - y0, xs[far] - x0), ys, xs, y0, x0)
            if np.all(np.isnan(dv)):
                t[piece] = 0.5
                continue
            other = np.nanargmax(dv)
            # start from the end on the brighter background (positive B_r on the gray magnetogram)
            if bright(ys[other], xs[other]) > bright(ys[far], xs[far]):
                dv = geodesic(cost, (ys[other] - y0, xs[other] - x0), ys, xs, y0, x0)
            mx = np.nanmax(dv)
            t[ys, xs] = np.nan_to_num(dv / (mx if mx > 0 else 1), nan=1.0)
    return t


def radial_order(bg, fg, region):
    """Reveal time by distance from where the new pixels are densest (field lines growing out of the region)."""
    diff = np.abs(fg - bg).max(-1) > 20
    t = np.full(diff.shape, np.nan, np.float32)
    inreg = np.zeros_like(diff)
    inreg[int(region[1] * H):int(region[3] * H), int(region[0] * W):int(region[2] * W)] = True
    m = diff & inreg
    dens = ndimage.gaussian_filter(m.astype(float), 25)
    cy, cx = np.unravel_index(np.argmax(dens), dens.shape)
    ys, xs = np.nonzero(m)
    r = np.hypot(ys - cy, xs - cx)
    t[ys, xs] = r / r.max()
    t[diff & ~inreg] = -1
    return t


def reveal(bg, fg, t, p, edge=0.08):
    """Frame at progress p in [0, 1]: traced pixels appear as p passes t; t = -1 crossfades."""
    a = np.zeros(t.shape, np.float32)
    traced = t >= 0
    a[traced] = np.clip((p * (1 + edge) - t[traced]) / edge, 0, 1)
    a[t == -1] = smooth(p)
    return bg + (fg - bg) * a[..., None]


def fade(a, b, p):
    return a + (b - a) * smooth(p)


class Clip:
    def __init__(self, path):
        self.path = path
        self.n = 0
        self.ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                    "-crf", "25", "-preset", "slow", "-tune", "stillimage", "-movflags", "+faststart",
                                    str(path)], stdin=subprocess.PIPE)

    def put(self, img, secs=None):
        buf = np.clip(img, 0, 255).astype(np.uint8).tobytes()
        for _ in range(max(1, int(round((secs or 1 / FPS) * FPS)))):
            self.ff.stdin.write(buf)
            self.n += 1

    def seq(self, fn, secs):
        k = int(round(secs * FPS))
        for i in range(k):
            self.put(fn((i + 1) / k))

    def close(self):
        self.ff.stdin.close()
        self.ff.wait()
        print(f"wrote {self.path} ({self.n / FPS:.1f} s)")


def solo_clip():
    d = SRC / "shear"
    phi, pot, mf, euimf = (load(d / f) for f in ("01_PHI.png", "02_potential.png", "03_magnetofriction.png",
                                                 "05_EUI_magnetofriction.png"))
    title = [(0.03, 0.085, 0.42, 0.185)]           # the "Potential field" / "Magnetofrictional field" headline
    t_pot = trace_order(phi, pot, title)
    t_mf = trace_order(phi, mf, title)
    c = Clip(ROOT / "media/peek-solo.mp4")
    c.put(phi, 1.2)
    c.seq(lambda p: reveal(phi, pot, t_pot, p), 2.6)
    c.put(pot, 1.8)
    c.seq(lambda p: fade(pot, phi, p), 0.6)
    c.seq(lambda p: reveal(phi, mf, t_mf, p), 2.6)
    c.put(mf, 1.8)
    c.seq(lambda p: fade(mf, euimf, p), 1.4)
    c.put(euimf, 3.2)
    c.seq(lambda p: fade(euimf, phi, p), 0.8)
    c.close()
    Image.fromarray(euimf.astype(np.uint8)).save(ROOT / "media/peek-solo.jpg", quality=86)


def los_clip():
    d = SRC / "triptych_magnetofriction"
    f = [load(p) for p in sorted(d.glob("0[1-6]_*.png"))]
    # field lines grow out of the region inside the middle box; the new colour bar fades in
    t_lines = radial_order(f[0], f[1], (0.25, 0.25, 0.82, 0.86))
    c = Clip(ROOT / "media/peek-los.mp4")
    c.put(f[0], 1.6)
    c.seq(lambda p: reveal(f[0], f[1], t_lines, p, edge=0.12), 2.8)
    c.put(f[1], 1.6)
    for a, b, hold in ((1, 2, 2.2), (2, 3, 2.4), (3, 4, 2.8), (4, 5, 3.6)):
        c.seq(lambda p, a=a, b=b: fade(f[a], f[b], p), 1.0)
        c.put(f[b], hold)
    c.seq(lambda p: fade(f[5], f[0], p), 1.0)
    c.close()
    Image.fromarray(f[5].astype(np.uint8)).save(ROOT / "media/peek-los.jpg", quality=86)


if __name__ == "__main__":
    which = sys.argv[2:] or ["solo", "los"]
    if "solo" in which:
        solo_clip()
    if "los" in which:
        los_clip()
