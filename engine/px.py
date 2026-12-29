"""Painting toolkit (engine 2).

Every object is shaded from a real surface direction (normals + one light) and then snapped to a short colour ramp,
so it has the depth of a painting and the hard edges of pixel art. Objects are painted on their own art-pixel grid;
stage.py moves them in steps of 1/3 art pixel, which is what keeps motion smooth instead of jittery."""
import math
import numpy as np
from PIL import Image

L = np.array([-0.46, -0.66, 0.60])
L = L / np.linalg.norm(L)


def ramp(base, n=8, sh=(36, 12, 50), hi=(255, 236, 200), dark=0.80, light=0.72, mid=0.58):
    """n shades: shadows lean purple, highlights lean warm (never plain darker/lighter)."""
    base, sh, hi = (np.array(c, float) for c in (base, sh, hi))
    out = []
    for i in range(n):
        t = i / (n - 1)
        if t < mid:
            k = (1 - t / mid) * dark
            out.append(base * (1 - k) + sh * k)
        else:
            k = ((t - mid) / (1 - mid)) ** 1.25 * light
            out.append(base * (1 - k) + hi * k)
    return np.clip(np.array(out), 0, 255).astype(np.uint8)


def tone(v, pal):
    return pal[np.clip((v * len(pal)).astype(int), 0, len(pal) - 1)]


def mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def vnoise(w, h, cell, seed, octaves=3, sy=1.0):
    """smooth noise 0..1; cell = feature size in art pixels, sy stretches it vertically."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        c = max(1.5, cell / 2 ** o)
        gw, gh = int(w / c) + 4, int(h / (c * sy)) + 4
        g = Image.fromarray(r.random((gh, gw)).astype(np.float32), 'F')
        out += amp * np.asarray(g.resize((w, h), Image.BICUBIC, box=(1, 1, 1 + w / c, 1 + h / (c * sy))))
        tot += amp
        amp *= 0.5
    out /= tot
    return np.clip((out - 0.5) * 1.7 + 0.5, 0, 1)


def soften(h, r):
    """a height map blurred over r pixels. h - soften(h, r) is below 0 in creases and above 0 on ridges: cheap contact shadow"""
    r = max(1, int(round(r)))
    for ax in (0, 1):
        c = np.cumsum(np.pad(h, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], 'edge'), axis=ax)
        n = c.shape[ax]
        h = (np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)
    return h


class Art:
    """a little canvas in art pixels covering world x0..x1, y0..y1"""

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0 = int(math.floor(x0)), int(math.floor(y0))
        self.w, self.h = int(math.ceil(x1)) - self.x0, int(math.ceil(y1)) - self.y0
        self.rgb = np.zeros((self.h, self.w, 3), np.uint8)
        self.a = np.zeros((self.h, self.w), np.uint8)

    def _win(self, x0, y0, x1, y1):
        i0, i1 = max(0, int(x0 - self.x0) - 1), min(self.w, int(math.ceil(x1 - self.x0)) + 2)
        j0, j1 = max(0, int(y0 - self.y0) - 1), min(self.h, int(math.ceil(y1 - self.y0)) + 2)
        if i0 >= i1 or j0 >= j1:
            return None
        Y, X = np.mgrid[j0:j1, i0:i1].astype(float)
        return (slice(j0, j1), slice(i0, i1)), X + self.x0 + 0.5, Y + self.y0 + 0.5

    def blend(self, win, m, col, alpha=255):
        a = np.where(m, alpha, 0) if np.isscalar(alpha) else np.where(m, alpha, 0)
        k = (a / 255.0)[..., None]
        old_a = self.a[win] / 255.0
        out_a = k[..., 0] + old_a * (1 - k[..., 0])
        src = np.broadcast_to(np.asarray(col, float), m.shape + (3,))
        den = np.maximum(out_a, 1e-6)[..., None]
        self.rgb[win] = np.where(m[..., None], (src * k + self.rgb[win] * (old_a * (1 - k[..., 0]))[..., None]) / den, self.rgb[win]).astype(np.uint8)
        self.a[win] = np.where(m, out_a * 255, self.a[win]).astype(np.uint8)

    def tube(self, pts, rad, pal, tex=None, amb=0.30, dif=0.72, alpha=255, edge=None, light=None):
        """a rounded tube through pts. rad = radius at each point. pal = ramp, or list of ramps picked by tex(s, q, side).
        tex may return (which_ramp, brightness_offset). s = distance along, q = 0 centre..1 edge, side = -1..1 across."""
        P = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(rad, float), (len(P),))
        m = r.max() + 1
        w = self._win(P[:, 0].min() - m, P[:, 1].min() - m, P[:, 0].max() + m, P[:, 1].max() + m)
        if w is None:
            return
        win, X, Y = w
        best = np.full(X.shape, 9.0)
        nx, ny, S, side = (np.zeros(X.shape) for _ in range(4))
        acc = 0.0
        for i in range(max(1, len(P) - 1)):
            p, e = P[i], P[min(i + 1, len(P) - 1)]
            dx, dy = e - p
            ln = math.hypot(dx, dy)
            t = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / max(ln * ln, 1e-9), 0, 1)
            cx, cy = X - (p[0] + dx * t), Y - (p[1] + dy * t)
            rr = np.maximum(r[i] + (r[min(i + 1, len(P) - 1)] - r[i]) * t, 0.35)
            q = np.sqrt(cx * cx + cy * cy) / rr
            u = q < best
            best = np.where(u, q, best)
            nx, ny = np.where(u, cx / rr, nx), np.where(u, cy / rr, ny)
            S = np.where(u, acc + t * ln, S)
            if ln > 0:
                side = np.where(u, (cx * -dy + cy * dx) / ln / rr, side)
            acc += ln
        M = best <= 1.0
        nz = np.sqrt(np.clip(1 - best * best, 0, 1))
        l_ = L if light is None else light
        v = amb + dif * np.clip(nx * l_[0] + ny * l_[1] + nz * l_[2], -0.3, 1)
        which = 0
        if tex:
            which, dv = tex(S, best, side)
            v = v + dv
        if isinstance(pal, (list, tuple)):
            col = np.zeros(X.shape + (3,), np.uint8)
            for i, pp in enumerate(pal):
                col = np.where((which == i)[..., None] if not np.isscalar(which) else (which == i), tone(v, pp), col)
        else:
            col = tone(v, pal)
        if edge is not None:
            col = np.where((best > 1 - 1.0 / np.maximum(r.max(), 1.2))[..., None], np.array(edge, np.uint8), col)
        self.blend(win, M, col, alpha)

    def ball(self, cx, cy, rx, ry, pal, rot=0.0, tex=None, amb=0.30, dif=0.72, alpha=255, spec=0.0, light=None):
        m = max(rx, ry) + 1
        w = self._win(cx - m, cy - m, cx + m, cy + m)
        if w is None:
            return
        win, X, Y = w
        c, s = math.cos(rot), math.sin(rot)
        u, v_ = ((X - cx) * c + (Y - cy) * s) / rx, (-(X - cx) * s + (Y - cy) * c) / ry
        q = np.sqrt(u * u + v_ * v_)
        M = q <= 1
        nx, ny, nz = u * c - v_ * s, u * s + v_ * c, np.sqrt(np.clip(1 - q * q, 0, 1))
        l_ = L if light is None else light
        lam = nx * l_[0] + ny * l_[1] + nz * l_[2]
        v = amb + dif * np.clip(lam, -0.3, 1)
        if spec:
            v = v + np.where(lam > 1 - spec, 0.35, 0)
        which = 0
        if tex:
            which, dv = tex(u, v_, q)
            v = v + dv
        if isinstance(pal, (list, tuple)):
            col = np.zeros(X.shape + (3,), np.uint8)
            for i, pp in enumerate(pal):
                col = np.where((which == i)[..., None], tone(v, pp), col)
        else:
            col = tone(v, pal)
        self.blend(win, M, col, alpha)

    def relief(self, h, M, pal, dv=0.0, which=0, amb=0.30, dif=0.72, spec=0.0, gloss=24, light=None):
        """any solid from a height map: h = height in art pixels over the whole canvas, M = where it is solid.
        This is how to draw organic things (food, rock, skin, foam): build h, and the light takes care of the rest"""
        gy, gx = np.gradient(h)
        n = 1 / np.sqrt(gx * gx + gy * gy + 1)
        l_ = L if light is None else light
        lam = (-gx * l_[0] - gy * l_[1] + l_[2]) * n
        v = amb + dif * np.clip(lam, -0.3, 1) + dv
        if spec:
            hv = l_ + np.array([0, 0, 1.0])
            hv = hv / np.linalg.norm(hv)
            v = v + spec * np.clip((-gx * hv[0] - gy * hv[1] + hv[2]) * n, 0, 1) ** gloss
        if isinstance(pal, (list, tuple)):
            col = np.zeros(h.shape + (3,), np.uint8)
            for i, pp in enumerate(pal):
                col = np.where((np.broadcast_to(which, h.shape) == i)[..., None], tone(v, pp), col)
        else:
            col = tone(v, pal)
        self.blend((slice(0, self.h), slice(0, self.w)), M, col)

    def grid(self):
        """world coordinates of every pixel of this canvas"""
        y, x = np.mgrid[0:self.h, 0:self.w].astype(float)
        return x + self.x0 + 0.5, y + self.y0 + 0.5

    def poly(self, pts, col, alpha=255):
        P = np.asarray(pts, float)
        w = self._win(P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
        if w is None:
            return
        win, X, Y = w
        M = np.zeros(X.shape, bool)
        for i in range(len(P)):
            (x0, y0), (x1, y1) = P[i], P[(i + 1) % len(P)]
            if y0 == y1:
                continue
            M ^= ((Y >= min(y0, y1)) & (Y < max(y0, y1))) & (X < x0 + (Y - y0) * (x1 - x0) / (y1 - y0))
        self.blend(win, M, col, alpha)

    def line(self, pts, col, w=0.55, alpha=255):
        self.tube(pts, w, np.array([col] * 2, np.uint8), alpha=alpha)

    def outline(self, col=(26, 12, 30), alpha=255):
        a = self.a > 120
        d = np.zeros_like(a)
        d[1:] |= a[:-1]
        d[:-1] |= a[1:]
        d[:, 1:] |= a[:, :-1]
        d[:, :-1] |= a[:, 1:]
        d &= ~a
        self.rgb[d] = col
        self.a[d] = alpha

    def image(self):
        return Image.fromarray(np.dstack([self.rgb, self.a]), 'RGBA')


def curve(pts, n=24):
    """smooth curve through the points (Catmull-Rom)"""
    P = [np.array(p, float) for p in pts]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    per = max(2, n // (len(P) - 3))
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(per):
            t = k / per
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def voronoi(w, h, seeds, sx=1.0, sy=1.0):
    """nearest and second nearest seed for every pixel: returns index, d1, d2, dx, dy"""
    S = np.asarray(seeds, np.float32)
    order = np.argsort(S[:, 1])
    S = S[order]
    idx = np.zeros((h, w), np.int32)
    d1 = np.zeros((h, w), np.float32)
    d2 = np.zeros((h, w), np.float32)
    X = np.arange(w, dtype=np.float32) + 0.5
    reach = 6 * math.sqrt(w * h / max(1, len(S))) * max(sx, sy) / min(sx, sy)
    for y in range(h):
        a, b = np.searchsorted(S[:, 1], [y - reach, y + reach])
        a, b = (a, b) if b - a > 2 else (0, len(S))
        T = S[a:b]
        D = ((X[:, None] - T[None, :, 0]) / sx) ** 2 + ((y + 0.5 - T[None, :, 1]) / sy) ** 2
        o = np.argpartition(D, 1, axis=1)[:, :2]
        da, db = np.take_along_axis(D, o, 1).T
        sw = da > db
        idx[y] = np.where(sw, o[:, 1], o[:, 0]) + a
        d1[y], d2[y] = np.sqrt(np.minimum(da, db)), np.sqrt(np.maximum(da, db))
    dx = X[None, :] - S[idx, 0]
    dy = np.arange(h, dtype=np.float32)[:, None] + 0.5 - S[idx, 1]
    return order[idx], d1, d2, dx, dy


def up(img, k=3):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)
