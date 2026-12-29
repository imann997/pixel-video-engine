"""A face that can act: eyes with lids, look, tears and redness, brows, and a mouth for every mood, painted on top of a 3D head (boy.py makes the head)."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image
import px
from hand import bone, smin, V, unit
from sdf import ell, smax, rx, ry, rz, render, flat
from outside import SKIN
import handmesh as HM
INK = (48, 16, 44)
HAIR = px.ramp((86, 44, 58), 11, sh=(26, 8, 38), hi=(226, 142, 112))
BAND = px.ramp((236, 78, 78), 9, sh=(112, 14, 60), hi=(255, 202, 176))
WOODY = px.ramp((112, 60, 58), 9, sh=(34, 12, 40), hi=(236, 176, 140))
STEEL = px.ramp((150, 164, 190), 11, sh=(30, 26, 66), hi=(255, 255, 250))
H0 = V(0, -232, 0)                                                           # middle of the head


STYLE = 'curls'                                                              # curls | beanie | swoop


def balls(kind):
    g, out = np.random.default_rng(5), []
    if kind == 'curls':                                                      # a mop: full on top, short at the sides, falling into the forehead
        for n, r, y, z, w in ((7, 70, -52, 34, 17), (8, 74, -66, 6, 19), (7, 62, -88, 4, 20), (5, 42, -104, 4, 19), (6, 54, -78, 40, 18), (4, 32, -96, 34, 18)):
            for i in range(n):
                a = (i + 0.5) / n * 2 - 1
                out.append((a * r + 5 + g.uniform(-4, 4), y + 20 * a * a + g.uniform(-4, 4), z - 20 * a * a + g.uniform(-4, 4), w * g.uniform(0.86, 1.12)))
    elif kind == 'beanie':                                                   # what looks out under it
        for x, y, z, w in ((-36, -36, 58, 9), (-24, -31, 65, 11), (-9, -28, 69, 11.5), (6, -31, 69, 10.5), (20, -36, 66, 8.5), (-73, -26, 16, 12), (73, -26, 16, 12), (-76, -10, 10, 9.5), (76, -10, 10, 9.5)):
            out.append((x, y, z, w))
    return out


def head_sdf(p, style='curls'):
    skin = smin(ell(p, V(0, 0, 0), V(72, 69, 68))[0], ell(p, V(0, 34, 9), V(57, 40, 54))[0], 16)
    skin = smin(skin, ell(p, V(0, 28, 67), V(10, 8, 11))[0], 6)
    for s in (-1, 1):
        skin = smin(skin, ell(p, V(s * 73, 13, -4), V(13, 19, 9))[0], 5)
        skin = smax(skin, -ell(p, V(s * 79, 13, 4), V(6.5, 12, 5))[0], 3)
    best, mat = skin, np.zeros(len(p), int)
    cap = ell(p, V(0, -10, -10), V(77.5, 76, 74))[0]
    side = np.maximum(-(p[:, 2] - 14 + 0.45 * (p[:, 1] + 20)), -44 - p[:, 1])                    # short at the temples, down to the ear
    cap = smax(cap, -side, 4)
    cap = smax(cap, p[:, 1] - 12, 5)
    for x, y, z, w in balls(style):
        cap = smin(cap, np.sqrt(((p - V(x, y, z)) ** 2).sum(1)) - w, 2.2)
    if style == 'swoop':                                                     # one big wave to the side, and a cowlick
        for a, b, c, d, w in (((-52, -44, 34), (-34, -92, 44), (22, -100, 46), (66, -58, 40), 19), ((-40, -46, 50), (-10, -84, 60), (30, -80, 58), (60, -40, 46), 16), ((-56, -50, 6), (-34, -106, 8), (18, -112, 10), (62, -74, 14), 22),
                              ((-20, -44, 62), (4, -68, 68), (28, -62, 66), (44, -34, 58), 12), ((10, -96, -10), (4, -118, -10), (-10, -126, -8), (-24, -122, -6), 9)):
            T = np.linspace(0, 1, 12)
            Q = [(1 - t) ** 3 * V(*a) + 3 * t * (1 - t) ** 2 * V(*b) + 3 * t * t * (1 - t) * V(*c) + t ** 3 * V(*d) for t in T]
            W = w * np.interp(T, [0, 0.35, 1], [0.8, 1.0, 0.10])
            cap = smin(cap, np.min([bone(p, Q[i], Q[i + 1], W[i], W[i + 1]) for i in range(11)], 0), 2.5)
    t = cap < best
    best, mat = np.where(t, cap, best), np.where(t, 1, mat)
    if style == 'beanie':                                                    # a knitted hat with a turned-up edge
        dome = smin(ell(p, V(0, -34, -10), V(83, 80, 80))[0], ell(p, V(9, -100, -12), V(30, 24, 28))[0], 26)
        dome = smax(dome, p[:, 1] + 44 - 0.10 * p[:, 2], 3)
        q = p[:, 1] + 50 - 0.10 * p[:, 2]
        fold = smax(ell(p, V(0, -26, -9), V(90, 96, 87))[0], np.abs(q) - 13, 6)
        for part, m in ((dome, 2), (fold, 3)):
            t = part < best
            best, mat = np.where(t, part, best), np.where(t, m, mat)
    return best, mat, np.zeros(len(p))


def spot(x, y, z, yaw, pitch, roll):
    """where a point of the face is in the world, before nod and sway"""
    return turn(np.array([[x, y, z]], float), yaw / 80, pitch / 80, roll / 80)[0] + H0


def turn(q, yaw, pitch, roll):
    """head coordinates -> where they are"""
    return rz(rx(ry(q, yaw), pitch), roll)


@lru_cache(90)
def head_art(yaw, pitch, roll, style='curls'):
    cam = lambda p: ry(rx(rz(p, -roll / 80), -pitch / 80), -yaw / 80)

    def look(q, v, mat, u):
        n = np.sin(q[:, 0] * 0.33 + 2 * np.sin(q[:, 1] * 0.21) + q[:, 2] * 0.2) * np.sin(q[:, 1] * 0.30 + 1.4 * np.sin(q[:, 0] * 0.24))
        v = np.where(mat == 1, v * 0.92 + 0.07 * n, v)
        a = np.arctan2(q[:, 0], q[:, 2] + 10)
        v = v + np.where(mat == 3, 0.10 * np.sin(a * 44), 0) + np.where(mat == 2, 0.055 * np.sin(a * 44) * np.sign(np.sin(q[:, 1] * 0.62)), 0)
        warm = np.where(mat == 0, 0.10 - 0.05 * (q[:, 1] > 60), 0)
        return v + warm
    return render(lambda p: head_sdf(p, style), [SKIN, HAIR, BAND, px.ramp((214, 62, 74), 9, sh=(92, 12, 58), hi=(255, 178, 158))], box=(-124, -168, 124, 104), z0=120, extra=look, cam=cam)


def lid_shape(t, h, o):
    """upper and lower edge of a drawn eye over t = -1..1"""
    b = np.sqrt(np.clip(1 - t * t, 0, 1))
    lo = h * 0.62 * b ** 1.1
    up = -h * b ** 0.75
    return lo + (up - lo) * o - (1 - o) * h * 0.16 * b, lo - (1 - o) * h * 0.16 * b


def draw_eye(A, cx, cy, w, h, o, look, s, red, water, brow, squeeze):
    """s = -1 left on the picture, 1 right. o = how open. The iris is the one from the close-up"""
    X, Y = A.grid()
    x, y = X - cx, Y - cy
    full = (slice(0, A.h), slice(0, A.w))
    if red > 0:
        q = np.hypot(x / (w * 1.7), (y - 2) / (h * 1.55))
        k = np.floor(np.clip(1.15 - q, 0, 1) * red * 5) / 5 * 150
        A.blend(full, (q < 1.15) & (A.a > 0) & (k > 0), (232, 84, 92), k.astype(int))
    if squeeze:                                                              # pressed shut: a bent line and two wrinkles
        c = px.curve([(cx - s * w * 0.95, cy + 5.5), (cx - s * w * 0.1, cy + 1.5), (cx + s * w * 0.95, cy - 5.5)], 18)
        d = px.curve([(cx + s * w * 0.95, cy + 7.5), (cx + s * w * 0.1, cy + 4.5), (cx - s * w * 0.95, cy + 5.5)], 18)
        A.tube(c, np.interp(np.linspace(0, 1, len(c)), [0, 1], [2.6, 1.8]), flat(INK)), A.tube(d, np.interp(np.linspace(0, 1, len(d)), [0, 1], [1.4, 2.4]), flat(INK))
        for q in (-9, 0, 9):
            A.line([(cx + s * w * 1.15, cy + q * 0.45), (cx + s * w * 1.5, cy + q)], (170, 76, 84), 1.0)
        A.line(px.curve([(cx - s * w * 0.8, cy - 9), (cx, cy - 10), (cx + s * w * 0.8, cy - 12)], 14), (186, 92, 88), 1.0)
    else:
        t = x / w
        up, lo = lid_shape(np.clip(t, -1, 1), h, o)
        m = (np.abs(t) < 1) & (y > up) & (y < lo)
        A.blend(full, m, px.tone(np.clip(0.95 - 0.5 * np.exp(-(y - up) / 3.0) - 0.05 * red, 0, 1), px.ramp((250, 240, 242), 7, sh=(170, 120, 160), hi=(255, 255, 255))))
        ix, iy, r = look[0] * w * 0.42, look[1] * h * 0.42 - h * 0.12, h * 0.80
        d = np.hypot(x - ix, y - iy) / r
        v = 0.62 - 0.55 * np.exp(-(y - up) / 4.0) + 0.30 * np.clip((y - iy) / r, -0.4, 1) + 0.05 * np.sin(np.arctan2(y - iy, x - ix) * 14)
        A.blend(full, m & (d < 1), px.tone(v, px.ramp((196, 104, 34), 9, sh=(60, 14, 34), hi=(255, 232, 130))))
        A.blend(full, m & (d < 1) & (d > 0.86), (70, 24, 44)), A.blend(full, m & (d < 0.50), (26, 8, 30))
        A.blend(full, m & (np.hypot(x - ix + r * 0.34, y - iy + r * 0.40) < r * 0.27), (255, 255, 255)), A.blend(full, m & (np.hypot(x - ix - r * 0.32, y - iy - r * 0.36) < r * 0.14), (255, 246, 226))
        if water > 0 and o > 0.3:                                                        # it brims
            lv = lo - h * 0.62 * water + 0.8 * np.sin(x * 0.5)
            A.blend(full, m & (y > lv), (164, 222, 252), 170), A.blend(full, m & (y > lv) & (y < lv + 1.6), (255, 255, 255), 235)
        T = np.linspace(-1, 1, 22)
        u_, l_ = lid_shape(T, h, o)
        A.tube(np.c_[cx + T * w * 1.02, cy + u_ - 0.6], np.interp(T * s, [-1, 0.2, 1], [1.0, 1.6, 1.8]), flat(INK))
        A.line(np.c_[cx + T[4:-4] * w, cy + l_[4:-4] + 1.0], (176, 88, 92), 0.8)
        A.line(np.c_[cx + T[2:-2] * w * 1.05, cy + u_[2:-2] - 5.5 - 2.5 * o], (186, 104, 92), 0.9)
    by, bend = cy - h * 1.62 + brow[0], brow[1]                                # brow: height, inner end up (+) or down (-)
    A.tube(px.curve([(cx - s * w * 1.05, by - bend * 0.9), (cx + s * w * 0.15, by - 3.0 + bend * 0.1), (cx + s * w * 1.2, by + 3 + bend * 0.45)], 18), np.interp(np.linspace(0, 1, len(px.curve([(0, 0), (1, 1), (2, 2)], 18))), [0, 0.35, 1], [4.6, 6.0, 2.6]), HAIR, amb=0.18, dif=0.4)


MOODS = {  # open, look down, brow height, brow bend, mouth
    'calm': (0.92, 0.0, 'smile'), 'proud': (0.90, 1.5, 'smile'), 'sting': (0.62, 5.0, 'flat'), 'cry': (0.55, 8.5, 'wobble'), 'bawl': (0.0, 9.0, 'wail'), 'ask': (0.86, 8.0, 'small'), 'cross': (0.72, -6.0, 'pout'), 'grin': (0.94, 3.0, 'grin'), 'oh': (1.08, 5.0, 'o')}


@lru_cache(90)
def head(mood='calm', yaw=0, pitch=8, roll=0, open_=10, lookx=0, looky=6, water=0, red=0, style=None):
    """integers only, so pictures are reused: open_ in tenths, look in tenths, water and red in fifths. Returns the picture and its corner"""
    B = head_art(yaw, pitch, roll, style or STYLE)
    A = px.Art(B.x0, B.y0, B.x0 + B.w, B.y0 + B.h)
    A.rgb[:], A.a[:] = B.rgb, B.a
    at = lambda x, y, z: turn(np.array([[x, y, z]], float), yaw / 80, pitch / 80, roll / 80)[0]
    yaw = yaw / 4
    o, bend, mouth = MOODS[mood]
    o *= open_ / 10
    for x, y, z in ((-34, 32, 52), (-26, 38, 55), (-40, 40, 47), (27, 33, 55), (36, 37, 50), (32, 43, 50), (-6, 15, 73), (7, 14, 73)):       # the freckles of the close-up
        q = at(x, y, z)
        A.ball(q[0], q[1], 1.5, 1.3, flat((190, 106, 84)), alpha=170)
    for s in (-1, 1):
        c = at(s * 45, 36, 46)
        A.ball(c[0], c[1], 13 - 2 * abs(yaw) * (s * yaw > 0) * 0.3, 7.5, flat((240, 110, 100)), alpha=34 + 22 * red)
    for s in (-1, 1):
        c = at(s * 30, 9, 61)
        k = 1 - 0.055 * max(0, s * yaw)
        draw_eye(A, c[0], c[1], 16.6 * k, 15.2, o, (lookx / 10, looky / 10), s, red / 5, water / 5, (0 if mood != 'oh' else -5, bend), mood == 'bawl')
    m = at(0, 48, 64)
    x, y, k = m[0], m[1], 1 - 0.03 * abs(yaw)
    M, DK = lambda pts, w=1.5: A.line(px.curve([(x + a * k, y + b) for a, b in pts], 20), DK_, w), None
    if mouth == 'smile':
        M([(-13, -2), (0, 4), (13, -3)])
    elif mouth == 'flat':
        M([(-10, 1), (0, -0.5), (11, 1.5)])
    elif mouth == 'small':
        M([(-8, 3), (0, -1.5), (8, 3)])
    elif mouth == 'pout':
        M([(-10, 4), (0, -2), (10, 4)], 1.8), M([(-5, 9), (0, 8), (5, 9)], 0.8)
    elif mouth == 'wobble':
        M([(-14, 4), (-7, -1), (0, 3), (7, -1), (14, 4)], 1.8)
    else:
        w, h_ = {'wail': (19, 13), 'grin': (17, 10), 'o': (7, 8.5)}[mouth]
        X, Y = A.grid()
        u, v = (X - x) / (w * k), (Y - y - (3 if mouth != 'o' else 2))
        top = {'wail': -h_ * 0.95 * np.clip(1 - np.abs(u) ** 2.2, 0, 1) + 3, 'grin': -3 + 0 * u + 3 * u * u * 0 - 2.5 * u * u, 'o': -h_ * np.sqrt(np.clip(1 - u * u, 0, 1))}[mouth]
        bot = {'wail': (h_ * 0.72 + 1.5 * np.cos(u * 8)) * np.clip(1 - np.abs(u) ** 6, 0, 1) ** 0.6, 'grin': h_ * np.sqrt(np.clip(1 - u * u, 0, 1)), 'o': h_ * np.sqrt(np.clip(1 - u * u, 0, 1))}[mouth]
        full = (slice(0, A.h), slice(0, A.w))
        in_ = (np.abs(u) < 1) & (v > top) & (v < bot)
        A.blend(full, (np.abs(u) < 1.09) & (v > top - 1.7) & (v < bot + 1.7), INK), A.blend(full, in_, (122, 22, 52))
        A.blend(full, in_ & (v > bot - h_ * 0.55), (236, 104, 112))
        if mouth in ('grin', 'wail'):
            A.blend(full, in_ & (v < top + 4.2), (255, 252, 246))
    return A


DK_ = (110, 34, 56)
