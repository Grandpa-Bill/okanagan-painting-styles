#!/usr/bin/env python3
"""Turn a photo into a thick-impasto, palette-knife oil painting with a dusk palette.

Usage:
  python3 impasto.py input.jpg output.jpg [--dusk 0..1] [--relief 0..2]
                     [--stroke 7] [--inset] [--width 2576]

--dusk   strength of the dusk grade (violet shadows, orange/pink highlights). 0 = keep photo colours.
--relief height of the paint ridges / metallic sheen. 1 = house style.
--stroke brush size in px at the output width (bigger = chunkier).
--inset  add the original photo bottom-left in a brushed-silver frame (house signature).
"""
import argparse, cv2, numpy as np

def dusk_grade(img, k):
    if k <= 0: return img
    f = img.astype(np.float32) / 255
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    shadow = np.array([0.55, 0.30, 0.38], np.float32)     # BGR blue-violet
    mid    = np.array([0.60, 0.42, 0.62], np.float32)     # lavender
    high   = np.array([0.45, 0.62, 1.00], np.float32)     # orange-pink
    t = lum[..., None]
    tint = np.where(t < 0.5, shadow + (mid - shadow) * (t / 0.5),
                    mid + (high - mid) * ((t - 0.5) / 0.5))
    graded = np.clip(f * 0.55 + tint * t * 1.05 + f * tint * 0.35, 0, 1)
    out = f * (1 - k) + graded * k
    hsv = cv2.cvtColor((out * 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * (1 + 0.35 * k), 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

def dusk_sky(img):
    """Replace a pale/overcast sky with a dusk gradient (violet above, orange-pink at the horizon),
    keeping the cloud shapes as light/dark modulation."""
    H, W = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    cand = ((hsv[..., 1] < 60) & (hsv[..., 2] > 120)).astype(np.uint8)
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab = cv2.connectedComponents(cand)
    top = set(np.unique(lab[:max(2, H // 50)])) - {0}
    sky = np.isin(lab, list(top)).astype(np.float32)
    if sky.sum() < 0.05 * H * W: return img
    ys = np.where(sky.any(1))[0]; horizon = ys.max()
    t = np.clip(np.arange(H) / max(1, horizon), 0, 1)[:, None, None]
    top_c = np.array([95, 55, 75], np.float32); mid_c = np.array([150, 95, 170], np.float32)
    low_c = np.array([110, 150, 245], np.float32)
    grad = np.where(t < 0.6, top_c + (mid_c - top_c) * (t / 0.6), mid_c + (low_c - mid_c) * ((t - 0.6) / 0.4))
    grad = np.broadcast_to(grad, (H, W, 3)).astype(np.float32)
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    mod = ((lum - lum[sky > 0].mean()) / 255.0)[..., None]
    new = np.clip(grad * (1 + 1.6 * mod), 0, 255)
    a = cv2.GaussianBlur(sky, (0, 0), 3)[..., None]
    return np.clip(img * (1 - a) + new * a, 0, 255).astype(np.uint8)

def paint(img, stroke):
    # chunky colour blocks (oil) + edge-preserving flattening (palette knife)
    base = cv2.xphoto.oilPainting(img, max(2, stroke), 1) if hasattr(cv2, 'xphoto') else img
    base = cv2.edgePreservingFilter(base, flags=1, sigma_s=40, sigma_r=0.35)
    return base

def stroke_height(img, stroke, seed=3):
    """Height map of knife strokes that follow the image's structure (structure tensor)."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=5); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=5)
    s = stroke * 2.0
    jxx = cv2.GaussianBlur(gx * gx, (0, 0), s); jyy = cv2.GaussianBlur(gy * gy, (0, 0), s)
    jxy = cv2.GaussianBlur(gx * gy, (0, 0), s)
    ang = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2      # along edges
    H, W = g.shape
    rng = np.random.default_rng(seed)
    hmap = np.zeros((H, W), np.float32)
    n = int(H * W / (stroke * stroke) * 0.55)
    ys = rng.integers(0, H, n); xs = rng.integers(0, W, n)
    for y, x in zip(ys, xs):
        a = ang[y, x]; L = stroke * rng.uniform(1.6, 3.2); w = stroke * rng.uniform(0.7, 1.2)
        cv2.ellipse(hmap, (int(x), int(y)), (int(L), max(1, int(w))), float(np.degrees(a)), 0, 360,
                    float(rng.uniform(0.5, 1.0)), -1, cv2.LINE_AA)
    # ridges at stroke edges: blur, then add a bit of the image's own detail
    hmap = cv2.GaussianBlur(hmap, (0, 0), 2.0)
    hmap += 0.6 * (g - cv2.GaussianBlur(g, (0, 0), 3))
    return hmap

def light(base, hmap, relief):
    """Raking-light shading + glossy specular = the metallic impasto sheen."""
    if relief <= 0: return base
    dx = cv2.Sobel(hmap, cv2.CV_32F, 1, 0, ksize=3); dy = cv2.Sobel(hmap, cv2.CV_32F, 0, 1, ksize=3)
    nz = 1.0 / (relief * 3.0)
    n = np.dstack([-dx, -dy, np.full_like(dx, nz)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.55, -0.6, 0.58], np.float32); L /= np.linalg.norm(L)
    diff = np.clip((n * L).sum(2), 0, 1)
    Hh = L + np.array([0, 0, 1], np.float32); Hh /= np.linalg.norm(Hh)
    spec = np.clip((n * Hh).sum(2), 0, 1) ** 40
    f = base.astype(np.float32)
    shade = (0.55 + 0.6 * diff)[..., None]
    out = f * shade + spec[..., None] * 255 * 0.55 * relief
    return np.clip(out, 0, 255).astype(np.uint8)

def add_inset(canvas, photo):
    H, W = canvas.shape[:2]
    iw = int(W * 0.155); ih = int(iw * photo.shape[0] / photo.shape[1])
    ih = min(ih, int(H * 0.17)); small = cv2.resize(photo, (iw, ih), interpolation=cv2.INTER_AREA)
    x0, y0, fr = int(W * 0.016), H - ih - int(H * 0.035), max(6, W // 300)
    frame = np.zeros((ih + 2 * fr, iw + 2 * fr, 3), np.float32)
    grad = np.linspace(170, 245, frame.shape[1])[None, :, None]       # brushed silver
    frame[:] = grad + np.random.default_rng(1).normal(0, 6, frame.shape)
    frame[fr:-fr, fr:-fr] = small
    out = canvas.copy()
    out[y0 - fr:y0 + ih + fr, x0 - fr:x0 + iw + fr] = np.clip(frame, 0, 255).astype(np.uint8)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--dusk', type=float, default=0.8)
    ap.add_argument('--relief', type=float, default=0.6)
    ap.add_argument('--stroke', type=int, default=9)
    ap.add_argument('--sky', choices=['keep','dusk'], default='dusk')
    ap.add_argument('--width', type=int, default=2576)
    ap.add_argument('--inset', action='store_true')
    a = ap.parse_args()
    src = cv2.imread(a.inp); assert src is not None, 'cannot read input'
    sc = a.width / src.shape[1]
    img = cv2.resize(src, (a.width, int(src.shape[0] * sc)), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
    if a.sky == 'dusk': img = dusk_sky(img)
    img = dusk_grade(img, a.dusk * (0.5 if a.sky == 'dusk' else 1.0))
    base = paint(img, a.stroke)
    h = stroke_height(base, a.stroke)
    out = light(base, h, a.relief)
    if a.inset: out = add_inset(out, img if a.dusk == 0 else cv2.resize(src, (img.shape[1], img.shape[0])))
    q = [cv2.IMWRITE_JPEG_QUALITY, 95] if a.out.lower().endswith(('.jpg', '.jpeg')) else []
    cv2.imwrite(a.out, out, q)
    print('wrote', a.out, out.shape[1], 'x', out.shape[0])

if __name__ == '__main__':
    main()
