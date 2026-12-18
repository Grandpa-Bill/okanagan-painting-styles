"""Reusable building blocks for Okanagan-realist (Irvine Adams style) paintings.
Import from a scene script:  sys.path.insert(0, SKILL/scripts); from realist_tools import *
All images are float32 BGR 0-255 at full size unless noted.
"""
import cv2, numpy as np


def grid(H, W):
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    return ys, xs


def noise(H, W, scale, seed, octaves=4):
    """Smooth fractal noise, roughly -1..1. scale = feature size in px."""
    r = np.random.default_rng(seed); out = np.zeros((H, W), np.float32); a = 1; t = 0
    for o in range(octaves):
        s = max(2, int(W / (scale / 2 ** o)))
        n = r.standard_normal((max(2, int(s * H / W)), s)).astype(np.float32)
        out += a * cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC); t += a; a *= 0.5
    return out / t


def curve(W, pts, jitter=0.0, seed=0, smooth=5):
    """Ridge / skyline y(x) from control points [(x,y),...], optional fine jitter."""
    y = np.interp(np.arange(W), [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)
    if jitter:
        n = np.random.default_rng(seed).standard_normal((1, W)).astype(np.float32)
        y += cv2.GaussianBlur(n, (0, 0), smooth)[0] * jitter
    return y


def mix(base, col, a):
    """Lay a colour (BGR tuple or image) over base with alpha map a (HxW)."""
    a = np.clip(a, 0, 1)[..., None]
    return base * (1 - a) + np.asarray(col, np.float32) * a


def silhouette_alpha(P, region, dark_thresh=120, floor=28, q=8):
    """Alpha for a dark silhouette (tree, roof) against a lighter sky, from the photo.
    region: HxW 0/1 mask where the object may be. Returns alpha 0..1."""
    H, W = P.shape[:2]
    L = cv2.cvtColor(P.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    small = cv2.resize(P, (W // q, H // q), interpolation=cv2.INTER_AREA).astype(np.uint8)
    dk = (cv2.resize(L, (W // q, H // q)) < dark_thresh).astype(np.uint8) * 255
    S = cv2.inpaint(small, cv2.dilate(dk, np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA)
    S = cv2.GaussianBlur(cv2.resize(S, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 12)
    SL = cv2.cvtColor(np.clip(S, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    a = np.clip((SL - L) / np.maximum(SL - floor, 20), 0, 1) ** 0.8 * region
    return np.clip((a - 0.12) / 0.7, 0, 1)


def clean_sky(P, remove_mask, q=4, radius=25):
    """Sky with unwanted things (house, eave, tree, ground) painted out, then blended
    smooth like pastel. remove_mask: uint8 255 where to repaint."""
    H, W = P.shape[:2]
    sm = cv2.resize(P.astype(np.uint8), (W // q, H // q), interpolation=cv2.INTER_AREA)
    mm = cv2.resize(remove_mask, (W // q, H // q), interpolation=cv2.INTER_NEAREST)
    inp = cv2.inpaint(sm, mm, radius, cv2.INPAINT_TELEA)
    inp = cv2.GaussianBlur(cv2.resize(inp, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 18)
    fm = cv2.GaussianBlur(remove_mask.astype(np.float32) / 255, (0, 0), 10)[..., None]
    sky = P * (1 - fm) + inp * fm
    sky = cv2.edgePreservingFilter(np.clip(sky, 0, 255).astype(np.uint8), flags=1, sigma_s=80, sigma_r=0.25)
    return cv2.GaussianBlur(sky.astype(np.float32), (0, 0), 3)


def glow(H, W, cx, cy, sx, sy):
    ys, xs = grid(H, W)
    return np.exp(-(((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2))


def fir(H, W, cx, base, h, w, seed):
    """Alpha of a drawn spruce/fir, tier by tier, slightly irregular (Adams draws each tier)."""
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.uint8)
    top = base - h; n = int(h / 7)
    cv2.line(m, (cx, top - 12), (cx, base), 255, 3, cv2.LINE_AA)
    for k in range(n):
        tt = (k + r.uniform(0, .6)) / n; y = top + tt * h
        hw = 1.7 * w * (0.08 + 0.92 * tt ** 0.85) * r.uniform(0.45, 1.1)
        for sgn in (-1, 1):
            if r.random() < 0.15 and 0.15 < tt < 0.9:
                continue
            L_ = hw * r.uniform(0.7, 1.0); drop = L_ * r.uniform(0.15, 0.45)
            pts = [(cx, y - 3), (cx + sgn * L_ * 0.5, y + drop * 0.3 - 4), (cx + sgn * L_, y + drop),
                   (cx + sgn * L_ * 0.55, y + drop * 0.7 + 5), (cx, y + 7)]
            cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
            for j in range(int(L_ / 6)):
                px = cx + sgn * L_ * j / max(1, L_ / 6); py = y + drop * j / max(1, L_ / 6)
                cv2.line(m, (int(px), int(py)), (int(px + sgn * r.uniform(2, 7)), int(py + r.uniform(3, 10))), 255, 1, cv2.LINE_AA)
    return m.astype(np.float32) / 255


def town_lights(H, W, y0, x0, x1, n=900, seed=5, depth=18):
    """Hazy point lights along a shore band starting at y0. Returns alpha map."""
    r = np.random.default_rng(seed); li = np.zeros((H, W), np.float32)
    for _ in range(n):
        x = r.uniform(x0, x1); y = y0 + 6 + r.gamma(1.6, depth)
        if y < H - 40:
            li[int(y), int(x)] = r.uniform(0.5, 1.0)
    return np.clip(cv2.GaussianBlur(li, (0, 0), 1.3) * 7 + cv2.GaussianBlur(li, (0, 0), 6) * 25, 0, 1)


def pastel_finish(img, seed=7, tooth_amt=0.018, vignette=0.18):
    """Blended pastel surface: soft bilateral blend, fine rag-board tooth, gentle vignette."""
    H, W = img.shape[:2]; r = np.random.default_rng(seed)
    u8 = np.clip(img, 0, 255).astype(np.uint8)
    img = cv2.bilateralFilter(u8, 7, 18, 5).astype(np.float32) * 0.7 + img * 0.3
    tooth = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 0.7)
    tooth += 0.6 * cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H))
    lum = img.mean(2, keepdims=True) / 255
    img = img * (1 + tooth_amt * tooth[..., None] * (0.4 + lum))
    ys, xs = grid(H, W)
    img *= (1 - vignette * (((xs - W / 2) / (W / 2)) ** 2 + ((ys - H / 2) / (H / 2)) ** 2))[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def thirds_crop(img, ratio, focal_xy, focal_third=(2, 2), max_top_trim=None):
    """Crop to width:height = ratio, putting focal point on a thirds intersection.
    focal_third=(col,row) with 1 or 2 (e.g. (2,2) = right third, lower third).
    Uses as much height as possible; trims top only as needed. Returns (crop, (x0,y0,w,h))."""
    H, W = img.shape[:2]; fx, fy = focal_xy; cx, cy = focal_third[0] / 3, focal_third[1] / 3
    # height so that focal y sits at cy, keeping the bottom edge where possible
    h = H
    y0 = 0
    if cy > 0 and fy / H > cy + 0.02:            # trim top so focal moves up to the line
        h = int(round((H - fy) / (1 - cy)))
        y0 = H - h
    if max_top_trim is not None and y0 > max_top_trim:
        y0 = max_top_trim; h = H - y0
    w = int(round(h * ratio))
    if w > W:
        w = W; h = int(round(w / ratio)); y0 = H - h
    x0 = int(np.clip(round(fx - cx * w), 0, W - w))
    return img[y0:y0 + h, x0:x0 + w], (x0, y0, w, h)


def thirds_overlay(img):
    """Preview copy with thirds grid drawn, for checking composition."""
    p = img.copy(); h, w = p.shape[:2]
    for i in (1, 2):
        cv2.line(p, (w * i // 3, 0), (w * i // 3, h), (0, 255, 0), 2)
        cv2.line(p, (0, h * i // 3), (w, h * i // 3), (0, 255, 0), 2)
    return p
