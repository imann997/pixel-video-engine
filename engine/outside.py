"""The world outside: a garden at sunset, the arm with its woven bracelet, the bump, the scratching hand."""
import math, os
import numpy as np
from PIL import Image
from px import *

HERE = os.path.dirname(os.path.abspath(__file__))
SKIN = ramp((226, 150, 112), 11, sh=(112, 44, 70), hi=(255, 236, 200), dark=0.72)
NAIL = ramp((246, 190, 176), 8, sh=(170, 84, 96), hi=(255, 250, 240))
RED = ramp((226, 84, 80), 9, sh=(130, 26, 60), hi=(255, 206, 184))
AX0, AX1 = -330, 400


def top(x):
    """outline of the forearm: x = 0 is the bite"""
    return 5.5e-4 * (np.asarray(x, float) - 20) ** 2 * 0.55 + 1.4 * np.sin(np.asarray(x) * 0.031)


def garden():
    """far background, 560 x 760 art pixels, sunset sky, hills, trees, string lights"""
    W, H = 560, 830
    A = Art(0, 0, W, H)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    stops = [(0, (34, 58, 112)), (120, (64, 96, 156)), (230, (150, 130, 176)), (320, (246, 164, 140)), (400, (255, 206, 142)), (470, (255, 232, 172))]
    q = np.floor((Y + 7 * np.sin(X * 0.012 + Y * 0.02)) / 24) * 24
    col = np.zeros((H, W, 3))
    for c in range(3):
        col[..., c] = np.interp(q, [s[0] for s in stops], [s[1][c] for s in stops])
    A.rgb[:] = col.astype(np.uint8)
    A.a[:] = 255
    A.ball(392, 418, 40, 40, np.array([(255, 246, 206)] * 2, np.uint8))
    r = np.random.default_rng(2)
    for cx, cy, s in ((110, 150, 1.2), (420, 210, 1.0), (260, 286, 0.8), (520, 118, 0.9), (30, 300, 0.7)):   # clouds, lit from below
        pal = ramp((240, 170, 170), 6, sh=(110, 100, 160), hi=(255, 236, 206))
        for i in range(9):
            A.ball(cx + (i - 4) * 13 * s, cy + r.uniform(-5, 5) * s, r.uniform(12, 21) * s, r.uniform(5, 10) * s * (1 - abs(i - 4) / 7), pal, light=np.array([0.3, 0.85, 0.43]))
    for (base, amp, f, c, p) in ((452, 26, 0.013, (150, 128, 160), 0), (486, 20, 0.021, (96, 112, 140), 2), (520, 14, 0.03, (58, 92, 106), 4)):
        y = base - amp * np.sin(X * f + p) - 5 * np.sin(X * f * 3.1)
        A.rgb = np.where((Y > y)[..., None], np.array(c, np.uint8), A.rgb)
        A.rgb = np.where(((Y > y) & (Y < y + 2))[..., None], np.array(mix(c, (255, 220, 170), 0.5), np.uint8), A.rgb)
    leaf = [ramp(c, 7, sh=(18, 26, 60), hi=(255, 226, 130)) for c in ((44, 104, 84), (62, 128, 80), (34, 84, 84))]
    lightr = np.array([0.55, -0.35, 0.75])
    for cx, cy, R_, k in ((40, 508, 78, 0), (196, 540, 58, 1), (300, 560, 50, 2), (470, 520, 84, 0), (550, 560, 70, 1), (110, 580, 66, 2), (395, 590, 60, 1)):
        for i in range(46):                               # foliage: many small clumps lit by the sun
            a, d = r.uniform(0, 6.28), R_ * math.sqrt(r.uniform(0, 1))
            x, y = cx + d * math.cos(a), cy + d * math.sin(a) * 0.72
            A.ball(x, y, r.uniform(8, 15), r.uniform(6, 11), leaf[k], light=lightr, amb=0.10 + 0.22 * (1 - (y - cy + R_) / (2 * R_)), dif=0.66)
    grass = ramp((58, 128, 78), 7, sh=(18, 40, 60), hi=(240, 232, 130))
    g = vnoise(W, H, 16, 5, sy=0.35)
    A.rgb = np.where((Y > 604)[..., None], tone(0.64 - 0.0032 * (Y - 604) + 0.3 * (g - 0.5), grass), A.rgb)
    for i in range(70):
        x, y = r.uniform(0, W), r.uniform(612, 750)
        c = [(255, 214, 90), (255, 250, 240), (240, 120, 150)][int(r.integers(3))]
        A.ball(x, y, 1.6, 1.4, np.array([c] * 2, np.uint8))
    wire = np.array([(x, 300 + 44 * math.sin(math.pi * ((x + 60) % 340) / 340)) for x in range(0, W + 8, 8)])
    A.tube(wire, 0.8, np.array([(50, 44, 74)] * 2, np.uint8))
    for i in range(3, len(wire), 6):
        x, y = wire[i]
        A.ball(x, y + 7, 5, 6.5, ramp((255, 206, 96), 5, sh=(220, 120, 60), hi=(255, 255, 230)), amb=0.55)
    return A


BULBS = [(8 * i, 300 + 44 * math.sin(math.pi * ((8 * i + 60) % 340) / 340) + 7) for i in range(3, 71, 6)]


def thick(x):
    """forearm narrows to the wrist (left), then opens into the hand"""
    return np.interp(np.asarray(x, float), [-330, -250, -205, -160, -120, -60, 60, 200, 400], [176, 170, 150, 131, 129, 139, 164, 184, 200])


def arm(bump=0.0, red=0.0):
    """bump: 0..1 height of the swelling around x = 0"""
    A = Art(AX0, -46, AX1, 330)
    h, w = A.h, A.w
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    X += A.x0 + 0.5
    Y += A.y0 + 0.5
    B = 17 * bump * np.exp(-(np.abs(X - 2) / 44) ** 2.6)
    T = top(X) - B
    TH = thick(X) + B
    d = (Y - T) / TH
    n, n2 = vnoise(w, h, 34, 3, sy=0.6), vnoise(w, h, 6, 4)
    ang = np.clip(d, 0, 1) * math.pi
    ny, nz = -np.cos(ang), np.sin(ang)
    sl = np.gradient(T, axis=1)
    v = 0.17 + 0.66 * np.clip(-ny * 0.60 + nz * 0.52 - sl * 0.55, 0, 1) + 0.10 * (n - 0.5) + 0.035 * (n2 - 0.5)
    v = np.where((Y - T) < 2.6, 0.98, np.where((Y - T) < 6, v + 0.10, v))         # sunset rim
    v = np.where((d > 0.95) & (d < 0.985), v + 0.13, v)                           # light bouncing up from the grass
    for i, (vx, amp) in enumerate(((0.36, 5), (0.60, 4))):                        # veins and tendons under the skin
        c = vx + amp / 160 * np.sin(X * 0.021 + i * 2)
        v = v - 0.05 * np.exp(-((d - c) * 160 / 3.2) ** 2) + 0.045 * np.exp(-((d - c + 0.028) * 160 / 2.6) ** 2)
    col = tone(v, SKIN)
    if red > 0:
        rr = np.hypot((X - 2) / 92, (Y - T - 8) / 58) + 0.16 * (n - 0.5) + 0.06 * (n2 - 0.5)
        for lim, add, pal in ((1.0, 0.0, ramp((228, 120, 100), 11, sh=(124, 38, 66), hi=(255, 222, 190))), (0.72, 0.03, RED), (0.42, 0.14, ramp((238, 126, 112), 9, sh=(170, 40, 70), hi=(255, 236, 214)))):
            col = np.where((rr < lim * red)[..., None], tone(v + add, pal), col)
        hl = np.hypot((X + 10) / 15, (Y - T - 6) / 4.2) < bump                     # tight, shiny skin on the bump
        col = np.where(hl[..., None], np.array((255, 240, 222), np.uint8), col)
    A.rgb[:] = col
    A.a[:] = np.where((Y >= T) & (d <= 1), 255, 0)
    r = np.random.default_rng(12)

    def tt(x):
        return float(top(x)) - 17 * bump * math.exp(-(abs(x - 2) / 44) ** 2.6)
    for i in range(190):                                  # pores
        x = r.uniform(AX0, AX1)
        A.ball(x, tt(x) + r.uniform(0.07, 0.8) * float(thick(x)), 1.3, 0.8, np.array([(172, 90, 86)] * 2, np.uint8), alpha=120)
    for x, dy, s in ((-86, 66, 2.7), (96, 92, 2.0), (-44, 98, 1.7), (150, 44, 1.6), (58, 60, 1.8)):        # freckles
        A.ball(x, tt(x) + dy, s, s * 0.8, np.array([(150, 76, 66)] * 2, np.uint8))
    for i in range(96):                                   # fine hairs, all leaning the same way, the top ones catching the sun
        x = r.uniform(-96, AX1)
        up_ = i % 2 == 0
        if abs(x) < (26 if up_ else 40):
            continue
        t = tt(x) + (0 if up_ else r.uniform(14, 100))
        ln, lean = r.uniform(9, 17), r.uniform(0.7, 1.1)
        c = curve([(x, t + 1), (x - ln * 0.6 * lean, t - ln * 0.34), (x - ln * lean * 1.25, t - ln * (0.30 if up_ else 0.05))], 8)
        A.tube(c, np.linspace(0.8, 0.4, len(c)), np.array([(255, 208, 146) if up_ else (170, 92, 76)] * 2, np.uint8), alpha=255 if up_ else 190)
    # woven bracelet at the wrist
    cs = [ramp(c, 6) for c in ((30, 150, 168), (252, 190, 66), (222, 66, 92), (248, 240, 224))]
    for j, x in enumerate(range(-150, -108, 5)):
        t0, th = float(top(x)), float(thick(x))
        ys = np.linspace(-3, th + 3, 34)
        A.tube(np.c_[x + 9 * np.sin(np.clip(ys / th, 0, 1) * math.pi), t0 + ys], 3.1, cs,
               tex=lambda s, q, side, j=j, th=th: ((np.floor((s + 5 * abs(j - 4)) / 8).astype(int) % 4), np.where((s % 4) < 1.2, -0.16, 0) + 0.24 * np.cos(np.clip(s / th, 0, 1) * math.pi) - 0.04), amb=0.34, dif=0.5)
    a = A.a > 0
    A.rgb[a & ~np.roll(a, -1, 0)] = (92, 34, 62)
    return A


def cached(name, fn):
    f = os.path.join(HERE, f'cache_{name}.png')
    src = max(os.path.getmtime(os.path.join(HERE, n)) for n in ('outside.py', 'px.py', 'hand.py'))
    if not os.path.exists(f) or os.path.getmtime(f) < src:
        im = fn().image()
        try:                                              # several workers may paint the same picture at once
            im.save(f + f'.{os.getpid()}.png')
            os.replace(f + f'.{os.getpid()}.png', f)
        except OSError:
            return im.convert('RGBA')
    return Image.open(f).convert('RGBA')
