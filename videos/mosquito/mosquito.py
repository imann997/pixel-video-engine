"""The thief. A female Aedes mosquito in macro, facing left, with her mouth at world (0, 0) when she is biting."""
import math
import numpy as np
from px import *

BODY = ramp((74, 60, 78), 8, sh=(18, 10, 30), hi=(236, 206, 190))
WHITE = ramp((206, 204, 214), 8, sh=(70, 58, 100), hi=(255, 255, 250))
THX = ramp((104, 76, 74), 8, sh=(24, 12, 34), hi=(250, 212, 170))
LEG = ramp((62, 48, 66), 6, sh=(16, 8, 28), hi=(222, 188, 178))
LEGF = ramp((44, 34, 54), 6, sh=(14, 8, 28), hi=(120, 96, 120))
WHF = ramp((132, 126, 150), 6, sh=(50, 40, 76), hi=(190, 180, 200))
BLOOD = ramp((196, 28, 40), 9, sh=(64, 4, 34), hi=(255, 190, 150))
EYE = ramp((44, 96, 92), 8, sh=(14, 12, 40), hi=(190, 255, 214))
GOLDC = ramp((176, 116, 62), 7, sh=(52, 20, 40), hi=(255, 226, 160))
OUTL = (20, 10, 26)


def banded(period, on, off=0.0):
    return lambda s, q, side: (np.where(((s + off) % period) < on, 1, 0), 0.0)


def leg(A, pts, far=False, r=(2.3, 1.7, 1.2, 0.9)):
    """femur, tibia, foot: thick to thin, with the white knee and foot bands of an Aedes"""
    pal = [LEGF, WHF] if far else [LEG, WHITE]
    a, b, c, d = pts
    A.tube([a, b], [r[0], r[1]], pal, tex=lambda s, q, side: (np.where(s > math.dist(a, b) - 4, 1, 0), 0))
    A.tube([b, c], [r[1], r[2]], pal, tex=lambda s, q, side: (np.where(s < 3, 1, 0), 0))
    foot = curve([c, ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2 + (1.5 if d[1] > c[1] - 6 else -3)), d], 12)
    A.tube(foot, np.linspace(r[2], r[3], len(foot)), pal, tex=banded(9, 4))


def mosquito(drop=0.0, fill=0.0, fly=0.0, wing=0.0, bow=0.0, t=0.0, sheath=True):
    """drop: how far she has sunk towards the skin (needles going in), 0..26.  fill: belly 0..1.
    fly: 0 standing, 1 in the air (legs hang, wings a blur).  wing: 0..1 wing phase.  bow: sheath folding back 0..1"""
    A = Art(-96, -190, 236, 26)
    o = drop
    hx, hy = 15 - 0.05 * o, -58 + o                    # head
    tx, ty = 47, -79 + o * 0.8                         # thorax
    ax0, ay0 = 62, -72 + o * 0.75
    sag = 7 * fill
    abd = curve([(ax0, ay0), (88, -67 + o * 0.6 + sag * 0.4), (120, -58 + o * 0.45 + sag), (152, -47 + o * 0.35 + sag * 0.7),
                 (172, -41 + o * 0.3 + sag * 0.3)], 40)
    n = len(abd)
    k = np.linspace(0, 1, n)
    rad = (8.5 + 3.0 * np.sin(np.pi * np.clip(k * 1.05, 0, 1))) * (1 - 0.72 * k ** 5) + fill * 12.5 * np.sin(np.pi * np.clip(k * 0.98 + 0.03, 0, 1)) ** 0.75

    def J(stand, air):
        return tuple((stand[i][0] * (1 - fly) + air[i][0] * fly, stand[i][1] * (1 - fly) + air[i][1] * fly) for i in range(4))
    sw = 3 * math.sin(t * 9) * fly
    hip = [(40, ty + 11), (48, ty + 14), (57, ty + 11)]
    # ---- far side ----
    leg(A, J((hip[0], (24, -112 + o * 0.5), (-18, -8), (-34, -1)), (hip[0], (20, ty + 26), (30 + sw, ty + 62), (20 + sw, ty + 84))), True)
    leg(A, J((hip[1], (74, -118 + o * 0.5), (92, -10), (112, -2)), (hip[1], (66, ty + 34), (76 + sw, ty + 74), (68 + sw, ty + 98))), True)
    leg(A, J((hip[2], (108, -112 + o * 0.5), (160, -88 + o * 0.3), (204, -128 + o * 0.2)), (hip[2], (96, ty + 26), (128 + sw, ty + 60), (156 + sw, ty + 86))), True)
    # ---- wings ----
    root = (tx + 5, ty - 9)
    if fly > 0.5:
        for (ph, al, far) in ((0.0, 74, True), (0.33, 60, False), (0.66, 48, False)):
            a = math.sin((wing + ph) * 2 * math.pi)
            tip = (root[0] + 74, root[1] - 58 * a - 24)
            mid1 = (root[0] + 30, root[1] - 44 * a - 26)
            mid2 = (root[0] + 58, root[1] - 26 * a - 4)
            A.poly(curve([root, mid1, tip, mid2, root], 28), (226, 232, 250) if not far else (170, 178, 214), al)
            A.line(curve([root, mid1, tip], 16), (240, 240, 255), 0.6, al + 50)
    # ---- abdomen: seven segments, white bands, skin stretching red as she fills ----
    ln = np.sum(np.hypot(*np.diff(abd, axis=0).T))
    seg = ln / 7.2
    thin = mix((74, 60, 78), (196, 28, 40), min(1, fill * 1.35))
    bpal = ramp(thin, 9, sh=(40, 4, 30) if fill > .3 else (18, 10, 30), hi=(255, 196, 170) if fill > .3 else (236, 206, 190))

    def atex(s, q, side):
        p = (s % seg) / seg
        band = (p < 0.24 - 0.10 * fill) & (s > 3) & (side < 0.55)
        belly = (side > 0.45) & (fill < 0.35)
        crease = np.where(p > 0.93, -0.16, 0.0)
        glow = np.where((side > -0.2) & (side < 0.6), 0.10 * fill, 0)
        plate = np.where((side < -0.55) & (p > 0.24), -0.22 * fill, 0)
        return np.where(band | (belly & (p > .3) & (p < .8)), 1, 0), crease + glow + plate
    A.tube(abd, rad, [bpal, WHITE], tex=atex, amb=0.26, dif=0.80)
    if fly <= 0.5:                                       # wings folded flat over the back
        for (dy, al, col) in ((-3, 70, (150, 150, 190)), (0, 92, (208, 206, 230))):
            tip = (abd[-1][0] + 12, abd[-1][1] - 17 + dy - fill * 4)
            up_ = (108, ty - 6 + dy - fill * 9)
            A.poly(curve([root, up_, (150, ty + 9 + dy - fill * 7), tip, (140, ty + 25 + dy - fill * 4), (92, ty + 13 + dy - fill * 3), root], 42), col, al)
        for (a_, b_) in (((108, ty - 5), (tipx := abd[-1][0] + 10, abd[-1][1] - 17)), ((100, ty + 3), (tipx - 14, abd[-1][1] - 14)), ((96, ty + 8), (tipx - 34, abd[-1][1] - 14))):
            A.line(curve([root, (a_[0], a_[1] - fill * 8), (b_[0], b_[1] - fill * 4)], 20), (244, 240, 255), 0.55, 150)
    # ---- thorax: hump with the white "lyre" marking ----
    A.tube([(tx + 9, ty + 5), (tx - 2, ty + 1), (tx - 9, ty + 7)], [13, 15.5, 9.5], [THX, WHITE],
           tex=lambda s, q, side: (np.where((np.abs(side + 0.30 - 0.02 * s) < 0.075) | (np.abs(side - 0.38) < 0.07) & (((s * 1.0) % 7) < 4), 1, 0),
                                   0.10 * np.sin(s * 1.9 + side * 9)))
    A.ball(tx + 11, ty - 8, 5, 4, THX)
    # neck, head
    A.tube([(tx - 11, ty + 8), (hx + 6, hy - 1)], [4.2, 3.6], BODY)
    A.ball(hx, hy, 11.5, 10.5, [BODY, WHITE], tex=lambda u, v, q: (np.where((v < -0.45) & (np.abs(u - .1) < 0.5) & (((u * 9 + v * 5) % 2) < 1.2), 1, 0), 0))
    ex, ey = hx - 2.5, hy + 0.5
    A.ball(ex, ey, 7.6, 8.4, EYE, tex=lambda u, v, q: (0, np.where(((np.floor(u * 7.6) + np.floor(v * 8.4)) % 2) == 0, 0.10, -0.05)), spec=0.05)
    # palps, antennae with their feathery whorls
    m = (hx - 8, hy + 7)                                 # mouth
    A.tube(curve([m, (m[0] - 6, m[1] + 6), (m[0] - 9, m[1] + 14)], 8), [1.9] * 8 + [1.4] if False else 1.7, [BODY, WHITE], tex=lambda s, q, side: (np.where(s > 10, 1, 0), 0))
    for (dx, dy, c) in ((-1, 0, (52, 40, 62)), (3, -4, (92, 70, 92))):
        wob = 1.2 * math.sin(t * 5 + dx)
        an = curve([(hx - 6 + dx, hy - 7 + dy), (hx - 22 + dx, hy - 20 + dy + wob), (hx - 46 + dx, hy - 22 + dy + 2 * wob)], 22)
        A.tube(an, np.linspace(1.3, 0.6, len(an)), ramp(c, 5))
        for i in range(3, len(an), 3):
            for sgn in (-1, 1):
                A.line([an[i], (an[i][0] - 5, an[i][1] + sgn * (6.5 - i * 0.16))], c, 0.42, 190)
    # ---- the sheath (labium): straight at first, bows backwards as the needles sink in ----
    if sheath:
        foot = (0.0, 0.0) if fly < 0.5 else (m[0] - 26, m[1] + 34)
        bx = 26 * bow
        pr = curve([m, ((m[0] + foot[0]) / 2 + bx, (m[1] + foot[1]) / 2 + 3 * bow), foot], 26)
        A.tube(pr, np.linspace(2.9, 2.3, len(pr)), [BODY, WHITE], tex=lambda s, q, side: (np.where((s > 21) & (s < 27), 1, 0), 0.06 * np.sin(s * 2.4)))
        A.ball(foot[0] + (1.6 if bow else 0), foot[1] - 1.6, 3.1, 2.6, THX)
    # ---- near side legs ----
    leg(A, J((hip[0], (6, -120 + o * 0.5), (-52, -9), (-76, -1)), (hip[0], (12, ty + 32), (14 + sw, ty + 72), (0 + sw, ty + 96))))
    leg(A, J((hip[1], (62, -128 + o * 0.5), (48, -9), (68, 0)), (hip[1], (52, ty + 40), (60 + sw, ty + 84), (48 + sw, ty + 110))))
    leg(A, J((hip[2], (122, -124 + o * 0.5), (182, -76 + o * 0.3), (226, -118 + o * 0.2)), (hip[2], (92, ty + 34), (122 + sw, ty + 74), (150 + sw, ty + 104))))
    A.outline(OUTL, 255)
    return A


def needles_top(drop, A=None):
    """the straight bundle from her mouth to the skin, seen once the sheath has bowed away"""
    A = Art(-10, -60, 20, 4)
    m = (15 - 0.05 * drop - 8, -58 + drop + 7)
    A.tube([m, (0.4, 0.5)], [1.5, 1.4], GOLDC)
    A.outline(OUTL)
    return A


if __name__ == '__main__':
    sh = Image.new('RGB', (1360, 900), (226, 140, 96))
    for i, kw in enumerate((dict(), dict(drop=22, bow=1), dict(drop=22, bow=1, fill=1), dict(fly=1, wing=.1))):
        A = mosquito(**kw)
        im = up(A.image(), 2)
        sh.paste(im, ((i % 2) * 680, (i // 2) * 440), im)
    sh.save('mosq.png')
