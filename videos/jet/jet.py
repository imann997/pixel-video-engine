"""The jet: an original twin-engine fighter. Body frame: x right, y up, z aft (nose at 0, about 18.5 m long)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable
from geo import *

HERE = os.path.dirname(os.path.abspath(__file__))
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
smax = lambda a, b, k: -smin(-a, -b, k)

W = spline([0, .5, 1.5, 3, 4.6, 6.2, 8, 10.5, 13, 15.5, 17.2, 18.2], [.015, .20, .50, .84, 1.05, 1.18, 1.42, 1.60, 1.62, 1.56, 1.40, 1.2])
TOP = spline([0, .5, 1.5, 3, 4.6, 6.2, 8, 10.5, 13, 15.5, 17.2, 18.2], [-.02, .10, .27, .47, .66, .84, .92, .86, .72, .54, .32, .15])
BOT = spline([0, .5, 1.5, 3, 4.6, 6.2, 8, 10.5, 13, 15.5, 17.2, 18.2], [-.06, -.21, -.40, -.62, -.78, -.86, -.92, -.94, -.88, -.70, -.40, -.2])
CH = spline([0, 1.5, 4.6, 8, 13, 18.2], [-.04, -.04, .02, .12, .12, .06])
XLE = lambda z: np.interp(z, [4.6, 5.4, 7.0, 7.6], [.9, 1.10, 1.70, 1.9])


def rbox(x, y, hx, hy, r):
    a, b = np.abs(x) - hx + r, np.abs(y) - hy + r
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def body(x, y, z):
    ax = np.abs(x); zz = np.clip(z, 0, 18.2); w, t, b, c = W(zz), TOP(zz), BOT(zz), CH(zz)
    up = y > c; h = np.where(up, t - c, c - b); v = np.abs(y - c) / h; m = np.where(up, 1.32, np.interp(zz, [5, 8], [1.35, 1.9]))
    F = (ax / w) ** 2.1 + (v + 1e-6) ** m; d = (np.sqrt(F) - 1) * np.minimum(w, h) * .8
    d = np.maximum(d, np.maximum(-z, z - 18.0))
    # air intakes: slanted boxes with an overhanging top lip
    nx = ax - 1.20 + (y + .2) * -.22 + np.clip(z - 11, 0, 6) * .07; ny = y + .22 - np.clip(z - 11, 0, 6) * .03
    nac = rbox(nx, ny + .07, .56, .53, .13); front = 6.55 + (.4 - y) * .55 + (ax - .8) * .25
    nac = np.maximum(nac, np.maximum((front - z) * .85, z - 15.5)); d = smin(d, nac, .05 + .25 * np.clip((z - 7.2) / 2.5, 0, 1))
    # strake running from the nose chine into the wing
    e = (ax - XLE(z)) * .9; th = np.minimum(.27, .012 + .20 * np.maximum(-e, 0)); st = np.maximum(np.maximum(np.abs(y - .13) - th, e), np.maximum(4.7 - z, z - 14.5) * .8)
    d = smin(d, st, .10)
    # engine tunnels and the booms that carry the tails
    er = np.interp(z, [8.5, 10, 11.5, 13, 14.2, 15.5, 17], [.0, .40, .66, .77, .80, .78, .70]); en = np.maximum(np.hypot(ax - .92, y + .02) - er, np.maximum(8.6 - z, z - 16.75)); d = smin(d, en, .30)
    bo = np.maximum(rbox(ax - 1.90, y - .10, .30, np.interp(z, [12, 14, 17, 18.3], [.24, .22, .15, .05]), .05), np.maximum(12.2 - z, z - 18.25)); d = smin(d, bo, .16)
    # cuts: ducts, nozzle wells, cockpit
    du = np.maximum(rbox(nx, ny + .07, .505, .475, .09), np.maximum((front - .3 - z) * .85, z - 10.2)); d = np.maximum(d, -du)
    we = np.maximum(np.hypot(ax - .92, y + .02) - .665, 16.45 - z); d = np.maximum(d, -we)
    co = np.maximum(rbox(ax, z - 4.60, .40, 1.05, .36), -.10 - y); return np.maximum(d, -co)


CW = spline([2.75, 3.05, 3.6, 4.4, 5.3, 6.2, 7.0], [.0, .24, .43, .52, .47, .29, .0])
CT = spline([2.75, 3.05, 3.6, 4.4, 5.3, 6.2, 7.0], [.41, .62, .93, 1.24, 1.26, 1.06, .87])


def canopy(me, mat, frame):
    zs = 2.75 + 4.25 * (1 - np.cos(np.linspace(0, np.pi, 90))) / 2; a = np.linspace(-np.pi / 2, np.pi / 2, 60)
    base = TOP(zs) - .10; w, t = np.maximum(CW(zs), .001), CT(zs); ca = np.cos(a)[None]; s = np.sin(a)[None]
    P = np.stack([np.sign(s) * np.abs(s) ** .92 * w[:, None] * (1 + .10 * ca), base[:, None] + (t - base)[:, None] * ca ** .80, np.repeat(zs[:, None], 60, 1)], -1)
    me.grid(P, mat, flip=True)
    for sg in (-1, 1): me.tube(np.stack([sg * (w + .012), TOP(zs) - .03 + .0 * zs, zs], -1)[3:-3], .022, frame, 6)


def foil(u, t):
    return 5 * t * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1036 * u ** 4)


def panel(me, plan, v0, v1, u0, u1, mat, tk=(.055, .040), defl=0., place=None):
    """One closed piece of a wing. plan: rows (span, z leading, z trailing)."""
    plan = np.array(plan, float); v = np.linspace(v0, v1, 26); kn = plan[:, 0]; kn = kn[(kn > v0) & (kn < v1)]; v = np.sort(np.concatenate([v, kn]))
    u = u0 + (u1 - u0) * (1 - np.cos(np.linspace(0, np.pi, 34))) / 2; le, te = np.interp(v, plan[:, 0], plan[:, 1]), np.interp(v, plan[:, 0], plan[:, 2]); c = te - le
    f = (v - plan[0, 0]) / (plan[-1, 0] - plan[0, 0]); T = foil(u, 1)[None] * ((tk[0] + (tk[1] - tk[0]) * f) * c)[:, None] + .004
    z = le[:, None] + c[:, None] * u[None]; X = np.repeat(v[:, None], len(u), 1); sh = lambda y: np.stack([X, y, z], -1); up, dn = sh(T), sh(-T)
    if defl:
        a, zh = np.radians(defl), (le + c * (u0 + .0))[:, None]
        for P in (up, dn): dz = P[..., 2] - zh; y = P[..., 1].copy(); P[..., 1] = y * np.cos(a) - dz * np.sin(a); P[..., 2] = zh + dz * np.cos(a) + y * np.sin(a)
    pl = place or (lambda P: P); g = Mesh()
    g.grid(pl(up), mat, flip=True); g.grid(pl(dn), mat)
    for i in (0, -1): g.grid(pl(np.stack([up[:, i], dn[:, i]], 1)), mat, flip=i == -1); g.grid(pl(np.stack([up[i], dn[i]], 1)), mat, flip=i == 0)
    me.add(g)


WING = [(1.10, 5.05, 14.85), (1.45, 5.90, 14.78), (1.85, 6.72, 14.68), (2.40, 7.62, 14.53), (6.45, 11.40, 13.35), (6.72, 11.95, 13.27)]
STAB = [(1.95, 14.75, 18.45), (3.9, 16.42, 18.75), (4.25, 16.95, 18.40)]
FIN = [(0, 12.35, 16.25), (2.45, 14.55, 16.75), (2.75, 15.05, 16.80)]
CANT = np.radians(27)
WY = .13


def finplace(P):
    h = P[..., 0]; y = P[..., 1]; return np.stack([2.0 + h * np.sin(CANT) + y * np.cos(CANT), .24 + h * np.cos(CANT) - y * np.sin(CANT), P[..., 2]], -1)


def build(mats, fine=.03):
    A = mats.add
    A('skin', (.060, .063, .070), SKIN, rough=.33, metal=.72, coat=.9, crough=.05, ext=(1.0, .16, .012, 0))
    A('glass', (0, 0, 0), GLASS); A('dark', (.045, .046, .052), rough=.5); A('frame', (.02, .02, .022), rough=.3, metal=.6, coat=.5)
    A('nozzle', (.2, .19, .18), NOZZLE, rough=.32, metal=1.); A('liner', (.10, .08, .07), NOZZLE, rough=.6, metal=.4, ext=(1, .55, 0, 0)); A('core', (.1, .1, .1), NOZZLE, rough=.8, ext=(1, 3.4, 0, 0))
    A('suit', (.10, .11, .075), rough=.8); A('helmet', (.55, .55, .57), rough=.25, coat=1); A('visor', (.02, .015, .01), rough=.08, metal=.6, coat=1)
    A('hud', (.0, .0, .0), EMIT, emit=(.25, 2.2, .7)); A('mfd', (0, 0, 0), EMIT, emit=(.4, 1.5, 2.6)); A('strip', (.1, .1, .1), EMIT, emit=(1.6, 2.6, .9))
    A('navr', (0, 0, 0), EMIT, emit=(60, 2, 1)); A('navg', (0, 0, 0), EMIT, emit=(1, 46, 12)); A('navw', (0, 0, 0), EMIT, emit=(40, 40, 46))
    h = Mesh(); key = os.path.join(HERE, f'cache_body_{int(fine * 1000)}.npz'); src = max(os.path.getmtime(os.path.join(HERE, f)) for f in ('jet.py', 'geo.py'))
    if os.path.exists(key) and os.path.getmtime(key) > src: z = np.load(key); T, N = z['T'], z['N']
    else: T, N = surface_nets(body, (0, -1.15, -.1), (2.7, 1.25, 18.4), fine); np.savez(key, T=T, N=N)
    duct = (T[..., 2].mean(1) > 6.9) & (T[..., 2].mean(1) < 10.6) & (np.abs(T[..., 0].mean(1) - 1.2) < .75) & (body(*(T.mean(1) + N.mean(1) * .35).T) < 0.2)
    cock = (T[..., 0].mean(1) < .44) & (np.abs(T[..., 2].mean(1) - 4.45) < 1.3) & (T[..., 1].mean(1) < TOP(T[..., 2].mean(1)) - .06) & (T[..., 1].mean(1) > -.13)
    h.tris(T, N, None, np.where(cock | (duct & (N.mean(1)[:, 2] < -.5)), mats['dark'], mats['skin']))
    s = mats['skin']; wp = lambda P: P + [0, WY, 0]
    panel(h, WING, 1.10, 2.43, .0, .755, s, (.040, .040), place=wp); panel(h, WING, 2.45, 6.72, .145, .755, s, place=wp)
    panel(h, WING, 2.45, 6.40, .0, .139, s, place=wp); panel(h, WING, 6.42, 6.72, .0, .14, s, place=wp)
    panel(h, WING, 2.22, 4.35, .762, 1., s, defl=7, place=wp); panel(h, WING, 4.38, 6.30, .762, 1., s, defl=-9, place=wp); panel(h, WING, 6.32, 6.72, .76, 1., s, place=wp)
    panel(h, STAB, 2.25, 4.25, 0, 1, s, (.045, .035), defl=0, place=lambda P: np.stack([P[..., 0], .08 + P[..., 1] + (P[..., 2] - 17.0) * -.09, P[..., 2]], -1))
    panel(h, FIN, 0, 2.75, 0, .69, s, (.05, .04), place=finplace); panel(h, FIN, .25, 2.40, .70, 1, s, (.05, .04), defl=5, place=finplace); panel(h, FIN, 2.42, 2.75, .69, 1, s, (.05, .04), place=finplace); panel(h, FIN, 0, .24, .69, 1, s, (.05, .04), place=finplace)
    # nozzle: fixed ring, two rows of petals, glowing liner
    c = np.array([.92, -.02, 0]); h.lathe([(16.40, .60), (16.42, .675), (16.72, .672), (16.80, .655), (16.82, .60)], c, mats['frame'], 72, flip=True)
    for row, (n, z0, r0, z1, r1, off) in enumerate([(15, 16.78, .650, 17.72, .520, 0), (15, 16.80, .625, 17.62, .500, .5)]):
        for i in range(n):
            a0 = (i + off) * 2 * np.pi / n; q = np.linspace(-1, 1, 7) * np.pi / n * (.90 if row == 0 else .98); k = np.linspace(0, 1, 9)
            r = r0 + (r1 - r0) * (k ** 1.35); tip = (1 - np.abs(q) / np.abs(q).max()) * .10
            def sheet(dr): return np.stack([c[0] + np.cos(a0 + q)[None] * (r[:, None] + dr) * (1 / np.cos(q * .5))[None], c[1] + np.sin(a0 + q)[None] * (r[:, None] + dr) * (1 / np.cos(q * .5))[None], z0 + (z1 - z0) * k[:, None] + tip[None] * k[:, None] ** 4], -1)
            o, i_ = sheet(0), sheet(-.022); m = mats['nozzle']; g = Mesh(); g.grid(o, m, flip=True); g.grid(i_, mats['liner']); g.grid(np.stack([o[-1], i_[-1]], 0), m)
            for e in (0, -1): g.grid(np.stack([o[:, e], i_[:, e]], 1), m, flip=e == 0)
            h.add(g)
            if row == 0: cz = np.stack([c[0] + np.cos(a0) * (r + .012), c[1] + np.sin(a0) * (r + .012), z0 + (z1 - z0) * k], -1)[1:7]; h.tube(cz, .012, m, 6)
    h.lathe([(17.55, .49), (17.1, .50), (16.6, .56), (15.6, .55)], c, mats['liner'], 48, flip=False)
    h.lathe([(15.75, .56), (15.76, .30), (15.60, .22), (15.72, .0005)], c, mats['core'], 48, flip=False)
    for i in range(12): a = i * np.pi / 6; h.boxes(c + [np.cos(a) * .33 - .02, np.sin(a) * .33 - .02, 16.0], c + [np.cos(a) * .33 + .02, np.sin(a) * .33 + .02, 16.05], mats['dark'])
    # lights and small parts
    nav = Mesh(); nav.sphere((6.70, WY, 12.2), .05, 0, 8, (.5, .6, 2.2))
    for y0, z0 in ((.42, 1.9),): pass
    fs = lambda hh, z: finplace(np.array([[hh, .062, z]]))[0]
    h.quads([[fs(1.15, 14.75), fs(1.15, 15.55), fs(1.27, 15.55), fs(1.27, 14.75)][::1]], mats['strip']); h.quads([[fs(1.15, 14.75) * 1, fs(1.27, 14.75), fs(1.27, 15.55), fs(1.15, 15.55)]], mats['strip'])
    me = Mesh(); me.add(h); me.add(h, mirror=True)
    for sg, k in ((1, 'navg'), (-1, 'navr')):
        me.add(nav, mirror=sg < 0); me.m[-1][:] = mats[k]
    canopy(me, mats['glass'], mats['frame'])
    # cockpit: tub, seat, panel, pilot
    d, su = mats['dark'], mats['suit']
    me.boxes((-.38, -.1, 3.30), (.38, .40, 3.62), d); me.boxes((-.42, .02, 3.6), (-.27, .33, 5.2), d); me.boxes((.27, .02, 3.6), (.42, .33, 5.2), d); me.boxes((-.24, -.1, 4.75), (.24, .92, 4.98), d); me.boxes((-.15, .86, 4.70), (.15, 1.05, 4.92), d)
    me.quads([[(-.30, .10, 3.63), (-.04, .10, 3.63), (-.04, .34, 3.63), (-.30, .34, 3.63)], [(.04, .10, 3.63), (.30, .10, 3.63), (.30, .34, 3.63), (.04, .34, 3.63)]], mats['mfd'])
    me.quads([[(-.10, .42, 3.52), (.10, .42, 3.52), (.09, .60, 3.62), (-.09, .60, 3.62)]], mats['hud'])
    me.sphere((0, .44, 4.62), .20, su, 14, (1.15, 1.45, .75)); me.sphere((-.20, .58, 4.56), .10, su, 10); me.sphere((.20, .58, 4.56), .10, su, 10); me.tube([(.22, .56, 4.5), (.30, .36, 4.35), (.27, .32, 4.05)], .055, su); me.tube([(-.22, .56, 4.5), (-.30, .36, 4.35), (-.27, .32, 4.0)], .055, su)
    me.sphere((0, .87, 4.50), .145, mats['helmet'], 18, (.92, 1.05, 1.1)); me.sphere((0, .875, 4.455), .125, mats['visor'], 16, (.93, .72, 1.12)); me.sphere((0, .775, 4.36), .06, d, 10)
    me.tube([(0, -.05, -.62), (0, -.045, .1)], [.008, .018], mats['frame'], 8)
    for x, y, z in ((0, .93, 8.4), (0, -.94, 7.0)):
        sg = np.sign(y); b = np.array([[-.012, 0, 0], [.012, 0, 0], [.012, 0, .26], [-.012, 0, .26]]); tp = b * [.4, 1, .45] + [0, sg * .16, .15]; b = b + [x, y - sg * .04, z]; tp = tp + [x, y, z]
        me.quads(np.stack([np.stack([b[i], b[(i + 1) % 4], tp[(i + 1) % 4], tp[i]]) for i in range(4)] + [tp]), mats['frame'])
    return me


def skin():
    """Paint maps, 3 layers (top, bottom, side): R panel lines, G orange accent, B tone, A white markings."""
    w, h = 4096, 3072; px = lambda z: z / 19.5 * w; py = lambda x: (.5 + x / 14.625) * h; rng = np.random.default_rng(5); out = []
    F = lambda s, b=True: portable.font('technical', s)
    le = lambda x: np.interp(x, [q[0] for q in WING], [q[1] for q in WING]); te = lambda x: np.interp(x, [q[0] for q in WING], [q[2] for q in WING])
    def zig(a, b, n=5, amp=.07):
        a, b = np.array(a, float), np.array(b, float); d = b - a; nn = np.array([-d[1], d[0]]) / np.hypot(*d); t = np.linspace(0, 1, 2 * n + 1)
        return [tuple(a + d * k + nn * amp * (i % 2)) for i, k in enumerate(t)]
    for L in range(3):
        R, G, B, Al = [Image.new('L', (w, h), v) for v in (0, 0, 128, 0)]; r, g, b, a = [ImageDraw.Draw(i) for i in (R, G, B, Al)]
        def ln(pts, v=235, wd=6, sym=True, dr=None):
            for s in ((1, -1) if sym else (1,)): (dr or r).line([(px(z), py(s * x)) for z, x in pts], fill=v, width=wd, joint='curve')
        def pol(pts, dr, v, sym=True):
            for s in ((1, -1) if sym else (1,)): dr.polygon([(px(z), py(s * x)) for z, x in pts], fill=v)
        def door(z0, z1, x0, x1, n=3, tone=None):
            p = zig((z0, x0), (z0, x1), n, .06) + zig((z1, x1), (z1, x0), n, .06); pol(p, b, int(tone or rng.integers(66, 190))); ln(p + [p[0]])
            for q in np.linspace(z0 + .05, z1 - .05, max(3, int((z1 - z0) / .11))):
                for x in (x0 + .035, x1 - .035):
                    for s in (1, -1): r.ellipse([px(q) - 1.5, py(s * x) - 1.5, px(q) + 1.5, py(s * x) + 1.5], fill=140)
        if L < 2:
            for z0, z1 in zip([0, 1.9, 3.0, 6.3, 7.7, 9.3, 10.9, 12.5, 14.1, 15.6], [1.9, 3.0, 6.3, 7.7, 9.3, 10.9, 12.5, 14.1, 15.6, 18.3]):
                for x0, x1 in ((0, .5), (.5, 1.1), (1.1, 2.0)): pol([(z0, x0), (z1, x0), (z1, x1), (z0, x1)], b, int(rng.integers(84, 172)))
            for z in (1.9, 6.3, 9.3, 12.5, 15.6): ln(zig((z, 0), (z, 2.0), 7, .06))
            for z in (3.0, 7.7, 10.9, 14.1, 16.3): ln([(z, 0), (z, 2.0)])
            ln([(1.9, .28), (6.3, .62), (9, .62), (16.3, .30)]); ln([(6.6, 1.12), (12, 1.25), (16.3, 1.45)])
            xs = np.linspace(1.75, 6.6, 9)
            for i, (x0, x1) in enumerate(zip(xs[:-1], xs[1:])):
                for u0, u1 in ((.145, .33), (.33, .55), (.55, .755)):
                    P = lambda x, u: (le(x) + (te(x) - le(x)) * u, x); pol([P(x0, u0), P(x1, u0), P(x1, u1), P(x0, u1)], b, int(rng.integers(84, 172)))
            for u in (.33, .55): ln([(le(x) + (te(x) - le(x)) * u, x) for x in (1.75, 6.6)], 200)
            for x in xs[1:-1:2]: ln([(le(x) + (te(x) - le(x)) * u, x) for u in (.145, .755)], 200)
            for u, st in ((.16, .09), (.345, .09), (.535, .09), (.745, .07)):
                for x in np.arange(2.2, 6.5, st):
                    z = le(x) + (te(x) - le(x)) * u
                    for s in (1, -1): r.ellipse([px(z) - 1.4, py(s * x) - 1.4, px(z) + 1.4, py(s * x) + 1.4], fill=120)
            # orange accents: wing chevron band, tip, leading root
            band = [(3.9, 4.7), (5.0, 5.18)]
            for x0, x1 in band: pol([(le(x0) - .3, x0), (le(x1) - .3, x1), (te(x1) + .4, x1), (te(x0) + .4, x0)], g, 255)
            # white pinstripes beside the bands, dark radome, dark engine bay
            for x0, x1 in ((3.74, 3.80), (5.28, 5.34)): pol([(le(x0) - .3, x0), (le(x1) - .3, x1), (te(x1) + .4, x1), (te(x0) + .4, x0)], a, 255)
            pol([(0, 0), (0, .7), (1.75, .7), (1.9, 0)], g, 255); pol([(1.98, 0), (1.83, .7), (1.88, .7), (2.03, 0)], a, 255); pol(zig((15.75, 0), (15.75, 1.62), 6, .10) + [(17.6, 1.62), (17.6, 0)], g, 255)
            nt = Image.new('L', (420, 300), 0); ImageDraw.Draw(nt).text((210, 150), '20', 255, F(290), anchor='mm'); nt = nt.transpose(Image.FLIP_TOP_BOTTOM)
            if L == 0:
                for sx in (2.95, -2.95): Al.paste(255, (int(px(11.35)) - 210, int(py(sx)) - 150), nt)
            pol([(16.0, 3.55), (16.6, 3.72), (19.2, 3.72), (19.2, 3.55)], g, 255)
            if L == 0:
                door(7.9, 9.0, .10, .48); door(9.6, 10.7, .72, 1.14, 4); door(11.2, 12.2, .12, .58); door(12.9, 13.9, .75, 1.25, 4); door(14.4, 15.3, .15, .62)
                pol([(6.9, 0), (7.5, .16), (17.4, .11), (17.4, 0)], g, 255); pass
                for s, t in ((1, 'NO STEP'), (-1, 'NO STEP')):
                    im = Image.new('L', (150, 34), 0); ImageDraw.Draw(im).text((2, 2), t, 255, F(26)); im = im.rotate(90 if s > 0 else -90, expand=True); Al.paste(im, (int(px(13.0)), int(py(s * 3.1)) - 75))
            else:
                door(7.2, 11.4, .05, .62, 5, 120); door(7.6, 10.6, 1.15, 1.75, 5, 138); door(12.0, 14.4, 1.35, 1.95, 4, 118); door(2.3, 4.1, .04, .30, 3, 136); door(12.2, 14.6, .2, .8, 4)
        else:   # side view: q.y = .5 - y/14.6, both sides share it
            Y = lambda y: -y
            for z in (1.9, 3.0, 6.3, 7.7, 9.3, 10.9, 12.5, 14.1, 15.6): ln([(z, Y(-1)), (z, Y(1.0))], sym=False)
            ln([(1.2, Y(-.18)), (6, Y(-.30))], sym=False); ln([(7, Y(-.45)), (16, Y(-.42))], sym=False); ln([(7, Y(.02)), (16, Y(.0))], sym=False)
            for z0 in (8.0, 9.6, 11.2, 12.9): p = zig((z0, Y(-.36)), (z0, Y(-.08)), 2, .05) + zig((z0 + .9, Y(-.08)), (z0 + .9, Y(-.36)), 2, .05); pol(p, b, int(rng.integers(100, 160)), False); ln(p + [p[0]], sym=False)
            pol([(0, -1), (0, 1), (1.75, 1), (1.75, -1)], g, 255, False); pol([(1.83, -1), (1.83, 1), (1.88, 1), (1.88, -1)], a, 255, False)
            fy = lambda hh: .24 + hh * np.cos(CANT); fl = lambda hh: np.interp(hh, [q[0] for q in FIN], [q[1] for q in FIN]); ft = lambda hh: np.interp(hh, [q[0] for q in FIN], [q[2] for q in FIN])
            for u in (.22, .46): ln([(fl(hh) + (ft(hh) - fl(hh)) * u, Y(fy(hh))) for hh in (.25, 2.7)], 200, sym=False)
            for hh in (.25, .95, 1.65, 2.35): ln([(fl(hh) + (ft(hh) - fl(hh)) * u, Y(fy(hh))) for u in (0, .69)], 210, sym=False)
            pol([(fl(2.02) - .4, Y(fy(2.02))), (17.4, Y(fy(2.02))), (17.4, Y(fy(3.1))), (13.4, Y(fy(3.1)))], g, 255, False); pol([(fl(1.80) - .4, Y(fy(1.80))), (17.4, Y(fy(1.80))), (17.4, Y(fy(1.90))), (fl(1.9) - .4, Y(fy(1.90)))], g, 255, False)
            im = Image.new('L', (300, 170), 0); ImageDraw.Draw(im).text((150, 85), '20', 255, F(150), anchor='mm'); Al.paste(im, (int(px(14.55)), int(py(Y(fy(.72)))) - 85))
        n = np.asarray(Image.fromarray((rng.random((192, 256)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float); n2 = np.asarray(Image.fromarray((rng.random((24, 32)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float)
        Bn = np.clip(np.asarray(B.filter(ImageFilter.GaussianBlur(1)), float) + (n - 128) * .10 + (n2 - 128) * .16, 0, 255).astype(np.uint8)
        out.append(np.stack([np.asarray(R), np.asarray(G), Bn, np.asarray(Al)], -1))
    return np.stack(out)


def skinmap():
    """the paint maps, painted once and kept (150 MB on disk)"""
    key = os.path.join(HERE, 'cache_skin.npy')
    if not os.path.exists(key) or os.path.getmtime(key) < os.path.getmtime(os.path.join(HERE, 'jet.py')): np.save(key + f'.{os.getpid()}.npy', skin()); os.replace(key + f'.{os.getpid()}.npy', key)
    return np.load(key)


if __name__ == '__main__':          # python jet.py front,side,back,top,low,cock     look at the model from all sides
    import time
    from render import render, look
    from post import develop
    t = time.time(); mats = Mats(); me = build(mats, float(sys.argv[2]) if len(sys.argv) > 2 else .04); floor = mats.add('floor', (.10, .105, .115), rough=.35, coat=.4, crough=.15)
    me.quads([[(-60, -3.2, -60), (-60, -3.2, 80), (60, -3.2, 80), (60, -3.2, -60)]], floor)
    li = Lights(); sc = pack(me, mats, li, np.zeros((4, 4, 4), np.uint8), skinmap(), np.eye(4)); print('mesh', me.count(), round(time.time() - t, 1), 's')
    views = dict(front=((9, 4.5, -9), (0, 0, 8.6), 44), top=((0.01, 24, 9.2), (0, 0, 9.21), 46), back=((8, 3.5, 28), (0, 0, 11), 40), side=((22, 1.5, 9), (0, .2, 9), 46), cock=((3.6, 2.6, .6), (0, .4, 4.6), 34), low=((-8, -2.4, -4), (0, 0, 7), 50))
    for k in sys.argv[1].split(','):
        c = views[k]; img, _, _ = render(sc, look(*c), (1000, 620), 60, 6, mode=1, quiet=True); develop(img, 1.1, bloom=.15).save(f'jet_{k}.png')
    print('done', round(time.time() - t, 1), 's')
