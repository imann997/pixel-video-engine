"""'Every turn makes this jet more real'. 28 s, 120 BPM, 20 versions, one flight, one camera move, no cuts. How it is built: references/engine-3d.md
python film.py sheet out.png "0.5,1.5,..." [columns]   |   python film.py film out.mp4 [sound.wav] [from to]   |   python make.py full out.mp4  for the whole film
(environment FILM_W = picture width: 720 for quick looks, 1080, 2160 for the 4K master)"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable
import jet as J, chunk
from geo import *

HERE = J.HERE; W = int(os.environ.get('FILM_W', 1080)); H, K, FPS, DUR = W * 16 // 9, W / 720, 60, 28.
NAMES = ['8-BIT JET', '+ COLOR', '+ ROCKETS', '+ 16-BIT', '+ A CITY', '+ 3D', '+ SUNLIGHT', '+ WINGTIP VORTICES', '+ REAL CURVES', '+ RACE PAINT', '+ A REAL CITY', '+ REFLECTIONS', '+ SUNSET', '+ SONIC BOOM', '+ NIGHT', '+ NEON LIGHTS', '+ LIQUID CHROME', '+ 4 ENGINES', '+ PLASMA HEAT', '+ EVERYTHING']
END = 27.5                                             # the last shockwave: back to version 1
START = [0.] + [k + 1. for k in range(1, 20)]
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
level = lambda t: 1 if t >= END else min(20, int(np.searchsorted(START, t + 1e-9, 'right')))

# ---- time: normal, then four times slower for version 20, then back up to speed. The flight clock ends on 24, the same moment as 0
_t = np.linspace(0, 28, 28001)
def _rate(lo): return 1 - (1 - lo) * sm(20.0, 20.35, _t) * (1 - sm(24.8, 26.4, _t))
_a, _b = 0., 1.
for _ in range(40): _m = (_a + _b) / 2; _a, _b = (_a, _m) if _rate(_m)[:-1].sum() * .001 > 24 else (_m, _b)
_R = _rate(_a); _C = np.concatenate([[0], np.cumsum((_R[1:] + _R[:-1]) / 2 * .001)])
clock = lambda t: t if t < 0 else float(np.interp(t, _t, _C))

# ---- the flight --------------------------------------------------------------------
_T = np.linspace(-6, 25, 31001); _V = np.interp(_T, [0, 5, 10, 15, 18, 20, 22, 24], [62, 74, 92, 108, 122, 140, 130, 62]); _Z = np.concatenate([[0], np.cumsum((_V[1:] + _V[:-1]) / 2 * np.diff(_T))]); _Z -= np.interp(0, _T, _Z)
A_ = lambda q: np.interp(q, [4.5, 7, 22, 23.2], [8., 13., 13., 8.])
MID = np.array([0, 0, 10.2])


def rot(f, k):
    f = nrm(f); x0 = nrm(np.cross(f, [0, 1, 0])); u0 = np.cross(x0, f); k = np.radians(k); u = np.cos(k) * u0 - np.sin(k) * x0; return np.stack([np.cross(u, -f), u, -f], 1)


def lean(q): return float(np.tanh(2. * np.sin(np.pi * q)) / np.tanh(2.))


@lru_cache(200000)
def fly(q):
    """flight clock -> middle of the jet, rotation"""
    s, c = np.sin(np.pi * q), np.cos(np.pi * q); a = A_(q); l = lean(q); x, vx = a * s, a * np.pi * c; v = np.interp(q, _T, _V); up = float(sm(5., 6.6, q) * (1 - sm(22.4, 23.4, q)))
    yaw = 1.2 * np.arctan(vx / v) - np.radians(18) * l; low = 4.2 * float(sm(17.2, 18.1, q) * (1 - sm(21.6, 23., q)))
    pos = np.array([x, 13 - low + 1.8 * np.cos(2 * np.pi * q) * up, -np.interp(q, _T, _Z)]); f = np.array([np.sin(yaw), .05 * up, -np.cos(yaw)]); return pos, rot(f, l * (27 + (53 - 46 * float(sm(20.85, 21.15, q))) * up))


KEYS = np.array([   # seconds, orbit (0 behind, 180 in front), height angle, distance, lens, follow
    (0, 0, 90, 54, 28, .45), (4.8, 0, 90, 54, 28, .45), (5.8, 0, 70, 45, 36, .46), (7, 2, 42, 34, 47, .5), (8.5, 10, 25, 29, 52, .64), (10, 28, 16, 26.5, 54, .68), (12, 48, 7, 25, 55, .70), (14, 78, 4, 24, 56, .72), (16, 114, 6, 25.5, 55, .80), (18, 146, 7, 24, 56, .82),
    (19.2, 176, 9, 20.5, 57, .80), (20.3, 212, 5, 21.5, 56, .86), (21.2, 226, 4, 21, 55, .92), (22.5, 236, 5, 20.6, 55, .92), (23.5, 245, 16, 26, 53, .92), (24.4, 259, 38, 29.5, 48, .80), (25.4, 285, 60, 34, 42, .62), (26.4, 325, 78, 46, 35, .5), (27.35, 360, 90, 54, 28, .45), (28, 360, 90, 54, 28, .45)], float)


def _slopes():
    x = KEYS[:, 0]; M = np.zeros_like(KEYS); h = np.diff(x)
    for k in range(1, 6):
        d = np.diff(KEYS[:, k]) / h
        for i in range(1, len(x) - 1):
            if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; M[i, k] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return M
_M = _slopes()


def keys(t):
    x = KEYS[:, 0]; t = np.clip(t, 0, 28); i = int(np.clip(np.searchsorted(x, t) - 1, 0, len(x) - 2)); h = x[i + 1] - x[i]; q = (t - x[i]) / h
    return ((1 + 2 * q) * (1 - q) ** 2 * KEYS[i] + q * (1 - q) ** 2 * h * _M[i] + q * q * (3 - 2 * q) * KEYS[i + 1] + q * q * (q - 1) * h * _M[i + 1])[1:]


def camera(t, pos):
    az, el, d, fov, fo = keys(t); a, e = np.radians(az), np.radians(el); di = np.array([-np.sin(a), 0, -np.cos(a)]); Yv = np.array([0, 1., 0]); foc = pos * [fo, 1, 1] + np.array([0, 0, 3.6]) * np.sin(e) ** 4 - Yv * .9 * np.cos(e)
    eye = foc - di * np.cos(e) * d + Yv * np.sin(e) * d; eye[1] = max(eye[1], 2.6); f = nrm(foc - eye); r = nrm(np.cross(f, np.sin(e) * di + np.cos(e) * Yv)); up = np.cross(r, f)
    q = np.radians(5.) * np.sin(np.pi * clock(t)) * np.cos(e) ** 2 * np.cos(a); return eye, np.cos(q) * r + np.sin(q) * up, np.cos(q) * up - np.sin(q) * r, f, fov


def vproj(eye, r, up, f, w, h, n=.3, fr=2600.):
    V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = r, up, -f; V[:3, 3] = -V[:3, :3] @ eye; P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 1 / w, 1 / h, fr / (n - fr), n * fr / (n - fr), -1; return P @ V


def screen(vp, p):
    q = vp @ [*p, 1]; return np.array([q[0] / q[3] * .5 + .5, .5 - q[1] / q[3] * .5])


# ---- the towers the jet swings around. Only those that never block the view or the camera
@lru_cache(1)
def towers():
    ts = np.arange(5.6, 26.6, 1 / 30); P = [fly(round(clock(t), 5))[0] for t in ts]; E = np.array([camera(t, p)[0] for t, p in zip(ts, P)]); P = np.array(P); out = []
    for k in range(6, 23):
        q = k + .5; s = np.sign(np.sin(np.pi * q)); c = np.array([-s * 11.5, 0, -np.interp(q, _T, _Z)])
        def hit(m):
            lo, hi = c - [6 + m, 0, 6 + m], c + [6 + m, 78, 6 + m]; d = P - E; d = np.where(np.abs(d) < 1e-6, 1e-6, d); a, b = (lo - E) / d, (hi - E) / d; n, f = np.minimum(a, b).max(1), np.maximum(a, b).min(1); return ((n < f) & (f > 0) & (n < 1.1)).any()
        if not hit(3.) and not ((E > c - [10, 0, 10]) & (E < c + [10, 90, 10])).all(1).any(): out.append(c)
    return np.array(out).reshape(-1, 3)


def blocks():
    rng = np.random.default_rng(3); B = []
    def box(lo, hi, m, s=None): B.append([*np.minimum(lo, hi), m, *np.maximum(lo, hi), rng.random() if s is None else s])
    z0, z1 = 160., -1500.
    for s in (1, -1):
        box((s * 45, -1, z1), (s * 400, 1.6, z0), 2, .5); z = z0
        while z > z1:
            w = rng.uniform(15, 27); h = rng.uniform(18, 62); xa = 49 + rng.uniform(0, 4); dp = rng.uniform(16, 24); sd = rng.random(); box((s * xa, 1.6, z - w), (s * (xa + dp), h, z), 1, sd)
            if rng.random() < .6: box((s * (xa + 3), h, z - w + 3), (s * (xa + dp - 3), h + rng.uniform(3, 9), z - 3), 1, sd)
            for q in range(3): zz = z - w * (q + .5) / 3; box((s * 46.3, 1.6, zz - .2), (s * 46.7, 3.4, zz + .2), 2, .1); box((s * 45.4, 3.2, zz - 1.2), (s * 47.6, 5.6, zz + 1.2), 7)
            if rng.random() < .8: w2 = rng.uniform(18, 28); x = rng.uniform(80, 88); box((s * x, 1.6, z - w2), (s * (x + 24), rng.uniform(70, 150), z), 1)
            z -= w + rng.uniform(1, 5)
        z = 120.                                    # the flat town of version 5: road, cars, trees, roofs
        box((s * 10.5, 0, -560), (s * 60, 1.2, z), 8, .5)
        while z > -560:
            w = rng.uniform(6, 11); xa = 16.4 + rng.uniform(0, 1.2); sd = rng.random(); box((s * xa, 0, z - w), (s * 27, 4 + rng.uniform(0, 3), z), 6, sd); box((s * (xa + 1.4), 6, z - w * .75), (s * (xa + 3.4), 8, z - w * .45), 6)
            for q in (.25, .75): box((s * 11.0, 1.2, z - w * q - .8), (s * 12.4, 3, z - w * q + .8), 9)
            if rng.random() < .8: zz = z - rng.uniform(0, w); box((s * 13.4, 1.2, zz - 1.9), (s * 14.9, 2.2, zz + 1.9), 10); box((s * 13.55, 2.2, zz - .9), (s * 14.75, 2.7, zz + 1.1), 10, .13)
            z -= w + 1.3
    for c in towers():
        if c[2] > z1: box((c[0] - 6, 0, c[2] - 6), (c[0] + 6, 74, c[2] + 6), 1); box((c[0] - 4, 74, c[2] - 4), (c[0] + 4, 80, c[2] + 4), 1)
    return np.array(B, np.float32)


RX, RW, RD = 4.95, (.82, .83, .86), (.80, .07, .13)          # the rockets: place, white, red


def jets():
    """0 low poly, 1 the real shape, 2 the four-engine shape. rows: position, normal (its length holds the soft shadow), colour. nose at 0"""
    O, D, G, N = (1., .30, .04), (.12, .12, .15), (.25, .62, .90), (1., .62, .25); m = Mesh(); S = [(0, .02, .0, -.02), (1.6, .42, .30, -.28), (4.0, .82, .60, -.55), (7.0, 1.05, .80, -.62), (9.0, 1.95, .78, -.72), (14., 1.95, .70, -.70), (17.3, 1.75, .50, -.50)]
    ring = lambda z, w, t, b: np.array([(w, 0, z), (w * .55, t, z), (-w * .55, t, z), (-w, 0, z), (-w * .6, b, z), (w * .6, b, z)])
    for a, b in zip(S, S[1:]):
        p, q = ring(*a), ring(*b)
        for i in range(6): j = (i + 1) % 6; m.quads([[p[i], p[j], q[j], q[i]]], 0)
    c = [(0, 1.42, 5.0), (0, 1.30, 6.6), (.50, .70, 4.6), (.52, .80, 6.9), (0, .55, 3.1), (0, .85, 8.6)]
    for s in (1, -1): f = lambda i: np.array(c[i]) * [s, 1, 1]; m.tris([[f(4), f(2), f(0)], [f(0), f(2), f(3)], [f(0), f(3), f(1)], [f(1), f(3), f(5)]], mat=2)
    for s in (1, -1):
        def slab(P, th, mat):
            P = [np.array((s * x, y, z), float) for x, y, z in P]; c = sum(P) / len(P)
            for sg in (1, -1):
                for a, b in zip(P, P[1:] + P[:1]): m.tris([[a, b, c + np.array(th) * sg * [s, 1, 1]]], mat=mat)
        slab([(1.0, 0, 5.0), (1.9, 0, 8.2), (6.72, 0, 12.1), (6.72, 0, 13.4), (1.9, 0, 14.5)], (0, .20, 0), 0); slab([(1.5, 0, 15.), (4.2, 0, 17.4), (4.2, 0, 18.5), (1.5, 0, 18.0)], (0, .12, 0), 0); slab([(1.45, .5, 12.8), (2.7, 3.1, 15.6), (2.7, 3.1, 16.8), (1.45, .5, 16.6)], (.12, 0, 0), 1)
        slab([(5.6, .06, 11.4), (6.74, .06, 12.1), (6.74, .06, 13.42), (5.6, .06, 13.7)], (0, .19, 0), 1)
        for i in range(6):                          # rockets under the wings
            a, b = np.pi / 3 * i, np.pi / 3 * (i + 1); q = lambda an, r, z: (s * RX + r * np.cos(an), -.36 + r * np.sin(an), z); m.quads([[q(a, .19, 9.7), q(b, .19, 9.7), q(b, .19, 12.9), q(a, .19, 12.9)]], 4); m.tris([[q(a, .19, 9.7), q(b, .19, 9.7), (s * RX, -.36, 8.9)]], mat=5); m.tris([[q(a, .19, 12.9), q(b, .19, 12.9), (s * RX, -.36, 12.9)]], mat=4)
        for an in np.pi / 4 + np.pi / 2 * np.arange(4): m.quads([[(s * RX + r * np.cos(an), -.36 + r * np.sin(an), z) for r, z in ((.15, 11.9), (.52, 12.5), (.52, 12.95), (.15, 12.9))]], 4)
        for i in range(6):
            a, b = np.pi / 3 * i, np.pi / 3 * (i + 1); q = lambda an, r, z: (s * .9 + r * np.cos(an), r * np.sin(an), z); m.quads([[q(a, .74, 17.), q(b, .74, 17.), q(b, .56, 18.4), q(a, .56, 18.4)]], 1); m.tris([[q(a, .55, 18.3), q(b, .55, 18.3), (s * .9, 0, 18.3)]], mat=3)
    col = np.array([O, D, G, N, RW, RD]); out = [np.concatenate([np.concatenate(m.p), np.concatenate(m.n), np.repeat(col[np.concatenate(m.m)][:, None], 3, 1)], 2)]
    mats = Mats(); g = J.build(mats, .04); inv = {v: k for k, v in mats.names.items()}; c = np.array([dict(skin=O, glass=(.55, .38, .12), nozzle=(.32, .29, .30), liner=(.9, .45, .15), core=(1., .6, .2), frame=(.06, .06, .07)).get(inv[i], (.08, .08, .09)) for i in range(len(inv))])
    tab = lambda g: np.concatenate([np.concatenate(g.p), np.concatenate(g.n), np.repeat(c[np.concatenate(g.m)][:, None], 3, 1)], 2)
    c = np.concatenate([c, [(0., 1., 1.), RW, RD]]); NE, sk = len(c) - 3, mats['skin']; wy = J.WY; r = .032; both = Mesh(); half = Mesh()
    le = lambda plan, f, dz: np.array([f(q[0], q[1] + dz) for q in plan]); wing = [q for q in J.WING if q[0] > 1.2]
    half.tube(le(wing, lambda x, z: (x, wy, z), -.03), r, NE, 8); half.tube(np.array([(6.735, wy, z) for z in (11.98, 12.6, 13.26)]), r, NE, 8); half.tube(np.array([J.finplace(np.array([h, 0, z])) for h, z, _ in J.FIN]), r, NE, 8); half.tube(np.array([J.finplace(np.array([2.77, 0, z])) for z in (15.05, 16., 16.8)]), r, NE, 8); half.tube(np.array([(x, .08 + (z - 17.) * -.09, z - .03) for x, z, _ in J.STAB]), r, NE, 8)
    ry = wy - .37; rk = np.array([RX, ry, 0]); half.lathe([(9.55, .155), (12.75, .155), (12.85, .13), (12.86, .0005)], rk, NE + 1, 28, flip=True); half.lathe([(8.85, .0005), (8.92, .045), (9.1, .095), (9.3, .13), (9.55, .155)], rk, NE + 2, 28, flip=True)
    for an in np.pi / 4 + np.pi / 2 * np.arange(4):
        for z0, z1, z2, r1 in ((11.95, 12.45, 12.8, .50), (9.95, 10.2, 10.35, .34)): half.quads([[(RX + q * np.cos(an), ry + q * np.sin(an), z) for q, z in ((.13, z0), (r1, z1), (r1, z2), (.13, z2))]], NE + 1)
    both.add(half); both.add(half, mirror=True); one = Mesh(); one.add(g); one.add(both); out.append(shaded(tab(one), 'one'))
    # the four-engine body: canards, outer engines under the wing, raised wing tips
    h = Mesh(); CAN = [(.70, 4.75, 7.0), (3.35, 6.75, 7.55), (3.55, 7.0, 7.5)]; TIP = [(0, 11.75, 13.3), (1.5, 13.2, 14.15), (1.7, 13.5, 14.12)]; cp = lambda P: P + [0, .16, 0] + np.stack([0 * P[..., 0], P[..., 0] * .07, 0 * P[..., 0]], -1); a_ = np.radians(24); tp = lambda P: np.stack([6.70 + P[..., 0] * np.sin(a_) + P[..., 1] * np.cos(a_), wy + P[..., 0] * np.cos(a_) - P[..., 1] * np.sin(a_), P[..., 2]], -1)
    J.panel(h, CAN, .70, 3.55, 0, 1, sk, (.05, .035), place=cp); J.panel(h, TIP, 0, 1.7, 0, 1, sk, (.05, .035), place=tp); k = np.array([3.55, -.50, 0]); M_ = mats
    h.lathe([(8.55, .50), (8.75, .545), (9.4, .60), (11., .66), (13.2, .66), (14.6, .60), (15.4, .54)], k, sk, 72, flip=True); h.lathe([(8.55, .50), (8.7, .46), (9.6, .42), (10.2, .0005)], k, M_['dark'], 48); h.lathe([(15.35, .545), (15.5, .56), (15.62, .54), (16.5, .43), (16.5, .40), (15.6, .46), (14.6, .44)], k, M_['nozzle'], 72, flip=True); h.lathe([(14.9, .45), (14.92, .0005)], k, M_['core'], 40); h.lathe([(16.45, .395), (15.6, .45), (14.9, .455)], k, M_['liner'], 40)
    h.tube(np.array([cp(np.array([x, 0, z - .03])) for x, z, _ in CAN]), r, NE, 8); h.tube(np.array([tp(np.array([q, 0, z - .03])) for q, z, _ in TIP]), r, NE, 8); an = np.linspace(0, 2 * np.pi, 41); h.tube(np.stack([k[0] + .52 * np.cos(an), k[1] + .52 * np.sin(an), 0 * an + 8.55], 1), .028, NE, 8)
    two = Mesh(); two.add(one); two.add(h); two.add(h, mirror=True); out.append(shaded(tab(two), 'two')); return [np.ascontiguousarray(o.astype(np.float32)) for o in out]


def shaded(a, name):
    """soft shadow in the creases: from 96 directions, which points can see the sky. Stored as the length of each normal"""
    key = os.path.join(HERE, f'cache_ao_{name}.npz')
    if os.path.exists(key) and (z := np.load(key)['ao']).shape == a.shape[:2]: a = a.copy(); a[..., 3:6] = nrm(a[..., 3:6]) * z[..., None]; return a
    rng = np.random.default_rng(1); P = a[..., :3].astype(np.float32); N = nrm(a[..., 3:6]).astype(np.float32); ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; n = np.ceil(ar / .0016).astype(int).clip(1, 400); i = np.repeat(np.arange(len(P)), n); u = rng.random((len(i), 2)).astype(np.float32); f = u.sum(1) > 1; u[f] = 1 - u[f]; Q = P[i, 0] + (P[i, 1] - P[i, 0]) * u[:, :1] + (P[i, 2] - P[i, 0]) * u[:, 1:]
    V, VN = P.reshape(-1, 3), N.reshape(-1, 3); see, tot = np.zeros(len(V), np.float32), np.full(len(V), 1e-3, np.float32); m = 96; k = np.arange(m) + .5; ph = np.arccos(1 - 2 * k / m); th = np.pi * (1 + 5 ** .5) * k; c = .07; R = 13.; g = int(2 * R / c) + 1
    for d in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).astype(np.float32):
        x = nrm(np.cross(d, [.3, .9, .2])).astype(np.float32); y = np.cross(d, x); o = np.array([0, 0, 9.5], np.float32); cell = lambda p: (((p - o) @ x + R) / c).astype(int) * g + (((p - o) @ y + R) / c).astype(int); z = np.full(g * g, -1e9, np.float32); np.maximum.at(z, cell(Q), (Q - o) @ d); w = np.maximum(VN @ d, 0); see += w * (((V + VN * .05 - o) @ d) > z[cell(V + VN * .05)] - .14); tot += w
    ao = (see / tot).reshape(a.shape[:2]).clip(.08, 1); np.savez(key, ao=ao); a = a.copy(); a[..., 3:6] = N * ao[..., None]; return a


# ---- effects -----------------------------------------------------------------------------
RN = np.random.default_rng(9).normal(0, 1, (997, 3)); RU = np.random.default_rng(5).random((997, 4))
FLAME = {5: (4., (1., .45, .12)), 6: (5., (1., .45, .12)), 7: (6., (1., .45, .12)), 8: (6.5, (1., .42, .10)), 9: (7., (1., .42, .10)), 10: (8.5, (1., .36, .10)), 11: (8.5, (1., .36, .10)), 12: (9., (1., .40, .12)), 13: (10., (1., .34, .14)), 14: (12.5, (1., .40, .35)), 15: (11., (.22, .48, 1.)), 16: (11.5, (.22, .48, 1.)), 17: (12., (.22, .48, 1.)), 18: (13., (.24, .48, 1.)), 19: (18., (.50, .36, 1.)), 20: (15., (.42, .42, 1.))}


def effects(t, q, L, pos, R, cam):
    """round puffs (kind 0), streaks (1), flames (2), rings (3); negative strength adds light"""
    S = []; P = lambda x, y, z: pos + R @ [x, y, z - 10.2]; add = lambda a, w, b, k, c, s: S.append((*a, w, *b, k, *c, s)); O3 = (0, 0, 0); back = R[:, 2]; night = L > 14; ln, fc = FLAME[L]; g = abs(lean(q)); air = (1., 1., 1.) if L < 13 else (1.25, .78, .60) if L < 15 else (.36, .34, .50) if L < 20 else (.52, .42, .38)
    boost = 1 + .5 * np.exp(-max(t - START[L - 1], 0) / .18); fl = ln * boost * (1 + .05 * np.sin(q * 171) + .04 * np.sin(q * 97 + 1))
    for s in (1, -1):
        n = P(s * .92, 0, 17.9)
        if L >= 10: add(n, .95, n + back * fl * 1.15, 2, np.array((1., .34, .10)) if L > 14 else np.array(fc) * .8, -.40)
        add(n, .62 if L > 8 else .75, n + back * fl, 2, np.array(fc) * 1.5, -1.); add(n + back * .8, 1.6, O3, 0, fc, -.55 if night else -.35)
        if L >= 18: n = P(s * 3.55, -.5, 16.5); add(n, .62, n + back * fl * .72, 2, np.array((1., .34, .10)), -.45); add(n, .42, n + back * fl * .62, 2, np.array(fc) * 1.5, -1.); add(n + back * .5, 1.2, O3, 0, fc, -.45)
    if L == 17:                                    # the strike runs over the chrome
        for i in range(12):
            u = RU[(i * 7 + int(q * 24) * 13) % 997]; k = np.exp(-max(t - 17., 0) / .55); a = np.array([(u[0] - .5) * 11, .3, 0]); a[2] = 8.2 + abs(a[0]) * .9 + u[1] * 2; b = a + [(u[2] - .5) * 5, .5, (u[3] - .5) * 5]
            for w in range(5): e = a + (b - a) / 5 * (w + 1) + RN[(i * 5 + w + int(q * 24)) % 997] * .28; p0, p1 = pos + R @ (a + (b - a) / 5 * w - MID), pos + R @ (e - MID); add(p0, .05, p1, 1, (.75, .85, 1.), -2.4 * k); add(p0, .4, p1, 1, (.4, .5, 1.), -.35 * k)
    if L >= 19:                                    # plasma: a glowing shell off the nose, sparks off the front edges
        kk = 1. if L == 19 else .28
        for i in range(11): f = i / 10; add(P(0, 0, -1.1 + 9.5 * f), .5 + 5.4 * f ** .62, back, 3, (1., .46, .20), -.10 * kk * (1 - f) ** .8)
        add(P(0, 0, -.5), 1.5, O3, 0, (1., .72, .5), -.7 * kk)
        for i in range(90): u = RU[i + 300]; f = (u[0] + q * 5) % 1; x = (1.2 + 5.6 * u[1]) * (1 if i % 2 else -1); z = 5.3 + (abs(x) - 1.2) * 1.18; a = P(x * (1 + .05 * f), .13 + (u[2] - .5) * 1.2 * f, z + 9 * f); add(a, .05 + .09 * (1 - f), a + back * (1.2 + 2.6 * u[3]) * (1 if L == 19 else .45), 1, (1., .62 - .35 * f, .22), -1.7 * (1 - f) * (.3 + .7 * kk)); (i < 34) and add(a, .8 + 1.2 * f, O3, 0, (1., .34, .10), -.16 * kk * (1 - f))
    if L >= 13: add(P(0, 0, 21), 5., O3, 0, fc, -.14 if night else -.10)
    if L >= 8:                                     # wing tip vortices: two strands winding round each other
        dt = .02; n = 38; b0 = np.floor(q / dt) * dt
        for s in (1, -1):
            col = np.array(air) if L < 16 else np.array((1.15, .25, .70) if s > 0 else (.20, .80, 1.2)) * .75 + .12
            for st in (0, 1):
                pr = None
                for i in range(n + 1):
                    a = q if i == 0 else round(b0 - (i - 1) * dt, 4); age = q - a; p0, r0 = fly(a); ph = a * 46 + st * np.pi + s * 5 * age; rr = (.10 + 1.25 * age ** .75) if i else 0.; c = p0 + r0 @ [s * 6.7, .1, 2.7] + np.array([np.cos(ph), np.sin(ph), 0]) * rr
                    if pr is not None: d = (c - pr) * .32; add(pr - d, .10 + (.55 + .5 * (L >= 13)) * age, c + d, 1, col, (.80 if L < 16 else -.62) * (.35 + .65 * abs(lean(a))) * (1 - i / (n + 1)) ** 1.1)
                    pr = c
    elif L >= 5:                                   # simple smoke ribbons
        dt = .03
        for s in (1, -1):
            for i in range(14): a = round(np.floor(q / dt) * dt - i * dt, 4); p0, r0 = fly(a); age = q - a; add(p0 + r0 @ [s * .9, 0, 11.] + RN[int(a / dt) % 997] * .5 * age, .7 + 2.6 * age, O3, 0, air, .5 * (1 - i / 14))
    if L >= 9 and g > .35:                          # air condensing over the wings in the hard part of the turn
        for i in range(46):
            u = RU[i]; f = (u[0] + q * 5.5) % 1; x = (1.4 + 4.6 * u[1]) * (1 if i % 2 else -1); add(P(x, .35 + .55 * u[2] + .5 * f, 7.6 + .75 * abs(x) + 6.5 * f), .45 + 1.1 * f, O3, 0, air, .42 * ((g - .35) / .65) ** 1.5 * np.sin(np.pi * f))
    for t0, k in ((14., 1.), (19., .8), (20., .9)):                  # sonic boom: a cone snaps round the body, rings stay behind in the air
        q0 = clock(t0); a = q - q0
        if t >= t0 and L >= 14 and a < 1.1:
            c = np.exp(-a / .42) * min(1, a / .03 + .3) * k; glow = np.array(air) * (1.1 if night else 1.)
            for i in range(9): f = i / 8; add(P(0, 0, 6.6 + 6.2 * f), 1.6 + 5.2 * f ** .8, back, 3, glow, .34 * c * (1 - .5 * f))
            for i in range(60): u = RU[i + 60]; f = u[0]; an = u[1] * 6.283; r = 1.5 + 4.8 * f ** .8; add(P(r * np.cos(an), r * np.sin(an), 6.6 + 6.4 * f + u[2]), .7 + 1.1 * f, O3, 0, glow, .28 * c)
            p0, r0 = fly(round(q0, 5))
            for i in range(3): e = max(a - .05 * i, 0); add(p0 + r0[:, 2] * (6 * i), 3 + 46 * e ** .8, r0[:, 2], 3, glow, .55 * np.exp(-e / .30) * k)
    if L >= 12:                                    # the river feels it
        m = 1. if L >= 18 else .35; big = L >= 18; dt = .007 if big else .014; NS = 88 if big else 44
        for i in range(NS):
            a = round(np.floor(q / dt) * dt - i * dt, 4); p0, r0 = fly(a); ga = abs(lean(a)); f = i / NS; j = int(round(a / dt)) % 997; tip = p0 + r0 @ [6.7 * (1 if r0[1, 0] < 0 else -1), 0, 2.4]; near = np.clip(1 - (tip[1] - 1) / 9, 0, 1) * ga
            col = np.array((.95, .97, 1.) if L < 13 else (1.2, .74, .55) if L < 15 else (.34, .33, .46)) + ((np.array((1., .52, .26)) * .55 * np.exp(-f * 2.2) + np.array(fc) * .22 * np.exp(-f * 4)) if big else np.array(fc) * .25 * np.exp(-f * 4) if night else 0)
            if near > .02:
                for w in range(2 if L >= 18 else 1): u = RN[(j * 3 + w) % 997]; hh = near * m * (7.5 * f ** .55 * abs(u[1]) * .55 + .2); add((tip[0] + u[0] * (.2 + 2.4 * f), .25 + hh, tip[2] + u[2] * .8), .35 + 2.1 * f * (.5 + .5 * m), O3, 0, col, .62 * near * (1 - f) * (.42 + .3 * m))
                if big:                             # single drops that catch the light
                    for w in range(4): u = RN[(j * 5 + w * 3) % 997]; hh = near * (9.5 * f ** .6 * abs(u[1]) * .6); add((tip[0] + u[0] * (.3 + 3. * f), .2 + hh, tip[2] + u[2] * 1.2), .045 + .05 * abs(u[2]), O3, 0, col * 1.8, -.9 * near * (1 - f))
            if i % 2 == 0: u = RN[(j + 7) % 997]; add((p0[0] + u[0] * (.6 + 4 * f), .25, p0[2] + 6), .8 + 2.6 * f, O3, 0, col, .16 * m * (1 - f) + .03)
    if L in (14, 19) or L >= 16:                    # air rushing past
        n = 44 if L == 19 else 16
        for i in range(n):
            u = RU[(i + 200) % 997]; z = ((u[0] * 160 + q * (330 + 150 * u[1])) % 160) - 80; an = u[2] * 6.283; r = 7 + 24 * u[3]; a = np.array([pos[0] * .5 + r * np.cos(an), max(1., pos[1] + r * np.sin(an) * .8), pos[2] + z]); add(a, .035, a + [0, 0, 7 + 9 * u[1]], 1, (.8, .85, 1.), -.30 if L == 19 else -.13)
    if L == 20 and t > FIRE:                       # the rockets from version 3 finally leave
        q0 = clock(FIRE); e = q - q0
        for s in (1, -1):
            if e < .75: b = P(s * RX, -.3, 12.9 - reach(e)); add(b, .30, b + back * (1.6 + min(e * 9, 2.6)), 2, (1., .62, .26), -1.6); add(b, .22, b + back * 1.5, 2, (1., .95, .8), -2.); add(b, 1.5, O3, 0, (1., .55, .2), -.9)
            a = np.ceil(q0 / .0016) * .0016
            while a < q and a - q0 < .75: p0, r0 = fly(round(a, 5)); g_ = q - a; z = 13.2 - reach(a - q0); add(p0 + r0 @ [s * RX, -.3, z - 10.2] + RN[int(round(a / .0016)) % 997] * (.05 + 1.2 * g_), .42 + 2.7 * g_ ** .75, O3, 0, np.array((.62, .55, .60)) + np.array((1., .5, .2)) * np.exp(-g_ / .035), .30 * np.exp(-g_ / .55)); a += .0016
    if L == 20:                                    # flares fall away like wings
        for i in range(18):
            q0 = 20.16 + .048 * (i // 2); a = q - q0
            if not 0 < a < 1.35: continue
            p0, r0 = fly(round(q0, 5)); s = 1 if i % 2 else -1; v = np.array([s * (30 + 3.2 * (i // 2)), 24., -np.interp(q0, _T, _V) * .86]); at = lambda b: p0 + r0 @ [s * .8, -.6, 5.] + v * np.array([(1 - np.exp(-1.6 * b)) / 1.6, (1 - np.exp(-1.6 * b)) / 1.6, b]) - [0, 11. * b * b, 0]; c = at(a); k = np.clip(a / .05, 0, 1) * (1 - sm(1.0, 1.35, a))
            if c[1] > .3: add(c, .7, O3, 0, (1., .82, .5), -3.6 * k); add(c, 3.2, O3, 0, (1., .45, .14), -.55 * k)
            for w in range(1, 15):
                b = a - w * .035
                if b > 0: e = at(b); (e[1] > .2) and add(e + RN[(i * 31 + w) % 997] * .25 * w * .12, .30 + .085 * w, O3, 0, np.array((.62, .46, .44)) * (1.5 - w * .06), .34 * k * (1 - w / 15))
    for t0, sx in ((17.02, -.2), (18.45, .26)):    # lightning
        a = t - t0
        if 0 <= a < .28 and L >= 17:
            eye, r, up, f, fov = cam; rng = np.random.default_rng(int(t0 * 100)); fh = nrm(f * [1, 0, 1]); rh = nrm(np.cross(fh, [0, 1, 0])); p = eye + fh * 420 + rh * 420 * sx + np.array([0, 330., 0]); k = np.exp(-a / .11) * (.6 + .4 * np.cos(a * 60)); w = p.copy()
            for i in range(15):
                e = w + rh * rng.normal(0, 13) - np.array([0, 17., 0]); add(w, 1.5, e, 1, (.8, .85, 1.), -2.6 * k); add(w, 9., e, 1, (.45, .5, 1.), -.35 * k)
                if i in (4, 7): b = e.copy(); [(add(b, .9, b + d, 1, (.8, .85, 1.), -1.3 * k), b.__iadd__(d)) for d in [rh * rng.normal(14 if i == 4 else -14, 6) - np.array([0, 13., 0]) for _ in range(5)]]
                w = e
    return S


# ---- one drawing pass ------------------------------------------------------------------------
def suns(L): return nrm([.55, .75, .35]) if L < 13 else nrm([-.42, .34, -.84])


def ortho(c, d, half=95.):
    f = -np.asarray(d, float); r = nrm(np.cross(f, [0, 1, 0])); up = np.cross(r, f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = r / half, up / half, f / 500; V[:3, 3] = -V[:3, :3] @ c; V[2, 3] += .5; return V


def fill(u, vp, M, svp, cam, tn, ar, L, tm, s, jk, noz, fc):
    eye, r, up, f = cam[:4]; u[0:16], u[16:32], u[32:48] = vp.T.ravel(), M.T.ravel(), svp.T.ravel(); u[48:51], u[51], u[52:55], u[55], u[56:59], u[59], u[60:63], u[63] = eye, L, r, tn, up, tm, f, ar; u[64:68] = s; u[68:71], u[71] = suns(L), float(7 <= L < 15); u[72:76] = .5, .5, 0, 0; u[76:80] = 1, 0, 0, jk; u[80:83], u[84:87] = noz, fc


def bolt(t): return sum(k * np.exp(-(t - a) / .10) * (.65 + .35 * np.cos((t - a) * 60)) for a, k in ((17.02, .34), (18.45, .26)) if t >= a)


FIRE = 22.5
def reach(e): return 0. if e <= 0 else 14 * e + 300 * e * e          # how far ahead of the jet a fired rocket is


def moment(t, L):
    q = clock(t); pos, R = fly(round(q, 5)); cam = camera(t, pos); fov = cam[4]; tn = np.tan(np.radians(fov / 2)); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = pos - R @ MID; vp = vproj(*cam[:4], tn, tn * H / W); u = np.zeros(128, np.float32); key = L < 5
    ln, fc = FLAME.get(L, (0, (1, .4, .1))); age = t - START[L - 1]; flick = 1 + .08 * np.sin(q * 130); s = (0 if key else (.5 if L < 13 else .8 if L < 15 else 1.5 if L != 19 else 2.4) * flick, .55 * np.exp(-max(age, 0) / .09) if L > 1 and not key else 0, bolt(t) if L >= 17 else 0, q)
    fill(u, vp, M, ortho(pos * [0, 0, 1] + cam[3] * [40, 0, 40], suns(L)), cam, tn, H / W, L, q, s, 2 if L >= 18 else 1 if key or L >= 9 else 0, pos + R @ [0, 0, 9.4], fc); u[72:74] = screen(vp, pos); u[77] = 0 if key else {13: .02, 14: .05, 15: .03, 16: .03, 17: .035, 18: .04, 19: .11}.get(L, 0) * (1 if L < 20 else 0); u[78] = age
    if L == 20 and t > FIRE: e = q - clock(FIRE); u[83] = reach(e) if e < .75 else 1e5
    return u, ([] if key else effects(t, q, L, pos, R, cam)), pos, cam


FACES = [((1, 0, 0), (0, 0, -1), (0, 1, 0)), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, -1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)), ((0, 0, 1), (1, 0, 0), (0, 1, 0)), ((0, 0, -1), (-1, 0, 0), (0, 1, 0))]


def cube(u, pos):
    out = np.repeat(u[None], 6, 0)
    for o, (f, r, up) in zip(out, FACES): f, r, up = [np.array(a, float) for a in (f, r, up)]; o[0:16] = vproj(pos, r, up, f, 1, 1, .5).T.ravel(); o[48:51], o[52:55], o[55], o[56:59], o[60:63], o[63] = pos, r, 1, up, f, 1
    return out


def wave(t):
    """the shockwave that swaps the version: (old, new, radius)"""
    for t0, new in [(START[k], k + 1) for k in range(1, 20)] + [(END, 1)]:
        a = (t - t0 + .02) / .34
        if 0 < a < 1: return (new - 1 if new > 1 else 20), new, 1.45 * a ** 1.25
    return None


def job(t, kind):
    """-> passes, sprites per pass, cube block, tile offsets, counts"""
    if kind == 'key': u, S, pos, cam = moment(t - 28 if t > 14 else t, 1); return [(u, [])], cube(u, pos), np.zeros((64, 4), np.float32), (0, 0)
    out = []; n = 4
    for j in range(n):
        x = min(t + (j / n - .5) * .5 / FPS, 27.99); w = wave(x); L = level(x) if x < END else 20
        if w is None or w[0] < 5 or w[1] == 1: ls = [(max(L, 5), 0, 0)]
        else: ls = [(w[0], w[2], -1), (w[1], w[2], 1)]
        for l, r, side in ls: u, S, pos, cam = moment(x, l); u[74:76] = r, side; u[76] = 1 / n; out.append((u, S))
    z, f = cam[0][2], cam[3][2]; a, b = z - (700 if f < .3 else 160), z + (700 if f > -.3 else 160); T = chunk.T; ks = [k for k in range(int(np.floor(-b / T)) - 1, int(np.ceil(-a / T)) + 1) if -k * T - T < b and -k * T > a]; ks.sort(key=lambda k: abs(-k * T - T / 2 - z)); ks = ks[:11]
    o = np.zeros((64, 4), np.float32)
    for i, k in enumerate(ks): o[i] = 0, 0, -k * T, 1
    o[12], o[13] = (0, 0, z - 760, 1), (0, 0, z + 760, -1); tw = [c for c in towers() if a - 40 < c[2] < b + 40]
    for i, c in enumerate(tw): o[16 + i] = *c, 1
    return out, cube(out[-1][0], pos), o, (len(ks), len(tw))


# ---- versions 1 to 4: sprites drawn pixel by pixel from the real shape ------------------------------
C8 = lambda *h: np.array([[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in h], np.uint8)
ORANGE, ORANGE1 = C8('7a1f14', 'c43a17', 'f4671f', 'ffa04a'), C8('f4671f')[0]; GREY, GLASS = C8('1c1a26', '3a3a4c', '6d7086', 'a9aec0'), C8('1b4a8a', '2f86d0', '7cd0f4', 'e8fbff')
_BG = {}


def scenery(v):
    """tall looping strip the jet flies over; x is centred on the middle of the river"""
    if v in _BG: return _BG[v]
    rng = np.random.default_rng(20 + v); gw = 120 if v == 4 else 90; w, h = gw + 80, gw * 8; im = np.zeros((h, w, 3), np.uint8); yy, xx = np.mgrid[0:h, 0:w]; k = gw / 90; per = lambda y: 2 * np.pi * y / h
    if v == 1:
        im[:] = C8('10142e')[0]
        for _ in range(110): y, x = rng.integers(h), rng.integers(w); im[np.arange(y, y + 7) % h, x] = C8('2a3568')[0]
    elif v == 3:                                     # farmland, a road, a river
        g = C8('4f9a3a', '6bb545', '8ccf58', 'd9c55a', 'b98a45', '2f6f34'); cell = 22; cid = (yy // cell * 7 + (xx + (yy // cell % 2) * 11) // cell * 13) % 11; fld = np.array([0, 1, 2, 1, 3, 0, 1, 4, 2, 0, 1])[cid]; im[:] = g[fld]; row = ((yy + xx * (cid % 2)) % 4 == 0); im[row] = (im[row] * .88).astype(np.uint8); hd = ((yy % cell) == 0) | (((xx + (yy // cell % 2) * 11) % cell) == 0); im[hd] = g[5]
        e = w / 2 + 17 * np.sin(per(yy) * 2) + 7 * np.sin(per(yy) * 5 + 1); d = np.abs(xx - e); im[d < 10] = g[5]; im[d < 8.5] = C8('9fe0ff')[0]; im[d < 7.5] = C8('2c86d8')[0]; im[(d < 5) & ((yy + (xx * 3)) % 17 < 1)] = C8('8cd0ff')[0]
        for _ in range(70):
            y, x = rng.integers(3, h - 8), rng.integers(4, w - 8)
            if d[y, x] > 13: im[np.hypot(yy - y - 1, xx - x - 1) < 2.6] = C8('24562c')[0]; im[np.hypot(yy - y, xx - x) < 2.4] = C8('3a8a3c')[0]; im[y - 1, x - 1] = g[2]
        for _ in range(16):
            y, x = rng.integers(3, h - 8), rng.integers(6, w - 10)
            if d[y:y + 5, x].min() > 13: im[y + 1:y + 6, x + 1:x + 7] = C8('24562c')[0]; im[y:y + 2, x:x + 6] = C8('e2564a')[0]; im[y + 2:y + 5, x:x + 6] = C8('b03a34')[0]
    else:
        sea = C8('1f5fb0', '2874c8', '3a90e0', '8cd0ff'); im[:] = sea[1]
        if v == 4: n = np.sin(xx * .11 + 2 * np.sin(per(yy) * 5)) + np.sin(per(yy) * 23 + xx * .05); im[n > .9] = sea[2]; im[n < -1.1] = sea[0]
        for _ in range(int(150 * k)): y, x, l = rng.integers(h), rng.integers(w - 6), rng.integers(3, 6); im[y, x:x + l] = sea[2 if v < 4 else 3]; im[(y + 1) % h, x + 1:x + l + 1] = sea[2]
        isl = [(rng.integers(h), (w * .5 + (-1) ** i * rng.uniform(.30, .44) * gw * 1.05), rng.uniform(7, 13) * k) for i in range(16)] if v < 4 else []
        for y0, x0, r in isl:
            dy = (yy - y0 + h // 2) % h - h // 2; an = np.arctan2(dy, xx - x0); d = np.hypot(dy, xx - x0) * (1 + .16 * np.sin(an * 2 + y0) + .09 * np.sin(an * 3 + x0) + .04 * np.sin(an * 7 + y0 * 2)); im[d < r + 2] = sea[3]; im[d < r] = C8('f2d98a')[0]; im[d < r * .75] = C8('3fa34a')[0]; im[d < r * .42] = C8('2b7d3c')[0]
        if v == 4:                                  # coast with beach, palms, houses; boats with wakes
            for s in (1, -1):
                e = (w / 2 + s * (gw * .40 + 5 * np.sin(per(yy) * 4 + s) + 3 * np.sin(per(yy) * 11 + 2 * s))); d = (xx - e) * s
                for c, q in (('bfe9ff', -3), ('f7e3a1', 0), ('e4c878', 5), ('5cbb4c', 8), ('49a040', 14)): im[d > q] = C8(c)[0]
                for y in range(4, h - 10, 11):
                    x = int(e[y, 0] + s * 15)
                    if rng.random() < .55:
                        c = C8(*(('c8463a', '9c2f2c'), ('e8e2d0', 'b8b09c'), ('4a78c0', '345a98'))[rng.integers(3)]); x0 = x if s > 0 else x - 9; im[y + 1:y + 9, x0 + 1:x0 + 11] = C8('2f7036')[0]; im[y:y + 4, x0:x0 + 9] = c[0]; im[y + 4:y + 8, x0:x0 + 9] = c[1]
                    else:
                        for dx, dy, r in ((1, 1, 3.4), (0, 0, 3.4), (-1, -1, 1.8)): im[np.hypot(yy - y - 3 - dy, xx - x - 3 - dx) < r] = C8({1: '2a6a30', 0: '2f8a3a', -1: '6fce56'}[dx])[0]
            for i in range(9): y, x = int((i + .5) * h / 9), int(w / 2 + rng.uniform(-.24, .24) * gw); im[y:y + 8, x:x + 4] = C8('f4f4f0')[0]; im[y - 2:y, x + 1:x + 3] = C8('f4f4f0')[0]; im[y + 3:y + 6, x + 1:x + 3] = C8('c04a30')[0]; [im.__setitem__(((y + 8 + j) % h, [x - j // 3, x + 3 + j // 3]), sea[3]) for j in range(14)]
    _BG[v] = im; return im


@lru_cache(4)
def cloudmap(gw):
    rng = np.random.default_rng(8); w, h = gw + 80, gw * 5; m = np.zeros((h, w), np.uint8); yy, xx = np.mgrid[0:h, 0:w]
    for i in range(7):
        y0, x0 = (i + .5) * h / 7, rng.uniform(.1, .9) * w
        for _ in range(9): y, x, r = y0 + rng.normal(0, 4), x0 + rng.normal(0, 13), rng.uniform(5, 10); d = np.hypot((yy - y + h / 2) % h - h / 2, (xx - x) * .8); m[d < r] = np.maximum(m[d < r], 1); m[np.hypot((yy - y + 2.5 + h / 2) % h - h / 2, (xx - x + 1) * .8) < r - 2.5] = 2
    return m


def pixels(key, t, v):
    """the frame as version v (1-4), from the shaded shape"""
    t = t - 28 if t > 14 else t; q = clock(t); gw = 120 if v == 4 else 90; c = W // gw; gh = -(-H // c); k = gw / 90; pos, R = fly(round(q, 5)); cam = camera(t, pos); tn = np.tan(np.radians(cam[4] / 2)); vp = vproj(*cam[:4], tn, tn * H / W); at = lambda p: screen(vp, p) * [gw, gw * 16 / 9]
    a = np.zeros((gh * c, gw * c, 3), np.float32); a[..., 1] = 255; a[:H] = key; g = (a[..., 1] > a[..., 0] + 40) & (a[..., 1] > a[..., 2] + 40); a *= ~g[..., None]; box = lambda x: x.reshape(gh, c, gw, c, -1).mean((1, 3)); cov = box((~g).astype(np.float32))[..., 0]; col = box(a) / np.maximum(cov, .01)[..., None]; on = cov > .36
    ppm = gw / (2 * tn * 54); bg = scenery(v); hh, ww = bg.shape[:2]; oy = int(round(-pos[2] * ppm * .8)); ox = int(round((ww - gw) / 2 + cam[0][0] * ppm * .8)); im = bg[(np.arange(gh)[:, None] - oy) % hh, np.clip(ox + np.arange(gw)[None], 0, ww - 1)].copy()
    r, gg, b = np.moveaxis(col, -1, 0); mx = np.maximum(r, 1); ratio = b / mx; paint, glass = on & (ratio < .115), on & (ratio >= .115) & (ratio < .5); metal = on & ~paint & ~glass; step = int(q * 20)
    def disc(p, rad, cl, under=True):
        x, y = p; yy, xx = np.ogrid[0:gh, 0:gw]; m = np.hypot(xx + .5 - x, yy + .5 - y) < rad; im[m & ~on if under else m] = cl
    if v == 4:                                       # shadow on the sea, smoke, clouds below
        sh = np.roll(on, (int(15 * k), int(9 * k)), (0, 1)); im[sh] = (im[sh] * .62).astype(np.uint8)
    if v >= 3:
        for i in range(15, 0, -1):
            a_ = round(np.floor(q / .035) * .035 - i * .035, 4); p0, r0 = fly(a_); age = q - a_
            for s in (1, -1): disc(at(p0 + r0 @ [s * .9, 0, 9.] + RN[int(a_ / .035) % 997] * .6 * age), (1.3 + 3.6 * age * 2) * k, C8('ffffff', 'd8e6f4', 'a9c8e8')[min(2, i // 5)])
    if v == 4 and abs(lean(q)) > .5:
        for s in (1, -1):
            for i in range(1, 12): p0, r0 = fly(round(q - i * .012, 4)); x, y = at(p0 + r0 @ [s * 6.6, 0, 3]).astype(int); (0 <= x < gw and 0 <= y < gh) and im.__setitem__((slice(y, y + 2), x), (240, 250, 255))
    if v > 1:
        e = on.copy(); e[1:] |= on[:-1]; e[:-1] |= on[1:]; e[:, 1:] |= on[:, :-1]; e[:, :-1] |= on[:, 1:]; im[e & ~on] = C8('1a1024')[0] if v > 2 else C8('3a1420')[0]
    # details are painted in the jet's own coordinates, so they stay put while it turns
    inv = np.linalg.inv(np.array([[*(at(pos + R[:, 0]) - at(pos))], [*(at(pos + R[:, 2]) - at(pos))]]).T); yy, xx = np.mgrid[0:gh, 0:gw]; o = at(pos); bx = np.abs(inv[0, 0] * (xx + .5 - o[0]) + inv[0, 1] * (yy + .5 - o[1])); bz = inv[1, 0] * (xx + .5 - o[0]) + inv[1, 1] * (yy + .5 - o[1]) + 10.2
    px_ = 1 / ppm; cock = on & ((bx / .72) ** 2 + ((bz - 5.2) / 2.1) ** 2 < 1); nozz = on & (bz > 17.1) & (bx < 1.75); fin = on & (np.abs(bx - 1.55 - (bz - 13.) * .13) < .62 * px_ + .1) & (bz > 12.6) & (bz < 17.); gap = on & (np.abs(bz - 14.75 - (bx - 1.9) * .10) < .7 * px_) & (bx > 2.0) & (bx < 4.9); root = on & (np.abs(bx - 1.95) < .55 * px_) & (bz > 8.6) & (bz < 12.4); spine = on & (bx < .5 * px_ + .05) & (bz > 8) & (bz < 16.6); flap = on & (np.abs(bz - 13.3 + (bx - 2) * .06) < .55 * px_) & (bx > 2.4) & (bx < 5.8)
    if v == 1:
        cut = C8('10142e')[0]; im[on] = ORANGE1
        for m in (cock, nozz & (bz > 17.8), fin, gap, root): im[m] = cut
    else:
        body = on & ~nozz; im[body] = ORANGE[2]; side = (inv[0, 0] * (xx + .5 - o[0]) + inv[0, 1] * (yy + .5 - o[1])) * (1 if lean(q) >= 0 else -1)
        lit = body & (side < -.5)
        if v == 2: im[body & (side > 1.0)] = ORANGE[1]
        else:
            sh = np.digitize(r, [118, 168, 250]); im[body & paint] = ORANGE[np.clip(sh, 0, 2)][body & paint]; im[body & (side > 1.2)] = ORANGE[1]; im[lit & (bx < 1.7) & (bx > 1.2) & (bz > 7)] = ORANGE[3]
        if v >= 3:                                  # markings that stay to the end: dark tips, nose and tail, white bands
            CR = C8('fff2dc')[0]; dk = body & ((bx > 5.25) | (bz < 1.9) | ((bz > 15.2) & (bx > 3.0))); im[dk] = GREY[1]; im[dk & (side > 0)] = GREY[0]; im[body & (bx > 4.6) & (bx < 5.25) & (bz < 14.6)] = CR; im[body & (bz > 7.3) & (bz < 8.1) & (bx < 1.9)] = CR
        for m in (gap, root): im[m] = ORANGE[0]
        im[fin] = GREY[1]; im[nozz] = GREY[1]; im[nozz & (bx < 1.35) & (bx > .45)] = GREY[2]; im[cock] = GLASS[1]; im[cock & (bz < 5.0) & (bx < .5)] = GLASS[2]
        if v >= 3: im[cock & (bz < 4.4) & (bx < .4)] = GLASS[3]
        if v == 4:                                  # finer lines and light on the edges
            im[flap] = ORANGE[0]; im[spine] = GREY[1]; im[fin & (bz > 15.4)] = CR; edge = body & ~np.roll(on, 1, 1); im[edge & (side < 0) & ~dk] = ORANGE[3]
    if v in (3, 4):                                 # two rockets leave the wings; the next version carries a new pair
        t3 = t - 3.32 if v == 3 else -1; Rk = C8('f6f7fb', 'aab2c8', 'e23b34')
        def rod(p, d_, ln, fire):
            d_ = d_ / np.linalg.norm(d_); nn = np.array([-d_[1], d_[0]]); yy, xx = np.mgrid[0:gh, 0:gw]; a_, b_ = (xx + .5 - p[0]) * d_[0] + (yy + .5 - p[1]) * d_[1], (xx + .5 - p[0]) * nn[0] + (yy + .5 - p[1]) * nn[1]; m = (np.abs(b_) < 1.05 * k) & (a_ > 0) & (a_ < ln); im[(np.abs(b_) < 2.1 * k) & (a_ > -.6) & (a_ < 2.4 * k)] = Rk[1]; im[m] = Rk[0]; im[m & (a_ > ln - 2.6)] = Rk[2]
            if fire: im[(np.abs(b_) < 1.5 * (1 + a_ / 8)) & (a_ < 0) & (a_ > -7 - step % 3)] = C8('ffd048')[0]; im[(np.abs(b_) < .8) & (a_ < 0) & (a_ > -4)] = C8('fffbe0')[0]
        for s in (1, -1):
            w0 = pos + R @ (np.array([s * 4.6, 0, 12.2]) - MID); hd = at(w0 + R @ [0, 0, -3.]) - at(w0)
            if t3 < 0: rod(at(w0), hd, 11 * k, False)
            else:
                pr, Rr = fly(round(clock(3.32), 5)); st = at(pos * [0, 1, 1] + [pr[0], 0, 0] + Rr @ (np.array([s * 4.6, 0, 12.2]) - MID)); up = np.array([s * .10 + Rr[0, 2] * -.55, -1.]); rise = 40 * t3 + 210 * t3 ** 2
                for i in range(int(rise / 2.2)):
                    y_ = i * 2.2; ag = 1 - y_ / max(rise, 1); (rise - y_ < 95) and disc(st + up * y_ + RN[(i * 3 + (s > 0)) % 997][:2] * .9 * ag, 1.2 + 2.2 * ag, C8('ffffff', 'e4eaf2', 'c3cede')[i % 3])
                rod(st + up * rise, up, 11, True)
    n = 0 if v == 1 else 1
    for s in (1, -1):                               # engines
        base, tail = at(pos + R @ [s * .92, 0, 8.0]), at(pos + R @ [s * .92, 0, 9.]); d = tail - base; d = d / max(np.linalg.norm(d), .01); lng = ((3.5, 3.5, 15, 13)[v - 1] + (step % 3) * (1, 1, 2.2, 2.2)[v - 1]) * k
        for u in np.arange(0, lng, .5):
            f = u / lng; w = (2.3 if v == 3 else 1.9 if v > 2 else 1.4) * k * (1 - f * .75); cl = ORANGE1 if v == 1 else C8('fff6c8', 'ffd048', 'ff8a28', 'd8401c')[min(3, int(f * 4))]
            if v == 4: cl = C8('eafcff', '7fdcff', 'ffd048', 'ff7a28')[min(3, int(f * 4))]
            if v > 1 or step % 2 == 0: disc(base + d * (u + 1.2 * k), w, cl, True)
    if v == 4:
        m = cloudmap(gw); y = (np.arange(gh)[:, None] - int(round(-pos[2] * ppm * 1.5))) % m.shape[0]; x = np.clip(40 + np.arange(gw)[None] + int(round(cam[0][0] * ppm * 1.3)), 0, m.shape[1] - 1); c2 = m[y, x]; ok = ~on; im[(c2 == 1) & ok] = C8('c4dcf4')[0]; im[(c2 == 2) & ok] = 255
    return np.repeat(np.repeat(im, c, 0), c, 1)[:H]


def frame(t, parts):
    """put one finished frame together"""
    w = wave(t); px = lambda v: pixels(parts['key'], t, v); L = level(t)
    if w is None or (w[0] >= 5 and w[1] >= 5): return px(L) if L < 5 else parts['main']
    old = px(w[0]) if w[0] < 5 else parts['main']; new = px(w[1]) if w[1] < 5 else parts['main']; tt = t - 28 if t > 14 else t; pos, _ = fly(round(clock(tt), 5)); cam = camera(tt, pos); tn = np.tan(np.radians(cam[4] / 2)); o = screen(vproj(*cam[:4], tn, tn * H / W), pos); c = W // 90; yy, xx = np.mgrid[0:-(-H // c), 0:90]; r = np.hypot((xx + .5) / 90 - o[0], (yy + .5) / 90 - o[1] * 16 / 9); up = lambda a: np.repeat(np.repeat(a, c, 0), c, 1)[:H]
    a = np.where(up(r < w[2])[..., None], new, old); f = 1 - sm(.8, 1.4, w[2])
    for lo, hi, cl in ((-.05, .0, (255, 160, 60)), (.0, .035, (255, 244, 214)), (.05, .065, (255, 160, 60))): m = up((r > w[2] + lo) & (r < w[2] + hi)); a[m] = (a[m] * (1 - f) + np.array(cl) * f).astype(np.uint8)
    return a


# ---- text ---------------------------------------------------------------------------------------
_F, _L, OR = {}, {}, (255, 138, 40)
def F(s): return _F.setdefault(s, portable.font('heavy', round(s * K)))


def label(L, part):
    if (L, part) in _L: return _L[L, part]
    im = Image.new('RGBA', (W, round(230 * K))); d = ImageDraw.Draw(im); T = lambda x, y, s, f, c, a='mm': d.text((x, y * K), s, c, f, anchor=a, stroke_width=round(5 * K), stroke_fill=(10, 8, 16, 255)); c = W // 2; w = (255, 255, 255)
    if part == 'num': f = F(120); hw = d.textlength(str(L), f) / 2 + 14 * K; T(c, 110, str(L), f, w); T(c - hw, 96, 'VERSION', F(28), w, 'rm'); T(c + hw, 96, '/ 20', F(28), w, 'lm')
    elif part == 'name': T(c, 110, L, F(42 if len(L) < 17 else 38), OR)
    elif part == 'title': T(c, 70, 'Every turn', F(58), w); T(c, 136, 'makes this jet more real.', F(36), OR)
    _L[L, part] = im; return im


def paste(im, lab, cy, k=1., a=1.):
    if a <= 0: return
    if abs(k - 1) > .004: lab = lab.resize((int(lab.width * k), int(lab.height * k)), Image.BILINEAR)
    if a < 1: lab = lab.copy(); lab.putalpha(lab.getchannel('A').point(lambda v: int(v * a)))
    im.paste(lab, ((im.width - lab.width) // 2, int(cy * K - lab.height / 2)), lab)


def overlay(im, t):
    L = level(t); t0 = END if t >= END else START[L - 1]; pop = 1 + .20 * np.exp(-(t - t0) / .06) if t >= 1 else 1.; d = ImageDraw.Draw(im, 'RGBA')
    for i in range(20): x = 86 + i * 27.4; d.rounded_rectangle((x * K, 137 * K, (x + 21) * K, 145 * K), 4 * K, fill=(*(OR if i < L else (90, 90, 100)), 255 if i < L else 180))
    paste(im, label(L, 'num'), 1052, pop); paste(im, label(NAMES[L - 1], 'name'), 1140, pop)
    a = 1 - sm(4.6, 4.95, t) if t < 14 else sm(END, END + .15, t); paste(im, label(0, 'title'), 226, 1, float(a)); return im


# ---- running it -----------------------------------------------------------------------------------
def draw(frames, sink):
    st = time.time(); D = chunk.load(); G = jets(); sk = J.skinmap(); uni, spr, sidx, fr, cub, off, tiles, plan = [], [], [0], [0], [], [], [], []; ns = 0
    for fi in frames:
        t = fi / FPS; w = wave(t); px = level(t) < 5 or (w and min(w[:2]) < 5); mn = level(t) >= 5 or (w and max(w[:2]) >= 5)
        for kind in (['key'] if px else []) + (['main'] if mn else []):
            ps, cb, o, n = job(t, kind)
            for u, S in ps:
                uni.append(u); ns += len(S); sidx.append(ns)
                if S: spr.append(np.array(S, np.float32))
            fr.append(len(uni)); cub.append(cb); off.append(o); tiles.append(n); plan.append((fi, kind, px and mn))
    data = dict(boxes=blocks(), glows=D['glows'], mats=D['mats'], atlas=D['atlas'], tile=D['tile'], tower=D['tower'], far=D['far'], skin=np.ascontiguousarray(sk), jet0=G[0], jet1=G[1], jet2=G[2], uni=np.array(uni, np.float32), spr=np.concatenate(spr) if spr else np.zeros((1, 12), np.float32), sidx=np.array(sidx, np.uint32), frames=np.array(fr, np.uint32), cube=np.array(cub, np.float32), offs=np.array(off, np.float32)); data = {k: np.ascontiguousarray(v).tobytes() for k, v in data.items()}
    meta = dict(size=[W, H], skin=[sk.shape[2], sk.shape[1]], atlas=[2048, 2048], tiles=tiles); done, err, cnt, hold = threading.Event(), [], [0], {}; bpr = -(-W * 4 // 256) * 256; print(f'  prepared {len(plan)} pictures, {ns} sprites, {round(time.time() - st, 1)} s', flush=True)

    class Hd(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def ok(self, b=b'ok', ty='application/octet-stream'): self.send_response(200); self.send_header('Content-Type', ty); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            p = self.path
            if p == '/': self.ok(open(os.path.join(HERE, 'film.html'), 'rb').read(), 'text/html')
            elif p == '/film.wgsl': self.ok(open(os.path.join(HERE, 'film.wgsl'), 'rb').read(), 'text/plain')
            elif p == '/job.json': self.ok(json.dumps(meta).encode(), 'application/json')
            elif p[6:] in data: self.ok(data[p[6:]])
            else: self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers()
        def do_POST(self):
            b = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            try:
                if self.path == '/frame':
                    fi, kind, both = plan[cnt[0]]; cnt[0] += 1; hold[kind] = np.frombuffer(b, np.uint8).reshape(H, bpr)[:, :W * 4].reshape(H, W, 4)[..., :3]
                    if not both or kind == 'main': sink(fi, overlay(Image.fromarray(np.ascontiguousarray(frame(fi / FPS, hold))), fi / FPS)); hold.clear()
                elif self.path == '/log':
                    s = b.decode('utf8', 'replace'); print('  ', s[:900], flush=True)
                    if 'ERROR' in s: err.append(s); threading.Timer(1, done.set).start()
                elif self.path == '/done': done.set()
            except Exception:
                import traceback; traceback.print_exc(); err.append('python'); done.set()
            self.ok()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Hd); srv.handle_error = lambda *a: None; threading.Thread(target=srv.serve_forever, daemon=True).start(); prof = tempfile.mkdtemp(prefix='film_chrome_')
    p = subprocess.Popen([portable.chrome()] + portable.browser_flags(prof) + [f'http://127.0.0.1:{srv.server_port}/'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: done.wait(3000)
    finally:
        p.terminate()
        try: p.wait(10)
        except Exception: p.kill()
        srv.shutdown(); time.sleep(.4); shutil.rmtree(prof, ignore_errors=True)
    if err or cnt[0] != len(plan): raise SystemExit(f'stopped after {cnt[0]} of {len(plan)} pictures: {err[:1]}')


if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'prepare': chunk.load(); jets(); J.skinmap()          # build the caches once
    elif sys.argv[1] == 'film':
        out = sys.argv[2]; snd = [a for a in sys.argv[3:] if a.endswith('.wav')]; rg = [float(a) for a in sys.argv[3:] if not a.endswith('.wav')] or [0, DUR]; tmp = out + '.tmp.mp4'
        ff = subprocess.Popen([portable.ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-'] + (['-i', snd[0]] if snd else []) + ['-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p'] + (['-c:a', 'aac', '-b:a', '256k', '-shortest'] if snd else []) + ['-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        draw(list(range(round(rg[0] * FPS), round(rg[1] * FPS))), lambda f, im: ff.stdin.write(im.tobytes())); ff.stdin.close(); ff.wait(); os.replace(tmp, out)
    else:
        ts = [float(x) for x in sys.argv[3].split(',')]; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8; k = (1120 if cols > 2 else 1440) // cols; im = {}; draw(sorted({round(t * FPS) for t in ts}), im.__setitem__); h = k * 16 // 9; o = Image.new('RGB', (cols * k, -(-len(ts) // cols) * h))
        for i, t in enumerate(ts): o.paste(im[round(t * FPS)].resize((k - 3, h - 3), Image.LANCZOS), (i % cols * k, i // cols * h)); ImageDraw.Draw(o).text((i % cols * k + 3, i // cols * h + 2), f'{t:.2f}', (0, 255, 0))
        o.save(sys.argv[2])
    print('done', round(time.time() - t0, 1), 's')
