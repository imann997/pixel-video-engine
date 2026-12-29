"""Pixel-art renderer for "Why do keyboards sound different?".  Canvas 360x640, x3 nearest -> 1080x1920.
  python render.py --sheet 0,3,9,24 sheet.png
  python render.py --video out.mp4 --audio audio.wav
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


# ---------------- palette ----------------
NAVY0, NAVY1, NAVY2 = (11, 14, 32), (17, 22, 48), (24, 31, 64)
OUT = (22, 14, 20)
CREAM, CREAM_D = (250, 238, 212), (222, 200, 160)
INK = (30, 26, 52)
RED, RED_D = (214, 56, 42), (150, 32, 30)
GOLD = [(96, 58, 18), (156, 100, 28), (214, 150, 40), (248, 196, 64), (255, 230, 140)]
STEEL = [(52, 60, 86), (96, 108, 140), (150, 164, 192), (204, 214, 232), (246, 250, 255)]
WALNUT = [(52, 30, 20), (84, 50, 30), (120, 74, 44), (158, 102, 62), (196, 140, 88)]
PCBG = [(16, 48, 34), (24, 78, 50), (36, 108, 66), (70, 150, 96)]
CAV = (14, 16, 28)
CAV_WOOD = (34, 20, 16)
FOAM = [(112, 104, 128), (146, 136, 162), (178, 170, 196)]
TEAL, TEAL_BG, GREEN, YEL = (108, 236, 206), (16, 52, 56), (120, 236, 120), (255, 214, 64)
LEAF, LEAF_D = (236, 178, 92), (128, 88, 52)
TH = [(70, 78, 104), (118, 128, 158), (170, 180, 206), (214, 222, 240)]       # smoky top housing
BH = [(30, 30, 40), (52, 54, 70), (76, 78, 98), (104, 106, 128)]            # bottom housing


def ramp(c):
    c = np.array(c, dtype=float)
    out = [c * 0.42, c * 0.66, c * 0.85, c, c + (255 - c) * 0.5]
    return [tuple(int(max(0, min(255, v))) for v in x) for x in out]


STEMC = [ramp(c) for c in ((250, 186, 104), (156, 98, 58), (72, 124, 232), (212, 64, 64), (240, 204, 62))]
CAPC = [ramp(c) for c in ((236, 224, 196), (206, 166, 124), (124, 164, 230), (70, 74, 98), (232, 238, 250))]
CAP_T = [1.2, 1.2, 1.2, 1.8, 0.85]          # keycap wall thickness (mm): thocky thick PBT, clacky thin ABS
TAGC = [(250, 186, 104), (196, 140, 92), (100, 150, 240), (230, 90, 90), (240, 204, 62)]


# ---------------- camera ----------------
ROW = (0, -4, 1.05)
ONE = lambda i: (SX[i], -2, 3.9)
CAMK = [
    (0.0, ROW), (3.3, ROW),
    (3.45, (-80, -6, 1.6)), (3.8, (-80, -6, 1.6)),
    (3.95, (-110, -7, 2.4)), (4.3, (-110, -7, 2.4)),
    (4.45, ONE(C)), (8.6, ONE(C)),
    (9.0, (SX[C] + 15, -3, 5.0)), (10.0, (SX[C] + 15, -3, 5.0)),
    (10.5, ONE(C)), (22.0, ONE(C)),
    (22.75, ONE(U)), (23.0, ONE(U)),
    (23.3, (SX[U] + 15, -4, 5.0)), (24.75, (SX[U] + 15, -4, 5.0)),
    (25.25, ONE(U)), (30.0, ONE(U)),
    (30.75, ONE(L)), (30.8, ONE(L)),
    (31.1, (SX[L] + 6, -3, 5.0)), (32.75, (SX[L] + 6, -3, 5.0)),
    (33.25, ONE(L)), (38.0, ONE(L)),
    (38.75, (96, -6, 2.2)), (46.0, (96, -6, 2.2)),
    (46.75, ROW), (60.1, ROW),
]


def camera(b):
    for j in range(len(CAMK) - 1):
        b0, a = CAMK[j]
        b1, c = CAMK[j + 1]
        if b0 <= b < b1:
            k = ease(seg(b, b0, b1))
            cx, cy, z = (lerp(a[q], c[q], k) for q in range(3))
            break
    else:
        cx, cy, z = CAMK[-1][1]
    cx += 1.0 * math.sin(b * 0.9)
    cy += 0.8 * math.sin(b * 1.3 + 1)
    # punch zoom on the big hits
    for hb, amt in ((52.0, 0.10), (56.0, 0.12)):
        if hb <= b < hb + 1:
            z *= 1 + amt * math.exp(-5 * (b - hb))
    sx = sy = 0.0
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if b - eb > 0.75:
            continue
        amp = {'speedup': 1.5, 'finale': 3.0}.get(n)
        if n == 'key' and k['part'] == 'bottom':
            if k['src'] == 'feat' and k['slow']:
                amp = 1.2
            elif k['i'] == T and eb >= 38:
                amp = 0.9
            if eb in (52.0, 56.0):
                amp = 2.5
        if amp:
            dec = math.exp(-6 * (b - eb))
            sx += amp * dec * math.sin((b - eb) * 70)
            sy += amp * dec * math.cos((b - eb) * 55)
    return cx, cy, z, sx, sy


class View:
    def __init__(self, b):
        self.cx, self.cy, self.z, self.sx, self.sy = camera(b)

    def p(self, x, y):
        return (SCX + (x - self.cx) * self.z + self.sx, SCY + (y - self.cy) * self.z + self.sy)


# ---------------- pixel helpers ----------------
def R(v):
    return int(round(v))


def rect(d, x0, y0, x1, y1, fill=None, outline=None):
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    if x1 < x0 or y1 < y0:
        return
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline)


def shade_idx(t, light=0.32):
    a = (t - 0.5) * math.pi
    n = math.cos(a) * 0.75 + 0.25 * (1 - abs(t - light) * 2.2)
    if t < 0.07 or t > 0.93:
        return 0
    return 4 if n > 0.86 else 3 if n > 0.62 else 2 if n > 0.35 else 1


def vcyl(d, x0, y0, x1, y1, rmp, outline=OUT):
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    w = x1 - x0 + 1
    if w <= 0 or y1 < y0:
        return
    for c in range(w):
        d.line([(x0 + c, y0), (x0 + c, y1)], fill=rmp[shade_idx((c + 0.5) / w)])
    if outline:
        d.rectangle([x0, y0, x1, y1], outline=outline)


def outlined_text(d, xy, s, f, fill, outline=OUT, thick=1):
    x, y = xy
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx or dy:
                d.text((x + dx, y + dy), s, font=f, fill=outline)
    d.text((x, y), s, font=f, fill=fill)


def MP(v, i, x, y):
    return v.p(SX[i] + x * MM, y * MM)


def mrect(d, v, i, x0, y0, x1, y1, fill=None, outline=None):
    a = MP(v, i, x0, y0)
    c = MP(v, i, x1, y1)
    rect(d, a[0], a[1], c[0], c[1], fill, outline)


def mpoly(d, v, i, pts, fill, outline=OUT):
    d.polygon([(R(a), R(c)) for a, c in (MP(v, i, x, y) for x, y in pts)], fill=fill, outline=outline)


# ---------------- background ----------------
_yy, _xx = np.mgrid[0:H, 0:W]
_dist = np.sqrt((_xx - SCX) ** 2 + ((_yy - 330) * 0.9) ** 2)
_bay = np.tile(np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0, (H // 4, W // 4))
random.seed(7)
DUST = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.3, 1.0)) for _ in range(46)]


def background(b, pulse):
    ring = ((_dist - b * 6.0) // 22).astype(int) % 2
    v = np.clip(1.0 - _dist / 430.0, 0, 1)
    q = np.floor(v * 2.2 + ring * 0.55 + pulse * 0.6 * v + _bay).clip(0, 3).astype(int)
    pal = np.array([NAVY0, NAVY1, NAVY2, (32, 40, 80)], dtype=np.uint8)
    warm = np.clip(1.0 - _dist / (265 + 30 * pulse), 0, 1)
    wq = np.floor(warm * 2.6 + ring * 0.6 + _bay * 0.9).clip(0, 3).astype(int)
    wpal = np.array([NAVY1, (44, 30, 56), (70, 40, 58), (98, 54, 58)], dtype=np.uint8)
    rgb = np.where(((warm + _bay * 0.35) > 0.42)[..., None], wpal[wq], pal[q])
    img = Image.fromarray(rgb.astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)
    for (x, y, s) in DUST:
        yy = (y - b * 9 * s) % H
        xx = (x + math.sin(b * 0.7 + y) * 6 * s) % W
        c = (60, 70, 120) if s < 0.7 else (110, 120, 170)
        d.point((R(xx), R(yy)), fill=c)
    return img


# ---------------- the tester (case, plate, pcb, foam) ----------------
random.seed(3)
FOAM_DOTS = [(random.uniform(-28, 28), random.uniform(6.8, 10.6) * MM) for _ in range(70)]
PCB_DOTS = [(random.uniform(-160, 160), random.random() < 0.5) for _ in range(40)]
WOOD = [(random.uniform(-168, 168), random.uniform(11.2, 12.8), random.uniform(6, 22)) for _ in range(40)]


def draw_tester(d, v, b):
    z = v.z
    # case (walnut)
    a = v.p(-172, -1.6 * MM)
    c = v.p(172, 13.2 * MM)
    d.rounded_rectangle([R(a[0]) - 1, R(a[1]) - 1, R(c[0]) + 1, R(c[1]) + 1], radius=R(4 * z), fill=OUT)
    hgt = c[1] - a[1]
    for yy in range(R(a[1]), R(c[1]) + 1):
        t = (yy - a[1]) / max(1, hgt)
        idx = 4 if t < 0.03 else 3 if t < 0.12 else 2 if t < 0.8 else 1
        d.line([(R(a[0]), yy), (R(c[0]), yy)], fill=WALNUT[idx])
    for (wx, wy, wl) in WOOD:          # grain
        p0 = v.p(wx, wy * MM)
        d.line([(R(p0[0]), R(p0[1])), (R(p0[0] + wl * z), R(p0[1]))], fill=WALNUT[1])
    # cavity
    a2 = v.p(-164, 0)
    c2 = v.p(164, 11.0 * MM)
    rect(d, a2[0], a2[1], c2[0], c2[1], fill=CAV_WOOD)
    d.line([(R(a2[0]), R(c2[1])), (R(c2[0]), R(c2[1]))], fill=WALNUT[0])
    # foam under the thocky switch
    fa = v.p(SX[T] - 30, 6.4 * MM)
    fc = v.p(SX[T] + 30, 11.0 * MM)
    rect(d, fa[0], fa[1], fc[0], fc[1], fill=FOAM[1], outline=OUT)
    d.line([(R(fa[0]) + 1, R(fa[1]) + 1), (R(fc[0]) - 1, R(fa[1]) + 1)], fill=FOAM[2])
    for (fx, fy) in FOAM_DOTS:
        p0 = v.p(SX[T] + fx, fy)
        d.point((R(p0[0]), R(p0[1])), fill=FOAM[0])
        if z > 2:
            d.point((R(p0[0]) + 1, R(p0[1])), fill=FOAM[0])
    # PCB
    pa = v.p(-164, 5.0 * MM)
    pc = v.p(164, 6.4 * MM)
    rect(d, pa[0], pa[1], pc[0], pc[1], fill=PCBG[2], outline=OUT)
    d.line([(R(pa[0]) + 1, R(pa[1]) + 1), (R(pc[0]) - 1, R(pa[1]) + 1)], fill=PCBG[3])
    for (px_, gold) in PCB_DOTS:
        p0 = v.p(px_, 5.7 * MM)
        if gold:
            d.point((R(p0[0]), R(p0[1])), fill=GOLD[3])
    # plate
    la = v.p(-166, 0)
    lc = v.p(166, 1.5 * MM)
    for yy in range(R(la[1]), R(lc[1]) + 1):
        t = (yy - la[1]) / max(1, lc[1] - la[1])
        d.line([(R(la[0]), yy), (R(lc[0]), yy)], fill=STEEL[3 if t < 0.3 else 2 if t < 0.75 else 1])
    rect(d, la[0], la[1], lc[0], lc[1], outline=OUT)


def draw_spring(d, v, i, ytop, ybot):
    n = 12
    pts = []
    for k in range(n + 1):
        y = ytop + (ybot - ytop) * k / n
        x = -2.3 if k % 2 == 0 else 2.3
        pts.append(MP(v, i, x, y))
    w = max(1, R(0.32 * MM * v.z))
    d.line([(R(a), R(c)) for a, c in pts], fill=STEEL[1], width=w + 1)
    d.line([(R(a), R(c) - 1) for a, c in pts], fill=STEEL[3], width=w)


def draw_switch(d, v, i, b):
    dm = world_d(i, b)
    z = v.z
    st = STEMC[i]
    cap = CAPC[i]
    jx = 0.0
    if i == C and is_dry(b) and 0.05 < dm < DMAX[C] - 0.05:
        jx = 0.18 * math.sin(b * 97.0)          # dry switch: the stem chatters as it scrapes
    # ---- keycap shell (drawn first, the switch shows through its hollow inside)
    t = CAP_T[i]
    yt = -11.0 + dm
    ysk = -4.6 + dm
    outer = [(-9.0 + jx, ysk), (-6.9 + jx, yt - t), (6.9 + jx, yt - t), (9.0 + jx, ysk)]
    inner = [(-9.0 + t + jx, ysk), (-6.9 + t * 0.85 + jx, yt), (6.9 - t * 0.85 + jx, yt), (9.0 - t + jx, ysk)]
    mpoly(d, v, i, outer, cap[2])
    # walls: lit left, shaded right, bright top rim
    mpoly(d, v, i, [outer[0], outer[1], inner[1], inner[0]], cap[3], outline=None)
    mpoly(d, v, i, [outer[3], outer[2], inner[2], inner[3]], cap[1], outline=None)
    mpoly(d, v, i, [outer[1], outer[2], inner[2], inner[1]], cap[3], outline=None)
    p0, p1 = MP(v, i, -6.6 + jx, yt - t), MP(v, i, 6.6 + jx, yt - t)
    d.line([(R(p0[0]), R(p0[1]) + 1), (R(p1[0]), R(p1[1]) + 1)], fill=cap[4])
    mpoly(d, v, i, inner, CAV)
    mpoly(d, v, i, outer, None)
    # ---- bottom housing
    mrect(d, v, i, -7.0, 0.0, 7.0, 5.0, fill=BH[1], outline=OUT)
    mrect(d, v, i, -6.3, 0.0, 6.3, 4.4, fill=CAV)
    for sg in (-1, 1):
        mrect(d, v, i, sg * 1.5 if sg > 0 else -2.5, 2.6, 2.5 if sg > 0 else -1.5, 4.4, fill=BH[2], outline=OUT)
    if i != K:
        mrect(d, v, i, -1.2, 4.4, 1.2, 5.0, fill=CAV)
    # ---- top housing (smoky translucent)
    mpoly(d, v, i, [(-7.0, 0), (-6.0, -6.6), (6.0, -6.6), (7.0, 0)], TH[2])
    mpoly(d, v, i, [(-6.4, 0), (-5.45, -6.0), (5.45, -6.0), (6.4, 0)], CAV, outline=None)
    mrect(d, v, i, -2.3, -6.6, 2.3, -6.0, fill=CAV)
    a, c = MP(v, i, -6.0, -6.6), MP(v, i, 6.0, -6.6)
    d.line([(R(a[0]) + 1, R(a[1]) + 1), (R(c[0]) - 1, R(c[1]) + 1)], fill=TH[3])
    # ---- contacts: fixed leaf (behind)
    mrect(d, v, i, 4.15, -1.6, 4.5, 4.4, fill=LEAF_D)
    # ---- spring + stem
    draw_spring(d, v, i, -1.4 + dm, 4.4)
    pole_bot = (0.8 if i == K else 0.6) + dm
    a, c = MP(v, i, -1.0 + jx, -1.4 + dm), MP(v, i, 1.0 + jx, pole_bot)
    vcyl(d, a[0], a[1], c[0], c[1], st)
    a, c = MP(v, i, -3.2 + jx, -6.0 + dm), MP(v, i, 3.2 + jx, -1.4 + dm)
    vcyl(d, a[0], a[1], c[0], c[1], st)
    # leg (holds the leaf open)
    leg = [(3.2, -2.4), (5.2, -2.2), (5.2, -0.2), (3.2, 0.0)]
    mpoly(d, v, i, [(x + jx, y + dm) for x, y in leg], st[2])
    if i == U:
        mpoly(d, v, i, [(5.2 + jx, -2.15 + dm), (5.85 + jx, -1.6 + dm), (5.2 + jx, -1.05 + dm)], st[3])
    # cross (through the housing top, into the keycap)
    a, c = MP(v, i, -1.9 + jx, yt), MP(v, i, 1.9 + jx, -6.0 + dm)
    vcyl(d, a[0], a[1], c[0], c[1], st)
    # lube: glossy streaks once applied
    if i in (C, T) and (b >= 17.25 or i == T or not (14.0 <= b < 22.0)):
        if i == C and 14.0 <= b < 17.25:
            pass
        else:
            for yy in (-5.2, -4.0, -2.8):
                g0, g1 = MP(v, i, -2.8 + jx, yy + dm), MP(v, i, -2.8 + jx, yy + 0.6 + dm)
                d.line([(R(g0[0]), R(g0[1])), (R(g1[0]), R(g1[1]))], fill=(255, 255, 255))
    # clicky: click jacket
    if i == L:
        jd = jacket_d(dm)
        jc = [(240, 242, 250), (200, 204, 220)]
        for sg in (-1, 1):
            x0, x1 = (-3.75, -3.2) if sg < 0 else (3.2, 3.75)
            mrect(d, v, i, x0, -1.9 + jd, x1, -0.5 + jd, fill=jc[0], outline=OUT)
        mrect(d, v, i, -3.2, -0.9 + jd, 3.2, -0.5 + jd, fill=jc[1], outline=OUT)
    # moving leaf
    hold = leaf_hold(i, dm)
    pts = [(6.0, 4.4), (6.0, 1.6), (4.55 + 0.75 * hold, -0.4), (5.25 + 0.75 * hold, -1.8)]
    sp = [MP(v, i, x, y) for x, y in pts]
    w = max(1, R(0.35 * MM * z))
    d.line([(R(a), R(c)) for a, c in sp], fill=OUT, width=w + 2)
    d.line([(R(a), R(c)) for a, c in sp], fill=LEAF, width=w)
    return dm, hold


# ---------------- overlays (shared look with the lock video) ----------------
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
    d.line([(x0 + 1, y0 + 1), (x0 + w - 1, y0 + 1)], fill=(240, 110, 90))
    pixfont.draw_text(img, x0 + 7, y0 + 3, text, CREAM if t > 0.12 else (255, 255, 255), bold=True, shadow=RED_D)
    return y0 + 14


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
    ly = max(122, min(490, ly))
    grow = ease(t / 0.25)
    tx = lx + (tw + 10 if off[0] < 0 else 0)
    ex, ey = ax + (tx - ax) * grow, ay + (ly + 6 - ay) * grow
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=OUT, width=3)
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=CREAM, width=1)
    d.rectangle([R(ax) - 2, R(ay) - 2, R(ax) + 2, R(ay) + 2], fill=OUT)
    d.rectangle([R(ax) - 1, R(ay) - 1, R(ax) + 1, R(ay) + 1], fill=CREAM)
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
    """comic word that pops in and fades."""
    if not (0 <= t < life):
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    p = ease_back(t / 0.2)
    tw = pixfont.text_width(text, scale, True)
    xx = R(x - tw / 2)
    yy = R(y - 8 * p)
    for dx in (-2, -1, 0, 1, 2):
        for dy in (-2, -1, 0, 1, 2):
            if dx or dy:
                pixfont.draw_text(lay, xx + dx, yy + dy, text, OUT, scale=scale, bold=True)
    pixfont.draw_text(lay, xx, yy, text, col, scale=scale, bold=True)
    if t > life - 0.3:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (life - t) / 0.3)))
    img.alpha_composite(lay)


def last_hit(b):
    best = None
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n == 'key' and k['part'] in ('bottom', 'click'):
            best = (eb, k)
    return best


def draw_hud(img, b):
    d = ImageDraw.Draw(img)
    st, txt, lvl = speed_at(b)
    flash = (b - st) < 0.25 and txt.startswith('x2')
    x0, y0 = 12, 24
    rect(d, x0 - 1, y0 - 1, x0 + 101, y0 + 15, fill=OUT)
    rect(d, x0, y0, x0 + 100, y0 + 14, fill=(255, 255, 230) if flash else (255, 206, 64))
    rect(d, x0, y0, x0 + 3, y0 + 14, fill=RED)
    d.line([(x0 + 4, y0 + 1), (x0 + 99, y0 + 1)], fill=(255, 240, 170))
    tw = pixfont.text_width(txt, 1, bold=True)
    pixfont.draw_text(img, x0 + 4 + (96 - tw) // 2, y0 + 4, txt, (176, 36, 30), bold=True)
    mx0 = 118
    rect(d, mx0 - 1, y0 - 3, mx0 + 91, y0 + 17, fill=OUT)
    rect(d, mx0, y0 - 2, mx0 + 90, y0 + 16, fill=(20, 22, 40))
    for k in range(8):
        hgt = 4 + k * 1.4
        bx = mx0 + 5 + k * 10.5
        lit = k < lvl
        rect(d, bx, y0 + 13 - hgt, bx + 6, y0 + 13, fill=(GOLD[3] if k < 7 else (255, 120, 80)) if lit else (52, 56, 80))
    # SOUND LCD: the name of the last key sound
    bx0 = 216
    rect(d, bx0 - 1, y0 - 1, bx0 + 133, y0 + 15, fill=OUT)
    rect(d, bx0, y0, bx0 + 132, y0 + 14, fill=(255, 206, 64))
    pixfont.draw_text(img, bx0 + 5, y0 + 4, "SOUND", (120, 60, 20), bold=True)
    rect(d, bx0 + 48, y0 + 2, bx0 + 128, y0 + 12, fill=TEAL_BG)
    lh = last_hit(b)
    if lh and b >= 0.0:
        eb, k = lh
        word = WORDS[k['i']]
        fresh = b - eb < 0.15
        col = (255, 255, 255) if fresh else TAGC[k['i']]
        pixfont.draw_text(img, bx0 + 88 - pixfont.text_width(word, 1, True) // 2, y0 + 4, word, col, bold=True)


def draw_minikeys(img, b):
    """mini keyboard: shows which key is playing the beat."""
    if not (4.3 <= b < 46.0):
        return
    a = min(1.0, (b - 4.3) / 0.4, (46.0 - b) / 0.3)
    d = ImageDraw.Draw(img)
    y0 = 604 + R(20 * (1 - ease_back(a)))
    rect(d, 72, y0 - 6, 288, y0 + 22, fill=OUT)
    rect(d, 73, y0 - 5, 287, y0 + 21, fill=WALNUT[1])
    d.line([(74, y0 - 4), (286, y0 - 4)], fill=WALNUT[3])
    for i in range(5):
        gd = travel(i, b, 'groove') / DMAX[i]
        x = 82 + i * 42
        dy = R(3 * gd)
        cap = CAPC[i]
        rect(d, x - 1, y0 - 1 + dy, x + 33, y0 + 15 + dy, fill=OUT)
        rect(d, x, y0 + dy, x + 32, y0 + 14 + dy, fill=cap[2])
        rect(d, x + 3, y0 + 1 + dy, x + 29, y0 + 10 + dy, fill=cap[3])
        d.line([(x + 4, y0 + 2 + dy), (x + 28, y0 + 2 + dy)], fill=cap[4])
        if gd > 0.5:
            d.rectangle([x - 2, y0 - 2 + dy, x + 34, y0 + 16 + dy], outline=TAGC[i])
        rect(d, x + 13, y0 + 16, x + 19, y0 + 19, fill=TAGC[i])


def inset_frame(img, x0, y0, x1, y1, title):
    d = ImageDraw.Draw(img)
    rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
    rect(d, x0, y0, x1, y1, fill=NAVY0)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], outline=GOLD[2])
    pixfont.draw_text(img, x0 + 5, y0 + 4, title, CREAM_D, bold=True)
    return d


def draw_force(img, b, i, dm):
    vis = min(1.0, (b - 14.5) / 0.3)
    yo = int((1 - ease_back(vis)) * 40)
    x0, y0, x1, y1 = 14, 508 + yo, 166, 592 + yo
    d = inset_frame(img, x0, y0, x1, y1, "FORCE")
    pixfont.draw_text(img, x1 - 44, y1 - 10, "TRAVEL", (120, 130, 170), bold=False)
    gx0, gy0, gx1, gy1 = x0 + 10, y0 + 16, x1 - 8, y1 - 14
    d.line([(gx0, gy0), (gx0, gy1), (gx1, gy1)], fill=(90, 100, 140))
    cx2 = gx0 + (gx1 - gx0) * CONTACT_MM / 4.0
    for yy in range(gy0, gy1, 3):
        d.point((R(cx2), yy), fill=(70, 200, 120))

    def P(dd):
        f = force(i, dd)
        return (gx0 + (gx1 - gx0) * dd / 4.0, gy1 - (gy1 - gy0) * (f - 25) / 60.0)
    pts = [P(k / 40 * 4.0) for k in range(41)]
    d.line([(R(a), R(c)) for a, c in pts], fill=TAGC[i], width=2)
    px_, py_ = P(dm)
    d.ellipse([R(px_) - 3, R(py_) - 3, R(px_) + 3, R(py_) + 3], fill=(255, 255, 255), outline=OUT)
    tag = {C: "NO BUMP", U: "BUMP", L: "SNAP"}.get(i)
    if tag:
        pixfont.draw_text(img, gx0 + 38, gy0 + 1, tag, TAGC[i], bold=True)


def draw_monitor(img, b, x0, y0, x1, y1, text, title="SCREEN"):
    d = inset_frame(img, x0, y0, x1, y1, title)
    rect(d, x0 + 6, y0 + 15, x1 - 6, y1 - 6, fill=(10, 30, 26))
    cur = "_" if int(b * 2) % 2 == 0 else " "
    s = "> " + text + cur
    maxc = int((x1 - x0 - 18) / 7)
    if len(s) > maxc:
        s = s[-maxc:]
    pixfont.draw_text(img, x0 + 10, y0 + 20 + (y1 - y0 - 32) // 2, s, GREEN, bold=True)


TYPE_TEXT = "THOCK OR CLACK? "
TYPE_TIMES = sorted(eb for (eb, n, k) in EVENTS if n == 'key' and k['part'] == 'contact' and k['src'] == 'groove'
                    and 46.5 <= eb < 56.0)


def typed(b):
    n = sum(1 for eb in TYPE_TIMES if eb <= b)
    return (TYPE_TEXT * 8)[:n]


LABELS = [
    (6.5, 14.0, "KEYCAP", lambda b: (SX[C] + 6 * MM, (-11.0 - 1.2 + world_d(C, b)) * MM), (26, -26)),
    (7.25, 14.0, "STEM", lambda b: (SX[C] - 1.9 * MM, (-8.0 + world_d(C, b)) * MM), (-40, -6)),
    (8.0, 14.0, "SPRING", lambda b: (SX[C] - 2.3 * MM, 2.6 * MM), (-44, 6)),
    (8.6, 14.0, "METAL LEAVES", lambda b: (SX[C] + 6.0 * MM, 2.6 * MM), (22, 26)),
    (16.6, 22.0, "LUBE", lambda b: (SX[C] - 2.8 * MM, (-4.0 + world_d(C, b)) * MM), (-44, -20)),
    (23.25, 30.0, "BUMP", lambda b: (SX[U] + 5.8 * MM, (-1.6 + world_d(U, b)) * MM), (26, 18)),
    (31.0, 38.0, "CLICK JACKET", lambda b: (SX[L] - 3.75 * MM, (-1.2 + jacket_d(world_d(L, b))) * MM), (-36, 26)),
    (39.25, 46.0, "THICK PBT CAP", lambda b: (SX[T] - 7.6 * MM, (-7.0 + world_d(T, b)) * MM), (-14, 30)),
    (39.75, 46.0, "FOAM", lambda b: (SX[T] - 6 * MM, 9.0 * MM), (-30, 30)),
    (40.25, 46.0, "THIN ABS CAP", lambda b: (SX[K] + 5 * MM, (-11.9 + world_d(K, b)) * MM), (10, -50)),
    (40.75, 46.0, "HOLLOW CASE", lambda b: (SX[K] + 4 * MM, 9.0 * MM), (14, 34)),
]


def render_frame(b):
    pulse = math.exp(-6 * (b % 1.0)) * (0.5 if b < 46 else 1.0)
    if 46.0 <= b < 51.75:
        rate = 1.0 if b < 48 else 2.0 if b < 50 else 4.0
        pulse = math.exp(-7 * ((b * rate) % 1.0)) * (0.6 + 0.12 * (b - 46))
    if 52.0 <= b < 56.0:
        pulse = 1.3 * math.exp(-7 * ((b * 2) % 1.0))
    for sb in SPEEDUPS:
        if sb <= b < sb + 1:
            pulse = max(pulse, 0.9 * math.exp(-5 * (b - sb)))
    img = background(b, pulse).convert('RGBA')
    v = View(b)
    d = ImageDraw.Draw(img)
    # parallax grid
    gz = v.z * 0.7
    step = 40 * gz
    gcol = (34, 42, 84)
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
    # contact shadow
    sa, sb_ = v.p(-176, 13.6 * MM), v.p(176, 13.6 * MM + 14)
    for k in range(max(0, R(sa[1])), min(H, R(sb_[1]))):
        for xx in range(max(0, R(sa[0])), min(W, R(sb_[0]))):
            if (xx + k) % 2 == 0:
                d.point((xx, k), fill=NAVY0)

    draw_tester(d, v, b)
    states = [draw_switch(d, v, i, b) for i in range(5)]

    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    # contact sparks + glow when the leaves touch
    for i in range(5):
        dm, hold = states[i]
        if hold < 0.05 and dm > 0:
            gx, gy = MP(v, i, 4.5, -0.4)
            r_ = max(2, R(1.0 * MM * v.z * 0.5))
            fd.ellipse([R(gx) - r_, R(gy) - r_, R(gx) + r_, R(gy) + r_], fill=(120, 255, 170, 150))
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n != 'key':
            continue
        t = b - eb
        i = k['i']
        if k['part'] == 'contact' and k['src'] == 'feat' and k['slow'] and t < 0.6:
            gx, gy = MP(v, i, 4.5, -0.4)
            sparks(fx, gx, gy, t / 0.6, (180, 255, 200), n=12, seed=int(eb * 10), spread=30)
        if k['part'] == 'bottom' and t < 0.5:
            big = eb in (52.0, 56.0)
            if k['src'] == 'feat' and k['slow'] or big:
                gx, gy = MP(v, i, 0, -4.6 + DMAX[i])
                ring_burst(fx, R(gx), R(gy), t / 0.5, (255, 230, 150), 6, 70 if big else 50)
                sparks(fx, gx, gy, t / 0.5, (255, 220, 140), n=12, seed=int(eb * 10) + i, spread=40)
        # sound waves bouncing inside the hollow clacky case vs. dead in the foam
        if i == K and k['part'] == 'bottom' and 38 <= eb < 56 and t < 0.45:
            cx_, cy_ = MP(v, K, 0, 8.6)
            for j in range(3):
                tt = t / 0.45 - j * 0.15
                if 0 <= tt < 1:
                    r_ = (4 + 22 * tt) * v.z
                    fd.arc([cx_ - r_, cy_ - r_ * 0.45, cx_ + r_, cy_ + r_ * 0.45], 0, 360,
                           fill=(255, 230, 120, int(200 * (1 - tt))), width=1)
    # speedup rings
    for sb in SPEEDUPS:
        tt = (b - sb) / 0.8
        ring_burst(fx, SCX, 300, tt, (255, 230, 150), 20, 200)
        ring_burst(fx, SCX, 300, tt - 0.15, (255, 255, 255), 10, 150)
    # lube drops (Q2)
    if 16.9 <= b < 17.9:
        for j in range(3):
            tt = (b - (17.0 + j * 0.25)) / 0.45
            if 0 <= tt < 1:
                gx, gy0 = MP(v, C, -2.8 + j * 0.4, -15.0)
                gy1 = MP(v, C, 0, -6.2)[1]
                yy = gy0 + (gy1 - gy0) * ease_in(tt)
                fd.ellipse([R(gx) - 3, R(yy) - 4, R(gx) + 3, R(yy) + 3], fill=(150, 220, 255, 255), outline=OUT + (255,))
                fd.point((R(gx) - 1, R(yy) - 2), fill=(255, 255, 255, 255))
    img.alpha_composite(fx)

    # travel ruler (Q1-Q4)
    feat_i = C if b < 22 else U if b < 30 else L if b < 38 else None
    if 6.0 <= b < 38.0 and feat_i is not None:
        dm = states[feat_i][0]
        rx = -11.5
        for mm in range(5):
            a = MP(v, feat_i, rx, -4.6 + mm)
            col = YEL if mm == 2 else (200, 200, 230)
            d.line([(R(a[0]) - (5 if mm in (0, 2, 4) else 3), R(a[1])), (R(a[0]), R(a[1]))], fill=col)
        a = MP(v, feat_i, rx, -4.6)
        c = MP(v, feat_i, rx, -0.6)
        d.line([(R(a[0]), R(a[1])), (R(c[0]), R(c[1]))], fill=(200, 200, 230))
        mk = MP(v, feat_i, rx, -4.6 + dm)
        d.polygon([(R(mk[0]) + 1, R(mk[1])), (R(mk[0]) + 7, R(mk[1]) - 4), (R(mk[0]) + 7, R(mk[1]) + 4)],
                  fill=YEL if dm >= CONTACT_MM else CREAM, outline=OUT)
        s = f"{dm:.1f} MM"
        tw = pixfont.text_width(s, 1, True)
        tx = max(4, R(mk[0]) - tw - 12)
        rect(d, tx - 3, R(mk[1]) - 6, tx + tw + 3, R(mk[1]) + 6, fill=(28, 24, 44), outline=OUT)
        pixfont.draw_text(img, tx, R(mk[1]) - 3, s, YEL if dm >= CONTACT_MM else CREAM, bold=True)

    # labels
    for (lb0, lb1, text, anchor, off) in LABELS:
        if lb0 <= b < lb1:
            draw_label(img, v, b, lb0, text, anchor(b), off)

    # insets
    if 8.6 <= b < 14.0:
        yo = int((1 - ease_back(min(1, (b - 8.6) / 0.3))) * 40)
        draw_monitor(img, b, 14, 512 + yo, 166, 584 + yo, "A" if b >= 9.0 else "")
    if 14.5 <= b < 38.0:
        i = C if b < 22 else U if b < 30 else L
        draw_force(img, b, i, states[i][0])
    if 46.5 <= b < 56.0:
        yo = int((1 - ease_back(min(1, (b - 46.5) / 0.3))) * 40)
        draw_monitor(img, b, 40, 430 + yo, 320, 482 + yo, typed(b), title="TYPING")
    draw_minikeys(img, b)

    # word pops
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        t = b - eb
        if n != 'key' or t > 1.2:
            continue
        i, part, src = k['i'], k['part'], k['src']
        if src == 'feat':
            if part == 'click' and 30 <= eb < 38:
                gx, gy = MP(v, L, 9, -6)
                pop_word(img, min(W - 50, gx + 30), gy, "CLICK!", t, CREAM)
            elif part == 'bump' and 22 <= eb < 30:
                gx, gy = MP(v, U, 9, -4)
                pop_word(img, min(W - 50, gx + 26), gy, "BUMP!", t, CREAM)
            elif part == 'bottom' and i in (T, K) and 38 <= eb < 46:
                gx, gy = MP(v, i, 0, -14 + DMAX[i])
                pop_word(img, gx, gy - 14, WORDS[i] + "!", t, TAGC[i], scale=2, life=0.6 if eb >= 43 else 1.0)
            elif part == 'bottom' and i == C and eb in (16.0, 19.0, 21.0):
                gx, gy = MP(v, C, 0, -15)
                pop_word(img, gx, gy - 10, "SCRATCHY" if eb == 16.0 else "CREAMY!", t,
                         (255, 120, 90) if eb == 16.0 else CREAM)
            elif part == 'bottom' and i == C and eb == 11.0:
                gx, gy = MP(v, C, 0, -15)
                pop_word(img, gx, gy - 10, "BOTTOM OUT", t, CREAM)
        elif part == 'bottom' and (b < 2.75 or 46.0 <= b < 56.0) and t < 0.45:
            gx, gy = MP(v, i, 0, -13)
            pop_word(img, gx, gy - 6, WORDS[i], t, TAGC[i], scale=1, life=0.45)
    if 9.0 <= b < 10.2:
        gx, gy = MP(v, C, 6, -1)
        pop_word(img, min(W - 60, gx + 30), gy - 30, "PRESSED!", b - 9.0, GREEN, life=1.2)
    if 14.75 <= b < 17.0 and is_dry(b) and (b < 16.0 or 16.25 <= b):
        if int(b * 8) % 2 == 0:
            gx, gy = MP(v, C, -4, -9)
            pixfont.draw_text(img, R(gx) - 70, R(gy), "SCRATCH", (255, 120, 90), bold=True, shadow=OUT)

    # name tags under the tester (row view)
    if v.z < 1.3:
        for i in range(5):
            gx, gy = v.p(SX[i], 13.2 * MM + 10)
            s = NAMES[i]
            tw = pixfont.text_width(s, 1, True)
            rect(d, R(gx - tw / 2) - 4, R(gy) - 2, R(gx + tw / 2) + 4, R(gy) + 10, fill=OUT)
            rect(d, R(gx - tw / 2) - 3, R(gy) - 1, R(gx + tw / 2) + 3, R(gy) + 9, fill=(28, 24, 44))
            pixfont.draw_text(img, R(gx - tw / 2), R(gy) + 1, s, TAGC[i], bold=True)

    # x2 stickers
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

    # cards
    in_hook = any(a <= b < c for a, c in HOOK_SPANS)
    if in_hook:
        hb0 = 0.0 if b < 30 else 59.0
        bb = b if hb0 else b + 1.0
        bottom = draw_card(img, bb, hb0, "WHY DO KEYS SOUND\nSO DIFFERENT?", big=True, keyword="SOUND")
        draw_strip(img, bb, hb0 + 0.15, "CREAMY, CLACKY, THOCKY OR CLICKY?", bottom)
    else:
        for (cb0, cb1, num, title, sub, subb) in CARDS:
            if cb0 <= b < cb1:
                start = cb0 + (0.25 if num and cb0 in SPEEDUPS else 0)
                if b >= start:
                    bottom = draw_card(img, b, start, title, num=num)
                    if sub and b >= subb:
                        bottom = draw_strip(img, b, subb, sub, bottom)
                        if STRIP2[0] <= b < STRIP2[1]:
                            draw_strip(img, b, STRIP2[0], STRIP2[2], bottom - 2, color=(70, 90, 170))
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

    # follow panel + comment prompt
    if 56.0 <= b < 58.6:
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
        tw = ld.textlength("FOLLOW", font=f)
        outlined_text(ld, ((W - tw) / 2, y0 + 14), "FOLLOW", f, GOLD[3], thick=2)
        rect(ld, x0 + 40, y0 + 62, x1 - 40, y0 + 76, fill=RED + (255,))
        pixfont.draw_text(lay, (W - pixfont.text_width("FOR MORE", 1, True)) // 2, R(y0 + 66), "FOR MORE", CREAM, bold=True)
        s3 = "HOW THINGS WORK"
        pixfont.draw_text(lay, (W - pixfont.text_width(s3, 2, True)) // 2, R(y0 + 88), s3, CREAM, scale=2, bold=True,
                          shadow=OUT)
        img.alpha_composite(lay)
        if b >= 56.5:
            draw_strip(img, b, 56.5, "COMMENT: THOCK OR CLACK?", R(y1) + 6, color=(70, 90, 170))

    # finale confetti
    if 56.0 <= b < 58.6:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        t = b - 56.0
        rnd = random.Random(42)
        cols = [YEL, RED, TEAL, GREEN, CREAM, (255, 140, 200), (120, 170, 255)]
        for k in range(90):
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
        for j, (bx_, by_) in enumerate(((90, 200), (270, 230), (180, 150))):
            ring_burst(lay, bx_, by_, (t - j * 0.08) / 0.7, (255, 230, 150), 6, 90)
            sparks(lay, bx_, by_, (t - j * 0.08) / 0.8, (255, 240, 180), n=16, seed=20 + j, spread=70)
        img.alpha_composite(lay)

    if 51.75 <= b < 52.0:
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 8, 120)))

    draw_hud(img, b)

    if 2.8 <= b < 3.3:
        arr = np.array(img)
        rnd = random.Random(int(b * 30))
        for _ in range(7):
            y = rnd.randrange(0, H - 6)
            hgt = rnd.randrange(2, 7)
            arr[y:y + hgt] = np.roll(arr[y:y + hgt], rnd.randrange(-14, 14), axis=1)
        img = Image.fromarray(arr, 'RGBA')

    fl = 0.0
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if b - eb >= 0.3:
            continue
        if n in ('speedup', 'finale'):
            fl = max(fl, 0.32 * (1 - (b - eb) / 0.3))
        if n == 'pressed':
            fl = max(fl, 0.15 * (1 - (b - eb) / 0.3))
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
        cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-tune', 'animation']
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
