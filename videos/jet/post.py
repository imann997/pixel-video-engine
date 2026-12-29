"""Turns raw light values into a finished picture: noise clean-up, glow, lens, film curve."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable


def blur(a, s):
    """Gaussian blur of a float (h,w,c) array; big radii run on a smaller copy."""
    h, w = a.shape[:2]; k = max(1, int(s / 3))
    if k > 1:
        H, W = max(2, h // k), max(2, w // k); y, x = np.linspace(0, h, H + 1).astype(int), np.linspace(0, w, W + 1).astype(int)
        b = np.add.reduceat(np.add.reduceat(a, y[:-1], 0), x[:-1], 1) / (np.diff(y)[:, None, None] * np.diff(x)[None, :, None]); b = blur(b, s / k)
        yy, xx = np.clip((np.arange(h) + .5) / h * H - .5, 0, H - 1), np.clip((np.arange(w) + .5) / w * W - .5, 0, W - 1); i, j = np.minimum(yy.astype(int), H - 2), np.minimum(xx.astype(int), W - 2); fy, fx = (yy - i)[:, None, None], (xx - j)[None, :, None]
        r = b[i] * (1 - fy) + b[i + 1] * fy; return r[:, j] * (1 - fx) + r[:, j + 1] * fx
    r = int(s * 3) + 1; g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); g /= g.sum(); out = a
    for ax in (0, 1):
        p = np.pad(out, [(r, r) if q == ax else (0, 0) for q in range(3)], 'edge'); acc = 0
        for i, v in enumerate(g): acc = acc + v * (p[i:i + h] if ax == 0 else p[:, i:i + w])
        out = acc
    return out


def denoise(img, nd, alb, passes=4, strength=1.):
    """Edge-aware a-trous filter guided by normals, depth and surface colour."""
    c = np.log1p(np.maximum(img, 0) * 4); n, d = nd[..., :3], np.log(nd[..., 3:] + 1e-3); a = alb[..., :3]; K = [1 / 16, 1 / 4, 3 / 8, 1 / 4, 1 / 16]
    lm = c.mean(-1, keepdims=True); var = np.maximum(blur((lm - blur(lm, 1.2)) ** 2, 2.5), 1e-6)
    for i in range(passes):
        s = 1 << i; acc, ws = 0, 0
        for y in range(-2, 3):
            for x in range(-2, 3):
                sh = lambda q: np.roll(q, (y * s, x * s), (0, 1)); cc = sh(c)
                w = K[y + 2] * K[x + 2] * np.exp(-((n - sh(n)) ** 2).sum(-1, keepdims=True) * 24 - ((a - sh(a)) ** 2).sum(-1, keepdims=True) * 260 - np.abs(d - sh(d)) * 14 - ((c - cc) ** 2).mean(-1, keepdims=True) / (var * 3.2 * strength + 1e-5) * (1 + i))
                acc = acc + w * cc; ws = ws + w
        c = acc / ws
    return np.expm1(c) / 4


def curve(x):
    """Filmic shoulder with gentle desaturation of very bright colours (AgX-like behaviour)."""
    x = np.maximum(x, 0); m = np.array([[.842, .078, .080], [.042, .878, .080], [.042, .079, .879]]); x = x @ m.T
    l = np.clip((np.log2(np.maximum(x, 1e-10)) + 12.47393) / 16.5, 0, 1); l2 = l * l; l4 = l2 * l2
    y = 15.5 * l4 * l2 - 40.14 * l4 * l + 31.96 * l4 - 6.868 * l2 * l + .4298 * l2 + .1191 * l - .00232
    inv = np.linalg.inv(m); y = y @ inv.T; return np.clip(y, 0, 1)


def develop(img, exposure=1., bloom=.10, sat=1.18, contrast=1.12, vig=.0, grain=0., halo=(1, 1, 1), lift=0., gamma=1.5):
    x = np.maximum(np.asarray(img, float), 0) * exposure; h, w = x.shape[:2]; k = w / 1080
    if bloom:
        b = np.minimum(x, 60); g = .42 * blur(b, 5 * k + .6) + .30 * blur(b, 18 * k + .6) + .18 * blur(b, 60 * k + 1) + .10 * blur(b, 170 * k + 1); x = x * (1 - bloom) + g * bloom * np.array(halo)
    y = curve(x) ** gamma + lift; L = (y @ [.2126, .7152, .0722])[..., None]; y = L + (y - L) * sat; y = np.clip(y, 0, 1); y = y + (contrast - 1) * (y - .42) * 4 * y * (1 - y)
    if vig: yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; y *= 1 - vig * np.clip(xx ** 2 * .5 + yy ** 2 * .6, 0, 1)[..., None] ** 1.4
    if grain: y += np.random.default_rng(1).normal(0, grain, (h, w, 1)) * (1 - .6 * y)
    return Image.fromarray((np.clip(y, 0, 1) * 255 + .5).astype(np.uint8))


def rain(img, nd, cam, n=5200, seed=3, length=.42, wind=(.05, .0), segs=None, gain=.62, size=.0016):
    """Falling drops as short streaks in 3D, hidden behind the jet and buildings, coloured by the light behind them."""
    h, w = img.shape[:2]; rng = np.random.default_rng(seed); c = np.array(cam); eye, r, up, f = c[0:3], c[4:7], c[8:11], c[12:15]; th = c[7]; k = w / 1080; glow = blur(np.minimum(img, 14), 26 * k + 1); D = nd[..., 3]; D = np.where(D <= 0, 1500, D); out = img.copy()
    z = 2.2 + 42 * rng.random(n) ** 1.25; x = rng.uniform(-1.15, 1.15, n) * th * z; y = rng.uniform(-1.15, 1.15, n) * th * z * h / w; P = eye + r * x[:, None] + up * y[:, None] + f * z[:, None]; Q = P + np.array([wind[0], -1, wind[1]]) * (length * rng.uniform(.7, 1.3, n))[:, None]
    if segs is not None: P, Q = segs; n = len(P); order = None
    def proj(P): q = P - eye; d = q @ f; return (q @ r / d / th + 1) * w / 2, (1 - q @ up / d / th * w / h) * h / 2, d
    ax, ay, d = proj(P); bx, by, _ = proj(Q); foc = c[15]
    for i in np.argsort(-d):
        rad = np.clip(size / d[i] / th * w / 2, 0, 3) + abs(1 / d[i] - 1 / foc) * c[11] / th * w / 2 * .55; rr = max(rad, .55 * k); x0, x1, y0, y1 = int(min(ax[i], bx[i]) - rr * 2 - 1), int(max(ax[i], bx[i]) + rr * 2 + 2), int(min(ay[i], by[i]) - rr * 2 - 1), int(max(ay[i], by[i]) + rr * 2 + 2); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        if x1 <= x0 or y1 <= y0 or P[i, 1] < .02: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; dx, dy = bx[i] - ax[i], by[i] - ay[i]; L = dx * dx + dy * dy + 1e-6; t = np.clip(((xx - ax[i]) * dx + (yy - ay[i]) * dy) / L, 0, 1); dist = np.hypot(xx - ax[i] - t * dx, yy - ay[i] - t * dy)
        a = np.exp(-(dist / rr) ** 2) * np.sin(np.pi * np.clip(t, .03, .97)) ** .5 * (D[y0:y1, x0:x1] > d[i]); s = min(1., .55 * k / rad if rad > .55 * k else rad / (.55 * k) + .25); g = glow[y0:y1, x0:x1] * 1.0 + .012
        out[y0:y1, x0:x1] += (a * s * gain)[..., None] * g
    return out


def droplets(z, img, seed=8):
    """Water thrown up where the low wing tip skims the river: a dense fine sheet plus fewer large drops, on arcs."""
    rng = np.random.default_rng(seed); tip, bk = z['tip'] * [1, 0, 1], z['back']; sd = np.array([bk[2], 0, -bk[0]])
    for n, size, gain, lo, hi in ((15000, .0035, .30, .4, 1.), (2600, .0085, .55, .6, 1.25)):
        t = rng.random(n) ** 1.15 * 1.05; side = rng.normal(0, 1, n); up = rng.gamma(2.6, 1.75, n); v = 13 * rng.uniform(lo, hi, n); st = rng.uniform(-2.2, .9, n); cl = np.sin(st * 9 + side * 2) * .25
        f = lambda t: tip + bk * (st + v * t)[:, None] + sd * (side * (.16 + 1.25 * t) + cl)[:, None] + np.array([0, 1., 0]) * (up * t - 4.9 * t * t)[:, None]
        P, Q = f(t), f(t + .004 + .006 * rng.random(n)); ok = (P[:, 1] > .03) & (Q[:, 1] > .03); img = rain(img, z['nd'], z['cam'], segs=(P[ok], Q[ok]), gain=gain, size=size)
    return img


def finish(npz, exposure=1., clean=1., n_rain=5200):
    z = np.load(npz); img = denoise(z['img'], z['nd'], z['al'], 4, clean) if clean else z['img'].astype(float)
    img = droplets(z, img)
    if n_rain: img = rain(img, z['nd'], z['cam'], n_rain)
    return develop(img, exposure, bloom=.13, sat=1.22, contrast=1.3, vig=.22)


def overlay(im):
    """Version counter in our own style: progress bar on top, big number and label below."""
    from PIL import ImageDraw, ImageFilter
    im = im.convert('RGB'); w, h = im.size; k = w / 1080; F = lambda s: portable.font('heavy', int(s * k)); L = Image.new('RGBA', im.size); d = ImageDraw.Draw(L)
    for i in range(20): x = (130 + i * 41.4) * k; d.rounded_rectangle((x, 208 * k, x + 33 * k, 220 * k), 6 * k, fill=(255, 122, 26, 255))
    def t(x, y, s, f, c, a='mm'): d.text((x * k, y * k), s, c, f, anchor=a, stroke_width=int(7 * k), stroke_fill=(10, 8, 16, 255))
    f = F(190); t(540, 1590, '20', f, (255, 255, 255, 255)); t(400, 1570, 'VERSION', F(44), (255, 255, 255, 255), 'rm'); t(690, 1570, '/ 20', F(44), (255, 255, 255, 255), 'lm'); t(540, 1716, 'SLOW MOTION', F(66), (255, 138, 40, 255))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(14 * k)).point(lambda v: int(v * .6))); im.paste(sh, (0, 0), sh); im.paste(L, (0, 0), L); return im
