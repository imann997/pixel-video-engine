"""City pieces for the film: one 240 m stretch of river city that repeats, a slalom tower, a skyline. Light from lamps and neon is baked into the corners."""
import os
import numpy as np
from city import City, PAL, QY, BANK
from geo import *

HERE = os.path.dirname(os.path.abspath(__file__)); T, WIDE = 240., 26.
VT = np.dtype([('p', '<f4', 3), ('n', 'i1', 4), ('uv', '<f4', 2), ('id', '<u4', 2), ('b1', 'u1', 4), ('b2', 'u1', 4)])
Y = np.array([0., 1, 0])


class Chunk(City):
    def backs(self, side, z1, w, dep, h, x0):
        """the faces the first still never showed: we fly past and look back"""
        X = side * x0; self.facade((max(X, X + side * dep), QY + .1, z1 - w - .06), (0, 0, -1), dep, h - .1, 'far', False)

    def tile(self):
        rng, me, m, li = self.rng, self.me, self.m, self.li
        for s in (1, -1):
            z, k = 0., 0 if s > 0 else 1; ws = rng.uniform(15, 26, 14); ws = ws[:np.searchsorted(np.cumsum(ws), T) + 1]; ws *= T / ws.sum()
            for w0 in ws:
                w = w0 - .4; st = ['brick', 'office', 'conc'][k % 3]; h = dict(brick=rng.uniform(20, 32), office=rng.uniform(34, 62), conc=rng.uniform(26, 44))[st]; x0 = 25.5 + rng.uniform(0, 2.2); dep = rng.uniform(16, 22)
                X, top = self.building(s, z, w, dep, h, st, x0, True); self.backs(s, z, w, dep, h, x0); nv = rng.integers(2, 5)
                for q in range(nv): hh = rng.uniform(7, 14); self.sign_v(X, QY + 5.4 + rng.uniform(0, max(1, min(26, h - hh - 8))), z - w * (q + .5) / nv, hh * .22, hh, rng.integers(32), s)
                if st == 'office':
                    col = ['cyan', 'pink', 'violet', 'blue', 'orange'][rng.integers(5)]
                    for e in (z + .1, z - w - .1): self.led((X - s * .3, QY + 5, e), (X - s * .3, top, e), col, .10)
                    self.led((X - s * .3, top + .1, z), (X - s * .3, top + .1, z - w), col, .10)
                elif rng.random() < .55: y = QY + rng.uniform(6, max(7, h - 14)); n = np.array([-s, 0, 0.]); t = np.cross(Y, n); self.panel((X, y, z - w * .8 if t[2] > 0 else z - w * .2), n, w * .6, w * .3, self.S[rng.integers(4)], 'screen', 7.)
                if rng.random() < .62:
                    H = rng.uniform(62, 140); bx, bw, bz = 50 + rng.uniform(0, 14), min(w + 2, 28), z - 1; a = s * bx; lo = min(a, a + s * 24); nf = np.array([-s, 0, 0.]); t = np.cross(Y, nf)
                    self.facade((lo, QY, bz), (0, 0, 1), 24, H, 'far', False); self.facade((lo + 24, QY, bz - bw), (0, 0, -1), 24, H, 'far', False); self.facade((a, QY, bz if t[2] < 0 else bz - bw), nf, bw, H, 'far', False); me.boxes((lo + .1, QY, bz - bw + .1), (lo + 23.9, QY + H, bz - .1), m['conc2'])
                    me.tube([(a + s * 12, QY + H, bz - 10), (a + s * 12, QY + H + 8, bz - 10), (a + s * 12, QY + H + 18, bz - 10)], [.3, .2, .06], m['trim'], 5); me.sphere((a + s * 12, QY + H + 18, bz - 10), .4, m['redl'], 6)
                    if rng.random() < .6: self.led((a - s * .3, QY + 40, bz + .2), (a - s * .3, QY + H, bz + .2), ['cyan', 'pink', 'violet', 'amber'][rng.integers(4)], .16)
                z -= w0; k += 1
            a, b = sorted((s * BANK, s * 62)); nn = np.array([-s, 0, 0.]); t = np.cross(Y, nn); o = np.array([s * BANK, -1, 0. if t[2] < 0 else -T]); me.quads([[o, o + t * T, o + t * T + Y * (QY + 1), o + Y * (QY + 1)]], m['stone']); me.quads([[(a, QY, 0), (b, QY, 0), (b, QY, -T), (a, QY, -T)]], m['pave'])
            me.boxes((s * BANK - .22, QY - .25, -T), (s * BANK + .28, QY + .12, 0), m['sill']); zz = np.arange(-T + .8, 0, 2.); e = 0 * zz; x = s * (BANK + .05); me.boxes(np.stack([e + x - .035, e + QY, zz - .035], 1), np.stack([e + x + .035, e + QY + 1.15, zz + .035], 1), m['rail'])
            for y, r in ((1.12, .05), (.6, .025)): me.boxes((x - r, QY + y - r, -T), (x + r, QY + y + r, 0), m['rail'])
            for z in np.arange(-T + 7.5, 0, 15.):
                xl = s * (BANK + .9); me.tube([(xl, QY, z), (xl, QY + 5.0, z), (xl - s * .15, QY + 5.4, z), (xl - s * 1.1, QY + 5.6, z)], [.09, .05, .045, .04], m['rail'], 5); p = (xl - s * 1.2, QY + 5.45, z); me.sphere(p, .24, m['lamp'], 7, (1.5, .6, 1.)); li.point((p[0], p[1] - .3, p[2]), np.array([1., .60, .27]) * 62, .2)
            for z in np.arange(-T + 15, 0, 30.):
                x = s * (BANK + 3.2); hh = rng.uniform(3.4, 4.6); me.tube([(x, QY, z), (x + .1, QY + hh * .5, z), (x, QY + hh, z)], [.13, .10, .06], m['bark'], 5); n = 500; c = nrm(rng.normal(0, 1, (n, 3))); bl = rng.normal(0, .75, (9, 3)); c = c * rng.uniform(.5, 1, (n, 1)) ** .5 * .95 + bl[rng.integers(0, 9, n)] * [1, .7, 1] + [x, QY + hh + .6, z]
                u, v = nrm(rng.normal(0, 1, (n, 3))) * .2, nrm(rng.normal(0, 1, (n, 3))) * .13; me.quads(np.stack([c - u - v, c + u - v, c + u + v, c - u + v], 1), m['leaf'])

    def strings(self):
        """bulbs hung right across the river (added after the banks are moved apart)"""
        self.post, self.pl = Mesh(), Lights()
        for i, z in enumerate(np.arange(-T + 20, 0, 40.)):
            t = np.linspace(-1, 1, 49); x = 51.5 * t; P = np.stack([x, 39 - 8 * (1 - t ** 2) + (-1) ** i * 1.5 * t, z + (-1) ** i * 9 * t], 1); self.post.tube(P, .035, self.m['rail'], 4)
            for a in P[1:-1]: self.post.sphere(a - [0, .2, 0], .22, self.m['bulb'], 6); self.pl.point(a - [0, .3, 0], np.array([1., .62, .28]) * 3, .21)

    def tower(self):
        m, me = self.m, self.me; r, H = 6., 74.
        for n in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)): n = np.array(n, float); t = np.cross(Y, n); self.facade(n * r - t * r, n, 2 * r, H, 'office', True)
        me.boxes((-r + .35, 0, -r + .35), (r - .35, H, r - .35), m['conc2'])
        for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)): self.led((a * (r + .3), 6, b * (r + .3)), (a * (r + .3), H, b * (r + .3)), 'orange' if a > 0 else 'cyan', .11)
        for q in range(4): a, b = [((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1))][q]; self.led((a[0] * 6.3, H, a[1] * 6.3), (b[0] * 6.3, H, b[1] * 6.3), 'white', .12)

    def far(self):
        rng, m, me = self.rng, self.m, self.me
        for i in range(30):
            x = rng.uniform(-330, 330); H = rng.uniform(90, 230) * (1.2 - abs(x) / 520); w = rng.uniform(22, 38); z = rng.uniform(-60, 60)
            for n, o in (((0, 0, 1), (x, 0, z)), ((0, 0, -1), (x + w, 0, z - 26))): self.facade(o, n, w, H, 'far', False)
            me.boxes((x + .1, 0, z - 25.9), (x + w - .1, H, z - .1), m['conc2']); me.sphere((x + w / 2, H + 3, z - 12), .9, m['redl'], 6)
            if i % 3 == 0:
                c = ['cyan', 'pink', 'violet', 'amber'][i // 3 % 4]
                for e in (x, x + w):
                    for zz in (z + .3, z - 26.3): self.led((e, 20, zz), (e, H, zz), c, .3)


def split(p, n, uv, mt, sd, big, lim=7.):
    """cut long triangles so baked light can vary along them"""
    done = []
    for _ in range(12):
        e = np.stack([np.linalg.norm(p[:, (i + 1) % 3] - p[:, i], axis=1) for i in range(3)], 1); L = e.max(1); c = big[mt] & (L > lim)
        done.append([a[~c] for a in (p, n, uv, mt, sd)])
        if not c.any(): break
        p, n, uv, mt, sd, e = [a[c] for a in (p, n, uv, mt, sd, e)]; k = e.argmax(1); r = np.arange(len(p)); I = np.stack([k, (k + 1) % 3, (k + 2) % 3], 1); p, n, uv = [np.take_along_axis(a, I[..., None], 1) for a in (p, n, uv)]; o = []
        for a in (p, n, uv): h = (a[:, 0] + a[:, 1]) / 2; o.append(np.concatenate([np.stack([a[:, 0], h, a[:, 2]], 1), np.stack([h, a[:, 1], a[:, 2]], 1)]))
        p, n, uv = o; mt, sd = np.tile(mt, 2), np.tile(sd, 2)
    return [np.concatenate(a) for a in zip(*done)]


def bake(P, N, L):
    out = np.zeros((len(P), 3), np.float32); b = np.floor(P[:, 2] / 12).astype(int)
    for k in np.unique(b):
        q = np.flatnonzero(b == k); l = L[np.abs(L[:, 2] - (k + .5) * 12) < 45]
        for i in range(0, len(q), 20000):
            j = q[i:i + 20000]; d = l[None, :, :3] - P[j][:, None]; d2 = (d ** 2).sum(-1); r = 1 / np.sqrt(d2 + 1e-4); cs = np.maximum((d * N[j][:, None]).sum(-1) * r, 0); pt = l[:, 3] == 1
            ar = np.linalg.norm(np.cross(l[:, 4:7], l[:, 8:11]), axis=1) * 4; w = np.where(pt, 1 / (d2 + 1.2), ar / (d2 + ar * .3 + 1) * .45); out[j] += (cs * w) @ l[:, 12:15]
    return out / np.pi


def finish(C, wrap, shift):
    me = C.me; p, n, uv = [np.concatenate(a) for a in (me.p, me.n, me.t)]; mt, sd = np.concatenate(me.m).astype(int), np.concatenate(me.s); rows = np.array(C.m.rows); lit = ~np.isin(rows[:, 3], (WINDOW, SIGN, EMIT))
    p, n, uv, mt, sd = split(p, n, uv, mt, sd, lit); L = np.array(C.li.r, np.float32); sh = lambda a: a + np.sign(a[..., :1]) * [shift, 0, 0]; p = sh(p); L[:, :3] = sh(L[:, :3])
    if hasattr(C, 'post'):
        q = C.post; p, n, uv = [np.concatenate([a] + [np.asarray(x, a.dtype) for x in b]) for a, b in ((p, q.p), (n, q.n), (uv, q.t))]; mt, sd = np.concatenate([mt] + q.m).astype(int), np.concatenate([sd] + q.s); L = np.concatenate([L, np.array(C.pl.r, np.float32)])
    if wrap: L2 = [L]; [L2.append(L + np.eye(16, dtype=np.float32)[2] * z) for z in (T, -T)]; LL = np.concatenate(L2)
    else: LL = L
    warm = (LL[:, 3] == 1) & (LL[:, 4] != np.float32(.3)); P, N = p.reshape(-1, 3).astype(np.float32), n.reshape(-1, 3).astype(np.float32); k = np.repeat(lit[mt], 3); b = [np.zeros((len(P), 3)), np.zeros((len(P), 3))]
    for i, s in enumerate((warm, ~warm)):
        if s.any(): b[i][k] = bake(P[k], N[k], LL[s])
    v = np.zeros(len(P), VT); v['p'], v['uv'] = P, uv.reshape(-1, 2); v['n'][:, :3] = np.round(nrm(N) * 127); v['id'][:, 0], v['id'][:, 1] = np.repeat(mt, 3), np.repeat(sd, 3); q = lambda x: np.round(np.sqrt(np.clip(x / 4, 0, 1)) * 255)
    v['b1'][:, :3], v['b2'][:, :3] = q(b[0]), q(b[1]); G = []
    for r in L:       # halos
        c = r[12:15] / max(r[12:15].max(), 1e-6)
        if r[3] != 1: G.append([*r[:3], 1.4 * (np.abs(r[4:7]).max() + np.abs(r[8:11]).max()), *(c * .30), 0])
        elif r[4] == np.float32(.2): G.append([*r[:3], 3.2, *(c * .9), 1])
        elif r[4] == np.float32(.21): G.append([*r[:3], 1.7, *(c * .8), 1])
        elif r[4] == np.float32(.3): G.append([*r[:3], 4.5, *(c * .14), 0])
    return v, np.array(G, np.float32)


def load():
    key = os.path.join(HERE, 'cache_chunk.npz')
    if not os.path.exists(key) or os.path.getmtime(key) < os.path.getmtime(__file__):
        out = {}
        for nm in ('tile', 'tower', 'far'):
            m = Mats(); C = Chunk(m, 6); getattr(C, nm)(); nm == 'tile' and C.strings(); v, G = finish(C, nm == 'tile', WIDE if nm == 'tile' else 0.); out[nm] = v.view(np.uint8)
            if nm == 'tile': out['glows'], out['mats'], a = G, np.array(m.rows, np.float32), C.atlas; a = a.reshape(2048, 2, 2048, 2, 4).mean((1, 3)); out['atlas'] = a.astype(np.uint8)
            print('  built', nm, len(v) // 3, 'triangles,', len(G), 'halos', flush=True)
        np.savez(key, **out)
    return dict(np.load(key))


if __name__ == '__main__':
    import time; t = time.time(); load(); print(round(time.time() - t, 1), 's')
