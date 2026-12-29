"""The scratching hand, modelled in 3D from rounded bones that melt into each other, then drawn in the pixel palette.
x right, y down, z towards the viewer; the index fingertip touches the skin near (0, 0)."""
import math, sys
import numpy as np
from px import *
from outside import SKIN, NAIL

SLEEVE = ramp((34, 128, 140), 9, sh=(16, 30, 74), hi=(214, 250, 220))
CUFF = ramp((246, 178, 70), 8, sh=(130, 52, 60), hi=(255, 246, 196))
PINKN = ramp((232, 148, 136), 9, sh=(150, 62, 84), hi=(255, 226, 210))
FREE = ramp((244, 214, 190), 8, sh=(150, 90, 96), hi=(255, 246, 230))
L3 = np.array([-0.42, -0.70, 0.58])
L3 = L3 / np.linalg.norm(L3)


def V(*a):
    return np.array(a, float)


def unit(v):
    return v / np.linalg.norm(v)


def bone(p, a, b, ra, rb):
    """distance to a rounded bone from a to b; also how far along it we are"""
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    q = p - a - t[:, None] * d
    return np.sqrt((q * q).sum(1)) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def plate(p, a, b, r, dors, back, ext, th, half=0.42):
    """a fingernail: a curved plate wrapped on the back of the last bone, sticking out a little past the tip"""
    ax = unit(b - a)
    q = p - b
    s = q @ ax
    rad = q - s[:, None] * ax
    rr = np.sqrt((rad * rad).sum(1)) + 1e-9
    side = (rad @ dors) / rr                              # 1 = straight on the back of the finger
    lift = r * 0.98 - 0.10 * np.maximum(s, 0)
    ang = np.arccos(np.clip(side, -1, 1)) * r
    lim = half * math.pi * 0.5 * r * 1.25
    m = (s - (ext - back) / 2) / ((ext + back) / 2)       # rounded outline: soft root, gently curved free edge
    edge = (np.abs(ang / lim) ** 2.8 + np.abs(m) ** np.where(m > 0, 3.6, 2.4)) ** (1 / 2.8) - 1
    return np.maximum(np.abs(rr - lift) - th, edge * lim * 0.8), s


def march(sdf, x0, y0, x1, y1, z0, steps=70):
    w, h = x1 - x0, y1 - y0
    Y, X = np.mgrid[0:h, 0:w]
    P = np.stack([X.ravel() + x0 + 0.5, Y.ravel() + y0 + 0.5, np.full(w * h, float(z0))], 1)
    live = np.arange(w * h)
    hit = np.zeros(w * h, bool)
    for _ in range(steps):
        d = sdf(P[live])[0]
        done = d < 0.12
        hit[live[done]] = True
        P[live, 2] -= np.where(done, 0, d * 0.86)
        live = live[~done & (P[live, 2] > -z0 - 40)]
        if len(live) == 0:
            break
    i = np.flatnonzero(hit)
    p = P[i]
    e = 0.45
    n = np.stack([sdf(p + e * np.eye(3)[k])[0] - sdf(p - e * np.eye(3)[k])[0] for k in range(3)], 1)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    occ = np.zeros(len(i))
    for dist, k in ((3, 0.5), (8, 0.3), (16, 0.2)):       # creases and gaps between fingers go dark
        occ += k * np.clip(1 - sdf(p + n * dist)[0] / dist, 0, 1)
    sh = np.ones(len(i))                                  # soft shadow of one part on another
    for dist in (6, 12, 20, 32, 46):
        sh = np.minimum(sh, np.clip(0.5 + sdf(p + n * 1.5 + L3 * dist)[0] / (dist * 0.5), 0, 1))
    _, mat, u = sdf(p)
    lam = np.clip(n @ L3, 0, 1)
    v = 0.30 + 0.60 * lam * (0.45 + 0.55 * sh) - 0.30 * occ + 0.07 * n[:, 2]
    v = np.where((n[:, 1] < -0.72) & (n[:, 2] < 0.55) & (sh > 0.5), v + 0.14, v)     # sunset rim
    A = Art(x0, y0, x1, y1)
    return A, i, p, n, v, mat, u


def finish(A, i, col, ink=(74, 26, 46)):
    A.rgb.reshape(-1, 3)[i] = col
    A.a.reshape(-1)[i] = 255
    A.outline(ink)
    return A


# finger: knuckle, middle joint, last joint, tip, thickness; from the little finger (far) to the index (near)
FING = [((78, -118, -30), (-26, -92, -30), (-48, -50, -30), (-52, -9, -28), 0.80),
        ((92, -128, -12), (-4, -112, -12), (-32, -62, -12), (-36, -10, -11), 0.95),
        ((108, -127, 8), (20, -114, 9), (-9, -64, 10), (-14, -10, 10), 1.0),
        ((120, -114, 28), (44, -94, 31), (16, -50, 33), (10, -10, 33), 0.96)]


def claw(f=0.5):
    """f 0..1: one scratch, fingers reaching out (0) to pulled in (1)"""
    g = f - 0.5
    lift = 0.0
    fs = []
    for i, (m, a, b, c, k) in enumerate(FING):
        ph = g + 0.06 * (i - 1.5)
        fs.append((V(*m), V(*a) + V(7 * ph, -5 * ph, 0), V(*b) + V(16 * ph, 1 * ph, 0), V(*c) + V(26 * ph, lift, 0), k))
    wrist, elbow = V(196, -150, 0), V(330, -224, -6)
    th = [V(176, -112, 34), V(122, -72, 50), V(80, -52, 54), V(52, -36 + 3 * g, 52)]
    cuff_d = unit(elbow - wrist)
    c0 = wrist + cuff_d * 34

    def sdf(p):
        palm = bone(p, wrist, elbow, 30, 34)
        for i, (m, *_r) in enumerate(fs):
            w = wrist + V(0, 6 - 4 * i, (i - 1.5) * 13)
            palm = smin(palm, bone(p, m, w, 19 * (0.86 if i == 0 else 1), 24), 11)
        palm = smin(palm, bone(p, th[0], V(150, -100, 22), 24, 22), 16)
        best = palm
        mat = np.zeros(len(p), int)
        u = np.zeros(len(p))
        nails = []
        for (m, a, b, c, k) in fs:
            d = smin(bone(p, m, a, 19 * k, 16.4 * k), bone(p, a, b, 16.6 * k, 14.2 * k), 5)
            d = smin(d, bone(p, b, c, 14.4 * k, 11.4 * k), 4)
            for j, r in ((a, 16.8), (b, 14.6)):           # wrinkles over the joints
                q = p - j
                near = np.exp(-(q * q).sum(1) / (11 * k) ** 2)
                d = d + near * 0.8 * np.maximum(0, np.sin((q @ unit(c - a)) * 1.25))
            d = smin(d, palm, 13)
            best = np.minimum(best, d)
            ax = unit(c - b)
            nails.append((b, c, 12.4 * k, unit(np.array([-(-ax[1]) * -1, ax[0] * -1, 0]) * 1.0 + V(0, 0, 0.75)), 21 * k, 14.5 * k))
        d = smin(bone(p, th[0], th[1], 22, 18), bone(p, th[1], th[2], 17.5, 15.5), 7)
        d = smin(smin(d, bone(p, th[2], th[3], 15.8, 12), 5), palm, 14)
        best = np.minimum(best, d)
        ax = unit(th[3] - th[2])
        nails.append((th[2], th[3], 13.2, unit(V(ax[1], -ax[0], 0) + V(0, 0, 1.1)), 19, 14.5))
        for (b, c, r, dors, bk, ex) in nails:
            nd, s = plate(p, b, c, r, dors, bk, ex, 1.0)
            t = nd < best
            best = np.where(t, nd, best)
            mat = np.where(t, 1, mat)
            u = np.where(t, (s + bk) / (bk + ex), u)
        q = p - c0                                         # sleeve with a ribbed cuff
        s = q @ cuff_d
        rad = np.sqrt(((q - s[:, None] * cuff_d) ** 2).sum(1))
        cu = np.maximum(np.abs(s - 13) - 13, rad - 41 - 1.2 * np.sin(s * 0.9))
        sl = np.maximum(24 - s, rad - 49 - 2.5 * np.sin(s * 0.16 + p[:, 1] * 0.05) - 0.05 * s)
        for dd, mm in ((cu - 2, 2), (sl - 2, 3)):
            t = dd < best
            best, mat, u = np.where(t, dd, best), np.where(t, mm, mat), np.where(t, s, u)
        return best, mat, u

    A, i, p, n, v, mat, u = march(sdf, -100, -300, 330, 14, 110)
    col = tone(v, SKIN)
    col = np.where((mat == 1)[:, None], tone(v + 0.02 + np.where(u < 0.2, 0.08, 0), PINKN), col)
    col = np.where(((mat == 1) & (u > 0.84))[:, None], tone(v + 0.03, FREE), col)
    q = p - c0
    ang = np.arctan2(q[:, 2], q @ np.array([-cuff_d[1], cuff_d[0], 0]))
    col = np.where((mat == 2)[:, None], tone(v - 0.12 * (np.sin(ang * 34) > 0.2), CUFF), col)
    col = np.where((mat == 3)[:, None], tone(v - 0.05 * (np.sin(ang * 60 + u * 1.2) > 0.6), SLEEVE), col)
    return finish(A, i, col)


def fingertip():
    """the same finger, enormous, as the skin sees it: nail in front, soft pad behind. Nail edge at (0, 0)"""
    ax = unit(V(-0.34, 0.94, 0))
    R = 58
    c = V(50, -60, 0)
    b = c - ax * 128
    a = b + V(118, -190, 0)
    dors = unit(V(-ax[1], ax[0], 0) + V(0, 0, 0.42))

    def sdf(p):
        d = smin(bone(p, b, c, R + 9, R - 3), bone(p, a, b, R + 20, R + 10), 20)
        q = p - b
        d = d + 2.4 * np.exp(-(q * q).sum(1) / 60 ** 2) * np.maximum(0, np.sin((q @ ax) * 0.34))
        nd, s = plate(p, b, c, R + 1.5, dors, 66, R + 24, 2.6, 0.54)
        t = nd < d
        return np.where(t, nd, d), np.where(t, 1, 0), np.where(t, s, (p - c) @ ax)

    A, i, p, n, v, mat, s = march(sdf, -110, -420, 270, 16, 150, 90)
    q = p - c
    rid = np.sin(np.hypot((q @ ax) - 6, q @ V(ax[1], -ax[0], 0) * 0.8 - 20) * 0.95)    # fingerprint
    pad = (n @ dors < 0.05) & (s > -70)
    col = tone(v - 0.075 * (pad & (rid > 0.25)), SKIN)
    moon = (s < -46) & (mat == 1)
    free = s > R * 0.72 - 0.004 * ((q @ V(0, 0, 1)) ** 2)
    streak = 0.035 * np.sin((p @ np.cross(ax, dors)) * 0.8)
    col = np.where((mat == 1)[:, None], tone(v + 0.02 + streak + 0.08 * moon, PINKN), col)
    col = np.where(((mat == 1) & free)[:, None], tone(v + 0.06 + streak, FREE), col)
    return finish(A, i, col, (60, 20, 40))


if __name__ == '__main__':
    from PIL import Image
    sh = Image.new('RGB', (1500, 900), (250, 190, 140))
    for k, f in enumerate((0.0, 1.0)):
        im = up(claw(f).image(), 2)
        sh.paste(im.crop((0, 60, 740, 628)), (k * 720, 0), im.crop((0, 60, 740, 628)))
    im = up(fingertip().image(), 1)
    sh.paste(im, (400, 480), im)
    sh.save('h1.png')
