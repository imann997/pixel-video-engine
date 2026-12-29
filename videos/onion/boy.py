"""The boy who asks: normal proportions at a real cutting board. His hair stands up in a question mark, and snaps into an exclamation mark when he gets it.
World units: art pixels. The table's back edge is at y = 62, he stands behind it."""
import math
from functools import lru_cache
import numpy as np
import px
import face as K
import handmesh as HM
from hand import bone, smin, V, unit
from sdf import ell, smax, rx, ry, rz, render
from outside import SKIN
INK = (48, 16, 44)
HAIR = px.ramp((236, 108, 36), 11, sh=(98, 20, 52), hi=(255, 226, 120))
HOOD = px.ramp((78, 122, 226), 11, sh=(26, 24, 98), hi=(196, 232, 255))
TEE = px.ramp((244, 236, 228), 8, sh=(140, 110, 150), hi=(255, 255, 255))
H0 = V(0, -112, 0)
K.H0 = H0                                                                    # tears are placed with face.spot()
K.HAIR = px.ramp((206, 84, 32), 9, sh=(98, 22, 44), hi=(255, 178, 84))            # brows


def bez(P, n):
    P, T = [V(*q) for q in P], np.linspace(0, 1, n)[:, None]
    return (1 - T) ** 3 * P[0] + 3 * T * (1 - T) ** 2 * P[1] + 3 * T * T * (1 - T) * P[2] + T ** 3 * P[3]


def soft(p, Q, W, k=2.6):
    """a tapering strand without steps"""
    d = np.array([bone(p, Q[i], Q[i + 1], W[i], W[i + 1]) for i in range(len(Q) - 1)])
    m = d.min(0)
    return m - k * np.log(np.exp(-(d - m) / k).sum(0)) + k * 0.9


def chain(p, Q, W):
    return np.min([bone(p, Q[i], Q[i + 1], W[i], W[i + 1]) for i in range(len(Q) - 1)], 0)


# four points and the greatest width of every lock, from the crown outwards
LOCKS = [((-24, -70, 12), (12, -92, 44), (62, -70, 58), (66, -14, 48), 21), ((-24, -70, 22), (-6, -88, 62), (34, -62, 82), (45, -24, 68), 20), ((-24, -68, 26), (-16, -80, 66), (12, -54, 84), (19, -19, 77), 19),
         ((-24, -66, 26), (-34, -74, 62), (-20, -52, 80), (-9, -27, 77), 15), ((-28, -66, 18), (-52, -74, 50), (-46, -46, 66), (-37, -21, 68), 16), ((-28, -66, 6), (-70, -74, 32), (-68, -40, 48), (-62, -8, 48), 17),
         ((-14, -66, -14), (-74, -84, 8), (-88, -44, 12), (-84, 2, 16), 17), ((16, -66, -8), (72, -80, 14), (86, -40, 20), (83, 4, 18), 18), ((-10, -66, -24), (-66, -92, -12), (-98, -60, -8), (-99, -34, -10), 15),
         ((14, -66, -24), (70, -90, -12), (96, -52, -8), (101, -30, -10), 16)]
MARK_ = [np.array(q, float) for q in ([(0, -14), (1, -24), (8, -34), (18, -43), (24, -54), (22, -67), (11, -77), (-4, -78), (-16, -71), (-22, -60)], [(0, -14), (0, -22), (0, -30), (0, -38), (0, -46), (0, -54), (0, -62), (0, -70), (0, -78), (0, -84)])]
WID_ = [np.array([4.5, 7.5, 9, 9.5, 9.8, 9.8, 9.5, 9, 8, 5.5]), np.array([4, 5.5, 6.8, 8, 9, 10, 11, 11.6, 11.4, 9])]


def spline(P, n=26):
    """a smooth line through the points, always n long"""
    P = np.asarray(P, float).reshape(len(P), -1)
    E = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    u = np.linspace(0, len(P) - 1 - 1e-6, n)
    i, t = u.astype(int), (u % 1)[:, None]
    a, b, c, d = E[i], E[i + 1], E[i + 2], E[i + 3]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def head_sdf(p, m, u):
    """m: 0 = ?, 1 = !. u: how much of his hair has gone up into the sign: 0 = a normal mop, 1 = bald"""
    skin = smin(ell(p, V(0, -6, 0), V(69, 73, 66))[0], ell(p, V(0, 30, 10), V(69, 41, 55))[0], 14)          # a pear: narrow on top, full cheeks
    skin = smin(skin, ell(p, V(0, 27, 70), V(12.5, 10.5, 11))[0], 4)
    for s in (-1, 1):                                                        # ears like handles
        skin = smin(skin, ell(p, V(s * 79, 12, -6), V(20, 24, 8))[0], 7)
        skin = smax(skin, -ell(p, V(s * 85, 12, 2), V(10, 15, 5))[0], 3)
    best, mat = skin, np.zeros(len(p), int)
    hair = np.full(len(p), 1e3)
    if u < 1:
        cap = ell(p, V(0, -14, -12), V(76, 76, 72))[0]
        front = np.maximum(-(p[:, 2] - 8 + 0.35 * (p[:, 1] + 20)), -52 - p[:, 1])
        cap = smax(smax(cap, -front, 5), p[:, 1] - (22 - 98 * u), 5)
        hair = np.minimum(hair, cap)
        for a, b, c, d, w in LOCKS:                                          # every lock is pulled back to the crown
            Q = spline(bez((a, b, c, d), 14)[:, :], 14)
            T = np.linspace(0, 1 - u, 14) * 13
            Q = np.stack([np.interp(T, np.arange(14), Q[:, k]) for k in range(3)], 1)
            hair = smin(hair, soft(p, Q, (1 - 0.35 * u) * w * np.interp(np.linspace(0, 1, 14), [0, 0.3, 0.6, 0.85, 1], [0.7, 1, 0.94, 0.60, 0.10])), 4.5)
    if u > 0.65:                                                             # what is left: a tuft over each ear
        for s in (-1, 1):
            for x, y, z, w in ((70, -13, 2, 6.5), (73, -20, -4, 6), (76, -9, -8, 6)):
                hair = smin(hair, np.sqrt(((p - V(s * x, y, z)) ** 2).sum(1)) - w * min(1, 0.55 + (u - 0.65) * 2), 2)
    if u > 0:
        D = V(2, -91, 0)
        hair = np.minimum(hair, np.sqrt(((p - D) ** 2).sum(1)) - 13 * min(1, u * 2))              # the dot sits on his head
        q = spline(MARK_[0] * (1 - m) + MARK_[1] * m)
        wd = spline(WID_[0] * (1 - m) + WID_[1] * m)[:, 0]
        n = max(3, int(round(26 * u)))
        q, wd = q[:n], wd[:n] * (0.75 + 0.45 * u) * np.where(np.arange(n) > n - 3, 0.85 if u < 1 else 1, 1)
        hair = np.minimum(hair, soft(p, np.c_[q[:, 0] + D[0], q[:, 1] + D[1] - 4 + 34 * max(0.0, 1 - 1.7 * u), np.zeros(n)], 1.05 * wd))
    t = hair < best
    return np.where(t, hair, best), np.where(t, 1, mat), np.zeros(len(p))


@lru_cache(90)
def head_art(yaw, pitch, roll, style=0):
    """style: 0..8 = bald with a sign, from ? to !. 100..120 = the hair goes up, from the mop to the ?"""
    m, u = (1.0, (style - 200) / 20) if style >= 200 else (0.0, (style - 100) / 20) if style >= 100 else ((style or 0) / 8, 1.0)
    cam = lambda p: ry(rx(rz(p, -roll / 80), -pitch / 80), -yaw / 80)

    def look(q, v, mat, _):
        strand = np.sin(np.hypot(q[:, 0] + 24, q[:, 1] + 74) * 0.02 + np.arctan2(q[:, 0] + 24, q[:, 1] + 96) * 26)
        shine = 0.30 * (np.hypot((q[:, 0] + 26) / 15, (q[:, 1] + 58) / 8) < 1) * (q[:, 2] > 0) + 0.30 * (np.hypot((q[:, 0] + 45) / 4.5, (q[:, 1] + 44) / 4) < 1) * (q[:, 2] > 0)
        return v + np.where(mat == 1, 0.05 * strand - 0.02, 0.09 - 0.05 * (q[:, 1] > 58) + shine * (u > 0.75))
    return render(lambda p: head_sdf(p, m, u), [SKIN, HAIR], box=(-128, -204, 128, 96), z0=120, extra=look, cam=cam)


def _eye(A, cx, cy, w, h, o, look, s, red, water, brow, squeeze, _draw=K.draw_eye):
    """his right brow always sits a little higher: he never quite believes it"""
    _draw(A, cx, cy, w, h, o, look, s, red, water, (brow[0] - (6 if s > 0 else 0), brow[1] - (2.5 if s > 0 else 0)), squeeze)


K.draw_eye = _eye
K.head_art = head_art


@lru_cache(90)
def head(*how, mark=100):
    """how = mood, yaw, pitch, roll, open, look x, look y, water, red. Adds the red nose and the gap between his teeth"""
    B = K.head(*how, style=mark)
    A = px.Art(B.x0, B.y0, B.x0 + B.w, B.y0 + B.h)
    A.rgb[:], A.a[:] = B.rgb, B.a
    mood, yaw, pitch, roll = how[:4]
    at = lambda x, y, z: K.turn(np.array([[x, y, z]], float), yaw / 80, pitch / 80, roll / 80)[0]
    X, Y = A.grid()
    F = (slice(0, A.h), slice(0, A.w))
    from PIL import Image as Im, ImageFilter
    calm = np.asarray(Im.fromarray(A.rgb).filter(ImageFilter.MedianFilter(7)))
    for sd in (-1, 1):
        e = at(sd * 69, 14, 6)
        z_ = (np.abs(X - e[0]) < 8) & (Y > e[1] - 17) & (Y < e[1] + 21) & (A.rgb.astype(int).sum(-1) < calm.astype(int).sum(-1) - 90) & (calm.astype(int).sum(-1) > 330)
        A.rgb[z_ & (A.a > 0)] = calm[z_ & (A.a > 0)]
    n = at(0, 28, 80)
    q = np.hypot((X - n[0]) / 12.5, (Y - n[1]) / 10.5)
    A.blend(F, (q < 1) & (q > 0.0), (236, 92, 84), (np.clip(1.35 - q, 0, 1) * 6).astype(int) * 22)
    if mark <= 8 or 118 < mark < 200 or mark > 218:                                              # a bald head shines
        for x, y, z, a, b, k in ((-30, -50, 46, 13, 6.5, -0.62), (-47, -31, 42, 4, 3, -0.8)):
            c = at(x, y, z)
            U, W = (X - c[0]) * math.cos(k) + (Y - c[1]) * math.sin(k), -(X - c[0]) * math.sin(k) + (Y - c[1]) * math.cos(k)
            A.blend(F, np.hypot(U / a, W / b) < 1, (255, 248, 226), 215)
    x, y, _ = at(0, 48, 64)
    if mood in ('calm', 'proud'):                                            # two front teeth peep out of the smile
        for a, b in ((-5.6, -0.9), (0.9, 5.6)):
            A.blend(F, (X > x + a - 1) & (X < x + b + 1) & (Y > y + 2) & (Y < y + 9.4), INK)
            A.blend(F, (X > x + a) & (X < x + b) & (Y > y + 3.4) & (Y < y + 8.4), (255, 250, 240))
    elif mood == 'grin':
        A.blend(F, (np.abs(X - x) < 1.3) & (Y > y - 0.6) & (Y < y + 5.2), (122, 22, 52))
    return A


K.STYLE = 0
SH = 58                                                                      # half the width of the shoulders


@lru_cache(None)
def torso():
    def sdf(p):
        body = smin(bone(p, V(-SH + 12, -6, -10), V(SH - 12, -6, -10), 25, 25), ell(p, V(0, 70, -8), V(66, 92, 40))[0], 18)
        neck = bone(p, V(0, -60, -8), V(0, -18, -8), 21, 22)
        best, mat = neck, np.zeros(len(p), int)
        t = body < best
        best, mat = np.where(t, body, best), np.where(t, 1, mat)
        tee = ell(p, V(0, -32, 2), V(27, 20, 25))[0]                          # white collar in the opening of the hood
        t = tee < best
        best, mat = np.where(t, tee, best), np.where(t, 2, mat)
        a = np.arctan2(p[:, 0], p[:, 2] + 8)
        r = np.hypot(p[:, 0] / 1.22, p[:, 2] + 8)
        hood = np.hypot(r - 36, (p[:, 1] + 28 - 17 * np.clip(np.cos(a), 0, 1) ** 3) / 1.1) - 11.5
        t = hood < best
        best, mat = np.where(t, hood, best), np.where(t, 1, mat)
        for s in (-1, 1):
            st = chain(p, np.array([V(s * 12, -2, 42), V(s * 14, 14, 38), V(s * 13, 34, 38)]), [2.6, 2.6, 3.6])
            t = st < best
            best, mat = np.where(t, st, best), np.where(t, 2, mat)
        return best, mat, np.zeros(len(p))
    return render(sdf, [SKIN, HOOD, TEE], box=(-100, -64, 100, 74), z0=110)


RC = 16.5                                                                    # radius of the open cuff: wider than any wrist


@lru_cache(200)
def sleeve(s, elbow, wrist, along, box):
    """soft sleeve: shoulder, elbow, and a ribbed cuff that is an OPEN tube. The hand comes out of it: see inside()"""
    a, e, w, d = V(s * SH, 0, -8), V(*elbow), V(*wrist), unit(V(*along))

    def sdf(p):
        up = smin(bone(p, a, e, 21, 17), bone(p, e, w - d * 9, 17, 15), 9)
        q = p - w
        t = q @ d
        up = smax(up, t + 7, 2)                                              # the arm ends inside the cuff
        r = np.sqrt(np.maximum((q * q).sum(1) - t * t, 0))
        cf = np.maximum(np.abs(t + 5.5) - 4.5, r - RC + 1.2) - 1.2
        k = cf < up
        return np.where(k, cf, up), np.where(k, np.where((t > -0.6) & (r < RC - 2.6), 2, 1), 0), np.zeros(len(p))

    def rib(p, v, mat, u):
        q = p - w
        side = unit(np.cross(d, V(0, 0, 1)))
        return v + np.where(mat == 1, 0.10 * np.sin((q @ side) * 1.5) - 0.03, 0)
    A, T = render(sdf, [HOOD, HOOD, px.ramp((34, 40, 96), 5, sh=(18, 14, 52), hi=(58, 74, 150))], box=box, z0=110, extra=rib), torso()
    X, Y = A.grid()                                                          # no line round the shoulder: arm and body are one piece of cloth
    near = np.hypot(X - a[0], Y - a[1]) < 34
    tx, ty = (X - T.x0).astype(int), (Y - T.y0).astype(int)
    on = (tx >= 1) & (tx < T.w - 1) & (ty >= 1) & (ty < T.h - 1)
    under = np.zeros(on.shape, bool)
    under[on] = (T.a[ty[on], tx[on]] > 0) & (T.a[ty[on], tx[on] - 1] > 0) & (T.a[ty[on], tx[on] + 1] > 0)
    dark = A.rgb.astype(int).sum(-1) < 170
    fold = np.where(s > 0, X < a[0] + 2, X > a[0] - 2) & (Y > a[1] + 14)      # only the fold at the armpit stays
    A.a[(A.a > 0) & near & under & dark & ~fold] = 0
    soft_ = px.soften((A.a > 0).astype(float), 6)
    k = np.clip((soft_ - 0.50) * 2.1, 0, 1) + np.clip((Y - a[1] - 22) / 22, 0, 1)
    k = np.floor(np.clip(k, 0, 1) * 6) / 6
    mix = (A.a > 0) & under & (np.hypot(X - a[0], Y - a[1]) < 58)
    A.rgb[mix] = (A.rgb[mix] * k[mix][:, None] + T.rgb[ty[mix], tx[mix]] * (1 - k[mix][:, None])).astype(np.uint8)
    return A


def inside(H, dx, dy, wrist, along):
    """the part of a hand that shows when its wrist sits in the cuff: everything in front of the opening, and what is seen through it"""
    d = unit(V(*along))
    f = np.hypot(d[0], d[1]) + 1e-9                                          # how much of the cuff's axis we see from the side
    ux, uy = d[0] / f, d[1] / f
    A = px.Art(H.x0, H.y0, H.x0 + H.w, H.y0 + H.h)
    A.rgb[:], A.a[:] = H.rgb, H.a
    X, Y = A.grid()
    X, Y = X + dx - wrist[0], Y + dy - wrist[1]
    t, n = X * ux + Y * uy, -X * uy + Y * ux
    R = RC - 2.2
    hole = (n / R) ** 2 + (t / max(0.12, abs(d[2])) / R) ** 2 < 1
    A.a[~((t > 0) & (np.abs(n) < 60) | hole)] = 0
    lum = A.rgb.astype(int).sum(-1)
    hollow = (A.a > 0) & (np.hypot(t, n) < RC + 5) & (lum < 400)              # the open end of the hand model: make it plain skin
    edge = np.zeros(hollow.shape, bool)                                      # but keep the drawn outline
    edge[1:-1, 1:-1] = (H.a[:-2, 1:-1] == 0) | (H.a[2:, 1:-1] == 0) | (H.a[1:-1, :-2] == 0) | (H.a[1:-1, 2:] == 0)
    A.rgb[hollow & ~edge] = (222, 150, 116)
    band = hole & (A.a > 0) & ~edge & (t < -0.25 * abs(d[2]) * R)             # a narrow shadow where the wrist leaves the cuff
    A.rgb[band] = (A.rgb[band] * np.array([0.84, 0.70, 0.72])).astype(np.uint8)
    return A


HS = 430                                                                     # size of the hands
KNIFE_AT = (-56, 92)                                                         # where the fist holds the handle


@lru_cache(None)
def fist():
    return HM.draw('right', [(60, 92, 50), (64, 94, 50), (67, 92, 48), (72, 98, 58)], (48, -10, 30, 40, 0), (0.50, 0.06, 0.85), (0.05, -0.85, 0.5), HS, (4, -8.5, 9.5), (-34, -36, 26, 26),
                   solids=[(HM.rod(-70, 70, 0, -2, 7.2, 0.05), None)], fat=1.1, trim=-0.022)


@lru_cache(None)
def holding():
    return HM.draw('left', [(26, 42, 24), (24, 38, 24), (28, 42, 24), (34, 46, 24)], (20, 25, 15, 20, 0), (-0.62, 0.42, 0.66), (0.18, -0.72, 0.66), HS, (29, 69, 24), (-16, 26, 86, 114), spread=(-1, 0, 3, 6), fat=1.2, trim=-0.022)


@lru_cache(None)
def knife(dull=0):
    """a normal kitchen knife, edge down, tip to the right. 0, 0 = where the fist sits"""
    A = px.Art(-40, -24, 128, 34)
    X, Y = A.grid()
    c, s = math.cos(0.05), math.sin(0.05)
    U, W = X * c + Y * s, -X * s + Y * c
    k = np.clip((U - 62) / 56, 0, 1)
    top, edge = -6 + 9 * k ** 2.4, 18 - 15 * k ** 2.2
    M = (U > 24) & (U < 118) & (W > top) & (W < edge)
    q = (W - top) / np.maximum(edge - top, 1)
    v = 0.56 + 0.12 * np.sin(U * 0.05) + 0.24 * np.exp(-((U + W * 0.8 - 62) / 6) ** 2) + 0.14 * np.exp(-((U + W * 0.8 - 78) / 3) ** 2)
    v = np.where(q > 0.74, v + 0.18, v)
    v = np.where(W < top + 1.5, 0.95, v)
    col = px.tone(np.clip(v * 0.72 - 0.03 if dull else v, 0, 0.99), K.STEEL).astype(float)
    if dull:                                                                 # rust and nicks
        rust = np.clip((px.vnoise(A.w, A.h, 11, 15, 3) - 0.40) * 5, 0, 0.86)[..., None]
        col = col * (1 - rust) + np.array([184, 82, 44.0]) * rust
        for u0 in (36, 50, 63, 78, 91):
            M &= np.hypot((U - u0) / 3.0, (W - (18 - 15 * max(0, (u0 - 62) / 56) ** 2.2)) / 3.2) > 1
    A.blend((slice(0, A.h), slice(0, A.w)), M, col)
    b = lambda u, w: (u * c - w * s, u * s + w * c)
    A.tube([b(20, 0), b(27, 0)], 7, K.STEEL)
    A.tube([b(u, 0.6 * math.sin(u * 0.1)) for u in np.linspace(-33, 20, 10)], np.r_[7.4, np.full(8, 7.0), 6.6], K.WOODY)
    A.outline((24, 18, 50))
    return A


@lru_cache(None)
def board():
    """a small board of light wood on the table"""
    A = px.Art(-118, 84, 118, 172)
    X, Y = A.grid()
    t = (Y - 90) / 66
    half = 88 + 14 * t
    dx = np.maximum(np.abs(X) - half + 9, 0)
    dy = np.maximum(np.maximum(97 - Y, Y - 149), 0)
    M = (np.hypot(dx, dy) < 9)
    front = np.hypot(dx, np.maximum(np.maximum(97 - Y + 9, Y - 9 - 149), 0)) < 9
    LIGHT = px.ramp((236, 186, 124), 10, sh=(120, 56, 60), hi=(255, 244, 210))
    n = px.vnoise(A.w, A.h, 60, 7, 3, sy=0.12)
    F = (slice(0, A.h), slice(0, A.w))
    A.blend(F, front, px.tone(np.full(X.shape, 0.24), LIGHT))
    v = 0.62 + 0.16 * (n - 0.5) + 0.05 * np.sin(n * 26) - 0.18 * np.exp(-((X - 4) / 44) ** 2 - ((Y - 141) / 7) ** 2)
    A.blend(F, M, px.tone(np.clip(v, 0, 0.99), LIGHT))
    A.outline((60, 22, 44))
    return A
