"""Light for a whole day: colours of sky, clouds, sun and shadow at every moment, and the shading that all things share.

Nothing in this film is painted lit. Every object keeps its own colours and the direction each pixel faces; the light of the moment does the rest."""
import math, os
import numpy as np
from PIL import Image

W, H = 640, 360                                                              # the picture in art pixels, 3 screen pixels each
HZ = 212                                                                     # the horizon
LOOP = 14.0                                                                  # seconds: one day

# moment: horizon, low, middle, top of the sky | cloud: deep shade, shade, body, light, edge | colour of the light, of the shadow side | how strong sun, stars, haze
DAY = {
    0.00: (((255, 214, 120), (255, 160, 92), (226, 104, 128), (92, 74, 158)), ((104, 62, 128), (166, 84, 134), (236, 130, 118), (255, 196, 128), (255, 246, 196)), (255, 206, 132), (118, 84, 150), (1.00, 0.00, 0.60)),
    0.10: (((255, 150, 72), (250, 88, 84), (156, 50, 122), (46, 30, 98)), ((62, 28, 88), (118, 40, 104), (206, 66, 98), (255, 132, 82), (255, 226, 140)), (255, 146, 82), (84, 50, 122), (1.00, 0.10, 0.70)),
    0.20: (((226, 84, 112), (124, 48, 126), (50, 30, 98), (16, 14, 54)), ((30, 20, 66), (54, 30, 88), (100, 46, 112), (176, 74, 122), (248, 134, 132)), (226, 104, 128), (56, 44, 110), (0.45, 0.45, 0.45)),
    0.30: (((52, 88, 140), (28, 50, 108), (14, 22, 70), (7, 9, 38)), ((12, 14, 48), (20, 26, 70), (32, 46, 100), (58, 84, 142), (130, 176, 214)), (130, 176, 226), (34, 44, 100), (0.40, 1.00, 0.25)),
    0.58: (((48, 92, 144), (26, 52, 110), (14, 22, 70), (7, 9, 38)), ((12, 14, 48), (20, 26, 70), (32, 46, 100), (58, 84, 142), (130, 176, 214)), (130, 176, 226), (34, 44, 100), (0.40, 1.00, 0.25)),
    0.655: (((236, 146, 150), (152, 92, 160), (70, 58, 138), (28, 30, 92)), ((48, 40, 104), (84, 60, 134), (146, 86, 154), (224, 130, 156), (255, 200, 180)), (244, 160, 160), (84, 74, 146), (0.55, 0.40, 0.55)),
    0.73: (((255, 224, 170), (255, 172, 156), (178, 136, 196), (82, 100, 184)), ((104, 88, 156), (156, 112, 172), (226, 148, 170), (255, 206, 176), (255, 246, 214)), (255, 212, 164), (124, 110, 178), (1.00, 0.00, 0.60)),
    0.86: (((214, 244, 246), (140, 214, 244), (66, 154, 230), (28, 92, 194)), ((92, 122, 184), (134, 164, 212), (190, 212, 238), (240, 248, 252), (255, 255, 244)), (255, 248, 222), (112, 136, 190), (1.00, 0.00, 0.40)),
    0.93: (((240, 236, 196), (176, 208, 220), (94, 146, 214), (44, 88, 184)), ((96, 104, 172), (140, 140, 198), (214, 190, 206), (255, 238, 206), (255, 252, 226)), (255, 238, 190), (118, 118, 180), (1.00, 0.00, 0.45)),
}
_K = sorted(DAY)
_flat = {k: np.concatenate([np.array(v[0], float).ravel(), np.array(v[1], float).ravel(), v[2], v[3], v[4]]) for k, v in DAY.items()}


def smooth(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


SUN = [(0.60, 214, HZ + 40), (0.645, 224, HZ + 14), (0.71, 240, HZ - 24), (0.79, 272, HZ - 92), (0.86, 330, HZ - 168), (0.93, 392, HZ - 122), (1.00, 440, HZ - 46), (1.06, 456, HZ - 15), (1.12, 464, HZ + 18), (1.30, 476, HZ + 70)]
MOON = [(0.0, 600, HZ + 160), (0.20, 566, HZ + 48), (0.258, 554, HZ + 17), (0.312, 541, HZ - 17), (0.36, 524, HZ - 84), (0.44, 494, HZ - 154), (0.54, 452, HZ - 84), (0.63, 420, HZ + 24), (1.0, 330, HZ + 200)]


def along(P, p):
    """a smooth way through (moment, x, y)"""
    P = np.array(P, float)
    i = int(np.clip(np.searchsorted(P[:, 0], p) - 1, 0, len(P) - 2))
    m = np.gradient(P[:, 1:], P[:, 0], axis=0)
    h = P[i + 1, 0] - P[i, 0]
    u = float(np.clip((p - P[i, 0]) / h, 0, 1))
    a, b = P[i, 1:], P[i + 1, 1:]
    return tuple((2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (3 * u ** 2 - 2 * u ** 3) * b + (u ** 3 - u ** 2) * h * m[i + 1])


def moment(p):
    """everything about the light at p = 0..1 of the day"""
    p %= 1.0
    i = max(j for j, k in enumerate(_K) if k <= p)
    a, b = _K[i], _K[i + 1] if i + 1 < len(_K) else 1.0
    u = smooth((p - a) / (b - a))
    v = _flat[a] * (1 - u) + _flat[b % 1.0] * u
    m = {'sky': v[:12].reshape(4, 3), 'cloud': v[12:27].reshape(5, 3), 'sun': v[27:30], 'shade': v[30:33], 'power': v[33], 'stars': v[34], 'haze': v[35], 'p': p}
    m['sunpos'], m['moonpos'] = along(SUN, p if p > 0.5 else p + 1), along(MOON, p)
    k = float(smooth((p - 0.17) / 0.08) * (1 - smooth((p - 0.56) / 0.09)))   # who gives the light: the change happens while both are below the horizon
    m['moon'] = k
    m['pos'] = tuple(a * (1 - k) + b * k for a, b in zip(m['sunpos'], m['moonpos']))
    m['toward'] = 0.10 * (1 - k) + 0.55 * k + 2.0 * (1 - k) * float(np.clip((HZ - 60 - m['sunpos'][1]) / 130, 0, 1))      # high sun shines from the front, low sun from behind
    m['day'] = float(1 - m['stars'])
    return m


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47) * float(os.environ.get('DITHER', 1))      # 0 = clean steps, for small files


def bayer(h, w, x=0, y=0):
    return np.tile(BAYER, (h // 4 + 2, w // 4 + 2))[y % 4:y % 4 + h, x % 4:x % 4 + w]


def ramp_at(v, cols, steps, d=0.0):
    """v = 0..1 through a row of colours, in a fixed number of steps: that is what makes it pixel art and not a gradient"""
    v = np.clip((np.floor(np.clip(v, 0, 0.9999) * steps + d) + 0.5) / steps, 0, 1) * (len(cols) - 1)
    i = np.minimum(v.astype(int), len(cols) - 2)
    u = (v - i)[..., None]
    return cols[i] * (1 - u) + cols[i + 1] * u


def pnoise(w, h, cell, seed, octaves=4, sy=1.0):
    """smooth noise 0..1 that repeats without a seam in both directions"""
    r, out, amp, tot = np.random.default_rng(seed), np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        gw, gh = max(2, int(round(w / (cell / 2 ** o)))), max(2, int(round(h / (cell * sy / 2 ** o))))
        g = np.pad(r.random((gh, gw)), 3, 'wrap').astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC, box=(3, 3, 3 + gw, 3 + gh)))
        tot += amp
        amp *= 0.5
    out /= tot
    return np.clip((out - 0.5) * 1.75 + 0.5, 0, 1)


class Solid:
    """a canvas that remembers for every pixel: colour, the way it faces, how much it shines by itself"""

    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.w, self.h = x0, y0, x1 - x0, y1 - y0
        self.rgb, self.n = np.zeros((self.h, self.w, 3), np.float32), np.zeros((self.h, self.w, 3), np.float32)
        self.n[..., 2] = 1
        self.a, self.glow = np.zeros((self.h, self.w), bool), np.zeros((self.h, self.w), np.float32)
        self.Y, self.X = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5

    def put(self, M, col, nx=0.0, ny=0.0, glow=0.0):
        nx, ny = np.broadcast_to(nx, M.shape), np.broadcast_to(ny, M.shape)
        nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0.02, 1))
        self.rgb[M] = np.broadcast_to(np.asarray(col, np.float32), M.shape + (3,))[M]
        self.n[M] = np.stack([nx, ny, nz], -1)[M]
        self.a |= M
        self.glow[M] = np.broadcast_to(glow, M.shape)[M]

    def box(self, x0, y0, x1, y1, col, ny=0.0, nx=0.0, glow=0.0):
        self.put((self.X > x0) & (self.X < x1) & (self.Y > y0) & (self.Y < y1), col, nx, ny, glow)

    def lying(self, x0, x1, yc, r, col, dark=1.0):
        """a cylinder on its side"""
        q = (self.Y - yc) / r
        self.put((self.X > x0) & (self.X < x1) & (np.abs(q) < 1), col, 0, q * 0.97)

    def standing(self, xc, y0, y1, r0, r1, col):
        """an upright cylinder or cone"""
        r = r0 + (r1 - r0) * np.clip((self.Y - y0) / (y1 - y0), 0, 1)
        q = (self.X - xc) / r
        self.put((self.Y > y0) & (self.Y < y1) & (np.abs(q) < 1), col, q * 0.97, 0)

    def ball(self, x, y, rx, ry, col, glow=0.0):
        a, b = (self.X - x) / rx, (self.Y - y) / ry
        self.put(a * a + b * b < 1, col, a * 0.97, b * 0.97, glow)

    def edge(self, col):
        a = self.a
        d = np.zeros_like(a)
        d[1:] |= a[:-1]; d[:-1] |= a[1:]; d[:, 1:] |= a[:, :-1]; d[:, :-1] |= a[:, 1:]
        d &= ~a
        self.rgb[d], self.n[d], self.glow[d] = col, (0, 0, 1), 0
        self.a |= d


def lit(rgb, n, m, x, y, steps=7, dither=0.0, rim=0.55, spec=0.0, lift=0.0):
    """colours of a thing in the light of this moment. x, y = where it stands in the picture"""
    lx, ly = m['pos'][0] - x, m['pos'][1] - y
    d = np.sqrt(lx * lx + ly * ly) + 1e-3
    tz = m['toward']
    q = np.sqrt(1 + tz * tz)
    lx, ly, lz = lx / d / q, ly / d / q, tz / q
    dot = n[..., 0] * lx + n[..., 1] * ly + n[..., 2] * lz
    v = 0.10 + 0.72 * np.clip(dot, 0, 1) + rim * np.clip(dot, 0, 1) * (1 - n[..., 2]) ** 1.4 + 0.10 * np.clip(-n[..., 1], 0, 1) + lift
    flat = 0.10 + 0.72 * max(0.0, lz) + lift                                 # steps in space, but never in time: the light of a flat wall glides
    v = np.clip(flat + np.floor((v - flat) * steps + 0.5 + dither) / steps, 0, 1)[..., None]
    k = 0.42 + 0.58 * m['power']
    shade, light = m['shade'] / 255 * 0.95, m['sun'] / 255 * 1.42 * k
    out = rgb * (shade * (1 - v) + light * v)
    if spec:
        out = out + spec * m['sun'] * k * (np.clip(dot, 0, 1)[..., None] ** 18 > 0.35)
    return out
