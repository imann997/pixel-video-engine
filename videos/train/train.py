"""NIGHT TRAIN   a steam train crosses a mirror sea while a whole day goes by. 14 s, 60 fps, 1920 x 1080, loops without a seam.

  python train.py still look.png 6.2        one moment (in seconds)
  python train.py sheet look.png            sixteen moments on one picture
  python train.py render train.mp4 [song.wav]
  python train.py webp train.webp [frames a second] [quality]      the moving picture for a web page, 1280 x 720

light.py = the light of the day, things.py = what is in the picture, this file = the sky, the water and how it all comes together."""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'engine')]
import stage as S
from light import W, H, HZ, LOOP, Solid, bayer, lit, moment, pnoise, ramp_at, smooth
import things as T
K = int(os.environ.get('SCALE', 3))                                          # screen pixels per art pixel: 3 = 1920 x 1080, 2 = 1280 x 720
S.OW, S.OH = W * K, H * K
BEATS = LOOP * 2
R = np.random.default_rng
TAU = 2 * math.pi
Y_, X_ = np.mgrid[0:HZ, 0:W].astype(np.float32) + 0.5
WY, WX = np.mgrid[0:H - HZ, 0:W].astype(np.float32) + 0.5


def up3(a, alpha=None):
    a = np.clip(a, 0, 255).astype(np.uint8)
    im = Image.fromarray(a if alpha is None else np.dstack([a, (alpha * 255).astype(np.uint8) if alpha.dtype != np.uint8 else alpha]), 'RGB' if alpha is None else 'RGBA')
    return im.resize((im.width * K, im.height * K), Image.NEAREST)


def paste(base, im, x, y):
    base.paste(im, (int(round(x * K)), int(round(y * K))), im if im.mode == 'RGBA' else None)


# ================================================ the sky ================================================
@lru_cache(None)
def heavens():
    g = R(4)
    milky = pnoise(W, HZ, 70, 21, 5)
    d = (Y_ - 30 - 0.30 * (X_ - 60)) / 46
    milky = np.clip(np.exp(-d * d) * (0.25 + 1.0 * milky) - 0.22, 0, 1)
    stars = []
    while len(stars) < 620:
        x, y = int(g.integers(0, W)), int(g.integers(0, HZ - 6))
        if g.random() < 0.30 + 1.6 * milky[y, x]:
            stars.append((x, y, g.random() ** 3.2, g.uniform(0, TAU), int(g.integers(2, 6)), int(g.integers(0, 3))))
    wisps = pnoise(1024, 256, 150, 33, 5, sy=0.16)
    return milky, stars, wisps


STAR = np.array([(190, 214, 255), (255, 240, 214), (255, 206, 226)], float)


def aurora(p):
    k = float(smooth((p - 0.225) / 0.085) * (1 - smooth((p - 0.545) / 0.10)))
    if k <= 0:
        return None
    out = np.zeros((HZ, W, 3), np.float32)
    x = np.arange(W)
    rays = curtains()
    for i, (y0, a1, a2, h, c0, c1, s) in enumerate(((128, 26, 10, 62, (60, 255, 170), (110, 90, 255), 1.0), (92, 20, 14, 50, (50, 230, 210), (190, 80, 255), 0.75), (156, 14, 7, 40, (120, 255, 130), (40, 160, 230), 0.55))):
        yc = y0 + a1 * np.sin(x / 104 + 1.9 * i + TAU * p) + a2 * np.sin(x / 41 - 2 * TAU * p + i)
        fold = 0.35 + 0.65 * rays[i, (x + int(1024 * p) * (1 if i % 2 else -1)) % 1024] * (0.6 + 0.4 * np.sin(x / 70 - TAU * p * 2 + 2.2 * i))
        dy = yc[None, :] - Y_
        hh = h * (0.7 + 0.6 * rays[i, (2 * x + 300) % 1024])[None, :]
        v = np.where(dy > 0, np.exp(-dy / hh), np.exp(dy / (6.5, 5.0, 8.0)[i])) * fold[None, :] * s * k
        v = np.clip((np.floor(np.clip(v, 0, 1) * 9 + bayer(HZ, W) * 0.9 + 0.5)) / 9, 0, 1)
        c = np.clip(dy / (1.7 * h), 0, 1)[..., None]
        out += v[..., None] * (np.array(c0, float) * (1 - c) + np.array(c1, float) * c) * 0.78
    return out


@lru_cache(None)
def curtains():
    a = np.stack([pnoise(1024, 8, 13, 50 + i, 3)[3] * 0.65 + pnoise(1024, 8, 70, 60 + i, 2)[3] * 0.5 for i in range(3)])
    return np.clip(a, 0, 1)


def covered(p):
    """0..1: how much a cloud hides the stars behind it"""
    out = np.zeros((HZ, W), np.float32)
    k = float(smooth((1 - gone_at(p)) / 0.22))
    if k > 0:
        for i, (which, y0, speed) in enumerate(BANKS):
            M = T.clouds(which)[1]
            M = M[:, (np.arange(W) + int(math.floor(drift(speed, p)))) % M.shape[1]][:HZ - y0]
            out[y0:y0 + M.shape[0]] = np.maximum(out[y0:y0 + M.shape[0]], M * k)
    return out


def gone_at(p):
    """at night the clouds melt away, in the morning they come back"""
    return float(smooth((p - 0.185) / 0.10) * (1 - smooth((p - 0.60) / 0.11)))


def drift(speed, p):
    return speed * LOOP * (((p + 0.55) % 1) - 0.55)


def sky(p, m):
    milky, stars, wisps = heavens()
    sx, sy = m['sunpos']
    e = 1 - Y_ / HZ                                                          # 0 = horizon, 1 = top
    d = np.hypot((X_ - sx) * 0.8, Y_ - sy)
    near = m['power'] * (1 - m['moon']) * np.exp(-d / 95) * (0.30 + 0.30 * m['haze'])
    v = np.clip(e ** 0.82 - near * 0.9, 0, 0.999)
    out = ramp_at(v, m['sky'], 26, bayer(HZ, W) * 0.8)
    # thin high cloud, torn out long
    off = int(round(1024 * p))
    w = wisps[(Y_ * 1.0).astype(int) % 256, (X_.astype(int) + off) % 1024]
    w = np.clip((w - 0.56) * 3.4, 0, 1) * np.clip(e * 2.4 - 0.35, 0, 1) * (1 - 0.92 * m['stars'])
    w = np.floor(w * 4 + bayer(HZ, W) * 0.7 + 0.5) / 4
    hot = np.exp(-d / 210)[..., None]
    out = out + (((m['cloud'][3] * (1 - hot) + m['cloud'][4] * hot) - out) * 0.60 * np.clip(w, 0, 1)[..., None])
    if m['stars'] > 0.02:
        k = m['stars']
        q = np.floor(milky * 6 + bayer(HZ, W) * 0.8 + 0.5) / 6
        out += np.clip(q, 0, 1)[..., None] * np.array([70, 62, 120.0]) * k
    a = aurora(p)
    if a is not None:
        out = out + a * (1 - out / 400)
    if m['stars'] > 0.02:
        hide = covered(p)
        for x, y, b, ph, n, c in stars:
            if hide[y, x] > 0.98:
                continue
            q = m['stars'] * (0.35 + 0.65 * b) * (0.70 + 0.30 * math.sin(ph + TAU * n * p * 2)) * (0.25 + 0.75 * min(1, (HZ - y) / 60)) * (1 - hide[y, x])
            out[y, x] = np.maximum(out[y, x], out[y, x] * (1 - q) + STAR[c] * q)
            if b > 0.62:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= y + dy < HZ and 0 <= x + dx < W:
                        out[y + dy, x + dx] += STAR[c] * q * (0.42 if b < 0.86 else 0.62)
        for t0, x0, y0, L_ in ((0.335, 470, 22, 1.0), (0.505, 150, 14, 0.8)):  # two shooting stars
            u = (p - t0) / 0.045
            if 0 < u < 1:
                for i in range(46):
                    x, y = int(x0 - 170 * L_ * u + i * 0.95), int(y0 + 64 * L_ * u - i * 0.36)
                    if 0 <= x < W and 0 <= y < HZ:
                        out[y, x] += np.array([220, 240, 255.0]) * (1 - i / 46) ** 1.6 * math.sin(math.pi * u)
    # the sun, the moon
    k = np.exp(-d / 26)[..., None]
    out = out + (m['cloud'][4] - out * 0.4) * np.clip(np.floor(k * 9 + (bayer(HZ, W) * 0.8)[..., None] + 0.5) / 9, 0, 1) * 0.55 * min(1.0, m['power'] * 1.1) * (1 - m['moon'])
    if sy < HZ + 22:
        r = 17.5 - 4.0 * min(1.0, max(0.0, (HZ - 70 - sy) / 80))
        disc = np.hypot(X_ - sx, Y_ - sy)
        ring = disc < r + 1.2
        out[ring] = np.maximum(out[ring], m['cloud'][4])                     # never darker than its own glow
        out[disc < r] = np.minimum(255, m['cloud'][4] * 0.4 + np.array([255, 252, 236.0]) * 0.65)
    mx, my = m['moonpos']
    if my < HZ + 34 and m['moon'] > 0:
        disc = np.hypot(X_ - mx, Y_ - my)
        g = np.floor(np.exp(-disc / 24) * 7 + bayer(HZ, W) * 0.8 + 0.5) / 7
        out += np.clip(g, 0, 1)[..., None] * np.array([70, 100, 140.0]) * m['moon'] * float(smooth((HZ + 34 - my) / 44))
        n = pnoise(64, 64, 8, 79, 2)
        M = disc < 14
        q = n[np.clip((Y_ - my + 32).astype(int), 0, 63), np.clip((X_ - mx + 32).astype(int), 0, 63)]
        lim = 0.86 + 0.14 * np.clip(1 - disc / 14, 0, 1) ** 0.5
        c = np.where((q > 0.60)[..., None], np.array([206, 214, 230.0]), np.array([246, 248, 244.0])) * lim[..., None]
        out[M] = (out * (1 - m['moon']) + c * m['moon'])[M]
    return out


# ================================================ clouds, islands ================================================
BANKS = ((0, HZ - 200, 5.0), (1, HZ - 57, 9.0))                            # which, y, art pixels a second


def cloud_layer(i, p, m):
    which, y0, speed = BANKS[i]
    n, M, h, tear, fold = T.clouds(which)
    gone = gone_at(p)
    if gone > 0.985:
        return None
    x0 = drift(speed, p)
    w = M.shape[1]
    xi = int(math.floor(x0 * K)) // K
    cols = (np.arange(W + 2) + xi) % w
    n, M, h, tear, fold = n[:, cols], M[:, cols], h[:, cols], tear[:, cols], fold[:, cols]
    X, Y = np.arange(W + 2)[None, :] + 0.5, np.arange(M.shape[0])[:, None] + 0.5 + y0
    lx, ly = m['pos'][0] - X, m['pos'][1] - Y
    d = np.sqrt(lx * lx + ly * ly) + 1
    tz = m['toward']
    q = math.sqrt(1 + tz * tz)
    dot = (n[..., 0] * lx / d + n[..., 1] * ly / d + n[..., 2] * tz) / q
    body = smooth((dot + 0.22) / 0.95)                                       # light and shadow meet in one clear line, as in a painted cloud
    high = min(1.0, m['toward'] / 1.6)
    v = 0.12 + (0.56 - 0.12 * high) * body + 0.13 * h + 0.10 * np.clip(-n[..., 1], 0, 1) + (0.10 + 0.13 * high) * fold
    edge = np.clip(dot + 0.1, 0, 1) * np.clip(1.25 - 1.25 * n[..., 2], 0, 1) * np.exp(-d / 190)      # and burns at its edge near the sun
    v = v + (0.95 * edge + 0.12 * np.exp(-d / 90)) * m['power']
    c = ramp_at(np.clip(v, 0, 0.999), m['cloud'], 9, bayer(M.shape[0], W + 2) * 0.42)
    far = np.clip(1 - h * 2.0, 0, 1)[..., None] ** 1.3 * (0.72 if which == 0 else 0.35)      # their feet stand in the haze
    c = c * (1 - far) + m['sky'][0] * far
    thin = 1 - gone                                                          # they thin out like breath on a window
    return up3(c, (M * (np.round(np.clip(thin * 255, 0, 255)))).astype(np.uint8)), -((x0 * K) - xi * K) / K, y0


def island_layer(p, m):
    I, lamp = T.islands()
    x0 = (112 + 700 * p) % 700
    X = (I.X - x0 + 60) % 700 - 60
    c = lit(I.rgb, I.n, m, X, HZ + I.Y, 7, bayer(I.h, I.w) * 0.4)
    night = 1 - np.clip((m['power'] - 0.42) / 0.5, 0, 1) if m['stars'] > 0.05 else 0.0
    g = I.glow[..., None]
    tower = night * float(smooth((p - 0.205) / 0.02)) if p < 0.5 else night      # the lighthouse is lit when it has passed the engine
    on = np.where(np.abs(g - 0.99) < 0.005, tower, night)
    c = c * (1 - g) + g * (I.rgb * (0.30 + 0.80 * on) + (1 - on) * 0.25 * m['sky'][2])
    far = 0.34 + 0.10 * m['haze']                                            # air between us and them
    c = np.where(g > 0, c * (1 - far * (1 - night)) + m['sky'][0] * far * (1 - night), c * (1 - far) + m['sky'][0] * far * 0.92)
    im = up3(c, I.a)
    return im, x0, night, lamp


# ================================================ the whale ================================================
SEA_STAR = np.array([(16, 22, 78), (28, 52, 128), (46, 108, 178), (92, 188, 222), (206, 250, 255)], float)
WHALE_T = (0.258, 0.606)


@lru_cache(None)
def dust():
    return pnoise(T.WL, T.WH, 34, 5, 4), pnoise(T.WL, T.WH, 60, 6, 3), R(9).random((T.WH, T.WL))


def whale_at(p):
    u = (p - WHALE_T[0]) / (WHALE_T[1] - WHALE_T[0])
    x = 56 + 540 * u + 24 * u * u
    y = HZ + 96 - 218 * max(0.0, math.sin(math.pi * u)) ** 0.62
    return u, x, y


def whale_tilt(p):
    """it points where it swims; at the end it goes in steeply"""
    (_, xa, ya), (_, xb, yb) = whale_at(p - 0.004), whale_at(min(WHALE_T[1], p + 0.004))
    u = whale_at(p)[0]
    most = 0.50 + 0.46 * float(smooth((u - 0.66) / 0.22))
    return max(-0.50, min(most, math.atan2(yb - ya, xb - xa) * 0.80))


def whale_layer(p):
    if not WHALE_T[0] < p < WHALE_T[1]:
        return None
    u, cx, cy = whale_at(p)
    ang = whale_tilt(p)
    beat = TAU * p * 6 + 1.1                                                 # its tail beats a whole number of times a day
    hgt, M, kind, s, q = T.whale()
    neb, neb2, spark = dust()
    BW, BH = 320, 250
    Y, X = np.mgrid[0:BH, 0:BW].astype(np.float32) + 0.5
    X, Y = X - BW / 2, Y - BH / 2
    c_, s_ = math.cos(ang), math.sin(ang)
    xr, yr = X * c_ + Y * s_ + 154, -X * s_ + Y * c_ + 62
    ss = np.clip((264 - xr) / 206, 0, 1.3)
    yb_ = yr - (1.2 + 14 * ss ** 1.7) * np.sin(beat - 2.6 * ss) + 3.0 * (1 - ss) * math.sin(beat + 0.5)
    ix, iy = np.floor(xr).astype(int), np.floor(yb_).astype(int)
    ok = (ix >= 0) & (ix < T.WL) & (iy >= 0) & (iy < T.WH)
    ix, iy = np.clip(ix, 0, T.WL - 1), np.clip(iy, 0, T.WH - 1)
    out, A = np.zeros((BH, BW, 3)), np.zeros((BH, BW), bool)

    def inner(q):
        return q & ~(np.roll(q, 1, 0) & np.roll(q, -1, 0) & np.roll(q, 1, 1) & np.roll(q, -1, 1))

    def lay(mask, v, tint=None, dark=1.0):
        c = ramp_at(np.clip(v, 0, 0.999), SEA_STAR, 9, bayer(BH, BW) * 0.7) * dark
        n_ = (neb[iy, ix] - 0.5)[..., None]
        c = c + np.clip(n_, 0, 1) * np.array([190, 40, 210.0]) * 0.9 + np.clip(neb2[iy, ix] - 0.62, 0, 1)[..., None] * np.array([40, 200, 190.0]) * 1.2
        tw = spark[iy, ix]
        st = (tw > 0.988) & mask
        c = np.where(st[..., None], np.maximum(c, np.array([236, 250, 255.0]) * (0.65 + 0.35 * np.sin(tw * 9000 + TAU * p * 14))[..., None]), c)      # stars only ever brighten the skin
        e = inner(mask) & A                                                  # a thin line where a fin lies over the body
        c = np.where(e[..., None], np.array([112, 206, 232.0]) * dark, c)
        out[mask], A[mask] = c[mask], True
    tilt = math.cos(beat - 2.7)                                              # the flukes turn with the beat
    flap = 0.42 * math.sin(beat * 0.5 + 0.6)

    def blade(P, r, turn, px, py):
        P = np.array(P, float)
        a, b = math.cos(turn), math.sin(turn)
        Q = np.c_[(P[:, 0] - px) * a - (P[:, 1] - py) * b + px, (P[:, 0] - px) * b + (P[:, 1] - py) * a + py]
        m_, ac, t_ = T.leaf(Q, r)
        return m_[iy, ix] & ok, ac[iy, ix], t_[iy, ix]
    # far flipper and far fluke first, then the body, then the near ones. Flukes lie flat: from the side one looks long, the other short
    m_, ac, t_ = blade(((214, 78), (207, 94), (194, 107), (176, 115)), (6.5, 8.2, 6.4, 0.6), 0.85 * flap - 0.16, 214, 74)
    lay(m_, 0.20 + 0.16 * (1 - np.abs(ac)), dark=0.80)
    m_, ac, t_ = blade(((121, 56), (116, 49), (110, 43), (103, 39)), (9.0, 6.6, 3.4, 0.4), 0, 121, 56)      # the small fin on its back, swept to the rear
    lay(m_, 0.30 + 0.18 * (1 - np.abs(ac)))
    m_, ac, t_ = blade(((66, 61), (55, 57 - 2 * tilt), (44, 51 - 5 * tilt), (33, 45 - 8 * tilt), (25, 38 - 9 * tilt)), (3.2, 7.4, 7.0, 3.8, 0.4), 0, 66, 62)
    lay(m_, 0.36 + 0.20 * (1 - np.abs(ac)))
    B = M[iy, ix] & ok
    k = kind[iy, ix]
    v = 0.22 + 0.36 * np.clip(-q[iy, ix], 0, 1) ** 1.4 + 0.012 * hgt[iy, ix] + np.where(k == 1, 0.30, 0) - np.where(k == 2, 0.06, 0)
    lay(B, v)
    m_, ac, t_ = blade(((67, 63), (55, 68 - 1 * tilt), (42, 73 - 4 * tilt), (28, 75 - 7 * tilt), (15, 73 - 10 * tilt)), (3.2, 8.6, 8.0, 4.2, 0.4), 0, 66, 62)
    lay(m_, 0.50 + 0.22 * (1 - np.abs(ac)))
    out[B & (k == 5) & ~m_] = (96, 176, 214)
    out[B & (k == 3)] = (14, 20, 70)
    out[B & (k == 4)] = (236, 252, 255)
    m_, ac, t_ = blade(((206, 78), (196, 95), (180, 109), (158, 119)), (6.5, 8.6, 6.6, 0.6), flap, 206, 76)
    lay(m_, 0.46 + 0.26 * (1 - np.abs(ac)) - 0.10 * t_)
    out[inner(A)] = (164, 244, 252)
    return up3(out, (A * 240).astype(np.uint8)), cx - BW / 2, cy - BH / 2


@lru_cache(None)
def body_line():
    """how thick the whale is, from the nose back"""
    M = T.whale()[1]
    return M.sum(0)[::-1].astype(float)                                      # column 0 = right edge of its canvas


def cut(p):
    """where the whale goes through the surface: x in the picture, half the width of the hole it makes, how far along the body (110 = nose, -139 = tail). None if it does not"""
    if not WHALE_T[0] < p < WHALE_T[1]:
        return None
    u, cx, cy = whale_at(p)
    if u < 0.5:
        return None                                                          # it rises behind the island and the train
    ang = whale_tilt(p)
    s_ = (HZ - cy) / max(0.05, math.sin(ang))
    if not -139 < s_ < 112:
        return None
    col = int(np.clip(T.WL - (154 + s_), 0, T.WL - 1))
    thick = max(4.0, body_line()[col])
    return cx + s_ * math.cos(ang), 0.5 * thick / math.sin(ang) + 2, s_


@lru_cache(None)
def dive():
    """the moment the nose goes in, the moment the tail is gone, and the drops that fly in between"""
    ts = [WHALE_T[0] + (WHALE_T[1] - WHALE_T[0]) * i / 900 for i in range(901)]
    on = [t for t in ts if cut(t)]
    t0, t1 = on[0], on[-1]
    g = R(12)
    drops = []
    for i in range(520):
        q = g.random()
        t = t0 + (0.012 * g.random() if q < 0.40 else (t1 - t0) * g.random() if q < 0.78 else (t1 - t0) * (0.80 + 0.20 * g.random()))      # the nose, the long body, the flukes
        strong = 1.0 if q < 0.40 else 0.5 if q < 0.78 else 0.8
        x, w, _ = cut(min(t, t1))
        side = g.choice((-1, 1)) * g.random() ** 0.5
        drops.append((t, x + side * w, side * g.uniform(8, 64) * strong + g.uniform(-9, 9), g.uniform(38, 128) * strong ** 0.6, g.random()))
    return t0, t1, drops


def splash(draw_, p):
    """drops rise and fall back"""
    for t, x, vx, vy, k in dive()[2]:
        a = (p - t) * LOOP
        if 0 < a < 2 * vy / 150:
            y = HZ - vy * a + 75 * a * a
            draw_(x + vx * a, y, np.array([170, 226, 246.0]) * (0.55 + 0.45 * k), 1.0, k > 0.62 and a < 0.7)


def churn(p):
    """what the dive does to the water: a map of how rough it is, and white water: the line where the body cuts the surface, and rings that run outwards"""
    t0, t1, _ = dive()
    if not t0 - 0.004 < p < t1 + 0.125:
        return None
    x, w, _ = cut(min(max(p, t0), t1))
    fade = float(1 - smooth((p - t1) / 0.09))
    grow = float(np.clip((p - t0 + 0.004) / 0.030, 0.02, 1))
    rough = np.exp(-((WX - x) / ((w * 1.1 + 50) * grow)) ** 4) * np.exp(-WY / (70 * grow)) * fade * float(smooth((p - t0 + 0.004) / 0.012))      # it starts at the nose and spreads
    white = np.zeros(WX.shape, np.float32)
    n = foam_noise()
    a = n[(WY * 1.7).astype(int) % 12, (WX * 1.6 + 700 * p * 3).astype(int) % n.shape[1]]
    if t0 < p < t1 + 0.012:
        edge = np.clip(1 - np.abs(np.abs(WX - x) - w) / 9, 0, 1)             # thickest at both ends of the cut
        line = np.clip(1 - np.abs(WY - 1.6 - 1.2 * a) / (1.6 + 3.4 * edge + 1.2 * a), 0, 1) * (np.abs(WX - x) < w + 11)
        white = np.maximum(white, line * (0.35 + 0.65 * a + 0.35 * edge))
    for i, tb in enumerate((t0, t0 + 0.022, t0 + 0.044, t1 - 0.012, t1 + 0.010)):
        age = (p - tb) * LOOP
        if 0 < age < 1.9:
            rx = 14 + 58 * age ** 0.8
            xb = cut(min(max(tb, t0), t1))[0]
            e = np.hypot((WX - xb) / rx, (WY - 1) / (rx * 0.20 + 1))
            ring = np.clip(1 - np.abs(e - 1) * rx / 5.0, 0, 1) * (1 - age / 1.9)
            white = np.maximum(white, ring * (0.40 + 0.85 * a))
    return rough, np.clip((white - 0.34) * 3.2, 0, 1) * fade, a


def stardust(draw_, p):
    """what falls off the whale: every speck starts at its body and stays behind"""
    g = R(31)
    for i in range(330):
        t0 = g.uniform(WHALE_T[0] + 0.02, WHALE_T[1] - 0.05)
        life = g.uniform(0.05, 0.15)
        s, off, dy, ph, c = g.uniform(-100, 90), g.uniform(-20, 20), g.uniform(8, 34), g.uniform(0, TAU), int(g.integers(3))
        a = (p - t0) / life
        if 0 < a < 1:
            _, x, y = whale_at(t0)
            x, y = x + s - 36 * a, y + off + dy * a
            q = math.sin(math.pi * a) ** 0.7 * (0.6 + 0.4 * math.sin(ph + p * 160))
            if y < HZ - 1:
                draw_(x, y, STAR[c] * 0.6 + np.array([60, 110, 110]), q, i % 5 == 0)


def gulls(B, p, m):
    """in the morning a flock overtakes the train"""
    u = (p - 0.675) / 0.285
    if not 0 < u < 1:
        return
    g = R(77)
    for i in range(11):
        row = abs(i - 5)
        x = -90 + 860 * u - row * 25 + g.uniform(-7, 7) + 5 * math.sin(TAU * (p * 8 + i * 0.3))
        y = 92 - 26 * math.sin(math.pi * u) + (i - 5) * 9 + g.uniform(-5, 5) + 2.5 * math.sin(TAU * (p * 11 + i * 0.21))
        M = T.gull(int(p * LOOP * 1.9 * 8 + i * 3) % 8, (1.0, 0.72, 0.86)[i % 3])
        c = np.ones(M.shape + (3,)) * (m['shade'] * 0.55 + m['cloud'][0] * 0.15)      # dark against the light: they show on blue and on white
        paste(B, up3(c, M), x - 9, y - 7)


# ================================================ train, steam ================================================
PUFFS = 56


def steam(p, m):
    """puffs leave the chimney in time with the wheels, grow, thin out and are torn away. Returns colour and how dense it is"""
    x0, y0, HS = T.FRONT - 11, T.RAIL - 55, 190
    HH = T.Heap(W, HS)
    age = np.zeros((HS, W), np.float32)
    for i in range(PUFFS):
        a = ((p - i / PUFFS) % 1.0) * LOOP
        if a > 3.9:
            continue
        g = R(500 + i)
        x = x0 - 92 * a + 34 * (1 - math.exp(-a * 2.3)) + g.uniform(-3, 3)
        y = y0 - 21 * (1 - math.exp(-a * 3.0)) - 5.5 * a + 2.5 * math.sin(a * 1.7 + g.uniform(0, 6)) * min(1, a)
        r = (3.4 + 8.2 * a ** 0.66) * (1 - 0.45 * float(smooth((a - 2.3) / 1.6)))
        old = HH.z.copy()
        for j in range(12):
            b, q = g.uniform(0, TAU), g.uniform(0.15, 0.95)
            HH.ball(x + r * q * math.cos(b) * 1.25, y + r * q * math.sin(b) * 0.75, 6 - a + g.uniform(-2, 2), r * g.uniform(0.34, 0.62))
        age[HH.z != old] = a
    M = HH.z > -1e8
    tear = steam_noise()
    ix = (np.arange(W) + int(round(92 * LOOP * p))) % tear.shape[1]
    n = T.soft_faces(HH.z, M, False, ((1, 0.60, 0.70), (3, 0.9, 0.60), (7, 1.1, 0.45)))
    X, Y = np.arange(W)[None, :] + 0.5, np.arange(HS)[:, None] + 0.5
    lx, ly = m['pos'][0] - X, m['pos'][1] - Y
    d = np.sqrt(lx * lx + ly * ly) + 1
    tz = m['toward']
    dot = (n[..., 0] * lx / d + n[..., 1] * ly / d + n[..., 2] * tz) / math.sqrt(1 + tz * tz)
    v = 0.36 + 0.42 * smooth((dot + 0.25) / 1.0) + 0.14 * np.clip(-n[..., 1], 0, 1) + 0.16 * T.folds(HH.z, M, False, 3, 4.0)
    c = ramp_at(np.clip(v, 0, 0.999), m['cloud'], 8, bayer(HS, W) * 0.35)
    c = c + (np.array([255, 246, 240.0]) - c) * (0.30 * m['day'] + 0.10)      # steam is whiter than any cloud
    through = (np.exp(-(d / 46) ** 2) * min(1.0, 1.15 * m['power']) * (1 - m['moon']))[..., None]      # and in front of the sun it burns
    c = c + (np.array([255, 253, 240.0]) - c) * np.clip(1.25 * through, 0, 1)
    if m['stars'] > 0.05:                                                    # at night the fire lights the young steam from below
        f = np.exp(-age / 0.42)[..., None] * np.clip(0.55 + 0.6 * n[..., 1:2], 0, 1) * m['stars']
        c = c * (1 - 0.75 * f) + np.array([255, 164, 84.0]) * 0.75 * f
    dense = np.clip(1.04 - 0.16 * age, 0, 1) * (1 - 0.18 * m['stars']) * (1 - smooth((age - 1.7) / 2.1)) * (1 - 0.75 * smooth((age - 1.0) / 1.6) * (1 - np.clip((tear[:HS, ix] - 0.30) * 3.2, 0, 1)))
    return c, M * np.round(dense * 20) / 20


@lru_cache(None)
def steam_noise():
    return pnoise(int(92 * LOOP), 190, 17, 12, 3)


def solid_layer(D, m, x, y, night, glass):
    c = lit(D.rgb, D.n, m, D.X + x, D.Y + y, 8, 0.0, spec=0.16)
    g = np.clip(D.glow, 0, 1)[..., None]
    shine = D.rgb * (0.20 + 0.86 * night) + glass * (1 - night) * 0.62
    c = c * (1 - g) + shine * g
    return c


def train_layer(p, m, night):
    """the whole train on one canvas, W wide, 0 = RAIL at row 70"""
    Hh = 72
    rgb, a, gl = np.zeros((Hh, W, 3)), np.zeros((Hh, W), bool), np.zeros((Hh, W), np.float32)
    step = int(round(p * 21 * 40))                                           # 21 turns of the big wheels in one loop: 1/40 turn a frame
    glass = m['sky'][2] * 0.6 + m['sky'][1] * 0.4

    def lay(D, x):
        c = solid_layer(D, m, x, T.RAIL, night, glass)
        x0, y0 = x + D.x0, Hh - 1 + D.y0
        i0, i1, j0 = max(0, x0), min(W, x0 + D.w), max(0, y0)
        cut = (slice(j0 - y0, Hh - y0), slice(i0 - x0, i1 - x0))
        if i0 >= i1:
            return
        A = D.a[cut]
        win = (slice(j0, j0 + A.shape[0]), slice(i0, i1))
        rgb[win][A] = c[cut][A]
        a[win] |= A
        gl[win][A] = D.glow[cut][A]
    for i in range(4):
        lay(T.coach(step * 9 % 40, i), T.FRONT - 172 - i * T.COACH)
    lay(T.engine(step % 40), T.FRONT)
    return rgb, a, gl


@lru_cache(None)
def pole():
    D = Solid(-12, -92, 13, 0)
    D.standing(0, -88, 0, 1.3, 1.9, (112, 84, 88))
    D.box(-10, -82, 10, -80, (120, 90, 92), ny=-0.4), D.box(-7, -75, 7, -73.4, (120, 90, 92), ny=-0.4)
    for x in (-9, -4, 4, 9):
        D.box(x - 1, -85, x + 1, -82, (226, 236, 236))
    return D


# ================================================ the water ================================================
@lru_cache(None)
def waves():
    return pnoise(512, 256, 46, 71, 4, sy=0.34), pnoise(512, 256, 30, 72, 4, sy=0.40), pnoise(512, 256, 12, 73, 2, sy=0.42)


def ripples(p):
    """three nets of little waves on a plane that runs to the horizon"""
    d = WY / (H - HZ)
    z = 1.16 / (d + 0.16)
    u = (WX - 320) * z + 512 * 9 * p                                         # near the train this moves as fast as the train
    v = 190 * np.log(d + 0.10)
    a, b, c = waves()

    def look(t, ku, kv, su, sv):
        return t[(v * kv + 256 * sv * p).astype(int) % 256, (u * ku + 512 * su * p).astype(int) % 512]
    n1 = 0.5 * look(a, 1, 1, 0, 1) + 0.5 * look(a, 1, 1.0, 1, -1)
    n2 = 0.5 * look(b, 1, 1.0, 1, 1) + 0.5 * look(b, 1, 1.1, -1, -1)
    n3 = 0.5 * look(c, 1, 1.0, 1, 2) + 0.5 * look(c, 1, 1.1, -1, -2)
    return d, n1, n2, n3


def water(B, tr, p, m, night, stir=None, shore=None):
    """B = the finished picture above the horizon, tr = list of things that stand in the water (image, x, y of its foot)"""
    d, n1, n2, n3 = ripples(p)
    rough = stir[0] if stir else 0.0
    dx = np.round((n1 - 0.5) * (3 + 17 * d + 26 * rough) + (n3 - 0.5) * 22 * rough).astype(int) * K      # whole art pixels: water is made of the same squares as everything else
    dy = np.round((n2 - 0.5) * (4 + 26 * d ** 0.8 + 44 * rough) + (n3 - 0.5) * 20 * rough).astype(int) * K
    DX, DY = np.repeat(np.repeat(dx, K, 0), K, 1), np.repeat(np.repeat(dy, K, 0), K, 1)
    h3, w3 = DX.shape
    rows, cols = np.arange(h3)[:, None], np.arange(w3)[None, :]
    src = np.asarray(B)
    ys = np.clip(HZ * K - 1 - rows + DY, 0, HZ * K - 1)
    xs = np.clip(cols + DX, 0, w3 - 1)
    out = src[ys, xs].astype(np.float32)
    deep = (m['sky'][3] * 0.55 + m['sky'][2] * 0.25) * np.array([0.62, 0.92, 1.0])
    keep = np.repeat(np.repeat(((0.88 - 0.44 * d - 0.10 * (n1 > 0.62) + 0.10 * (n1 < 0.36)) * (1 - 0.34 * rough)).astype(np.float32), K, 0), K, 1)[..., None]
    out = out * keep + deep.astype(np.float32) * (1 - keep)
    for im, x, y in tr:                                                      # their mirror image hangs from their own foot
        A = np.asarray(im)
        x3, y3 = int(round(x * K)), int(round((y - HZ) * K))
        hh, ww = A.shape[:2]
        j0, j1 = max(0, y3), min(h3, y3 + hh + 60)
        rr = np.arange(j0, j1)[:, None]
        i0, i1 = max(0, x3 - 60), min(w3, x3 + ww + 60)
        if i1 <= i0 or j1 <= j0:
            continue
        cc = np.arange(i0, i1)[None, :]
        yy = hh - 1 - (rr - y3) + (DY[j0:j1, i0:i1] // (2 * K)) * K
        xx = cc - x3 + DX[j0:j1, i0:i1]
        ok = (yy >= 0) & (yy < hh) & (xx >= 0) & (xx < ww)
        px = A[np.clip(yy, 0, hh - 1), np.clip(xx, 0, ww - 1)]
        al = (ok * (px[..., 3] / 255.0) * np.clip(1 - 0.35 * (rr - y3) / hh, 0, 1) * 0.88)[..., None].astype(np.float32)
        k = keep[j0:j1, i0:i1]
        out[j0:j1, i0:i1] = out[j0:j1, i0:i1] * (1 - al) + (px[..., :3] * (0.55 + 0.45 * k) + deep.astype(np.float32) * 0.25 * (1 - k)) * al
    # light that breaks on the little waves: a road that leads to the sun or the moon
    add = np.zeros((H - HZ, W, 3), np.float32)
    for (sx, sy), k, col, wide in ((m['sunpos'], m['power'] * (1 - m['moon']) * float(smooth((HZ + 12 - m['sunpos'][1]) / 34)), m['cloud'][4] * min(1.0, max(0.0, (HZ + 4 - m['sunpos'][1]) / 30)) + m['sky'][0] * (1 - min(1.0, max(0.0, (HZ + 4 - m['sunpos'][1]) / 30))), 1.0), (m['moonpos'], 0.75 * m['moon'] * float(smooth((HZ + 10 - m['moonpos'][1]) / 40)), np.array([200, 226, 255.0]), 0.6)):
        if k <= 0.01:
            continue
        high = np.clip((HZ - sy) / 170, 0, 1)
        q = np.exp(-((WX - sx) / ((8 + (70 + 100 * high) * d) * wide)) ** 2) * k * (1 - 0.62 * high)
        g = np.clip((n3 - (0.765 - 0.20 * q)) * 13, 0, 1) * (q > 0.06)
        g = np.ceil(g * 3) / 3 * np.clip(0.25 + 1.2 * q, 0, 1)
        add += g[..., None] * col * 0.72
        add += (np.floor(q * 5) / 5)[..., None] * col * 0.13
    shade = np.clip((T.FRONT + 4 - WX) / 6, 0, 1) * np.clip((WY - (T.RAIL - HZ)) / 2, 0, 1) * np.clip((T.RAIL - HZ + 52 - WY) / 5, 0, 1)
    add *= (1 - 0.62 * shade)[..., None]
    sp = np.clip((n3 - 0.72) * 14, 0, 1)                                      # and a glitter of the sky everywhere
    add += (np.ceil(sp * 2) / 2)[..., None] * (m['sky'][0] * 0.30 + m['sky'][1] * 0.10) * (1 - 0.45 * min(1.0, m['toward'] / 1.6) * (1 - m['moon'])) * (0.25 + 0.75 * d[..., None])
    if shore is not None:                                                    # surf along the feet of the islands
        q = foam_noise()[5, (np.arange(W) * 2 + int(900 * p) * 2) % foam_noise().shape[1]]
        wide = np.convolve(shore, np.ones(5), 'same') > 0
        s0, s1 = wide & (q > 0.30), wide & (q > 0.58)
        surf = m['sky'][0] * 0.55 + m['cloud'][4] * (0.25 + 0.20 * m['power'])
        add[0][s0], add[1][s1] = surf * 0.62, surf * 0.40
        out[K:3 * K][:, np.repeat(shore, K)] *= 0.80
    out = out + np.repeat(np.repeat(add, K, 0), K, 1)
    if stir:
        w = np.round(stir[1] * 3) / 3
        w3 = np.repeat(np.repeat(w, K, 0), K, 1)[..., None]
        col = np.where(stir[2][..., None] > 0.55, np.array([236, 250, 255.0]), np.array([150, 206, 240.0]))
        out = out * (1 - w3) + np.repeat(np.repeat(col, K, 0), K, 1) * w3
    return np.clip(out, 0, 255)


def foam(p, m, night):
    """white water where the wheels run"""
    n = foam_noise()
    ix = (np.arange(W) + int(round(n.shape[1] * p))) % n.shape[1]
    a = n[:, ix]
    x = np.arange(W)[None, :]
    y = np.arange(12)[:, None]
    k = np.clip(1 - np.abs(y - 3.2) / (2.2 + 3.0 * a), 0, 1) * (x < T.FRONT + 8)
    k = np.maximum(k, np.clip(1 - np.abs(y - 3 - 0.05 * np.clip(T.FRONT + 6 - x, 0, 60)) / 1.7, 0, 1) * (a > 0.45) * (x < T.FRONT + 10) * (x > T.FRONT - 70))
    M = k > 0.47 + 0.62 * (1 - a) - 0.10 * night
    c = ramp_at(np.clip(0.45 + 0.6 * a, 0, 0.99) * np.ones((12, W)), m['cloud'], 6)
    c = c * (0.62 + 0.38 * m['power']) + night * np.array([20, 60, 70.0]) * (a > 0.6)[..., None]
    return up3(c, (M * 225).astype(np.uint8))


@lru_cache(None)
def foam_noise():
    return pnoise(1288, 12, 9, 15, 3, sy=0.5)


# ================================================ everything together ================================================
def light_spot(E, x, y, r, col, k):
    """soft light for the glow picture (a third of the size of the art)"""
    X, Y = x / 2, y / 2
    r = r / 2
    i0, i1, j0, j1 = int(max(0, X - r)), int(min(W // 2, X + r + 1)), int(max(0, Y - r)), int(min(H // 2, Y + r + 1))
    if i0 >= i1 or j0 >= j1 or k <= 0:
        return
    yy, xx = np.mgrid[j0:j1, i0:i1]
    q = np.clip(1 - np.hypot(xx - X, yy - Y) / r, 0, 1) ** 2
    E[j0:j1, i0:i1] += q[..., None] * np.asarray(col, float) * k


def frame_at(sec):
    p = (sec / LOOP) % 1.0
    m = moment(p)
    E = np.zeros((H // 2, W // 2, 3), np.float32)
    B = up3(sky(p, m))
    # ---- what stands above the horizon
    L0 = cloud_layer(0, p, m)
    if L0:
        paste(B, *L0)
    wl = whale_layer(p)
    if wl:
        paste(B, *wl)
        u, wx, wy = whale_at(p)
        light_spot(E, wx, wy, 150, (30, 90, 110), 0.55 * min(1, 6 * u, 6 * (1 - u)))
    px = B.load()

    def speck(x, y, c, k, large):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if large else ((0, 0),):
            X, Y = int(x + dx) * K, int(y + dy) * K
            if 0 <= X < W * K - 2 and 0 <= Y < HZ * K - 2:
                q = k * (1 if dx == dy == 0 else 0.45)
                o = px[X, Y]
                B.paste(tuple(int(min(255, o[i] + c[i] * q)) for i in range(3)), (X, Y, X + K, Y + K))
    if p > WHALE_T[0]:
        stardust(speck, p)
    stir = churn(p)
    if stir:                                                                 # the cut through the surface, in front of its belly; it lives on after the whale has gone
        splash(speck, p)
        t0, t1, _ = dive()
        q = float(smooth((p - t0) / 0.012) * (1 - smooth((p - t1) / 0.05)))
        light_spot(E, cut(min(max(p, t0), t1))[0] + 6, HZ - 8, 46, (120, 190, 235), 0.55 * q)
    L0 = cloud_layer(1, p, m)
    if L0:
        paste(B, *L0)
    im, x0, night, lamp = island_layer(p, m)
    BM = B.copy()                                                            # what the water mirrors: the same picture, but the islands darker and deeper
    dark = Image.blend(im.convert('RGB'), Image.new('RGB', im.size, tuple(int(v) for v in np.clip(m['sky'][3] * 0.5 + m['sky'][2] * 0.2, 0, 255))), 0.46).convert('RGBA')
    dark.putalpha(im.getchannel('A'))
    shore = np.zeros(W, bool)
    base = T.islands()[0].a[-2]
    shore = base[((np.arange(W) + x0).astype(int)) % 700]
    for ox in (-700, 0, 700):
        paste(B, im, ox - x0, HZ - 64)
        paste(BM, dark, ox - x0, HZ - 64)
    ray = night * float(smooth((p - 0.205) / 0.045)) if p < 0.5 else night
    if ray > 0:                                                              # the lighthouse turns
        for ox in (-700, 0, 700):
            lx, ly = lamp[0] + ox - x0, HZ + lamp[1]
            if -60 < lx < W + 60:
                c = math.cos(TAU * p * 6)
                light_spot(E, lx, ly, 16 + 26 * max(0, math.sin(TAU * p * 6)) ** 3, (255, 220, 150), 0.9 * ray)
                bm = np.zeros((HZ, W), np.float32)
                for s_, k in ((1, c), (-1, -c)):
                    if k > 0.05:
                        far = (X_ - lx) * s_ / (170 * k)
                        on = (far > 0) & (far < 1) & (np.abs(Y_ - ly) < 0.6 + 9 * far)
                        on = on * (1 - 0.65 * np.clip(np.abs(Y_ - ly) / (0.6 + 9 * np.clip(far, 0, 1)), 0, 1))
                        bm += on * np.clip(np.floor((1 - np.clip(far, 0, 1)) ** 1.6 * 12 + bayer(HZ, W) + 0.5) / 12, 0, 1) * 84 * ray * k
                bm = Image.fromarray(np.clip(bm, 0, 255).astype(np.uint8)).resize(B.size, Image.NEAREST)
                B.paste(Image.new('RGB', B.size, (255, 236, 180)), (0, 0), bm)
    gulls(B, p, m)
    gulls(BM, p, m)
    # ---- train and steam as one layer that has a mirror image
    rgb, a, gl = train_layer(p, m, night)
    sc, sm = steam(p, m)
    tall = np.zeros((T.RAIL + 1, W, 4), np.uint8)
    q = sm > 0
    tall[:190][q] = np.dstack([np.clip(sc, 0, 255), sm * 255])[q]
    y0 = T.RAIL + 1 - rgb.shape[0]
    tall[y0:][a] = np.dstack([np.clip(rgb, 0, 255), np.full(a.shape, 255)])[a]
    TR = Image.fromarray(tall, 'RGBA').resize((W * K, (T.RAIL + 1) * K), Image.NEAREST)
    D = pole()
    PC = up3(lit(D.rgb, D.n, m, D.X + 320, D.Y + T.RAIL, 6) * 0.9, D.a)
    space = 184
    xs = [(i * space - (space * 7 * p)) % (space * 7) - 330 for i in range(7)]
    foot = T.RAIL - 7
    P = Image.new('RGBA', (W * K, foot * K), (0, 0, 0, 0))
    haze = T.blur((sm > 0) * np.maximum(sm, 0.25), 3)
    haze = Image.fromarray((255 * np.clip(1 - 1.5 * haze, 0, 1)).astype(np.uint8)).resize((W * K, haze.shape[0] * K), Image.BILINEAR)
    dr = ImageDraw.Draw(P)
    ink = tuple(int(v) for v in np.clip(m['shade'] * 0.45, 0, 255)) + (255,)
    for x in xs:
        for dx, y1 in ((-9, -84), (9, -84), (-6, -75), (6, -75)):              # the wires sag from pole to pole
            pts = [((x + dx + space * i / 16) * K, (foot + y1 + 13 * (1 - (i / 8 - 1) ** 2)) * K) for i in range(17)]
            dr.line(pts, fill=ink, width=max(1, K - 1))
    al = P.getchannel('A')
    al.paste(ImageChops.multiply(al.crop((0, 0) + haze.size), haze), (0, 0))      # wires fade evenly where steam hangs in front of them
    P.putalpha(al)
    PM = Image.new('RGBA', P.size, (0, 0, 0, 0))
    for x in xs:
        for q in (P, PM):
            q.paste(PC, (int(round((x - 12) * K)), (foot - 92) * K), PC)
    # ---- lanterns drift by, nearer ones faster, exactly as fast as the water under them
    lamps = []
    for u0, d0, size, hue in sorted(T.LANTERNS, key=lambda q: q[1]):
        z = 1.16 / (d0 + 0.16)
        x = 320 + ((u0 - 512 * 9 * p + 2304) % 4608 - 2304) / z
        if -30 < x < W + 30:
            D = T.lantern(size, hue)
            y = HZ + d0 * (H - HZ) + 0.7 * math.sin(TAU * (p * 9 + u0 / 700))
            c = lit(D.rgb, D.n, m, D.X + x, D.Y + y, 7)
            g = D.glow[..., None]
            q = max(night, 0.22)
            c = c * (1 - g * q) + D.rgb * g * q * 1.04
            lamps.append((up3(c, D.a), x + D.x0, y))
            light_spot(E, x, y - 6, 26 + 12 * size, (255, 150, 70), 0.75 * night)
            light_spot(E, x, y + 9 + 5 * size, 20 + 12 * size, (255, 130, 60), 0.45 * night)
    # ---- the water
    low = water(BM, [(PM, 0, foot), (TR, 0, T.RAIL + 1)] + lamps, p, m, night, stir, shore)
    full = Image.new('RGB', (W * K, H * K))
    full.paste(B, (0, 0))
    full.paste(Image.fromarray(low.astype(np.uint8)), (0, HZ * K))
    full.paste(P, (0, 0), P)
    # the lamp of the engine
    if night > 0.02:
        bm = Image.new('L', (W, H), 0)
        dr = ImageDraw.Draw(bm)
        x, y = T.FRONT + 6, T.RAIL - 46
        for w_, k in ((1.0, 34), (0.62, 40), (0.30, 46)):
            q = Image.new('L', (W, H), 0)
            ImageDraw.Draw(q).polygon([(x, y - 2), (x + 170, y - 26 * w_ - 4), (x + 170, y + 40 * w_), (x, y + 2)], fill=int(k * night))
            bm = ImageChops.add(bm, q)
        fade = np.asarray(bm, float) * np.clip(1 - (np.arange(W) - x) / 150.0, 0, 1)[None, :]
        full.paste(Image.new('RGB', full.size, (255, 236, 176)), (0, 0), Image.fromarray(fade.astype(np.uint8)).resize(full.size, Image.NEAREST))
        light_spot(E, x, y, 34, (255, 226, 160), 1.1 * night)
    full.paste(TR, (0, 0), TR)
    F = foam(p, m, night)
    full.paste(F, (0, (T.RAIL - 3) * K), F)
    for im_, x, y in lamps:
        paste(full, im_, x, y - im_.height / K + 1)
    # ---- glow
    if night > 0.02:
        g = Image.fromarray((gl * 255).astype(np.uint8)).resize((W // 2, gl.shape[0] // 2), Image.BOX)
        q = np.asarray(g, float)[..., None] / 255 * np.array([255, 170, 80.0]) * 1.15 * night
        j = (T.RAIL + 1 - gl.shape[0]) // 2
        E[j:j + q.shape[0]] += q
    small = np.asarray(full.resize((W // 2, H // 2), Image.BOX), np.float32)
    high = float(np.clip((HZ - 60 - m['sunpos'][1]) / 100, 0, 1)) * (1 - m['moon'])
    E += np.clip(small - 178 - 30 * high, 0, 255) * (0.85 - 0.45 * high) * (0.55 + 0.45 * m['haze'])
    glow = Image.fromarray(np.clip(E, 0, 255).astype(np.uint8))
    glow = Image.blend(glow.filter(ImageFilter.GaussianBlur(3)), glow.filter(ImageFilter.GaussianBlur(11)), 0.6)
    full = ImageChops.screen(full, glow.resize(full.size, Image.BILINEAR).point(lambda v: int(v * 0.85)))
    return ImageChops.multiply(full, vignette())


@lru_cache(None)
def vignette():
    y, x = np.mgrid[0:H * K, 0:W * K]
    d = np.hypot((x / (W * K) - 0.5) / 0.62, (y / (H * K) - 0.5) / 0.60)
    v = 1 - 0.34 * np.clip(d - 0.55, 0, 1) ** 1.5
    n = R(1).uniform(-0.5, 0.5, v.shape)
    return Image.fromarray(np.clip(v * 255 + n, 0, 255).astype(np.uint8)).convert('RGB')


def frame(b):
    return frame_at(b / 2)


def prepare():
    pass


def _small(a):
    return frame_at(a[0]).resize((a[1], a[1] * 9 // 16), Image.LANCZOS)


def _raw(t):
    return frame_at(t).tobytes()


if __name__ == '__main__':
    what, out = sys.argv[1], sys.argv[2]
    if what == 'still':
        frame_at(float(sys.argv[3])).save(out)
    elif what == 'sheet':
        from concurrent.futures import ProcessPoolExecutor
        ts = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [LOOP * i / 16 for i in range(16)]
        with ProcessPoolExecutor(4) as ex:
            ims = list(ex.map(_small, [(t, 640) for t in ts]))
        c = 4 if len(ims) > 6 else 2
        sh = Image.new('RGB', (640 * c, 360 * math.ceil(len(ims) / c)))
        for i, im in enumerate(ims):
            sh.paste(im, (i % c * 640, i // c * 360))
        sh.save(out)
    elif what == 'webp':
        if K != 2:                                                           # two screen pixels per art pixel: sharp, and half the size; hardly any dithering, which is expensive to store
            import subprocess
            raise SystemExit(subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__)] + sys.argv[1:], env=dict(os.environ, SCALE='2', DITHER='0.4')).returncode)
        from concurrent.futures import ProcessPoolExecutor
        fps, quality = int(sys.argv[3]) if len(sys.argv) > 3 else 15, int(sys.argv[4]) if len(sys.argv) > 4 else 30
        n = int(LOOP * fps)
        with ProcessPoolExecutor(4) as ex:
            ims = [Image.frombytes('RGB', (W * K, H * K), a) for a in ex.map(_raw, [i / fps for i in range(n)], chunksize=4)]
        when = [round(1000 * i / fps) for i in range(n + 1)]
        ims[0].save(out, save_all=True, append_images=ims[1:], duration=[b - a for a, b in zip(when, when[1:])], loop=0, quality=quality, method=6, minimize_size=False, allow_mixed=False, kmin=0, kmax=1)
        print(out, round(os.path.getsize(out) / 1e6, 1), 'MB')
    elif what == 'render':
        S.render('train', BEATS, sys.argv[3] if len(sys.argv) > 3 else None, out, workers=4)
