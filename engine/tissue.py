"""The skin she bites into: one big painted cross-section (world x -300..300, y 0 = surface, 480 = deep fat).
Painted once and cached; the video then bends it, lights it and fills its vessels with moving cells."""
import math, os
import numpy as np
from PIL import Image
from px import *

HERE = os.path.dirname(os.path.abspath(__file__))
X0, X1, Y0, Y1 = -300, 300, -90, 470
W_, H_ = X1 - X0, Y1 - Y0

CORN = ramp((236, 190, 150), 7, sh=(120, 60, 70), hi=(255, 246, 222))
EPI = ramp((226, 120, 138), 9, sh=(96, 24, 74), hi=(255, 222, 214))
EPID = ramp((186, 74, 112), 9, sh=(70, 16, 66), hi=(255, 190, 196))
NUC = ramp((132, 44, 104), 6, sh=(56, 12, 60), hi=(226, 130, 170))
DERM = ramp((196, 92, 104), 9, sh=(84, 20, 62), hi=(255, 206, 186))
COLL = [ramp((224, 138, 132), 8, sh=(118, 36, 74), hi=(255, 232, 210)), ramp((206, 112, 120), 8, sh=(104, 28, 70), hi=(255, 214, 196)),
        ramp((236, 164, 146), 8, sh=(130, 48, 76), hi=(255, 242, 222))]
WALL = ramp((222, 78, 92), 9, sh=(92, 10, 50), hi=(255, 200, 180))
LUM = ramp((112, 14, 36), 7, sh=(40, 2, 26), hi=(190, 50, 60))
FAT = ramp((244, 190, 88), 9, sh=(160, 70, 60), hi=(255, 250, 206))
NERV = ramp((250, 206, 92), 8, sh=(150, 78, 44), hi=(255, 255, 214))
HAIR = ramp((92, 56, 50), 7, sh=(26, 10, 30), hi=(240, 190, 150))
CAP = ramp((206, 34, 50), 8, sh=(84, 4, 40), hi=(255, 176, 156))
MAST = ramp((150, 84, 190), 9, sh=(48, 18, 84), hi=(244, 206, 255))
GRAN = ramp((222, 130, 236), 6, sh=(96, 34, 130), hi=(255, 236, 255))


def surf(x):
    """gentle natural bumps of the skin surface"""
    return 2.6 * np.sin(x * 0.043) + 1.6 * np.sin(x * 0.107 + 1.3)


def rete(x):
    """wavy border between the outer skin and the living layer below"""
    return 70 + 11 * np.sin(x * 0.112 + 0.4) + 3 * np.sin(x * 0.045 + 2)


VES = curve([(-330, 256), (-190, 236), (-80, 214), (30, 216), (140, 238), (240, 226), (330, 204)], 132)
VR = 30.0                                                 # outer radius of the big vessel
LR = 23.5                                                 # inside
CAPS = []                                                 # small loops climbing into the bumps
for cx, side in ((-218, 1), (-106, -1), (62, 1), (174, -1)):
    i = int(np.argmin(abs(VES[:, 0] - cx)))
    vy = VES[i, 1] - VR + 5
    CAPS.append(curve([(cx, vy), (cx - 6 * side, vy - 40), (cx - 12 * side, 118), (cx - 9 * side, 92), (cx, 82), (cx + 9 * side, 92),
                       (cx + 11 * side, 122), (cx + 22 * side, vy - 36), (cx + 30 * side, vy + 4)], 56))
NERVE = curve([(-330, 330), (-200, 312), (-110, 300), (-52, 262), (-70, 196), (-52, 150), (-40, 112), (-34, 84)], 84)
NERVE_B = [curve([(-52, 150), (-24, 128), (-12, 100), (-8, 72)], 24), curve([(-70, 196), (-96, 160), (-86, 120), (-78, 88)], 30),
           curve([(-110, 300), (20, 306), (130, 292), (196, 250) if False else (210, 296), (330, 300)], 60)]
MASTS = [(-34, 164, 15), (42, 152, 16), (104, 178, 14), (-128, 172, 14), (14, 122, 12), (86, 116, 12)]


def path_at(P, s):
    """point and direction at arc length s"""
    d = np.hypot(*np.diff(P, axis=0).T)
    c = np.concatenate([[0], np.cumsum(d)])
    s = np.clip(s, 0, c[-1] - 1e-6)
    i = np.clip(np.searchsorted(c, s, 'right') - 1, 0, len(d) - 1)
    t = (s - c[i]) / np.maximum(d[i], 1e-9)
    a, b = P[i], P[i + 1]
    t = np.asarray(t)[..., None] if np.ndim(s) else t
    dirv = (b - a) / (np.maximum(d[i], 1e-9)[..., None] if np.ndim(s) else max(d[i], 1e-9))
    return a + (b - a) * t, dirv


def length(P):
    return float(np.hypot(*np.diff(P, axis=0).T).sum())


def cells(reg, seeds, sx, sy, pal, nuc, gap=1.5, nr=0.30, bump=0.42, seed=0):
    h, w = reg
    idx, d1, d2, dx, dy = voronoi(w, h, seeds, sx, sy)
    size = math.sqrt(w * h / len(seeds)) / 2
    nx, ny = np.clip(dx / size / sx, -1, 1), np.clip(dy / size / sy, -1, 1)
    r = np.random.default_rng(seed)
    var = r.uniform(-0.07, 0.07, len(seeds))[idx]
    v = 0.56 + var - bump * (nx * 0.46 + ny * 0.66) * 0.9
    edge = d2 - d1
    v = np.where(edge < gap, 0.13, np.where(edge < gap + 1.3, v - 0.12, v))
    col = tone(v, pal)
    k = r.uniform(0.8, 1.2, len(seeds))[idx]
    nq = np.hypot(dx / sx, dy / sy) / max(1e-6, size * nr * 1.6) / k
    nv = 0.45 - 0.5 * (nx * 1.3 + ny * 1.6) * 0.6
    col = np.where((nq < 1)[..., None], tone(nv, nuc), col)
    return col, idx, edge


def jitter(w, h, cx, cy, seed, j=0.38):
    r = np.random.default_rng(seed)
    out = []
    for a, y in enumerate(np.arange(-cy, h + cy, cy)):
        for x in np.arange(-cx, w + cx, cx):
            out.append((x + (cx / 2 if a % 2 else 0) + r.uniform(-j, j) * cx, y + r.uniform(-j, j) * cy))
    return np.array(out)


def paint():
    A = Art(X0, Y0, X1, Y1)
    Y, X = np.mgrid[0:H_, 0:W_].astype(float)
    X += X0 + 0.5
    Y += Y0 + 0.5
    S, Rt = surf(X), rete(X)
    n1, n2 = vnoise(W_, H_, 46, 1), vnoise(W_, H_, 13, 2)
    # ---- dermis ground ----
    rgb = tone(0.30 + 0.24 * n1 + 0.10 * n2 - 0.0004 * (Y - 70), DERM)
    A.rgb[:] = rgb
    A.a[:] = np.where(Y >= S, 255, 0)
    # collagen: hundreds of wavy bundles, far ones dark, near ones light
    r = np.random.default_rng(7)
    for layer in range(3):
        for i in range((150, 120, 62)[layer]):
            cx, cy = r.uniform(X0 - 20, X1 + 20), r.uniform(92, 316)
            ln, an = r.uniform(50, 130), r.normal(0, 0.24)
            ph, am = r.uniform(0, 6.28), r.uniform(2, 6)
            k = np.linspace(-0.5, 0.5, 14)
            px_ = cx + k * ln * math.cos(an)
            py_ = cy + k * ln * math.sin(an) + am * np.sin(k * 9 + ph)
            rad = r.uniform(1.4, 3.0) * (0.75 + 0.3 * layer)
            A.tube(np.c_[px_, py_], rad * (1 - 0.6 * (2 * abs(k)) ** 3), COLL[int(r.integers(3))], amb=0.10 + 0.13 * layer, dif=0.42 + 0.08 * layer,
                   tex=lambda s, q, side: (0, 0.05 * np.sin(s * 1.3)))
    # resting repair cells: thin spindles with a nucleus
    for i in range(26):
        cx, cy, an = r.uniform(X0, X1), r.uniform(104, 305), r.normal(0, 0.4)
        c, s = math.cos(an), math.sin(an)
        A.tube([(cx - 13 * c, cy - 13 * s), (cx, cy), (cx + 13 * c, cy + 13 * s)], [0.6, 3.1, 0.6], COLL[2])
        A.ball(cx, cy, 3.6, 1.9, NUC, rot=an)
    # ---- fat ----
    fy = 322 + 9 * np.sin(X * 0.035 + 1) + 5 * np.sin(X * 0.083)
    col, _, _ = cells((H_, W_), jitter(W_, H_, 34, 29, 3), 1, 1, FAT, FAT, gap=2.2, nr=0.0, bump=0.5, seed=4)
    glint = vnoise(W_, H_, 9, 8)
    A.rgb = np.where((Y > fy)[..., None], col, A.rgb)
    A.rgb = np.where(((Y > fy - 3) & (Y <= fy))[..., None], tone(np.full(X.shape, 0.24), DERM), A.rgb)
    # ---- outer living skin ----
    seeds = jitter(W_, H_, 13, 11.5, 11, 0.30)
    flat = np.clip((Y - S - 13) / 46, 0, 1)
    c1, _, _ = cells((H_, W_), seeds, 1.06, 0.94, EPI, NUC, gap=1.15, nr=0.52, seed=5)
    c2, _, _ = cells((H_, W_), jitter(W_, H_, 9.0, 14, 12, 0.24), 0.8, 1.3, EPID, NUC, gap=1.0, nr=0.62, seed=6)
    c3, _, _ = cells((H_, W_), jitter(W_, H_, 19, 6.6, 13, 0.3), 1.7, 0.62, EPI, NUC, gap=0.8, nr=0.34, seed=9)
    m = (Y >= S) & (Y < Rt)
    A.rgb = np.where(m[..., None], c1, A.rgb)
    A.rgb = np.where((m & (Y > Rt - 14))[..., None], c2, A.rgb)
    A.rgb = np.where((m & (Y < S + 27))[..., None], c3, A.rgb)
    A.rgb = np.where(((Y >= Rt) & (Y < Rt + 2.4))[..., None], np.array((255, 206, 208), np.uint8), A.rgb)
    A.rgb = np.where(((Y >= Rt + 2.4) & (Y < Rt + 4.4))[..., None], np.array((150, 40, 84), np.uint8), A.rgb)
    # ---- dead flakes on top ----
    c4, _, _ = cells((H_, W_), jitter(W_, H_, 27, 3.8, 14, 0.34), 3.2, 0.52, CORN, CORN, gap=0.45, nr=0.0, bump=0.3, seed=10)
    A.rgb = np.where(((Y >= S) & (Y < S + 14))[..., None], c4, A.rgb)
    A.rgb = np.where(((Y >= S) & (Y < S + 1.4))[..., None], np.array((255, 246, 222), np.uint8), A.rgb)
    A.rgb = np.where(((Y >= S + 14) & (Y < S + 15.2))[..., None], np.array((150, 62, 84), np.uint8), A.rgb)
    for i in range(16):                                   # loose flakes sticking up
        x = r.uniform(X0 + 5, X1 - 5)
        y = float(surf(np.array(x)))
        w = r.uniform(4, 9)
        A.tube([(x - w, y + 0.5), (x + w * 0.4, y - 0.4), (x + w, y - r.uniform(1.5, 4))], [1.4, 1.5, 0.6], CORN)
    # ---- hair with its root ----
    for hx, lean, big in ((206, 0.30, 1.0), (-246, -0.24, 0.85)):
        root = (hx - lean * 240, 262)
        top = (hx, float(surf(np.array(float(hx)))) + 2)
        line = curve([root, (hx - lean * 130, 140), top], 30)
        k = np.linspace(0, 1, len(line))
        A.tube(line, (13 - 4.5 * k) * big, EPID, amb=0.2)
        A.tube(line, (10 - 4 * k) * big, EPI, tex=lambda s, q, side: (0, np.where((s % 7) < 1, -.2, 0)))
        A.ball(root[0], root[1] + 3, 16 * big, 18 * big, EPID)
        A.ball(root[0], root[1] + 2, 11 * big, 13 * big, EPI)
        A.ball(root[0], root[1] + 10, 5 * big, 6 * big, CAP)
        shaft = curve([root, (hx - lean * 130, 140), top, (hx + lean * 46, -46), (hx + lean * 150, -84)], 44)
        A.tube(shaft, np.linspace(5.2, 2.2, len(shaft)) * big, HAIR, tex=lambda s, q, side: (0, np.where((s % 5) < 1.2, 0.1, 0)))
    # ---- nerve ----
    for p in [NERVE] + NERVE_B:
        n = len(p)
        rad = np.linspace(4.6, 1.3, n) if p is NERVE else np.linspace(2.4, 1.0, n) if p is not NERVE_B[2] else np.linspace(3.2, 3.2, n)
        A.tube(p, rad + 1.3, ramp((150, 70, 60), 5), amb=0.1, dif=0.3)
        A.tube(p, rad, NERV, tex=lambda s, q, side: (0, np.where((s % 15) < 1.8, -0.3, 0)))
    # ---- vessels ----
    for p in CAPS:
        A.tube(p, 6.6, WALL, amb=0.16)
        A.tube(p, 4.3, CAP, tex=lambda s, q, side: (0, 0.16 * (((s + 2 * side) % 6.5) < 3.4)))
    vlen = length(VES)

    def wall(s, q, side):
        cell = (s % 34) / 34
        nuc = (np.abs(cell - 0.5) < 0.16) & (np.abs(q - 0.90) < 0.045)
        return np.where(nuc, 1, 0), np.where(np.abs(cell) < 0.03, -0.18, 0) + np.where(q > 0.965, -0.12, 0) + 0.05 * np.sin(s * 0.9)
    A.tube(VES, VR + 1.6, ramp((120, 26, 66), 4), amb=0.1, dif=0.2)
    A.tube(VES, VR, [WALL, NUC], tex=wall, amb=0.34, dif=0.55)
    A.tube(VES, LR + 1.4, ramp((255, 176, 160), 4), amb=0.5, dif=0.3)
    A.tube(VES, LR, LUM, tex=lambda s, q, side: (0, 0.10 * (1 - q) - 0.12 * (side < -0.6)), amb=0.32, dif=0.36)
    return A


def rbc(ang, tilt, r=8.4, pal=None):
    """red blood cell: a soft disc with a dimple, seen at any tilt"""
    pal = pal if pal is not None else ramp((214, 40, 48), 9, sh=(82, 4, 38), hi=(255, 196, 166))
    A = Art(-12, -12, 12, 12)

    def tex(u, v, q):
        return 0, np.where(q < 0.52, -0.20 + 0.16 * (u * 0.4 + v * 0.8) * 2, 0.07)
    A.ball(0, 0, r, max(2.9, r * tilt), pal, rot=ang, tex=tex if tilt > 0.45 else None, amb=0.34, dif=0.62)
    A.outline((84, 6, 36))
    return A.image()


def mast(r=15, seed=0, burst=0.0):
    """a guard cell packed with purple packets"""
    A = Art(-24, -24, 24, 24)
    g = np.random.default_rng(seed)
    for i in range(14):                                   # soft bumpy edge
        a = i / 14 * 6.283
        A.ball(math.cos(a) * r * 0.86, math.sin(a) * r * 0.80, 3.4, 3.4, MAST)
    A.ball(0, 0, r, r * 0.93, MAST, amb=0.26)
    pts = []
    while len(pts) < 26:
        p = g.uniform(-1, 1, 2)
        if 0.36 < np.hypot(*p) < 0.86 and all(np.hypot(*(p - q)) > 0.22 for q in pts):
            pts.append(p)
    for i, p in enumerate(pts):
        if i >= len(pts) * (1 - burst):
            A.ball(p[0] * r, p[1] * r, 1.7, 1.6, ramp((70, 34, 104), 4))
        else:
            A.ball(p[0] * r, p[1] * r, 2.3, 2.2, GRAN)
    A.ball(0, 0, r * 0.36, r * 0.34, ramp((84, 40, 130), 6, hi=(200, 160, 240)))
    A.outline((44, 12, 60))
    return A.image()


def load():
    f = os.path.join(HERE, 'cache_skin.png')
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(os.path.join(HERE, 'tissue.py')):
        im = paint().image()
        try:                                              # several workers may paint the same picture at once
            im.save(f + f'.{os.getpid()}.png')
            os.replace(f + f'.{os.getpid()}.png', f)
        except OSError:
            return im.convert('RGBA')
    return Image.open(f).convert('RGBA')


if __name__ == '__main__':
    im = load()
    sh = Image.new('RGB', (im.width * 2, im.height * 2), (16, 22, 40))
    b = up(im, 2)
    sh.paste(b, (0, 0), b)
    for i in range(8):
        s = up(rbc(i * 0.5, (0.95, 0.4, 0.75, 0.6)[i % 4]), 2)
        sh.paste(s, (300 + i * 50, 440), s)
    for i, (x, y, r) in enumerate(MASTS):
        s = up(mast(r, i, 0.5 * (i % 2)), 2)
        sh.paste(s, (int((x - X0 - 24) * 2), int((y - Y0 - 24) * 2)), s)
    sh.save('skin.png')
