"""What there is in the picture: clouds, islands, the train, its steam, the whale. Each is built once, with the direction every pixel faces, and lit later."""
import math
from functools import lru_cache
import numpy as np
from light import W, H, HZ, LOOP, Solid, pnoise, smooth
R = np.random.default_rng


# ================================================ clouds: thousands of balls on balls ================================================
class Heap:
    """a heap of balls seen from the front: keeps the nearest one at every pixel"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.z = np.full((h, w), -1e9, np.float32)
        self.n, self.up = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)

    def ball(self, x, y, z, r, big=None, mix=0.0, wrap=False):
        """big = (x, y, r) of the ball it sits on: its direction is mixed in, so that a tower has a light and a dark side as a whole"""
        for ox in ((-self.w, 0, self.w) if wrap else (0,)):
            xx = x + ox
            i0, i1, j0, j1 = max(0, int(xx - r)), min(self.w, int(xx + r) + 2), max(0, int(y - r)), min(self.h, int(y + r) + 2)
            if i0 >= i1 or j0 >= j1:
                continue
            Y, X = np.mgrid[j0:j1, i0:i1].astype(np.float32) + 0.5
            a, b = (X - xx) / r, (Y - y) / r
            q = 1 - a * a - b * b
            M = q > 0
            c = np.sqrt(np.clip(q, 0, 1))
            zz = z + c * r
            M &= zz > self.z[j0:j1, i0:i1]
            n = np.stack([a, b, c], -1)
            if big:
                g = np.stack([(X - big[0] - ox) / big[2], (Y - big[1]) / big[2], np.full_like(X, 0.45)], -1)
                n = n * (1 - mix) + g * mix
                n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
            self.z[j0:j1, i0:i1][M], self.n[j0:j1, i0:i1][M] = zz[M], n[M]


def tower(H_, x, base, w, h, g, wrap=False, fine=3.4):
    """one cumulus: a flat foot, heaped up into a head"""
    n = int(10 + w / 9)
    for i in range(n):
        u = g.uniform(-1, 1)
        top = h * (1 - abs(u) ** 1.7) * g.uniform(0.35, 1.0)
        k = g.random() ** 0.7
        r = (0.13 + 0.12 * g.random()) * min(w * 0.8, h * 1.3) * (1 - 0.35 * k) * (1 - 0.42 * abs(u))
        bx, by, bz = x + u * w * 0.5 * (1 - 0.45 * k), base - r * 0.3 - top * k, g.uniform(-10, 10) - 16 * k
        body = (x, base - h * 0.42, max(w, h) * 0.62)
        H_.ball(bx, by, bz, r, body, 0.55, wrap)
        for _ in range(int(7 + r * 0.9)):                                    # smaller heads grow out of the bigger ones, mostly upwards
            a, e = g.uniform(-math.pi, math.pi), g.uniform(0.1, 1.25)
            dx, dy, dz = math.cos(a) * math.cos(e), -abs(math.sin(a)) * math.cos(e) * 1.0 + 0.18 * g.uniform(-1, 1), math.sin(e)
            r2 = r * g.uniform(0.26, 0.46)
            cx, cy, cz = bx + dx * r * 0.92, by + dy * r * 0.92, bz + dz * r * 0.80
            H_.ball(cx, cy, cz, r2, (bx, by, r * 1.2), 0.50, wrap)
            if r2 > fine * 1.5:
                for _ in range(5):
                    a, e = g.uniform(-math.pi, math.pi), g.uniform(0.0, 1.2)
                    r3 = max(fine * 0.6, r2 * g.uniform(0.30, 0.50))
                    H_.ball(cx + math.cos(a) * math.cos(e) * r2 * 0.9, cy - abs(math.sin(a)) * math.cos(e) * r2 * 0.9, cz + math.sin(e) * r2 * 0.8, r3, (cx, cy, r2 * 1.2), 0.45, wrap)


def taper(H_, x, base, w, h, g):
    """both ends of a cloud run out in ever smaller puffs"""
    for side in (-1, 1):
        for i in range(16):
            f = i / 15
            r = 0.17 * min(w * 0.8, h * 1.3) * (1 - f) ** 1.2 + g.uniform(2.2, 3.8)
            cx, cy = x + side * w * (0.30 + 0.36 * f + g.uniform(-0.02, 0.02)), base - r * g.uniform(0.25, 0.75)
            H_.ball(cx, cy, -8 - 14 * f, r, None, 0, True)
            for _ in range(4):
                a = g.uniform(0, math.pi)
                H_.ball(cx + math.cos(a) * r * 0.85, cy - math.sin(a) * r * 0.8, -8 - 14 * f + r * 0.5, r * g.uniform(0.35, 0.6), None, 0, True)


def blur(a, r, wrap=False):
    """three running means are nearly a soft round blur"""
    for _ in range(3):
        for ax in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, 'wrap' if wrap and ax == 1 else 'edge'), axis=ax, dtype=np.float64)
            n = c.shape[ax]
            a = ((np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def soft_faces(z, M, wrap=False, sizes=((1, 0.55, 0.55), (4, 0.85, 0.60), (11, 1.25, 0.75))):
    """which way a heap of balls faces, seen with half closed eyes: creases between the balls melt, the big shape leads"""
    z = np.where(M, z, 0)
    low = z[M].min() if M.any() else 0
    z = np.where(M, z - low + 6, 0).astype(np.float32)
    out = np.zeros(z.shape + (3,), np.float32)
    for r, slope, weight in sizes:
        b = blur(z, r, wrap)
        gy, gx = np.gradient(b)
        n = np.stack([-gx * slope, -gy * slope, np.ones_like(gx)], -1)
        out += weight * n / np.linalg.norm(n, axis=-1, keepdims=True)
    return out / np.linalg.norm(out, axis=-1, keepdims=True)


def folds(z, M, wrap=False, r=5, deep=7.0):
    """-1 in the folds between two heads, +1 on top of them"""
    q = np.where(M, z, z[M].min() if M.any() else 0).astype(np.float32)
    w = blur(M.astype(np.float32), r, wrap) + 1e-3
    lo = np.where(M, z, 0).astype(np.float32)
    return np.clip((blur(q, 1, wrap) - blur(lo, r, wrap) / w) / deep, -1, 1) * M


@lru_cache(None)
def clouds(which):
    """two banks: 0 the giants on the horizon, 1 a lower row in front. Returns directions, mask, height 0..1, how it tears, its folds"""
    g = R((40, 26)[which])
    if which == 0:
        w, h, base = 900, 200, 196                                           # x is where they stand when the film begins
        TW = [(92, 190, 146), (205, 90, 52), (318, 110, 74), (378, 56, 26), (584, 170, 122), (668, 130, 70), (770, 160, 100), (860, 90, 40)]
    else:
        w, h, base = 900, 60, 54
        TW = [(40, 170, 13), (210, 110, 9), (330, 130, 11), (610, 190, 14), (770, 130, 10)]
    H_ = Heap(w, h)
    for x, tw, th in TW:
        tower(H_, x, base, tw, th, g, True, 3.0 if which == 0 else 2.0)
        taper(H_, x, base, tw, th, g)
        for _ in range(int(tw / (9 if which == 0 else 6))):                  # its flat foot runs out in flat rags
            u = g.uniform(-0.72, 0.72)
            H_.ball(x + u * tw, base - g.uniform(0, 4) - (1 - abs(u)) * 5, -34, g.uniform(3, 9) * (1.2 - abs(u)), None, 0, True)
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    wx, wy = 5.5 * (pnoise(w, h, 17, 140 + which, 1) - 0.5), 4 * (pnoise(w, h, 17, 150 + which, 1) - 0.5)       # no edge of a cloud is ever straight
    H_.z = H_.z[np.clip((Y + wy).astype(int), 0, h - 1), (X + wx).astype(int) % w]
    M = H_.z > -1e8
    foot = pnoise(w, h, 34, 40 + which, 3)
    M &= Y < base + 1 + 5 * (foot - 0.5)
    near = blur(M.astype(np.float32), 1, True)
    M &= near > 0.34                                                         # no crumbs
    return soft_faces(H_.z, M, True), M, np.clip((base - Y) / max(t[2] for t in TW), 0, 1).astype(np.float32), pnoise(w, h, 26, 90 + which, 4), folds(H_.z, M, True)


# ================================================ islands ================================================
@lru_cache(None)
def islands():
    """a row of rocky islands that repeats after 700 pixels. y = 0 is the water"""
    w, h = 700, 64
    S = Solid(0, -h, w, 0)
    g = R(8)
    n1, n2 = pnoise(w, h, 13, 3, 3), pnoise(w, h, 40, 4, 3)
    ridge = np.zeros(w)
    x = np.arange(w)
    for cx, hw, ht, sharp in ((92, 74, 34, 1.5), (128, 40, 20, 1.2), (338, 40, 22, 1.4), (520, 92, 42, 1.35), (566, 48, 28, 1.1), (634, 26, 25, 1.7), (652, 30, 11, 1.6), (612, 24, 7, 1.5)):
        ridge = np.maximum(ridge, ht * (1 - np.clip(np.abs(x - cx) / hw, 0, 1) ** sharp))
    ridge = np.where(ridge > 0, np.maximum(0, ridge + 6 * (n1[20] - 0.5) + 5 * (n1[41] - 0.5)), 0)
    top = -ridge[None, :]
    M = (S.Y > top) & (ridge[None, :] > 1.2)
    hgt = 9 * n1 + 14 * n2 + 0.25 * S.Y
    gy, gx = np.gradient(hgt)
    rock = np.array([128, 104, 116.0]) * (0.80 + 0.45 * n1[..., None])
    S.put(M, rock, np.clip(-gx * 0.9, -0.9, 0.9), np.clip(-gy * 0.9 - 0.15, -0.9, 0.9))
    green = M & (S.Y < top + 5 + 10 * n1) & (ridge[None, :] > 9)
    S.put(green, np.array([72, 128, 96.0]) * (0.75 + 0.5 * n1[..., None]), np.clip(-gx * 1.1, -0.9, 0.9), np.clip(-gy - 0.45, -0.9, 0.9))
    for i in range(230):                                                     # trees: small balls that follow the ridge
        cx = int(g.integers(4, w - 4))
        if ridge[cx] > 9 and not 505 < cx < 512:
            r = g.uniform(1.4, 3.4)
            S.ball(cx, -ridge[cx] + g.uniform(-1.5, 9) * min(1, ridge[cx] / 26), r, r * 1.05, np.array([58, 122, 92]) * g.uniform(0.75, 1.25))
    # a lighthouse on the first island, a village on the big one
    lx, ly = 40, -float(ridge[40])
    S.standing(lx, ly - 21, ly + 3, 2.6, 4.0, (238, 226, 220))
    S.box(lx - 4, ly - 16, lx + 4, ly - 12, (206, 62, 66)), S.box(lx - 4.5, ly - 7, lx + 4.5, ly - 3, (206, 62, 66))
    S.box(lx - 3, ly - 25, lx + 3, ly - 21, (255, 226, 150), glow=0.99), S.box(lx - 4, ly - 22, lx + 4, ly - 21, (90, 60, 80)), S.standing(lx, ly - 28, ly - 25, 0.8, 3.6, (180, 52, 62))
    for i in range(15):
        cx = 462 + i * 7.4 + g.uniform(-2, 2)
        cy = -float(np.interp(cx, x, ridge)) * g.uniform(0.10, 0.62) - 1
        ww, hh = g.uniform(2.6, 4.2), g.uniform(4, 6)
        S.box(cx - ww, cy - hh, cx + ww, cy, (232, 214, 200) if i % 3 else (214, 186, 170))
        S.put((np.abs(S.X - cx) < (S.Y - (cy - hh - 3.4)) * 1.35) & (S.Y > cy - hh - 3.4) & (S.Y < cy - hh + 0.5), (188, 74, 66), 0.0, -0.6)
        S.box(cx - 1.6, cy - hh * 0.72, cx - 0.2, cy - hh * 0.36, (255, 214, 120), glow=1.0)
        if i % 2:
            S.box(cx + 0.9, cy - hh * 0.72, cx + 2.2, cy - hh * 0.36, (255, 214, 120), glow=1.0)
    return S, (lx, ly - 23)


# ================================================ the train ================================================
BRASS, RED, GREEN, IRON, CREAM, WINE = (236, 184, 84), (198, 52, 52), (40, 96, 92), (62, 60, 78), (246, 226, 188), (152, 40, 62)
WHEELS = 9.6                                                                 # radius of the big ones
FRONT = 508                                                                  # where the buffers are in the picture
RAIL = 233                                                                   # and where the wheels touch the water


def wheel(S, x, y, r, a, col, spokes=10, heavy=True):
    X, Y = S.X - x, S.Y - y
    d, th = np.hypot(X, Y), np.arctan2(Y, X)
    S.put(d < r, (30, 26, 42), X / r * 0.3, Y / r * 0.3)
    S.put((d < r) & (d > r - 1.9), (150, 148, 166), X / r * 0.8, Y / r * 0.8)
    S.put((d < r - 1.4) & (d > r - 3.2) if r > 7 else (d < r - 1.4) & (d > r - 2.4), col, X / r * 0.6, Y / r * 0.6)
    s = np.abs(((th - a) * spokes / (2 * math.pi) + 0.5) % 1 - 0.5) * 2 * math.pi / spokes * d
    S.put((d < r - 2) & (s < 0.62), col, X / r * 0.4, Y / r * 0.4)
    S.put(d < (2.6 if r > 7 else 1.6), BRASS, X / 3, Y / 3)
    if heavy:                                                                # the counterweight
        S.put((d < r - 2) & (d > r - 5.2) & (np.abs((th - a + math.pi * 2.0) % (2 * math.pi) - math.pi) < 0.75), col, X / r * 0.5, Y / r * 0.5)


@lru_cache(64)
def engine(step):
    """the locomotive and its tender with the wheels turned by step/40 of a turn (one step for every frame). x = 0 are the buffers, y = 0 the water.
    The small wheels turn 1.5 or 1.75 times as fast: with 8 spokes they look the same again after every turn of the big ones"""
    a = step / 40 * 2 * math.pi
    S = Solid(-176, -62, 20, 1)
    # frame, tender
    S.box(-104, -17, 3, -11, IRON, ny=0.2)
    S.box(-168, -38, -118, -13, GREEN)
    S.box(-168, -38, -118, -36, BRASS, ny=-0.5), S.box(-165, -33, -121, -32, BRASS), S.box(-165, -17, -121, -16, BRASS), S.box(-165, -33, -164, -16, BRASS), S.box(-122, -33, -121, -16, BRASS)
    S.box(-168, -14, -112, -11, IRON)
    g = R(2)
    for i in range(46):
        S.ball(g.uniform(-164, -123), -38 - 5.5 * math.sin(math.pi * i / 46) * g.random() ** 0.5, g.uniform(1.8, 3.2), g.uniform(1.6, 2.6), np.array([46, 40, 56]) * g.uniform(0.8, 1.5))
    for x in (-158, -143, -128):
        wheel(S, x, -6.2, 6.2, a * 1.5, RED, 8, False)
    # boiler, smokebox, bands
    S.lying(-86, -20, -30, 11, GREEN), S.lying(-24, 1, -30, 11.6, (52, 50, 66))
    S.put((np.abs(S.X - 1.5) < 2.2) & (np.abs(S.Y + 30) < 10.4), (78, 76, 96), 0.55, (S.Y + 30) / 14)
    for x in (-80, -62, -44, -25):
        q = (S.Y + 30) / 11.4
        S.put((np.abs(S.X - x) < 1.1) & (np.abs(q) < 1), BRASS, 0, q * 0.96)
    # on top: chimney, bell, sand dome, steam dome, whistle
    S.standing(-11, -52, -40, 4.2, 5.2, (52, 50, 66)), S.box(-17, -54.5, -5, -51.5, BRASS, ny=-0.3), S.standing(-11, -42, -39.5, 5.4, 7.4, (52, 50, 66))
    S.ball(-32, -41, 6.4, 6.0, GREEN), S.box(-37, -41, -27, -39.5, BRASS)
    S.ball(-54, -41, 7.2, 8.0, BRASS), S.box(-61, -41, -47, -39.5, (190, 130, 60))
    S.box(-72, -46, -70.6, -40, BRASS), S.ball(-71.3, -46.5, 1.6, 1.4, BRASS)
    # cab
    S.box(-112, -49, -86, -14, GREEN), S.box(-112, -20, -86, -18.6, BRASS), S.box(-112, -28, -86, -27, BRASS)
    S.box(-106, -43, -97, -30, (255, 206, 120), glow=1.0), S.box(-94.5, -43, -89, -30, (255, 206, 120), glow=1.0)
    dark = (52, 30, 44)                                                      # the driver: shoulders, neck, head, a cap with its peak to the front, an arm on the sill
    S.box(-104.6, -33.2, -99.0, -30, dark), S.box(-103.8, -34.4, -99.8, -33, dark), S.box(-102.8, -36, -100.6, -34, dark)
    S.ball(-101.6, -37.0, 2.1, 2.2, dark), S.box(-103.9, -40.6, -99.6, -38.4, dark), S.box(-100, -39.4, -98.2, -38.4, dark), S.box(-100, -32, -97.2, -30.8, dark)
    q = np.clip((S.X + 99) / 17, -1, 1)
    S.put((np.abs(S.X + 99) < 17) & (S.Y > -53 + 2.6 * q * q) & (S.Y < -48.4 + 1.2 * q * q), (58, 54, 72), q * 0.3, -0.7)
    # running board, steps, cylinder, buffer beam, cowcatcher
    S.box(-88, -20.6, 2, -18.6, BRASS, ny=-0.4)
    S.lying(-23, -4, -13.5, 5.6, GREEN), S.box(-23, -17, -21.6, -9, BRASS), S.box(-5.4, -17, -4, -9, BRASS)
    # wheels and rods
    for x in (-18.5, -4.5):
        wheel(S, x, -5.4, 5.4, a * 1.75, RED, 8, False)
    wheel(S, -100, -6.4, 6.4, a * 1.5, RED, 8, False)
    X_ = (-80, -59.5, -39)
    for x in X_:
        wheel(S, x, -WHEELS, WHEELS, a, RED, 11)
    px, py = 4.6 * math.cos(a), 4.6 * math.sin(a)
    S.box(X_[0] + px - 2.2, -WHEELS + py - 1.4, X_[2] + px + 2.2, -WHEELS + py + 1.4, (176, 178, 196), ny=-0.35)
    S.box(X_[0] + px - 2.2, -WHEELS + py + 0.4, X_[2] + px + 2.2, -WHEELS + py + 1.5, (92, 90, 112), ny=0.4)
    ex = X_[1] + px + math.sqrt(38 ** 2 - (py + 4.0) ** 2) - 4                # the main rod goes to the crosshead
    t = np.clip((S.X - X_[1] - px) / (ex - X_[1] - px), 0, 1)
    S.put((S.X > X_[1] + px) & (S.X < ex) & (np.abs(S.Y - ((-WHEELS + py) * (1 - t) - 13.6 * t)) < 1.3), np.where((S.Y > (-WHEELS + py) * (1 - t) - 13.6 * t + 0.2)[..., None], np.array([98, 96, 118.0]), np.array([190, 192, 208.0])), 0, -0.35)
    S.box(ex - 2, -15.6, ex + 3, -11.6, (170, 170, 190)), S.box(ex, -14.2, -22, -13, (180, 182, 198))
    for x in X_:
        S.ball(x + px, -WHEELS + py, 2.0, 2.0, BRASS)
    S.box(2, -20, 5, -9, RED), S.ball(6.5, -15.5, 2.2, 2.8, (150, 148, 166))
    k = np.clip((S.Y + 10) / 9, 0, 1)
    S.put((S.X > 3) & (S.X < 5 + 9 * k) & (S.Y > -10) & (S.Y < -0.6) & (((S.X - 5 * k) % 3.2 < 1.9) | (S.Y > -2.4)), RED, 0.4, -0.2)
    # the lamp
    S.box(-1, -46, 2, -41, IRON), S.ball(2.4, -46.5, 4.0, 4.0, BRASS), S.put((np.hypot((S.X - 5.2) / 2.0, (S.Y + 46.5) / 3.0) < 1), (255, 246, 200), 0.6, 0, 1.0)
    S.edge((26, 16, 38))
    return S


COACH = 100


@lru_cache(None)
def coach(step, kind):
    """a passenger coach. kind picks who sits in it. x = 0 is its front end"""
    a = step / 40 * 2 * math.pi / 5
    S = Solid(-COACH - 2, -50, 4, 1)
    S.box(-96, -14, 0, -10, IRON)
    S.box(-98, -30, -1, -13, WINE), S.box(-98, -41, -1, -26, CREAM)
    S.box(-98, -27.4, -1, -25.8, BRASS), S.box(-98, -15.2, -1, -14, BRASS)
    q = np.clip((S.X + 49.5) / 51, -1, 1)
    top = -46.6 + 1.6 * np.abs(q) ** 6
    S.put((np.abs(S.X + 49.5) < 50.5) & (S.Y > top) & (S.Y < -40), (74, 66, 92), q ** 9 * 0.6, -0.86 + (S.Y - top) / 7)
    for x in (-82, -60, -38, -16):
        S.box(x - 3, -48.4, x + 3, -46, (96, 86, 112), ny=-0.4)
    g = R(60 + kind)
    for i in range(7):
        x0 = -92.5 + i * 12.9
        S.box(x0 - 1.2, -39.4, x0 + 10.2, -27.4, WINE)
        S.box(x0, -38.4, x0 + 9, -28.4, (255, 208, 122), glow=1.0)
        S.box(x0, -38.4, x0 + 9, -36.8, (255, 232, 168), glow=1.0)
        if g.random() < 0.72:                                                # somebody sits there
            cx, hh = x0 + g.uniform(3, 6), g.uniform(3.6, 5.4)
            S.box(cx - 2.4, -28.4 - hh * 0.45, cx + 2.4, -28.4, (74, 38, 52), glow=0.12)
            S.box(cx - 1.1, -28.4 - hh, cx + 1.1, -28.4, (74, 38, 52), glow=0.12)      # a neck
            S.ball(cx, -28.4 - hh, 1.9, 2.1, (74, 38, 52), 0.12)
        S.box(x0, -28.9, x0 + 9, -28.2, (150, 80, 60))
    for x in (-86, -73, -26, -13):
        wheel(S, x, -5.2, 5.2, a, (112, 104, 130), 5, False)
    S.box(-90, -11, -69, -8, IRON), S.box(-30, -11, -9, -8, IRON)
    S.box(-1, -18, 4, -14, IRON)
    S.edge((26, 16, 38))
    return S


# ================================================ the whale made of starlight ================================================
WL, WH = 280, 128                                                            # its canvas; the nose is on the right


@lru_cache(None)
def whale():
    """painted straight; it is bent while it swims. Returns height, mask, kind (0 back, 1 belly, 2 eye), s along the body, fins as a separate piece"""
    Y, X = np.mgrid[0:WH, 0:WL].astype(np.float32) + 0.5
    s = (264 - X) / 206                                                      # 0 = nose, 1 = where the flukes begin
    y = Y - 62
    u = np.clip(s, 0, 1)
    up = np.interp(u, [0, 0.015, 0.05, 0.12, 0.24, 0.40, 0.58, 0.74, 0.88, 1.0], [0, 5, 10, 15, 19.5, 21.5, 18.5, 12.5, 6.8, 3.4])
    dn = np.interp(u, [0, 0.015, 0.05, 0.12, 0.24, 0.36, 0.50, 0.66, 0.82, 1.0], [0, 6, 13, 20, 25.5, 26, 20, 11.5, 5.4, 3.0])
    k = np.ones(9) / 9
    up, dn = (np.apply_along_axis(lambda r: np.convolve(np.pad(r, 4, 'edge'), k, 'valid'), 1, q) for q in (up, dn))
    M = (s > 0) & (s < 1.03) & (y > -up) & (y < dn)
    q = np.where(y < 0, y / np.maximum(up, 0.1), y / np.maximum(dn, 0.1))
    hgt = np.sqrt(np.clip(1 - q * q, 0, 1)) * np.minimum(up, dn)
    jaw = 4.5 + 13 * np.clip(1 - u / 0.24, 0, 1) ** 1.2 * -0.5 + 7 * smooth(u / 0.26)      # the line of the mouth
    belly = M & (y > np.where(u < 0.26, jaw, 11.5 - 26 * np.clip(u - 0.42, 0, 1)))
    groove = belly & (u < 0.56) & (np.sin((y - 2.0 * u) * 1.9) > 0.45)
    mouth = M & (np.abs(y - jaw) < 0.9) & (u > 0.012) & (u < 0.25)
    kind = np.zeros(M.shape, np.int8)
    kind[belly], kind[groove], kind[mouth] = 1, 2, 2
    M2 = M
    ex, ey = 264 - 206 * 0.205, 62 + 6.0
    eye = np.hypot((X - ex) / 3.4, (Y - ey) / 2.3)
    kind[(eye < 1.45) & (eye > 1.0) & (Y < ey + 0.6) & M] = 5                # the lid
    kind[(eye < 1.0) & M] = 3
    kind[(np.hypot(X - ex - 0.9, Y - ey + 0.7) < 0.95) & M] = 4
    return hgt, M2, kind, u, np.where(M, q, -0.6)


def leaf(P, r):
    """a tapering blade (fluke or flipper) round a curved middle line: mask and how far across, on the whale's canvas"""
    Y, X = np.mgrid[0:WH, 0:WL].astype(np.float32) + 0.5
    best, across, t_ = np.full(X.shape, 1e9, np.float32), np.zeros(X.shape, np.float32), np.zeros(X.shape, np.float32)
    P = np.asarray(P, float)
    n = len(P)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = P[i], P[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L_ = dx * dx + dy * dy + 1e-6
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L_, 0, 1)
        rr = r[i] + (r[i + 1] - r[i]) * t
        d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy) / np.maximum(rr, 0.05)
        m = d < best
        best[m], across[m], t_[m] = d[m], (np.sign((X - x0) * dy - (Y - y0) * dx) * d)[m], ((i + t) / (n - 1))[m]
    return best < 1, across, t_


# ================================================ paper lanterns, gulls ================================================
@lru_cache(None)
def lantern(size, hue):
    """a paper light that floats on a little raft. y = 0 is the water"""
    w, h = (4, 7) if size == 0 else (6, 11) if size == 1 else (9, 16)
    S = Solid(-w - 4, -h - 5, w + 5, 1)
    paper = np.array(((255, 178, 84), (255, 140, 104), (255, 206, 120))[hue], float)
    S.box(-w - 1.5, -2.2, w + 1.5, 0, (120, 74, 62), ny=-0.3)
    q = S.X / w
    v = np.clip((-S.Y) / h, 0, 1)
    M = (np.abs(S.X) < w * (0.86 + 0.14 * v)) & (S.Y > -h - 2) & (S.Y < -2)
    hot = np.exp(-((S.Y + 2 + h * 0.34) / (h * 0.40)) ** 2 - (S.X / (w * 0.8)) ** 2)[..., None]
    S.put(M, paper * (0.86 + 0.14 * hot) + (np.array([255, 250, 214.0]) - paper) * hot * 0.85, q * 0.8, 0, 1.0)
    for x in ((-0.5,) if size == 0 else (-w * 0.36, w * 0.36)):
        S.put(M & (np.abs(S.X - x) < 0.5), paper * 0.80, q * 0.8, 0, 0.9)
    S.box(-w - 0.5, -h - 3, w + 0.5, -h - 1.6, (150, 92, 70), ny=-0.4)
    return S


LANTERNS = [(260, 0.30, 0, 0), (610, 0.52, 1, 1), (1180, 0.38, 0, 2), (1490, 0.80, 2, 0), (1905, 0.33, 0, 1), (2130, 0.60, 1, 0), (2600, 0.44, 1, 2), (2890, 0.29, 0, 0), (3110, 0.72, 2, 1), (3560, 0.36, 0, 2), (3840, 0.55, 1, 0), (4330, 0.42, 0, 1)]


@lru_cache(None)
def gull(k, size=1.0):
    """a gull far away, wing beat k = 0..7"""
    import px
    A = px.Art(-9, -7, 9, 7)
    a = math.sin(k / 8 * 2 * math.pi)
    P = px.curve([(-8, 1.4 - 5.0 * a), (-4.4, -1.6 - 2.4 * a), (-1.2, -0.2), (1.2, -0.2), (4.4, -1.6 - 2.4 * a), (8, 1.4 - 5.0 * a)], 30)
    P = P * size
    t = np.abs(np.linspace(-1, 1, len(P)))
    A.tube(P, 0.95 - 0.45 * t, np.array([(255, 255, 255)] * 2, np.uint8))
    A.tube([(-2.4 * size, 0.9), (0, 0.6), (3.4 * size, 0.3)], [0.5, 1.15, 0.6], np.array([(255, 255, 255)] * 2, np.uint8))      # body and head
    return A.a > 100
