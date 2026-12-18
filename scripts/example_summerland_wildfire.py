"""Worked example: Summerland Wild Fire in the Okanagan-realist (Irvine Adams) style.
Usage: python example_summerland_wildfire.py PHOTO.jpg OUT.jpg [--wide]
PHOTO must be the 2576x1190 East Bench photo (not included in the public repo) (coordinates below are tuned to it).
Each numbered section is one layer; copy the pattern, retune the numbers for a new scene.
"""
import cv2, numpy as np, re, sys, json, os
PHOTO, OUTP = sys.argv[1], sys.argv[2]
WIDE = '--wide' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)
P = cv2.imread(PHOTO).astype(np.float32)
H, W = P.shape[:2]
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
L = cv2.cvtColor(P.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)

def noise(scale, seed, oct=4):
    r = np.random.default_rng(seed); out = np.zeros((H, W), np.float32); a = 1; t = 0
    for o in range(oct):
        s = max(2, int(W / (scale / 2 ** o)))
        n = r.standard_normal((max(2, int(s * H / W)), s)).astype(np.float32)
        out += a * cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC); t += a; a *= 0.5
    return out / t

def curve(pts):
    return np.interp(np.arange(W), [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)

def mix(base, col, a):
    a = np.clip(a, 0, 1)[..., None]
    return base * (1 - a) + np.asarray(col, np.float32) * a

# ---------- 1. pine: alpha from the photo -------------------------------------
reg = np.zeros((H, W), np.float32); reg[:, :1160] = 1; reg[880:, 1050:] = 0
small = cv2.resize(P, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
dk = (cv2.resize(L, (W // 8, H // 8)) < 120).astype(np.uint8) * 255
dk[:, 150:] = 0
Sest = cv2.inpaint(small.astype(np.uint8), cv2.dilate(dk, np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA)
Sest = cv2.GaussianBlur(cv2.resize(Sest, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 12)
SL = cv2.cvtColor(np.clip(Sest, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
tA = np.clip((SL - L) / np.maximum(SL - 28, 20), 0, 1) ** 0.8 * reg
tA[1000:, :1050] = np.maximum(tA[1000:, :1050], (L[1000:, :1050] < 70) * np.clip((900 - xs[1000:, :1050]) / 200, 0, 1))
tA = np.clip((tA - 0.12) / 0.7, 0, 1)
tA[760:] *= (L[760:] < 75)
DX = -440 if WIDE else 315   # pine at left edge (wide) or framing left third (1.6:1)
M = np.float32([[1, 0, DX], [0, 1, 0]])
treeA = cv2.warpAffine(tA, M, (W, H), borderValue=0)
treeL = cv2.warpAffine(L, M, (W, H), borderValue=0)
# continue trunk/skirt to the bottom where shifting left a gap
treeA[1060:, :20] = 1

# ---------- 2. sky -----------------------------------------------------------
skyM = np.zeros((H, W), np.uint8)
skyM[cv2.dilate((tA > 0.05).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0] = 255
skyM[:330, 2220:] = 255          # eave
skyM[690:, 1740:] = 255          # house
skyM[760:, :] = 255              # everything below the ridge band
q = 4
sm = cv2.resize(P.astype(np.uint8), (W // q, H // q), interpolation=cv2.INTER_AREA)
mm = cv2.resize(skyM, (W // q, H // q), interpolation=cv2.INTER_NEAREST)
inp = cv2.inpaint(sm, mm, 25, cv2.INPAINT_TELEA)
inp = cv2.GaussianBlur(cv2.resize(inp, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 18)
fm = cv2.GaussianBlur(skyM.astype(np.float32) / 255, (0, 0), 10)[..., None]
sky = P * (1 - fm) + inp * fm
# pastel blending: smooth, keep the big cloud forms
sky = cv2.edgePreservingFilter(np.clip(sky, 0, 255).astype(np.uint8), flags=1, sigma_s=80, sigma_r=0.25).astype(np.float32)
sky = cv2.GaussianBlur(sky, (0, 0), 3)
# warm the low glow a touch, cool & darken the storm top-right
warm = np.exp(-(((xs - 1250) / 900) ** 2 + ((ys - 700) / 330) ** 2))
sky = mix(sky, (95, 140, 245), warm * 0.18)
storm = np.clip((xs - 1500) / 1000, 0, 1) * np.clip((700 - ys) / 600, 0, 1)
sky = sky * (1 - 0.18 * storm[..., None])
# soft cloud modelling (blended pastel strokes, horizontal)
cn = cv2.GaussianBlur(noise(700, 3), (0, 0), 6)
cn = cv2.resize(cv2.resize(cn, (W, H // 3)), (W, H))
sky += (cn * 14)[..., None] * np.clip((850 - ys) / 300, 0, 1)[..., None]

# ---------- 3. fire glow behind Giant's Head ----------------------------------
gx, gy = 1950, 880
glow = np.exp(-(((xs - gx) / 420) ** 2 + ((ys - gy) / 150) ** 2))
glow2 = np.exp(-(((xs - gx) / 260) ** 2 + ((ys - (gy + 10)) / 60) ** 2))
sky = mix(sky, (60, 120, 240), glow * 0.55)
sky = mix(sky, (90, 200, 255), glow2 * 0.85)
core = np.exp(-(((xs - 1965) / 230) ** 2 + ((ys - 852) / 26) ** 2))
sky = mix(sky, (150, 228, 255), core * 0.95)
# smoke rising, drifting toward viewer (east wind) - soft billows lit from below
sn = noise(500, 11, 5)
plume = np.exp(-(((xs - (gx - 180 + (880 - ys) * 0.55)) / (220 + (880 - ys) * 0.9)) ** 2)) * np.clip((880 - ys) / 120, 0, 1) * np.clip(ys / 300, 0, 1)
smk = np.clip(plume * (0.55 + 0.6 * sn), 0, 1)
lit = np.clip((ys - 350) / 500, 0, 1)
smkcol = np.stack([105 + 10 * lit, 100 + 40 * lit, 110 + 95 * lit], -1)
sky = sky * (1 - 0.6 * smk[..., None]) + smkcol * (0.6 * smk[..., None])

img = sky.copy()

# ---------- 4. far fire ridge (R2) with fire line ------------------------------
R2 = curve([(1350, 905), (1650, 893), (1850, 886), (2050, 889), (2250, 900), (2450, 912), (W, 920)])
R2 += cv2.GaussianBlur(rng.standard_normal((1, W)).astype(np.float32), (0, 0), 6)[0] * 2.5
m2 = (ys >= R2[None, :]) & (xs > 1350)
r2col = np.array([70, 62, 72], np.float32)
img[m2] = r2col
fl = np.exp(-((ys - (R2[None, :] - 1.5)) / 2.2) ** 2) * (xs > 1380) * np.clip((2380 - xs) / 150, 0, 1)
fl *= 0.55 + 0.45 * np.clip(noise(60, 21, 3) * 1.5 + 0.4, 0, 1)
img = mix(img, (140, 225, 255), np.clip(fl * 1.3, 0, 1))
halo = cv2.GaussianBlur(fl, (0, 0), 14) * 2.2
img = mix(img, (70, 150, 250), halo * (ys < R2[None, :] + 2))

# ---------- 5. main range R1 (left) -------------------------------------------
R1 = curve([(0, 790), (180, 784), (300, 793), (470, 781), (650, 789), (820, 799), (1000, 794), (1200, 803), (1330, 818), (1420, 843), (1520, 872), (1610, 905), (1700, 938)])
R1 += cv2.GaussianBlur(rng.standard_normal((1, W)).astype(np.float32), (0, 0), 5)[0] * 2.0
R1[1700:] = 2000
m1 = ys >= R1[None, :]
depth = np.clip((ys - R1[None, :]) / 150, 0, 1)
gul = cv2.GaussianBlur(noise(260, 31, 4), (0, 0), 2)
gul = cv2.resize(cv2.resize(gul, (W // 6, H)), (W, H))
fold = cv2.GaussianBlur(noise(160, 33, 5), (0, 0), 1.5)
r1 = np.stack([96 + 34 * depth, 86 + 28 * depth, 96 + 22 * depth], -1) + (gul * 16 + fold * 8)[..., None]
r1 = mix(r1, (128, 128, 148), np.clip((ys - 860) / 80, 0, 1) * 0.5)
r1 = mix(r1, (95, 150, 230), np.exp(-((ys - R1[None, :]) / 6) ** 2) * np.clip((xs - 900) / 600, 0, 1) * 0.5)  # warm rim
img = np.where(m1[..., None], r1, img)
# fire line descending the shoulder into the swale
fl1 = np.exp(-((ys - (R1[None, :] + 1)) / 2.0) ** 2) * np.clip((xs - 1230) / 120, 0, 1) * (xs < 1700)
fl1 *= np.clip(noise(50, 41, 3) * 1.6 + 0.35, 0, 1)
img = mix(img, (110, 205, 255), fl1 * 0.95)
img = mix(img, (70, 140, 245), cv2.GaussianBlur(fl1, (0, 0), 12) * 2.0 * (~m1))

# ---------- 6. Giant's Head silhouette + bench ---------------------------------
ph = json.load(open(os.path.join(HERE, '..', 'assets', 'giants_head_outline.json')))
poly = np.array([(x, y) for x, y in ph if y < 1200] + [(2420, 940), (1855, 940)], np.int32)
ghm = np.zeros((H, W), np.uint8); cv2.fillPoly(ghm, [poly], 255, lineType=cv2.LINE_AA)
ghA = ghm.astype(np.float32) / 255
ghy = (ys - 838) / 100
ghcol = np.stack([40 + 10 * ghy, 33 + 8 * ghy, 40 + 8 * ghy], -1) + (cv2.GaussianBlur(noise(120, 51), (0, 0), 1.5) * 4)[..., None]
img = img * (1 - ghA[..., None]) + ghcol * ghA[..., None]
edge = cv2.GaussianBlur(ghA, (0, 0), 1.2)
rim = np.clip(edge - cv2.GaussianBlur(ghA, (0, 0), 4) * 0.0, 0, 1) * (1 - ghA) * np.clip((925 - ys) / 40, 0, 1)
img = mix(img, (110, 205, 255), np.clip((cv2.dilate(ghA, np.ones((3, 3), np.uint8)) - ghA) * 1.0, 0, 1) * np.clip((915 - ys) / 30, 0, 1) * 0.9)
# north lake: faint distant shore hills to the right of the bench
nh = curve([(2380, 932), (2470, 928), (2576, 925)])
mn = (ys >= nh[None, :]) & (xs > 2410) & (ys < 940)
img[mn] = img[mn] * 0.5 + np.array([105, 95, 105], np.float32) * 0.5

# ---------- 7. lake: smoky mirror, minimal reflection ---------------------------
LK0, LK1 = 938, 1008
lk = (ys >= LK0) & (ys < LK1)
t = np.clip((ys - LK0) / (LK1 - LK0), 0, 1)
lake = np.stack([88 - 18 * t, 82 - 18 * t, 92 - 16 * t], -1)
rip = cv2.resize(cv2.resize(noise(400, 61), (W // 2, H // 12)), (W, H)) * 6
lake += rip[..., None]
refl = np.exp(-((xs - 1930) / 260) ** 2) * np.exp(-((ys - LK0) / 30))
lake = mix(lake, (80, 150, 230), refl * 0.55 * (0.7 + 0.3 * np.sin(ys * 0.9 + rip)))
img = np.where(lk[..., None], lake, img)
haze = np.exp(-((ys - 940) / 14) ** 2)
img = mix(img, (130, 135, 160), haze * 0.35)

# ---------- 8. near shore: hazy town lights + dark slope ------------------------
sh = curve([(0, 1008), (W, 1008)])
ms = ys >= LK1
tt = np.clip((ys - LK1) / (H - LK1), 0, 1)
shore = np.stack([62 - 25 * tt, 56 - 24 * tt, 64 - 24 * tt], -1)
img = np.where(ms[..., None], shore, img)
lights = np.zeros((H, W), np.float32)
for _ in range(900):
    x = rng.uniform(300, W); y = LK1 + 6 + rng.gamma(1.6, 18)
    if y > H - 40: continue
    lights[int(y), int(x)] = rng.uniform(0.5, 1.0)
lb = cv2.GaussianBlur(lights, (0, 0), 1.3) * 7 + cv2.GaussianBlur(lights, (0, 0), 6) * 25
img = mix(img, (120, 200, 255), np.clip(lb, 0, 1))
img = mix(img, (110, 120, 150), np.clip((1070 - ys) / 60, 0, 1) * ms * 0.25)   # smoke over town

# ---------- 9. foreground firs from photo + new firs right ----------------------
fr = np.zeros((H, W), np.float32); fr[870:, 1060:1580] = 1; fr *= np.clip((xs - 1100) / 50, 0, 1)
bgL = cv2.GaussianBlur(cv2.inpaint(cv2.resize(L, (W // 8, H // 8)).astype(np.uint8),
                       (cv2.resize(L, (W // 8, H // 8)) < 70).astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA), (0, 0), 2)
bgL = cv2.resize(bgL, (W, H)).astype(np.float32)
fA = np.clip((bgL - L) / np.maximum(bgL - 22, 25), 0, 1) * fr
fA = np.clip((fA - 0.25) / 0.6, 0, 1)
# extra firs: drawn spruce silhouettes (Adams draws each tier)
def fir(cx, base, h, w, seed):
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.uint8)
    top = base - h; n = int(h / 7)
    cv2.line(m, (cx, top - 12), (cx, base), 255, 3, cv2.LINE_AA)
    for k in range(n):
        tt = (k + r.uniform(0, .6)) / n; y = top + tt * h
        hw = 1.7 * w * (0.08 + 0.92 * tt ** 0.85) * r.uniform(0.45, 1.1)
        for sgn in (-1, 1):
            if r.random() < 0.15 and 0.15 < tt < 0.9: continue
            L_ = hw * r.uniform(0.7, 1.0); drop = L_ * r.uniform(0.15, 0.45)
            pts = [(cx, y - 3), (cx + sgn * L_ * 0.5, y + drop * 0.3 - 4), (cx + sgn * L_, y + drop),
                   (cx + sgn * L_ * 0.55, y + drop * 0.7 + 5), (cx, y + 7)]
            cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
            for j in range(int(L_ / 6)):
                px = cx + sgn * L_ * j / max(1, L_ / 6); py = y + drop * j / max(1, L_ / 6)
                cv2.line(m, (int(px), int(py)), (int(px + sgn * r.uniform(2, 7)), int(py + r.uniform(3, 10))), 255, 1, cv2.LINE_AA)
    return m.astype(np.float32) / 255
fA2 = np.zeros_like(fA)
for (cx, h, w, sd) in [(1620, 360, 80, 1), (1700, 250, 62, 2), (2050, 235, 60, 3), (2150, 195, 52, 4), (2470, 260, 66, 5), (2565, 320, 78, 6), (900, 150, 45, 7)]:
    fA2 = np.maximum(fA2, fir(cx, H + 10, h, w, sd))
firA = np.maximum(fA, fA2)
firc = np.array([30, 27, 32], np.float32)
img = mix(img, firc, firA)
img = mix(img, (80, 150, 230), np.clip(cv2.dilate(firA, np.ones((3, 3), np.uint8)) - firA, 0, 1) * np.clip((1000 - ys) / 80, 0, 1) * 0.35)

# ---------- 10. the big pine at the left edge ----------------------------------
tc = np.stack([24 + treeL * 0.08, 21 + treeL * 0.07, 27 + treeL * 0.08], -1)
rimT = np.clip(cv2.dilate(treeA, np.ones((3, 3), np.uint8)) - treeA, 0, 1) * np.clip((xs - 250) / 400, 0, 1) * np.clip((900 - ys) / 300, 0, 1)
img = img * (1 - treeA[..., None]) + tc * treeA[..., None]
img = mix(img, (70, 120, 210), rimT * 0.35)

# ---------- 11. Adams pastel finish ---------------------------------------------
u8 = np.clip(img, 0, 255).astype(np.uint8)
soft = cv2.bilateralFilter(u8, 7, 18, 5).astype(np.float32)
img = soft * 0.7 + img * 0.3
tooth = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.7)
tooth = tooth + 0.6 * cv2.resize(rng.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H))
lum = img.mean(2, keepdims=True) / 255
img = img * (1 + 0.018 * tooth[..., None] * (0.4 + lum))
vig = 1 - 0.18 * (((xs - W / 2) / (W / 2)) ** 2 + ((ys - H / 2) / (H / 2)) ** 2)
img *= vig[..., None]
out = np.clip(img, 0, 255).astype(np.uint8)
if not WIDE:
    out = out[70:1190, 765:765 + 1792]   # 1.6:1, GH summit on right-third x lower-third
cv2.imwrite(OUTP, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
