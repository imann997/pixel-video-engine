"""An old sailor's face, built from nothing but height: every pixel knows how far it stands out and which way it faces. Light does the rest.

u = to the right of the middle of the face, v = down from the line of the eyes, both in art pixels. An expression is a handful of numbers, see REST."""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'engine'), os.path.join(HERE, '..', 'train')]
import px

W, H = 960, 540                                                              # two screen pixels per art pixel
CX, EY = 500, 226                                                            # middle of the face, line of the eyes
P = 84                                                                       # from the middle to each pupil
EW = 47                                                                      # half the width of an eye
IR = 21.5                                                                    # the iris
R = np.random.default_rng
V, U = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = U + 0.5 - CX, V + 0.5 - EY
S = np.abs(U)
SIDE = np.sign(U)
# raise = brows up, frown = brows together, lid = how open (1 = normal), smile, jaw = mouth open, squeeze = cheeks push the eyes up, look = where the eyes point (-1..1), pupil
REST = dict(brow=0.0, frown=0.0, lid=1.0, smile=0.0, jaw=0.0, squeeze=0.0, lookx=0.0, looky=0.0, pupil=0.40, wet=0.0)


def g2(x, y, sx, sy, p=1.0):
    return np.exp(-((x / sx) ** 2 + (y / sy) ** 2) ** p)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, r):
    r = max(1, int(r))
    for _ in range(3):
        for ax in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, 'edge'), axis=ax, dtype=np.float64)
            n = c.shape[ax]
            a = ((np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)).astype(np.float32)
    return a


@lru_cache(None)
def near(pts, mirror=True):
    """distance of every pixel to a smooth line, and how far along the line (0..1). mirror: the same line on both halves of the face"""
    Q = px.curve([np.array(p, float) for p in pts], 26)
    X = S if mirror else U
    best, along = np.full(U.shape, 1e9, np.float32), np.zeros(U.shape, np.float32)
    n = len(Q)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = Q[i], Q[i + 1]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (V - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
        d = np.hypot(X - x0 - t * dx, V - y0 - t * dy)
        m = d < best
        best[m], along[m] = d[m], ((i + t) / (n - 1))[m]
    return best, along


def groove(pts, wide, deep, lip=0.35, mirror=True):
    """a wrinkle: a narrow valley with a soft bank on both sides, fading out at its ends"""
    d, t = near(tuple(pts), mirror)
    fade = np.clip(np.sin(math.pi * np.clip(t * 0.94 + 0.03, 0, 1)), 0, 1) ** 0.6
    return deep * fade * (-np.exp(-(d / wide) ** 2) + lip * np.exp(-((d - 2.2 * wide) / (1.5 * wide)) ** 2))


@lru_cache(None)
def grain():
    return px.vnoise(W, H, 3.2, 5, 2) - 0.5, px.vnoise(W, H, 26, 6, 3) - 0.5, px.vnoise(W, H, 9, 7, 2) - 0.5


def lids(e, side, x):
    """upper and lower edge of the opening of one eye. e = -1 inner corner .. 1 outer corner"""
    q = np.clip(1 - np.abs((e + 0.10) / 1.10) ** 2.3, 0, 1)
    base = 5.0 - 5.5 * (e + 1) / 2
    up = base - (17.0 * x['lid'] - 3.0 * x['squeeze']) * q ** 0.80
    lo = base + (11.0 - 7.0 * x['squeeze']) * np.clip(1 - np.abs((e - 0.06) / 1.08) ** 2.2, 0, 1) ** 0.85
    return np.minimum(up, lo), lo


def height(x):
    """the whole relief for an expression"""
    b, f, sm, sq, jw = x['brow'], x['frown'], x['smile'], x['squeeze'], x['jaw']
    fine, wide, mid = grain()
    E = (S - P) / EW
    h = 236 * np.sqrt(np.clip(1 - (U / 219) ** 2 - ((V - 10) / 400) ** 2, 0.0, 1))
    h += 16 * g2(U, V + 120, 150, 60)                                        # forehead
    vb = V + 45 + 13 * b * (1 - 0.25 * np.abs(E)) - 5 * f * np.exp(-(S / 45) ** 2)       # brows move up and down
    arch = 8 * np.clip(1 - ((S - 92) / 84) ** 2, -1, 1)
    h += 21 * np.exp(-((vb + arch - 8) / 19) ** 2) * step(S, 8, 40) * (1 - step(S, 150, 196))
    h += 12 * g2(U, V + 46, 24, 20)                                          # between the brows
    h -= 40 * g2(S - P + 6, V - 1, 66, 36, 1.3)                              # sockets
    h -= 20 * g2(S - 32, V + 6, 15, 26)                                      # beside the bridge of the nose
    h += 27 * g2(S - P, V - 1, 50, 27, 1.25)                                 # the ball under the lids
    # nose: a bridge that widens, a round tip, two round wings that grow out of each other
    t = np.clip((V + 30) / 130, 0, 1)
    base = h
    bridge = (20 + 38 * t ** 1.25) * np.exp(-(np.abs(U) / (18 + 13 * t)) ** 2.0) * step(V, -64, -4) * (1 - step(V, 98, 126)) + 4.5 * g2(U, V - 28, 15, 19)
    def cap_(x0, y0, rx, ry, z, deep):
        q = 1 - ((U - x0) / rx) ** 2 - ((V - y0) / ry) ** 2
        return np.where(q > 0, z + deep * np.sqrt(np.clip(q, 0, 1)), 0)
    tip = cap_(0, 104, 27, 23, 34, 31)
    wy, wx = 112 - 4 * sm, 28 + 4 * sm
    wing = np.maximum(cap_(-wx, wy, 18, 15.5, 22, 17), cap_(wx, wy, 18, 15.5, 22, 17))
    kk = 9.0
    nose = kk * np.log(np.exp(bridge / kk) + np.exp(blur(tip, 2) / kk) + np.exp(blur(wing, 2) / kk) - 2)
    h = base + nose
    h -= 6 * g2(S - 49 - 4 * sm, V - 104, 6, 17)
    # cheeks: they rise and grow round in a smile
    h += (17 + 9 * sm + 5 * sq) * g2(S - 116, V - 68 + 11 * sm, 50, 33 - 3 * sm) + 9 * sm * g2(S - 98, V - 82, 30, 22, 1.4)
    h -= 14 * g2(S - 128, V - 150, 44, 48) * (1 - 0.5 * sm)
    h += 14 * g2(U, V - 176, 80, 40)                                         # the mouth stands forward
    vm = V + 0.0052 * sm * U ** 2                                            # in a smile the corners go up
    h += (13 + 2 * sm) * g2(U, vm - 187 - 17 * jw, 42 + 21 * sm, 8.5, 1.4)     # lower lip
    h -= 12 * g2(U, vm - 171 - 5 * jw, 46 + 16 * sm, 3.5 + 6 * jw, 1.5)
    h -= 12 * g2(S - 196, V + 30, 34, 60)                                    # temples
    # folds: nose to mouth, bags under the eyes, hood over the outer corner
    h += groove(((36, 100), (52, 118), (68, 146), (74, 182)), 4.6, 9 + 11 * sm)
    h += groove(((44, 24), (62, 37), (88, 42), (114, 36), (130, 22)), 3.0, 4.2 + 2.2 * sq)
    h += 7.5 * g2(S - 86, V - 27, 36, 10)
    h += groove(((60, 50), (86, 56), (112, 52), (132, 42)), 3.4, 2.6 + 1.4 * sm)
    h += groove(((40, 14), (52, 30), (66, 44)), 2.4, 2.2)
    # crow's feet, forehead, frown
    for k, (a, bb) in enumerate((((134, -14), (170, -34)), ((137, -3), (178, -9)), ((137, 8), (176, 18)), ((132, 18), (166, 40)), ((126, 27), (150, 56)))):
        m = ((a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2 + (2.5, 1.5, -1, -2, -3)[k])
        h += groove((a, m, bb), 2.1, 2.2 + 4.4 * sm + 2.0 * sq)
    for k, y in enumerate((-78, -92, -106, -121)):
        yy = y - 7 * b
        d, _ = near(((-152 + 9 * k, y + 5), (-90, y - 3 - k), (-30, y + 3), (30, y + 2.5), (92, y - 4), (150 - 8 * k, y + 6)), False)
        d2 = np.abs(d - 0)
        h += (1.5 + 5.6 * max(0, b)) * (-np.exp(-(d2 / 2.3) ** 2) + 0.4 * np.exp(-((d2 - 5) / 3.4) ** 2)) * (1 - step(S, 120, 168))
    h += groove(((9, -66), (10, -50), (13, -34)), 2.4, max(0.6, 2.4 + 8 * f - 1.8 * b - 1.6 * sm))
    h += groove(((0, -30), (13, -26), (26, -20)), 2.0, 2.0 + 3 * f)
    h += 0.45 * mid + 1.6 * wide
    # the eyes themselves: lids with a thick edge over a ball
    e = np.clip(E, -1.25, 1.25)
    up, lo = lids(e, SIDE, x)
    inside = np.abs(E) < 1
    crease = up - 9.5 - 3.0 * x['lid'] - 2 * b + 4.5 * step(E, 0.1, 1.1)
    span = np.clip((1.18 - np.abs(E)) / 0.25, 0, 1)
    h -= 7.5 * np.exp(-((V - crease) / 2.7) ** 2) * span
    h += 4.5 * np.exp(-((V - crease + 6.5) / 5.0) ** 2) * span * (1 + 0.8 * step(E, 0.0, 0.9))
    h += 4.2 * np.exp(-((V - up + 3.6) / 3.4) ** 2) * span + 3.0 * np.exp(-((V - lo - 3.4) / 3.2) ** 2) * span
    return h, up, lo, inside, E


SKIN = np.array([222, 156, 122], np.float32)


@lru_cache(None)
def complexion():
    """the colour of the skin itself: weather, blood, age"""
    fine, wide, mid = grain()
    c = np.ones(U.shape + (3,), np.float32) * SKIN
    red = 0.55 * g2(U, V - 112, 34, 24) + 0.42 * g2(S - 110, V - 72, 56, 34) + 0.30 * g2(S - P, V - 24, 52, 16) + 0.22 * wide + 0.10
    c *= 1 + np.clip(red, 0, 1)[..., None] * (np.array([0.02, -0.26, -0.22]))
    dark = 0.30 * g2(S - P + 8, V - 2, 60, 28) + 0.16 * np.clip(-wide * 2, 0, 1)
    c *= 1 - dark[..., None] * np.array([0.30, 0.42, 0.34])
    c *= 1 + 0.10 * mid[..., None]
    g = R(8)
    for i in range(150):                                                     # sun spots, moles
        x, y, r = g.uniform(-190, 190), g.uniform(-128, 150), g.uniform(0.7, 2.6) ** 1.1
        if abs(abs(x) - P) < 56 and -24 < y < 24:
            continue
        i0, j0 = int(x + CX), int(y + EY)
        w = slice(max(0, j0 - 6), j0 + 7), slice(max(0, i0 - 6), i0 + 7)
        m = ((U[w] - x) / r) ** 2 + ((V[w] - y) / (r * 0.8)) ** 2 < 1
        c[w][m] *= np.array([0.84, 0.74, 0.70])
    return c


def faces(h, k=1.0):
    gy, gx = np.gradient(h * k)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def cast(h, l, reach=150, steps=26):
    """does something stand between this pixel and the light? 1 = free. Looked up on a half-size relief"""
    a = h[::2, ::2]
    ln = math.hypot(l[0], l[1]) + 1e-6
    ux, uy, rise = l[0] / ln, l[1] / ln, l[2] / ln
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    out = np.zeros(a.shape, np.float32)
    for i in range(1, steps + 1):
        d = reach * (i / steps) ** 1.5 / 2
        j, k = np.clip((yy + uy * d).astype(int), 0, a.shape[0] - 1), np.clip((xx + ux * d).astype(int), 0, a.shape[1] - 1)
        over = a[j, k] - (a + 2 * d * rise + 1.5)
        out = np.maximum(out, np.clip(over / (2.5 + 0.10 * d), 0, 1))
    out = 1 - blur(out, 1)
    return np.asarray(Image.fromarray(out, 'F').resize((W, H), Image.BILINEAR))


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


def shine(base, n, h, lights, ao, steps=11, gloss=0.22, soft=0.18, skin=True):
    """lights: (direction, colour 0..2, casts a shadow?). Tones come in steps: clear shapes instead of a smooth blur"""
    out = np.zeros(base.shape, np.float32)
    out += base * (np.array([0.085, 0.080, 0.115]) + 0.16 * np.clip(n[..., 1:2], 0, 1) * np.array([1.0, 0.72, 0.62]) * lights[0][1])
    for l, col, sh in lights:
        l = unit(l)
        d = np.clip((n @ l + soft) / (1 + soft), 0, 1)
        if sh is not None:
            d = d * (0.10 + 0.90 * sh)
        q = np.floor(d * steps + 0.5) / steps
        col = np.array(col, float)
        if skin:                                                             # light seeps through skin and comes out red where it grazes
            warm = np.exp(-((d - 0.20) / 0.16) ** 2)[..., None]
            out += base * col * (q[..., None] * (1 - 0.10 * warm) + warm * 0.10 * np.array([1.5, 0.30, 0.22]))
        else:
            out += base * col * q[..., None]
        hv = unit(l + np.array([0, 0, 1.0]))
        s = np.clip(n @ hv, 0, 1) ** 26
        if sh is not None:
            s = s * sh
        out += (np.floor(s * 5) / 5)[..., None] * col * 255 * gloss
    return out * ao[..., None]


# ================================================ the eyes ================================================
@lru_cache(None)
def fibres():
    return px.vnoise(1440, 100, 7, 4, 3, sy=9), px.vnoise(1440, 100, 30, 6, 2, sy=2), px.vnoise(1440, 100, 90, 9, 2, sy=1)


BLUE = np.array([(14, 24, 50), (30, 62, 100), (58, 112, 150), (104, 164, 190), (166, 212, 222), (226, 246, 240)], np.float32)


def tone(v, cols, steps):
    v = np.clip((np.floor(np.clip(v, 0, 0.9999) * steps) + 0.5) / steps, 0, 1) * (len(cols) - 1)
    i = np.minimum(v.astype(int), len(cols) - 2)
    return cols[i] + (cols[i + 1] - cols[i]) * (v - i)[..., None]


def eyes(out, x, up, lo, inside, E, lights, sh, mirror=None):
    """balls, irises, pupils, wet edges; mirror(dx, dy, side) -> colour and strength of what is reflected in the cornea"""
    M = inside & (V > up) & (V < lo)
    bx, by = (S - P) * SIDE, V + 2.0                                          # from the middle of each ball, right is right
    nx, ny = np.clip(bx / 62, -0.95, 0.95), np.clip(by / 50, -0.95, 0.95)
    n = np.stack([nx, ny, np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.05, 1))], -1)
    lid_shade = np.clip((V - up) / 11, 0, 1) ** 0.8
    white = np.array([226, 214, 210], np.float32) * np.ones(U.shape + (1,), np.float32)
    white *= 1 - np.clip(np.abs(E) - 0.35, 0, 1)[..., None] * np.array([0.10, 0.42, 0.40])
    vein = veins()
    white *= 1 - vein[..., None] * np.array([0.06, 0.32, 0.28])
    col = shine(white, n, None, [(l, c, sh_) for (l, c, sh_) in lights], (0.34 + 0.66 * lid_shade) * (1 - 0.30 * np.clip(np.abs(E), 0, 1) ** 3), 9, 0.0, 0.35, False)
    ix, iy = x['lookx'] * 17, x['looky'] * 9 + 0.5
    dx, dy = bx - ix, by - iy
    r, a = np.hypot(dx, dy) / IR, np.arctan2(dy, dx)
    ri, ai = np.clip((r * 90).astype(int), 0, 99), ((a + math.pi) / 6.2832 * 1439).astype(int)
    f1, f2, f3 = (q[ri, (ai + 500 * (SIDE > 0)).astype(int) % 1440] for q in fibres())
    lum = sum(np.array(c, float).mean() * max(0.15, unit(l)[2]) for l, c, _ in lights)
    lit_a = math.atan2(lights[0][0][1], lights[0][0][0]) + math.pi              # light gathers opposite to where it comes in
    v = 0.30 + 0.46 * (f1 - 0.28) + 0.16 * f2 + 0.30 * np.clip(np.cos(a - lit_a), 0, 1) ** 1.5 * np.clip((r - 0.30) * 2, 0, 1) - 0.62 * np.clip((r - 0.80) / 0.2, 0, 1) ** 1.3
    v = v * (0.55 + 0.45 * lum) - 0.24 * (1 - lid_shade)
    iris = tone(v, BLUE, 13)
    amber = np.exp(-((r - x['pupil'] - 0.10) / 0.13) ** 2) * (0.35 + 0.8 * f3)
    iris = iris * (1 - 0.65 * np.clip(amber, 0, 1)[..., None]) + np.array([206, 150, 78.0]) * (0.30 + 0.9 * np.clip(v, 0, 1))[..., None] * 0.65 * np.clip(amber, 0, 1)[..., None]
    tint = sum(np.array(c, float) * max(0.2, unit(l)[2]) for l, c, _ in lights)
    tint = tint / max(1e-3, tint.max())
    iris = iris * (0.45 + 0.55 * tint)
    col = np.where((r < 1)[..., None], iris, col)
    ringed = np.clip(1 - np.abs(r - 1.0) / 0.10, 0, 1)
    col = col * (1 - 0.62 * ringed[..., None])
    pr = x['pupil'] * (1 + 0.02 * np.sin(a * 7))
    col = np.where((r < pr)[..., None], np.array([8, 6, 16.0]), col)
    col = np.where(((r < pr + 0.05) & (r >= pr))[..., None], col * 0.45, col)
    # the corner by the nose, the wet edge
    c_ = ((S - P + EW - 6) / 7.5) ** 2 + ((V - 5.5) / 4.6) ** 2
    pink = shine(np.array([214, 122, 116.0]) * np.ones(U.shape + (1,)), n, None, lights, np.ones(U.shape), 7, 0.10, 0.4, False)
    col = np.where((c_ < 1)[..., None], pink * (1.15 - 0.45 * c_)[..., None], col)
    wet = (V > lo - 2.2)
    col = np.where(wet[..., None], col * 0.35 + pink * 0.85 + 18 * tint, col)
    if mirror is not None:
        c, k = mirror(dx, dy)
        k = k * (r < 1.45) * np.clip((V - up - 1) / 3, 0, 1) * np.clip((lo - V - 1) / 2, 0, 1)
        col = col * (1 - k[..., None]) + c * k[..., None]
    if x['wet'] > 0:                                                         # tears stand on the lower lid
        t = np.clip(1 - (lo - V) / (1.5 + 4.5 * x['wet']), 0, 1) * (np.abs(E) < 0.93)
        k = (t > 0.05) * 0.50 * x['wet'] + (np.abs(lo - V - 1.2 - 4.2 * x['wet']) < 0.8) * 0.85 * x['wet']
        col = col * (1 - k[..., None]) + (np.array([190, 226, 250.0]) * (0.35 + 0.8 * lum)) * k[..., None]
    out[M] = np.clip(col, 0, 255)[M]
    edge = inside & (np.abs(V - up) < 1.5)
    out[edge] = out[edge] * 0.30 + np.array([30, 12, 20]) * 0.5
    return out


@lru_cache(None)
def veins():
    g, A = R(21), px.Art(-CX, -EY, W - CX, H - EY)
    for side in (-1, 1):
        for i in range(12):
            sg = -1 if i % 2 else 1
            x, y = side * P + sg * g.uniform(36, 50), g.uniform(-14, 14)
            Q = [(x, y)]
            for j in range(int(g.integers(3, 6))):
                x -= sg * g.uniform(2.5, 5)
                y += g.normal(0, 1.7)
                Q.append((x, y))
            A.line(px.curve(Q, 18), (255, 255, 255), g.uniform(0.35, 0.6))
    return (A.a > 60).astype(np.float32)


# ================================================ hair: every strand is a stroke that remembers its direction ================================================
class Hair:
    """strands on one canvas: how bright each one is by itself, the way it runs, how round it is"""

    def __init__(self):
        self.a, self.k, self.t, self.q = np.zeros((H, W), bool), np.zeros((H, W), np.float32), np.zeros((H, W, 2), np.float32), np.zeros((H, W), np.float32)

    def strand(self, Q, r0, r1, bright):
        Q = np.asarray(Q, np.float32)
        n = len(Q)
        for i in range(n - 1):
            x0, y0 = Q[i]
            x1, y1 = Q[i + 1]
            r = max(r0 + (r1 - r0) * i / (n - 1), 0.5)
            a, b, c, d = int(min(x0, x1) - r + CX), int(max(x0, x1) + r + CX) + 2, int(min(y0, y1) - r + EY), int(max(y0, y1) + r + EY) + 2
            a, c, b, d = max(a, 0), max(c, 0), min(b, W), min(d, H)
            if a >= b or c >= d:
                continue
            X, Y = U[c:d, a:b], V[c:d, a:b]
            dx, dy = x1 - x0, y1 - y0
            L = math.hypot(dx, dy) + 1e-6
            t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (L * L), 0, 1)
            e = ((X - x0 - t * dx) * dy - (Y - y0 - t * dy) * dx) / L
            m = np.hypot(X - x0 - t * dx, Y - y0 - t * dy) < r
            self.a[c:d, a:b][m], self.k[c:d, a:b][m], self.q[c:d, a:b][m] = True, bright * (0.80 + 0.20 * (i / n)), (e / r)[m]
            self.t[c:d, a:b][m] = (dx / L, dy / L)


def moved(hair, dx, dy):
    """the same strands, pushed about: dx, dy = how far every pixel has come"""
    j, i = np.mgrid[0:H, 0:W]
    jj, ii = np.clip((j - dy + 0.5).astype(int), 0, H - 1), np.clip((i - dx + 0.5).astype(int), 0, W - 1)
    B = Hair.__new__(Hair)
    B.a, B.k, B.t, B.q = hair.a[jj, ii], hair.k[jj, ii], hair.t[jj, ii], hair.q[jj, ii]
    return B


def comb(hair, h, lights, col, ao=None):
    """light on strands: brightest where a strand runs across the light"""
    out = np.zeros((H, W, 3), np.float32)
    tx, ty = hair.t[..., 0], hair.t[..., 1]
    nz = np.sqrt(np.clip(1 - hair.q ** 2, 0, 1))
    n = np.stack([ty * hair.q, -tx * hair.q, nz], -1)
    for l, c, sh in lights:
        l = unit(l)
        along = tx * l[0] + ty * l[1]
        d = np.sqrt(np.clip(1 - along ** 2, 0, 1)) * np.clip((h @ l + 0.55) / 1.55, 0, 1) * np.clip(0.55 + 0.45 * (n @ l), 0, 1)
        if sh is not None:
            d = d * (0.25 + 0.75 * sh)
        s = np.clip(np.sqrt(np.clip(1 - (tx * l[0] + ty * l[1]) ** 2, 0, 1)) * np.clip(n[..., 2] * 0.5 + 0.5 * (h @ l), 0, 1), 0, 1) ** 9
        v = np.floor((d * (0.30 + 1.05 * hair.k) + 0.42 * s * hair.k) * 12 + 0.5) / 12
        out += col * np.array(c, float) * v[..., None]
    return out if ao is None else out * ao[..., None]


@lru_cache(None)
def beard_body():
    """the beard as one big soft shape"""
    top = 140 + 30 * np.exp(-((S - 88) / 34) ** 2) - np.clip(S - 118, 0, 200) * 1.25
    h = 262 * np.sqrt(np.clip(1 - (U / 290) ** 2 - (np.clip(V - 120, 0, 999) / 460) ** 2, 0.02, 1)) - 0.0012 * np.clip(S - 150, 0, 200) ** 2.2
    n = px.vnoise(W, H, 24, 31, 2, sy=3.2) - 0.5                              # locks
    return (h + 11 * n).astype(np.float32), top


@lru_cache(None)
def beard():
    """full beard, from the lowest layer to the top one"""
    B, g = Hair(), R(3)
    for layer in range(4):
        for i in range((2600, 2600, 2100, 900)[layer]):
            x = g.uniform(-216, 216)
            ax = abs(x)
            top = 194 - 6 * (ax / 50) ** 2 if ax < 50 else 150 + 30 * math.exp(-((ax - 88) / 34) ** 2) - max(0, ax - 118) * 1.25
            y = g.uniform(top + (0, 4, 12, 26)[layer], 336)
            soft = y < top + 22
            L, Q = g.uniform(24, 66) * (0.45 if soft else 1), [(x, y)]
            curl, w, lock = g.normal(0, 0.30), g.uniform(0.7, 1.5), 0.30 * math.sin(x * 0.055 + 1.3 * math.sin(y * 0.03)) + 0.16 * math.sin(x * 0.13 + 2)
            for j in range(8):
                out_ = math.tanh(x / 60) * (0.16 + 0.0016 * abs(x)) + (0.35 * math.tanh(x / 40) if y < 150 and ax > 120 else 0)
                a = math.pi / 2 - out_ + lock * 0.6 + curl * math.sin(j * w + i)
                x, y = x + math.cos(a) * L / 8, y + math.sin(a) * L / 8
                Q.append((x, y))
            k = (0.10 + 0.30 * g.random(), 0.30 + 0.40 * g.random(), 0.50 + 0.45 * g.random(), 0.80 + 0.35 * g.random())[layer]
            B.strand(Q, g.uniform(0.7, 1.4) * (0.7 if soft else 1), 0.4, k * (0.86 + 0.5 * lock))
    return B


@lru_cache(None)
def side_hair():
    """what comes out from under the cap, and the sideburns: it hides where the face ends"""
    B, g = Hair(), R(14)
    for layer in range(3):
        for i in range((620, 560, 300)[layer]):
            s = g.choice((-1, 1))
            y = -100 + 170 * g.random() ** 1.25
            x = s * (g.uniform(189 + 0.05 * (y + 100), 213) + 5 * math.sin(y * 0.06))
            L, Q = g.uniform(12, 30), [(x, y)]
            c = g.normal(0.35, 0.35)
            for j in range(7):
                a = math.pi / 2 - s * c * (1 - j * 0.34)
                x, y = x + math.cos(a) * L / 7, y + math.sin(a) * L / 7
                Q.append((x, y))
            B.strand(Q, g.uniform(0.7, 1.3), 0.4, (0.08 + 0.25 * g.random(), 0.25 + 0.4 * g.random(), 0.55 + 0.4 * g.random())[layer])
    return B


@lru_cache(None)
def moustache():
    B, g = Hair(), R(4)
    for layer in range(3):
        for i in range((620, 560, 380)[layer]):
            s = g.choice((-1, 1))
            t = g.random()
            x, y = s * (1 + 64 * t + g.normal(0, 3)), 140 + 10 * t + g.uniform(-5, 13) * (1 - 0.3 * t)
            L, Q = g.uniform(22, 34) + 16 * t, [(x, y)]
            for j in range(7):
                a = 1.42 - 0.80 * t - 0.050 * j + g.normal(0, 0.06)
                x, y = x + s * math.cos(a) * L / 7, y + math.sin(a) * L / 7
                Q.append((x, y))
            B.strand(Q, g.uniform(0.9, 1.6), 0.4, (0.12 + 0.3 * g.random(), 0.35 + 0.4 * g.random(), 0.60 + 0.4 * g.random())[layer])
    return B


@lru_cache(None)
def brows(b10, f10):
    """bushy brows; b10, f10 = raise and frown in tenths"""
    B, g = Hair(), R(5)
    b, f = b10 / 10, f10 / 10
    for layer in range(3):
        for i in range((230, 210, 150)[layer]):
            s, t = g.choice((-1, 1)), g.random()
            sx = 20 + 122 * t - 5 * f
            y = -45 - 13 * b * (1 - 0.25 * abs((sx - P) / EW)) + 5 * f * math.exp(-(sx / 45) ** 2) - 8 * max(-1, 1 - ((sx - 92) / 84) ** 2) + 9
            y += g.uniform(-1, 1) * (10.5 * math.sin(math.pi * min(1, 0.16 + 0.84 * t)) ** 0.6)
            a = -1.15 + 1.45 * min(1, t * 1.25) + g.normal(0, 0.22)
            L, x, Q = g.uniform(13, 27), s * sx, [(s * sx, y)]
            for j in range(6):
                a += 0.10
                x, y = x + s * math.cos(a) * L / 6, y + math.sin(a) * L / 6
                Q.append((x, y))
            B.strand(Q, g.uniform(0.8, 1.35), 0.35, (0.05 + 0.25 * g.random(), 0.25 + 0.4 * g.random(), 0.55 + 0.45 * g.random())[layer])
    return B


GREY = np.array([214, 208, 204], np.float32)


def lashes(x):
    B, g = Hair(), R(6)
    for s in (-1, 1):
        for i in range(26):
            e = -0.62 + 1.56 * (i + 0.5 + g.uniform(-0.3, 0.3)) / 26
            up, lo = lids(np.array(e), s, x)
            X = s * (P + EW * e)
            q, L = s * (e * 0.55 + 0.15 + g.normal(0, 0.10)), g.uniform(5, 10) * (0.8 + 0.35 * e)
            lift = 0.9 * min(1.0, x['lid']) - 0.35
            B.strand([(X, up), (X + (q + 0.25 * s) * L * 0.55, up + 0.6 - lift * L * 0.10), (X + (q + 0.45 * s) * L, up - lift * L * 0.60)], 0.7, 0.4, 0.05)
    return B


# ================================================ cap, coat ================================================
@lru_cache(None)
def cap():
    """a knitted cap with a turned up rim: height, colour, mask"""
    rim = -116 + 0.00062 * U ** 2                                            # its lower edge
    M = (V < rim) & (S < 226 + 5 * np.sin(math.pi * np.clip((rim - V) / 62, 0, 1)) - 0.10 * np.clip(rim - 62 - V, 0, 300))
    band = V > rim - 62
    h = 268 * np.sqrt(np.clip(1 - (U / 246) ** 2 - (np.clip(-V - 60, 0, 999) / 900) ** 2, 0.02, 1)) + 26 * np.clip((rim - V) / 9, 0, 1) ** 0.5 * band + 10 * (~band)
    a = np.arcsin(np.clip(U / 242, -1, 1))
    rib = np.abs(np.sin(a * 30))
    row = (V - rim) / 7.2
    knit = np.abs(np.sin(a * 60 + (np.floor(row) % 2) * 0)) * 0.5 + 0.5 * np.abs(np.sin(math.pi * (row + 0.35 * np.abs(((a * 30 / math.pi) % 1) - 0.5) * 2)))
    h = h + np.where(band, 8.5 * rib ** 0.7 + 3.2 * knit, 6.0 * np.abs(np.sin(a * 24)) ** 0.7 + 2.6 * knit)
    fine, wide, mid = grain()
    c = np.where(band[..., None], np.array([158, 40, 38.0]), np.array([138, 32, 36.0])) * (0.86 + 0.28 * knit + 0.5 * fine)[..., None]
    return h.astype(np.float32), c.astype(np.float32), M


@lru_cache(None)
def coat():
    fine, wide, mid = grain()
    collar = 196 - 0.62 * (S - 176)                                          # the turned up collar, then the shoulder falls away
    top = np.where(S < 262, 118 + 0.0052 * np.clip(S - 196, -60, 66) ** 2, 142 + 0.40 * (S - 262))
    M = (V > top) & (S > 150)
    h = 70 * np.sqrt(np.clip(1 - ((S - 226) / 60) ** 2, 0, 1)) * (S < 286) + 60 * np.sqrt(np.clip(1 - ((S - 400) / 230) ** 2, 0, 1)) - 0.15 * V
    h += 9 * np.exp(-((V - top - 5) / 5) ** 2) - 8 * np.exp(-((S - 286) / 4) ** 2) + 7 * wide + 1.2 * mid
    c = np.array([58, 56, 74.0]) * (0.88 + 0.25 * mid + 0.7 * fine)[..., None]
    return h.astype(np.float32), c.astype(np.float32), M


def outline(v):
    """half the width of the head at height v: temples, cheekbones, jaw"""
    return np.interp(v, [-230, -120, -60, 0, 50, 100, 160, 230, 320], [205, 205, 203, 206, 207, 200, 186, 160, 120])


def portrait(x, lights, back, mirror=None):
    """the finished face over a background. lights = (direction, colour), the first one leads"""
    x = dict(REST, **x)
    fine, wide, mid = grain()
    h, up, lo, inside, E = height(x)
    hc, cc, Mc = cap()
    ht, ct, Mt = coat()
    head = S < outline(V)
    full = np.where(Mc, hc, np.where(head, h, np.where(Mt, ht - 40, -60)))
    hb, btop = beard_body()
    full = np.where(beard().a, np.maximum(full, hb), full)                     # the beard is thick
    L = [(l, c, cast(full, unit(l))) for l, c in lights]
    ao = np.clip(1 + (h - blur(h, 7)) / 26 + (h - blur(h, 20)) / 95, 0.30, 1.12)
    n = faces(blur(h, 1) + 0.22 * fine)
    out = back.astype(np.float32).copy()
    c = shine(ct, faces(ht), None, L, np.ones(U.shape), 9, 0.0, 0.2, False)
    out[Mt] = c[Mt]
    skin = shine(complexion(), n, h, L, ao)
    # nostrils
    hole = g2(S - 15 - 2 * x['smile'], V - 124.5 + 0.22 * (S - 15) + 2 * x['smile'], 8.6, 4.4, 1.8)
    skin = skin * (1 - 0.80 * hole)[..., None]
    sm, jw = x['smile'], x['jaw']
    vm = V + 0.0052 * sm * U ** 2
    lip = g2(U, vm - 187 - 17 * jw, 44 + 21 * sm, 8.0, 2.5)
    skin = skin * (1 - lip[..., None] * np.array([0.12, 0.38, 0.32]))
    gap = np.clip(1.6 - 1.6 * ((U / (47 + 20 * sm)) ** 2 + ((vm - 172 - 7 * jw) / (3.0 + 12.0 * jw)) ** 2), 0, 1)
    skin = skin * (1 - 0.90 * gap)[..., None]
    teeth = np.clip(gap * 1.6 - 0.5, 0, 1) * (vm < 171 + 9 * jw) * step(jw, 0.10, 0.35) * (1 - 0.45 * np.exp(-((np.abs(U) % 11) / 1.0) ** 2)) * (1 - 0.35 * (S / 60) ** 2)
    glow = sum(np.array(c, float) * max(0.15, unit(l)[2]) for l, c, _ in L)
    skin = skin * (1 - teeth[..., None]) + np.array([196, 180, 150.0]) * glow * 0.42 * teeth[..., None]
    out[head] = skin[head]
    out = eyes(out, x, up, lo, inside, E, L, None, mirror)
    nb, nh = faces(hb), faces(blur(h, 6))
    aob = np.clip(0.80 + (hb - blur(hb, 16)) / 30, 0.45, 1.15)
    away = np.clip(S / 62, 0, 1.6)
    lift = -sm * 12.5 * away ** 1.5
    tash = moved(moustache(), np.sign(U) * sm * 7 * away, lift - 3.0 * jw - 2.0 * sm)
    low = moved(beard(), np.sign(U) * sm * 5 * np.clip(away, 0, 1) * np.exp(-((V - 190) / 60) ** 2), (17 * jw * step(V, 165, 200) - sm * 7 * np.clip(away, 0, 1.3) ** 1.5 * np.exp(-((V - 178) / 50) ** 2)))
    for hair, col, k in ((side_hair(), GREY * 0.92, None), (low, GREY, aob), (tash, GREY * 1.04, None), (brows(int(round(x['brow'] * 10)), int(round(x['frown'] * 10))), GREY * 0.98, None), (lashes(x), np.array([104, 74, 68.0]), None)):
        c = comb(hair, nb if hair is low else nh, L, col, k)
        m = hair.a
        out[m] = c[m]
    c = shine(cc, faces(hc), None, L, np.clip(1 + (hc - blur(hc, 3)) / 14, 0.35, 1.15), 9, 0.0, 0.25, False)
    out[Mc] = c[Mc]
    him = (head | Mc | Mt | side_hair().a | low.a)[..., None]
    top = out.max(-1, keepdims=True) / 255 + 1e-4
    soft = np.where(top > 0.62, 0.62 + 0.38 * (1 - np.exp(-(top - 0.62) / 0.50)), top)
    film = out * (soft / top)
    film = film + (film.mean(-1, keepdims=True) - film) * np.clip((top - 1.0) * 0.22, 0, 0.4)
    return np.clip(np.where(him, film, out), 0, 255)


