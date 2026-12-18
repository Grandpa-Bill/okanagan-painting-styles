#!/usr/bin/env python3
"""Post-realist watercolour, after Toni Onley (1928-2004).

Photo -> spare watercolour: a few transparent washes, lots of white paper,
pooled wash edges, a handful of dark calligraphic marks, a vignette that
fades to bare paper. It's a base for the post-realist style, not a copy of
any Onley painting.

    python3 watercolour.py input.jpg output.jpg
    knobs: --bands 4      number of wash values (3-6; fewer = more abstract)
           --mute 0.5     colour saturation kept (0 = grey, 1 = photo colour)
           --paper 0.78   luminance above this becomes bare paper (sky reserve)
           --ink 0.35     strength of dark calligraphic marks (0 = none)
           --width 1600   output width in px
           --seed 7       randomness for blooms and edges

Needs opencv-python and numpy.
"""
import argparse, cv2, numpy as np

PAPER = np.array([238, 242, 244], np.float32)   # BGR warm-white cold-press paper
INK = np.array([52, 50, 58], np.float32)         # BGR blue-black sepia ink


def noise(h, w, scale, rng):
    """Smooth value noise in 0..1 at a given feature size (px)."""
    sh, sw = max(2, h // scale + 2), max(2, w // scale + 2)
    n = rng.random((sh, sw)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    return np.clip(n, 0, 1)


def simplify(img, bands):
    """Flatten the photo into a few big value shapes."""
    small = cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    for _ in range(3):
        small = cv2.bilateralFilter(small, 9, 40, 9)
    small = cv2.pyrMeanShiftFiltering(small, 10, 28)
    flat = cv2.resize(small, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    lab = cv2.cvtColor(flat, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[..., 0]
    edges = np.quantile(L, np.linspace(0, 1, bands + 1)[1:-1])
    idx = np.digitize(L, edges)                     # 0 = darkest band
    return flat, idx, L / 255.0


def wash_colour(flat, idx, b, mute):
    """Mean colour of one band, muted and lightened like a transparent wash."""
    m = idx == b
    c = flat[m].reshape(-1, 3).astype(np.float32).mean(0)
    hsv = cv2.cvtColor(c.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= mute
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.15 + 18, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).reshape(3).astype(np.float32)


def paint(img, bands=4, mute=0.5, paper=0.78, ink=0.35, seed=7):
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    flat, idx, lum = simplify(img, bands)
    out = np.tile(PAPER, (h, w, 1))

    reserve = cv2.GaussianBlur((lum > paper).astype(np.float32), (0, 0), 6)
    soft = noise(h, w, 90, rng)                       # where washes run wet-in-wet

    # One transparent wash per value band. Values are compressed toward the
    # light: even the darkest band leaves paper glowing through. Hue comes
    # from the simplified photo so warm glow and cool shadow survive.
    vsum = np.zeros((h, w), np.float32); wsum = np.zeros((h, w), np.float32)
    masks = []
    for b in range(bands):
        m = (idx == b).astype(np.float32)
        wet = cv2.GaussianBlur(m, (0, 0), 10)
        dry = cv2.GaussianBlur(m, (0, 0), 2.5)
        mb = dry * (1 - soft) + wet * soft            # wet-in-wet edges in places
        if b == bands - 1:
            mb = mb * (1 - reserve)
        value = 0.97 - 0.62 * (1 - b / max(1, bands - 1))   # darkest band ~35% value
        vsum += value * mb; wsum += mb; masks.append(mb)
    vsum += 1.0 * reserve; wsum += reserve
    val = vsum / np.maximum(wsum, 1e-3)
    hsv = cv2.cvtColor(flat, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * mute * 1.4, 0, 255) * (1 - reserve)
    hsv[..., 2] = 255 * val
    out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
    out = out * PAPER / 255.0
    # Pigment variation inside each wash.
    out *= (1 - 0.06 * (noise(h, w, 25, rng) - 0.5))[..., None]
    # Edge pooling: pigment collects where a wash dried against paper.
    for mb in masks[:-1]:
        edge = np.clip(mb - cv2.GaussianBlur(mb, (0, 0), 3), 0, 1) * 1.4
        out *= (1 - 0.22 * edge)[..., None]

    # A few blooms ("cauliflowers") where wet washes met.
    bloom = (noise(h, w, 70, rng) > 0.82).astype(np.float32) * (idx >= 1)
    bloom = cv2.GaussianBlur(bloom, (0, 0), 5)
    ring = np.clip(bloom - cv2.GaussianBlur(bloom, (0, 0), 3), 0, 1)
    out = out * (1 + 0.04 * bloom[..., None]) * (1 - 0.15 * ring[..., None])

    # Calligraphic dark marks on the darkest shapes' outer edges only.
    if ink > 0:
        dark = (idx == 0).astype(np.uint8) * 255
        dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        cnts, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        line = np.zeros((h, w), np.float32)
        for c in sorted(cnts, key=len, reverse=True)[:3]:
            c = cv2.approxPolyDP(c, 2.5, False)
            pts = c[:, 0, :]
            step = 1
            for i in range(0, len(pts) - step, step):
                if rng.random() < 0.35:                 # broken, lifted brush
                    continue
                t = 1 + int(3 * rng.random())
                cv2.line(line, tuple(int(v) for v in pts[i]), tuple(int(v) for v in pts[i + step]), 1.0, t, cv2.LINE_AA)
        line = cv2.GaussianBlur(line, (0, 0), 0.8) * ink
        out = out * (1 - line[..., None]) + INK * line[..., None]

    # Paper: cold-press tooth and pigment granulation.
    tooth = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2)
    out *= (1 + 0.035 * tooth)[..., None]

    # Unfinished edge: fade irregularly to bare paper near the border.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / (0.05 * min(h, w))
    fade = np.clip(d + noise(h, w, 60, rng) * 0.9 - 0.45, 0, 1)
    fade = cv2.GaussianBlur(fade, (0, 0), 4)[..., None]
    out = out * fade + PAPER * (1 - fade)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('inp'); p.add_argument('out')
    p.add_argument('--bands', type=int, default=4)
    p.add_argument('--mute', type=float, default=0.5)
    p.add_argument('--paper', type=float, default=0.78)
    p.add_argument('--ink', type=float, default=0.35)
    p.add_argument('--width', type=int, default=1600)
    p.add_argument('--seed', type=int, default=7)
    a = p.parse_args()
    src = cv2.imread(a.inp); assert src is not None, 'cannot read input'
    s = a.width / src.shape[1]
    src = cv2.resize(src, (a.width, int(src.shape[0] * s)), interpolation=cv2.INTER_AREA)
    res = paint(src, a.bands, a.mute, a.paper, a.ink, a.seed)
    cv2.imwrite(a.out, res, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print('wrote', a.out, res.shape[1], 'x', res.shape[0])


if __name__ == '__main__':
    main()
