"""Pixel-art renderer for "Plato's Cave".  Canvas 360x640, x3 nearest -> 1080x1920.
  python render.py --sheet 0,6,18,30 sheet.png
  python render.py --video out.mp4 --audio audio.wav
The world is ONE cut-away mountain: sky + meadow on top, a zigzag tunnel, the cave at the bottom.
The camera zooms/pans through it; "their view" (the wall up close) is a second little scene.
"""
import sys, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # studio/
from timeline import *
import pixfont
from portable import load_font, ffmpeg

W, H, SCALE = 360, 640, 3
SCX, SCY = 180, 320
_fonts = {}


def font(sz):
    if sz not in _fonts:
        _fonts[sz] = load_font('serif_bold', sz)
    return _fonts[sz]


# ---------------- palette (shared look with the lock / keys videos) ----------------
NAVY0, NAVY1, NAVY2 = (11, 14, 32), (17, 22, 48), (24, 31, 64)
OUT = (22, 14, 20)
CREAM, CREAM_D = (250, 238, 212), (222, 200, 160)
INK = (30, 26, 52)
RED, RED_D = (214, 56, 42), (150, 32, 30)
GOLD = [(96, 58, 18), (156, 100, 28), (214, 150, 40), (248, 196, 64), (255, 230, 140)]
TEAL, TEAL_BG, GREEN, YEL = (108, 236, 206), (16, 52, 56), (120, 236, 120), (255, 214, 64)
WATER = (64, 156, 232)

B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
B8 = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
               [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
               [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64.0


def R(v):
    return int(round(v))


def darken(c, k=0.72):
    return tuple(int(v * k) for v in c)


def lighten(c, k=0.35):
    return tuple(int(v + (255 - v) * k) for v in c)


def rect(d, x0, y0, x1, y1, fill=None, outline=None):
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    if x1 < x0 or y1 < y0:
        return
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline)


def outlined_text(d, xy, s, f, fill, outline=OUT, thick=1):
    x, y = xy
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx or dy:
                d.text((x + dx, y + dy), s, font=f, fill=outline)
    d.text((x, y), s, font=f, fill=fill)


# ---------------- sprites (silhouettes for puppets and their shadows) ----------------
SPR = {
    'horse': ["..............##....", ".............####...", "............######..", "...........###.####.",
              "..........###....##.", "...#########........", ".###########........", "############........",
              "#.##########........", "..##########........", "..##......##........", "..#.#....#.#........",
              ".#..#....#..#.......", ".#...#..#...#......."],
    'horse2': ["..............##....", ".............####...", "............######..", "...........###.####.",
               "..........###....##.", "...#########........", ".###########........", "############........",
               "#.##########........", "..##########........", "..##......##........", "...##....##.........",
               "...#.#..#.#.........", "..#...##...#........"],
    'bird': ["#.............#", "##...........##", ".##.........##.", "..###.....###..", "...####.####...",
             "....#######..##", ".....#####.##..", "......###......"],
    'bird2': ["...............", "...............", "...............", "....#######..##", "..###########..",
              ".###.#####.###.", "##....###....##", "#.............#"],
    'jug': ["...#####...", "....###....", "..#######..", ".#..###..#.", ".#.#####.#.", "..#######..",
            ".#########.", "###########", "###########", "###########", ".#########.", "..#######..",
            "...#####...", "....###....", "..#######.."],
    'person': ["...###...", "..#####..", "..#####..", "...###...", "....#....", "..#####..", ".#######.",
               "#.#####.#", "#.#####.#", "..#####..", "..#####..", "..##.##..", "..##.##..", ".##...##.",
               ".#.....#.", "##.....##"],
    'person2': ["...###...", "..#####..", "..#####..", "...###...", "....#....", "..#####..", ".#######.",
                "#.#####.#", "#.#####.#", "..#####..", "..#####..", "...###...", "...###...", "...##....",
                "...##....", "...###..."],
}
PUPC = {'horse': (168, 112, 64), 'bird': (236, 236, 244), 'jug': (226, 124, 58), 'person': (96, 150, 214)}


def spr_size(name):
    rows = SPR[name]
    return len(rows[0]), len(rows)


class Cv:
    """draw in WORLD coordinates onto a crop image whose top-left is world (x0, y0)."""

    def __init__(self, img, x0, y0):
        self.img, self.x0, self.y0 = img, x0, y0
        self.d = ImageDraw.Draw(img)

    def P(self, x, y):
        return (R(x - self.x0), R(y - self.y0))

    def rect(self, x0, y0, x1, y1, fill, outline=None):
        a, c = self.P(min(x0, x1), min(y0, y1)), self.P(max(x0, x1), max(y0, y1))
        self.d.rectangle([a[0], a[1], c[0], c[1]], fill=fill, outline=outline)

    def ell(self, x0, y0, x1, y1, fill, outline=None):
        a, c = self.P(min(x0, x1), min(y0, y1)), self.P(max(x0, x1), max(y0, y1))
        self.d.ellipse([a[0], a[1], c[0], c[1]], fill=fill, outline=outline)

    def poly(self, pts, fill, outline=None):
        self.d.polygon([self.P(x, y) for x, y in pts], fill=fill, outline=outline)

    def line(self, pts, fill, width=1):
        self.d.line([self.P(x, y) for x, y in pts], fill=fill, width=width)

    def pt(self, x, y, fill):
        self.d.point(self.P(x, y), fill=fill)

    def sprite(self, name, x, y, col, scale=1, flip=False):
        rows = SPR[name]
        w = len(rows[0])
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == '#':
                    cc = (w - 1 - c) if flip else c
                    self.rect(x + cc * scale, y + r * scale, x + cc * scale + scale - 1, y + r * scale + scale - 1, col)


# ======================= THE STATIC WORLD =======================
WX0, WX1, WY0, WY1 = -300, 420, -560, 840
WW, WH = WX1 - WX0, WY1 - WY0


def _nb(m):
    o = np.zeros_like(m)
    o[1:] |= m[:-1]
    o[:-1] |= m[1:]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    return o


def ceil_y(x):
    return 300 + 70 * (x / 185.0) ** 2 + 5 * np.sin(x * 0.21) + 4 * np.sin(x * 0.53 + 1)


STALAC = ((-150, 18), (-96, 14), (-40, 24), (10, 16), (64, 22), (120, 15), (160, 12))
random.seed(5)
CRYSTALS = []
FLOWERS = []


def build_world():
    X, Y = np.meshgrid(np.arange(WX0, WX1, dtype=float), np.arange(WY0, WY1, dtype=float))
    G = -150.0 * np.exp(-((X + 100) / 115.0) ** 2)
    bay = np.tile(B4, (WH // 4 + 1, WW // 4 + 1))[:WH, :WW]
    rnd = np.random.default_rng(3)
    sky = Y < G
    depth = Y - G
    side = 185 + 5 * np.sin(Y * 0.23) + 3 * np.sin(Y * 0.61)
    ramp = FLOOR - np.clip(X - PATH[0][0], 0, None) * (PATH[0][1] - PATH[1][1]) / (PATH[1][0] - PATH[0][0])
    chamber = (np.abs(X) < side) & (Y >= ceil_y(X)) & (Y < ramp)
    for sx, ln in STALAC:
        c0 = float(ceil_y(np.array(sx, dtype=float)))
        m = (Y >= c0 - 3) & (Y < c0 + ln) & (np.abs(X - sx) < 4.5 * (1 - (Y - c0) / ln))
        chamber &= ~m
    tun = np.zeros_like(sky)
    for i in range(len(PATH) - 1):
        (x0, y0), (x1, y1) = PATH[i], PATH[i + 1]
        y0 -= TUN_UP
        y1 -= TUN_UP
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        tun |= d < TUN_R + 1.5 * np.sin(X * 0.3 + Y * 0.2)
    cave = (chamber | tun) & ~sky
    pond_d = 18 * np.sqrt(np.clip(1 - ((X - 148) / 28.0) ** 2, 0, 1))
    pond = (X > POND[0]) & (X < POND[1]) & (Y >= G) & (Y < G + pond_d) & ~cave
    earth = ~sky & ~cave & ~pond
    img = np.zeros((WH, WW, 3))
    # ---- sky: banded gradient, far mountains, near hills, clouds
    t = np.clip((Y - WY0) / (-WY0), 0, 1)
    SKYC = np.array([(52, 104, 220), (66, 126, 232), (84, 148, 240), (104, 170, 248), (126, 190, 252),
                     (146, 206, 255), (168, 222, 255)], dtype=float)
    idx = np.clip(np.floor(t * 6 + 0.5), 0, 6).astype(int)
    img[:] = SKYC[idx]
    far = sky & (Y > -95 + 45 * np.abs(np.sin(X * 0.011 + 0.5)) + 10 * np.sin(X * 0.05))
    img[far] = (150, 170, 232)
    img[far & (Y < -88 + 45 * np.abs(np.sin(X * 0.011 + 0.5)) + 10 * np.sin(X * 0.05))] = (226, 236, 255)
    near = sky & (Y > -36 - 16 * np.sin(X * 0.017 + 1.2) - 7 * np.sin(X * 0.05)) & (X > 30)
    img[near] = (112, 198, 146)
    for (cx, cy, s) in ((-190, -300, 1.0), (30, -470, 1.2), (118, -175, 0.8), (340, -215, 1.1), (-40, -250, 0.7)):
        m = np.zeros_like(sky)
        for bx, by, r in ((-18, 0, 12), (-6, -6, 14), (8, -4, 13), (20, 1, 10), (0, 4, 12)):
            m |= (X - (cx + bx * s)) ** 2 + (Y - (cy + by * s)) ** 2 < (r * s) ** 2
        m &= (Y < cy + 9 * s) & sky
        img[m] = (252, 252, 255)
        img[m & (Y > cy + 3 * s)] = (214, 228, 250)
    # ---- earth: grass, dirt, rock layers (a cut-away diagram)
    dd = depth + 6 * np.sin(X * 0.05) + 4 * np.sin(X * 0.13 + 2)
    E = np.zeros_like(img)
    E[:] = (70, 60, 96)
    E[dd < 300] = (96, 80, 104)
    E[dd < 130] = (112, 70, 50)
    E[dd < 46] = (138, 90, 56)
    E[depth < 4] = (78, 170, 64)
    E[depth < 1.6] = (140, 222, 92)
    sp = rnd.random(X.shape)
    E[sp < 0.012] *= 0.85
    gem = (sp > 0.9997) & (dd > 300)
    E[gem] = (110, 236, 220)
    img[earth] = E[earth]
    img[earth & _nb(cave)] = (30, 22, 40)
    # chamber floor
    fl = earth & (Y >= ramp) & (Y < ramp + 5) & (X > -186) & (X < 205)
    img[fl] = (104, 82, 74)
    img[fl & (Y < ramp + 1.2)] = (138, 110, 96)
    # ---- cave back wall
    n1 = np.sin(X * 0.07 + np.sin(Y * 0.05) * 2) + np.sin(Y * 0.09 + X * 0.02)
    C = np.where((n1 > 0.6)[..., None], np.array((72, 64, 110.0)), np.array((56, 48, 90.0)))
    C[np.abs(np.sin(X * 0.045 + Y * 0.11 + np.sin(Y * 0.03) * 3)) < 0.055] = (46, 40, 74)
    # the patch of wall the prisoners stare at: smooth warm sandstone (the 'screen' for the shadows)
    zone = (np.maximum(np.abs(X + 150) / 40.0, np.abs(Y - 428) / 80.0)) < 1.0
    WARM = np.array([(150, 104, 86), (174, 124, 98), (196, 146, 112)], dtype=float)
    wq = np.clip(np.floor((n1 + 2.0) / 4.0 * 3), 0, 2).astype(int)
    C[zone] = WARM[wq][zone]
    ne = earth.copy()
    for _ in range(4):
        ne = ne | _nb(ne)
    C[ne] = C[ne] * 0.72
    img[cave] = C[cave]
    # ---- pond
    img[pond] = WATER
    img[pond & (Y > G + pond_d * 0.55)] = (48, 122, 204)
    img[pond & (Y < G + 1.6)] = (160, 216, 255)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    cv = Cv(im, WX0, WY0)
    # grass tufts, roots
    r_ = random.Random(9)
    for _ in range(140):
        x = r_.uniform(WX0 + 4, WX1 - 4)
        if POND[0] - 2 < x < POND[1] + 2:
            continue
        g = ground(x)
        if 52 < x < 90:
            continue
        for k in range(r_.randint(1, 3)):
            cv.pt(x + k, g - 1 - (k % 2), (60, 150, 60) if k % 2 else (100, 200, 80))
    for _ in range(26):
        x = r_.uniform(-280, 400)
        g = ground(x)
        pts = [(x, g + 3)]
        for k in range(r_.randint(3, 6)):
            pts.append((pts[-1][0] + r_.uniform(-3, 3), pts[-1][1] + r_.uniform(3, 6)))
        cv.line(pts, (96, 60, 40))
    # stones arching over the mouth
    for k in range(9):
        ang = math.pi * (1.0 + k / 8)
        x = 76 + math.cos(ang) * 24
        y = -20 + math.sin(ang) * 24
        cv.ell(x - 5, y - 4, x + 5, y + 4, (132, 124, 146), OUT)
        cv.pt(x - 2, y - 2, (176, 170, 190))
    # prisoners' log
    cv.rect(-152, 548, -64, 560, (120, 76, 48), OUT)
    cv.line([(-151, 549), (-65, 549)], (156, 104, 64))
    cv.line([(-151, 555), (-65, 555)], (100, 62, 40))
    cv.ell(-156, 548, -147, 560, (170, 124, 80), OUT)
    cv.ell(-153, 551, -150, 557, None, (130, 90, 56))
    # chain rings in the floor
    for px in PRISONERS:
        cv.ell(px - 16, 557, px - 12, 561, None, (150, 156, 180))
    # the low wall
    cv.rect(-42, LOWWALL[2], -30, FLOOR, (124, 114, 136), OUT)
    for k, yy in enumerate(range(LOWWALL[2] + 6, FLOOR, 6)):
        cv.line([(-41, yy), (-31, yy)], (90, 82, 104))
        xx = -36 if k % 2 else -39
        cv.line([(xx, yy - 6), (xx, yy)], (90, 82, 104))
    cv.line([(-41, LOWWALL[2] + 1), (-31, LOWWALL[2] + 1)], (164, 156, 178))
    # fire pit stones
    for k in range(6):
        x = FIRE[0] - 15 + k * 6
        cv.ell(x - 4, FIRE[1] - 3, x + 4, FIRE[1] + 4, (110, 104, 124), OUT)
    # crystals in the cave wall (colour!)
    r_ = random.Random(21)
    cols = [((90, 232, 220), (220, 255, 250)), ((232, 104, 214), (255, 210, 250)), ((250, 200, 80), (255, 246, 200))]
    while len(CRYSTALS) < 16:
        x, y = r_.uniform(-180, 185), r_.uniform(300, 552)
        ix, iy = int(x - WX0), int(y - WY0)
        if not cave[iy, ix] or not ne[iy, ix] or (-160 < x < 100 and y > 500):
            continue
        CRYSTALS.append((x, y))
        a, c = cols[len(CRYSTALS) % 3]
        for dx in (-3, 0, 3):
            hgt = 7 if dx == 0 else 4
            cv.poly([(x + dx - 2, y), (x + dx, y - hgt), (x + dx + 2, y)], a, OUT)
        cv.pt(x, y - 4, c)
    # flowers (drawn live so they can bounce)
    r_ = random.Random(33)
    fcols = [(240, 70, 90), (255, 214, 64), (250, 140, 210), (160, 110, 250), (255, 250, 250), (255, 150, 60)]
    x = 74.0
    while x < 410:
        if not (POND[0] - 4 < x < POND[1] + 4) and abs(x - TREE_X) > 8 and abs(x - 112) > 5:
            FLOWERS.append((x, r_.choice(fcols), r_.randint(4, 8), 1 + len(FLOWERS) % 7))
        x += r_.uniform(7, 13)
    arr = np.array(im)
    return arr, cave, sky | pond, pond


WORLD, M_CAVE, M_SKY, M_POND = build_world()


# ======================= THEIR VIEW: the wall up close (180x320 art, x2) =======================
TVW, TVH = 180, 320
TV_HEADS = [42, 92, 142]


def build_tv():
    X, Y = np.meshgrid(np.arange(TVW, dtype=float), np.arange(TVH, dtype=float))
    bay = np.tile(B4, (TVH // 4, TVW // 4))
    n = np.sin(X * 0.11 + np.sin(Y * 0.07) * 2) + np.sin(Y * 0.13 + X * 0.05) + 0.5 * np.sin(X * 0.31 + Y * 0.27)
    q = np.clip(np.floor((n + 2.5) / 5.0 * 3), 0, 2).astype(int)
    pal = np.array([(150, 104, 86), (174, 124, 98), (196, 146, 112)], dtype=float)
    img = pal[q]
    img[np.abs(np.sin(X * 0.05 + Y * 0.09 + np.sin(Y * 0.04) * 3)) < 0.07] = (128, 88, 72)
    gnd = Y > 226
    img[gnd] = (112, 78, 58)
    img[(Y > 226) & (Y < 228)] = (84, 58, 46)
    return img, X, Y, bay


TV_BASE, TV_X, TV_Y, TV_BAY = build_tv()


def tv_head(ci):
    """the back of one prisoner's head as we sit behind them: textured hair, ears, neck."""
    ch = CHARS[ci]
    skin, hair, style = lighten(ch['skin'], 0.08), ch['hair'], ch['style']
    Wd, Hd = 40, 66
    a = np.zeros((Hd, Wd, 4), dtype=np.uint8)
    cx, cy = 19.5, 23.0
    for y in range(Hd):
        for x in range(Wd):
            u, v = (x - cx) / 14.0, (y - cy) / 18.0
            ang = math.atan2(v, u)
            rr = math.hypot(u, v)
            headm = rr <= 1.0
            ear = ((x - 5.5) / 2.6) ** 2 + ((y - 25) / 6) ** 2 <= 1 or ((x - 33.5) / 2.6) ** 2 + ((y - 25) / 6) ** 2 <= 1
            neck = 13 <= x <= 26 and 34 <= y <= 52
            col = None
            if neck or ear:
                col = darken(skin, 0.86) if neck and y < 40 else skin
                if ear and (x in (5, 33)) and 22 <= y <= 28:
                    col = darken(skin, 0.75)
            if style == 'messy':
                bump = 1.0 + (0.1 * max(0.0, math.sin(ang * 11 + 1.3)) if v < 0.2 else 0)
                if rr <= bump and not (v > 0.75 and abs(u) < 0.45):
                    dark = (x * 2 + (y * 3) // 4) % 5 == 0 or (x + y // 3) % 7 == 0
                    hi = v < -0.35 and u < 0.2 and (x - y // 2) % 4 == 0
                    col = darken(hair, 0.66) if dark else lighten(hair, 0.32) if hi else hair
            elif style == 'receding':
                if headm:
                    if 0.1 + 0.2 * abs(u) < v < 0.78:
                        dark = (x + y // 4) % 3 == 0
                        col = darken(hair, 0.6) if dark else darken(hair, 0.8)
                    elif v >= 0.78:
                        col = darken(skin, 0.9)
                    else:
                        col = lighten(skin, 0.28) if (u + 0.35) ** 2 + (v + 0.5) ** 2 < 0.06 else skin
                        if rr > 0.86:
                            col = darken(skin, 0.86)
            elif style == 'long':
                flow = (rr <= 1.04) or (5 <= x <= 34 and 23 <= y <= 50 - abs(x - cx) * 0.25)
                braid = abs(x - cx) <= 3.5 and 40 <= y <= 64
                if flow or braid:
                    if braid and not flow:
                        k = ((y - 40) // 3) % 2
                        col = darken(hair, 0.7) if (x - cx) * (1 if k else -1) > 0.5 else lighten(hair, 0.22)
                        if (y - 40) % 3 == 0:
                            col = darken(hair, 0.55)
                        if y >= 62:
                            col = (196, 160, 104)
                    else:
                        dark = (int(x + 0.18 * (y - cy) * (1 if x > cx else -1)) % 3 == 0)
                        hi = -0.62 < v < -0.4 and x % 3 == 1
                        col = darken(hair, 0.62) if dark else lighten(hair, 0.28) if hi else hair
            if col is not None:
                a[y, x, :3] = col
                a[y, x, 3] = 255
    al = a[..., 3] > 0
    edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    a[edge, :3] = OUT
    return Image.fromarray(a, 'RGBA')


TV_HEAD_IMG = []


def fire_flick(b):
    t = b * SPB
    f = 1.0 + 0.07 * math.sin(t * 23) + 0.05 * math.sin(t * 37 + 1)
    if 4.0 <= b < 52.0:
        f += 0.13 * math.exp(-6 * ((b * 3) % 1.0))          # the fire breathes with the triplets
    if 28.0 <= b < 30.0:
        f += 0.6 * math.exp(-3 * (b - 28.0))
    return f


def render_tv(b):
    """the wall the prisoners stare at; shadows parade across it on the beat."""
    fl = fire_flick(b)
    I = 0.26 + 1.15 * fl * np.exp(-((TV_X - 90) ** 2 / (2 * 82.0 ** 2) + (TV_Y - 130) ** 2 / (2 * 96.0 ** 2)))
    I = np.floor(I * 6 + 0.5) / 6.0
    mask = Image.new('L', (TVW, TVH), 0)
    md = ImageDraw.Draw(mask)
    for p in PARADE:
        kind, b0, b1, x0, x1, y, st = p
        if not (b0 <= b < b1):
            continue
        x, k = parade_x(p, b)
        name = kind + ('2' if k % 2 and kind + '2' in SPR else '')
        if kind == 'jug':
            y += -3 * math.exp(-5 * ((b - b0) % 1.0))
        flip = x1 < x0
        rows = SPR[name]
        w = len(rows[0])
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == '#':
                    cc = (w - 1 - c) if flip else c
                    md.rectangle([R(x + cc * 3), R(y + r * 3), R(x + cc * 3) + 2, R(y + r * 3) + 2], fill=255)
    # outside the parade: the shadows of whatever puppets are raised in the cave
    for (j, name) in (puppets_at(b) if not 15.0 <= b < 27.0 else []):
        x = (18 if j == 0 else 104) + 4 * math.sin(b * 0.6 + j * 2)
        y = (64 if j == 0 else 86) + puppet_bob(b, j) * 3
        rows = SPR[name]
        w = len(rows[0])
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch == '#':
                    cc = w - 1 - c
                    md.rectangle([R(x + cc * 3), R(y + r * 3), R(x + cc * 3) + 2, R(y + r * 3) + 2], fill=255)
    # the prisoners' own head shadows
    look = 0.0
    for p in PARADE:
        if p[1] <= b < p[2]:
            look = (parade_x(p, b)[0] - 70) / 140.0
    for i, hx in enumerate(TV_HEADS):
        sx = hx + 6 * look * 0.3
        md.ellipse([R(sx - 15), 186, R(sx + 15), 218], fill=255)
        md.ellipse([R(sx - 30), 210, R(sx + 30), 250], fill=255)
    m = np.asarray(mask, dtype=float) / 255.0
    m[TV_Y > 226] = 0
    lit = I * (1 - 0.68 * m)
    tint = np.stack([lit * 1.0, lit * 0.84, lit * 0.66], axis=-1)
    arr = np.clip(TV_BASE * tint, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, 'RGB')
    d = ImageDraw.Draw(img)
    # the prisoners, seen from behind (lit warm by the fire behind us)
    for i, hx in enumerate(TV_HEADS):
        jig = 1 if any(n == 'clink' and 0 <= b - eb < 0.3 and k['j'] % 3 == i for (eb, n, k) in EVENTS) else 0
        hx = hx + R(look * 3)
        tun = CHARS[i]['tunic']
        d.ellipse([hx - 32, 268 + jig, hx + 32, 352], fill=tun, outline=OUT)
        d.ellipse([hx - 26, 272 + jig, hx + 10, 300], fill=lighten(tun, 0.22))
        d.line([(hx + 14, 280 + jig), (hx + 20, 320)], fill=darken(tun, 0.8), width=2)
        d.line([(hx - 10, 284 + jig), (hx - 14, 320)], fill=darken(tun, 0.86), width=1)
        if not TV_HEAD_IMG:
            TV_HEAD_IMG.extend(tv_head(q) for q in range(3))
        hi = TV_HEAD_IMG[i]
        img.paste(hi, (hx - 20, 222 + jig), hi)
    # the chain that holds them in place
    glint = any(n == 'clink' and 0 <= b - eb < 0.15 for (eb, n, k) in EVENTS)
    for x in range(-4, TVW + 4, 6):
        y = 282 + 4 * math.sin(x * 0.07) ** 2
        col = (250, 250, 255) if glint and (x // 6) % 3 == int(b) % 3 else (176, 182, 206)
        d.ellipse([x, R(y), x + 6, R(y) + 4], outline=OUT)
        d.ellipse([x + 1, R(y) + 1, x + 5, R(y) + 3], outline=col)
    return img


# ======================= CAMERA =======================
CAM = [
    (0.0, (62, -40, 1.3)), (2.0, (62, -40, 1.3)),
    (2.9, (60, -6, 3.0)), (3.1, (60, 6, 3.0)),
    (4.4, (0, 440, 1.0)), (5.75, (0, 440, 1.0)),
    (6.75, (-104, 502, 2.1)), (9.49, (-106, 502, 2.25)),
    (9.5, (-110, 530, 3.4)), (12.0, (-112, 528, 3.65)),
    (14.75, (-150, 428, 3.4)), (19.99, (-150, 428, 3.4)),
    (20.0, (-106, 530, 3.5)), (21.99, (-108, 528, 3.75)),
    (22.0, (-150, 428, 3.4)), (27.25, (-150, 428, 3.4)),
    (29.0, (-26, 476, 1.55)), (32.0, (-24, 476, 1.6)),
    (32.6, (-20, 490, 1.8)), (36.0, (-20, 490, 1.8)),
    (52.0, (72, -34, 2.2)), (53.5, (72, -34, 2.2)),
    (55.5, (170, -58, 1.25)), (59.0, (166, -56, 1.38)),
    (60.0, (192, -268, 1.12)), (64.0, (194, -264, 1.12)),
    (64.75, (82, -30, 1.8)),
    (65.75, (-70, 490, 1.9)), (67.99, (-72, 492, 2.0)),
    (68.0, (-114, 524, 2.7)), (69.99, (-116, 522, 2.9)),
    (70.0, (-58, 518, 2.6)), (71.75, (-60, 516, 2.8)),
    (72.75, (40, 60, 0.56)), (76.0, (40, 60, 0.56)),
    (78.5, (62, -40, 1.3)), (80.5, (62, -40, 1.3)),
]


def cam_key(b):
    for j in range(len(CAM) - 1):
        b0, a = CAM[j]
        b1, c = CAM[j + 1]
        if b0 <= b < b1:
            k = ease(seg(b, b0, b1))
            if b0 in (3.1, 64.75):              # the dives: fast in the middle
                k = 0.5 - 0.5 * math.cos(math.pi * seg(b, b0, b1))
            return tuple(lerp(a[q], c[q], k) for q in range(3))
    return CAM[-1][1]


def cam_follow(b):
    xs, ys = [], []
    for k in range(6):
        h = hero(b - 0.12 * k)
        xs.append(h['x'])
        ys.append(h['y'])
    hx, hy = sum(xs) / 6, sum(ys) / 6
    w = ease(seg(b, 40.0, 41.5))
    cx = 0.6 * hx + 0.4 * lerp(20, 140, w)
    cy = lerp(484, hy - 80, w)
    if b >= 46.0:            # cut in tighter as the light grows
        return cx, cy + 10, 2.25 + 0.15 * seg(b, 46.0, 51.75)
    return cx, cy, lerp(1.6, 1.75, w)


def camera(b):
    cx, cy, z = cam_key(b)
    if 36.0 <= b < 52.0:
        w = ease(seg(b, 36.0, 37.2)) * (1 - seg(b, 51.75, 51.99))
        fx, fy, fz = cam_follow(min(b, 51.74))
        cx, cy, z = lerp(cx, fx, w), lerp(cy, fy, w), lerp(z, fz, w)
    cx += 1.0 * math.sin(b * 0.7)
    cy += 0.8 * math.sin(b * 1.1 + 1)
    for hb, amt in ((52.0, 0.08), (56.0, 0.06), (60.0, 0.10), (32.0, 0.06)):
        if hb <= b < hb + 1:
            z *= 1 + amt * math.exp(-5 * (b - hb))
    hw, hh = SCX / z, SCY / z
    cx = max(WX0 + hw + 2, min(WX1 - hw - 3, cx))
    cy = max(WY0 + hh + 2, min(WY1 - hh - 3, cy))
    sx = sy = 0.0
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if b - eb > 0.8:
            continue
        amp = {'snap': 3.0, 'finale': 3.5, 'blind': 2.5, 'reveal': 1.5}.get(n)
        if n == 'step':
            amp = 0.6 + 1.6 * seg(eb, 40, 51.5)
        if n == 'bloom_pop':
            amp = 1.2
        if amp:
            dec = math.exp(-6 * (b - eb))
            sx += amp * dec * math.sin((b - eb) * 70)
            sy += amp * dec * math.cos((b - eb) * 55)
    return cx, cy, z, sx, sy


class View:
    def __init__(self, cam):
        self.cx, self.cy, self.z, self.sx, self.sy = cam

    def p(self, x, y):
        return (SCX + (x - self.cx) * self.z + self.sx, SCY + (y - self.cy) * self.z + self.sy)


# ======================= CHARACTERS =======================
# three real-looking people, each with something of their own
CHARS = [
    dict(skin=(120, 80, 56), hair=(206, 204, 198), style='receding', beard='full', beardc=(220, 218, 212),
         brow=(220, 218, 212), tunic=(70, 128, 118), wrinkles=True),                     # older man, grey beard
    dict(skin=(206, 156, 112), hair=(54, 34, 30), style='long', beard=None, brow=(54, 34, 30),
         tunic=(196, 150, 62), mole=True),                                              # woman, long braid
    dict(skin=(242, 200, 166), hair=(176, 80, 36), style='messy', beard='stubble', beardc=(176, 106, 70),
         brow=(150, 64, 30), tunic=(214, 86, 50), freckles=True),                        # him: freckles, messy red hair
]
S = 1.5           # body scale (world units per old unit)
_HEAD = {}


def head_pixels(ci, look):
    """side-view head, facing +u. Built once per (character, look) and cached."""
    key = (ci, look)
    if key in _HEAD:
        return _HEAD[key]
    ch = CHARS[ci]
    skin, hair, style = ch['skin'], ch['hair'], ch['style']
    kind = {}
    for iv in range(-10, 13):
        for iu in range(-8, 9):
            u, v = float(iu), float(iv)
            skull = (u / 5.3) ** 2 + ((v + 0.6) / 6.1) ** 2 <= 1.0
            jaw = (-1.5 <= u <= 4.6) and (0 <= v <= 5.6 - max(0.0, u - 2.6) * 1.1)
            nose = (4.5 <= u <= 6.4) and (-0.6 <= v <= 1.6) and (u - 4.5 <= 1.7 - abs(v - 0.5) * 0.9)
            big = (u / 6.0) ** 2 + ((v + 0.9) / 6.7) ** 2 <= 1.0
            inhead = skull or jaw or nose
            h = False
            if style == 'messy':
                h = big and not nose and (v < -2.4 + (0.8 if (iu * 7 + 3) % 3 == 0 else 0) or (u < -1.6 and v < 2.6))
                h = h or (iv == -8 and iu in (-3, 0, 3)) or (iv == -9 and iu in (-2, 1)) or (iv == -2 and iu in (2, 3))
            elif style == 'receding':
                h = skull and u < -1.0 and -3.2 < v < 2.8
            elif style == 'long':
                h = (big and not nose and (v < -2.0 or u < -1.4)) or (-5 <= u <= -1 and 0 <= v <= 11 and u >= -5 + max(0.0, v - 6) * 0.4)
            if ch.get('beard') == 'full' and not h:
                if (inhead and v >= 1.5 and u >= -1.2 and not nose) or (iv == 6 and -1 <= iu <= 3):
                    kind[(iu, iv)] = 'beard'
                    continue
            if h:
                kind[(iu, iv)] = 'hair'
            elif inhead:
                kind[(iu, iv)] = 'skin'
    px = {}
    for (iu, iv), k in kind.items():
        u, v = iu, iv
        edge = any((iu + a, iv + c) not in kind for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            px[(iu, iv)] = OUT
            continue
        if k == 'hair':
            if style == 'long':
                dark = (iu * 2 + iv // 3) % 3 == 0
            elif style == 'receding':
                dark = (iu + iv) % 3 == 0
            else:
                dark = (iu + 2 * iv) % 4 == 0
            hi = v < -3 and (iu + iv) % 4 == 2
            px[(iu, iv)] = darken(hair, 0.68) if dark else lighten(hair, 0.3) if hi else hair
        elif k == 'beard':
            px[(iu, iv)] = darken(ch['beardc'], 0.8) if (iu + iv) % 3 == 0 else ch['beardc']
        else:
            c = skin
            if u < -1.2 or v > 3.8:
                c = darken(skin, 0.82)
            elif u >= 2 and -4 <= v <= 0:
                c = lighten(skin, 0.16)
            if ch.get('beard') == 'stubble' and v >= 3 and u >= 0 and (iu + iv) % 3 == 0:
                c = tuple((a + b2) // 2 for a, b2 in zip(skin, ch['beardc']))
            px[(iu, iv)] = c
    # features
    ev = {'up': -2, 'down': 0}.get(look, -1)

    def setp(iu, iv, c):
        if (iu, iv) in px and px[(iu, iv)] != OUT:
            px[(iu, iv)] = c
    if look == 'squint':
        setp(3, ev, OUT)
        setp(4, ev, OUT)
    else:
        setp(3, ev, (238, 234, 224))
        setp(4, ev, (28, 22, 30))
    setp(3, ev - 2, ch['brow'])
    setp(4, ev - 2, ch['brow'])
    if ci == 0:
        setp(2, ev - 2, ch['brow'])
    if style != 'long':
        for e in ((-1, 0), (-1, 1), (0, 1)):
            setp(e[0], e[1], darken(skin, 0.72))
    setp(5, 1, darken(skin, 0.7))
    setp(4, 3, (150, 74, 64))
    if ci == 0:
        setp(3, 3, (120, 70, 60))
    if ch.get('freckles'):
        for e in ((2, 0), (4, 1), (1, 1)):
            setp(e[0], e[1], (214, 140, 104))
    if ch.get('wrinkles'):
        for e in ((2, -4), (3, -4), (2, -1)):
            setp(e[0], e[1], darken(skin, 0.75))
    if ch.get('mole'):
        setp(2, 2, (96, 52, 40))
    out = list(px.items())
    _HEAD[key] = out
    return out


def draw_head(cv, x, y, face, ci, look=''):
    for (iu, iv), c in head_pixels(ci, look):
        cv.pt(x + iu * face, y + iv, c)


def draw_person(cv, x, y, face, pose, ph, ci, jig=0):
    """bigger, shaded body (tunic, rope belt, sandals) + a detailed head."""
    ch = CHARS[ci]
    skin, tunic = ch['skin'], ch['tunic']
    s = math.sin(ph * 2 * math.pi)
    c = math.cos(ph * 2 * math.pi)
    lean = 2.2 if pose == 'climb' else 0.0
    y = y + jig

    def P(u, v):
        return (x + u * face * S, y + v * S)

    def limb(pts, col, w=3):
        q = [P(u, v) for u, v in pts]
        cv.line(q, OUT, w + 2)
        cv.line(q, col, w)

    def foot(u, v):
        fx, fy = P(u, v)
        cv.rect(fx - 1 + face, fy - 1, fx + 2 * face, fy, (70, 44, 30))

    hip = -8 if pose == 'sit' else -9
    leg = skin
    # legs
    if pose == 'sit':
        limb([(-0.5, hip), (5.5, hip - 1), (6.5, 0)], darken(leg, 0.8))
        limb([(0.5, hip), (6.5, hip - 1), (7.5, 0)], leg)
        foot(7.5, 0)
    elif pose in ('walk', 'climb') or (pose == 'grope' and ph > 0):
        lift = 2.6 if pose == 'climb' else 1.6
        for sg, col in ((-1, darken(leg, 0.8)), (1, leg)):
            fu = 3.4 * s * sg
            fv = -lift * max(0.0, c * sg)
            limb([(0, hip), (fu * 0.5 + 1.0, (hip + fv) / 2 - 0.6), (fu, fv)], col)
            foot(fu, fv)
    else:
        limb([(-0.5, hip), (-0.9, -4), (-1.3, 0)], darken(leg, 0.8))
        limb([(0.5, hip), (0.9, -4), (1.3, 0)], leg)
        foot(-1.3, 0)
        foot(1.3, 0)
    sh = (lean * 0.8, -16)
    # arms (targets per pose): (elbow, hand)
    if pose == 'sit':
        back = ((2, -12), (5, -10))
        front = ((2.5, -12), (5.5, -10))
    elif pose in ('walk', 'climb'):
        back = ((-1.5 * s + lean, -12.5), (-2.8 * s + lean, -9.5))
        front = ((1.5 * s + lean + 0.5, -12.5), (2.8 * s + lean + (2.5 if pose == 'climb' else 0), -10 - (3 if pose == 'climb' else 0)))
    elif pose == 'squint':
        back = ((-0.8, -12.5), (-0.6, -9))
        front = ((3.2, -15), (2.6, -21.0))
    elif pose == 'grope':
        back = ((2.2, -14.5), (5.6, -15.5))
        front = ((2.6, -14), (6.2, -14.5))
    elif pose == 'arms_up':
        back = ((-2.6, -20.5), (-3.6, -26.5))
        front = ((2.6, -20.5), (3.6, -26.5))
    else:
        back = ((-0.8, -12.5), (-0.6, -9))
        front = ((0.9, -12.5), (0.8, -9))
    limb([sh, back[0]], darken(tunic, 0.75))
    limb([back[0], back[1]], darken(skin, 0.8))
    # torso: tunic with a shaded back, lit front, a fold and a rope belt
    hem = hip + 2
    if pose == 'sit':
        tor = [(-3, -17), (3, -17), (3.5, -7), (-3.5, -7)]
    else:
        tor = [(lean - 3, -17), (lean + 3, -17), (4, hem), (-4, hem)]
    cv.poly([P(u, v) for u, v in tor], tunic, OUT)
    cv.line([P(lean - 2.2, -16.3), P(-3.0, hem - 0.8)], darken(tunic, 0.78), 2)
    cv.line([P(lean + 1.9, -16.3), P(2.6, hem - 0.8)], lighten(tunic, 0.22), 1)
    cv.line([P(lean + 0.2, -12), P(1.2, hem - 0.8)], darken(tunic, 0.85), 1)
    cv.line([P(-3.1, hip), P(3.1, hip)], (196, 160, 104), 2)
    # neck + head
    hu, hv = lean * 1.2, 0.0
    look = ''
    if pose == 'look_down':
        hu, hv, look = 1.0, 1.0, 'down'
    elif pose in ('look_up', 'arms_up'):
        hu, look = -0.5, 'up'
    elif pose == 'squint':
        look = 'squint'
    nx, ny = P(hu, -17.5)
    cv.rect(nx - 2, ny - 2, nx + 2, ny + 1, darken(skin, 0.85))
    hx, hy = P(hu + 0.4, -22.2 + hv)
    draw_head(cv, R(hx), R(hy), face, ci, look)
    limb([sh, front[0]], tunic)
    limb([front[0], front[1]], skin)


def draw_chain(cv, x0, y0, x1, y1, glint=False, sag=4):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 1.5))
    for k in range(n + 1):
        t = k / n
        x = lerp(x0, x1, t)
        y = lerp(y0, y1, t) + sag * 4 * t * (1 - t)
        col = (250, 250, 255) if glint and k % 3 == 0 else (172, 178, 204) if k % 2 == 0 else (92, 96, 124)
        cv.pt(x, y, col)


def puppets_at(b):
    """(puppeteer index, puppet) raised right now in the cave."""
    if b < 15.0:
        return [(0, 'horse'), (1, 'bird')]
    if b >= 27.0:
        return [(0, 'horse'), (1, 'jug')]
    act = [p[0] for p in PARADE if p[1] <= b < p[2]]
    return [(j, k) for j, k in enumerate(act[:2])]


def puppet_bob(b, i):
    return -3.0 * math.exp(-5 * ((b + 0.5 * i) % 1.0))


def draw_puppeteer(cv, i, b, lit):
    x, y = PUPPETEERS[i], FLOOR
    robe = [(92, 64, 140), (120, 56, 110)][i] if lit else (30, 24, 40)

    def Q(u, v):
        return (x + u * S, y + v * S)
    cv.poly([Q(-6, 0), Q(6, 0), Q(5, -10), Q(2, -17), Q(-3, -17), Q(-6, -9)], robe, OUT)
    cv.poly([Q(-3, -17), Q(2, -17), Q(3, -12), Q(-4, -12)], darken(robe, 0.6))
    cv.line([Q(3.5, -2), Q(2, -15)], darken(robe, 0.78), 1)
    hx_, hy_ = Q(-0.5, -20)
    cv.ell(hx_ - 5, hy_ - 5, hx_ + 5, hy_ + 5, robe, OUT)
    cv.ell(hx_ - 4, hy_ - 2, hx_ + 1, hy_ + 3, (54, 36, 40) if lit else (20, 16, 26))
    if lit:
        cv.pt(hx_ - 3, hy_, (240, 200, 150))
    bob = puppet_bob(b, i)
    hand = Q(-3, -22 + bob * 0.5)
    cv.line([Q(2, -12), hand], OUT, 4)
    cv.line([Q(2, -12), hand], (210, 150, 110) if lit else (40, 30, 40), 2)
    for (j, name) in puppets_at(b):
        if j != i:
            continue
        top = y - 64 + bob
        cv.line([hand, (hand[0], top + 2)], (130, 90, 56) if lit else (36, 28, 36), 1)
        x = hand[0] + 3
        w, h = spr_size(name)
        col = PUPC[name] if lit else (40, 32, 46)
        sx_, sy_ = R(x - 3 - w), R(top - 2 * h + 2)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cv.sprite(name, sx_ + ox, sy_ + oy, OUT, scale=2, flip=True)
        cv.sprite(name, sx_, sy_, col, scale=2, flip=True)


def draw_fire(cv, b, x, y, size=1.0):
    t = b * SPB
    fl = fire_flick(b)
    for col, k in (((226, 70, 36), 1.0), ((252, 148, 44), 0.74), ((255, 222, 90), 0.48), ((255, 250, 220), 0.24)):
        w = 11 * size * (0.55 + 0.45 * k)
        pts = [(x - w, y)]
        n = 4
        for j in range(n):
            u0 = -w + 2 * w * (j + 0.5) / n
            hgt = 23 * size * fl * k * (1 - abs(u0) / w * 0.55) * (0.72 + 0.3 * math.sin(t * 9 + j * 2.1 + k * 3))
            pts.append((x + u0 + 1.5 * math.sin(t * 7 + j), y - hgt))
            if j < n - 1:
                pts.append((x + u0 + w / n, y - hgt * 0.45))
        pts.append((x + w, y))
        cv.poly(pts, col)
    for j in range(12):
        ph = (t * 0.55 + j / 12.0) % 1.0
        ex = x + 9 * math.sin(j * 3.1 + t * 2 + ph * 4)
        ey = y - 14 - 46 * ph
        cv.pt(ex, ey, (255, 200, 80) if ph < 0.5 else (200, 90, 40))


def draw_tree(cv, b):
    x = TREE_X
    g = ground(x)
    bo = pop_bounce(b, 0)
    cv.ell(x - 28, g - 1, x + 20, g + 3, (52, 132, 54))
    cv.rect(x - 4, g - 32, x + 4, g, (124, 80, 48), OUT)
    cv.rect(x + 1, g - 31, x + 3, g - 1, (92, 58, 36))
    cy = g - 32
    for (dx, dy, r) in ((0, -26, 22), (-17, -14, 15), (17, -14, 15), (0, -44, 15)):
        cv.ell(x + dx * bo - r * bo - 1, cy + dy * bo - r * bo - 1, x + dx * bo + r * bo + 1, cy + dy * bo + r * bo + 1, OUT)
    for (dx, dy, r) in ((0, -26, 22), (-17, -14, 15), (17, -14, 15), (0, -44, 15)):
        cv.ell(x + dx * bo - r * bo, cy + dy * bo - r * bo, x + dx * bo + r * bo, cy + dy * bo + r * bo, (52, 150, 66))
    for (dx, dy, r) in ((-5, -31, 13), (-20, -18, 8), (12, -19, 8), (-4, -49, 8)):
        cv.ell(x + dx * bo - r * bo, cy + dy * bo - r * bo, x + dx * bo + r * bo, cy + dy * bo + r * bo, (92, 190, 84))
    for (dx, dy) in ((-9, -36), (-22, -20), (-6, -52), (6, -28)):
        cv.rect(x + dx * bo, cy + dy * bo, x + dx * bo + 1, cy + dy * bo + 1, (160, 230, 120))
    for (dx, dy) in ((10, -30), (-14, -10), (4, -46), (18, -8)):
        cv.ell(x + dx * bo - 2, cy + dy * bo - 2, x + dx * bo + 2, cy + dy * bo + 2, (236, 64, 70), OUT)


def pop_bounce(b, j):
    t = b - (56.0 + 0.25 * j)
    if 0 <= t < 1.2:
        return 1 + 0.28 * math.exp(-4.5 * t) * math.sin(t * 14)
    return 1.0


def draw_flowers(cv, b):
    for (x, col, hgt, j) in FLOWERS:
        g = ground(x)
        bo = pop_bounce(b, j)
        sway = 0.8 * math.sin(b * 1.6 + x)
        top = g - hgt * bo
        cv.line([(x, g), (x + sway, top)], (52, 140, 56))
        cv.rect(x + sway - 1, top - 1, x + sway + 1, top + 1, col)
        cv.pt(x + sway, top, (255, 236, 120) if col != (255, 214, 64) else (220, 120, 40))


def draw_sun(cv, b):
    x, y = SUN
    burst = 0.0 if b < 60 else 40 * math.exp(-1.4 * (b - 60))
    pulse = 4 * math.exp(-5 * (b % 1.0))
    rot = b * 0.05
    for k in range(12):
        ang = rot + k * math.pi / 6
        L = 42 + (12 if k % 2 else 0) + pulse + burst
        w = 0.14
        pts = [(x + math.cos(ang - w) * 26, y + math.sin(ang - w) * 26), (x + math.cos(ang) * L, y + math.sin(ang) * L),
               (x + math.cos(ang + w) * 26, y + math.sin(ang + w) * 26)]
        cv.poly(pts, (255, 190, 60) if k % 2 else (255, 226, 96))
    for r, col in ((30, (255, 170, 56)), (27, (255, 222, 86)), (21, (255, 244, 180)), (13, (255, 255, 240))):
        cv.ell(x - r, y - r, x + r, y + r, col)


def draw_birds(cv, b):
    if b < 53.0:
        return
    for k in range(3):
        x = -60 + 52 * (b - 53) * (1 + 0.18 * k) + 30 * k
        y = -150 - 34 * k + 5 * math.sin(b * 2.5 + k)
        up = int(b * 4 + k) % 2 == 0
        dy = -3 if up else 2
        cv.line([(x - 4, y + dy), (x, y), (x + 4, y + dy)], (40, 50, 80))


def draw_butterflies(cv, b):
    for k, (bx, col) in enumerate(((96, (255, 160, 220)), (250, (255, 230, 90)), (300, (150, 200, 255)))):
        t = b * SPB
        x = bx + 16 * math.sin(t * 1.1 + k * 2)
        y = ground(bx) - 16 - 7 * math.sin(t * 2.3 + k)
        if int(b * 6 + k) % 2:
            cv.rect(x - 2, y - 1, x - 1, y, col)
            cv.rect(x + 1, y - 1, x + 2, y, col)
        else:
            cv.rect(x - 1, y - 2, x, y, col)
            cv.rect(x + 1, y - 2, x + 2, y, col)
        cv.pt(x, y, OUT)


# ======================= LIGHT =======================
def mouth_k(b):
    k = 1.0
    if 40.0 <= b < 52.0:
        k += 2.6 * (climb_dist(b) / PATH_LEN) ** 2
    return k


def apply_light(arr, b, x0, y0, shadow):
    """cave interior gets fire + daylight from the mouth; earth/sky are a lit diagram."""
    h, w = arr.shape[:2]
    xs = np.arange(x0, x0 + w, dtype=float)[None, :]
    ys = np.arange(y0, y0 + h, dtype=float)[:, None]
    fl = fire_flick(b)
    sig = 110.0 if b < 28 else 140.0
    fire = 1.35 * fl * np.exp(-((xs - FIRE[0]) ** 2 + (ys - 530) ** 2) / (2 * sig * sig))
    wall = 0.95 * fl * np.clip(1 - np.maximum(np.abs(xs + 150) / 42.0, np.abs(ys - 428) / 82.0) ** 4, 0, 1)
    wall = wall * (1 - 0.85 * shadow)
    mouth = mouth_k(b) * np.exp(-np.hypot(xs - 66, ys + 10) / 170.0)
    amb = 0.5
    Lr = amb * 0.85 + fire + wall * 1.1 + mouth
    Lg = amb * 0.85 + fire * 0.72 + wall * 0.85 + mouth
    Lb = amb + fire * 0.46 + wall * 0.55 + mouth * 0.95
    I = (Lr + Lg + Lb) / 3.0
    bay = np.tile(B4, (h // 4 + 1, w // 4 + 1))[:h, :w]
    Iq = np.maximum(0.2, np.floor(I * 6 + 0.5) / 6.0)
    f = Iq / np.maximum(I, 1e-3)
    L = np.stack([Lr * f, Lg * f, Lb * f], axis=-1)
    L = np.minimum(L, 1.7)
    cave = M_CAVE[y0 - WY0:y0 - WY0 + h, x0 - WX0:x0 - WX0 + w]
    sky = M_SKY[y0 - WY0:y0 - WY0 + h, x0 - WX0:x0 - WX0 + w]
    mult = np.where(cave[..., None], L, np.where(sky[..., None], 1.0, 0.95))
    return np.clip(arr * mult, 0, 255)


# ======================= THE WORLD FRAME =======================
def render_world(b, cam):
    cx, cy, z, shx, shy = cam
    hw, hh = SCX / z, SCY / z
    x0 = max(WX0, int(math.floor(cx - hw - shx / z)) - 1)
    y0 = max(WY0, int(math.floor(cy - hh - shy / z)) - 1)
    x1 = min(WX1, int(math.ceil(cx + hw - shx / z)) + 2)
    y1 = min(WY1, int(math.ceil(cy + hh - shy / z)) + 2)
    img = Image.fromarray(WORLD[y0 - WY0:y1 - WY0, x0 - WX0:x1 - WX0].copy(), 'RGB')
    cv = Cv(img, x0, y0)
    smask = Image.new('L', img.size, 0)
    scv = Cv(smask, x0, y0)
    in_cave_view = y1 > 380
    on_surface = y0 < 40
    h = hero(b)
    if in_cave_view:
        # shadows of the puppets on the wall the prisoners face
        for (j, name) in puppets_at(b):
            sx = (-182 if j == 0 else -168) + 4 * math.sin(b * 0.6 + j * 2)
            sy = (378 if j == 0 else 432) + puppet_bob(b, j) * 3
            rows = SPR[name]
            w_ = len(rows[0])
            for r, row in enumerate(rows):
                for c_, ch in enumerate(row):
                    if ch == '#':
                        cc = w_ - 1 - c_
                        scv.rect(sx + cc * 3, sy + r * 3, sx + cc * 3 + 2, sy + r * 3 + 2, 255)
        lit = b >= 28.0
        for i in range(2):
            draw_puppeteer(cv, i, b, lit)
        for k, px in enumerate(PRISONERS):
            glint = any(n == 'clink' and 0 <= b - eb < 0.15 and kk['j'] % 3 == k for (eb, n, kk) in EVENTS)
            jig = 1 if glint else 0
            if k == 2 and b >= 32.0:
                continue
            draw_person(cv, px, FLOOR, -1, 'sit', 0, k, jig=jig)
            draw_chain(cv, px - 8, FLOOR - 15 + jig, px - 14, FLOOR - 1, glint, sag=3)
        if b >= 32.0:   # the broken chain lies on the floor
            draw_chain(cv, HERO_X0 - 14, FLOOR - 1, HERO_X0 - 2, FLOOR - 1, False, sag=0)
    if on_surface:
        draw_tree(cv, b)
        draw_flowers(cv, b)
        draw_butterflies(cv, b)
        draw_birds(cv, b)
    # the hero
    if h['a'] > 0 and (h['pose'] != 'sit' or b >= 32.0):
        if h['a'] >= 1:
            draw_person(cv, h['x'], h['y'], h['face'], h['pose'], h['ph'], 2)
        else:
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            lcv = Cv(lay, x0, y0)
            draw_person(lcv, h['x'], h['y'], h['face'], h['pose'], h['ph'], 2)
            al = lay.split()[3].point(lambda q: int(q * h['a']))
            img.paste(lay, (0, 0), al)
    # his reflection in the pond
    if on_surface and 55.0 <= b < 64.0:
        lay = Image.new('RGBA', (46, 46), (0, 0, 0, 0))
        rx, wy = 133, ground(133)
        lcv = Cv(lay, rx - 23, wy - 45)
        draw_person(lcv, rx, wy, h['face'], h['pose'], h['ph'], 2)
        lay = lay.transpose(Image.FLIP_TOP_BOTTOM).resize((46, 22), Image.NEAREST)
        la = np.array(lay).astype(float)
        la[..., :3] = la[..., :3] * 0.45 + np.array(WATER) * 0.55
        for r in range(la.shape[0]):
            la[r] = np.roll(la[r], R(math.sin(b * 4 + r * 0.9) * 0.8), axis=0)
        la[..., 3] *= 0.75
        ox, oy = rx - 23 - x0, R(wy + 1) - y0
        pm = M_POND[R(wy + 1) - WY0:R(wy + 1) - WY0 + 22, rx - 23 - WX0:rx + 23 - WX0].astype(float)
        la[:pm.shape[0], :pm.shape[1], 3] *= pm
        img.paste(Image.fromarray(la.astype(np.uint8), 'RGBA'), (ox, oy), Image.fromarray(la[..., 3].astype(np.uint8), 'L'))
    # light
    arr = np.asarray(img).astype(float)
    sh = np.asarray(smask, dtype=float) / 255.0
    arr = apply_light(arr, b, x0, y0, sh)
    img = Image.fromarray(arr.astype(np.uint8), 'RGB')
    cv = Cv(img, x0, y0)
    # emissive things
    if in_cave_view:
        draw_fire(cv, b, FIRE[0], FIRE[1] - 2, 1.0 + (0.25 if 28 <= b < 29 else 0))
    if y0 < SUN[1] + 80:
        draw_sun(cv, b)
    # the chain snapping
    if 32.0 <= b < 33.5:
        t = (b - 32.0) * SPB
        rnd = random.Random(32)
        for k in range(7):
            vx, vy = rnd.uniform(-40, 30), rnd.uniform(-90, -40)
            px, py = HERO_X0 - 8 + vx * t, FLOOR - 15 + vy * t + 220 * t * t
            if py < FLOOR - 1:
                cv.rect(px, py, px + 1, py + 1, (200, 206, 230))
    # dust on each climbing step
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n in ('step', 'run', 'walk') and b - eb < 0.45:
            hh_ = hero(eb)
            t = (b - eb) / 0.45
            for sgn in (-1, 1):
                for q in range(2):
                    cv.pt(hh_['x'] + sgn * (2 + 6 * t + 2 * q), hh_['y'] - 1 - 3 * t - q, (200, 190, 180) if t < 0.6 else (150, 140, 140))
    # scale to the screen
    sw, sh2 = R((x1 - x0) * z), R((y1 - y0) * z)
    if z < 1.2:
        # wide shots: half the resolution, then blown up -> chunkier pixels when zoomed out
        half = img.resize((max(1, R(sw / 2)), max(1, R(sh2 / 2))), Image.BOX)
        half = Image.fromarray((np.asarray(half) // 6 * 6).astype(np.uint8), 'RGB')
        big = half.resize((max(1, sw), max(1, sh2)), Image.NEAREST)
    else:
        big = img.resize((max(1, sw), max(1, sh2)), Image.NEAREST if z >= 0.99 else Image.BOX)
    screen = Image.new('RGB', (W, H), (36, 28, 54))
    screen.paste(big, (R(SCX + (x0 - cx) * z + shx), R(SCY + (y0 - cy) * z + shy)))
    return screen


# ======================= OVERLAYS (shared look with lock / keys) =======================
def ease_back(t):
    t = max(0.0, min(1.0, t))
    return 1 + 2.9 * (t - 1) ** 3 + 1.9 * (t - 1) ** 2


def draw_card(img, b, b0, title, num=None, big=False, keyword=None):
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
    cy0 = int((60 if big else 58) - 16 * (1 - ease_back(t)))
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
    # one quick shine across the card once it has landed
    st = (b - b0 - 0.3) / 0.45
    if 0 <= st < 1:
        d = ImageDraw.Draw(layer, 'RGBA')            # blend the shine onto the card
        bxc = cx0 - 24 + (cw + 48) * ease(st)
        for yy in range(cy0 + 2, cy0 + ch - 1):
            xa = bxc - (yy - cy0) * 0.5
            for xx0, wdt, al in ((xa, 6, 150), (xa + 9, 2, 110)):
                l0, l1 = max(cx0 + 2, xx0), min(cx0 + cw - 2, xx0 + wdt)
                if l1 > l0:
                    d.line([(R(l0), yy), (R(l1), yy)], fill=(255, 255, 255, al))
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


def draw_strip(img, b, b0, text, ytop, color=RED):
    t = (b - b0) / 0.35
    if t < 0:
        return ytop
    d = ImageDraw.Draw(img)
    tw = pixfont.text_width(text, 1, bold=True)
    w = tw + 14
    x0 = (W - w) // 2
    y0 = int(ytop + 4 - 8 * (1 - ease_back(t)))
    rect(d, x0 - 1, y0 - 1, x0 + w + 1, y0 + 13, fill=OUT)
    rect(d, x0, y0, x0 + w, y0 + 12, fill=color)
    d.line([(x0 + 1, y0 + 1), (x0 + w - 1, y0 + 1)], fill=(240, 110, 90) if color == RED else lighten(color, 0.3))
    # letters pop in one after another; the key words light up yellow
    hot = set()
    pos = 0
    for word in text.split(' '):
        if word.strip(".,!?'").replace("'S", "") in HILITE:
            hot.update(range(pos, pos + len(word)))
        pos += len(word) + 1
    shadow = RED_D if color == RED else darken(color, 0.6)
    for i, ch in enumerate(text):
        tc = (b - b0) - i * 0.012
        if tc < 0:
            break
        if ch == ' ':
            continue
        dy = R(-3 * (1 - ease_back(tc / 0.15)))
        col = (255, 255, 255) if tc < 0.06 else YEL if i in hot else CREAM
        pixfont.draw_text(img, x0 + 7 + i * 7, y0 + 3 + dy, ch, col, bold=True, shadow=shadow)
    return y0 + 14


HILITE = {"WALL", "SHADOWS", "WHOLE", "PUPPETS", "FREE", "PAINFUL", "ADJUST", "REAL", "KILL", "SOCRATES", "LIGHT",
          "KILLED", "CAVE"}


def draw_label(img, v, b, b0, text, anchor, off):
    t = b - b0
    if t < 0:
        return
    d = ImageDraw.Draw(img)
    ax, ay = v.p(*anchor)
    tw = pixfont.text_width(text, 1, bold=True)
    lx = ax + off[0] - (tw + 10 if off[0] < 0 else 0)
    ly = ay + off[1]
    lx = max(8, min(W - tw - 20, lx))
    ly = max(134, min(560, ly))
    grow = ease(t / 0.25)
    tx = lx + (tw + 10 if off[0] < 0 else 0)
    ex, ey = ax + (tx - ax) * grow, ay + (ly + 6 - ay) * grow
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=OUT, width=3)
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=CREAM, width=1)
    d.rectangle([R(ax) - 2, R(ay) - 2, R(ax) + 2, R(ay) + 2], fill=OUT)
    d.rectangle([R(ax) - 1, R(ay) - 1, R(ax) + 1, R(ay) + 1], fill=CREAM)
    if t < 0.6:                       # a ping on the thing being pointed at
        r = 3 + 9 * ease_out(t / 0.6)
        d.ellipse([R(ax - r), R(ay - r), R(ax + r), R(ay + r)], outline=CREAM if t < 0.4 else (150, 140, 170))
    if t >= 0.2:
        yy = ly + 4 * (1 - ease_back((t - 0.2) / 0.3))
        rect(d, lx - 1, yy - 1, lx + tw + 11, yy + 13, fill=OUT)
        rect(d, lx, yy, lx + tw + 10, yy + 12, fill=(28, 24, 44))
        rect(d, lx, yy, lx + 2, yy + 12, fill=RED)
        pixfont.draw_text(img, R(lx + 6), R(yy + 3), text, CREAM, bold=True)


def ring_burst(layer, cx, cy, t, col, r0=10, r1=90):
    if not (0 <= t < 1):
        return
    d = ImageDraw.Draw(layer)
    r = r0 + (r1 - r0) * ease_out(t)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (int(255 * (1 - t)),), width=max(1, int(4 * (1 - t))))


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
        d.rectangle([R(x), R(y), R(x) + s - 1, R(y) + s - 1], fill=col + (a,))


def pop_word(img, x, y, text, t, col, scale=2, life=1.0):
    if not (0 <= t < life):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    p = ease_back(t / 0.2)
    tw = pixfont.text_width(text, scale, True)
    xx = R(max(6, min(W - tw - 6, x - tw / 2)))
    yy = R(y - 8 * p)
    if t < 0.45:                      # a small burst behind the word
        sparks(lay, xx + tw / 2, yy + 4 * scale, t / 0.45, col, n=10, seed=sum(map(ord, text)), spread=14 + tw * 0.45)
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            if dx or dy:
                pixfont.draw_text(lay, xx + dx, yy + dy, text, OUT, scale=scale, bold=True)
    pixfont.draw_text(lay, xx, yy, text, col, scale=scale, bold=True)
    if t > life - 0.3:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (life - t) / 0.3)))
    img.alpha_composite(lay)


def speech(img, x, y, text, t, life=2.4):
    """comic speech bubble with a tail pointing down at (x, y)."""
    if not (0 <= t < life):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    p = ease_back(t / 0.25)
    tw = pixfont.text_width(text, 1, True)
    bw, bh = tw + 16, 20
    bx = max(6, min(W - bw - 6, x - bw / 2))
    by = y - 30 - 6 * p
    d.rounded_rectangle([R(bx) - 1, R(by) - 1, R(bx + bw) + 1, R(by + bh) + 1], radius=6, fill=OUT)
    d.rounded_rectangle([R(bx), R(by), R(bx + bw), R(by + bh)], radius=5, fill=(255, 252, 240))
    d.polygon([(R(x - 5), R(by + bh)), (R(x + 3), R(by + bh)), (R(x - 2), R(y - 4))], fill=OUT)
    d.polygon([(R(x - 3), R(by + bh) - 1), (R(x + 1), R(by + bh) - 1), (R(x - 2), R(y - 7))], fill=(255, 252, 240))
    n = min(len(text), 1 + int(t / 0.055))           # typed out, in time with the voice blips
    pixfont.draw_text(lay, R(bx + 8), R(by + 7), text[:n], INK, bold=True)
    if t > life - 0.3:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (life - t) / 0.3)))
    img.alpha_composite(lay)


INSETS = [(6.25, 14.5), (28.75, 32.0)]


def inset_tv(img, b):
    """'WHAT THEY SEE': the prisoners' view, under the cut-away of what is really there."""
    for (b0, b1) in INSETS:
        if not (b0 <= b < b1):
            continue
        a = min(1.0, (b - b0) / 0.35)
        yo = R((1 - ease_back(a)) * 60 + ease_in(seg(b, b1 - 0.3, b1)) * 200)
        x0, y0, x1, y1 = 92, 504 + yo, 268, 622 + yo
        d = ImageDraw.Draw(img)
        rect(d, x0 + 2, y0 + 2, x1 + 2, y1 + 2, fill=(0, 0, 0, 140))
        rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
        rect(d, x0, y0, x1, y1, fill=NAVY0)
        d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], outline=GOLD[2])
        pixfont.draw_text(img, x0 + 6, y0 + 4, "WHAT THEY SEE", CREAM_D, bold=True)
        iw, ih = x1 - x0 - 8, y1 - y0 - 18
        tv = render_tv(b).crop((0, 44, 180, 44 + ih * 180 // iw)).resize((iw, ih), Image.NEAREST)
        img.paste(tv, (x0 + 4, y0 + 14))
        # a little eye icon
        ex, ey = x1 - 16, y0 + 7
        d.ellipse([ex - 7, ey - 4, ex + 7, ey + 4], fill=CREAM, outline=OUT)
        d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=INK)


def draw_hud(img, b):
    d = ImageDraw.Draw(img)
    x0, y0 = 12, 24
    txt = part_at(b)
    rect(d, x0 - 1, y0 - 1, x0 + 101, y0 + 15, fill=OUT)
    rect(d, x0, y0, x0 + 100, y0 + 14, fill=(255, 206, 64))
    rect(d, x0, y0, x0 + 3, y0 + 14, fill=RED)
    d.line([(x0 + 4, y0 + 1), (x0 + 99, y0 + 1)], fill=(255, 240, 170))
    tw = pixfont.text_width(txt, 1, bold=True)
    pixfont.draw_text(img, x0 + 4 + (96 - tw) // 2, y0 + 4, txt, (176, 36, 30), bold=True)
    # truth meter
    mx0 = 118
    rect(d, mx0 - 1, y0 - 3, mx0 + 91, y0 + 17, fill=OUT)
    rect(d, mx0, y0 - 2, mx0 + 90, y0 + 16, fill=(20, 22, 40))
    lvl = truth_level(b)
    new = truth_level(b - 0.3) < lvl
    pixfont.draw_text(img, mx0 + 4, y0 + 4, "TRUTH", (150, 160, 200))
    for k in range(8):
        hgt = 4 + k * 1.4
        bx = mx0 + 41 + k * 6
        lit = k < lvl
        col = (GOLD[3] if k < 7 else (255, 250, 200)) if lit else (52, 56, 80)
        if new and k == lvl - 1:                       # the bar that just lit flashes and hops
            col, hgt = (255, 255, 255), hgt + 2
        rect(d, bx, y0 + 13 - hgt, bx + 3, y0 + 13, fill=col)
    # SEES lcd
    bx0 = 216
    rect(d, bx0 - 1, y0 - 1, bx0 + 133, y0 + 15, fill=OUT)
    rect(d, bx0, y0, bx0 + 132, y0 + 14, fill=(255, 206, 64))
    pixfont.draw_text(img, bx0 + 5, y0 + 4, "SEES", (120, 60, 20), bold=True)
    rect(d, bx0 + 40, y0 + 2, bx0 + 128, y0 + 12, fill=TEAL_BG)
    word, sb = sees_at(b)
    col = (255, 255, 255) if b - sb < 0.3 else TEAL
    hop = R(-2 * (1 - ease_out((b - sb) / 0.25))) if 0 < sb and b - sb < 0.25 else 0
    pixfont.draw_text(img, bx0 + 84 - pixfont.text_width(word, 1, True) // 2, y0 + 4 + hop, word, col, bold=True)


SUN_TOP = (SUN[0], SUN[1] - 30)
LABELS = [
    (29.75, 32.0, "PUPPETS", lambda b: (PUPPETEERS[0] - 3, FLOOR - 60), (16, -40)),
    (30.25, 32.0, "FIRE", lambda b: (FIRE[0], FIRE[1] - 18), (14, -44)),
    (30.75, 32.0, "SHADOWS", lambda b: (-150, 404), (-6, -40)),
    (54.0, 59.0, "SHADOWS", lambda b: (TREE_X - 18, ground(TREE_X) + 1), (10, 40)),
    (55.0, 59.0, "REFLECTIONS", lambda b: (134, 4), (-30, 64)),
    (56.0, 59.0, "REAL THINGS", lambda b: (TREE_X, ground(TREE_X) - 62), (-40, -50)),
    (73.0, 76.0, "CAVE = HOW THINGS SEEM", lambda b: (-60, 520), (-30, -60)),
    (73.5, 76.0, "SUN = HOW THINGS ARE", lambda b: (SUN[0] - 14, SUN[1] + 22), (-30, 112)),
]


def scene_mix(b):
    if b < 14.5 or b >= 27.5:
        return 0.0
    if b < 15.0:
        return seg(b, 14.5, 15.0)
    if 20.0 <= b < 22.0:      # hard cut away to their faces, then back
        return 0.0
    if b < 27.0:
        return 1.0
    return 1.0 - seg(b, 27.0, 27.5)


_dis = np.tile(B8, (H // 48 + 2, W // 48 + 2))
_DIS = np.kron(_dis, np.ones((6, 6)))[:H, :W]


def render_frame(b):
    cam = camera(b)
    v = View(cam)
    mixv = scene_mix(b)
    world = render_world(b, cam) if mixv < 1.0 else None
    tv = None
    if mixv > 0.0:
        tv = render_tv(b)
        if 22.0 <= b < 25.0:     # closer on the wall
            tv = tv.crop((30, 4, 150, 218)).resize((360, 642), Image.NEAREST).crop((0, 0, W, H))
        else:
            tv = tv.resize((W, H), Image.NEAREST)
        sx, sy = R(cam[3]), R(cam[4])
        if sx or sy:
            tv = Image.fromarray(np.roll(np.array(tv), (sy, sx), axis=(0, 1)))
    if world is None:
        img = tv
    elif tv is None:
        img = world
    else:
        a, c = np.array(world), np.array(tv)
        img = Image.fromarray(np.where((_DIS < mixv)[..., None], c, a))
    # drop: blinded, then the colours come back
    if 52.0 <= b < 57.0:
        arr = np.array(img).astype(float)
        sat = ease(seg(b, 52.3, 56.0))
        g = arr.mean(axis=2, keepdims=True)
        arr = g + (arr - g) * sat
        wht = 1 - ease_out(seg(b, 52.0, 54.5))
        arr = arr + (255 - arr) * wht
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    img = img.convert('RGBA')
    d = ImageDraw.Draw(img)

    # the light at the end of the tunnel
    if 46.0 <= b < 51.75:
        k = ease_in(seg(b, 46.0, 51.75))
        lay = np.zeros((H, W, 4), dtype=np.uint8)
        lay[..., :3] = (255, 250, 230)
        lay[..., 3] = (np.clip(255 * k * (1 - np.arange(H) / H) ** 1.4 * 1.1, 0, 230)).astype(np.uint8)[:, None]
        img.alpha_composite(Image.fromarray(lay, 'RGBA'))

    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # bloom pops: sparkles on the flowers / tree on each timpani hit
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n == 'bloom_pop' and b - eb < 0.6:
            j = k['j']
            pts = [(TREE_X, ground(TREE_X) - 60)] if j == 0 else [(x, ground(x) - hgt) for (x, col, hgt, jj) in FLOWERS if jj == j][:3]
            for q, (wx, wy) in enumerate(pts):
                sxp, syp = v.p(wx, wy)
                sparks(fx, sxp, syp, (b - eb) / 0.6, (255, 250, 200), n=8, seed=j * 10 + q, spread=22 if j else 40)
        if n == 'reveal' and b - eb < 0.6:
            fp = v.p(FIRE[0], FIRE[1] - 14)
            ring_burst(fx, R(fp[0]), R(fp[1]), (b - eb) / 0.6, (255, 200, 120), 6, 90)
        if n == 'snap' and b - eb < 0.6:
            hp = v.p(HERO_X0 - 8, FLOOR - 15)
            ring_burst(fx, R(hp[0]), R(hp[1]), (b - eb) / 0.6, (255, 255, 255), 4, 50)
            sparks(fx, hp[0], hp[1], (b - eb) / 0.6, (220, 230, 255), n=14, seed=32, spread=40)
    img.alpha_composite(fx)

    # labels
    for (lb0, lb1, text, anchor, off) in LABELS:
        if lb0 <= b < lb1:
            draw_label(img, v, b, lb0, text, anchor(b), off)

    inset_tv(img, b)

    # speech bubbles in their view
    if mixv >= 1.0:
        for (sb, who, text) in SAYS:
            if 22.0 <= b < 25.0:
                speech(img, (TV_HEADS[who] - 30) * 3, 600, text, b - sb, life=2.4)
            else:
                speech(img, TV_HEADS[who] * 2, 452, text, b - sb, life=2.4)
    elif mixv <= 0.0 and 15.0 <= b < 28.0:          # same lines, seen from the cave
        for (sb, who, text) in SAYS:
            sxp, syp = v.p(PRISONERS[who] - 2, FLOOR - 38)
            if 0 < sxp < W and 40 < syp < H:
                speech(img, sxp, syp, text, b - sb, life=2.4)

    # pop words
    h = hero(b)
    hp = v.p(h['x'], h['y'] - (36 if h['pose'] == 'sit' else 44))
    if 32.0 <= b < 33.2:
        pop_word(img, hp[0], hp[1] - 6, "SNAP!", b - 32.0, CREAM, life=1.2)
    if 34.0 <= b < 35.6:
        pop_word(img, hp[0] + 10, hp[1] - 6, "TOO BRIGHT!", b - 34.0, YEL, life=1.6)
    if 52.25 <= b < 53.7:
        pop_word(img, hp[0], hp[1] - 10, "MY EYES!", b - 52.25, YEL, life=1.45)
    if 57.0 <= b < 58.6:
        pop_word(img, hp[0] + 10, hp[1] - 10, "WOW...", b - 57.0, CREAM, scale=2, life=1.6)
    # the return: he can't see, tells them, they laugh
    if 65.9 <= b < 67.0:
        pop_word(img, hp[0], hp[1] - 6, "SO DARK...", b - 65.9, (170, 180, 230), life=0.85)
    for (sb, who, text) in RSAYS:
        if 0 <= b - sb < 2.0:
            wx = RETURN_X if who == 2 else PRISONERS[who] + 2
            sxp, syp = v.p(wx, FLOOR - (44 if who == 2 else 38))
            speech(img, sxp, syp, text, b - sb, life=2.0 if who == 2 else 2.4)
    for j, lb in enumerate(LAUGHS):
        if 0 <= b - lb < 0.9:
            sxp, syp = v.p(PRISONERS[j % 2] + 2, FLOOR - 38)
            pop_word(img, sxp + (j - 1) * 14, syp - 64 - 10 * j, "HA!", b - lb, YEL, life=0.9)
    if 70.0 <= b < 71.5:            # "...and they'd kill him for it"
        k = math.exp(-2.5 * (b - 70.0))
        lay = np.zeros((H, W, 4), dtype=np.uint8)
        lay[..., 0] = 150
        yy, xx = np.mgrid[0:H, 0:W]
        vig = np.clip((np.hypot((xx - SCX) / SCX, (yy - SCY) / SCY) - 0.55) / 0.6, 0, 1)
        lay[..., 3] = (vig * 170 * k).astype(np.uint8)
        img.alpha_composite(Image.fromarray(lay, 'RGBA'))

    # cards
    in_hook = any(a <= b < c for a, c in HOOK_SPANS)
    if in_hook:
        hb0 = 0.0 if b < 30 else HOOK_SPANS[1][0]
        bb = b if hb0 else b + 1.0
        bottom = draw_card(img, bb, hb0, "PLATO'S CAVE", big=True, keyword="CAVE")
        draw_strip(img, bb, hb0 + 0.15, "WHAT IF NOTHING YOU SEE IS REAL?", bottom)
    else:
        for (cb0, cb1, num, title, sub, subb) in CARDS:
            if cb0 <= b < cb1:
                bottom = draw_card(img, b, cb0, title, num=num, big=num is None)
                if sub and b >= subb:
                    bottom = draw_strip(img, b, subb, sub, bottom)
                    for (s0, s1, s2) in STRIP2:
                        if s0 <= b < s1:
                            bottom = draw_strip(img, b, s0, s2, bottom - 2, color=(70, 90, 170))
                            for (t0, t1, t2) in STRIP3:
                                if t0 <= b < t1:
                                    draw_strip(img, b, t0, t2, bottom - 2, color=(70, 90, 170))
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n in ('card_pop', 'follow_pop') and b - eb < 0.6:
            t = (b - eb) / 0.6
            dd = ImageDraw.Draw(img)
            for (sx_, sy_) in ((70, 58), (292, 100)) if k.get('big') else ((96, 56), (266, 80)):
                s = R(6 * math.sin(math.pi * t))
                if s > 0:
                    dd.line([(sx_ - s, sy_), (sx_ + s, sy_)], fill=(255, 255, 255))
                    dd.line([(sx_, sy_ - s), (sx_, sy_ + s)], fill=(255, 255, 255))

    # finale: light motes + bursts around the sun
    if 60.0 <= b < 63.0:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        t = b - 60.0
        rnd = random.Random(42)
        cols = [YEL, (255, 250, 220), GOLD[4], (255, 200, 120), (255, 255, 255), (180, 230, 255)]
        sp = v.p(*SUN)
        for k in range(80):
            ang = rnd.uniform(0, 2 * math.pi)
            spd = rnd.uniform(60, 230)
            tt = t * SPB
            x = sp[0] + math.cos(ang) * spd * tt
            y = sp[1] + math.sin(ang) * spd * tt + 90 * tt * tt
            a = int(255 * min(1, (3.0 - t) / 0.8))
            s = 2 if k % 4 == 0 else 1
            ld.rectangle([R(x), R(y), R(x) + s, R(y) + s], fill=cols[k % len(cols)] + (a,))
        for j in range(3):
            ring_burst(lay, R(sp[0]), R(sp[1]), (t - j * 0.12) / 0.8, (255, 240, 170), 20, 170)
        img.alpha_composite(lay)

    # follow panel + comment prompt
    if 76.0 <= b < 78.8:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.fontmode = "1"
        t = (b - 76.0) / 0.4
        yo = -30 * (1 - ease_back(t)) + 420 * ease_in(seg(b, 78.4, 78.8))
        x0, y0, x1, y1 = 60, 150 + yo, 300, 280 + yo
        ld.rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], fill=(0, 0, 0, 140))
        ld.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=OUT + (255,))
        ld.rectangle([x0, y0, x1, y1], fill=GOLD[3] + (255,))
        ld.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=NAVY1 + (255,))
        f = font(34)
        tw = ld.textlength("FOLLOW", font=f)
        outlined_text(ld, ((W - tw) / 2, y0 + 14), "FOLLOW", f, GOLD[3], thick=2)
        rect(ld, x0 + 40, y0 + 62, x1 - 40, y0 + 76, fill=RED + (255,))
        pixfont.draw_text(lay, (W - pixfont.text_width("FOR MORE", 1, True)) // 2, R(y0 + 66), "FOR MORE", CREAM, bold=True)
        s3 = "BIG IDEAS"
        pixfont.draw_text(lay, (W - pixfont.text_width(s3, 2, True)) // 2, R(y0 + 88), s3, CREAM, scale=2, bold=True,
                          shadow=OUT)
        img.alpha_composite(lay)
        if b >= 76.5:
            draw_strip(img, b, 76.5, "COMMENT: WHAT'S YOUR CAVE?", R(y1) + 6, color=(70, 90, 170))

    # eyes shut: the silence before the light
    if 51.75 <= b < 52.0:
        img.alpha_composite(Image.new('RGBA', (W, H), (4, 2, 10, 255)))

    draw_hud(img, b)

    fl = 0.0
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if b - eb >= 0.3:
            continue
        if n in ('snap', 'finale', 'reveal'):
            fl = max(fl, (0.4 if n == 'finale' else 0.25) * (1 - (b - eb) / 0.3))
    if fl > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * fl))))
    return img.convert('RGB')


def beat_of_frame(f):
    return f / (FPS * SPB)


def main():
    args = sys.argv[1:]
    if args and args[0] == '--sheet':
        beats = [float(x) for x in args[1].split(',')]
        out = args[2] if len(args) > 2 else 'sheet.png'
        cols = min(4, len(beats))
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
        p.wait()
        print('wrote', out)


if __name__ == '__main__':
    main()
