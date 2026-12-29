"""THE PASSENGER   an old sailor at the window of the night train sees something he had stopped believing in. Loops.
  python passenger.py still out.png SECONDS | sheet out.png "s,s,s" [cols] [width] | render out.mp4 [song.wav]"""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageFilter, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'engine')]
import face as F
from face import W, H, U, V, S, CX, EY, step, g2
K = 2
R = np.random.default_rng

LAMP, NIGHT, WHALE = np.array([1.20, 0.72, 0.40]), np.array([0.17, 0.28, 0.52]), np.array([0.34, 0.66, 0.86])


@lru_cache(None)
def carriage():
    """behind him, out of focus: the panelled wall of the carriage and two lamps"""
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W, 3), np.float32) + np.array([30, 17, 24])
    a += (np.exp(-((X - 170) / 190) ** 2 - ((Y - 120) / 200) ** 2)[..., None] * np.array([92, 44, 22.0]))
    a += (np.exp(-((X - 880) / 130) ** 2 - ((Y - 150) / 170) ** 2)[..., None] * np.array([60, 28, 18.0]))
    for x in range(-20, W, 118):
        a *= (1 - 0.34 * np.exp(-((X - x) / 7) ** 2))[..., None]
    a *= (1 - 0.40 * np.exp(-((Y - 300) / 9) ** 2))[..., None]
    a[Y > 306] *= 0.72
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))
    a = np.asarray(im, np.float32).copy()
    for x, y, r, c, k in ((168, 104, 40, (255, 196, 110), 0.95), (884, 132, 26, (255, 180, 100), 0.62), (60, 190, 15, (255, 170, 96), 0.35)):
        d = np.hypot(X - x, Y - y) / r
        q = np.clip((1.0 - d) * 9, 0, 1) * (0.80 + 0.20 * np.clip(d, 0, 1) ** 4) * k
        a = a * (1 - q[..., None]) + np.array(c, float) * q[..., None]
        a += (np.exp(-(d / 2.3) ** 2) * 0.30 * k)[..., None] * np.array(c, float)
    return np.floor(a / 7) * 7


def look(x, whale=0.0, wx=0.0, lamp=1.0, lampx=-1.0):
    """an expression in the light of the night: a warm lamp in the carriage, the blue of the sky, and what flies past out there (whale = how bright, wx = -1..1 where)"""
    lights = [((-0.80 * abs(lampx) * np.sign(lampx) if lampx else -0.8, -0.42, 0.42), LAMP * lamp), ((0.75, -0.30, 0.55), NIGHT * 1.5), ((0.10, -0.55, 0.80), NIGHT * 0.55)]
    if whale > 0:
        lights.insert(0, ((0.85 * wx, -0.62, 0.78), WHALE * whale))
    return lights


if __name__ == '__main__':
    out = sys.argv[2]
    if sys.argv[1] == 'faces':
        P = [({'lid': 0.52, 'brow': -0.15, 'looky': 0.25, 'lookx': -0.1}, dict()),
             ({'lid': 1.45, 'brow': 1.0, 'pupil': 0.52, 'lookx': 0.35, 'looky': -0.45, 'jaw': 0.5}, dict(whale=0.9, wx=0.6, lamp=0.7)),
             ({'lid': 1.05, 'brow': 0.6, 'smile': 0.55, 'squeeze': 0.3, 'pupil': 0.55, 'looky': -0.35, 'wet': 0.5}, dict(whale=1.15, wx=0.0, lamp=0.6)),
             ({'lid': 0.98, 'brow': 0.45, 'smile': 1.0, 'squeeze': 0.60, 'jaw': 0.8, 'pupil': 0.5, 'lookx': -0.4, 'looky': -0.2, 'wet': 0.8}, dict(whale=0.7, wx=-0.7, lamp=0.8))]
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as ex:
            I = list(ex.map(F.portrait, [p for p, _ in P], [look(p, **q) for p, q in P], [carriage()] * 4))
        s = Image.new('RGB', (2 * 1280, 2 * 720))
        for i, a in enumerate(I):
            s.paste(Image.fromarray(a.astype(np.uint8)).resize((1920, 1080), 0).resize((1280, 720), 3), (i % 2 * 1280, i // 2 * 720))
        s.save(out)
