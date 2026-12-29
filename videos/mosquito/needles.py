"""Her mouth, up close: six separate tools that travel as one needle, and the soft sheath around them."""
import math
import numpy as np
from px import *

AMB = ramp((214, 146, 70), 9, sh=(76, 26, 44), hi=(255, 244, 190))
DK = ramp((150, 86, 56), 8, sh=(48, 16, 40), hi=(255, 210, 150))
SAW = ramp((196, 176, 170), 8, sh=(70, 44, 80), hi=(255, 255, 250))
SPIT = ramp((92, 214, 160), 7, sh=(16, 90, 100), hi=(230, 255, 216))
SHE = ramp((92, 74, 92), 9, sh=(24, 12, 36), hi=(244, 214, 196))
SHW = ramp((208, 204, 214), 8, sh=(80, 64, 108), hi=(255, 255, 250))
BLD = ramp((206, 30, 44), 8, sh=(84, 4, 40), hi=(255, 186, 160))
INK = (30, 10, 28)


def scales(s, q, side):
    row = np.floor(s / 5)
    k = ((side * 6 + (row % 2) * 0.5) % 1)
    return 0, np.where((s % 5) < 1.1, -0.17, 0) + np.where(k < 0.16, -0.10, 0)


def sheath(tip, lean, bow, h=330):
    """the soft cover, standing on the skin at tip; bow 0..1 folds it back in a loop while the needles go down"""
    x, y = tip
    A = Art(x - 60, y - h, x + 190, y + 14)
    c = curve([(x + lean * 0.9, y - h), (x + lean * 0.55 + 96 * bow, y - h * 0.62), (x + 74 * bow + 5, y - h * 0.28), (x + 4 + 6 * bow, y - 16), (x, y - 3)], 48)
    k = np.linspace(0, 1, len(c))
    A.tube(c, 17 - 5 * k, [SHE, SHW], tex=lambda s, q, side: (np.where((s % 128) > 104, 1, 0), scales(s, q, side)[1]))
    for sx in (-1, 1):                                    # the two little lips that feel the skin
        A.tube([(x + sx * 4, y - 17), (x + sx * 9, y - 8), (x + sx * 7, y - 1)], [8, 7.6, 4.6], ramp((150, 116, 118), 8, sh=(48, 20, 50), hi=(255, 226, 200)), tex=lambda s, q, side: (0, np.where((s % 3.4) < 1, -.12, 0)))
    A.outline(INK)
    return A


def bundle(path, t=0.0, saw=0.0, drink=0.0, spit=0.0, w=5.2):
    """the six tools as one flexible needle along path (last point = tip). saw: blades sliding; drink: blood going up"""
    P = np.asarray(path, float)
    d = P[-1] - P[-3]
    d = d / np.hypot(*d)
    nrm = np.array([-d[1], d[0]])
    m = 16
    A = Art(P[:, 0].min() - m, P[:, 1].min() - m, P[:, 0].max() + m, P[:, 1].max() + m)
    Q = P + 0.0
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-6)[:, None]
    Nn = np.c_[-T[:, 1], T[:, 0]]
    ph = math.sin(t * 2 * math.pi * 4) * 5.0 * saw
    for sg in (-1, 1):                                    # saw blades on both sides
        o = sg * ph
        S = Q + Nn * (w * 0.80) * sg
        S = np.vstack([S[:-1], [P[-1] + nrm * w * 0.55 * sg + d * (1 + o)]])
        A.tube(S, 1.9, SAW, amb=0.3)
        for j in range(6):
            b = P[-1] + d * (o - 3 - j * 4.2) + nrm * sg * (w * 0.80 + 1.4)
            A.poly([b - d * 1.9, b + d * 1.9, b + nrm * sg * 3.6 - d * 2.0], (240, 232, 226))
    rad = np.full(len(P), w * 0.86)
    rad[-1], rad[-2] = 0.8, w * 0.62
    tip = np.vstack([P, [P[-1] + d * 5]])
    A.tube(tip, np.r_[rad[:-1], w * 0.60, 0.5], AMB, amb=0.34, dif=0.6)
    if drink > 0:
        A.tube(P, w * 0.52, BLD, tex=lambda s, q, side: (0, np.where(((s + t * 150) % 13) < 6.5, 0.16, -0.16)), alpha=int(255 * min(1, drink)))
    else:
        A.tube(P[:-1], w * 0.34, DK, amb=0.24, dif=0.4)
    if spit > 0:
        A.tube(Q + Nn * w * 0.34, 0.9, SPIT, tex=lambda s, q, side: (0, np.where(((s - t * 60) % 10) < 5, 0.2, -0.1)))
    A.outline(INK)
    return A


ORDER = ('saw', 'mand', 'straw', 'spit', 'mand', 'saw')


def six(open_, lit=None, t=0.0, L_=440):
    """the reveal: one needle opens into six tools. open_ 0..1. lit = which kind is lit up (others dim)"""
    A = Art(-190, 0, 190, L_ + 44)
    top_y = 0
    sp = [-5.0, -3.0, 0.0, 1.0, 3.0, 5.0]
    xs = [-138, -84, -28, 28, 84, 138]
    lens = [L_ - 26, L_ - 10, L_ + 6, L_ - 4, L_ - 10, L_ - 26]
    for i in (0, 5, 1, 4, 3, 2):
        kind = ORDER[i]
        tx = sp[i] * 1.6 + (xs[i] - sp[i] * 1.6) * open_ + open_ * 1.6 * math.sin(t * 1.9 + i * 1.3)
        if kind == 'mand' and lit == 'mand':              # they pull the skin apart
            tx += (-1 if i < 3 else 1) * 7 * math.sin(t * 2 * math.pi)
        ln = (L_ - 6) + (lens[i] - L_ + 6) * open_
        c = curve([(sp[i] * 1.4, top_y - 6), (sp[i] * 1.4 + tx * 0.10, ln * 0.30), (tx * 0.80, ln * 0.62), (tx, ln - 46), (tx, ln)], 40)
        on = 1.0 if lit in (None, kind) else 0.42
        am, df = 0.30 * on + 0.02, 0.66 * on
        sg = -1 if i < 3 else 1
        if kind == 'saw':
            sl = math.sin(t * 2 * math.pi * 4 + i) * (4 if lit == 'saw' else 0)
            c = c + np.array([0, sl])
            A.tube(c, np.r_[np.full(len(c) - 6, 4.6), 5.4, 5.6, 5.2, 4.2, 2.6, 0.7], SAW, amb=am, dif=df)
            for j in range(9):
                b = np.array([tx + sg * 4.0, ln - 9 - j * 6.6 + sl])
                A.poly([b + (0, -3.2), b + (0, 3.4), b + (sg * 7.5, -4.2)], tuple(int(v * (0.4 + 0.6 * on)) for v in (250, 244, 240)))
        elif kind == 'mand':
            A.tube(c, np.r_[np.full(len(c) - 7, 2.6), 3.2, 4.4, 5.4, 5.0, 3.4, 1.8, 0.5], DK, amb=am, dif=df)
        elif kind == 'straw':
            A.tube(c, np.r_[np.full(len(c) - 3, 11.0), 9.6, 6.0, 1.4], AMB, amb=am, dif=df)
            A.tube(c[:-3], 6.0, ramp((110, 40, 46), 6) if lit != 'straw' else BLD, amb=0.22 * on + 0.02, dif=0.5 * on, tex=(lambda s, q, side: (0, np.where(((s + t * 220) % 26) < 13, 0.2, -0.1))) if lit == 'straw' else None)
        else:
            A.tube(c, np.r_[np.full(len(c) - 3, 6.0), 5.4, 4.0, 2.0], ramp((196, 170, 120), 8, sh=(66, 36, 50), hi=(255, 250, 210)), amb=am, dif=df)
            A.tube(c[:-1], 2.3, SPIT, amb=am, dif=df, tex=lambda s, q, side: (0, np.where(((s - t * 90) % 18) < 9, 0.18, -0.12) if lit == 'spit' else 0))
            if lit == 'spit':
                k = (t * 2) % 1
                A.ball(tx, ln + 5 + 26 * k * k, 4.4 - 1.2 * k, 5.4 - k, SPIT, spec=0.06)
    A.outline(INK)
    return A


if __name__ == '__main__':
    from PIL import Image
    sh = Image.new('RGB', (1500, 760), (18, 30, 52))
    x = 0
    for a in (six(0), six(1), six(1, 'saw', 0.3), six(1, 'spit', 0.3)):
        im = up(a.image(), 1)
        sh.paste(im, (x, 0), im)
        x += 330
    p = curve([(0, -40), (0, 40), (-8, 90), (-50, 130)], 30)
    for i, a in enumerate((bundle(p, 0.1, 1), bundle(curve([(0, -40), (0, 40), (4, 90), (0, 130)], 30), 0.1, 0, 1, 1), sheath((0, 0), 20, 0, 200), sheath((0, 0), 20, 1, 200))):
        im = up(a.image(), 1 if i > 1 else 2)
        sh.paste(im, (60 + i * 260, 500), im)
    sh.save('need.png')
