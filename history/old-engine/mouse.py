"""HOW DOES YOUR MOUSE KNOW IT MOVED?  (PC parts #4) -- Logitech G PRO X SUPERLIGHT 2 (white).
  python mouse.py --sheet 0,9,17 sheet.png      python mouse.py --audio mouse_audio.wav
  python mouse.py --video mouse.mp4 --audio mouse_audio.wav

Storyboard (beats, 120 BPM):
  0-2.5   HOOK  flick, CLICK, target pops on the screen, flick back, CLICK
  2.5-6   TOO FAST TO SEE: rewind, slow-mo flick, CLICK at 5.75
  6-14    1 HOW DOES IT SEE?            x-ray -> side cut: light, lens, camera chip; photos of the desk, one per tick
  14-22   2 HOW DOES IT KNOW IT MOVED?  photo BEFORE vs AFTER, slide one over the other until it matches
  22-30   3 WHAT IS DPI?                move exactly 1 inch at 400 / 800 / 1600 DPI, cursor moves 400 / 800 / 1600 px
  30-38   4 HOW DOES A CLICK WORK?      optical switch: a blade breaks a light beam
  38-46   5 HOW DOES IT REACH THE PC?   wireless reports 125 -> 1,000 -> 8,000 a second
  46-52   ALL TOGETHER (build)          flicks on the beat | 51.75 short breath
  52-56   REAL SPEED (drop)             a target on every half beat; each hit sings the tune
  56-58   FINAL HIT + FOLLOW            "COMMENT: WHAT DPI DO YOU USE?"
HUD POLL readout is the progress bar: 125 HZ at 64x slower ... 8000 HZ at real speed.
The famous model is only the LOOK (an easter egg). It is never named in cards, labels or prompts.
"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "HOW DOES IT SEE?", "A TINY CAMERA UNDERNEATH", 9.0),
    (14.0, 22.0, 2, "HOW DOES IT KNOW IT MOVED?", "IT COMPARES TWO PHOTOS", 16.0),
    (22.0, 30.0, 3, "WHAT IS DPI?", "DOTS PER INCH", 24.5),
    (30.0, 38.0, 4, "HOW DOES A CLICK WORK?", "A BEAM OF LIGHT GETS BLOCKED", 32.0),
    (38.0, 46.0, 5, "HOW DOES IT REACH THE PC?", "UP TO 8,000 REPORTS A SECOND", 42.5),
    (46.0, 52.0, None, "ALL TOGETHER", "SEE, COMPARE, SEND, REPEAT", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "8,000 REPORTS EVERY SECOND", 52.0),
]
STRIP2 = [(11.0, 14.0, "IT PHOTOGRAPHS YOUR DESK"),
          (19.5, 22.0, "THOUSANDS OF TIMES A SECOND"),
          (26.75, 30.0, "800 DPI = 800 PIXELS PER INCH"),
          (34.5, 38.0, "NO METAL = NO DOUBLE-CLICK BUG"),
          (44.0, 46.0, "WIRELESS, BUT NO LAG")]
POLL = {"REAL SPEED": "8000 HZ", "REWIND": "8000 HZ", "4x SLOWER": "2000 HZ", "16x SLOWER": "500 HZ",
        "64x SLOWER": "125 HZ", "32x SLOWER": "250 HZ", "8x SLOWER": "1000 HZ", "2x SLOWER": "4000 HZ"}


def poll_text(b):
    st, txt, lvl = speed_at(b)
    if txt in POLL:
        return POLL[txt]
    nxt = [s for s in SPEED if s[0] > b]
    return POLL.get(nxt[0][1], "8000 HZ") if nxt else "8000 HZ"


# ======================= TIMING =======================
REST = (-18, 2)
HIT1, HIT2 = (22, -3), (-6, 4)
HOOK_FL = [(0.4, 0.65, 0.9, HIT1), (1.4, 1.65, 1.9, HIT2)]
REPLAY = (4.3, 5.5, 5.75, HIT1)
_r = random.Random(5)
TOG_FL, DROP_FL = [], []
side = 1
clicks = [47.0, 48.0, 48.5, 49.0, 49.5] + [50.0 + j * 0.25 for j in range(7)]
for j, c in enumerate(clicks):
    step = (clicks[j + 1] - c) if j + 1 < len(clicks) else 0.25
    dur = min(0.2, step * 0.6)
    pos = (side * _r.uniform(10, 30), _r.uniform(-12, 12))
    side = -side
    TOG_FL.append((c - dur - 0.02, c - 0.02, c, pos))
for j in range(8):
    c = 52.0 + j * 0.5
    pos = (side * _r.uniform(10, 30), _r.uniform(-12, 12))
    side = -side
    DROP_FL.append((c - 0.22, c - 0.03, c, pos))
FLICKS = HOOK_FL + [REPLAY] + TOG_FL + DROP_FL

TARGETS = [(-1.0, 0.9, HIT1), (0.9, 1.9, HIT2), (3.3, 5.75, HIT1)]
prev = 46.6
for (s, e, c, pos) in TOG_FL + DROP_FL:
    TARGETS.append((prev, c, pos))
    prev = c
TARGETS.append((58.6, 60.9, HIT1))


def _mouse_keys():
    K = [(0.0, REST)]

    def fl(s, e, pos):
        K.append((s, K[-1][1]))
        K.append((e, pos))
    for (s, e, c, pos) in HOOK_FL:
        fl(s, e, pos)
    K.append((2.5, K[-1][1]))
    K.append((3.3, REST))
    fl(REPLAY[0], REPLAY[1], REPLAY[3])
    L, Rr = (-12.7, 0), (12.7, 0)
    K += [(21.999, HIT1), (22.0, L), (23.0, L), (24.0, Rr), (24.25, Rr), (24.75, L), (25.5, L), (26.5, Rr), (27.0, Rr),
          (27.5, L), (28.0, L), (29.0, Rr), (37.999, Rr),
          (38.0, (-30, 10)), (40.0, (-22, 4)), (42.0, (-34, 14)), (44.0, (-24, 6)), (46.0, REST)]
    for (s, e, c, pos) in TOG_FL + DROP_FL:
        fl(s, e, pos)
    K += [(58.5, K[-1][1]), (59.0, REST), (61.0, REST)]
    return K


MKEYS = _mouse_keys()


def mouse_xy(b):
    K = MKEYS
    for j in range(len(K) - 1):
        b0, a = K[j]
        b1, c = K[j + 1]
        if b0 <= b < b1:
            k = ease(seg(b, b0, b1))
            return (lerp(a[0], c[0], k), lerp(a[1], c[1], k))
    return K[-1][1]


def dpi_at(b):
    return 400 if b < 25.0 else 800 if b < 27.75 else 1600


SHOTS1 = [8.0 + j for j in range(6)]
SHOTS_LIVE = [19.5 + j * 0.25 for j in range(10)]
TRIES = [(16.0, (0, 0)), (16.5, (1, 0)), (17.0, (2, 0)), (17.5, (3, 0)), (18.0, (3, -1))]
PRESSES = [(31.25, 1.0, 0.6), (32.5, 0.5, 0.06), (33.5, 0.5, 0.06), (34.0, 0.5, 0.06), (35.0, 0.5, 0.06),
           (36.0, 0.25, 0.04), (36.5, 0.25, 0.04), (37.0, 0.25, 0.04), (37.5, 0.25, 0.04)]


def press_amt(b):
    for (t, dur, rise) in PRESSES:
        if t <= b < t + dur + 0.08:
            if b < t + rise:
                return ease(seg(b, t, t + rise))
            if b < t + dur:
                return 1.0
            return 1 - seg(b, t + dur, t + dur + 0.08)
    return 0.0


def click_time(t, rise):
    return t + rise * 0.55


def packet_times():
    P = []
    b = 38.5
    while b < 46.6:
        P.append(b)
        b += 1.0 if b < 40.5 else 0.25 if b < 42.5 else 0.0625
    return P


PKTS = packet_times()


# ======================= EVENTS =======================
def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    for (s, e, c, pos) in FLICKS:
        add(s, 'flick', dur=e - s)
        add(c, 'click', slow=(c == 5.75), drop=(c >= 52.0), tog=(46 <= c < 52))
    add(58.5, 'flick', dur=0.5)
    add(6.25, 'xray')
    add(6.75, 'dive')
    for j, bb in enumerate((7.4, 7.7, 8.0)):
        add(bb, 'label', i=j)
    for i, t in enumerate(SHOTS1):
        add(t, 'shot', i=i)
    add(15.0, 'shot', i=0)
    add(15.5, 'shot', i=1)
    for j, (t, off) in enumerate(TRIES):
        add(t, 'try', j=j, ok=(j == len(TRIES) - 1))
    for j, t in enumerate(SHOTS_LIVE):
        add(t, 'shot', i=j, fast=True)
    for bb in (9.0, 11.0, 16.0, 19.5, 24.5, 26.75, 32.0, 34.5, 42.5, 44.0, 47.0):
        add(bb, 'sub_pop')
    add(22.6, 'dpi', lvl=1)
    add(25.0, 'dpi', lvl=2)
    add(27.75, 'dpi', lvl=3)
    for (t, d_) in ((23.0, 1.0), (24.25, 0.5), (25.5, 1.0), (27.0, 0.5), (28.0, 1.0)):
        add(t, 'glide', dur=d_)
    for j, bb in enumerate((30.5, 30.9, 31.3)):
        add(bb, 'label', i=3 + j)
    for j, (t, dur, rise) in enumerate(PRESSES):
        add(click_time(t, rise), 'press', j=j, slow=(j == 0))
        add(t + dur, 'release', j=j)
    for t in PKTS:
        if t < 42.5:
            add(t + 0.75, 'packet', fast=t >= 40.5)
    add(40.5, 'rate', lvl=2)
    add(42.5, 'rate', lvl=3)
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()


def scene_of(b):
    if 7.0 <= b < 22.0:
        return 'sensor'
    if 30.0 <= b < 38.0:
        return 'switch'
    return 'desk'


SHK = lambda b: [(eb, {'click': 1.2 if k.get('drop') or k.get('slow') else 0.6, 'speedup': 1.5, 'finale': 3.0,
                       'press': 1.0, 'try': 0}.get(n, 0)) for (eb, n, k) in EVENTS if eb <= b and b - eb < 0.75]
DESKV = (0, -50, 1.45)
CAM_D = Cam([
    (0.0, DESKV), (2.5, DESKV), (3.3, (0, -50, 1.4)), (4.3, (10, -40, 1.7)), (5.9, (10, -40, 1.75)),
    (6.25, (16, -30, 2.0)), (6.75, (22, -11, 3.6)), (7.0, (22, -11, 4.0)),
    (21.99, (0, -50, 1.6)), (30.0, (0, -50, 1.6)),
    (37.99, (50, -70, 0.9)), (46.0, (50, -70, 0.9)), (46.6, DESKV), (52.0, DESKV), (56.0, (0, -50, 1.5)),
    (57.0, DESKV), (60.1, DESKV),
], shake=SHK)
IDV = View(SCX, SCY, 1.0)

# ======================= THE MOUSE (top view) =======================
WH = [(198, 202, 214), (234, 236, 242), (250, 250, 253)]


def _shape(n=56):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = 31 * math.copysign(abs(c) ** (2 / 2.6), c)
        y = 62 * math.copysign(abs(s) ** (2 / 2.3), s)
        x *= (1 + 0.07 * y / 62) * (1 - 0.05 * math.exp(-((y - 6) / 16) ** 2))
        pts.append((x, y))
    return pts


SHAPE = _shape()


def draw_mouse(img, v, mx, my, b, pressL=0.0, xr=0.0):
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([tuple(map(R, v.p(mx + x + 4, my + y + 7))) for x, y in SHAPE], fill=(0, 0, 0, 90))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    if xr > 0:
        v.box(d, mx - 22, my - 54, mx + 22, my + 8, fill=(30, 110, 70), outline=OUT)
        for k in range(5):
            v.line(d, [(mx - 18, my - 44 + k * 10), (mx + 18, my - 44 + k * 10)], (60, 150, 100), 1)
        v.box(d, mx - 20, my - 56, mx - 9, my - 47, fill=(24, 24, 30), outline=OUT)
        v.box(d, mx + 9, my - 56, mx + 20, my - 47, fill=(24, 24, 30), outline=OUT)
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        a, c = v.p(mx - 14, my - 22), v.p(mx + 14, my + 6)
        gd.ellipse([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(255, 60, 50, int(90 * xr)))
        img.alpha_composite(g)
        d = ImageDraw.Draw(img)
        v.box(d, mx - 7, my - 15, mx + 7, my - 1, fill=(20, 20, 24), outline=(255, 90, 70))
        v.box(d, mx - 17, my + 14, mx + 17, my + 50, fill=(120, 126, 140), outline=OUT)
        v.box(d, mx - 15, my + 16, mx + 15, my + 20, fill=(150, 156, 170))
        if v.z > 2.2:
            a = v.p(mx - 13, my + 28)
            text(img, a[0], a[1], "BATTERY", (40, 44, 56), bold=False)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    P = [(mx + x, my + y) for x, y in SHAPE]
    v.poly(ld, P, WH[0] + (255,), OUT + (255,))
    v.poly(ld, [(mx + x * 0.9 - 1.5, my + y * 0.94 - 2) for x, y in SHAPE], WH[1] + (255,))
    v.ell(ld, mx - 19, my + 2, mx - 7, my + 30, fill=WH[2] + (255,))
    w = max(1, R(v.z * 0.8))
    v.line(ld, [(mx, my - 61), (mx, my - 8)], (166, 170, 184, 255), w)
    v.line(ld, [(mx - 29, my - 3), (mx - 14, my - 7), (mx, my - 8), (mx + 14, my - 7), (mx + 29, my - 3)],
           (176, 180, 194, 255), w)
    if pressL > 0:
        v.poly(ld, [(mx - 1, my - 61), (mx - 16, my - 58), (mx - 27, my - 42), (mx - 30, my - 4), (mx - 14, my - 7),
                    (mx - 1, my - 8)], (120, 124, 150, int(90 * pressL)))
    v.box(ld, mx - 3, my - 47, mx + 3, my - 26, fill=(52, 54, 62, 255), outline=OUT + (255,))
    roll = (b * 6) % 4
    for k in range(6):
        yy = my - 45 + k * 3.5 + roll * 0.8
        if yy < my - 27:
            v.line(ld, [(mx - 2, yy), (mx + 2, yy)], (90, 92, 104, 255), 1)
    v.box(ld, mx - 33, my - 13, mx - 29, my - 1, fill=(206, 210, 222, 255), outline=OUT + (255,))
    v.box(ld, mx - 33, my + 1, mx - 29, my + 13, fill=(206, 210, 222, 255), outline=OUT + (255,))
    if xr > 0:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (1 - 0.78 * xr))))
    img.alpha_composite(lay)
    if v.z > 1.0 and xr < 0.5:
        a = v.p(mx, my + 30)
        text(img, a[0], a[1] - 3, "G", (172, 176, 192), center=True)


rr = random.Random(11)
PAD_DOTS = [(rr.uniform(-170, 170), rr.uniform(-160, 150)) for _ in range(260)]


def draw_pad(img, d, v):
    v.box(d, -175, -165, 175, 155, fill=(24, 28, 46), outline=OUT)
    for (x, y) in PAD_DOTS:
        p = v.p(x, y)
        d.point((R(p[0]), R(p[1])), fill=(36, 42, 68))
    for (x0, y0, x1, y1) in ((-171, -161, 171, -161), (-171, 151, 171, 151), (-171, -161, -171, 151),
                             (171, -161, 171, 151)):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / 6)
        for k in range(n):
            if k % 2 == 0:
                v.line(d, [(lerp(x0, x1, k / n), lerp(y0, y1, k / n)), (lerp(x0, x1, (k + 1) / n), lerp(y0, y1, (k + 1) / n))],
                       (70, 74, 90), 1)


def draw_ruler(img, d, v, b, mx):
    v.box(d, -40, 70, 40, 84, fill=(236, 222, 184), outline=OUT)
    span = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    a, c = v.p(-12.7, 70), v.p(mx, 74)
    ImageDraw.Draw(span).rectangle([R(min(a[0], c[0])), R(a[1]), R(max(a[0], c[0])), R(c[1])], fill=(255, 200, 40, 200))
    img.alpha_composite(span)
    d = ImageDraw.Draw(img)
    for k in range(-12, 13):
        x = k * 3.175
        hh = 8 if k % 8 == 4 or k == -4 else 5 if k % 4 == 0 else 3
        v.line(d, [(x, 70), (x, 70 + hh)], (90, 70, 40), 1)
    for (x, s) in ((-12.7, "0"), (12.7, "1 INCH")):
        p = v.p(x, 86)
        text(img, p[0], p[1] + 1, s, CREAM, center=True, outline=OUT)
    v.line(d, [(mx, my_ruler_top), (mx, 70)], RED, 2)
    p = v.p(mx, 70)
    d.polygon([(R(p[0]) - 3, R(p[1]) - 4), (R(p[0]) + 3, R(p[1]) - 4), (R(p[0]), R(p[1]))], fill=RED)
    return d


my_ruler_top = 62


# ======================= THE SCREEN (aim trainer) =======================
SX0, SY0, SW, SH = 60, 148, 240, 135


def to_screen(pos):
    return (SX0 + SW / 2 + pos[0] * 2.6, SY0 + SH / 2 + pos[1] * 2.6)


def crosshair(b):
    mx, my = mouse_xy(b)
    if 22.0 <= b < 30.0:
        return (SX0 + 30 + (mx + 12.7) / 25.4 * dpi_at(b) * 0.09375, SY0 + SH / 2 + 6)
    return to_screen((mx, my))


def screen_visible(b):
    return b < 6.1 or 22.0 <= b < 30.0 or b >= 46.3


def draw_screen(img, b):
    d = ImageDraw.Draw(img)
    x0, y0 = SX0, SY0
    rect(d, x0 - 6, y0 - 6, x0 + SW + 5, y0 + SH + 5, fill=OUT)
    rect(d, x0 - 5, y0 - 5, x0 + SW + 4, y0 + SH + 4, fill=(30, 30, 36))
    rect(d, x0 + SW / 2 - 14, y0 + SH + 5, x0 + SW / 2 + 14, y0 + SH + 12, fill=(30, 30, 36), outline=OUT)
    scr = Image.new('RGBA', (SW, SH), (0, 0, 0, 255))
    sd = ImageDraw.Draw(scr)
    bands = [(34, 30, 62), (42, 36, 76), (52, 42, 90), (64, 50, 104)]
    for i, c in enumerate(bands):
        sd.rectangle([0, i * 21, SW, i * 21 + 21], fill=c)
    hz_ = 84
    sd.rectangle([0, hz_, SW, SH], fill=(40, 34, 58))
    for k in range(-8, 9):
        sd.line([(SW / 2 + k * 6, hz_), (SW / 2 + k * 40, SH)], fill=(58, 48, 86))
    for k in range(5):
        yy = hz_ + (SH - hz_) * ((k + 1) / 5) ** 1.8
        sd.line([(0, R(yy)), (SW, R(yy))], fill=(58, 48, 86))
    sd.rectangle([0, hz_ - 1, SW, hz_], fill=(120, 90, 170))
    fx = Image.new('RGBA', (SW, SH), (0, 0, 0, 0))
    for (ap, ck, pos) in TARGETS:
        tx, ty = to_screen(pos)
        tx, ty = tx - x0, ty - y0
        if ap <= b < ck:
            s = ease_back(seg(b, ap, ap + 0.2))
            for r_, col in ((8, (230, 50, 50)), (5.5, (250, 240, 230)), (3, (230, 50, 50))):
                r2 = r_ * s
                sd.ellipse([tx - r2, ty - r2, tx + r2, ty + r2], fill=col, outline=OUT if r_ == 8 else None)
        if 0 <= b - ck < 0.5:
            t = (b - ck) / 0.5
            ring_burst(fx, R(tx), R(ty), t, (255, 220, 120), 4, 30)
            sparks(fx, tx, ty, t, (255, 140, 90), n=12, seed=int(ck * 10), spread=26)
    scr.alpha_composite(fx)
    cx, cy = crosshair(b)
    cx, cy = max(x0 + 4, min(x0 + SW - 5, cx)) - x0, max(y0 + 4, min(y0 + SH - 5, cy)) - y0
    if 22.0 <= b < 30.0:
        base = 30
        sd.line([(base, cy), (cx, cy)], fill=YEL, width=2)
        sd.line([(base, cy - 5), (base, cy + 5)], fill=YEL)
    for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sd.line([(cx + dx * 3, cy + dy * 3), (cx + dx * 8, cy + dy * 8)], fill=OUT, width=3)
        sd.line([(cx + dx * 3, cy + dy * 3), (cx + dx * 7, cy + dy * 7)], fill=(255, 255, 255))
    sd.point((R(cx), R(cy)), fill=(255, 255, 255))
    img.paste(scr.convert('RGB'), (x0, y0))
    if 22.0 <= b < 30.0:
        s = f"DPI {dpi_at(b)}"
        rect(d, x0 + 3, y0 + 3, x0 + tw(s) + 9, y0 + 14, fill=(0, 0, 0))
        text(img, x0 + 6, y0 + 5, s, YEL)
        mx, my = mouse_xy(b)
        px = R((mx + 12.7) / 25.4 * dpi_at(b))
        s = f"CURSOR MOVED {px} PX"
        rect(d, x0 + 3, y0 + SH - 14, x0 + tw(s) + 9, y0 + SH - 3, fill=(0, 0, 0))
        text(img, x0 + 6, y0 + SH - 12, s, GREEN if px > 0 else CREAM)


# ======================= DESK SCENE =======================
def draw_desk(b):
    v = CAM_D(b)
    img = background(b, beat_pulse(b), warmc=((30, 40, 66), (40, 52, 84), (52, 64, 100)))
    d = ImageDraw.Draw(img)
    draw_pad(img, d, v)
    mx, my = mouse_xy(b)
    if 38.0 <= b < 46.6:
        # the PC + receiver
        v.box(d, 130, -250, 210, -130, fill=(40, 42, 52), outline=OUT)
        v.box(d, 136, -244, 204, -232, fill=(56, 58, 70))
        for k in range(5):
            v.box(d, 140, -220 + k * 12, 200, -214 + k * 12, fill=(30, 32, 40))
        v.box(d, 194, -146, 200, -140, fill=(90, 255, 120))
        v.box(d, 112, -200, 130, -191, fill=(24, 24, 28), outline=OUT)
        v.box(d, 126, -199, 131, -192, fill=(200, 200, 210))
        a = v.p(150, -168)
        text(img, a[0], a[1], "PC", CREAM)
        last = max([t for t in PKTS if t + 0.75 <= b], default=-9)
        if 0 <= b - last - 0.75 < 0.15:
            v.box(d, 108, -198, 113, -193, fill=(255, 255, 255))
    if 22.0 <= b < 30.0:
        d = draw_ruler(img, d, v, b, mx)
    pl = 0.0
    for (s, e, c, pos) in FLICKS:
        if 0 <= b - c < 0.18:
            pl = 1.0
    xr = ease(seg(b, 6.25, 6.6)) if 6.0 <= b < 8 else 0.0
    draw_mouse(img, v, mx, my, b, pressL=pl, xr=xr)
    d = ImageDraw.Draw(img)
    # motion streaks on flicks
    for (s, e, c, pos) in FLICKS:
        if s <= b < e + 0.1:
            t = seg(b, s, e)
            st = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(st)
            px, py = mouse_xy(max(s, b - 0.12))
            for k in (-20, 0, 20):
                a, c2 = v.p(px, py + k), v.p(mx, my + k)
                sd.line([(R(a[0]), R(a[1])), (R(c2[0]), R(c2[1]))], fill=(255, 255, 255, int(120 * (1 - t * 0.5))), width=2)
            img.alpha_composite(st)
    # packets (Q5)
    if 38.4 <= b < 46.6:
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fx)
        dst = (110, -196)
        for t0 in PKTS:
            t = (b - t0) / 0.75
            if 0 <= t < 1:
                sx_, sy_ = mouse_xy(t0)
                x = lerp(sx_, dst[0], ease(t))
                y = lerp(sy_ - 62, dst[1], ease(t)) - 30 * math.sin(math.pi * t)
                p = v.p(x, y)
                col = (108, 236, 206) if t0 < 40.5 else (255, 214, 64) if t0 < 42.5 else (255, 140, 90)
                s = 3 if t0 < 42.5 else 2
                fd.rectangle([R(p[0]) - s, R(p[1]) - s, R(p[0]) + s, R(p[1]) + s], fill=col + (255,), outline=OUT + (255,))
        img.alpha_composite(fx)
    if screen_visible(b):
        draw_screen(img, b)
    return img, v


# ======================= SENSOR SCENE (side cut + photos) =======================
def _make_tex(n=200, seed=3):
    r = np.random.default_rng(seed)
    t = np.zeros((n, n))
    for s, w in ((2, 0.35), (5, 0.35), (11, 0.3), (23, 0.2)):
        g = (r.uniform(0, 1, (n // s + 2, n // s + 2)) * 255).astype(np.uint8)
        up = np.asarray(Image.fromarray(g).resize(((n // s + 2) * s, (n // s + 2) * s), Image.BILINEAR))[:n, :n] / 255.0
        t += w * up
    yy, xx = np.mgrid[0:n, 0:n]
    t += 0.2 * (((xx // 2) + (yy // 2)) % 2)
    return (t - t.min()) / (t.max() - t.min())


TEX = _make_tex()
PH_PAL = np.array([(26, 8, 14), (60, 18, 26), (104, 34, 40), (156, 58, 56), (210, 96, 84), (250, 150, 130)], np.uint8)


def photo(ox, oy, n, sc):
    q = np.clip((TEX[oy:oy + n, ox:ox + n] * 6).astype(int), 0, 5)
    return Image.fromarray(PH_PAL[q]).resize((n * sc, n * sc), Image.NEAREST)


SHELL = [(30, 328), (31, 306), (40, 288), (70, 264), (130, 244), (200, 232), (260, 236), (300, 252), (326, 280),
         (334, 306), (334, 328)]


def shot_flash(b, shots, life=0.2):
    best = 0.0
    for t in shots:
        if 0 <= b - t < life:
            best = max(best, 1 - (b - t) / life)
    return best


def live_pos(j):
    rnd = random.Random(100 + j)
    return (60 + 2 * j + rnd.randint(0, 2), 60 + rnd.randint(-1, 1))


def draw_sensor(b):
    img = background(b, beat_pulse(b), warmc=((60, 24, 36), (86, 30, 44), (112, 40, 52)))
    d = ImageDraw.Draw(img)
    fl = max(shot_flash(b, SHOTS1 + [15.0, 15.5]), 0.5 * shot_flash(b, SHOTS_LIVE, 0.08))
    # pad (scrolls left as the mouse glides right)
    off = int((b - 7.0) * (3 if b < 19.5 else 14))
    rect(d, 0, 330, W, 354, fill=(30, 30, 40))
    for x in range(-8, W + 8, 4):
        xx = x - (off % 8)
        c = (44, 44, 58) if ((x + off) // 4) % 2 else (36, 36, 48)
        rect(d, xx, 331, xx + 3, 333, fill=c)
        rect(d, xx + 2, 335, xx + 5, 337, fill=c)
    d.line([(0, 330), (W, 330)], fill=OUT)
    # shell (cut open)
    d.polygon(SHELL, fill=WH[1], outline=OUT)
    cxs, cys = 182, 290
    inner = [(cxs + (x - cxs) * 0.95, cys + (y - cys) * 0.86) for x, y in SHELL]
    d.polygon([tuple(map(R, p)) for p in inner], fill=(54, 58, 72))
    d.line([(36, 250), (120, 236)], fill=WH[2], width=2)
    rect(d, 40, 326, 70, 330, fill=(20, 20, 26))
    rect(d, 290, 326, 320, 330, fill=(20, 20, 26))
    # board, battery, chip, lens, led
    rect(d, 60, 300, 300, 305, fill=(30, 110, 70), outline=OUT)
    rect(d, 220, 268, 296, 298, fill=(120, 126, 140), outline=OUT)
    text(img, 258, 280, "BATTERY", (40, 44, 56), bold=False, center=True)
    rect(d, 162, 306, 196, 315, fill=(20, 20, 24), outline=OUT)
    d.polygon([(166, 316), (192, 316), (188, 325), (170, 325)], fill=(150, 190, 220), outline=OUT)
    rect(d, 120, 310, 130, 318, fill=(150, 40, 40), outline=OUT)
    # light
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ldr = ImageDraw.Draw(lay)
    a = int(70 + 150 * fl)
    ldr.polygon([(127, 317), (130, 315), (194, 330), (164, 330)], fill=(255, 80, 60, a))
    ldr.polygon([(166, 330), (192, 330), (187, 325), (171, 325)], fill=(255, 120, 90, a))
    ldr.ellipse([160, 327, 198, 334], fill=(255, 110, 90, int(90 + 140 * fl)))
    if fl > 0:
        ldr.rectangle([162, 306, 196, 315], outline=(255, 255, 255, int(255 * fl)))
    img.alpha_composite(lay)
    # --- Q1: what the camera sees ---
    if 7.5 <= b < 14.3:
        yo = slide_in(b, 7.5, 14.0, 70)
        x0, y0 = 90, 362 + yo
        inset_frame(img, x0, y0, x0 + 180, y0 + 192, "CAMERA VIEW")
        n = sum(1 for t in SHOTS1 if t <= b)
        if n == 0:
            text(img, x0 + 90, y0 + 92, "...", CREAM_D, scale=2, center=True)
        else:
            j = n - 1
            img.paste(photo(60 + 3 * j, 60 + j % 2, 24, 7), (x0 + 6, y0 + 18))
            s = f"PHOTO {n}"
            text(img, x0 + 174 - tw(s), y0 + 4, s, YEL)
            if fl > 0:
                img.alpha_composite(Image.new('RGBA', (168, 168), (255, 255, 255, int(200 * fl))), (x0 + 6, y0 + 18))
            for k in range(max(0, n - 6), n):
                tx = x0 + 180 - 30 * (n - k)
                th = photo(60 + 3 * k, 60 + k % 2, 24, 1)
                dd = ImageDraw.Draw(img)
                rect(dd, tx - 1, y0 + 197, tx + 24, y0 + 222, fill=OUT)
                img.paste(th, (tx, y0 + 198))
    # --- Q2: before / after ---
    if 14.25 <= b < 22.2:
        yo = slide_in(b, 14.25, 22.0, 70)
        ax, bx_, py = 36, 188, 356 + yo
        live = b >= SHOTS_LIVE[0]
        if live:
            j = sum(1 for t in SHOTS_LIVE if t <= b)
            pa, pb = live_pos(j - 1), live_pos(j)
        else:
            pa, pb = (100, 100), (103, 99)
        inset_frame(img, ax, py, ax + 136, py + 150, "BEFORE")
        inset_frame(img, bx_, py, bx_ + 136, py + 150, "AFTER")
        A = photo(pa[0], pa[1], 20, 6)
        Bp = photo(pb[0], pb[1], 20, 6)
        if b >= 15.0:
            comp = A.copy()
            if 16.0 <= b < 19.5:
                off = [o for (t, o) in TRIES if t <= b][-1]
                mask = Image.new('L', Bp.size, 150)
                comp.paste(Bp, (off[0] * 6, off[1] * 6), mask)
                ImageDraw.Draw(comp).rectangle([off[0] * 6, off[1] * 6, off[0] * 6 + 119, off[1] * 6 + 119],
                                               outline=(255, 255, 255))
            img.paste(comp, (ax + 8, py + 22))
            if 0 <= b - 15.0 < 0.2:
                img.alpha_composite(Image.new('RGBA', (120, 120), (255, 255, 255, int(200 * (1 - (b - 15) / 0.2)))),
                                    (ax + 8, py + 22))
        if b >= 15.5:
            img.paste(Bp, (bx_ + 8, py + 22))
            if fl > 0 and b >= 15.5:
                img.alpha_composite(Image.new('RGBA', (120, 120), (255, 255, 255, int(200 * fl))), (bx_ + 8, py + 22))
        dd = ImageDraw.Draw(img)
        if 16.0 <= b < 19.5:
            j = [i for i, (t, o) in enumerate(TRIES) if t <= b][-1]
            if j < len(TRIES) - 1:
                s = f"TRY {j + 1}: NO MATCH"
                text(img, SCX, py + 158, s, (255, 120, 100), center=True, outline=OUT)
            else:
                text(img, SCX, py + 158, "MATCH!", GREEN, scale=2, center=True, outline=OUT)
                if b >= 18.5:
                    text(img, SCX, py + 180, "MOUSE MOVED 3 RIGHT, 1 UP", YEL, center=True, outline=OUT)
        if live:
            dx, dy = pb[0] - pa[0], pb[1] - pa[1]
            cx, cy = SCX, py + 82
            ex, ey = cx + dx * 6, cy + dy * 6
            dd.line([(cx - 2, cy), (ex, ey)], fill=OUT, width=4)
            dd.line([(cx - 2, cy), (ex, ey)], fill=YEL, width=2)
            s = f"{dx} RIGHT" + (f", {abs(dy)} {'UP' if dy < 0 else 'DOWN'}" if dy else "")
            text(img, SCX, py + 158, s, YEL, center=True, outline=OUT)
    return img


LABELS_SENSOR = [
    (7.4, 14.0, "LIGHT", (124, 314), (-40, -168)),
    (7.7, 14.0, "CAMERA CHIP", (180, 308), (24, -164)),
    (8.0, 14.0, "LENS", (186, 322), (50, -112)),
]


# ======================= SWITCH SCENE (optical click) =======================
def draw_switch(b):
    img = background(b, beat_pulse(b), warmc=((44, 30, 66), (60, 36, 86), (80, 44, 104)))
    d = ImageDraw.Draw(img)
    p = press_amt(b)
    drop = lambda x: 26 * p * (330 - x) / 150
    # pcb + housing
    rect(d, 20, 420, 340, 436, fill=(30, 110, 70), outline=OUT)
    for k in range(4):
        d.line([(30 + k * 80, 428), (90 + k * 80, 428)], fill=(70, 160, 100))
    rect(d, 110, 330, 250, 420, fill=(52, 54, 64), outline=OUT)
    rect(d, 124, 344, 236, 410, fill=(22, 22, 28))
    rect(d, 168, 330, 192, 344, fill=(22, 22, 28))
    # emitter / receiver
    rect(d, 126, 362, 140, 382, fill=(110, 40, 40), outline=OUT)
    d.ellipse([136, 366, 146, 378], fill=(255, 90, 70), outline=OUT)
    blade_bottom = 250 + drop(180) + 108
    blocked = blade_bottom > 369
    rect(d, 220, 362, 234, 382, fill=(40, 40, 50), outline=OUT)
    d.ellipse([214, 366, 224, 378], fill=(70, 70, 84) if blocked else (255, 150, 120), outline=OUT)
    # beam
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    end = 172 if blocked else 214
    ld.rectangle([146, 369, end, 375], fill=(255, 80, 60, 70))
    o = int(b * 24) % 10
    x = 146 - o
    while x < end:
        x0, x1 = max(146, x), min(end, x + 6)
        if x1 > x0:
            ld.line([(x0, 372), (x1, 372)], fill=(255, 140, 110, 255), width=2)
        x += 10
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    # blade + button shell + hinge
    top = 250 + drop(180)
    rect(d, 173, top, 187, blade_bottom, fill=(214, 218, 228), outline=OUT)
    d.polygon([(30, R(236 + drop(30))), (330, 236), (330, 250), (30, R(250 + drop(30)))], fill=WH[1], outline=OUT)
    d.line([(32, R(238 + drop(30))), (328, 238)], fill=WH[2])
    d.ellipse([322, 236, 338, 252], fill=(150, 156, 170), outline=OUT)
    # finger
    fb = 234 + drop(85) - (1 - p) * 16
    rect(d, 56, 128, 114, fb - 10, fill=(226, 170, 140), outline=OUT)
    d.ellipse([56, fb - 30, 114, fb], fill=(226, 170, 140), outline=OUT)
    rect(d, 57, 128, 113, fb - 14, fill=(226, 170, 140))
    d.line([(64, fb - 40), (106, fb - 40)], fill=(190, 130, 110))
    rect(d, 62, 150, 108, 152, fill=(236, 190, 160))
    # counter
    n = sum(1 for (t, dur, rise) in PRESSES if click_time(t, rise) <= b)
    dd = inset_frame(img, 90, 470, 270, 540, "CLICKS")
    text(img, 180, 488, str(n), YEL, scale=3, center=True)
    st = "BEAM BLOCKED = CLICK!" if blocked else "BEAM ON"
    text(img, 180, 524, st, (255, 150, 120) if blocked else TEAL, center=True)
    return img


LABELS_SWITCH = [
    (30.5, 38.0, "LIGHT", (138, 372), (-30, 84)),
    (30.9, 38.0, "SENSOR", (226, 372), (24, 84)),
    (31.3, 38.0, "BLADE", (187, 300), (40, -24)),
]


# ======================= OVERLAYS =======================
def rate_panel(img, b):
    if not (38.6 <= b < 46.0):
        return
    yo = slide_in(b, 38.6, 46.0, 70)
    x0, y0, x1, y1 = 60, 470 + yo, 300, 556 + yo
    inset_frame(img, x0, y0, x1, y1, "REPORTS PER SECOND")
    num, sub = ("125", "ONE EVERY 8 MS") if b < 40.5 else ("1,000", "ONE EVERY 1 MS") if b < 42.5 else \
        ("8,000", "ONE EVERY 0.125 MS")
    fresh = any(0 <= b - t < 0.25 for t in (40.5, 42.5))
    text(img, (x0 + x1) / 2, y0 + 22, num, (255, 255, 255) if fresh else YEL, scale=3, center=True)
    text(img, (x0 + x1) / 2, y0 + 64, sub, CREAM_D, center=True)


def render_frame(b):
    sc = scene_of(b)
    v = IDV
    if sc == 'desk':
        img, v = draw_desk(b)
    elif sc == 'sensor':
        img = draw_sensor(b)
    else:
        img = draw_switch(b)
    if 6.75 <= b < 7.0:
        img = dissolve(draw_desk(b)[0], draw_sensor(b), seg(b, 6.75, 7.0)).convert('RGBA')
    img = img.convert('RGBA')
    speedup_rings(img, b)
    if sc == 'sensor':
        for (lb0, lb1, s, anc, off) in LABELS_SENSOR:
            if lb0 <= b < lb1:
                draw_label(img, IDV, b, lb0, s, anc, off)
    if sc == 'switch':
        for (lb0, lb1, s, anc, off) in LABELS_SWITCH:
            if lb0 <= b < lb1:
                draw_label(img, IDV, b, lb0, s, anc, off, hi=600)
    rate_panel(img, b)
    # pops
    if 5.75 <= b < 6.9:
        pop_word(img, SCX, 120 + 180, "CLICK!", b - 5.75, CREAM, scale=3, life=1.1)
    for (s, e, c, pos) in HOOK_FL:
        if c <= b < c + 0.6:
            tx, ty = to_screen(pos)
            pop_word(img, tx, ty - 22, "HIT!", b - c, YEL, life=0.6)
    if sc == 'switch':
        for j, (t, dur, rise) in enumerate(PRESSES):
            ct = click_time(t, rise)
            if ct <= b < ct + (1.0 if j == 0 else 0.4):
                pop_word(img, 250, 196, "CLICK!", b - ct, (255, 150, 120), scale=3 if j == 0 else 2,
                         life=1.0 if j == 0 else 0.4)
    if sc == 'sensor' and 18.0 <= b < 18.9:
        pop_word(img, SCX, 230, "MATCH!", b - 18.0, GREEN, scale=3, life=0.9)
    for (t, lvl) in ((25.0, 800), (27.75, 1600)):
        if t <= b < t + 0.9:
            pop_word(img, SCX, 470, f"{lvl} DPI", b - t, YEL, scale=3, life=0.9)
    draw_cards(img, b, CARDS, "HOW DOES YOUR MOUSE\nKNOW IT MOVED?", "IT TAKES THOUSANDS OF PHOTOS A SECOND",
               hook_kw="MOUSE", strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: WHAT DPI DO YOU USE?")
    confetti(img, b)
    draw_hud(img, b, "POLL", poll_text(b), lcd_col=(150, 230, 255))
    return finish(img, b, EVENTS, extra_flash={'match': 0.15})


# ======================= AUDIO =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, blip, thump, whoosh, noise, env, hp1, lp1, bp, sine, pulse, hz, SR, mix, delay, bs
    TR = 5
    S.std_music(tr=TR, plan={'hat': [0.3, 0.4, 0.5, 0.6, 0.7]})
    S.apply_music_fx()
    TUNE = {52.0: 81, 52.5: 85, 53.0: 84, 53.5: 89, 54.0: 86, 54.5: 91, 55.0: 93}

    def click_snd(b, vol, pan=0.0, up=True):
        n = int(0.012 * SR)
        x = hp1(noise(0.012), 2500) * env(n, a=0.0003, d=0.0025) + sine(3800, 0.012) * env(n, a=0.0003, d=0.003) * 0.6
        put(sig, b, x, vol, pan)
        put(sig, b, thump(220, 120, 0.04), vol * 0.4, pan)
        if up:
            y = hp1(noise(0.01), 3000) * env(int(0.01 * SR), a=0.0003, d=0.002)
            put(sig, b + 0.14, y, vol * 0.45, pan)

    def shutter(b, vol, pan=0.0):
        for j, (f, g) in enumerate(((5200, 1.0), (3800, 0.7))):
            n = int(0.02 * SR)
            x = bp(noise(0.02), f, 0.8) * env(n, a=0.0003, d=0.004)
            put(sig, b + j * 0.1, x, vol * g, pan)

    def swish(b, dur, vol):
        d_ = max(0.07, dur * SPB)
        x = bp(noise(d_), 2200, 0.5) * env(int(d_ * SR), a=d_ * 0.4, d=d_ * 0.3)
        put(sig, b, x, vol)

    def extra(b, name, k):
        if name == 'flick':
            swish(b, k['dur'], 0.25)
            return True
        if name == 'click':
            if k.get('drop'):
                click_snd(b, 0.5)
                m = TUNE.get(round(b, 2))
                if m:
                    put(sig, b, S.ding(m + TR, 0.45), 0.08, pan=0.15)
            elif k.get('tog'):
                click_snd(b, 0.4)
                put(sig, b, blip(81 + TR + 12, 0.04, 0.25), 0.04)
            else:
                click_snd(b, 0.6 if k.get('slow') else 0.45)
                put(sfx, b + 0.02, mix(blip(84 + TR, 0.05, 0.25), delay(blip(91 + TR, 0.07, 0.25), 0.05)), 0.12)
            return True
        if name == 'xray':
            put(sfx, b, sine(800, 0.25, f_end=2400) * env(int(0.25 * SR), a=0.01, d=0.1), 0.08)
            put(sfx, b, whoosh(0.3, 2000, 6000), 0.12)
            return True
        if name == 'dive':
            put(sfx, b, whoosh(0.5, 3000, 250), 0.28)
            return True
        if name == 'shot':
            shutter(b, 0.5 if not k.get('fast') else 0.32, pan=0.2 if k['i'] % 2 else -0.2)
            if not k.get('fast'):
                put(sig, b + 0.03, blip(76 + TR + [0, 3, 7, 10, 7, 3][k['i'] % 6], 0.06, 0.25), 0.08)
            return True
        if name == 'try':
            if k['ok']:
                for j, m in enumerate((76, 81, 85, 88)):
                    put(sig, b + j * 0.06, S.ding(m + TR, 0.5), 0.07)
            else:
                put(sig, b, blip(57 + TR, 0.1, 0.5, slide=-0.2), 0.08)
                put(sfx, b, whoosh(0.12, 600, 1800), 0.08)
            return True
        if name == 'glide':
            swish(b, k['dur'], 0.12)
            return True
        if name == 'dpi':
            for j in range(k['lvl']):
                put(sig, b + j * 0.08, blip(84 + TR + j * 4, 0.05, 0.25), 0.09)
            click_snd(b, 0.25, up=False)
            return True
        if name == 'press':
            m = [69, 72, 76, 72, 81, 79, 76, 72, 69][k['j']]
            click_snd(b, 0.55 if k['slow'] else 0.42, up=False)
            put(sig, b, blip(m + TR + 12, 0.08, 0.25), 0.08)
            return True
        if name == 'release':
            put(sig, b, hp1(noise(0.01), 3000) * env(int(0.01 * SR), a=0.0003, d=0.002), 0.2)
            return True
        if name == 'packet':
            put(sig, b, blip(93 + TR, 0.05, 0.125), 0.12 if not k['fast'] else 0.08, pan=0.3)
            return True
        if name == 'rate':
            put(sfx, b, whoosh(0.3, 500, 5000), 0.15)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    # 8,000 Hz stage: the reports become a buzzing tone (Q5) ...
    d_ = (46.0 - 42.5) * SPB
    t = np.arange(int(d_ * SR)) / SR
    trem = 0.55 + 0.45 * np.cos(2 * np.pi * t / (0.25 * SPB)) ** 2
    x = np.sign(np.sin(2 * np.pi * hz(81 + TR) * t)) * 0.5 + np.sin(2 * np.pi * hz(93 + TR) * t) * 0.5
    x = lp1(x, 5000) * trem * np.clip(t / 0.3, 0, 1) * np.clip((d_ - t) / 0.1, 0, 1)
    put(sig, 42.5, x, 0.05, pan=0.2)
    # ... and the shutter keeps the 16ths in the build and the drop
    bb = 46.0
    while bb < 56.0 - 1e-9:
        if not (51.75 <= bb < 52.0):
            shutter(bb, 0.12 if bb < 52 else 0.16, pan=0.25 if int(bb * 4) % 2 else -0.25)
        bb += 0.25
    click_snd(56.0, 0.6)
    S.master(out, sig_gain=1.8)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
