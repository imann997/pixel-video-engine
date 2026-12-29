"""Engine 2: camera, layers, light, labels, render.

Why it looks steady:  art is painted once on its own pixel grid, enlarged x3, and then moved in steps of ONE output pixel.
The camera reads that picture through a smooth resize with a fractional window, so a slow push-in glides instead of
making every edge jump by a whole art pixel. 60 frames a second."""
import math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portable
from pixfont import draw_text, text_width

FPS, BPM = 60, 120
OW, OH = 1080, 1920
K = 3                                                    # output pixels per art pixel at zoom 1
WORKERS = int(os.environ.get('WORKERS', 0)) or max(1, min(10, (os.cpu_count() or 4) - 2))      # frames are drawn by this many processes at once


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def seg(b, b0, b1):
    return clamp((b - b0) / (b1 - b0))


def ease(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)


def eout(t):
    return 1 - (1 - clamp(t)) ** 3


def ein(t):
    return clamp(t) ** 3


def back(t, s=1.9):
    t = clamp(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def keys(b, *ks):
    """smooth value through (beat, value) keys; values may be tuples"""
    if b <= ks[0][0]:
        return ks[0][1]
    for (b0, v0), (b1, v1) in zip(ks, ks[1:]):
        if b < b1:
            t = ease((b - b0) / (b1 - b0))
            return tuple(lerp(p, q, t) for p, q in zip(v0, v1)) if isinstance(v0, tuple) else lerp(v0, v1, t)
    return ks[-1][1]


_UP = {}


def big(img, key=None):
    """an art image enlarged x3 (kept when a key is given)"""
    if key is not None and key in _UP:
        return _UP[key]
    im = img.resize((img.width * K, img.height * K), Image.NEAREST)
    if key is not None:
        _UP[key] = im
    return im


class Shot:
    """one frame seen by a camera centred on world (cx, cy) with zoom z"""

    def __init__(self, cx, cy, z, back_=(14, 20, 38)):
        self.cx, self.cy, self.z = cx, cy, z
        self.fx, self.fy = cx * K - OW / 2 / z, cy * K - OH / 2 / z
        self.ox, self.oy = math.floor(self.fx) - 2, math.floor(self.fy) - 2
        self.w, self.h = math.ceil(OW / z) + 6, math.ceil(OH / z) + 6
        self.im = Image.new('RGB', (self.w, self.h), back_)

    def put(self, img3, x, y):
        """paste an already enlarged image with its top left at world x, y"""
        px, py = int(round(x * K)) - self.ox, int(round(y * K)) - self.oy
        if px >= self.w or py >= self.h or px + img3.width <= 0 or py + img3.height <= 0:
            return
        if img3.mode == 'RGBA':
            self.im.paste(img3, (px, py), img3)
        else:
            self.im.paste(img3, (px, py))

    def art(self, A, dx=0.0, dy=0.0):
        self.put(big(A.image()), A.x0 + dx, A.y0 + dy)

    def sprite(self, img3, x, y):
        self.put(img3, x - img3.width / 2 / K, y - img3.height / 2 / K)

    def warp(self, base, bx, by, fn, step=12):
        """draw an art-size RGBA array bent by fn(X, Y) -> how far each point has moved (art pixels)"""
        gw, gh = self.w // step + 2, self.h // step + 2
        GX, GY = np.meshgrid((np.arange(gw) * step + self.ox) / K, (np.arange(gh) * step + self.oy) / K)
        dx, dy = fn(GX, GY)

        def full(g):
            return np.asarray(Image.fromarray(g.astype(np.float32), 'F').resize((gw * step, gh * step), Image.BILINEAR,
                              box=(0.5 - 0.5 / step, 0.5 - 0.5 / step, gw, gh)))[:self.h, :self.w]
        X = (np.arange(self.w, dtype=np.float32) + self.ox + 0.5)[None, :] / K - full(dx) - bx
        Y = (np.arange(self.h, dtype=np.float32) + self.oy + 0.5)[:, None] / K - full(dy) - by
        ix, iy = np.floor(X).astype(np.int32), np.floor(Y).astype(np.int32)
        H, W = base.shape[:2]
        ok = (ix >= 0) & (ix < W) & (iy >= 0) & (iy < H)
        px = base[np.clip(iy, 0, H - 1), np.clip(ix, 0, W - 1)]
        m = Image.fromarray((ok & (px[..., 3] > 127)).astype(np.uint8) * 255)
        self.im.paste(Image.fromarray(px[..., :3]), (0, 0), m)

    def glow(self, x, y, r, col, k):
        """soft light added at a world point"""
        if k <= 0.01:
            return
        R = int(r * K)
        px, py = int(x * K) - self.ox - R, int(y * K) - self.oy - R
        a, b, c, d = max(px, 0), max(py, 0), min(px + 2 * R, self.w), min(py + 2 * R, self.h)
        if a >= c or b >= d:
            return
        g = _spot(R).crop((a - px, b - py, c - px, d - py))
        light = Image.merge('RGB', [g.point(lambda v, q=ch * k / 255: int(v * q)) for ch in col])
        self.im.paste(ImageChops.add(self.im.crop((a, b, c, d)), light), (a, b))

    def tint(self, x, y, rx, ry, col, k):
        """blend a soft patch of colour over the picture (swelling, redness)"""
        if k <= 0.01:
            return
        X, Y = int(rx * K), int(ry * K)
        m = _spot(128).resize((2 * X, 2 * Y), Image.BILINEAR).point(lambda v: int(v * k))
        self.im.paste(Image.new('RGB', m.size, col), (int(x * K) - self.ox - X, int(y * K) - self.oy - Y), m)

    def finish(self, vig=1.0):
        fx, fy = self.fx - self.ox, self.fy - self.oy
        out = self.im.resize((OW, OH), Image.BILINEAR, box=(fx, fy, fx + OW / self.z, fy + OH / self.z))
        return ImageChops.multiply(out, _vig(vig)) if vig else out

    def at(self, x, y):
        """where a world point lands on the final picture"""
        return (x * K - self.fx) * self.z, (y * K - self.fy) * self.z


_SP = {}


def _spot(R):
    if R not in _SP:
        y, x = np.mgrid[-R:R, -R:R] / R
        _SP[R] = Image.fromarray((np.clip(1 - np.hypot(x, y), 0, 1) ** 2 * 255).astype(np.uint8))
    return _SP[R]


_VG = {}


def _vig(k):
    if k not in _VG:
        y, x = np.mgrid[0:OH, 0:OW]
        d = np.hypot((x - OW / 2) / (OW * 0.62), (y - OH / 2) / (OH * 0.60))
        v = 1 - 0.42 * k * np.clip(d - 0.55, 0, 1) ** 1.5
        n = np.random.default_rng(1).uniform(-0.5, 0.5, v.shape)      # hides banding in the soft gradient
        _VG[k] = Image.fromarray(np.clip(v * 255 + n, 0, 255).astype(np.uint8)).convert('RGB')
    return _VG[k]


def shade(img, y0, y1, k):
    """darken above y0 (or below, if y0 > y1) with a soft edge: keeps the eye on the action"""
    if k <= 0.01:
        return img
    r = np.clip((np.arange(OH) - y0) / (y1 - y0), 0, 1)
    m = Image.fromarray((255 * (1 - k * (1 - r))).astype(np.uint8)[:, None]).resize((OW, OH)).convert('RGB')
    return ImageChops.multiply(img, m)


# ------------------------------------------------ words ------------------------------------------------
_TX = {}


def words(s, col=(255, 255, 255), sc=5):
    key = (s, col, sc)
    if key not in _TX:
        w = text_width(s, 1, True) + 6
        a = Image.new('RGBA', (w, 15), (0, 0, 0, 0))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1, 2):
                draw_text(a, 3 + dx, 3 + dy, s, (14, 8, 22, 255), 1, True)
        draw_text(a, 3, 3, s, tuple(col) + (255,), 1, True)
        _TX[key] = a.resize((w * sc, 15 * sc), Image.NEAREST)
    return _TX[key]


def label(img, b, b0, b1, s, pos, target=None, col=(255, 255, 255), sc=5, right=False, center=False):
    """a word with a thin line to the thing it names. Types on, holds, wipes off. pos/target in output pixels"""
    if b < b0 or b >= b1:
        return
    k = eout(seg(b, b0, b0 + 0.45)) * (1 - ein(seg(b, b1 - 0.25, b1)))
    if k <= 0:
        return
    while text_width(s, 1, True) + 6 > (OW - 72) / sc:         # too long for the screen: smaller letters rather than cut ones
        sc -= 1
    w = words(s, col, sc)
    x, y = pos
    x = x - w.width if right else x - w.width // 2 if center else x
    x = int(clamp(x, 36, OW - 36 - w.width))
    if target is not None:
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        a = (clamp(target[0], x + 20, x + w.width - 20), y + w.height - 8 if target[1] > y else y + 6)
        e = (lerp(a[0], target[0], k), lerp(a[1], target[1], k))
        d.line([a, e], fill=(14, 8, 22), width=11)
        d.line([a, e], fill=tuple(col), width=4)
        d.rectangle([e[0] - 9, e[1] - 9, e[0] + 9, e[1] + 9], fill=(14, 8, 22))
        d.rectangle([e[0] - 5, e[1] - 5, e[0] + 5, e[1] + 5], fill=tuple(col))
    cw = max(1, int(round(w.width * k / (6 * sc))) * 6 * sc)
    c = w.crop((0, 0, min(cw, w.width), w.height))
    img.paste(c, (x, int(y)), c)


def clock(img, s, icon='>>'):
    """little time marker, top left, like a video player"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    x, y, u = 60, 210, 5
    for i in range(2 if icon in ('>>', '<<') else 1):
        for j in range(4):
            q = j if icon != '<<' else 3 - j
            h = 4 - j if icon != '<<' else j + 1
            for g, c in ((1, (14, 8, 22)), (0, (255, 255, 255))):
                xx = x + (i * 4 + j) * u
                d.rectangle([xx - g * u, y + (4 - h) * u - g * u, xx + u - 1 + g * u, y + (4 + h) * u - 1 - u + g * u], fill=c) if g else None
    for i in range(2 if icon in ('>>', '<<') else 1):
        for j in range(4):
            h = 4 - j if icon != '<<' else j + 1
            xx = x + (i * 4 + j) * u
            d.rectangle([xx, y + (4 - h) * u, xx + u - 1, y + (4 + h) * u - 1 - u], fill=(255, 255, 255))
    w = words(s)
    img.paste(w, (x + (10 if icon in ('>>', '<<') else 6) * u, y - 3 * u), w)


# ------------------------------------------------ render ------------------------------------------------
def _enc(path, extra):
    return subprocess.Popen([portable.ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-', '-an',
                             '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-threads', '2', '-pix_fmt', 'yuv420p',
                             '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv'] + extra + [path], stdin=subprocess.PIPE)


def _part(a):
    mod, f0, f1, path = a
    import importlib
    frame = importlib.import_module(mod).frame
    p = _enc(path, ['-g', '60'])
    for f in range(f0, f1):
        p.stdin.write(frame(f / FPS * BPM / 60).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit('ffmpeg failed on ' + path)
    return path


def _same(a):
    """fingerprint of a part: ten of its frames. Unchanged parts are not drawn again"""
    import hashlib, importlib
    mod, x, y, path = a
    fr = importlib.import_module(mod).frame
    h = hashlib.md5()
    for i in range(x, y, 9):
        h.update(fr(i / FPS * BPM / 60).tobytes())
    old = path + '.md5'
    if os.path.exists(path) and os.path.exists(old) and open(old).read() == h.hexdigest():
        return path, False
    if os.path.exists(old):
        os.remove(old)
    _part(a)
    with open(old, 'w') as f:
        f.write(h.hexdigest())
    return path, True


def render(mod, beats, wav, out, workers=WORKERS, tmp=None):
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time()
    n = int(beats * 60 / BPM * FPS)
    size, base = 90, os.path.splitext(os.path.basename(out))[0]
    tmp = tmp or os.path.join(os.path.dirname(os.path.abspath(out)), 'cache_parts_' + base)       # parts stay: a small fix redraws only what changed
    if os.environ.get('FRESH'):
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    jobs = [(mod, a, min(n, a + size), os.path.join(tmp, f'{base}_part{a:05d}.mp4')) for a in range(0, n, size)]
    with ProcessPoolExecutor(workers) as ex:
        done = list(ex.map(_same, jobs))
    parts, drawn = [p for p, _ in done], sum(k for _, k in done)
    lst, new = os.path.join(tmp, base + '_parts.txt'), os.path.join(tmp, base + '_new.mp4')
    with open(lst, 'w', encoding='utf8') as f:
        f.writelines(f"file '{p.replace(os.sep, '/')}'\n" for p in parts)
    cmd = [portable.ffmpeg(), '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst] + (['-i', wav, '-c:a', 'aac', '-b:a', '256k'] if wav else [])
    if subprocess.run(cmd + ['-c:v', 'copy', '-movflags', '+faststart', '-shortest', new]).returncode:
        raise SystemExit('ffmpeg could not join the parts')
    os.remove(lst)
    portable.swap(new, out)
    print(f'{out}: {n} frames, {drawn} of {len(parts)} parts drawn anew, {time.time() - t0:.0f} s')


def sheet(mod, beats, out, cols=6, scale=0.25, workers=WORKERS):
    """many moments of the video on one picture, for looking at"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex:
        ims = list(ex.map(_thumb, [(mod, b, scale) for b in beats]))
    w, h = ims[0].size
    sh = Image.new('RGB', (cols * w, math.ceil(len(ims) / cols) * h))
    for i, im in enumerate(ims):
        sh.paste(im, (i % cols * w, i // cols * h))
    sh.save(out)


def _thumb(a):
    import importlib
    im = importlib.import_module(a[0]).frame(a[1])
    im = im.resize((int(OW * a[2]), int(OH * a[2])), Image.LANCZOS)
    draw_text(im, 4, im.height - 14, f'{a[1]:g}', (255, 0, 255), 1, True)
    return im


def main(mod, beats, frame, prepare=()):
    """the command line every video shares. mod = file name without .py; prepare = things to paint once before the workers start"""
    a = sys.argv[1:] or ['help']
    if a[0] == 'sheet':                                   # sheet out.png "0,1.5,3" [columns] [scale]
        for p in prepare:
            p()
        sheet(mod, [float(x) for x in a[2].split(',')], a[1], int(a[3]) if len(a) > 3 else 6, float(a[4]) if len(a) > 4 else 0.25)
    elif a[0] == 'still':                                 # still out.png 12.5
        frame(float(a[2])).save(a[1])
    elif a[0] == 'time':                                  # how long one frame takes
        for b in np.linspace(0.3, beats - 0.3, 8):
            frame(b)
            t = time.time()
            frame(b + 0.01)
            print(f'beat {b:.1f}: {time.time() - t:.2f} s')
    elif a[0] == 'render':                                # render out.mp4 [song.wav]: replaces out.mp4 once the new one is complete
        for p in prepare:
            p()
        render(mod, beats, a[2] if len(a) > 2 else None, a[1])
    else:
        print(f'python {mod}.py  sheet out.png "0,2,4" [columns] [scale]  |  still out.png 12.5  |  time  |  render out.mp4 [song.wav]')
