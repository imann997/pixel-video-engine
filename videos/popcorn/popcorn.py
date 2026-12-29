"""STARTER: WHY DOES POPCORN POP?   20 s, 40 beats at 120 BPM, loops. Copy this file (and popcorn_score.py) to begin a new explainer.

0 hook, outside | 4 flash of the burst | 6 rewind | 7 inside: the water | 12 heat, pressure climbs | 18 the shell cracks | 20 THE BURST
24 close: steam blows the starch into foam | 28 outside: the answer | 36 it hops away, the next kernel rolls in | 40 = 0

  python popcorn.py sheet look.png "0.5,2,5,6.5,9,11,14,17,19,20.5,22,25,27,30,33,37,39" 6 0.25
  python popcorn_score.py popcorn.wav        python popcorn.py render popcorn.mp4 popcorn.wav

Facts: the shell gives way near 180 C at about 10 bar, and the pop comes after it breaks, from the escaping water vapour (exactly how is
still a hypothesis): Virot & Ponomarenko, J. R. Soc. Interface 2015, https://pmc.ncbi.nlm.nih.gov/articles/PMC4345489
Good kernels hold 13 to 14.5 % water (what producers aim for): https://www.cbsnews.com/news/the-secret-acrobatics-of-popcorn-revealed"""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import stage as S
from stage import Shot, seg, ease, eout, ein, back, lerp, keys, label, clock, clamp, big
import px

BEATS = 40
WHITE, YEL, SKY, HOT = (255, 255, 255), (255, 226, 110), (150, 222, 255), (255, 160, 90)
R = np.random.default_rng


# ------------------------------------------------ painted things (each painted once, then only moved) ------------------------------------------------
def body(X, Y, rot, s):
    """a corn kernel: how far each point is from the middle (1 = the skin), and its own up-down coordinate"""
    c, n = math.cos(rot), math.sin(rot)
    u, v = (X * c + Y * n) / s, (-X * n + Y * c) / s
    w = 90 * (1 - 0.46 * np.clip((v / 108 + 1) / 2, 0, 1.2) ** 2.3)
    return (u / w) ** 2 + (v / 106) ** 2 + 0.10 * np.exp(-(u / 34) ** 2 - ((v + 108) / 26) ** 2), u, v


@lru_cache(96)
def kernel(i, s=1.0):
    """whole kernel, i = rotation in 1/48 turns"""
    rad = 114 * s + 3
    A = px.Art(-rad, -rad, rad, rad)
    X, Y = A.grid()
    q, u, v = body(X, Y, i * math.pi / 24, s)
    h = 74 * s * np.sqrt(np.clip(1 - q, 0, 1))
    tex = 0.05 * (px.vnoise(A.w, A.h, 26 * s, 3) - 0.5) + 0.03 * np.sin(u * 0.35 + 3 * np.sin(v * 0.03))
    cap = v > 74 + 4 * np.sin(u * 0.3)
    glow = 0.16 * np.clip(Y / (100 * s), 0, 1) ** 2                      # the hot oil lights it from below
    A.relief(h, q < 1, [px.ramp((240, 162, 34), 10, sh=(104, 22, 34), hi=(255, 246, 190)), px.ramp((226, 196, 142), 8, sh=(110, 50, 40))],
             dv=tex + glow, which=np.where(cap, 1, 0), spec=0.55, gloss=34)
    A.outline((58, 18, 30))
    return big(A.image())


ROT = 3                                                                  # the hero kernel lies tilted


def cut(melt):
    """the kernel sliced open: shell, hard and soft starch, the germ. melt 0 = grains, 1 = hot jelly"""
    A = px.Art(-118, -118, 118, 118)
    X, Y = A.grid()
    q, u, v = body(X, Y, ROT * math.pi / 24, 1.0)
    d = (1 - np.sqrt(q)) * 96                                            # depth under the skin, in art pixels
    g = R(4)
    idx, d1, d2, dx, dy = px.voronoi(A.w, A.h, np.c_[g.uniform(0, A.w, 760), g.uniform(0, A.h, 760)])
    soft = ((u / 44) ** 2 + ((v + 22) / 46) ** 2) < 1 + 0.25 * (px.vnoise(A.w, A.h, 18, 9) - 0.5)
    germ = ((u / 30) ** 2 + ((v - 54) / 36) ** 2) < 1
    lam = np.clip(-(dx * 0.46 + dy * 0.66) / 6 * 0.5 + 0.62 - (d1 / 9) ** 2 * 0.35, 0, 1) + g.uniform(-0.08, 0.08, 760)[idx]
    gap = (d2 - d1) < np.where(soft, 1.7, 1.0)
    which = np.where(germ, 2, np.where(soft, 1, 0))
    pals = [px.ramp((246, 186, 74), 8, sh=(140, 52, 34)), px.ramp((250, 238, 212), 8, sh=(150, 92, 96)), px.ramp((206, 190, 112), 8, sh=(74, 66, 50))]
    grain = sum(np.where((which == k)[..., None], px.tone(np.where(gap, 0.16, lam), p), 0) for k, p in enumerate(pals)).astype(float)
    n1, n2 = px.vnoise(A.w, A.h, 30, 12), px.vnoise(A.w, A.h, 44, 5)
    flow = 0.5 + 0.5 * np.sin(9 * n1 + 5 * n2 + Y * 0.02)
    jelly = px.tone(0.42 + 0.42 * flow, px.ramp((250, 196, 104), 9, sh=(170, 60, 40), hi=(255, 250, 214))).astype(float)
    k = np.clip(melt * 1.6 - 0.6 * px.vnoise(A.w, A.h, 24, 6), 0, 1)[..., None]
    A.blend((slice(0, A.h), slice(0, A.w)), d > 0, grain * (1 - k) + jelly * k)
    for lo, hi, c in ((-0.2, 8.5, (120, 44, 30)), (0.8, 7.4, (214, 122, 34)), (2.0, 5.6, (250, 186, 74)), (3.0, 4.2, (255, 232, 150))):       # the shell, in layers
        A.blend((slice(0, A.h), slice(0, A.w)), (d > lo) & (d < hi), c)
    A.outline((52, 16, 28))
    return A.image()


@lru_cache(None)
def cutpic(i):
    return np.asarray(cut(i / 8))


LUMPS = [(a, r_, z, s, t) for g in [R(18)] for a, r_, z, s, t in
         [(g.uniform(0, 6.283), 106 * math.sqrt(g.uniform(0.02, 1)), g.uniform(-14, 30), g.uniform(27, 50), g.uniform(0, 0.42)) for _ in range(30)]]


@lru_cache(None)
def flake(i, s=1.0):
    """popcorn opening, i = 1..24: thirty lumps of foam swelling out of the split shell"""
    t = i / 24
    rad = 168 * s
    A = px.Art(-rad, -rad, rad, rad)
    X, Y = A.grid()
    X, Y = X / s, Y / s
    X = X + 15 * (px.vnoise(A.w, A.h, 42 * s, 31) - 0.5)                  # bend space a little, or the lumps read as ping-pong balls
    Y = Y + 15 * (px.vnoise(A.w, A.h, 38 * s, 32) - 0.5)
    H = np.full(X.shape, -99.0)
    wob = 5 * (px.vnoise(A.w, A.h, 15 * s, 2) - 0.5)
    for a, r_, z, size, t0 in LUMPS:
        k = eout((t - t0) / 0.58)
        if k <= 0.02:
            continue
        rr = size * k
        d2 = (X - r_ * k * math.cos(a)) ** 2 + (Y - 0.86 * r_ * k * math.sin(a)) ** 2
        z1 = z * k - (r_ / 106) ** 2 * 26 * k + np.sqrt(np.clip(rr * rr - d2, 0, None)) + np.where(d2 < rr * rr, wob, -200)
        H = np.maximum(H, z1)
    M = H > -60
    H = np.where(M, H, -30) * s
    ao = H - px.soften(H, 9 * s)
    pore = 0.10 * (px.vnoise(A.w, A.h, 5 * s, 7, 2) - 0.5)
    shell = (np.hypot(X + 4, Y - 18) < 40 - 14 * t + 9 * np.sin(5 * np.arctan2(Y - 18, X + 4))) & (H < 52 * s) & M
    A.relief(H, M, [px.ramp((250, 226, 176), 10, sh=(150, 72, 44), hi=(255, 255, 252)), px.ramp((214, 120, 36), 8, sh=(92, 26, 34))],
             dv=np.clip(ao / (34 * s), -0.34, 0.16) + pore, which=np.where(shell, 1, 0), amb=0.40, dif=0.60)
    A.outline((104, 48, 44))
    return big(A.image())


@lru_cache(None)
def foam():
    """starch blown into foam, very close: thin walls around hollows"""
    A = px.Art(-330, -560, 330, 560)
    g = R(6)
    idx, d1, d2, dx, dy = px.voronoi(A.w, A.h, np.c_[g.uniform(0, A.w, 1040), g.uniform(0, A.h, 1040)])
    wall = d2 - d1
    deep = np.clip(wall / 26, 0, 1)
    v = 0.60 - 0.34 * deep + (dx * 0.46 + dy * 0.66) / 60 + g.uniform(-0.05, 0.05, 1040)[idx]            # hollow: lit on the far side
    v = np.where(wall < 5.5, 0.80 + 0.03 * (5.5 - wall) + (dx * -0.4 - dy * 0.6) / 160, v)
    A.blend((slice(0, A.h), slice(0, A.w)), np.ones_like(idx, bool), px.tone(v, px.ramp((250, 214, 150), 11, sh=(120, 50, 52), hi=(255, 255, 248))))
    return np.asarray(A.image())


@lru_cache(None)
def pan():
    """the hot pan and the dark kitchen behind it"""
    A = px.Art(-340, -520, 340, 460)
    X, Y = A.grid()
    g = R(3)
    t = np.clip((Y + 520) / 560, 0, 1)[..., None]
    c = np.array([22, 16, 42.0]) * (1 - t) + np.array([92, 40, 50.0]) * t
    for _ in range(34):                                                  # lights far out of focus
        x, y, r = g.uniform(-330, 330), g.uniform(-500, -60), g.uniform(9, 34)
        col = np.array([(255, 170, 90), (255, 120, 90), (110, 190, 220), (255, 214, 140)][int(g.integers(4))], float)
        q = np.hypot(X - x, Y - y) / r
        c += (np.clip((1 - q) * r / 5, 0, 1) * (0.55 + 0.45 * q))[..., None] * col * g.uniform(0.10, 0.34)
    rim, oil = -34 + 52 * (X / 330) ** 2, 62 + 42 * (X / 330) ** 2
    n = px.vnoise(A.w, A.h, 60, 8, sy=0.14)
    wall = np.clip((Y - rim) / (oil - rim), 0, 1)
    steel = px.tone(0.20 + 0.36 * np.exp(-((X + 120) / 90) ** 2) + 0.20 * np.exp(-((X - 190) / 50) ** 2) + 0.14 * wall + 0.08 * n, px.ramp((118, 104, 122), 10, sh=(24, 12, 38), hi=(255, 226, 190)))
    c = np.where((Y > rim)[..., None], steel, c)
    c = np.where((np.abs(Y - rim + 3) < 4)[..., None], np.array([236, 196, 178.0]) * (0.45 + 0.55 * np.exp(-((X + 100) / 150) ** 2))[..., None], c)
    rip = px.vnoise(A.w, A.h, 34, 21, 4, sy=0.22)
    far = np.clip((Y - oil) / 330, 0, 1)
    c = np.where((Y > oil)[..., None], px.tone(0.24 + 0.50 * rip ** 1.6 + 0.22 * np.exp(-((X + 60) / 130) ** 2) * (1 - far) - 0.10 * far, px.ramp((196, 104, 32), 11, sh=(48, 14, 30), hi=(255, 232, 150))), c)
    A.blend((slice(0, A.h), slice(0, A.w)), np.ones(X.shape, bool), np.clip(c, 0, 255))
    return big(A.image().convert('RGB'))


@lru_cache(None)
def heat():
    """the same pan, far out of focus: what surrounds the slice"""
    im = pan().resize((680, 980), Image.BILINEAR).filter(ImageFilter.GaussianBlur(24))
    a = np.asarray(im, float) * np.array([0.50, 0.36, 0.44]) + np.array([10, 6, 20])
    return big(Image.fromarray((np.floor(a / 3) * 3).astype(np.uint8)))


@lru_cache(None)
def dot(kind, r2):
    """small round things, radius r2/2 art pixels"""
    r = r2 / 2
    A = px.Art(-r - 2, -r - 2, r + 2, r + 2)
    if kind == 'water':
        A.ball(0, 0, r, r, px.ramp((74, 164, 236), 7, sh=(20, 40, 120), hi=(236, 255, 255)), amb=0.38, spec=0.09)
        A.outline((24, 34, 96))
    elif kind == 'steam':                                                # a bubble: bright edge, almost empty inside
        X, Y = A.grid()
        q = np.hypot(X, Y) / r
        A.blend((slice(0, A.h), slice(0, A.w)), q < 1, (236, 250, 255), np.where(q > 1 - 1.9 / r, 235, 74).astype(int))
        A.ball(-r * 0.36, -r * 0.42, r * 0.22, r * 0.16, px.ramp((255, 255, 255), 3), rot=-0.6)
    elif kind == 'puff':
        X, Y = A.grid()
        A.blend((slice(0, A.h), slice(0, A.w)), np.hypot(X, Y) < r, (255, 244, 232), (120 * np.clip(1.25 - np.hypot(X, Y) / r, 0, 1)).astype(int))
    elif kind == 'oil':
        A.ball(0, 0, r, r * 0.55, px.ramp((236, 160, 64), 6, sh=(110, 40, 30), hi=(255, 250, 206)), amb=0.42, spec=0.12)
    elif kind == 'shard':
        A.ball(0, 0, r, r * 0.5, px.ramp((232, 142, 40), 6, sh=(92, 26, 34)), rot=0.6)
    return big(A.image())


# ------------------------------------------------ things that move ------------------------------------------------
def inner(n, seed, edge=0.66):
    """n points inside the kernel, none on top of each other"""
    g, out = R(seed), []
    while len(out) < n:
        x, y = g.uniform(-90, 90), g.uniform(-100, 100)
        if body(np.array(x), np.array(y), ROT * math.pi / 24, 1.0)[0] < edge and all(math.hypot(x - a, y - b) > 14 for a, b in out):
            out.append((x, y))
    return out


WATER = inner(40, 11)


def sizzle(sh, b, x0=0.0, w=70):
    """oil bubbling where the kernel touches the pan"""
    for i in range(44):
        g = R(200 + i)
        per = g.integers(1, 4) / 2                                       # whole and half beats, so the loop closes
        u = (b / per + g.random()) % 1
        a = g.uniform(0, 6.283)
        r = int(g.uniform(5, 13) * math.sin(math.pi * u) + 0.5)
        if r > 1:
            sh.sprite(dot('oil', r), x0 + w * math.cos(a) * g.uniform(0.85, 1.35), 103 + 15 * math.sin(a) - 3 * u)


def steam(sh, b, b0, b1, x, y, up=60, wide=30, n=40, size=26):
    """soft white puffs that rise, spread and fade"""
    for i in range(n):
        g = R(900 + i)
        t0 = b0 + (b1 - b0) * i / n
        u = (b - t0) / 2.4
        if 0 < u < 1:
            r = int(size * (0.4 + 1.3 * u) * (1 - u) ** 0.5)
            if r > 2:
                sh.sprite(dot('puff', r), x + g.normal(0, wide) * (0.3 + u), y - up * eout(u) * g.uniform(0.6, 1.4))


SMALL = [(-150, 74, 9, 0.34), (-104, 66, 31, 0.30), (132, 70, 20, 0.33), (178, 82, 40, 0.36), (92, 62, 5, 0.28)]
POPS = [28.5, 29.5, 30.25, 31.5, 32.5]                                   # when each small one goes; the score uses the same list


def outside(b, cx, cy, z, hero=True):
    """everything seen from outside. The five small kernels pop near the end; the loop needs them whole again by beat 0, so they leave with the flake"""
    sh = Shot(cx, cy, z, (24, 14, 30))
    away = 190 * ein(seg(b, 36, 37.6))                                   # the pan is shaken: popped ones slide off to the left, new ones come in
    sh.put(pan(), -340 + cx * 0.4, -520 + cy * 0.4)
    new = 330 * (1 - ease(seg(b, 36.4, 39.2)))
    for (x, y, i, s), t in zip(SMALL, POPS):
        jig = 0.8 * math.sin(b * math.pi * 6 + i)
        if b < t:
            sh.sprite(kernel(i, s), x, y + jig)
        elif away < 189:
            u = b - t
            sh.sprite(flake(min(24, 1 + int(u * 40)), s), x - away * 2.2, y - 8 - abs(math.sin(min(u, 1.5) * math.pi / 1.5)) * 130 * (u < 1.5))
            steam(sh, b, t, t + 0.4, x, y - 20, 70, 14, 10, 18)
        if b > 36:
            sh.sprite(kernel(i, s), x + new, y)
    return sh, away, new


def inside(b, cx, cy, z):
    """the slice. Beat 7: grains and water. By 18: jelly, steam, and a shell under strain"""
    sh = Shot(cx, cy, z, (30, 14, 26))
    sh.put(heat(), -340 + cx * 0.6, -480 + cy * 0.6)
    melt, press = ease(seg(b, 12.6, 16.5)), ease(seg(b, 13, 18.5))
    grow = 1 + 0.045 * press + 0.006 * press * math.sin(b * math.pi * 4)
    tremble = 0.9 * press * math.sin(b * 37)
    sh.glow(0, 120, 210, (255, 110, 30), 0.35 + 0.45 * seg(b, 11, 17))
    base = cutpic(int(round(melt * 8)))
    sh.warp(base, -118, -118, lambda X, Y: (X * (1 - 1 / grow) + tremble, Y * (1 - 1 / grow)))
    sh.tint(0, 40, 120, 110, (255, 70, 20), 0.30 * press)
    for i, (x, y) in enumerate(WATER):
        g = R(i)
        k = ease(seg(b, 12.4 + 2.4 * i / 40, 14.4 + 2.4 * i / 40))       # each drop boils at its own moment
        pull = 2 * math.sin(b * 0.9 + i)
        jx, jy = (0.4 + 2.2 * press) * math.sin(b * 11 + i * 2), (0.4 + 2.2 * press) * math.cos(b * 13 + i)
        if k < 0.5:
            sh.sprite(dot('water', int((13 + i % 5) * (1 - 0.6 * k) * back(seg(b, 7.4 + 0.05 * i, 8.0 + 0.05 * i)) + 0.5) or 1), x + pull * 0.4, y + pull * 0.3) if b > 7.4 + 0.05 * i else None
        else:
            r = int((9 + (i % 5)) * (0.6 + 1.1 * k) * (1 + 0.25 * press))
            sh.sprite(dot('steam', r), x * grow + jx, y * grow + jy)
            for j in range(3):                                           # the vapour itself, bouncing around
                a = b * (5 + j) + j * 2 + i
                sh.sprite(dot('puff', 5), x * grow + jx + r * 0.27 * math.cos(a), y * grow + jy + r * 0.27 * math.sin(a * 1.3))
    if b > 18:                                                           # the crack runs along the shell
        A = px.Art(20, -110, 130, 40)
        k = seg(b, 18, 19.6)
        g = R(2)
        pts = []
        for i in range(2 + int(9 * k)):                                  # walk along the skin: go out from the middle until it ends
            a = -1.02 + 0.105 * i
            r = next(r for r in range(60, 130) if body(np.array(r * math.cos(a)), np.array(r * math.sin(a)), ROT * math.pi / 24, 1.0)[0] > 0.95)
            pts.append(((r * grow + g.uniform(-3.5, 1.5)) * math.cos(a), (r * grow + g.uniform(-3.5, 1.5)) * math.sin(a)))
        A.line(pts, (92, 22, 24), 2.2 + 1.2 * k)
        A.line(pts, (255, 246, 206), 0.7 + 0.9 * k)
        sh.art(A)
        sh.glow(pts[-1][0], pts[-1][1], 40, (255, 210, 130), 0.8 * k)
        steam(sh, b, 18.2, 20.4, pts[-1][0], pts[-1][1], 50, 8, 24, 16)
    return sh


def burst(b, cx, cy, z):
    """b counts from the moment of the burst; slow motion"""
    sh = Shot(cx, cy, z, (30, 14, 26))
    sh.put(heat(), -340 + cx * 0.6, -480 + cy * 0.6)
    sh.glow(0, 0, 260, (255, 150, 60), 0.75 * math.exp(-b * 0.8))
    for i in range(110):                                                 # steam thrown outwards behind it
        g = R(3000 + i)
        a, v, u = g.uniform(0, 6.283), g.uniform(120, 330), (b - g.uniform(0, 0.8)) / 3.0
        if 0 < u < 1:
            r = int(g.uniform(14, 44) * (0.5 + u) * (1 - u) ** 0.6)
            if r > 2:
                sh.sprite(dot('puff', r), v * eout(u) * math.cos(a), v * eout(u) * math.sin(a) - 30 * u)
    sh.sprite(flake(max(1, min(24, 1 + int(23.5 * eout(b / 3.4))))), 0, -6 * b)
    for i in range(16):                                                  # bits of shell
        g = R(4000 + i)
        a, v = g.uniform(0, 6.283), g.uniform(90, 230)
        sh.sprite(dot('shard', int(g.uniform(8, 17))), v * eout(b / 4) * math.cos(a), v * eout(b / 4) * math.sin(a) + 9 * b * b)
    return sh


def two(im, b, b0, b1, s1, s2, y, c1=WHITE, c2=YEL, sc=7):
    label(im, b, b0, b1, s1, (540, y), None, c1, sc, center=True)
    label(im, b, b0 + 0.5, b1, s2, (540, y + 15 * sc), None, c2, sc, center=True)


# ------------------------------------------------ the film: what the camera sees at beat b ------------------------------------------------
def frame(b):
    b = b % BEATS
    if b < 4:                                                            # ---- outside: it trembles in the oil
        z = keys(b, (0, 1.0), (3.0, 1.10), (4.0, 2.7)) if b > 3 else lerp(1.0, 1.10, ease(b / 3))
        sh, _, _ = outside(b, 0, lerp(-22, 0, ease(b / 4)), z)
        hop = -7 * abs(math.sin(b * math.pi * 2)) * (0.4 + 0.6 * seg(b, 0, 3)) * (1 - seg(b, 3.4, 3.9)) * seg(b, 0, 0.5)
        sh.sprite(dot('oil', 2), 0, 104)
        sh.sprite(kernel(ROT), 0, hop)
        sizzle(sh, b)
        im = sh.finish()
        two(im, b, 0, 3.6, 'WHY DOES', 'POPCORN POP?', 330, sc=10)
        return im
    if b < 6:                                                            # ---- a flash of what is coming
        u = b - 4
        im = burst(0.25 + u * 1.3, 0, -10, lerp(1.35, 0.98, eout(u / 1.6))).finish()
        clock(im, 'SLOW MOTION', '>')
        return im
    if b < 7:                                                            # ---- tape runs back
        u = ease(b - 6)
        im = burst(lerp(2.85, 0.02, u), 0, -10, lerp(0.98, 1.3, u)).finish()
        clock(im, 'REWIND', '<<')
        return im
    if b < 20:                                                           # ---- inside: water, heat, pressure, crack
        z = keys(b, (7, 1.32), (12, 1.52)) if b < 12 else keys(b, (12, 1.52), (16, 1.40), (18, 1.42), (19.9, 1.72))
        c = keys(b, (7, (0, -4)), (12, (4, 6)), (16, (0, 0)), (18, (6, -8)), (19.9, (34, -30)))
        sh = inside(b, *c, z)
        im = sh.finish()
        clock(im, f'{int(lerp(20, 100, seg(b, 7, 12)) if b < 12 else lerp(100, 180, seg(b, 12, 18)))} C', '>')
        two(im, b, 7.4, 9.6, 'INSIDE EVERY KERNEL:', 'DROPS OF WATER', 300, WHITE, SKY, 7)
        label(im, b, 9.8, 11.9, 'AND AN AIRTIGHT SHELL', (540, 1560), sh.at(-40, 90), YEL, 7, center=True)
        two(im, b, 12.2, 14.9, 'THE WATER BOILS', "BUT CAN'T GET OUT", 300, WHITE, SKY, 7)
        label(im, b, 15.2, 17.9, '10 TIMES NORMAL PRESSURE', (540, 1560), None, HOT, 6, center=True)
        label(im, b, 18.2, 19.95, 'THE SHELL GIVES', (540, 1560), sh.at(93, -30), WHITE, 8, center=True)
        return im
    if b < 24:                                                           # ---- the burst
        u = b - 20
        im = burst(u, 0, lerp(-4, -16, eout(u / 4)), lerp(1.6, 0.92, eout(u / 2.2)) + 0.012 * u).finish()
        clock(im, 'SLOW MOTION', '>')
        label(im, b, 20.6, 23.8, 'IT TURNS INSIDE OUT', (540, 300), None, YEL, 7, center=True)
        return im
    if b < 28:                                                           # ---- close: foam
        k = lerp(0.50, 1.0, eout((b - 24) / 3.2))
        sh = Shot(0, 0, 1.25 - 0.03 * (b - 24), (120, 50, 52))
        sh.warp(foam(), -330, -560, lambda X, Y: (X * (1 - 1 / k), Y * (1 - 1 / k)))
        for i in range(70):
            g = R(5000 + i)
            x, y = g.uniform(-160, 160), g.uniform(-270, 270)
            a = b * g.uniform(3, 7) + i
            sh.sprite(dot('puff', int(g.uniform(5, 11))), x + 7 * math.cos(a), y + 7 * math.sin(a * 1.2))
        im = sh.finish()
        clock(im, 'VERY CLOSE', '>')
        two(im, b, 24.2, 26.2, 'STEAM BLOWS THE STARCH', 'INTO FOAM', 860, WHITE, YEL, 7)
        two(im, b, 26.3, 27.95, 'IT COOLS, AND SETS', 'IN A BLINK', 860, WHITE, SKY, 7)
        return im
    z = lerp(1.5, 0.90, eout(seg(b, 28, 29.2))) if b < 36 else lerp(0.90, 1.0, ease(seg(b, 36, 39.6)))        # ---- outside: the answer, then the next one
    sh, away, new = outside(b, 0, lerp(-34, -22, ease(seg(b, 36, 39.6))), z)
    drop = -150 * (1 - seg(b, 28, 28.6) ** 2) - 34 * abs(math.sin(clamp((b - 28.6) / 0.9) * math.pi))
    if away < 189:
        steam(sh, b, 28, 31, 0, -60, 120, 60, 40, 30)
        sh.sprite(flake(24), -away * 2.6, -14 + drop)
    if b > 36.4:
        sh.sprite(kernel((ROT + int(round(new / 7))) % 48), new, 0)
    sizzle(sh, b, new if b > 36.4 else -away * 2.6, 70 if b > 36.4 else 84)
    im = sh.finish()
    two(im, b, 28.8, 32.2, "THE POP ISN'T", 'THE SHELL CRACKING.', 300, WHITE, WHITE, 8)
    two(im, b, 32.4, 36.0, "IT'S STEAM", 'RUSHING OUT.', 300, YEL, YEL, 9)
    return im


if __name__ == '__main__':
    S.main('popcorn', BEATS, frame)
