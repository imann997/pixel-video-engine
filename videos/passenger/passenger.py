"""THE PASSENGER   an old sailor in the night train sees something he had stopped believing in. 12 s, 60 fps, 1920 x 1080, loops.

  python passenger.py still out.png 5.2              one moment (seconds)
  python passenger.py sheet out.png "0,2,4" 4 640    many moments: columns, width of each
  python passenger.py render passenger.mp4 [song.wav]
  python passenger.py webp passenger.webp passenger.mp4      the moving picture for a web page

face.py is the man: a relief that light falls on. This file is what he feels, what he sees, and the night around him."""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'engine')]
import importlib.util
import face as F
spec = importlib.util.spec_from_file_location('face_near', os.path.join(HERE, 'face.py'))      # the same man a second time, seen from very near
N = importlib.util.module_from_spec(spec)
N.VIEW = (4.3, 82.0, -7.0)
spec.loader.exec_module(N)
from face import W, H, U, V, S, CX, EY, step, g2, blur
import px
LOOP = 12.0
NEAR = (4.25, 7.0)                                                           # when we look into his eye
BEATS = LOOP * 2
TAU = 2 * math.pi
R = np.random.default_rng
LAMP, NIGHT, WHALE = np.array([1.07, 0.84, 0.63]), np.array([0.17, 0.28, 0.52]), np.array([0.34, 0.66, 0.86])


SWEEPS = (0.15, 10.15)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def keys(t, *ks):
    """a smooth value through (second, value) keys"""
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, v), (b, w) in zip(ks, ks[1:]):
        if t < b:
            return v + (w - v) * ease((t - a) / (b - a))
    return ks[-1][1]


def blink(t, t0, down=0.10, hold=0.03, up=0.17):
    u = t - t0
    if u <= 0 or u >= down + hold + up:
        return 0.0
    return ease(u / down) if u < down else 1.0 if u < down + hold else 1 - ease((u - down - hold) / up)


# ================================================ what he feels ================================================
def feels(t):
    x = {}
    x['lid'] = keys(t, (0, 0.62), (0.9, 0.50), (1.9, 0.44), (2.75, 0.46), (3.05, 1.05), (3.5, 1.50), (4.6, 1.38), (5.6, 1.16), (7.4, 1.04), (9.0, 1.04), (10.4, 0.84), (12, 0.62))
    x['brow'] = keys(t, (0, 0.0), (1.9, -0.15), (2.8, -0.10), (3.4, 1.0), (4.8, 0.85), (6.4, 0.55), (8.6, 0.50), (10.6, 0.15), (12, 0.0))
    x['frown'] = keys(t, (0, 0.20), (2.0, 0.25), (2.85, 0.45), (3.3, 0.0), (10.0, 0.0), (12, 0.20))
    x['smile'] = keys(t, (0, 0.10), (2.0, 0.0), (4.4, 0.0), (5.8, 0.55), (7.3, 1.0), (8.8, 0.95), (10.4, 0.66), (12, 0.10))
    x['squeeze'] = keys(t, (0, 0.05), (4.8, 0.0), (6.2, 0.28), (7.4, 0.55), (8.8, 0.48), (10.5, 0.30), (12, 0.05))
    x['jaw'] = keys(t, (0, 0.0), (0.20, 0.0), (0.55, 0.52), (1.15, 0.46), (1.70, 0.0), (2.95, 0.0), (3.32, 0.86), (4.1, 0.70), (4.7, 0.34), (5.8, 0.16), (6.9, 0.62), (8.2, 0.55), (8.75, 0.06), (9.12, 0.62), (10.1, 0.50), (10.9, 0.0), (12, 0.0))
    x['pupil'] = keys(t, (0, 0.44), (2.9, 0.44), (3.5, 0.36), (5.0, 0.50), (8.0, 0.52), (10.0, 0.46), (12, 0.44))
    x['wet'] = keys(t, (0, 0.0), (4.6, 0.0), (6.6, 0.85), (7.4, 0.95), (8.2, 0.55), (10.4, 0.15), (12, 0.0))
    x['lookx'] = keys(t, (0, 0.10), (1.6, 0.16), (2.72, 0.16), (2.86, -0.62), (3.6, -0.60), (7.6, 0.55), (8.6, 0.68), (9.5, 0.66), (10.3, 0.20), (12, 0.10))
    x['looky'] = keys(t, (0, 0.34), (1.6, 0.46), (2.72, 0.46), (2.88, -0.30), (4.8, -0.52), (7.4, -0.30), (9.2, -0.20), (10.4, 0.18), (12, 0.34))
    for t0, k in ((1.05, 0.30), (6.42, 0.17), (9.62, 0.15)):
        q = blink(t, t0, k * 0.8, k * 0.35, k * 1.5)
        x['lid'] *= 1 - q
    x['tear'] = keys(t, (6.58, 0.0), (6.74, 0.04), (6.84, 0.055), (7.02, 0.12), (7.35, 0.19), (8.0, 0.38), (8.6, 0.62), (9.45, 1.0), (11.1, 2.0)) if 6.58 <= t < 11.1 else -1
    return x


def head(t):
    """turn (right), nod (down), lean; in art pixels at the tip of the nose. The rails shake him a little all the time"""
    turn = keys(t, (0, 1.5), (2.7, 2.5), (3.5, -9), (4.4, -9), (7.8, 10), (9.2, 11), (10.8, 3), (12, 1.5))
    nod = keys(t, (0, 4.0), (1.7, 7.5), (2.7, 7.0), (3.4, -4.0), (5.0, -5.5), (7.4, -3.0), (9.4, -0.5), (12, 4.0))
    lean = 1.3 * math.sin(TAU * t / 3) + 0.6 * math.sin(TAU * t / 1.2 + 1)
    laugh = keys(t, (6.7, 0), (7.1, 1), (8.0, 1), (8.6, 0)) if 6.7 < t < 8.6 else 0
    shake = 0.8 * math.sin(TAU * t * 2.0) * max(0, math.sin(TAU * t / 6)) + 0.8 * laugh * math.sin(TAU * t * 2.4)
    breath = 1.6 * math.sin(TAU * t / 4) + 2.2 * laugh * math.sin(TAU * t * 2.4 - 0.7)      # laughter comes from the chest: the shoulders go first
    breath += keys(t, (8.4, 0), (9.05, -3.0), (10.5, 3.4), (12, 0)) if t > 8.4 else 0      # one deep breath in, and a long sigh
    return turn, nod + shake, lean, breath


# ================================================ what he sees ================================================
def glow(t):
    """the thing outside: how bright, and where it is, -1 = left .. 1 = right"""
    k = keys(t, (2.45, 0), (3.3, 0.85), (5.2, 1.12), (7.4, 0.95), (9.6, 0.0)) if 2.45 < t < 9.6 else 0.0
    return k * (1 + 0.05 * math.sin(TAU * t * 1.5)), keys(t, (2.4, -1.25), (3.6, -0.85), (7.8, 0.80), (9.6, 1.35))


def lights(t):
    k, wx = glow(t)
    lamp = 1.0 + 0.05 * math.sin(TAU * t / 1.5) - 0.38 * min(1, k)
    L = [((-0.80, -0.42 + 0.05 * math.sin(TAU * t / 3), 0.42), LAMP * lamp), ((0.75, -0.30, 0.55), NIGHT * 1.5), ((0.10, -0.55, 0.80), NIGHT * 0.55)]
    for t0 in SWEEPS:                                                        # lamps along the line sweep over his face
        u = (t - t0) / 1.7
        if 0 < u < 1:
            L.append(((1.5 - 3.0 * u, -0.25, 0.55), np.array([0.95, 0.74, 0.50]) * math.sin(math.pi * u) ** 2 * 0.50))
    if k > 0:
        L.insert(0, ((0.85 * wx, -0.62, 0.78), WHALE * k))
    return L


@lru_cache(None)
def whale():
    """a small picture of it, swimming to the right: 280 x 140, white on black"""
    z = 4
    im = Image.new('L', (280 * z, 140 * z), 0)
    d = ImageDraw.Draw(im)
    up = px.curve([(26, 66), (60, 62), (110, 46), (170, 36), (222, 40), (254, 56), (262, 68)], 60)
    dn = px.curve([(262, 68), (250, 84), (214, 98), (166, 98), (110, 82), (60, 72), (26, 72)], 60)
    d.polygon([(a * z, b * z) for a, b in np.r_[up, dn]], fill=255)
    d.polygon([(a * z, b * z) for a, b in px.curve([(34, 66), (18, 48), (2, 40), (10, 58), (20, 70), (6, 84), (4, 100), (22, 88), (38, 74)], 50)], fill=255)
    d.polygon([(a * z, b * z) for a, b in px.curve([(196, 90), (184, 112), (160, 132), (166, 108), (174, 90)], 40)], fill=255)
    m = np.asarray(im.resize((280, 140), Image.LANCZOS), np.float32) / 255
    Y, X = np.mgrid[0:140, 0:280].astype(np.float32)
    mid = np.interp(X[0], [0, 26, 60, 110, 170, 222, 262, 280], [69, 69, 67, 64, 68, 69, 69, 69])[None, :]
    low = np.clip((Y - mid) / 24 + 0.42, 0, 1)                               # dark back, bright belly
    c = np.array([58, 104, 214.0]) + low[..., None] * np.array([112, 134, 41.0])
    n = px.vnoise(280, 140, 46, 5, 3)
    c = c + np.clip(n - 0.5, 0, 1)[..., None] * np.array([150, 30, 90.0])
    grooves = (Y > mid + 9) & (X > 150) & (np.sin((Y - 0.10 * X) * 1.25) > 0.45)
    c[grooves] *= 0.70
    inner = np.asarray(im.resize((280, 140), Image.LANCZOS).filter(ImageFilter.MinFilter(7)), np.float32) / 255
    c = c + np.clip(m - inner, 0, 1)[..., None] * np.array([110, 120, 60.0])       # its edge glows
    eye = np.hypot((X - 234) / 5.0, (Y - 70) / 3.6)
    c[eye < 1] = (10, 14, 50)
    c[np.hypot(X - 236, Y - 69) < 1.7] = (240, 252, 255)
    g = R(8)
    for _ in range(80):
        x, y = int(g.integers(30, 258)), int(g.integers(40, 96))
        c[y:y + 2, x:x + 2] = (232, 250, 255)
    return m, np.clip(c, 0, 255)


def mirrored(t, near=False):
    """what hangs in his eyes: the window with the night in it, the lamp, and the whale"""
    k, wx = glow(t)
    if k > 0:
        body, paint = whale()
        im = Image.fromarray((body * 255).astype(np.uint8))
        if not near:                                                         # from far away only a glow with the shape of a whale is left
            body, paint = np.asarray(im.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255 * 0.80, np.zeros(paint.shape) + np.array([128, 196, 252.0])
        halo = np.asarray(im.filter(ImageFilter.GaussianBlur(20)), np.float32) / 255
    trail = [(R(170 + i).uniform(2, 26), R(190 + i).uniform(-5, 5), R(210 + i).uniform(0, TAU)) for i in range(26)]
    stars = [(R(70 + i).uniform(-14, 14), R(90 + i).uniform(-13, 1), R(110 + i).uniform(0.4, 1)) for i in range(9)]

    def mirror(dx, dy):
        q = dy + 0.012 * dx * dx                                             # the ball bends straight lines
        pane = np.clip((15 - np.abs(dx + 0.04 * dy)) / 3, 0, 1) * np.clip(q + 15.5, 0, 1) * np.clip((9.0 - q) / 9, 0, 1)
        c = np.zeros(dx.shape + (3,), np.float32) + np.array([54, 88, 150.0]) + np.array([20, 70, 60.0]) * np.clip(1 - np.abs(q + 6 + 2.5 * np.sin(dx * 0.22 + TAU * t / LOOP)) / 5, 0, 1)[..., None]
        a = pane * (0.26 + 0.16 * min(1, k))
        for sx, sy, b in stars:
            m = (np.abs(dx - sx) + np.abs(q - sy) < 0.8)
            c[m], a[m] = (220, 236, 255), 0.75 * b
        w = np.hypot(dx + 11.5, dy + 9.0)
        m = np.clip(2.7 - w, 0, 1)
        c = c * (1 - m[..., None]) + np.array([255, 226, 170.0]) * m[..., None]
        a = np.maximum(a, m * 0.95)
        if k > 0:
            s = 9.6 - 0.7 * k                                                # so many of its pixels make one of his
            ang = 0.16 * math.sin(TAU * t / 4)
            x, y = dx - wx * 21, dy + 2.6 + 5.0 * wx * wx - 1.2 * math.sin(TAU * t / 3)
            x, y = x * math.cos(ang) + y * math.sin(ang), -x * math.sin(ang) + y * math.cos(ang)
            X, Y = (x * s + 140).astype(int), ((y + 0.7 * np.sin(x * 0.16 - TAU * t * 0.8)) * s + 70).astype(int)
            ok = (X >= 0) & (X < 280) & (Y >= 0) & (Y < 140)
            X, Y = np.clip(X, 0, 279), np.clip(Y, 0, 139)
            for tx, ty, ph in trail if near else ():                                         # what it leaves behind sparkles
                q_ = np.hypot(x + 8 + tx, y - ty - 0.12 * tx)
                m = np.clip(0.75 - q_, 0, 1) * 2 * (0.5 + 0.5 * math.sin(TAU * t * 1.5 + ph)) * min(1, k)
                c = c * (1 - m[..., None]) + np.array([214, 246, 255.0]) * m[..., None]
                a = np.maximum(a, np.clip(m, 0, 1))
            h_, b_ = halo[Y, X] * ok * min(1, k) * 0.85, body[Y, X] * ok * min(1, k * 1.2)
            c = c * (1 - h_[..., None]) + np.array([90, 200, 240.0]) * h_[..., None]
            a = np.maximum(a, h_ * 0.75)
            c = c * (1 - b_[..., None]) + paint[Y, X] * b_[..., None]
            a = np.maximum(a, b_ * 0.97)
        m = np.clip(1.7 - np.hypot(dx - 8.5, dy - 9.0), 0, 1)
        c = c * (1 - m[..., None]) + np.array([170, 210, 250.0]) * m[..., None]
        return c, np.maximum(a, m * 0.6)
    return mirror


# ================================================ the carriage behind him, the glass in front of him ================================================
@lru_cache(None)
def carriage():
    Y, X = np.mgrid[0:H, 0:W + 80].astype(np.float32)
    X = X - 40
    a = np.zeros(X.shape + (3,), np.float32) + np.array([30, 17, 24])
    a += (np.exp(-((X - 170) / 190) ** 2 - ((Y - 120) / 200) ** 2)[..., None] * np.array([92, 44, 22.0]))
    a += (np.exp(-((X - 880) / 130) ** 2 - ((Y - 150) / 170) ** 2)[..., None] * np.array([60, 28, 18.0]))
    for x in range(-20, W + 60, 118):
        a *= (1 - 0.34 * np.exp(-((X - x) / 7) ** 2))[..., None]
    a *= (1 - 0.40 * np.exp(-((Y - 300) / 9) ** 2))[..., None]
    a[Y > 306] *= 0.72
    n = px.vnoise(W + 80, H, 60, 3, 3) - 0.5
    return blur(a[..., 0], 5) + 6 * n, blur(a[..., 1], 5) + 3 * n, blur(a[..., 2], 5) + 3 * n


# from, until (seconds), how much, how fast it leaves the mouth: a calm breath, the gasp, three bursts of laughter, the sigh
BREATHS = ((0.50, 1.35, 0.85, 0.62), (3.30, 4.00, 0.95, 1.25), (7.02, 7.22, 0.60, 1.2), (7.42, 7.62, 0.62, 1.2), (7.84, 8.06, 0.55, 1.1), (9.10, 10.25, 1.10, 1.0))


@lru_cache(None)
def puffs():
    """every breath is many soft balls of mist: when it is born, how long it lives, its push, its size, its weight"""
    out = []
    for i, (a, b, k, v) in enumerate(BREATHS):
        g = R(700 + i)
        n = int(20 + 60 * (b - a))
        for j in range(n):
            u = (j + g.random()) / n
            out.append((a + (b - a) * u, g.uniform(1.7, 2.7), v * g.normal(-40, 260), v * g.uniform(-60, 150), g.uniform(0.75, 1.3), k * math.sin(math.pi * min(1, 0.12 + u * 0.95)) ** 0.7 / n, g.uniform(0, TAU)))
    return out


@lru_cache(None)
def curls():
    """noise without a seam: it scrolls by its own height once in every loop"""
    n = mist()[0]
    n = np.concatenate([n, n[::-1]], 0)
    return np.concatenate([n, n[:, ::-1]], 1)


def breathe(a, t):
    """it is cold in the carriage: his breath hangs in front of him, a little warmer towards the lamp, a little bluer towards the night"""
    D = np.zeros((H, W), np.float32)
    for t0, life, vx, vy, size, k, ph in puffs():
        u = (t - t0) % LOOP
        if u >= life:
            continue
        turn, nod, _, _ = head(t0)
        slow = (1 - math.exp(-2.6 * u)) / 2.6                                # the air stops it soon, then it only rises and drifts
        x = 498 + 0.9 * turn + 20 * math.sin(5 * ph) + vx * slow - 30 * u - 92 * u * u + 14 * math.sin(2.1 * u + ph) * u
        y = 412 + 0.6 * nod + vy * slow - 18 * u - 34 * u * u
        s = size * (13 + 92 * (1 - math.exp(-1.15 * u)))
        q = k * 165 * (20 / (20 + s)) ** 0.85 * min(1, 0.14 + u / 0.50) * (0.95 + 1.15 * min(1.0, max(0.0, (430 - x) / 190))) * (1 - u / life) ** 1.15
        m = int(2.2 * s) + 1
        i0, i1, j0, j1 = max(0, int(x) - m), min(W, int(x) + m), max(0, int(y) - m), min(H, int(y) + m)
        if i0 < i1 and j0 < j1:
            D[j0:j1, i0:i1] += q * np.exp(-(((np.arange(i0, i1) - x) / s) ** 2)[None, :] - (((np.arange(j0, j1) - y) / (0.80 * s)) ** 2)[:, None])
    if D.max() < 0.01:
        return a, None
    n = curls()
    hh, ww = n.shape
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    up = hh * t / LOOP
    c1 = n[(Y + int(up)) % hh, X]
    c2 = n[((Y * 2 + 110 * (c1 - 0.5)).astype(int) + int(2 * up)) % hh, (X * 1.6 + 130 * (c1 - 0.5)).astype(int) % ww]
    d = D * (0.30 + 1.9 * np.clip(c1 - 0.10, 0, 1) ** 1.3 * (0.45 + 0.9 * c2))          # curls and holes that rise with it
    d = blur(d.astype(np.float32), 2)
    k, wh = glow(t)
    side = np.clip(0.80 - (X - 180) / 760, 0.06, 0.94)[..., None]            # one soft change from the lamp's side to the night's side
    warm, cold = np.array([236, 208, 182.0]) * (0.92 - 0.22 * min(1, k)), np.array([186, 200, 222.0]) * (0.80 + 0.16 * min(1, k))
    col = (warm * side + cold * (1 - side)) * (0.90 + 0.20 * np.clip(blur(d, 14), 0, 1))[..., None]
    al = 0.60 * (1 - np.exp(-0.80 * d)) * min(1.0, max(0.0, D.max() / 0.10 - 0.1))      # the last trace fades, it does not switch off
    veil = np.clip(al * 1.05, 0, 1)[..., None]                                # what is behind mist loses its sharpness
    a = a * (1 - veil) + np.stack([blur(a[..., q].astype(np.float32), 3) for q in range(3)], -1) * veil
    al = np.clip(np.round(al * 26 + np.tile(BAYER, (H // 4, W // 4)) * 0.9) / 26, 0, 1)[..., None]
    return a * (1 - 0.80 * al) + col * al * 0.92, veil


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47)


def behind(t):
    """out of focus: a panelled wall, lamps that swing with the train"""
    k, _ = glow(t)
    j = int(round(20 * (0.5 + 0.12 * math.sin(TAU * t / 3)))) + 30
    a = np.stack([c[:, j:j + W] for c in carriage()], -1).copy()
    Y, X = V + EY, U + CX
    for x, y, r, c, q, ph in ((168, 104, 40, (255, 196, 110), 0.95, 0), (884, 132, 26, (255, 180, 100), 0.62, 1.3), (62, 192, 15, (255, 170, 96), 0.35, 2.2), (800, 214, 11, (255, 164, 90), 0.28, 3.0)):
        sw = math.sin(TAU * t / 3 + ph)
        x, y = x + 7 * sw, y - 1.4 * abs(sw)
        d = np.hypot(X - x, Y - y) / r
        q *= 1 - 0.28 * min(1, k) + 0.04 * math.sin(TAU * t / 1.5 + ph)
        m = np.clip((1.06 - d) / 0.30, 0, 1) ** 1.5 * (0.78 + 0.22 * np.clip(d, 0, 1) ** 4) * q
        a = a * (1 - m[..., None]) + np.array(c, float) * m[..., None]
        a += (np.exp(-(d / 2.3) ** 2) * 0.30 * q)[..., None] * np.array(c, float)
    for t0 in SWEEPS:                                                        # the same beam crosses the wall behind him
        u = (t - t0) / 1.7
        if 0 < u < 1:
            bx = W * (1.25 - 1.5 * u)
            a += (np.exp(-((X - bx + 0.35 * (Y - 200)) / 90) ** 2) * math.sin(math.pi * u) ** 2)[..., None] * np.array([74, 50, 28.0])
    a = a * (1 - 0.18 * min(1, k)) + np.array([4, 12, 20]) * k
    lv = np.floor(a / 9 + np.tile(BAYER, (H // 4, W // 4))[..., None] * 0.8 + 0.5) * 9
    return lv


@lru_cache(None)
def mist():
    return px.vnoise(W, H, 70, 14, 4), px.vnoise(W, H, 7, 15, 2)


def glass(a, t):
    """the window between him and us: faint streaks of the sky, and his breath when it is taken away"""
    k, wx = glow(t)
    X, Y = U + CX, V + EY
    for x0, wd, q in ((250, 60, 0.050), (345, 18, 0.036), (790, 90, 0.045)):
        d = (X - x0 + 0.42 * (Y - 270) - 60 * wx * min(1, k)) / wd
        a = a + (np.clip(1 - np.abs(d), 0, 1) ** 0.5 * q * (0.35 + 0.9 * k))[..., None] * np.array([90, 190, 230.0])
    b = keys(t, (3.55, 0), (4.5, 1), (5.4, 0.85), (7.6, 0)) if 3.55 < t < 7.6 else 0
    if b > 0:                                                                # his breath on the cold glass, low, beside the mouth
        n, f = mist()
        r = np.hypot((X - 520) / 215, (Y - 468) / 88)
        m = np.clip((1.05 * b + 0.30 * (n - 0.5) - r) * 2.6, 0, 1) * 0.46 * min(1, 1.6 * b)
        m = np.round(m * 14 + np.tile(BAYER, (H // 4, W // 4)) * 0.8) / 14 * (0.90 + 0.2 * f)
        a = a * (1 - m[..., None]) + (np.array([150, 176, 204.0]) * (0.45 + 0.40 * k)) * m[..., None]
    return a


# ================================================ one frame ================================================
YY, XX = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32)
XX, YY = (XX + 0.5) / 2, (YY + 0.5) / 2


def eye_at(t):
    """the eye: nothing but what it sees"""
    x = feels(t)
    him, m, deep = N.portrait(x, lights(t), np.zeros((H, W, 3), np.float32), mirrored(t, True), parts=True)
    turn, nod, lean, breath = head(t)
    u = (t - NEAR[0]) / (NEAR[1] - NEAR[0])
    z = 1.05 + 0.10 * ease(0.15 + 0.7 * u)                                   # we creep nearer
    im = Image.fromarray(np.clip(him, 0, 255).astype(np.uint8)).resize((W * 4, H * 4), Image.NEAREST)
    cx, cy = W / 2 - (turn - 1) * 1.5 - lean * 1.5, H / 2 - (nod + 4) * 2.0 - breath * 1.0
    w, h = W / z, H / z
    im = im.resize((W * 2, H * 2), Image.BILINEAR, box=((cx - w / 2) * 4, (cy - h / 2) * 4, (cx + w / 2) * 4, (cy + h / 2) * 4))
    return finish(np.asarray(im, np.float32) * vignette())


def finish(out):
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    s = im.resize((W // 2, H // 2), Image.BOX)
    b = np.clip(np.asarray(s, np.float32) - 168, 0, 255) * 0.9
    b = Image.fromarray(b.astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).resize(im.size, Image.BILINEAR)
    return Image.fromarray(np.clip(np.asarray(im, np.int16) + np.asarray(b, np.int16) * 0.55, 0, 255).astype(np.uint8))


def frame_at(t):
    t = t % LOOP
    if NEAR[0] <= t < NEAR[1]:
        return eye_at(t)
    him, m, deep = F.portrait(feels(t), lights(t), np.zeros((H, W, 3), np.float32), mirrored(t), parts=True)
    turn, nod, lean, breath = head(t)
    # what is nearer moves further: a relief can really turn its head
    d = blur(deep, 3)
    near = np.clip((d - 60) / 235, 0, 1)
    body = step(V, 120, 330)[..., None][..., 0]
    mx = (turn * near + lean * (1 - 0.6 * body)).astype(np.float32)
    my = (nod * near * (1 - 0.45 * body) + breath * (0.35 + 0.65 * body)).astype(np.float32)
    up = lambda q: np.asarray(Image.fromarray(q, 'F').resize((W * 2, H * 2), Image.BILINEAR))
    mx, my = up(mx), up(my)
    x, y = XX, YY
    for _ in range(3):                                                       # where did this pixel come from?
        i, j = np.clip((x * 2).astype(int), 0, W * 2 - 1), np.clip(np.abs(y * 2).astype(int), 0, H * 2 - 1)
        x, y = XX - mx[j, i], YY - my[j, i]
    i, j = np.clip(x.astype(int), 0, W - 1), np.clip(np.abs(y).astype(int), 0, H - 1)
    back = np.repeat(np.repeat(behind(t), 2, 0), 2, 1)
    out = np.where(m[j, i][..., None], him[j, i], back)
    small = out[::2, ::2]
    big = lambda q: np.repeat(np.repeat(q, 2, 0), 2, 1)
    misty, veil = breathe(small, t)
    fine = out - big(small)                                                  # the finest detail, which mist swallows
    out = np.clip(big(glass(misty, t)) + (fine if veil is None else fine * (1 - big(veil))), 0, 255) * vignette()
    return finish(out)


@lru_cache(None)
def vignette():
    d = np.hypot((XX / W - 0.5) / 0.64, (YY / H - 0.5) / 0.62)
    return (1 - 0.42 * np.clip(d - 0.5, 0, 1) ** 1.4)[..., None]


def frame(b):
    return frame_at(b / 2)


def _small(a):
    return frame_at(a[0]).resize((a[1], a[1] * 9 // 16), Image.LANCZOS)


if __name__ == '__main__':
    what, out = sys.argv[1], sys.argv[2]
    if what == 'still':
        frame_at(float(sys.argv[3])).save(out)
    elif what == 'sheet':
        from concurrent.futures import ProcessPoolExecutor
        ts = [float(v) for v in sys.argv[3].split(',')]
        c, w = int(sys.argv[4]) if len(sys.argv) > 4 else 4, float(sys.argv[5]) if len(sys.argv) > 5 else 640
        w = int(w * W) if w <= 1 else int(w)                                 # 0.25 is a quarter of the full width
        with ProcessPoolExecutor(4) as ex:
            I = list(ex.map(_small, [(t, w) for t in ts]))
        s = Image.new('RGB', (c * w, -(-len(I) // c) * (w * 9 // 16)))
        for n, im in enumerate(I):
            s.paste(im, (n % c * w, n // c * (w * 9 // 16)))
        s.save(out)
    elif what == 'webp':                                                     # from the finished film: passenger.py webp out.webp film.mp4 [width] [frames a second] [quality]
        import subprocess
        film, w, fps, q = sys.argv[3], *(int(v) for v in (sys.argv[4:] + ['1120', '15', '40'][len(sys.argv) - 4:])[:3])
        h = w * 9 // 16
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vf', f'fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, check=True).stdout
        n = len(raw) // (w * h * 3)
        I = [Image.frombytes('RGB', (w, h), raw[i * w * h * 3:(i + 1) * w * h * 3]) for i in range(n)]
        I = I[int(2.8 * fps):] + I[:int(2.8 * fps)]                              # a page opens on the moment he looks up
        when = [round(1000 * i / fps) for i in range(n + 1)]
        I[0].save(out, save_all=True, append_images=I[1:], duration=[b - a for a, b in zip(when, when[1:])], loop=0, quality=q, method=4, minimize_size=False, allow_mixed=False, kmin=0, kmax=1)
        print(out, n, 'frames', round(os.path.getsize(out) / 1e6, 1), 'MB')
    elif what == 'render':
        import stage
        stage.OW, stage.OH = W * 2, H * 2
        stage.render('passenger', BEATS, sys.argv[3] if len(sys.argv) > 3 else None, out, workers=4)
