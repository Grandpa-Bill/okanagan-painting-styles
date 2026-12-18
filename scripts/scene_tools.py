#!/usr/bin/env python3
"""Scene-editing toolkit for OK-primitive-painting images (BGR uint8, OpenCV).

Each function takes and returns an image. Coordinates are pixels in the full-size image.
Always crop-and-look after each step; tune numbers, then re-run the whole chain from the
clean source so edits never stack on artefacts.

    import cv2, scene_tools as st
    im = cv2.imread('painting.jpg')
    im = st.remove_patch(im, (32, 941, 458, 1158), src_xy=(470, 941))
    im = st.mirror_lake(im, shore=932, bottom=990, x0=880, x1=1935)
    ...
"""
import cv2, numpy as np

# ---------------------------------------------------------------- helpers
def highpass(gray, sigma=5, clamp=22):
    g = gray.astype(np.float32)
    return np.clip(g - cv2.GaussianBlur(g, (0, 0), sigma), -clamp, clamp)

def poly_mask(shape, pts, aa=4):
    """Antialiased filled polygon mask (float 0..1)."""
    H, W = shape[:2]
    big = np.zeros((H * aa, W * aa), np.uint8)
    cv2.fillPoly(big, [np.round(np.asarray(pts, np.float32) * aa).astype(np.int32)], 255, cv2.LINE_AA)
    return cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def dark_or_green(im, v_max=80):
    """Typical foreground-tree mask (dark or green-dominant pixels)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    b, g, r = [im[..., i].astype(int) for i in range(3)]
    return ((hsv[..., 2] < v_max) | ((g >= b) & (g > r + 5))).astype(np.uint8) * 255

# ---------------------------------------------------------------- 1. remove an inset / object
def remove_patch(im, box, src_xy):
    """Replace box=(x0,y0,x1,y1) with same-size texture from src_xy, Poisson-blended.
    Pick a source with the same kind of content (foliage for foliage, sky for sky)."""
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0; sx, sy = src_xy
    src = np.zeros_like(im); src[y0:y1, x0:x1] = im[sy:sy + h, sx:sx + w]
    mask = np.zeros(im.shape[:2], np.uint8); mask[y0:y1, x0:x1] = 255
    return cv2.seamlessClone(src, im, mask, ((x0 + x1) // 2, (y0 + y1) // 2), cv2.NORMAL_CLONE)

# ---------------------------------------------------------------- 2. glassy mirror lake
def mirror_lake(im, shore, bottom, x0, x1, k=4.6, protect=None):
    """Still-water reflection between y=shore (far shoreline) and y=bottom.
    k compresses the reflection so the ridge + sky glow fit a narrow strip (true mirror = 1).
    protect: optional uint8 mask of foreground to keep (trees, lights); default = dark/green + bright."""
    H, W = im.shape[:2]; h, w = bottom - shore, x1 - x0
    src = cv2.bilateralFilter(im, 9, 40, 9)
    ys = (shore - 1 - np.arange(h) * k).astype(np.float32)
    mapy = np.repeat(ys[:, None], w, 1)
    mapx = np.repeat(np.arange(x0, x1, dtype=np.float32)[None, :], h, 0)
    rng = np.random.default_rng(7)
    mapx += cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), sigmaX=40, sigmaY=1.2) * 3
    refl = cv2.remap(src, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    refl = cv2.GaussianBlur(refl, (9, 1), 0)
    refl = refl * np.linspace(0.95, 0.85, h)[:, None, None] + np.array([10, 0, -6], np.float32)
    sheen = np.clip(cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), sigmaX=60, sigmaY=0.6) - 0.5, 0, None) * 120
    refl = np.clip(refl + sheen[..., None], 0, 255)
    yy = np.arange(h)[:, None]; xx = np.arange(w)[None, :]
    m = np.clip((h - 1 - yy) / 10, 0, 1) * np.clip(np.minimum(xx, w - 1 - xx) / 60, 0, 1)
    reg = im[shore:bottom, x0:x1]
    if protect is None:
        hsv = cv2.cvtColor(reg, cv2.COLOR_BGR2HSV)
        keep = (dark_or_green(reg, 85) > 0) | (hsv[..., 2] > 215)
    else:
        keep = protect[shore:bottom, x0:x1] > 0
    keep = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.5)
    m = (m * (1 - keep))[..., None]
    out = im.copy()
    out[shore:bottom, x0:x1] = np.clip(reg * (1 - m) + refl * m, 0, 255).astype(np.uint8)
    line = out[shore - 1:shore + 1, x0:x1].astype(np.float32)
    out[shore - 1:shore + 1, x0:x1] = np.clip(line * (1 - 0.35 * m[:2]), 0, 255).astype(np.uint8)
    return out

# ---------------------------------------------------------------- 3. fire / glow behind a ridge
def fire_behind(im, cx, cy, rx=300, ry=95, left_cut=None, occluder=None,
                smoke_y=None, smoke_h=26, strength=0.85):
    """Orange-to-pink glow centred (cx,cy), keeping brushwork. Optional dark smoke band at smoke_y
    (just above a ridge) so the ridge reads as dark-smoke-fire, front to back.
    left_cut: x where the glow must stop (e.g. a swale that is NOT lit). occluder: uint8 mask kept."""
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    occ = np.zeros((H, W), np.float32) if occluder is None else occluder.astype(np.float32) / 255
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
    if left_cut is not None: g *= np.clip((xx - left_cut) / 70, 0, 1)
    g = cv2.GaussianBlur(g * (1 - occ), (0, 0), 3)
    f = im.astype(np.float32)
    det = highpass(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 5, 40)[..., None]
    t = np.clip((cy - yy) / 220, 0, 1)[..., None]
    col = np.array([70, 135, 250], np.float32) * (1 - t) + np.array([120, 95, 235], np.float32) * t
    glowed = np.clip(col * 0.85 + det * 1.4 + f * 0.15, 0, 255)
    out = f * (1 - strength * g[..., None]) + glowed * strength * g[..., None]
    if smoke_y is not None:
        sm = np.exp(-((xx - cx) / (rx * 1.1)) ** 2) * np.exp(-((yy - smoke_y) / smoke_h) ** 2)
        if left_cut is not None: sm *= np.clip((xx - left_cut) / 60, 0, 1)
        sm = cv2.GaussianBlur(sm * (1 - occ), (0, 0), 4)
        det2 = highpass(cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), 5, 40)[..., None]
        smoke = np.clip(np.array([62, 52, 60], np.float32) + det2 * 1.2, 0, 255)
        out = out * (1 - 0.8 * sm[..., None]) + smoke * 0.8 * sm[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 4. add a landmark silhouette
def add_landmark(im, outline_px, texture_box, occluder=None, fringe=True, seed=11):
    """Paint a mountain/landmark from an outline (list of (x,y) in painting coords, closed polygon,
    bottom edge below the horizon) and fill it with REAL brushwork copied from texture_box=(x0,y0,x1,y1)
    of a neighbouring mountain, so it matches the range. occluder: uint8 mask of things in front
    (roofs, trees). fringe: tiny dark treeline along the crown."""
    H, W = im.shape[:2]
    m = poly_mask(im.shape, outline_px)
    if occluder is not None:
        m *= 1 - cv2.GaussianBlur(occluder.astype(np.float32) / 255, (3, 3), 0)
    ys, xs = np.where(m > 0.5)
    bx0, bx1, by0, by1 = xs.min() - 3, xs.max() + 3, ys.min() - 3, ys.max() + 3
    tx0, ty0, tx1, ty1 = texture_box
    fill = im.astype(np.float32).copy()
    fill[by0:by1, bx0:bx1] = cv2.resize(im[ty0:ty1, tx0:tx1].astype(np.float32), (bx1 - bx0, by1 - by0),
                                        interpolation=cv2.INTER_CUBIC)
    out = im.astype(np.float32) * (1 - m[..., None]) + fill * m[..., None]
    if fringe:
        rng = np.random.default_rng(seed); fr = np.zeros((H, W), np.float32)
        for x in range(bx0, bx1):
            col = np.where(m[by0:by1, x] > 0.5)[0]
            if len(col) == 0 or rng.random() > 0.15: continue
            y = by0 + col[0]
            if occluder is not None and occluder[max(0, y - 6), x] > 0: continue
            h = int(rng.integers(1, 4)); w = max(1, int(h * rng.uniform(0.4, 1.0)))
            cv2.fillPoly(fr, [np.array([(x, y - h), (x - w, y + 1), (x + w, y + 1)], np.int32)], 1.0, cv2.LINE_AA)
        out = out * (1 - 0.8 * fr[..., None]) + np.array([35, 30, 40], np.float32) * 0.8 * fr[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)

def outline_from_photo(photo_pts, anchor_photo, anchor_paint, scale):
    """Map an outline traced on a reference photo into painting coords."""
    ax, ay = anchor_photo; px, py = anchor_paint
    return [(px + scale * (x - ax), py + scale * (y - ay)) for x, y in photo_pts]

# ---------------------------------------------------------------- 5. shorten a tree
def shorten_tree(im, box, cut_y, drop, texture_box, roof=None):
    """Lower the upper part of a tree inside box=(x0,y0,x1,y1) by `drop` px (keeps its tip shape);
    rows below cut_y stay. Vacated area is inpainted and re-textured from texture_box."""
    H, W = im.shape[:2]; X0, Y0, X1, _ = box
    reg = im[Y0:cut_y, X0:X1]
    t = dark_or_green(reg, 100)
    t = cv2.morphologyEx(t, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    t = cv2.morphologyEx(t, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    if roof is not None: t[roof[Y0:cut_y, X0:X1] > 0] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(t)
    t = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 150]).astype(np.uint8) * 255
    T = np.zeros((H, W), np.uint8); T[Y0:cut_y, X0:X1] = t
    A = cv2.GaussianBlur(T.astype(np.float32) / 255, (3, 3), 0)
    hole = cv2.dilate(cv2.morphologyEx(T, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)), np.ones((13, 13), np.uint8))
    hole[cut_y - 2:] = 0
    if roof is not None: hole[roof > 0] = 0
    plate = cv2.inpaint(im, hole, 12, cv2.INPAINT_TELEA).astype(np.float32)
    tx0, ty0, tx1, ty1 = texture_box
    hp = highpass(cv2.cvtColor(im[ty0:ty1, tx0:tx1], cv2.COLOR_BGR2GRAY), 4, 30)
    Tex = np.zeros((H, W), np.float32); Tex[Y0:cut_y, X0:X1] = cv2.resize(hp, (X1 - X0, cut_y - Y0))
    plate += (Tex * 1.3 * cv2.GaussianBlur(hole.astype(np.float32) / 255, (0, 0), 3))[..., None]
    sh = np.zeros_like(im); sa = np.zeros((H, W), np.float32)
    sh[Y0 + drop:cut_y] = im[Y0:cut_y - drop]; sa[Y0 + drop:cut_y] = A[Y0:cut_y - drop]
    seam = np.clip((np.arange(H) - (cut_y - 14)) / 14, 0, 1)[:, None]
    sa *= 1 - seam
    out = plate * (1 - sa[..., None]) + sh.astype(np.float32) * sa[..., None]
    keep = np.zeros((H, W), np.float32); keep[cut_y - 14:] = seam[cut_y - 14:]
    out = out * (1 - keep[..., None]) + im.astype(np.float32) * keep[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)
