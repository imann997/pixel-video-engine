"""The neon river city. The river runs along z; the camera looks towards -z. River edges at x = +-19."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable
from geo import *

BANK, QY = 19.0, 2.6
Y = np.array([0., 1, 0])
AT = 4096
PAL = dict(pink=(255, 60, 150), cyan=(60, 220, 255), amber=(255, 170, 50), red=(255, 50, 45), violet=(165, 85, 255), green=(70, 255, 160), white=(255, 236, 215), blue=(70, 120, 255), orange=(255, 110, 35))


def font(names, s):
    return portable.font(names, s)


def signs():
    """Atlas with vertical signs (256x1280), shop signs (1024x256) and big screens (1024x512). Returns image + list of uv boxes with mean colour."""
    im = Image.new('RGB', (AT, AT)); V, H, S = [], [], []; rng = np.random.default_rng(11)
    jp = ['japanese', 'sans_bold']; en = ['technical']; fat = ['impact.ttf', 'Impact.ttf', 'heavy']; ser = ['serif_bold']; scr = ['script']
    words = ['ラーメン', 'NOVA', '夜空ホテル', 'RADIO', '喫茶', 'LUNA', 'カラオケ', 'JAZZ', '酒場', 'ORBIT', '電気街', 'DINER', '寿司', 'ECHO', '薬', 'CINEMA', 'ゲーム', 'SAKE', '麺屋', 'BOOKS', '星の湯', 'DISCO', '焼鳥', 'TOKI', '写真館', 'PULSE', '銭湯', 'NEON', '楽器', 'TAXI', '花屋', '24H']
    cols = list(PAL)
    def neon(d_im, draw, col, w):
        """draw(d, fill, extra width): glow, coloured tube, hot core."""
        m = Image.new('L', d_im.size); draw(ImageDraw.Draw(m), w); a = np.asarray(m, float) / 255; core = Image.new('L', d_im.size); draw(ImageDraw.Draw(core), max(1, w // 3)); k = np.asarray(core.filter(ImageFilter.GaussianBlur(1.2)), float)[..., None] / 255
        g = sum(np.asarray(m.filter(ImageFilter.GaussianBlur(s)), float) * q for s, q in ((5, .5), (18, .45), (45, .35)))[..., None] / 255; c = np.array(col, float)
        o = np.asarray(d_im, float) + g * c * .42 + a[..., None] * c * .85; o = o * (1 - .72 * k) + k * .72 * (c * .35 + 255 * .75); return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
    def put(t, x, y, lst):
        im.paste(t, (x, y)); a = (np.asarray(t, float) / 255) ** 2; e = 1.5 / AT; lst.append(((x / AT + e, (x + t.width) / AT - e, (y + t.height) / AT - e, y / AT + e), a.mean((0, 1))))
    for i, wd in enumerate(words):
        c = PAL[cols[(i * 4 + i // 9) % 9]]; box = i % 4 in (1, 3) and i % 8 != 5; jpn = ord(wd[0]) > 255; n = len(wd); t = Image.new('RGB', (256, 1280), tuple(int(v * .025) + 2 for v in c)); s = int(min(190, 1120 / n * .92)); f = font(jp if jpn else (fat, en, ser)[i % 3], s); st = min(1130 / n, s * 1.12); y0 = 640 - st * (n - 1) / 2
        if box:
            bg = np.array(c, float) * np.linspace(.50, .74, 1280)[:, None, None] ** 1.1; t = Image.fromarray(np.broadcast_to(bg, (1280, 256, 3)).astype(np.uint8).copy()); d = ImageDraw.Draw(t); d.rectangle((0, 0, 255, 1279), outline=(12, 10, 14), width=9); ink = (6, 4, 10)
            for k, ch in enumerate(wd): d.text((128, y0 + st * k), ch, ink, f, anchor='mm', stroke_width=5, stroke_fill=ink)
        else:
            def dr(d, w):
                for k, ch in enumerate(wd): d.text((128, y0 + st * k), ch, 0, f, anchor='mm', stroke_width=max(1, w // 2), stroke_fill=255)
                for k, ch in enumerate(wd): d.text((128, y0 + st * k), ch, 0, f, anchor='mm')
            t = neon(t, dr, c, 9); c2 = PAL[cols[(i * 4 + 3) % 9]]; t = neon(t, lambda d, w: d.rounded_rectangle((18, 18, 237, 1261), 34, outline=255, width=max(2, w)), c2, 8)
        put(t, (i % 16) * 256, (i // 16) * 1280, V)
    shop = ['MIDNIGHT NOODLES', '夜のカフェ', 'Blue Moon Bar', 'RECORDS', 'らーめん 一番', 'Laundry 24h', 'FLOWERS', '古本屋', 'PIZZA', 'Tea House', '居酒屋 川', 'CAMERA', 'Bakery', '文具', 'GAMES', 'Night Market']
    for i, wd in enumerate(shop):
        c = PAL[cols[(i * 5 + 2) % 9]]; jpn = any(ord(q) > 255 for q in wd); f = font(jp if jpn else (scr if i % 3 == 2 else en), int(min(150, 1500 / max(4, len(wd)) * (.62 if jpn else 1))))
        if i % 2: t = Image.new('RGB', (1024, 256), tuple(int(v * .5 + 120) for v in c)); d = ImageDraw.Draw(t); d.text((512, 128), wd, (24, 14, 20), f, anchor='mm'); d.rectangle((0, 0, 1023, 255), outline=tuple(int(v * .4) for v in c), width=10)
        else: t = neon(Image.new('RGB', (1024, 256), (10, 8, 12)), lambda d, w: (d.text((512, 122), wd, 0, f, anchor='mm', stroke_width=max(1, w // 2), stroke_fill=255), d.text((512, 122), wd, 0, f, anchor='mm')), c, 8)
        put(t, (i % 4) * 1024, 2560 + (i // 4) * 256, H)
    yy, xx = np.mgrid[0:512, 0:1024] / 512.
    for i in range(4):      # abstract LED art
        p = i * 1.7; a = np.sin(xx * 3 + np.sin(yy * 4 + p) * 1.6 + p); b = np.sin(yy * 5 - xx * 2 + p * 2 + a); A, B, C = [np.array(PAL[k], float) for k in (('pink', 'violet', 'amber'), ('cyan', 'blue', 'pink'), ('orange', 'red', 'amber'), ('cyan', 'green', 'violet'))[i]]
        t = A * np.clip(a, 0, 1)[..., None] + B * np.clip(-a, 0, 1)[..., None] * .9 + C * np.clip(b, 0, 1)[..., None] ** 3 * .8; r = np.hypot(xx - 1 - .3 * np.sin(p), yy - .5); t += np.where((r > .27) & (r < .285), 200, 0)[..., None]
        t *= (.72 + .28 * (np.arange(1024) % 4 > 0))[None, :, None] * (.72 + .28 * (np.arange(512) % 4 > 0))[:, None, None]; put(Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)), i * 1024, 3584, S)
    return np.dstack([np.asarray(im), np.full((AT, AT), 255, np.uint8)]), V, H, S


class City:
    def __init__(self, mats, seed=4):
        self.m, self.me, self.li, self.rng = mats, Mesh(), Lights(), np.random.default_rng(seed); self.atlas, self.V, self.H, self.S = signs(); A = mats.add
        A('brick', (.21, .085, .058), WALL, rough=.55, ext=(1, 0, 0, 0)); A('brick2', (.13, .075, .06), WALL, rough=.55, ext=(1, 0, 0, 0)); A('conc', (.17, .165, .17), WALL, rough=.5); A('conc2', (.09, .095, .11), WALL, rough=.45)
        A('metalp', (.10, .11, .13), WALL, rough=.35, metal=.5, coat=.4, ext=(2, 0, 0, 0)); A('trim', (.035, .036, .042), rough=.35, metal=.5, coat=.5); A('sill', (.24, .23, .22), rough=.55); A('stone', (.14, .135, .13), WALL, rough=.35, coat=.35, crough=.12)
        A('w_brick', kind=WINDOW, emit=(1.5, 1.32, 1.1), ext=(1.3, 1.9, 4.0, .50)); A('w_off', kind=WINDOW, emit=(1.2, 1.2, 1.25), ext=(1.7, 3.0, 7.0, .55)); A('w_conc', kind=WINDOW, emit=(1.5, 1.32, 1.1), ext=(2.4, 1.8, 4.5, .52)); A('w_shop', kind=WINDOW, emit=(2.6, 2.3, 1.9), ext=(4.6, 3.1, 6.0, 1.)); A('w_far', kind=WINDOW, emit=(1.4, 1.2, 1.05), ext=(2.2, 2.6, 5.0, .46))
        A('sign', kind=SIGN, emit=(13.,) * 3, light=1); A('shopsign', kind=SIGN, emit=(8.,) * 3, light=1); A('screen', kind=SIGN, emit=(7.,) * 3, light=1)
        A('pave', (.13, .13, .14), PAVE); A('rail', (.05, .05, .055), rough=.3, metal=.7, coat=.6); A('lamp', (0, 0, 0), EMIT, emit=(46, 28, 12), light=1); A('bulb', (0, 0, 0), EMIT, emit=(34, 21, 9)); A('redl', (0, 0, 0), EMIT, emit=(40, 1.5, 1))
        A('leaf', (.045, .10, .03), rough=.45, coat=.4, crough=.2); A('bark', (.06, .045, .035), rough=.8); A('cloth', (.03, .035, .05), rough=.8); A('awn', (.32, .05, .05), rough=.6); A('awn2', (.05, .13, .18), rough=.6); A('brolly', (.30, .32, .36), rough=.2, coat=1); A('brolly2', (.45, .06, .08), rough=.2, coat=1)
        for k, c in PAL.items(): e = (np.array(c) / 255) ** 2 * 12; A('led_' + k, (0, 0, 0), EMIT, emit=tuple(e), light=1)
        A('water', kind=WATER)

    # ---- facades
    def facade(self, o, n, w, h, style, near, y0=0):
        """o: lower-left corner seen from outside, n: outward normal."""
        me, m, rng = self.me, self.m, self.rng; o, n = np.array(o, float), np.array(n, float); tx = np.cross(Y, n)
        spec = dict(brick=(2.6, 3.3, 1.3, 1.9, .8, .22, 'w_brick', ('brick', 'brick2')[rng.integers(2)]), office=(1.9, 3.6, 1.7, 3.0, .35, .10, 'w_off', 'metalp'), conc=(3.3, 3.2, 2.4, 1.8, .85, .28, 'w_conc', ('conc', 'conc2')[rng.integers(2)]), far=(2.9, 3.6, 2.2, 2.6, .5, 0, 'w_far', 'conc2'))[style]
        cw, ch, ww, wh, sy, rec, win, wall = spec; nu, nv = max(1, int(w / cw)), max(1, int(h / ch)); cw, ch = w / nu, h / nv; ww = min(ww, cw - .1) if style != 'office' else cw - .16
        i, j = [a.ravel() for a in np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij')]; W, WM = m[wall], m[win]
        pt = lambda u, v, d=0: o + tx * np.asarray(u, float)[..., None] + Y * np.asarray(v, float)[..., None] + n * np.asarray(d, float)[..., None]
        R = lambda u0, u1, v0, v1, d0=0, d1=None: np.stack([pt(u0, v0, d0), pt(u1, v0, d0), pt(u1, v1, d0 if d1 is None else d1), pt(u0, v1, d0 if d1 is None else d1)], 1)
        jj = np.arange(nv); z = np.zeros(nv); me.quads(R(z, z + w, jj * ch, jj * ch + sy), W); me.quads(R(z, z + w, jj * ch + sy + wh, (jj + 1) * ch), W)
        a0, a1, b0, b1 = i * cw + (cw - ww) / 2, i * cw + (cw + ww) / 2, j * ch + sy, j * ch + sy + wh; me.quads(R(i * cw, a0, b0, b1), W); me.quads(R(a1, (i + 1) * cw, b0, b1), W)
        sd = rng.integers(0, 1 << 30, len(i)); fl = rng.integers(0, 1 << 30, nv)
        if style == 'office': same = rng.random(len(i)) < .5; sd = np.where(same, fl[j], sd)
        r = -np.full(len(i), rec); me.quads(R(a0, a1, b0, b1, r), WM, sd)
        if not near: return
        zz = np.zeros(len(i)); T = m['trim']
        me.quads(np.stack([pt(a0, b0, r), pt(a0, b0, zz), pt(a0, b1, zz), pt(a0, b1, r)], 1)[:, ::-1], W); me.quads(np.stack([pt(a1, b0, r), pt(a1, b0, zz), pt(a1, b1, zz), pt(a1, b1, r)], 1), W); me.quads(np.stack([pt(a0, b1, r), pt(a1, b1, r), pt(a1, b1, zz), pt(a0, b1, zz)], 1), W); me.quads(np.stack([pt(a0, b0, r), pt(a1, b0, r), pt(a1, b0, zz), pt(a0, b0, zz)], 1), W)
        def bx(u0, u1, v0, v1, d0, d1, mt):
            a, b = pt(u0, v0, d0), pt(u1, v1, d1); me.boxes(np.minimum(a, b), np.maximum(a, b), mt)
        mid = (a0 + a1) / 2; fr = .035
        if style != 'office':
            bx(mid - fr, mid + fr, b0, b1, r, r + .06, T); bx(a0, a1, b0 + wh * .58, b0 + wh * .58 + .06, r, r + .05, T); bx(a0 - .06, a1 + .06, b0 - .09, b0, zz, zz + .14, m['sill'])
            for e in (a0, a1): bx(e - .03, e + .03, b0, b1, r, r + .07, T)
        else: bx(i * cw - .05, i * cw + .05, j * ch, (j + 1) * ch, zz, zz + .28, T); bx(a0, a1, j * ch + sy - .1, j * ch + sy, zz, zz + .10, T)
        if style == 'brick':
            k = rng.random(len(i)) < .10; u = a0[k] + .1; bx(u, u + .8, b0[k] - .62, b0[k] - .12, 0 * u, 0 * u + .38, m['sill'])
            bx(jj[::4] * 0., jj[::4] * 0. + w, jj[::4] * ch - .12, jj[::4] * ch + .12, jj[::4] * 0., jj[::4] * 0. + .16, m['sill'])
        if style == 'conc':
            bay = rng.permutation(nu)[:max(1, nu // 2)]; k = np.isin(i, bay) & (j > 0); u0, u1, v = i[k] * cw + .1, (i[k] + 1) * cw - .1, j[k] * ch; e = 0 * u0
            bx(u0, u1, v - .12, v + .04, e, e + 1.25, m['conc']); bx(u0, u1, v + 1.0, v + 1.06, e + 1.19, e + 1.25, T)
            for q in np.linspace(0, 1, 11): uu = u0 + (u1 - u0 - .03) * q; bx(uu, uu + .03, v, v + 1.0, e + 1.20, e + 1.23, T)
        bx(np.array([0.]), np.array([w]), np.array([h]), np.array([h + .7]), np.array([-.3]), np.array([.18]), T)

    def sign_v(self, x, y, z, w, h, k, side):
        """Blade sign sticking out over the river from a facade at x; side = +1 right bank, -1 left bank."""
        (u0, u1, v0, v1), c = self.V[k % len(self.V)]; x0, x1 = (x - w - .35, x - .35) if side > 0 else (x + .35, x + w + .35); m = self.m; t = .16
        self.me.boxes((x0 - .06, y - .06, z - t + .01), (x1 + .06, y + h + .06, z + t - .01), m['trim']); uv = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
        for s in (1, -1):
            a, b = (x0, x1) if s > 0 else (x1, x0); q = [(a, y, z + s * t), (b, y, z + s * t), (b, y + h, z + s * t), (a, y + h, z + s * t)]; self.me.quads([q], m['sign'], 0, uv)
            self.li.quad(((x0 + x1) / 2, y + h / 2, z + s * (t + .05)), (s * w / 2, 0, 0), (0, h / 2, 0), c * 13)
        for yy in (y + .4, y + h - .4): self.me.boxes((min(x, x1), yy, z - .04), (max(x, x0), yy + .08, z + .04), m['trim'])

    def panel(self, o, n, w, h, cell, mat, gain):
        (u0, u1, v0, v1), c = cell; n = np.array(n, float); tx = np.cross(Y, n); o = np.array(o, float) + n * .12; q = [o, o + tx * w, o + tx * w + Y * h, o + Y * h]
        self.me.quads([q], self.m[mat], 0, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))); lo, hi = np.minimum(q[0], q[2]) - n * .1, np.maximum(q[0], q[2]) - n * .1; ab = np.abs(n); self.me.boxes(lo - .08 * (1 - ab) - .02, hi + .08 * (1 - ab) + .02 * 0, self.m['trim'])
        self.li.quad(o + tx * w / 2 + Y * h / 2 + n * .05, tx * w / 2, Y * h / 2, c * gain)

    def led(self, a, b, col, r=.05, n=1):
        a, b = np.array(a, float), np.array(b, float); m = self.m['led_' + col]; self.me.tube([a, (a + b) / 2, b], r, m, 6); L = np.linalg.norm(b - a); c = (np.array(PAL[col]) / 255) ** 2 * 12; k = max(1, int(L / 14))
        for q in range(k): self.li.point(a + (b - a) * (q + .5) / k, c * 2 * r * L / k * .8, .3)

    def building(self, side, z1, w, dep, h, style, x0, near):
        """z1: end nearest the camera; the block runs to z1-w. x0: distance of the river face from the centre line."""
        rng, me, m = self.rng, self.me, self.m; X = side * x0; g = 4.4; yb = QY + g; hh = h - g
        nf = np.array([-side, 0, 0.]); tx = np.cross(Y, nf); o = np.array([X, yb, z1]) if tx[2] < 0 else np.array([X, yb, z1 - w])
        self.facade(o, nf, w, hh, style, near)
        oc = np.array([min(X, X + side * dep), yb, z1]); self.facade(oc, (0, 0, 1), dep, hh, style if near else 'far', near and z1 > -130)
        lo, hi = np.array([min(X, X + side * dep) + (.32 if side > 0 else 0), QY, z1 - w]), np.array([max(X, X + side * dep) - (.32 if side < 0 else 0), QY + h - .02, z1 - .32]); me.boxes(lo, hi, m['conc2'])
        # shops
        ns = max(1, int(w / 6)); sw = w / ns
        for q in range(ns):
            oo = o + tx * sw * q; oo[1] = QY; T = m['trim']; a = oo + tx * .5; c = lambda p, r: me.boxes(np.minimum(p, r), np.maximum(p, r), T)
            me.quads([[oo, oo + tx * sw, oo + tx * sw + Y * .45, oo + Y * .45]], m['stone']); me.quads([[oo + Y * 3.5, oo + tx * sw + Y * 3.5, oo + tx * sw + Y * g, oo + Y * g]], m['metalp']); c(oo - tx * .02, oo + tx * .5 + Y * 3.5 + nf * .1); c(oo + tx * (sw - .5), oo + tx * sw + Y * 3.5 + nf * .1)
            b = oo + Y * .45 - nf * .02; me.quads([[b + tx * .5, b + tx * (sw - .5), b + tx * (sw - .5) + Y * 3.05, b + tx * .5 + Y * 3.05]], m['w_shop'], rng.integers(1 << 30))
            for k in (1 / 3, 2 / 3): p = b + tx * (.5 + (sw - 1) * k); c(p - tx * .04, p + tx * .04 + Y * 3.05 + nf * .06)
            if z1 > -260:
                self.panel(oo + tx * .7 + Y * 3.55, nf, sw - 1.4, .78, self.H[rng.integers(16)], 'shopsign', 8.); wc = np.array([1., .62, .32]) if rng.random() < .7 else np.array([.6, .8, 1.])
                self.li.point(oo + tx * sw / 2 + Y * 2.4 + nf * .7, wc * 26, .5)
                if rng.random() < .5 and near:
                    p, r_ = oo + tx * .5 + Y * 3.4, oo + tx * (sw - .5) + Y * 3.4; e = nf * 1.5 - Y * .75; aw = m[('awn', 'awn2')[rng.integers(2)]]; me.quads([[p + e, r_ + e, r_, p], [p + e - Y * .22, r_ + e - Y * .22, r_ + e, p + e]], aw)
        # roof
        top = QY + h
        if near:
            for _ in range(3): cx, cz = X + side * rng.uniform(2, dep - 2), z1 - rng.uniform(2, w - 2); s = rng.uniform(.8, 1.8); me.boxes((cx - s, top, cz - s), (cx + s, top + rng.uniform(1, 2.6), cz + s), m['metalp'])
        if h > 60: cx, cz = X + side * dep / 2, z1 - w / 2; me.tube([(cx, top, cz), (cx, top + 6, cz), (cx, top + 13, cz)], [.16, .10, .04], m['trim'], 6); me.sphere((cx, top + 13, cz), .28, m['redl'], 7)
        return X, top

    def build(self):
        rng, me, m, li = self.rng, self.me, self.m, self.li
        for s in (1, -1):
            z = 62.; k = 0 if s > 0 else 5
            while z > -430:
                near = z > -150 and z < 14; w = rng.uniform(15, 27); st = ['brick', 'office', 'conc'][(k + (s < 0)) % 3]; h = dict(brick=rng.uniform(26, 40), office=rng.uniform(46, 84), conc=rng.uniform(34, 58))[st]; x0 = 25.5 + rng.uniform(0, 2.2); dep = rng.uniform(16, 22)
                X, top = self.building(s, z, w, dep, h, st, x0, near)
                # blade signs over the promenade
                nv = rng.integers(1, 4) if z < -14 else rng.integers(0, 2)
                for q in range(nv):
                    hh = rng.uniform(6, 12.5); self.sign_v(X, QY + 5.4 + rng.uniform(0, max(1, min(26, h - hh - 8))), z - w * (q + .5) / nv, hh * .205, hh, rng.integers(32), s)
                if st == 'office' and z > -330:
                    col = ['cyan', 'pink', 'violet', 'blue', 'orange'][rng.integers(5)]; self.led((X - s * .3, QY + 5, z + .1), (X - s * .3, top, z + .1), col, .07)
                    if rng.random() < .6: self.led((X - s * .3, top + .1, z), (X - s * .3, top + .1, z - w), col, .07)
                if z < 14 and rng.random() < .35 and h < 60 and z > -240: self.panel((X + (0 if s < 0 else 0) + (s * 1.5 if s > 0 else -14.), top + .9, z - .5), (0, 0, 1), 12.4, 6.2, self.S[rng.integers(4)], 'screen', 7.)
                # taller block behind
                if rng.random() < .8:
                    H = rng.uniform(75, 165); bx, bw, bz = 50 + rng.uniform(0, 14), rng.uniform(20, 30), z - rng.uniform(0, 8); a = s * bx; lo = min(a, a + s * 24)
                    self.facade((lo, QY, bz), (0, 0, 1), 24, H, 'far', False); nf = np.array([-s, 0, 0.]); t = np.cross(Y, nf); self.facade((a, QY, bz if t[2] < 0 else bz - bw), nf, bw, H, 'far', False); me.boxes((lo + .1, QY, bz - bw), (lo + 23.9, QY + H, bz - .1), m['conc2'])
                    me.tube([(a + s * 12, QY + H, bz - 10), (a + s * 12, QY + H + 8, bz - 10), (a + s * 12, QY + H + 18, bz - 10)], [.3, .2, .06], m['trim'], 6); me.sphere((a + s * 12, QY + H + 18, bz - 10), .4, m['redl'], 7)
                    if rng.random() < .5: self.led((a - s * .3, QY + 40, bz + .2), (a - s * .3, QY + H, bz + .2), ['cyan', 'pink', 'violet', 'amber'][rng.integers(4)], .13)
                z -= w + (0.4 if rng.random() < .7 else rng.uniform(2.5, 5)); k += 1
            # embankment, promenade, railing, lamps
            a, b = sorted((s * BANK, s * 62)); nn = np.array([-s, 0, 0.]); t = np.cross(Y, nn); o = np.array([s * BANK, -1, 70. if t[2] < 0 else -460]); me.quads([[o, o + t * 530, o + t * 530 + Y * (QY + 1), o + Y * (QY + 1)]], m['stone']); me.quads([[(a, QY, 70), (b, QY, 70), (b, QY, -460), (a, QY, -460)]], m['pave'])
            me.boxes((s * BANK - .22, QY - .25, -460), (s * BANK + .28, QY + .12, 70), m['sill']); zz = np.arange(-200, 40, 1.6); e = 0 * zz; x = s * (BANK + .05); me.boxes(np.stack([e + x - .035, e + QY, zz - .035], 1), np.stack([e + x + .035, e + QY + 1.15, zz + .035], 1), m['rail'])
            for y, r in ((1.12, .045), (.80, .02), (.5, .02), (.22, .02)): me.boxes((x - r, QY + y - r, -200), (x + r, QY + y + r, 40), m['rail'])
            zz = np.arange(-1.6, 40, 14.) ; zz = np.arange(-318, 45, 15.5) + (0 if s > 0 else 6)
            for z in zz:
                xl = s * (BANK + .9); me.tube([(xl, QY, z), (xl, QY + 2.6, z), (xl, QY + 5.0, z), (xl - s * .15, QY + 5.4, z), (xl - s * 1.1, QY + 5.6, z)], [.09, .06, .05, .045, .04], m['rail'], 6); p = (xl - s * 1.2, QY + 5.45, z); me.sphere(p, .17, m['lamp'], 9, (1.5, .6, 1.)); li.point((p[0], p[1] - .3, p[2]), np.array([1., .60, .27]) * 62, .2)
            for z in np.arange(-150, 0, 21.) + rng.uniform(-3, 3, 8)[:len(np.arange(-150, 0, 21.))]:
                x = s * (BANK + 3.2); hh = rng.uniform(3.4, 4.6); me.tube([(x, QY, z), (x + .1, QY + hh * .5, z), (x, QY + hh, z)], [.13, .10, .06], m['bark'], 6); n = 1500; c = rng.normal(0, 1, (n, 3)); c /= np.linalg.norm(c, axis=1)[:, None]; bl = rng.normal(0, .75, (9, 3)); c = c * rng.uniform(.5, 1, (n, 1)) ** .5 * .95 + bl[rng.integers(0, 9, n)] * [1, .7, 1] + [x, QY + hh + .6, z]
                u, v = nrm(rng.normal(0, 1, (n, 3))) * .11, nrm(rng.normal(0, 1, (n, 3))) * .07; me.quads(np.stack([c - u - v, c + u - v, c + u + v, c - u + v], 1), m['leaf'])
            for _ in range(26):
                x, z = s * rng.uniform(BANK + 1.2, BANK + 5.5), rng.uniform(-150, -12); y = QY; h = rng.uniform(1.6, 1.85); me.lathe([(y, .10), (y + .8, .16), (y + 1.25, .22), (y + h - .28, .17), (y + h - .24, .06)], (x, 0, z), m['cloth'], 10, axis='y'); me.sphere((x, y + h - .12, z), .115, m['sill'], 7)
                if rng.random() < .75: me.lathe([(y + h + .05, .62), (y + h + .22, .42), (y + h + .33, .18), (y + h + .37, .001)], (x + .1, 0, z), m[('brolly', 'brolly2', 'trim')[rng.integers(3)]], 12, axis='y')
        # arched footbridge
        zb = -118.; t = np.linspace(-1, 1, 41);
        for dz in (-2.4, 2.4): me.tube(np.stack([t * 20.5, QY + 1.2 + 9.5 * (1 - t ** 2), 0 * t + zb + dz], 1), .32, m['metalp'], 8)
        xs = np.linspace(-20.5, 20.5, 42); me.boxes(np.stack([xs[:-1], 0 * xs[:-1] + QY + 2.2, 0 * xs[:-1] + zb - 2.4], 1), np.stack([xs[1:], 0 * xs[1:] + QY + 2.75, 0 * xs[1:] + zb + 2.4], 1), m['conc'])
        for x in np.linspace(-18, 18, 13): yy = QY + 1.2 + 9.5 * (1 - (x / 20.5) ** 2); me.tube([(x, QY + 2.7, zb + 2.4), (x, (yy + QY + 2.7) / 2, zb + 2.4), (x, yy, zb + 2.4)], .05, m['rail'], 5)
        self.led((-20, QY + 2.45, zb + 2.55), (20, QY + 2.45, zb + 2.55), 'amber', .045); L = np.stack([t * 20.5, QY + 1.6 + 9.5 * (1 - t ** 2), 0 * t + zb + 2.55], 1)
        for a in L[1:-1]: me.sphere(a, .13, m['bulb'], 6); li.point(a + [0, 0, .3], np.array([1., .6, .25]) * 5, .2)
        # skyline closing the view
        for i in range(26): x = rng.uniform(-115, 115); H = rng.uniform(70, 210) * (1.15 - abs(x) / 260); w = rng.uniform(18, 34); z = rng.uniform(-620, -470); self.facade((x, 0, z), (0, 0, 1), w, H, 'far', False); me.boxes((x, 0, z - 25), (x + w, H, z - .1), m['conc2']); me.sphere((x + w / 2, H + 3, z), .8, m['redl'], 6)
        me.quads([[(-BANK, 0, 90), (BANK, 0, 90), (BANK, 0, -900), (-BANK, 0, -900)]], m['water'])

    def stage(self, c):
        """Large LED walls that light the jet: right bank beside it, and both banks behind the camera."""
        def wall(side, z0, z1, y, h, k, gain):
            n = np.array([-side, 0, 0.]); t = np.cross(Y, n); self.panel((side * 24.6, y, z0 if t[2] > 0 else z1), n, z1 - z0, h, self.S[k], 'screen', gain)
        g = c['key']; m, me = self.m, self.me; m.rows[m['screen']][8:11] = [g] * 3
        wall(1, -44, -31, 9, 13, 0, g); wall(-1, -8, 16, 10, 13, 1, g * .8); wall(1, 2, 26, 9, 13, 2, g * .7); self.panel((-16, 14, 34), (0, 0, -1), 32, 15, self.S[1], 'screen', g)
        # tall light bars on the right bank: they draw the crisp highlights along the body
        for q, z in enumerate((-28.5, -24.5, -20.5, -16.5, -12.5, -8.5, -4.5)):
            col = np.array([(1., .93, .84), (.45, .85, 1.), (1., .93, .84), (1., .45, .75)][q % 4]) * c['bars']; k = m.add(f'bar{q}', (0, 0, 0), EMIT, emit=tuple(col), light=1); w = .32
            x, y0, y1 = 24.3, 3.6, 25.; me.quads([[(x, y0, z - w), (x, y0, z + w), (x, y1, z + w), (x, y1, z - w)][::-1]], k); self.li.quad((x - .04, (y0 + y1) / 2, z), (0, 0, w), (0, (y1 - y0) / 2, 0), col)
            if self.li.r[-1]: r = list(self.li.r[-1]); r[3] = 2; self.li.r[-1] = tuple(r)
        k = m.add('glow', kind=SIGN, emit=(c['soft'],) * 3); (u0, u1, v0, v1), _ = self.S[2]; me.quads([[(24.95, 3, 6), (24.95, 3, -31), (24.95, 30, -31), (24.95, 30, 6)][::-1]], k, 0, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
        for q, cell in ((((26, 1, 37), (-26, 1, 37), (-26, 15.5, 37), (26, 15.5, 37)), 1), (((-24.95, 2, 34), (-24.95, 2, -6), (-24.95, 10, -6), (-24.95, 10, 34)), 0)):
            (u0, u1, v0, v1), _ = self.S[cell]; me.quads([q], k, 0, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
        # big neon near the camera, chosen by hand
        for side, x, y, z, w, h, k in ((-1, -25.5, 9.5, -43, 2.3, 11.2, 0), (-1, -25.6, 8.2, -56, 2.0, 9.8, 12), (-1, -25.5, 19, -62, 2.4, 11.7, 9), (1, 25.6, 17.5, -52, 2.5, 12.2, 2), (1, 25.6, 8.4, -61, 2.0, 9.8, 16), (1, 25.6, 9, -84, 2.3, 11.2, 6), (-1, -25.6, 9, -86, 2.2, 10.7, 8), (-1, -25.6, 23, -98, 2.6, 12.7, 14), (1, 25.6, 23, -104, 2.6, 12.7, 20)): self.sign_v(x, y, z, w, h, k, side)
        # landmark towers in the gap behind the jet
        for x, z, w, H, col in ((26, -300, 30, 205, 'cyan'), (-58, -330, 34, 240, 'amber'), (62, -360, 36, 265, 'violet'), (-22, -470, 30, 230, 'pink')):
            self.facade((x, 0, z), (0, 0, 1), w, H * .72, 'far', False); me.boxes((x, 0, z - 26), (x + w, H * .72, z - .1), m['conc2']); q = w * .16; self.facade((x + q, H * .72, z - 4), (0, 0, 1), w - 2 * q, H * .28, 'far', False); me.boxes((x + q, H * .72, z - 22), (x + w - q, H, z - 4.1), m['conc2'])
            for e, y0, y1, zz in ((x, 0, H * .72, z), (x + w, 0, H * .72, z), (x + q, H * .72, H, z - 4), (x + w - q, H * .72, H, z - 4)): self.led((e, y0 + 12, zz + .3), (e, y1, zz + .3), col, .17)
            for y, a, b, zz in ((H, x + q, x + w - q, z - 4), (H * .97, x + q, x + w - q, z - 4)): self.led((a, y, zz + .3), (b, y, zz + .3), col, .2)
            me.tube([(x + w / 2, H, z - 12), (x + w / 2, H + 16, z - 12), (x + w / 2, H + 34, z - 12)], [.8, .4, .12], m['trim'], 6); me.sphere((x + w / 2, H + 34, z - 12), .8, m['redl'], 7)
        # strings of bulbs across the river
        for z, y, sag in ((-34, 27, 3.2), (-52, 24, 3.4), (-74, 25, 3.4), (-100, 26, 3.6), (-150, 27, 3.6), (-200, 28, 3.6)):
            t = np.linspace(-1, 1, 41); P = np.stack([t * 26, y - sag * (1 - t ** 2) + .8 * t, 0 * t + z + 5 * t], 1); me.tube(P, .025, m['rail'], 5)
            for a in P[1:-1]: me.sphere(a - [0, .16, 0], .11, m['bulb'], 7)
            for a in P[2:-1:5]: self.li.point(a - [0, .3, 0], np.array([1., .62, .28]) * 9, .5)
