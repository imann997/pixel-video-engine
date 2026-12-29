"""WHY DOES A MOSQUITO BITE ITCH?   36 s, 72 beats at 120 BPM, loops.
0 lands and bites | 5 flash inside | 8 rewind | 9 the sheath | 14 six tools | 20 sawing in | 24 hunting | 28 hits blood, platelets rush in
32 her spit stops them | 36 drinking | 40 outside: she fills up | 44 she leaves, the spit stays | 48 guard cells | 52 they burst
56 leak, swelling, nerve | 60 scratching | 66 outside: the answer | 69 days later | 70 she is back"""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import stage as S
from stage import Shot, seg, ease, eout, ein, back, lerp, keys, label, clock, clamp, big
import px, tissue as T, outside as O, needles as N, hand as HA
from mosquito import mosquito, needles_top

BEATS = 72
GREEN, GOLD, PINK, YEL, SKY = (128, 246, 184), (255, 214, 110), (255, 132, 214), (255, 236, 120), (150, 222, 255)
R = np.random.default_rng


# ------------------------------------------------ prepared pictures ------------------------------------------------
@lru_cache(None)
def pic(name):
    if name == 'skin':
        return np.asarray(T.load())
    if name == 'garden':
        return big(O.cached('garden', O.garden).convert('RGB'))
    if name == 'air':                                     # the same garden, far out of focus and dark: the air above the skin
        g = O.cached('garden', O.garden).convert('RGB').filter(ImageFilter.GaussianBlur(26))
        a = np.asarray(g, float) * np.array([0.20, 0.24, 0.40]) + np.array([8, 10, 26])
        a = np.floor(a / 3) * 3
        return big(Image.fromarray(a.astype(np.uint8)))
    if name.startswith('claw'):                           # 13 positions of one scratch
        return big(O.cached(name, lambda: HA.claw(int(name[4:]) / 12)))
    if name == 'nail':
        return big(O.cached(name, HA.fingertip))
    if name.startswith('arm'):
        i = int(name[3:])
        return big(O.cached(name, lambda: O.arm(i / 12, i / 12)))


@lru_cache(None)
def rbc(a, tilt, far):
    pal = px.ramp((150, 22, 42), 8, sh=(66, 4, 36), hi=(214, 96, 92)) if far else None
    return big(T.rbc(a * math.pi / 24, (0.95, 0.72, 0.45)[tilt], 8.4 if not far else 7.6, pal))


@lru_cache(None)
def mastpic(i, lv):
    return big(T.mast(T.MASTS[i][2], i, lv / 6))


@lru_cache(None)
def dot(kind, r2):
    """small round thing, radius r2/2 art pixels"""
    base, hi, sh = {'spit': ((86, 220, 160), (236, 255, 220), (12, 96, 100)), 'hist': ((240, 92, 190), (255, 232, 250), (110, 14, 110)),
                    'plasma': ((250, 176, 116), (255, 246, 214), (186, 74, 70)), 'water': ((150, 214, 246), (255, 255, 255), (50, 90, 170)),
                    'zap': ((255, 246, 170), (255, 255, 255), (255, 200, 80)), 'dead': ((150, 176, 150), (220, 240, 210), (60, 80, 96))}[kind]
    r = r2 / 2
    A = px.Art(-r - 2, -r - 2, r + 2, r + 2)
    A.ball(0, 0, r, r, px.ramp(base, 6, sh=sh, hi=hi), amb=0.36, spec=0.10 if r > 1.6 else 0)
    A.outline(tuple(int(c * 0.55) for c in sh))
    return big(A.image())


@lru_cache(None)
def platelet(i, dead):
    A = px.Art(-10, -10, 10, 10)
    pal = px.ramp((158, 178, 150) if dead else (252, 204, 112), 7, sh=(60, 70, 96) if dead else (170, 84, 60), hi=(255, 255, 226))
    r = R(i)
    if not dead:
        for k in range(7):
            a = k * 0.9 + r.uniform(0, 0.5)
            A.line([(0, 0), (8 * math.cos(a), 8 * math.sin(a))], (255, 226, 160), 0.7)
    A.ball(0, 0, 4.6, 4.0, pal, rot=r.uniform(0, 3))
    A.outline((90, 34, 44))
    return big(A.image())


# ------------------------------------------------ what is going on at beat b ------------------------------------------------
TIP = (14.0, 212.0)


def tip(b):
    """where the needle's point is (None = not in the skin)"""
    if b < 20 or b > 45.4:
        return None
    x, y = keys(b, (20.0, (0, -6)), (20.9, (0, 3)), (21.4, (0, 24)), (21.9, (0, 27)), (22.4, (0, 46)), (22.9, (0, 49)), (23.8, (0, 84)), (24.0, (0, 84)),
                (24.8, (-52, 126)), (25.0, (-52, 126)), (25.8, (48, 132)), (26.1, (48, 132)), (26.9, (-30, 158)), (27.2, (-30, 158)), (27.75, (6, 172)), (28.02, TIP),
                (44.0, TIP), (44.5, (4, 150)), (45.4, (0, -14)))
    if 28 < b < 44:
        x, y = x + 1.6 * math.sin(b * 1.7), y + 1.3 * math.sin(b * 2.3)
    return x, y


def needle_path(b):
    t = tip(b)
    if t is None:
        return None
    x, y = t
    if y < 70:
        return np.array([(24, -330), (12, -165)] + [(x * u, lerp(-20, y, u)) for u in np.linspace(0, 1, 10)])
    bend = x * 0.10
    return px.curve([(24, -330), (12, -165), (0, 0), (bend, y * 0.42), (x * 0.52, y * 0.76), (x, y)], 40)


def swell(b):
    return keys(b, (53, 0.0), (56, 16.0), (60, 46.0), (65, 64.0))


def nail_x(b):
    return 78 * math.sin((b - 60.5) * math.pi) * eout(seg(b, 62, 62.5)) * (1 - ein(seg(b, 65.5, 66)))


def bend(b):
    """how the skin moves: dent under the sheath, swelling, dragging nail, the vessel's own pulse"""
    dent = keys(b, (9.6, 0.0), (10.6, 4.0), (20.0, 4.0), (20.9, 11.0), (21.15, 3.0), (44.4, 3.0), (45.0, -5.0), (45.6, 0.0))
    up = swell(b)
    drag = 0.0
    if 62 <= b < 66:
        nx = nail_x(b)
        drag = 15 * math.cos((b - 60.5) * math.pi) * eout(seg(b, 62.2, 62.8)) * (1 - seg(b, 65.4, 66))
    beat = math.exp(-((b % 1) / 0.22)) * 1.5

    def f(X, Y):
        deep = np.clip(1 - np.maximum(Y, 0) / 200, 0, 1)
        deep = deep * deep * (3 - 2 * deep)
        dy = dent * np.exp(-(X / 34) ** 2) * np.clip(1 - np.maximum(Y, 0) / 110, 0, 1)
        dy = dy - up * np.exp(-(np.abs(X - 4) / 128) ** 2.4) * deep
        dx = np.zeros_like(X)
        if drag:
            g = np.exp(-((X - nx) / 80) ** 2) * deep
            dx = drag * g
            dy = dy + 9 * np.exp(-((X - nx) / 26) ** 2) * np.clip(1 - np.maximum(Y, 0) / 90, 0, 1)
        vy = 222 + 0 * X
        dy = dy + beat * np.tanh((Y - vy) / 18) * np.exp(-((Y - vy) / 52) ** 2)
        return dx, dy
    return f


_r = R(21)
CELLS = [(s, q, _r.integers(48), _r.integers(3), _r.uniform(-1.2, 1.2), _r.uniform(0.9, 1.1), _r.random() < 0.42)
         for s, q in zip((np.arange(120) * 5.6 + _r.uniform(-3, 3, 120)), np.clip(_r.uniform(-1.05, 1.05, 120), -0.98, 0.98))]
VL = T.length(T.VES)


def flow(b):
    """distance the blood has travelled: a push on every beat"""
    return 46 * b + 46 * 0.6 / (2 * math.pi) * (1 - math.cos(2 * math.pi * b))


def blood(sh, b, far):
    fl = flow(b)
    for (s0, q, a, ti, spin, sp, fr) in CELLS:
        if fr != far:
            continue
        s = (s0 + fl * sp * (1.10 - 0.42 * q * q)) % VL
        p, d = T.path_at(T.VES, s)
        lane = q * (T.LR - 8.0) + 1.2 * math.sin(b * 1.3 + s0)
        x, y = p[0] - d[1] * lane, p[1] + d[0] * lane
        if abs(x - sh.cx) > 180 / sh.z + 14:
            continue
        sh.sprite(rbc(int(a + spin * b * 5) % 48, ti, far), x, y)


def stream(sh, b, b0, b1):
    """cells pulled into the straw"""
    k0 = int((b - 1.0) * 10)
    for k in range(k0, int(b * 10) + 1):
        bb = k / 10
        if not b0 <= bb < b1 or not 0 <= b - bb < 1.0:
            continue
        g = R(k)
        u = b - bb
        side = -1 if g.random() < 0.72 else 1
        p, d = T.path_at(T.VES, np.argmin(abs(T.VES[:, 0] - (TIP[0] + side * g.uniform(66, 120)))) * VL / (len(T.VES) - 1))
        lane = g.uniform(-14, 14)
        sx, sy = p[0], p[1] + lane
        w = u ** 1.7
        x = lerp(sx, TIP[0], w)
        y = lerp(sy, TIP[1] + 7, w) + 5 * math.sin(math.pi * w) * g.uniform(-1, 1)
        sh.sprite(rbc(int(g.integers(48) + u * 14) % 48, int(g.integers(3)), False), x, y)


SPOTS = [(-52, 126), (48, 132), (-30, 158), (4, 178), (10, 150), (-6, 108)]
_r = R(5)
LEFT = [(SPOTS[i % 6][0] + _r.normal(0, 11), SPOTS[i % 6][1] + _r.normal(0, 9), 24.7 + (i % 6) * 0.55 + _r.uniform(0, 0.7), int(_r.integers(4, 10)), _r.uniform(0, 6.3)) for i in range(46)]


def leftover(sh, b, f):
    """drops of her spit left along the path"""
    fade = 1 - seg(b, 60, 64)
    for (x, y, t0, r2, ph) in LEFT:
        if b < t0 or fade <= 0:
            continue
        k = back(seg(b, t0, t0 + 0.6))
        rr = max(2, int(r2 * k * fade + 0.5))
        dx, dy = f(np.array([[x]]), np.array([[y]]))
        sh.sprite(dot('spit', rr), x + dx[0, 0] + 1.5 * math.sin(b * 0.9 + ph), y + dy[0, 0] + 1.5 * math.cos(b * 0.7 + ph))


def platelets(sh, b):
    """they rush to plug the hole, then her spit makes them let go"""
    if not 28.4 < b < 37:
        return
    for i in range(40):
        g = R(100 + i)
        t0 = 28.5 + i * 0.065
        ang, rad = g.uniform(-0.25, math.pi + 0.25), g.uniform(12, 27)
        tx, ty = TIP[0] - 2 + rad * math.cos(ang) * 1.15, 196 - 3 + rad * math.sin(ang) * 0.62
        sx, sy = TIP[0] - g.uniform(150, 250), 212 + g.uniform(-15, 15)
        if b < t0:
            continue
        k = eout(seg(b, t0, t0 + 1.5))
        x, y = lerp(sx, tx, k), lerp(sy, ty, k) - 6 * math.sin(math.pi * k)
        off = 32.6 + (rad - 12) / 15 * 0.5 + g.uniform(0, 0.9)
        dead = b > off
        if dead:
            u = b - off
            x += 26 * u + 40 * u * u
            y += (212 + g.uniform(-12, 12) - y) * eout(u / 1.6)
        else:
            x += 0.7 * math.sin(b * 7 + i)
        sh.sprite(platelet(i % 9, dead), x, y)


def spit_cloud(sh, b, b0=32.0, b1=35.4):
    if not b0 < b < b1 + 2:
        return
    sh.glow(TIP[0] + 8, TIP[1] + 2, 60, (30, 130, 90), min(1, (b - b0) * 1.4) * (1 - seg(b, b1, b1 + 1.6)) * 0.8)
    for i in range(110):
        g = R(300 + i)
        t0 = b0 + i / 110 * (b1 - b0)
        u = b - t0
        if not 0 < u < 1.7:
            continue
        a, v = g.uniform(-0.9, 2.6), g.uniform(16, 44)
        k = eout(u / 1.5)
        x = TIP[0] + v * k * math.cos(a) + 34 * u * u
        y = np.clip(TIP[1] + 4 + v * k * math.sin(a) * 0.6, 195, 233 + 4)
        sh.sprite(dot('spit', max(2, int(g.uniform(5, 11) * (1 - u / 1.9)))), x, float(y))


BURST = [52.0, 52.5, 53.0, 53.5, 54.0, 54.5]


def masts(sh, b, f):
    for i, (x, y, r) in enumerate(T.MASTS):
        dx, dy = f(np.array([[float(x)]]), np.array([[float(y)]]))
        x, y = x + dx[0, 0], y + dy[0, 0]
        wake = seg(b, 48 + i * 0.3, 49 + i * 0.3) * (1 - seg(b, BURST[i], BURST[i] + 0.3))
        shake = wake * seg(b, 50.0, BURST[i]) * 1.6
        x += 1.2 * math.sin(b * 0.8 + i) + shake * math.sin(b * 41 + i)
        y += 1.0 * math.cos(b * 0.7 + 2 * i)
        lv = 0
        if b >= BURST[i]:
            lv = min(4, 1 + int((b - BURST[i]) * 3))
        if b >= 62.5:
            lv = min(6, 5 + int((b - 62.5) / 1.5))
        if wake > 0 or 0 <= b - BURST[i] < 0.6:
            sh.glow(x, y, 34 + 8 * math.sin(b * 6.28), (120, 50, 150), max(wake * 0.7, (1 - (b - BURST[i]) / 0.6) if b >= BURST[i] else 0))
        im = mastpic(i, lv)
        if 0 <= b - BURST[i] < 0.5:
            k = 1 + 0.28 * math.sin(math.pi * (b - BURST[i]) / 0.5)
            im = im.resize((int(im.width * k), int(im.height * k)), Image.NEAREST)
        sh.sprite(im, x, y)


def histamine(sh, b, f):
    for i, (x, y, r) in enumerate(T.MASTS):
        for wave, (t0, n, life) in enumerate(((BURST[i], 34, 6.5), (62.5 + (i % 3) * 0.5, 26, 3.6), (64 + (i % 3) * 0.5, 22, 3.0))):
            u = b - t0
            if not 0 < u < life:
                continue
            for j in range(n):
                g = R(1000 * wave + 50 * i + j)
                a = j / n * 6.283 + g.uniform(-0.2, 0.2)
                d = r * 0.8 + g.uniform(18, 100) * eout(u / (life * 0.6))
                xx, yy = x + d * math.cos(a), y + d * math.sin(a) * 0.72 - 3 * u
                if yy > 184 or yy < 70:
                    yy = clamp(yy, 72 + (j % 5) * 3, 180 - (j % 4) * 3)
                dx, dy = f(np.array([[xx]]), np.array([[yy]]))
                rr = int(g.uniform(5, 11.5) * (1 - seg(u, life * 0.7, life)) + 0.5)
                if rr >= 2:
                    sh.sprite(dot('hist', rr), xx + dx[0, 0] + 1.4 * math.sin(b * 2 + j), yy + dy[0, 0])


def leak(sh, b, f):
    """water from the blood seeps out through loosened walls: this is the swelling"""
    for i in range(150):
        g = R(5000 + i)
        t0 = 55.6 + i * 0.066
        u = b - t0
        if not 0 < u < 2.6 or t0 > 65:
            continue
        if i % 3:
            x0, y0 = g.uniform(-120, 130), 0
            y0 = float(np.interp(x0, T.VES[:, 0], T.VES[:, 1])) - 27
            x1, y1 = x0 + g.uniform(-26, 26), y0 - g.uniform(30, 100)
        else:
            c = T.CAPS[1 + i % 2]
            x0, y0 = c[int(g.integers(12, len(c) - 12))]
            x1, y1 = x0 + g.choice([-1, 1]) * g.uniform(16, 50), y0 + g.uniform(-8, 24)
        k = eout(u / 2.4)
        xx, yy = lerp(x0, x1, k), lerp(y0, y1, k)
        dx, dy = f(np.array([[xx]]), np.array([[yy]]))
        rr = int(g.uniform(7, 13) * min(1, u * 4) * (1 - seg(u, 1.7, 2.6)) + 0.5)
        if rr >= 2:
            sh.sprite(dot('plasma', rr), xx + dx[0, 0], yy + dy[0, 0])


def zaps(sh, b, f):
    """itch signals racing down the nerve"""
    paths = [(T.NERVE_B[0][::-1], 57.0), (T.NERVE_B[1][::-1], 57.25), (T.NERVE[::-1], 57.5)]
    main = T.NERVE[::-1]
    ends = {0: 150, 1: 196, 2: 84}
    for pi, (P, b0) in enumerate(paths):
        rate = 0.5 if b >= 60 else 1.0
        n0 = int((b - b0) / rate)
        for n in range(max(0, n0 - 5), n0 + 1):
            t0 = b0 + n * rate
            if t0 > 65.6 or b < b0:
                continue
            s = (b - t0) * 190
            L1 = T.length(P)
            if s < L1:
                q, _ = T.path_at(P, s)
            elif pi < 2:                                  # joins the main nerve
                j = int(np.argmin(np.hypot(*(main - P[-1]).T)))
                s2 = s - L1 + T.length(main[:j + 1])
                if s2 >= T.length(main):
                    continue
                q, _ = T.path_at(main, s2)
            else:
                continue
            x, y = float(q[0]), float(q[1])
            if 180 < y < 252 and -90 < x < 20:            # behind the vessel
                continue
            dx, dy = f(np.array([[x]]), np.array([[y]]))
            sh.glow(x + dx[0, 0], y + dy[0, 0], 24, (200, 160, 60), 0.9)
            sh.sprite(dot('zap', 12), x + dx[0, 0], y + dy[0, 0])


# ------------------------------------------------ shots ------------------------------------------------
def inside(b, cx, cy, z, air=True):
    sh = Shot(cx, cy, z, (12, 14, 34))
    if air:
        sh.put(pic('air'), cx * 0.7 - 280, cy * 0.7 - 560)
    f = bend(b)
    sh.warp(pic('skin'), T.X0, T.Y0, f)
    k = seg(b, 53, 60)
    sh.tint(4, 92, 190, 150, (255, 70, 70), 0.42 * k)
    if cy + 320 / z > 170:
        blood(sh, b, True)
    leftover(sh, b, f)
    masts(sh, b, f)
    P = needle_path(b)
    drink = seg(b, 36, 36.4) * (1 - seg(b, 43.6, 44))
    if P is not None:
        spit = 1.0 if 24.4 < b < 35.6 else 0
        sh.art(N.bundle(P, b, saw=seg(b, 20.8, 21) * (1 - seg(b, 24, 24.4)), drink=drink, spit=spit))
        if P[-1][1] > 184:                                # a torn rim where it goes through the vessel wall
            for s in (-1, 1):
                sh.sprite(dot('plasma', 7), 9 + s * 8, 186 + abs(s))
    platelets(sh, b)
    if cy + 320 / z > 170:
        blood(sh, b, False)
    spit_cloud(sh, b)
    stream(sh, b, 36, 43.7)
    if b > 45 and b < 47.4:                               # the hole closes
        r2 = int(9 * (1 - seg(b, 45.4, 47.4)))
        if r2 >= 2:
            sh.sprite(rbc(0, 0, False).resize((max(3, r2 * 3), max(3, r2 * 2)), Image.NEAREST), 0, 1)
    leak(sh, b, f)
    histamine(sh, b, f)
    zaps(sh, b, f)
    if 9 <= b < 46:                                       # the sheath
        y = keys(b, (9.0, -230.0), (10.5, 1.0), (44.6, 1.0), (45.9, -330.0))
        bow = keys(b, (20.4, 0.0), (23.8, 1.0), (44.0, 1.0), (45.0, 0.0))
        d = f(np.array([[0.0]]), np.array([[0.0]]))[1][0, 0]
        sh.art(N.sheath((0, y + d), 26, bow, 330))
    if 61.8 <= b < 66:
        y = keys(b, (61.8, -330.0), (62.25, 8.0), (65.5, 8.0), (66, -330.0)) - swell(b) * math.exp(-(abs(nail_x(b)) / 128) ** 2.4)
        sh.put(pic('nail'), nail_x(b) - 110, y - 420)
    return sh


def outside(b, cx, cy, z, bump=0.0, bug=None, hand=None):
    sh = Shot(cx, cy, z, (60, 90, 140))
    sh.put(pic('garden'), -280 + (cx - 20) * 0.55, -514 + (cy + 80) * 0.55)
    for i, (x, y) in enumerate(O.BULBS):
        sh.glow(x - 280 + (cx - 20) * 0.55, y - 514 + (cy + 80) * 0.55, 26, (120, 84, 30), 0.55 + 0.2 * math.sin(b * 1.3 + i * 2))
    for i in range(16):                                   # fireflies
        g = R(70 + i)
        x = g.uniform(-190, 230) + 14 * math.sin(b * math.pi / 36 * int(g.integers(3, 8)) + i)
        y = g.uniform(-170, 230) + 9 * math.cos(b * math.pi / 36 * int(g.integers(3, 9)) + i)
        k = max(0, math.sin(b * math.pi / 36 * int(g.integers(12, 24)) + i))
        if y < -20 or y > 160:
            sh.glow(x, y, 12, (220, 200, 90), 0.8 * k)
    i = int(round(clamp(bump) * 12))
    sh.put(pic(f'arm{i}'), O.AX0, -46)
    if bug:
        x, y, kw = bug
        if kw.get('bow') and kw.get('drop', 0) > 3:
            sh.art(needles_top(kw['drop']), x, y)
        sh.art(mosquito(t=b * 0.5, **kw), x, y)
    if hand:
        sh.put(pic(f'claw{int(round(clamp(hand[2]) * 12))}'), hand[0] - 100, hand[1] - 300)
    return sh


def hover(b):
    """b runs -2..2 around the loop point; she drifts in, then drops onto the arm"""
    x, y = keys(b, (-2.0, (250, -330)), (-0.6, (-14, -96)), (0.0, (-24, -84)), (0.9, (-16, -92)), (1.9, (0, 0)))
    k = 1 - seg(b, 1.3, 1.9)
    return x + 5 * math.sin(b * 3.1) * k, y + 4 * math.sin(b * 4.4) * k


def two(im, b, b0, b1, s1, s2, y, col=(255, 255, 255), col2=None, x=540, sc=6):
    label(im, b, b0, b1, s1, (x, y), None, col, sc, center=True)
    label(im, b, b0 + 0.5, b1, s2, (x, y + 15 * sc), None, col2 or col, sc, center=True)


def frame(b):
    b = b % BEATS
    # ---------------------------------------------------------------- outside: she lands and bites
    if b < 5:
        x, y = hover(b)
        fly = 1 - ease(seg(b, 1.2, 1.9))
        drop = 24 * ease(seg(b, 2.6, 4.3))
        z = keys(b, (0, 1.0), (2.0, 1.04), (4.1, 1.5)) * (1 + 3.4 * ein(seg(b, 4.1, 5)))
        c = keys(b, (0, (46, -76)), (2.0, (44, -66)), (4.4, (6, -20)), (5, (0, 0)))
        sh = outside(b, *c, z, 0, (x, y, dict(fly=fly, wing=b * 0.7, drop=drop, bow=ease(seg(b, 2.6, 3.8)))))
        im = sh.finish()
        two(im, b, 0.25, 4.1, "WHY DOES A", "MOSQUITO BITE ITCH?", 330, (255, 255, 255), YEL, sc=7)
        return im
    # ---------------------------------------------------------------- a flash of what is coming
    if b < 9:
        if b < 8:
            z = lerp(2.4, 1.15, eout(seg(b, 5, 6.2))) + 0.04 * (b - 5)
            im = inside(b + 32, lerp(8, 6, seg(b, 5, 8)), lerp(196, 150, eout(seg(b, 5, 6.2))), z).finish()
            clock(im, 'INSIDE YOU', '>')
            return im
        u = ease(seg(b, 8, 9))
        im = inside(lerp(40, 20.4, u), 6, 150 - 20 * u, 1.27 - 0.22 * u).finish()
        clock(im, 'REWIND', '<<')
        return im
    # ---------------------------------------------------------------- the sheath feels the skin
    if b < 14:
        z = lerp(1.05, 1.9, ease(seg(b, 10.4, 13.6))) * (1 + 2.0 * ein(seg(b, 13.4, 14)))
        cx, cy = 4, lerp(130, 4, ease(seg(b, 10.4, 13.6)))
        sh = inside(b, cx, cy, z)
        im = sh.finish()
        clock(im, 'SLOW', '>')
        label(im, b, 11.0, 13.5, "THIS IS ONLY A COVER", (540, 420), sh.at(12, -34), sc=6, center=True)
        return im
    # ---------------------------------------------------------------- six tools
    if b < 20:
        o = back(seg(b, 15, 15.7), 1.2) * (1 - ease(seg(b, 19.5, 19.95)))
        lit = None if b < 16 else 'saw' if b < 17 else 'mand' if b < 18 else 'spit' if b < 19 else 'straw' if b < 19.6 else None
        z = 1.0 + 0.012 * (b - 14)
        sh = Shot(0, 320, z, (12, 14, 34))
        sh.put(pic('air'), -280, -60)
        sh.glow(0, 330, 250, (40, 56, 110), 0.9)
        y = lerp(-70, 0, eout(seg(b, 14, 14.6)))
        sh.art(N.six(o, lit, b), 0, y - 6)
        im = sh.finish()
        clock(im, 'SLOW', '>')
        label(im, b, 14.15, 15.0, "ONE NEEDLE?", (540, 1500), sc=8, center=True)
        label(im, b, 15.1, 16.0, "SIX.", (540, 1500), sc=12, center=True, col=YEL)
        ty = 446
        for (b0, b1, s, tx, c) in ((16, 17, "2 SAWS", -138, (255, 255, 255)), (17, 18, "2 SPREADERS", -84, (255, 200, 150)), (18, 19, "1 SPIT TUBE", 28, GREEN), (19, 19.7, "1 STRAW", -28, (255, 120, 120))):
            label(im, b, b0, b1, s, (540, 1560), sh.at(tx, ty), sc=8, center=True, col=c)
            if s[0] == '2' and b0 <= b < b1:
                label(im, b, b0, b1, s, (540, 1560), sh.at(-tx, ty), sc=8, center=True, col=c)
        return im
    # ---------------------------------------------------------------- sawing in, then hunting
    if b < 28:
        z = keys(b, (20, 1.7), (22, 1.5), (24, 1.35), (27.4, 1.35), (28, 1.9))
        c = keys(b, (20, (4, 10)), (24, (0, 74)), (25.4, (0, 112)), (27.2, (0, 124)), (28, (12, 196)))
        sh = inside(b, *c, z)
        im = sh.finish()
        clock(im, 'SLOW', '>')
        t = tip(b)
        label(im, b, 20.9, 23.6, "SAWING IN", (110, 1370), sh.at(t[0] - 4, max(4, t[1] - 8)), sc=6)
        label(im, b, 24.3, 27.6, "THE TIP BENDS", (540, 1420), sh.at(*t), sc=6, center=True)
        label(im, b, 25.2, 27.6, "HUNTING FOR BLOOD", (540, 1510), None, sc=6, center=True, col=YEL)
        return im
    # ---------------------------------------------------------------- inside the vessel: plug, spit, drink
    if b < 40:
        hit = math.exp(-(b - 28) * 3.2) * math.sin((b - 28) * 26) if b < 30 else 0
        z = keys(b, (28, 1.9), (32, 2.0), (35.6, 2.0), (36.4, 1.55), (39.4, 1.2)) * (1 + 1.6 * ein(seg(b, 39.5, 40)))
        c = keys(b, (28, (12, 196)), (32, (10, 206)), (35.6, (14, 206)), (36.6, (8, 178)), (39.4, (6, 140)), (40, (0, 20)))
        sh = inside(b, c[0], c[1] + 2.2 * hit, z)
        im = sh.finish()
        clock(im, 'SECONDS', '>')
        label(im, b, 29.0, 31.9, "PLATELETS RUSH IN", (540, 520), sh.at(-10, 199), sc=6, center=True, col=GOLD)
        label(im, b, 29.6, 31.9, "TO PLUG THE HOLE", (540, 1400), None, sc=6, center=True, col=GOLD)
        label(im, b, 32.4, 35.7, "HER SPIT MAKES", (540, 1400), sh.at(24, 218), sc=6, center=True, col=GREEN)
        label(im, b, 32.9, 35.7, "THEM LET GO", (540, 1490), None, sc=6, center=True, col=GREEN)
        label(im, b, 36.6, 39.4, "NOW SHE DRINKS", (540, 1500), None, sc=7, center=True, col=(255, 130, 130))
        return im
    # ---------------------------------------------------------------- outside: she fills up
    if b < 44:
        z = lerp(2.6, 0.985, eout(seg(b, 40, 41))) + 0.015 * (b - 40)
        c = (lerp(6, 66, eout(seg(b, 40, 41))), lerp(-10, -50, eout(seg(b, 40, 41))))
        fill = ease(seg(b, 39.6, 43.4))
        breathe = 0.6 * math.sin(b * math.pi * 2)
        sh = outside(b, *c, z, 0, (0, 0, dict(drop=24 + breathe, bow=1, fill=fill)))
        for i in range(8):
            u = b - (40.8 + i * 0.4)
            if u < 0:
                continue
            ex, ey = 176 + 3 * fill, -42 + 24 * 0.3 + 2 + 3 * fill
            k = min(1, u / 0.35)
            yy = ey + (2 * k if u < 0.35 else 2 + 190 * (u - 0.35) ** 2)
            if yy < 200:
                sh.sprite(dot('water', max(2, int(8 * k))), ex, yy)
        im = sh.finish()
        clock(im, 'MINUTES')
        two(im, b, 40.5, 43.8, "MORE THAN HER", "OWN BODY WEIGHT", 420, (255, 255, 255), (255, 214, 110), sc=7)
        label(im, b, 41.6, 43.8, "WATER OUT", (1010, 1500), sh.at(178, 12), sc=6, right=True, col=SKY)
        return im
    # ---------------------------------------------------------------- she leaves, the spit stays; guard cells; the flood; scratching
    if b < 66:
        z = keys(b, (44, 1.15), (46.5, 1.35), (48.4, 1.6), (51.6, 1.95))
        c = keys(b, (44, (6, 120)), (46.5, (0, 124)), (48.4, (10, 140)), (51.6, (6, 150)))
        if b >= 52:                                       # the flood
            z, c = keys(b, (52, 1.95), (53, 1.5), (56, 1.36)), keys(b, (52, (6, 150)), (53, (4, 142)), (56, (4, 134)))
        if b >= 56:                                       # close: a vessel wall letting water through
            z, c = 2.0 - 0.05 * (b - 56), (66 - 3 * (b - 56), 146)
        if b >= 58:                                       # close: the nerve
            z, c = 2.0 - 0.05 * (b - 58), (-52 + 3 * (b - 58), 118)
        if b >= 60:                                       # wide: how big it has become
            z, c = keys(b, (60, 1.10), (66, 1.02)), keys(b, (60, (0, 74)), (66, (0, 62)))
        k = 1 + 0.05 * math.exp(-(b % 4) * 3) if 56 <= b < 64 else 1
        sh = inside(b, *c, z * k)
        im = sh.finish()
        clock(im, 'MINUTES')
        label(im, b, 45.7, 47.8, "SHE'S GONE.", (540, 330), None, sc=7, center=True)
        label(im, b, 46.3, 47.8, "HER SPIT ISN'T.", (540, 1460), sh.at(-30, 156), sc=7, center=True, col=GREEN)
        label(im, b, 48.6, 51.6, "YOUR GUARD CELLS", (540, 460), sh.at(42, 146), sc=6, center=True, col=(214, 170, 255))
        label(im, b, 49.4, 51.6, "FIND IT", (540, 1420), None, sc=6, center=True, col=(214, 170, 255))
        label(im, b, 52.3, 55.7, "HISTAMINE!", (540, 1480), None, sc=9, center=True, col=PINK)
        label(im, b, 56.15, 57.9, "VESSELS LEAK", (540, 1480), sh.at(66, 190), sc=6, center=True, col=(255, 190, 140))
        label(im, b, 60.15, 61.95, "SKIN SWELLS", (540, 330), sh.at(-20, -42), sc=6, center=True)
        label(im, b, 58.15, 59.9, "NERVE SCREAMS: ITCH!", (540, 1480), sh.at(-60, 172), sc=6, center=True, col=YEL)
        label(im, b, 62.8, 65.6, "SCRATCHING BURSTS", (540, 1500), sh.at(50, 116), sc=6, center=True)
        label(im, b, 63.3, 65.6, "EVEN MORE", (540, 1590), None, sc=6, center=True, col=PINK)
        return im
    # ---------------------------------------------------------------- outside: the answer, healing, and she is back
    z = lerp(2.2, 1.0, eout(seg(b, 66, 67)))
    c = (lerp(4, 46, eout(seg(b, 66, 67))), lerp(-10, -76, eout(seg(b, 66, 67))))
    bump = 1 - ease(seg(b, 69.0, 70.6))
    hand = None
    if b < 69:
        k = ein(seg(b, 68.2, 69))
        on = 1 - ease(seg(b, 67.75, 68.25))
        a = (b - 66) * 2 * math.pi
        curl = 0.5 + 0.5 * math.sin(a) * on               # fingers pull in, then reach out again
        off = max(0.0, -math.cos(a)) * 4.5 * on           # and lift a little on the way back
        hand = (20 + 5 * math.sin(a - 0.5) * on + 250 * k, -13 - off - 7 * (1 - on) - 190 * k, curl)
    bug = None
    if b > 70:
        x, y = hover(b - 72)
        bug = (x, y, dict(fly=1, wing=(b - 72) * 0.7))
    sh = outside(b, *c, z, bump, bug, hand)
    im = sh.finish()
    if b < 69:
        clock(im, 'MINUTES')
    elif b < 71.4:
        clock(im, 'DAYS LATER')
    two(im, b, 66.4, 69.2, "THE ITCH ISN'T HER.", "IT'S YOU, FIGHTING BACK.", 330, (255, 255, 255), YEL, sc=6)
    return im


if __name__ == '__main__':
    S.main('bite', BEATS, frame, [lambda: pic('skin'), lambda: pic('garden')])
