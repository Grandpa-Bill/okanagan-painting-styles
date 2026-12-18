#!/usr/bin/env python3
"""Compose a photo before painting: find focal points, rank canvas ratios, crop to thirds.

Three steps, so Claude can stop and ask the person between them:

  1) find   - score the photo, list 2-4 candidate focal points, save a numbered preview
       python3 compose.py find photo.jpg --out work/
       -> work/focal_candidates.jpg  (numbered circles)   work/focal_candidates.json

  2) ratios - for the chosen focal point, rank the canvas ratios and preview the top two
       python3 compose.py ratios photo.jpg --point 2 --out work/      (candidate number)
       python3 compose.py ratios photo.jpg --xy 1840,610 --out work/  (or exact pixels)
       -> work/ratio_options.jpg (top two side by side, thirds grid)  work/ratio_options.json

  3) crop   - crop at full resolution with the focal point on a thirds intersection
       python3 compose.py crop photo.jpg --point 2 --ratio golden --out work/
       optional: --third 2,1 (column,row of the thirds line, 1 or 2) --portrait
       -> work/composed.jpg (feed this to a style script)   work/composed_grid.jpg

Ratios: square 1:1, 4:5, 3:4, 2:3, wide 1.6:1 (8:5), golden 10:6.161, panorama 2:1.
Needs opencv-python and numpy.
"""
import argparse, json, os, cv2, numpy as np

RATIOS = {  # name: (width/height in landscape, label, common canvas sizes)
    'square':   (1.0,      '1:1',       '12x12, 24x24 in'),
    '4:5':      (5 / 4,    '4:5',       '8x10, 16x20 in'),
    '3:4':      (4 / 3,    '3:4',       '12x16, 18x24 in'),
    '2:3':      (3 / 2,    '2:3',       '20x30, 24x36 in'),
    'wide':     (1.6,      '1.6:1',     '16x10, 24x15 in'),
    'golden':   (10 / 6.161, '10:6.161 (golden)', '16x9.9 in custom'),
    'panorama': (2.0,      '2:1',       '10x20, 12x24, 24x48 in'),
}
WORK_W = 900  # analysis width; crops are applied at full resolution


# ---------- step 1: find candidate focal points ----------

def glow(img):
    """Bright, warm light: sunset, fire, lit windows."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1] / 255, hsv[..., 2] / 255
    warm = ((h < 30) | (h > 160)).astype(np.float32)
    g = v ** 2 * (0.4 + 0.6 * warm * s)
    g = cv2.GaussianBlur(g, (0, 0), 12)
    return g / (g.max() + 1e-6)


def standout(img):
    """Centre-surround contrast at a coarse scale: shapes that differ from what
    is around them (a dark landmark on a bright sky, a lit band under cloud).
    Fine texture such as pine needles averages out at this scale."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    w = img.shape[1]
    small = cv2.resize(lab, (64, int(64 * img.shape[0] / w)), interpolation=cv2.INTER_AREA)
    out = np.zeros(small.shape[:2], np.float32)
    for c_sig, s_sig in ((1.0, 4.0), (1.5, 7.0)):
        c = cv2.GaussianBlur(small, (0, 0), c_sig); sr = cv2.GaussianBlur(small, (0, 0), s_sig)
        d = c - sr
        out += np.sqrt(d[..., 0] ** 2 + 0.5 * d[..., 1] ** 2 + 0.5 * d[..., 2] ** 2)
    out = cv2.resize(out, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)
    return out / (out.max() + 1e-6)


def texture(img):
    """Busy fine texture (foliage, gravel): high = busy."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    t = cv2.GaussianBlur(lap, (0, 0), 10)
    return t / (t.max() + 1e-6)


def edge_weight(h, w):
    """Focal points hugging the frame edge can't sit on a thirds line."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx / w, 1 - xx / w), np.minimum(yy / h, 1 - yy / h))
    return np.clip(d / 0.12, 0, 1)


def find(img, n=4):
    h, w = img.shape[:2]
    so, gl, tx = standout(img), glow(img), texture(img)
    score = (0.55 * so + 0.45 * gl) * (1 - 0.6 * tx) * edge_weight(h, w)
    score /= score.max() + 1e-6
    cands = []
    s = score.copy()
    rad = int(0.15 * w)
    for _ in range(n + 3):                            # non-max suppression
        y, x = np.unravel_index(np.argmax(s), s.shape)
        if s[y, x] < 0.25:
            break
        cands.append({'x': int(x), 'y': int(y), 'score': float(s[y, x])})
        cv2.circle(s, (int(x), int(y)), rad, 0, -1)
    # Two peaks on one object (glow round a landmark, one patch of sky) -> one point between them.
    merged, used = [], set()
    for i, a in enumerate(cands):
        if i in used:
            continue
        for j in range(i + 1, len(cands)):
            b = cands[j]
            near = np.hypot(a['x'] - b['x'], a['y'] - b['y']) < 0.2 * w
            flank = abs(a['x'] - b['x']) < 0.3 * w and abs(a['y'] - b['y']) < 0.06 * h
            if j not in used and (near or flank):
                a = {'x': (a['x'] + b['x']) // 2, 'y': (a['y'] + b['y']) // 2,
                     'score': max(a['score'], b['score']) + 0.05}
                used.add(j); break
        merged.append(a)
    cands = [c for c in sorted(merged, key=lambda c: -c['score']) if c['score'] >= 0.5][:n]
    for c in cands:
        c['kind'] = 'bright glow' if gl[c['y'], c['x']] > so[c['y'], c['x']] else 'stand-out shape'
        c['score'] = round(min(1.0, c['score']), 3)
    for i, c in enumerate(cands, 1):
        c['id'] = i
    return cands, score


def draw_candidates(img, cands):
    out = img.copy()
    r = max(18, img.shape[1] // 30)
    for c in cands:
        p = (c['x'], c['y'])
        cv2.circle(out, p, r, (0, 0, 0), 6, cv2.LINE_AA)
        cv2.circle(out, p, r, (255, 255, 255), 3, cv2.LINE_AA)
        txt = str(c['id']); fs = r / 22
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_DUPLEX, fs, 2)
        org = (p[0] + r + 4, p[1] + th // 2)
        cv2.putText(out, txt, org, cv2.FONT_HERSHEY_DUPLEX, fs, (0, 0, 0), 6, cv2.LINE_AA)
        cv2.putText(out, txt, org, cv2.FONT_HERSHEY_DUPLEX, fs, (255, 255, 255), 2, cv2.LINE_AA)
    return out


# ---------- step 2/3: crop to thirds and rank ratios ----------

def best_crop(W, H, r, fx, fy, third=None):
    """Largest crop of aspect r (w/h) inside WxH with (fx,fy) on a thirds point.
    Tries all four intersections unless third=(col,row) is given. Returns (x0,y0,w,h,third)."""
    best = None
    options = [third] if third else [(c, rw) for c in (1, 2) for rw in (1, 2)]
    for col, row in options:
        tx, ty = col / 3, row / 3
        # crop width limited by space left/right of the focal point, height likewise
        wmax = min(fx / tx if tx else W, (W - fx) / (1 - tx), W)
        hmax = min(fy / ty if ty else H, (H - fy) / (1 - ty), H)
        cw = min(wmax, hmax * r); ch = cw / r
        x0, y0 = fx - tx * cw, fy - ty * ch
        if cw < 40 or ch < 40:
            continue
        if best is None or cw * ch > best[2] * best[3]:
            best = (int(round(x0)), int(round(y0)), int(round(cw)), int(round(ch)), (col, row))
    return best


def subject_shape(score):
    """Aspect (w/h) of the main interest region, to favour wide or tall canvases."""
    m = (score > np.quantile(score, 0.92)).astype(np.uint8)
    ys, xs = np.nonzero(m)
    if len(xs) < 10:
        return 1.5
    return max(0.3, (np.percentile(xs, 95) - np.percentile(xs, 5) + 1) /
               (np.percentile(ys, 95) - np.percentile(ys, 5) + 1))


def rank(img, score, fx, fy):
    H, W = img.shape[:2]
    shape = subject_shape(score)
    total = score.sum() + 1e-6
    rows = []
    for name, (r, label, sizes) in RATIOS.items():
        for portrait in ((False, True) if r != 1.0 else (False,)):
            rr = 1 / r if portrait else r
            c = best_crop(W, H, rr, fx, fy)
            if not c:
                continue
            x0, y0, cw, ch, th = c
            area = cw * ch / (W * H)
            kept = score[y0:y0 + ch, x0:x0 + cw].sum() / total
            fit = 1 - min(1, abs(np.log(rr / min(shape, 3.0))) / 1.5)
            s = 0.4 * area + 0.35 * kept + 0.25 * fit
            rows.append({'ratio': name, 'label': label + (' portrait' if portrait else ''),
                         'portrait': portrait, 'sizes': sizes, 'third': list(th),
                         'crop': [x0, y0, cw, ch], 'kept_area': round(area, 2),
                         'kept_interest': round(float(kept), 2), 'score': round(float(s), 3)})
    return sorted(rows, key=lambda d: -d['score'])


def grid(img, colour=(255, 255, 255)):
    out = img.copy(); h, w = out.shape[:2]; t = max(1, w // 400)
    for k in (1, 2):
        for p1, p2 in (((w * k // 3, 0), (w * k // 3, h)), ((0, h * k // 3), (w, h * k // 3))):
            cv2.line(out, p1, p2, (0, 0, 0), t + 2, cv2.LINE_AA)
            cv2.line(out, p1, p2, colour, t, cv2.LINE_AA)
    return out


def side_by_side(img, rows, fx, fy):
    tiles = []
    for d in rows[:2]:
        x0, y0, cw, ch = d['crop']
        t = grid(img[y0:y0 + ch, x0:x0 + cw])
        cv2.circle(t, (int(fx - x0), int(fy - y0)), max(8, cw // 60), (255, 255, 255), 2, cv2.LINE_AA)
        t = cv2.resize(t, (int(t.shape[1] * 420 / t.shape[0]), 420))
        cv2.putText(t, d['label'], (12, 34), cv2.FONT_HERSHEY_DUPLEX, 0.9, (0, 0, 0), 5, cv2.LINE_AA)
        cv2.putText(t, d['label'], (12, 34), cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    gap = np.full((420, 20, 3), 255, np.uint8)
    return np.hstack([tiles[0], gap, tiles[1]]) if len(tiles) == 2 else tiles[0]


# ---------- CLI ----------

def load(path):
    full = cv2.imread(path); assert full is not None, f'cannot read {path}'
    k = WORK_W / full.shape[1]
    small = cv2.resize(full, (WORK_W, int(full.shape[0] * k)), interpolation=cv2.INTER_AREA)
    return full, small, k


def focal(args, small, k, out):
    if args.xy:
        x, y = (int(v) for v in args.xy.split(','))
        return x * k, y * k
    with open(os.path.join(out, 'focal_candidates.json')) as f:
        c = {d['id']: d for d in json.load(f)['candidates']}[args.point]
    return c['x'], c['y']


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('step', choices=['find', 'ratios', 'crop'])
    p.add_argument('photo'); p.add_argument('--out', default='.')
    p.add_argument('--point', type=int, help='candidate number from step 1')
    p.add_argument('--xy', help='focal point in full-size pixels, e.g. 1840,610')
    p.add_argument('--ratio', choices=list(RATIOS)); p.add_argument('--portrait', action='store_true')
    p.add_argument('--third', help='col,row of the thirds point, each 1 or 2')
    a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
    full, small, k = load(a.photo)

    if a.step == 'find':
        cands, _ = find(small)
        cv2.imwrite(os.path.join(a.out, 'focal_candidates.jpg'), draw_candidates(small, cands),
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
        for c in cands:
            c['full_xy'] = [int(c['x'] / k), int(c['y'] / k)]
        json.dump({'photo': a.photo, 'work_scale': k, 'candidates': cands},
                  open(os.path.join(a.out, 'focal_candidates.json'), 'w'), indent=1)
        for c in cands:
            print(f"{c['id']}: {c['kind']:<22} at {c['full_xy']}  score {c['score']}")
        return

    fx, fy = focal(a, small, k, a.out)
    _, score = find(small)
    if a.step == 'ratios':
        rows = rank(small, score, fx, fy)
        cv2.imwrite(os.path.join(a.out, 'ratio_options.jpg'), side_by_side(small, rows, fx, fy),
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
        json.dump(rows, open(os.path.join(a.out, 'ratio_options.json'), 'w'), indent=1)
        for i, d in enumerate(rows[:5], 1):
            print(f"{i}. {d['label']:<26} keeps {int(d['kept_area']*100)}% of photo, "
                  f"{int(d['kept_interest']*100)}% of interest  ({d['sizes']})")
        return

    # crop at full resolution
    r = RATIOS[a.ratio][0]; r = 1 / r if a.portrait else r
    th = tuple(int(v) for v in a.third.split(',')) if a.third else None
    F = full.shape
    c = best_crop(F[1], F[0], r, fx / k, fy / k, th)
    assert c, 'focal point too close to the edge for that ratio; try another ratio or --third'
    x0, y0, cw, ch, th = c
    if cw * ch < 0.25 * F[0] * F[1]:
        print(f'WARNING: this crop keeps only {int(100 * cw * ch / (F[0] * F[1]))}% of the photo. '
              'The focal point is near an edge; try another ratio, --third, or a different point.')
    crop = full[y0:y0 + ch, x0:x0 + cw]
    cv2.imwrite(os.path.join(a.out, 'composed.jpg'), crop, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(os.path.join(a.out, 'composed_grid.jpg'), grid(crop), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f'composed.jpg {cw}x{ch}  ratio {a.ratio}{" portrait" if a.portrait else ""}  '
          f'focal on thirds point col {th[0]}, row {th[1]}')


if __name__ == '__main__':
    main()
