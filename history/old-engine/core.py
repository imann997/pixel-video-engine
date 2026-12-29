"""Shared picture engine: background, camera, cards, HUD, labels, effects, and the --sheet / --video commands.
Canvas 360x640, x3 nearest -> 1080x1920, 30 fps, 120 BPM, 60 beats = 30 s.

Formula (references/structure.md):  HOOK 0-2.5 | TOO FAST TO SEE 2.5-6 | Q1..Q5 (6,14,22,30,38; 8 beats each) |
ALL TOGETHER 46-51.75 (build) | short breath 51.75-52 | REAL SPEED drop 52-56 | FINAL HIT + FOLLOW 56-58 | loop 58-60
"""
import sys, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw

import pixfont
from portable import load_font, ffmpeg

W, H, SCALE = 360, 640, 3
SCX, SCY = 180, 320
FPS, BPM = 30, 120
SPB = 60.0 / BPM
TOTAL_BEATS = 60
TOTAL_FRAMES = int(TOTAL_BEATS * SPB * FPS)
_fonts = {}


def font(sz):
    if sz not in _fonts:
        _fonts[sz] = load_font('serif_bold', sz)
    return _fonts[sz]


# ---------------- maths ----------------
def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 3


def ease_back(t):
    t = max(0.0, min(1.0, t))
    return 1 + 2.9 * (t - 1) ** 3 + 1.9 * (t - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def seg(b, b0, b1):
    if b1 == b0:
        return 1.0
    return max(0.0, min(1.0, (b - b0) / (b1 - b0)))


def R(v):
    return int(round(v))


# ---------------- palette ----------------
NAVY0, NAVY1, NAVY2 = (11, 14, 32), (17, 22, 48), (24, 31, 64)
OUT = (22, 14, 20)
CREAM, CREAM_D = (250, 238, 212), (222, 200, 160)
INK = (30, 26, 52)
RED, RED_D = (214, 56, 42), (150, 32, 30)
GOLD = [(96, 58, 18), (156, 100, 28), (214, 150, 40), (248, 196, 64), (255, 230, 140)]
STEEL = [(52, 60, 86), (96, 108, 140), (150, 164, 192), (204, 214, 232), (246, 250, 255)]
PCBG = [(14, 40, 30), (22, 66, 46), (34, 96, 62), (64, 140, 90)]
TEAL, TEAL_BG, GREEN, YEL = (108, 236, 206), (16, 52, 56), (120, 236, 120), (255, 214, 64)
BLUE2 = (70, 90, 170)


def ramp(c):
    c = np.array(c, dtype=float)
    out = [c * 0.42, c * 0.66, c * 0.85, c, c + (255 - c) * 0.5]
    return [tuple(int(max(0, min(255, v))) for v in x) for x in out]


def darken(c, k=0.72):
    return tuple(int(v * k) for v in c[:3])


def lighten(c, k=0.35):
    return tuple(int(v + (255 - v) * k) for v in c[:3])


def hsv(h, s=1.0, v=1.0):
    h = (h % 1.0) * 6
    i = int(h)
    f = h - i
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return (int(r * 255), int(g * 255), int(b * 255))


# ---------------- pixel helpers ----------------
def rect(d, x0, y0, x1, y1, fill=None, outline=None):
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline)


def outlined_text(d, xy, s, f, fill, outline=OUT, thick=1):
    x, y = xy
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx or dy:
                d.text((x + dx, y + dy), s, font=f, fill=outline)
    d.text((x, y), s, font=f, fill=fill)


def text(img, x, y, s, col, scale=1, bold=True, shadow=None, center=False, outline=None):
    if center:
        x = x - pixfont.text_width(s, scale, bold) / 2
    x, y = R(x), R(y)
    if outline is not None:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    pixfont.draw_text(img, x + dx * scale, y + dy * scale, s, outline, scale=scale, bold=bold)
    pixfont.draw_text(img, x, y, s, col, scale=scale, bold=bold, shadow=shadow)


def tw(s, scale=1, bold=True):
    return pixfont.text_width(s, scale, bold)


# ---------------- camera ----------------
class Cam:
    """keyframes [(beat, (cx, cy, z)), ...]; beats listed in CUTS jump instead of easing."""

    def __init__(self, keys, cuts=(), shake=None, punches=((52.0, 0.03),)):
        self.keys, self.cuts, self.shake, self.punches = keys, set(cuts), shake, punches

    def raw(self, b):
        K = self.keys
        for j in range(len(K) - 1):
            b0, a = K[j]
            b1, c = K[j + 1]
            if b0 <= b < b1:
                if b1 in self.cuts:
                    return a
                k = ease(seg(b, b0, b1))
                return tuple(lerp(a[q], c[q], k) for q in range(3))
        return K[-1][1]

    def __call__(self, b):
        cx, cy, z = self.raw(b)
        cx += 1.0 * math.sin(b * 0.9)
        cy += 0.8 * math.sin(b * 1.3 + 1)
        for hb, amt in self.punches:
            if hb <= b < hb + 1:
                z *= 1 + amt * math.exp(-5 * (b - hb))
        sx = sy = 0.0
        if self.shake:
            for (eb, amp) in self.shake(b):
                if eb >= 51.7:
                    continue          # calm climax: no camera shake in the drop / ending
                if 0 <= b - eb < 0.75:
                    dec = math.exp(-6 * (b - eb))
                    sx += amp * dec * math.sin((b - eb) * 70)
                    sy += amp * dec * math.cos((b - eb) * 55)
        return View(cx, cy, z, sx, sy)


class View:
    def __init__(self, cx, cy, z, sx=0.0, sy=0.0):
        self.cx, self.cy, self.z, self.sx, self.sy = cx, cy, z, sx, sy

    def p(self, x, y):
        return (SCX + (x - self.cx) * self.z + self.sx, SCY + (y - self.cy) * self.z + self.sy)

    def s(self, v):
        return v * self.z

    # world-space drawing helpers
    def rect(self, d, x0, y0, x1, y1, fill=None, outline=None):
        a, c = self.p(x0, y0), self.p(x1, y1)
        rect(d, a[0], a[1], c[0] - (1 if outline is None else 0) + (0 if self.z < 1.01 else 0), c[1], fill, outline)

    def box(self, d, x0, y0, x1, y1, fill=None, outline=None):
        """filled rect whose far edge is exclusive (tiles without overlap)."""
        a, c = self.p(x0, y0), self.p(x1, y1)
        x0p, y0p, x1p, y1p = R(a[0]), R(a[1]), R(c[0]) - 1, R(c[1]) - 1
        if x1p < x0p or y1p < y0p:
            return
        d.rectangle([x0p, y0p, x1p, y1p], fill=fill, outline=outline)

    def poly(self, d, pts, fill, outline=None):
        d.polygon([tuple(map(R, self.p(x, y))) for x, y in pts], fill=fill, outline=outline)

    def line(self, d, pts, fill, width=1):
        d.line([tuple(map(R, self.p(x, y))) for x, y in pts], fill=fill, width=width)

    def ell(self, d, x0, y0, x1, y1, fill=None, outline=None, width=1):
        a, c = self.p(x0, y0), self.p(x1, y1)
        d.ellipse([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=fill, outline=outline, width=width)


# ---------------- background (navy rings + warm glow, pulses on the beat) ----------------
_yy, _xx = np.mgrid[0:H, 0:W]
_dist = np.sqrt((_xx - SCX) ** 2 + ((_yy - 330) * 0.9) ** 2)
_bay = np.tile(np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0, (H // 4, W // 4))
random.seed(7)
DUST = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.3, 1.0)) for _ in range(46)]


def background(b, pulse, warmc=((44, 30, 56), (70, 40, 58), (98, 54, 58))):
    ring = ((_dist - b * 6.0) // 22).astype(int) % 2
    v = np.clip(1.0 - _dist / 430.0, 0, 1)
    q = np.floor(v * 2.2 + ring * 0.55 + pulse * 0.6 * v + _bay * 0.5).clip(0, 3).astype(int)
    pal = np.array([NAVY0, NAVY1, NAVY2, (32, 40, 80)], dtype=np.uint8)
    warm = np.clip(1.0 - _dist / (265 + 30 * pulse), 0, 1)
    wq = np.floor(warm * 2.6 + ring * 0.6 + _bay * 0.5).clip(0, 3).astype(int)
    wpal = np.array([NAVY1] + list(warmc), dtype=np.uint8)
    rgb = np.where(((warm + _bay * 0.2) > 0.42)[..., None], wpal[wq], pal[q])
    img = Image.fromarray(rgb.astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(img)
    for (x, y, s) in DUST:
        yy = (y - b * 9 * s) % H
        xx = (x + math.sin(b * 0.7 + y) * 6 * s) % W
        d.point((R(xx), R(yy)), fill=(60, 70, 120) if s < 0.7 else (110, 120, 170))
    return img


def grid(img, v, gcol=(34, 42, 84), step0=40):
    d = ImageDraw.Draw(img)
    gz = v.z * 0.7
    step = step0 * gz
    if step < 6:
        return
    x = (SCX - v.cx * gz + v.sx) % step
    while x < W:
        for yy in range(0, H, 3):
            d.point((R(x), yy), fill=gcol)
        x += step
    y = (SCY - v.cy * gz + v.sy) % step
    while y < H:
        for xx in range(0, W, 3):
            d.point((xx, R(y)), fill=gcol)
        y += step


# ---------------- overlays ----------------
def draw_card(img, b, b0, title, num=None, big=False, keyword=None, y=None):
    t = (b - b0) / 0.4
    if t < 0:
        return 0
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    lines = title.split('\n')
    f = font(23 if big else 15)
    lh = (f.getbbox("H")[3] - f.getbbox("H")[1])
    widths = [d.textlength(s, font=f) for s in lines]
    pad = 14 if big else 12
    cw = int(max(widths) + pad * 2 + 16)
    ch = int(len(lines) * (lh + (8 if big else 0)) + (14 if big else 10) + (4 if big else 0))
    cx0 = (W - cw) // 2
    cy0 = int((y or (60 if big else 58)) - 16 * (1 - ease_back(t)))
    rect(d, cx0 + 2, cy0 + 2, cx0 + cw + 2, cy0 + ch + 2, fill=(0, 0, 0, 120))
    rect(d, cx0 - 1, cy0 - 1, cx0 + cw + 1, cy0 + ch + 1, fill=OUT)
    rect(d, cx0, cy0, cx0 + cw, cy0 + ch, fill=GOLD[3])
    rect(d, cx0 + 2, cy0 + 2, cx0 + cw - 2, cy0 + ch - 2, fill=CREAM)
    d.line([(cx0 + 2, cy0 + ch - 2), (cx0 + cw - 2, cy0 + ch - 2)], fill=CREAM_D)
    for hx in (cx0 + 3, cx0 + cw - 9):
        rect(d, hx, cy0 + 3, hx + 6, cy0 + ch - 3, fill=(34, 26, 22))
        for k in range(cy0 + 3 - 8, cy0 + ch, 5):
            d.line([(hx, k + 6), (hx + 6, k)], fill=YEL, width=2)
        d.rectangle([hx - 1, cy0 + 2, hx + 7, cy0 + ch - 2], outline=(0, 0, 0, 0))
    ty = cy0 + (7 if big else 5) - f.getbbox("H")[1]
    for li, s in enumerate(lines):
        x = (W - widths[li]) / 2
        if keyword and keyword in s:
            pre, post = s.split(keyword, 1)
            d.text((x, ty), pre, font=f, fill=INK)
            x2 = x + d.textlength(pre, font=f)
            d.text((x2, ty), keyword, font=f, fill=RED)
            d.text((x2 + d.textlength(keyword, font=f), ty), post, font=f, fill=INK)
        else:
            d.text((x, ty), s, font=f, fill=INK)
        ty += lh + 8
    if num is not None:
        bx, by = cx0 - 6, cy0 - 6
        d.ellipse([bx - 1, by - 1, bx + 17, by + 17], fill=OUT)
        d.ellipse([bx, by, bx + 16, by + 16], fill=RED)
        d.ellipse([bx + 3, by + 2, bx + 9, by + 6], fill=(240, 110, 90))
        pixfont.draw_text(layer, bx + 6, by + 5, str(num), CREAM)
    if t < 0.12:
        layer = Image.composite(Image.new('RGBA', (W, H), (255, 255, 255, 255)), layer, layer.split()[3])
    img.alpha_composite(layer)
    return cy0 + ch


def draw_strip(img, b, b0, s, ytop, color=RED):
    t = (b - b0) / 0.35
    if t < 0:
        return ytop
    d = ImageDraw.Draw(img)
    w = tw(s) + 14
    x0 = (W - w) // 2
    y0 = int(ytop + 4 - 8 * (1 - ease_back(t)))
    rect(d, x0 - 1, y0 - 1, x0 + w + 1, y0 + 13, fill=OUT)
    rect(d, x0, y0, x0 + w, y0 + 12, fill=color)
    d.line([(x0 + 1, y0 + 1), (x0 + w - 1, y0 + 1)], fill=lighten(color, 0.35))
    pixfont.draw_text(img, x0 + 7, y0 + 3, s, CREAM if t > 0.12 else (255, 255, 255), bold=True,
                      shadow=darken(color, 0.6))
    return y0 + 14


def draw_label(img, v, b, b0, s, anchor, off, lo=122, hi=560, accent=RED):
    t = b - b0
    if t < 0:
        return
    d = ImageDraw.Draw(img)
    ax, ay = v.p(*anchor)
    w = tw(s)
    lx = ax + off[0] - (w + 10 if off[0] < 0 else 0)
    ly = ay + off[1]
    lx = max(8, min(W - w - 20, lx))
    ly = max(lo, min(hi, ly))
    grow = ease(t / 0.25)
    tx = lx + (w + 10 if off[0] < 0 else 0)
    ex, ey = ax + (tx - ax) * grow, ay + (ly + 6 - ay) * grow
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=OUT, width=3)
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=CREAM, width=1)
    d.rectangle([R(ax) - 2, R(ay) - 2, R(ax) + 2, R(ay) + 2], fill=OUT)
    d.rectangle([R(ax) - 1, R(ay) - 1, R(ax) + 1, R(ay) + 1], fill=CREAM)
    if t >= 0.2:
        yy = ly + 4 * (1 - ease_back((t - 0.2) / 0.3))
        rect(d, lx - 1, yy - 1, lx + w + 11, yy + 13, fill=OUT)
        rect(d, lx, yy, lx + w + 10, yy + 12, fill=(28, 24, 44))
        rect(d, lx, yy, lx + 2, yy + 12, fill=accent)
        pixfont.draw_text(img, R(lx + 6), R(yy + 3), s, CREAM, bold=True)


def ring_burst(layer, cx, cy, t, col, r0=10, r1=90):
    if not (0 <= t < 1):
        return
    d = ImageDraw.Draw(layer)
    r = r0 + (r1 - r0) * ease_out(t)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=tuple(col[:3]) + (int(255 * (1 - t)),),
              width=max(1, int(4 * (1 - t))))


def sparks(layer, cx, cy, t, col, n=12, seed=0, spread=60):
    if not (0 <= t < 1):
        return
    d = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for k in range(n):
        ang = rnd.uniform(0, 2 * math.pi)
        sp = rnd.uniform(0.4, 1.0) * spread
        x = cx + math.cos(ang) * sp * ease_out(t)
        y = cy + math.sin(ang) * sp * ease_out(t) + 30 * t * t
        a = int(255 * (1 - t))
        s = 2 if k % 3 == 0 else 1
        d.rectangle([R(x), R(y), R(x) + s - 1, R(y) + s - 1], fill=tuple(col[:3]) + (a,))


def pop_word(img, x, y, s, t, col, scale=2, life=1.0):
    if not (0 <= t < life):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    p = ease_back(t / 0.2)
    w = tw(s, scale)
    xx = R(min(W - w - 4, max(4, x - w / 2)))
    yy = R(y - 8 * p)
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            if dx or dy:
                pixfont.draw_text(lay, xx + dx, yy + dy, s, OUT, scale=scale, bold=True)
    pixfont.draw_text(lay, xx, yy, s, col, scale=scale, bold=True)
    if t > life - 0.3:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (life - t) / 0.3)))
    img.alpha_composite(lay)


def inset_frame(img, x0, y0, x1, y1, title, edge=GOLD[2]):
    d = ImageDraw.Draw(img)
    rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
    rect(d, x0, y0, x1, y1, fill=NAVY0)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], outline=edge)
    pixfont.draw_text(img, x0 + 5, y0 + 4, title, CREAM_D, bold=True)
    return d


def slide_in(b, b0, b1=None, dist=40):
    a = min(1.0, (b - b0) / 0.3)
    if b1 is not None:
        a = min(a, (b1 - b) / 0.25)
    return int((1 - ease_back(max(0.0, a))) * dist)


# ---------------- the standard speed ramp (disguised progress bar) ----------------
SPEED = [
    (0.0, "REAL SPEED", 8),
    (2.5, "REWIND", 8),
    (3.3, "4x SLOWER", 6),
    (3.8, "16x SLOWER", 4),
    (4.3, "64x SLOWER", 1),
    (14.0, "x2 FASTER!", 2), (15.0, "32x SLOWER", 2),
    (22.0, "x2 FASTER!", 3), (23.0, "16x SLOWER", 3),
    (30.0, "x2 FASTER!", 4), (31.0, "8x SLOWER", 4),
    (38.0, "x2 FASTER!", 5), (39.0, "4x SLOWER", 5),
    (46.0, "x2 FASTER!", 6), (47.0, "2x SLOWER", 6),
    (52.0, "REAL SPEED", 8),
]
SPEEDUPS = [14.0, 22.0, 30.0, 38.0, 46.0, 52.0]


def speed_at(b):
    cur = SPEED[0]
    for s in SPEED:
        if b >= s[0]:
            cur = s
    return cur


def std_events():
    E = []
    add = lambda b, n, **k: E.append((b, n, k))
    add(0.0, 'card_pop', big=True)
    add(2.5, 'tape_stop')
    add(2.75, 'card_pop')
    add(2.8, 'rewind', dur=0.5)
    for i, bb in enumerate((3.3, 3.8, 4.3)):
        add(bb, 'slow_step', i=i)
    add(6.0, 'card_pop', num=1)
    for bb in SPEEDUPS:
        add(bb, 'speedup', final=(bb == 52.0))
    for n, bb in ((2, 14.0), (3, 22.0), (4, 30.0), (5, 38.0)):
        add(bb + 0.25, 'card_pop', num=n)
    add(46.25, 'card_pop')
    add(52.25, 'card_pop')
    add(56.0, 'follow_pop')
    add(56.0, 'finale')
    add(59.0, 'card_pop', big=True)
    return E


def draw_hud(img, b, lcd_title, lcd_text, lcd_col=TEAL, fresh=False):
    d = ImageDraw.Draw(img)
    st, txt, lvl = speed_at(b)
    flash = (b - st) < 0.25 and txt.startswith('x2')
    x0, y0 = 12, 24
    rect(d, x0 - 1, y0 - 1, x0 + 101, y0 + 15, fill=OUT)
    rect(d, x0, y0, x0 + 100, y0 + 14, fill=(255, 255, 230) if flash else (255, 206, 64))
    rect(d, x0, y0, x0 + 3, y0 + 14, fill=RED)
    d.line([(x0 + 4, y0 + 1), (x0 + 99, y0 + 1)], fill=(255, 240, 170))
    pixfont.draw_text(img, x0 + 4 + (96 - tw(txt)) // 2, y0 + 4, txt, (176, 36, 30), bold=True)
    mx0 = 118
    rect(d, mx0 - 1, y0 - 3, mx0 + 91, y0 + 17, fill=OUT)
    rect(d, mx0, y0 - 2, mx0 + 90, y0 + 16, fill=(20, 22, 40))
    for k in range(8):
        hgt = 4 + k * 1.4
        bx = mx0 + 5 + k * 10.5
        rect(d, bx, y0 + 13 - hgt, bx + 6, y0 + 13,
             fill=(GOLD[3] if k < 7 else (255, 120, 80)) if k < lvl else (52, 56, 80))
    bx0 = 216
    rect(d, bx0 - 1, y0 - 1, bx0 + 133, y0 + 15, fill=OUT)
    rect(d, bx0, y0, bx0 + 132, y0 + 14, fill=(255, 206, 64))
    pixfont.draw_text(img, bx0 + 5, y0 + 4, lcd_title, (120, 60, 20), bold=True)
    lx0 = bx0 + 8 + tw(lcd_title)
    rect(d, lx0, y0 + 2, bx0 + 128, y0 + 12, fill=TEAL_BG)
    if lcd_text:
        pixfont.draw_text(img, (lx0 + bx0 + 128) // 2 - tw(lcd_text) // 2, y0 + 4, lcd_text,
                          (255, 255, 255) if fresh else lcd_col, bold=True)


def draw_cards(img, b, cards, hook_title, hook_strip, hook_kw=None, strip2=None):
    """cards: [(b0, b1, num, title, sub, sub_b)]"""
    if b < 2.75 or b >= 59.0:
        # the card pops in at 59 and simply stays through the loop: frame 0 is the cover image, so it must look finished
        bb = b + 1.0 if b < 30 else b - 59.0
        bottom = draw_card(img, bb, 0.0, hook_title, big=True, keyword=hook_kw)
        draw_strip(img, bb, 0.15, hook_strip, bottom)
        return
    for (cb0, cb1, num, title, sub, subb) in cards:
        if cb0 <= b < cb1:
            start = cb0 + (0.25 if num and cb0 in SPEEDUPS else 0)
            if b >= start:
                bottom = draw_card(img, b, start, title, num=num)
                if sub and b >= subb:
                    bottom = draw_strip(img, b, subb, sub, bottom)
                    for (s0, s1, s2) in (strip2 or []):
                        if s0 <= b < s1:
                            bottom = draw_strip(img, b, s0, s2, bottom - 2, color=BLUE2)


def card_twinkles(img, b, events):
    dd = ImageDraw.Draw(img)
    for (eb, n, k) in events:
        if eb > b:
            break
        if n in ('card_pop', 'follow_pop') and b - eb < 0.6:
            t = (b - eb) / 0.6
            for (sx_, sy_) in ((70, 58), (292, 100)) if k.get('big') else ((96, 56), (266, 80)):
                s = R(6 * math.sin(math.pi * t))
                if s > 0:
                    dd.line([(sx_ - s, sy_), (sx_ + s, sy_)], fill=(255, 255, 255))
                    dd.line([(sx_, sy_ - s), (sx_, sy_ + s)], fill=(255, 255, 255))


def x2_stickers(img, b):
    for sb in SPEEDUPS[:-1]:
        t = b - sb
        if 0 <= t < 1.4:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            p = ease_back(t / 0.3)
            x, y = 262, 168 - 10 * (1 - p)
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    pixfont.draw_text(lay, x + dx, R(y) + dy, "x2", OUT, scale=3, bold=True)
            pixfont.draw_text(lay, x, R(y), "x2", YEL, scale=3, bold=True)
            if t > 1.0:
                lay.putalpha(lay.split()[3].point(lambda q: int(q * (1.4 - t) / 0.4)))
            img.alpha_composite(lay)


def speedup_rings(img, b, cy=300):
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for sb in SPEEDUPS[:-1]:
        tt = (b - sb) / 0.8
        ring_burst(fx, SCX, cy, tt, (255, 230, 150), 20, 200)
        ring_burst(fx, SCX, cy, tt - 0.15, (255, 255, 255), 10, 150)
    img.alpha_composite(fx)


def follow_panel(img, b, comment, tag="HOW PCS WORK"):
    if not (56.0 <= b < 58.6):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.fontmode = "1"
    t = (b - 56.0) / 0.4
    yo = -30 * (1 - ease_back(t)) + 400 * ease_in(seg(b, 58.3, 58.6))
    x0, y0, x1, y1 = 60, 150 + yo, 300, 280 + yo
    ld.rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], fill=(0, 0, 0, 140))
    ld.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=OUT + (255,))
    ld.rectangle([x0, y0, x1, y1], fill=GOLD[3] + (255,))
    ld.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=NAVY1 + (255,))
    f = font(34)
    w = ld.textlength("FOLLOW", font=f)
    outlined_text(ld, ((W - w) / 2, y0 + 14), "FOLLOW", f, GOLD[3], thick=2)
    rect(ld, x0 + 40, y0 + 62, x1 - 40, y0 + 76, fill=RED + (255,))
    pixfont.draw_text(lay, (W - tw("FOR MORE")) // 2, R(y0 + 66), "FOR MORE", CREAM, bold=True)
    pixfont.draw_text(lay, (W - tw(tag, 2)) // 2, R(y0 + 88), tag, CREAM, scale=2, bold=True, shadow=OUT)
    img.alpha_composite(lay)
    if b >= 56.5:
        draw_strip(img, b, 56.5, comment, R(y1) + 6, color=BLUE2)


def confetti(img, b):
    if not (56.0 <= b < 58.6):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    t = b - 56.0
    rnd = random.Random(42)
    cols = [YEL, RED, TEAL, GREEN, CREAM, (255, 140, 200), (120, 170, 255)]
    for k in range(45):
        x0 = rnd.uniform(-20, W + 20)
        vx = rnd.uniform(-30, 30)
        vy = rnd.uniform(-260, -120)
        tt = t * SPB
        x = x0 + vx * tt
        y = 360 + vy * tt + 0.5 * 420 * tt * tt + rnd.uniform(-40, 40)
        ph = rnd.uniform(0, 6.28) + tt * rnd.uniform(6, 14)
        wdt = 1 + R(1.5 * abs(math.cos(ph)))
        a = int(255 * min(1, (2.6 - t) / 0.6))
        ld.rectangle([R(x), R(y), R(x) + wdt, R(y) + 2], fill=cols[k % len(cols)] + (a,))

    img.alpha_composite(lay)


def finish(img, b, events, flash_names=('speedup', 'finale'), extra_flash=None):
    """rewind glitch + soft speed-up flashes (none in the drop). returns RGB."""
    if 2.8 <= b < 3.3:
        arr = np.array(img)
        rnd = random.Random(int(b * 30))
        for _ in range(7):
            y = rnd.randrange(0, H - 6)
            hgt = rnd.randrange(2, 7)
            arr[y:y + hgt] = np.roll(arr[y:y + hgt], rnd.randrange(-14, 14), axis=1)
        img = Image.fromarray(arr, 'RGBA')
    fl = 0.0
    for (eb, n, k) in events:
        if eb > b:
            break
        if b - eb >= 0.3 or eb >= 51.7 or eb == 0:
            continue          # no white flash in the drop, the ending or on the cover frame
        if n in flash_names:
            fl = max(fl, 0.2 * (1 - (b - eb) / 0.3))
        if extra_flash and n in extra_flash:
            fl = max(fl, extra_flash[n] * (1 - (b - eb) / 0.3))
    if fl > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * fl))))
    return img.convert('RGB')


def beat_pulse(b):
    pulse = math.exp(-6 * (b % 1.0)) * (0.5 if b < 46 else 1.0)
    if 46.0 <= b < 51.75:
        pulse = math.exp(-6 * (b % 1.0)) * (0.45 + 0.04 * (b - 46))
    if 52.0 <= b < 58.0:
        pulse = 0.5 * math.exp(-4 * (b % 1.0))
    for sb in SPEEDUPS[:-1]:
        if sb <= b < sb + 1:
            pulse = max(pulse, 0.9 * math.exp(-5 * (b - sb)))
    return pulse


# scene dissolve (8x8 bayer at 6px blocks), used for cuts between scenes
_B8 = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
                [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64.0
_DIS = np.kron(np.tile(_B8, (H // 48 + 2, W // 48 + 2)), np.ones((6, 6)))[:H, :W]


def dissolve(a, c, k):
    if k <= 0:
        return a
    if k >= 1:
        return c
    A, C = np.array(a), np.array(c)
    return Image.fromarray(np.where((_DIS < k)[..., None], C, A))


# ---------------- output ----------------
def beat_of_frame(f):
    return f / (FPS * SPB)


def run(render_frame):
    args = sys.argv[1:]
    if args and args[0] == '--sheet':
        beats = [float(x) for x in args[1].split(',')]
        out = args[2] if len(args) > 2 else 'sheet.png'
        cols = min(5, len(beats))
        rows = (len(beats) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * W, rows * H), (0, 0, 0))
        for i, bb in enumerate(beats):
            fr = render_frame(bb)
            ImageDraw.Draw(fr).text((4, H - 14), f"b{bb}", fill=(255, 0, 0))
            sheet.paste(fr, ((i % cols) * W, (i // cols) * H))
        sheet.save(out)
        print('wrote', out)
        return
    if args and args[0] == '--video':
        out = args[1]
        audio = args[3] if len(args) > 3 and args[2] == '--audio' else None
        ff = ffmpeg()
        cmd = [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * SCALE}x{H * SCALE}',
               '-r', str(FPS), '-i', '-']
        if audio:
            cmd += ['-i', audio]
        cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-tune', 'animation',
                '-threads', '4', '-x264-params', 'rc-lookahead=20:lookahead-threads=1']
        if audio:
            cmd += ['-c:a', 'aac', '-b:a', '256k', '-shortest']
        cmd += ['-movflags', '+faststart', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(TOTAL_FRAMES):
            fr = render_frame(beat_of_frame(f)).resize((W * SCALE, H * SCALE), Image.NEAREST)
            p.stdin.write(fr.tobytes())
            if f % 60 == 0:
                print('frame', f, flush=True)
        p.stdin.close()
        if p.wait() != 0:
            raise SystemExit('ffmpeg failed, the video is not usable. See references/quality.md, "When something breaks".')
        print('wrote', out)
