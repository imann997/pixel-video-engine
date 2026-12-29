"""WHY DOES 480 HZ FEEL SO SMOOTH?  (PC parts #5) -- ASUS ROG Swift OLED PG27AQDP (27", 1440p, 480 Hz).
  python monitor.py --sheet 0,9,17 sheet.png      python monitor.py --audio monitor_audio.wav
  python monitor.py --video monitor.mp4 --audio monitor_audio.wav

Storyboard (beats, 120 BPM):
  0-2.5   HOOK  the OLED switches on instantly, a synthwave game with a UFO flying across
  2.5-6   TOO FAST TO SEE: rewind, then the game stutters at 8 Hz
  6-14    1 WHAT IS A PIXEL?           zoom into the UFO: pixels -> 4 tiny lights each (R W B G)
  14-22   2 HOW DOES IT MAKE COLORS?   one pixel: red + green = yellow ... all on = white (colours = chords)
  22-30   3 WHY IS OLED BLACK SO BLACK? LCD (backlight always on) vs OLED (pixel switches off)
  30-38   4 WHAT IS 480 HZ?            the picture is redrawn top to bottom, again and again
  38-46   5 WHY DOES MORE HZ FEEL SMOOTH? three lanes: 60 / 144 / 480 Hz, the UFO jumps less
  46-52   ALL TOGETHER (build)         redraws on the beat | 51.75 short breath
  52-56   REAL SPEED (drop)            "1.7 BILLION PIXELS EVERY SECOND"
  56-58   FINAL HIT + FOLLOW           "COMMENT: WHAT HZ IS YOUR SCREEN?"
HUD REFRESH readout is the progress bar: 8 HZ at 64x slower ... 480 HZ at real speed.
The famous model is only the LOOK (an easter egg). It is never named in cards, labels or prompts.
"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT IS A PIXEL?", "3.7 MILLION TINY DOTS", 9.5),
    (14.0, 22.0, 2, "HOW DOES IT MAKE COLORS?", "RED + GREEN = YELLOW", 16.0),
    (22.0, 30.0, 3, "WHY IS OLED BLACK SO BLACK?", "EACH PIXEL MAKES ITS OWN LIGHT", 26.0),
    (30.0, 38.0, 4, "WHAT IS 480 HZ?", "480 NEW PICTURES A SECOND", 32.0),
    (38.0, 46.0, 5, "WHY DOES HIGH HZ FEEL SMOOTH?", "SMALLER JUMPS = SMOOTHER", 42.0),
    (46.0, 52.0, None, "ALL TOGETHER", "3.7 MILLION PIXELS, REDRAWN NONSTOP", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "1.7 BILLION PIXELS EVERY SECOND", 52.0),
]
STRIP2 = [(11.5, 14.0, "EACH ONE = 4 TINY LIGHTS"),
          (19.5, 22.0, "3 LIGHTS MIX INTO ANY COLOR"),
          (28.0, 30.0, "BLACK = PIXEL SWITCHED OFF"),
          (34.5, 38.0, "ONE NEW PICTURE EVERY 2 MS"),
          (44.0, 46.0, "YOUR EYES NOTICE THE GAPS")]
SLOW = {"REAL SPEED": 1, "REWIND": 1, "4x SLOWER": 4, "16x SLOWER": 16, "64x SLOWER": 64, "32x SLOWER": 32,
        "8x SLOWER": 8, "2x SLOWER": 2}


def slow_of(b):
    st, txt, lvl = speed_at(b)
    if txt in SLOW:
        return SLOW[txt]
    nxt = [s for s in SPEED if s[0] > b]
    return SLOW.get(nxt[0][1], 1) if nxt else 1


def hz_text(b):
    return f"{480 // slow_of(b) if slow_of(b) < 64 else 8} HZ"


# ======================= THE GAME ON THE SCREEN =======================
GW, GH = 100, 56
rs = random.Random(4)
STARS = [(rs.randrange(0, GW), rs.randrange(0, 26), rs.random()) for _ in range(40)]
SKY = [(18, 8, 46), (36, 12, 74), (70, 18, 100), (120, 30, 120), (176, 50, 130), (226, 80, 140)]
SUN = [(255, 230, 110), (255, 190, 90), (255, 140, 100), (250, 90, 130)]


def ufo_xy(t):
    return 50 + 38 * math.sin(t * 1.3), 13 + 4 * math.sin(t * 2.6)


def draw_ufo(d, x, y, s, t, blink=True):
    d.ellipse([x - 6 * s, y - 1.5 * s, x + 6 * s, y + 2 * s], fill=(176, 184, 200), outline=OUT)
    d.ellipse([x - 3 * s, y - 4 * s, x + 3 * s, y], fill=(120, 236, 160), outline=OUT)
    d.rectangle([x - 5 * s, y + 0.3 * s, x + 5 * s, y + 0.8 * s], fill=(120, 126, 146))
    for k in range(3):
        on = int(t * 6 + k) % 3 == 0 or not blink
        d.rectangle([x - 4 * s + k * 4 * s, y + 0.2 * s, x - 3 * s + k * 4 * s, y + 0.9 * s],
                    fill=(255, 230, 100) if on else (110, 90, 60))


def game_frame(t, black=None):
    im = Image.new('RGB', (GW, GH))
    d = ImageDraw.Draw(im)
    for i, c in enumerate(SKY):
        d.rectangle([0, i * 6, GW, i * 6 + 5], fill=c)
    for (x, y, s) in STARS:
        if y < 18 and (math.sin(t * 3 + s * 20) > -0.3):
            d.point((x, y), fill=(255, 255, 255) if s > 0.6 else (180, 170, 220))
    # synthwave sun with cuts
    for r_, c in zip((14, 12, 10, 8), SUN[::-1]):
        pass
    for yy in range(16, 35):
        dy = yy - 30
        if abs(dy) > 14:
            continue
        hw = math.sqrt(max(0, 14 * 14 - dy * dy))
        c = SUN[min(3, max(0, (yy - 16) // 5))]
        if yy > 24 and (yy - 24) % 3 == 0:
            continue
        d.line([(50 - hw, yy), (50 + hw, yy)], fill=c)
    # mountains
    d.polygon([(0, 34), (12, 24), (22, 30), (30, 22), (42, 34)], fill=(40, 16, 70))
    d.polygon([(58, 34), (70, 23), (78, 28), (88, 20), (100, 30), (100, 34)], fill=(40, 16, 70))
    # floor grid
    d.rectangle([0, 34, GW, GH], fill=(22, 6, 40))
    for k in range(-9, 10):
        d.line([(50 + k * 3, 34), (50 + k * 16, GH)], fill=(220, 60, 200))
    fr = (t * 1.5) % 1.0
    for k in range(7):
        z = (k + fr) / 7
        yy = 34 + z * z * 22
        d.line([(0, R(yy)), (GW, R(yy))], fill=(220, 60, 200))
    d.line([(0, 34), (GW, 34)], fill=(255, 150, 230))
    x, y = ufo_xy(t)
    draw_ufo(d, x, y, 1, t)
    return im


def game_t(b):
    """game time: slowed by the speed ramp and quantised to the displayed refresh rate."""
    sl = slow_of(b)
    t = b * SPB * 0.9 / sl ** 0.5 + 0.2
    hz_ = 480 / sl
    if 6.0 <= b < 14.0:
        return 0.0                                   # frozen while we look at pixels
    if hz_ < 30:
        t = math.floor(t * hz_ / 4) / (hz_ / 4)
    return t


# refreshes drawn as a visible top-to-bottom sweep
SWEEPS = [(31.0, 0.8), (32.0, 0.8), (33.0, 0.8), (34.0, 0.45), (34.5, 0.45), (35.0, 0.45), (35.5, 0.45)] + \
         [(36.0 + j * 0.25, 0.22) for j in range(8)]
TOG = []
bb = 46.0
while bb < 51.75 - 1e-9:
    TOG.append(bb)
    bb += 1.0 if bb < 48 else 0.5 if bb < 50 else 0.25
SWEEPS += [(t, min(0.4, (0.9 if t < 48 else 0.45 if t < 50 else 0.22))) for t in TOG]


def sweep_at(b):
    for j, (t, d_) in enumerate(SWEEPS):
        if t <= b < t + d_:
            return j, seg(b, t, t + d_)
    return None, None


def frame_no(b):
    return sum(1 for (t, d_) in SWEEPS if t <= b)


# ======================= EVENTS =======================
POWER = 0.3


def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    add(POWER, 'power')
    add(5.8, 'power', soft=True)
    add(7.0, 'zoom')
    add(8.5, 'zoom', deep=True)
    add(9.0, 'subpix')
    add(12.5, 'zoom_out')
    COL = [(15.0, (1, 0, 0)), (16.0, (1, 1, 0)), (17.0, (0, 1, 1)), (18.0, (1, 1, 1)), (19.0, (1, 0, 1))]
    for (t, c) in COL:
        add(t, 'color', c=c)
    for j in range(5):
        add(19.5 + j * 0.5, 'color', c=None, j=j)
    add(23.0, 'lcd')
    add(24.0, 'backlight')
    add(25.0, 'oled')
    add(27.0, 'pix_off')
    for j, (t, d_) in enumerate(SWEEPS):
        add(t, 'sweep', j=j, dur=d_, tog=t >= 46)
    for (t, hzv) in ((38.5, 60), (39.5, 144), (40.5, 480)):
        add(t, 'lane', hz=hzv)
    for bb in (9.5, 11.5, 16.0, 19.5, 26.0, 28.0, 32.0, 34.5, 42.0, 44.0, 47.0):
        add(bb, 'sub_pop')
    for j, bb in enumerate((8.0, 9.2)):
        add(bb, 'label', i=j)
    add(58.6, 'power', soft=True)
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()
COLS = [(t, k['c']) for (t, n, k) in EVENTS if n == 'color' and k.get('c')]


def scene_of(b):
    if 14.0 <= b < 22.0:
        return 'mix'
    if 22.0 <= b < 30.0:
        return 'black'
    if 38.0 <= b < 46.0:
        return 'lanes'
    return 'front'


SHK = lambda b: [(eb, {'power': 1.5, 'speedup': 1.5, 'finale': 3.0, 'sweep': 0.0}.get(n, 0))
                 for (eb, n, k) in EVENTS if eb <= b and b - eb < 0.75]
HOOKV = (0, 30, 1.0)
UFO_W = (1.5, -43.5)
CAM = Cam([
    (0.0, HOOKV), (2.5, HOOKV), (3.3, (0, 20, 1.08)), (5.9, (0, 20, 1.12)), (6.0, HOOKV),
    (7.0, HOOKV), (7.8, (UFO_W[0], UFO_W[1], 4.0)), (8.5, (UFO_W[0], UFO_W[1], 4.0)),
    (9.2, (1.5, -4.5, 22.0)), (12.5, (1.5, -4.5, 22.0)), (13.6, HOOKV),
    (30.0, HOOKV), (38.0, HOOKV), (46.0, HOOKV), (52.0, (0, 30, 1.04)), (56.0, (0, 30, 1.08)), (57.0, HOOKV),
    (60.1, HOOKV),
], shake=SHK)
IDV = View(SCX, SCY, 1.0)


# ======================= FRONT SCENE =======================
GUN = [(22, 22, 28), (40, 40, 48), (64, 64, 76), (96, 98, 112)]


def screen_on(b):
    """0 = off, 1 = on (OLED: instant)."""
    if b < POWER:
        return 0.0
    if 58.6 <= b:
        return 0.0 if b < 59.95 else 1.0
    if 2.5 <= b < 5.8:
        return 1.0
    return 1.0


def game_image(b):
    t = game_t(b)
    j, p = sweep_at(b)
    if j is not None:
        n = frame_no(b)
        old, new = game_frame(n * 0.37 - 0.37 + 5), game_frame(n * 0.37 + 5)
        a, c = np.array(old), np.array(new)
        rows = int(p * GH)
        a[:rows] = c[:rows]
        if rows < GH:
            a[rows] = (255, 255, 255)
        return Image.fromarray(a)
    if 30.0 <= b < 38.0 or 46.0 <= b < 52.0:
        n = frame_no(b)
        return game_frame(n * 0.37 + 5)
    return game_frame(t)


def paste_game(img, v, g):
    """paste the GWxGH game so it fills world (-150,-84)-(150,84) at the current view (crop first)."""
    s = 3 * v.z
    left = v.cx - SCX / v.z
    right = v.cx + SCX / v.z
    top = v.cy - SCY / v.z
    bot = v.cy + SCY / v.z
    gx0 = max(0, int(math.floor((left + 150) / 3)))
    gx1 = min(GW, int(math.ceil((right + 150) / 3)) + 1)
    gy0 = max(0, int(math.floor((top + 84) / 3)))
    gy1 = min(GH, int(math.ceil((bot + 84) / 3)) + 1)
    if gx1 <= gx0 or gy1 <= gy0:
        return None
    crop = g.crop((gx0, gy0, gx1, gy1))
    p0 = v.p(gx0 * 3 - 150, gy0 * 3 - 84)
    p1 = v.p(gx1 * 3 - 150, gy1 * 3 - 84)
    wpx, hpx = max(1, R(p1[0]) - R(p0[0])), max(1, R(p1[1]) - R(p0[1]))
    img.paste(crop.resize((wpx, hpx), Image.NEAREST), (R(p0[0]), R(p0[1])))
    return (gx0, gy0, gx1, gy1, crop)


def subpixels(img, v, info, k):
    gx0, gy0, gx1, gy1, crop = info
    a = np.array(crop).astype(int)
    d = ImageDraw.Draw(img)
    for gy in range(gy0, gy1):
        for gx in range(gx0, gx1):
            r, g, bb_ = a[gy - gy0, gx - gx0]
            p0 = v.p(gx * 3 - 150, gy * 3 - 84)
            p1 = v.p(gx * 3 - 147, gy * 3 - 81)
            if p1[0] < 0 or p0[0] > W or p1[1] < 0 or p0[1] > H:
                continue
            d.rectangle([R(p0[0]), R(p0[1]), R(p1[0]) - 1, R(p1[1]) - 1], fill=(8, 8, 10))
            wd = (p1[0] - p0[0]) / 4
            wv = min(r, g, bb_)
            cols = [(r, 0, 0), (wv, wv, wv), (0, 0, bb_), (0, g, 0)]
            for q, c in enumerate(cols):
                c = tuple(int(lerp(x0, x1, k)) for x0, x1 in zip(a[gy - gy0, gx - gx0], c))
                x0 = p0[0] + q * wd + wd * 0.14
                d.rectangle([R(x0), R(p0[1] + 2), R(x0 + wd * 0.72) - 1, R(p1[1] - 3)], fill=c)


def draw_front(b):
    v = CAM(b)
    img = background(b, beat_pulse(b), warmc=((60, 26, 50), (86, 32, 64), (112, 40, 76)))
    d = ImageDraw.Draw(img)
    # desk
    v.box(d, -600, 170, 600, 700, fill=(26, 22, 38))
    v.line(d, [(-600, 170), (600, 170)], (60, 50, 80), 1)
    # back glow
    on = screen_on(b)
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    pulse = 0.5 + 0.5 * beat_pulse(b)
    for k, al in ((26, 40), (16, 60), (8, 90)):
        a, c = v.p(-150 - k, -84 - k), v.p(150 + k, 84 + k)
        gd.rectangle([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(255, 60, 120, int(al * on * pulse)))
    # light projection under the stand
    a, c = v.p(-56, 172), v.p(56, 196)
    gd.ellipse([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(255, 40, 90, int(110 * on)))
    img.alpha_composite(gl)
    d = ImageDraw.Draw(img)
    # stand
    v.poly(d, [(-12, 92), (12, 92), (16, 150), (-16, 150)], GUN[2], OUT)
    v.poly(d, [(-80, 170), (0, 148), (80, 170), (52, 174), (0, 160), (-52, 174)], GUN[1], OUT)
    v.line(d, [(-70, 168), (0, 150), (70, 168)], GUN[3], 1)
    # body
    v.box(d, -155, -89, 155, 92, fill=(14, 14, 18), outline=OUT)
    v.box(d, -155, 88, 155, 96, fill=GUN[1], outline=OUT)
    if v.z < 2.5:
        a = v.p(0, 89)
        text(img, a[0], a[1], "ROG SWIFT", (150, 150, 170), bold=False, center=True)
    v.box(d, -150, -84, 150, 84, fill=(0, 0, 0))
    if on > 0:
        info = paste_game(img, v, game_image(b))
        if info and v.z >= 3.0:
            dd = ImageDraw.Draw(img)
            gx0, gy0, gx1, gy1, crop = info
            for gx in range(gx0, gx1 + 1):
                p = v.p(gx * 3 - 150, 0)
                dd.line([(R(p[0]), 0), (R(p[0]), H)], fill=(6, 6, 8))
            for gy in range(gy0, gy1 + 1):
                p = v.p(0, gy * 3 - 84)
                dd.line([(0, R(p[1])), (W, R(p[1]))], fill=(6, 6, 8))
        if info and v.z >= 8.0:
            subpixels(img, v, info, ease(seg(b, 9.0, 9.6)))
            if b >= 9.3:
                a, c = v.p(0, -6), v.p(3, -3)
                dd = ImageDraw.Draw(img)
                dd.rectangle([R(a[0]) - 2, R(a[1]) - 2, R(c[0]) + 1, R(c[1]) + 1], outline=OUT, width=4)
                dd.rectangle([R(a[0]) - 1, R(a[1]) - 1, R(c[0]), R(c[1])], outline=YEL, width=2)
        # power-on flash
        if POWER <= b < POWER + 0.3:
            a, c = v.p(-150, -84), v.p(150, 84)
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(fl).rectangle([R(a[0]), R(a[1]), R(c[0]), R(c[1])],
                                         fill=(255, 255, 255, int(200 * (1 - (b - POWER) / 0.3))))
            img.alpha_composite(fl)
    # drop: flash the frame on every half beat
    return img, v


# ======================= MIX SCENE (one pixel, colours = chords) =======================
def mix_levels(b):
    """(r, g, b) levels 0..1"""
    if b < 15.0:
        return (0, 0, 0)
    if b < 19.5:
        c = [c for (t, c) in COLS if t <= b][-1]
        prev = [c for (t, c) in COLS if t <= b - 0.2]
        p = prev[-1] if prev else (0, 0, 0)
        t0 = [t for (t, c) in COLS if t <= b][-1]
        k = ease(seg(b, t0, t0 + 0.2))
        return tuple(lerp(a, c_, k) for a, c_ in zip(p, c))
    j = int((b - 19.5) / 0.5)
    col = hsv(j * 0.17 + 0.05 + (b - 19.5) * 0.02, 0.8, 1.0)
    return tuple(x / 255 for x in col)


def color_name(lv):
    r, g, b_ = [round(x) for x in lv]
    return {(1, 0, 0): "RED", (1, 1, 0): "YELLOW", (0, 1, 1): "CYAN", (1, 1, 1): "WHITE", (1, 0, 1): "PINK",
            (0, 0, 0): "OFF"}.get((r, g, b_), "")


def draw_mix(b):
    img = background(b, beat_pulse(b), warmc=((40, 30, 66), (56, 36, 84), (76, 44, 100)))
    d = ImageDraw.Draw(img)
    lv = mix_levels(b)
    wv = min(lv)
    # the pixel: four bars
    x0, y0, x1, y1 = 64, 170, 296, 400
    rect(d, x0 - 6, y0 - 6, x1 + 6, y1 + 6, fill=(8, 8, 12), outline=OUT)
    bars = [("R", (255, 40, 40), lv[0]), ("W", (255, 255, 255), wv), ("B", (40, 80, 255), lv[2]),
            ("G", (40, 255, 80), lv[1])]
    bw = (x1 - x0) / 4
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for q, (nm, c, l) in enumerate(bars):
        bx0 = x0 + q * bw + 6
        bx1 = x0 + (q + 1) * bw - 6
        off = darken(c, 0.16)
        col = tuple(int(lerp(o, cc, l)) for o, cc in zip(off, c))
        rect(d, bx0, y0, bx1, y1, fill=col, outline=OUT)
        if l > 0.05:
            gd.rectangle([R(bx0) - 6, y0 - 6, R(bx1) + 6, y1 + 6], fill=c + (int(60 * l),))
        text(img, (bx0 + bx1) / 2, y1 + 12, nm, CREAM, scale=2, center=True)
    img.alpha_composite(glow)
    # the mixed colour (what your eye sees from far away)
    mixc = tuple(int(255 * x) for x in lv)
    cx, cy = SCX, 500
    d = ImageDraw.Draw(img)
    rect(d, 60, 452, 300, 552, fill=OUT)
    rect(d, 61, 453, 299, 551, fill=NAVY0)
    text(img, 66, 457, "FROM FAR AWAY YOU SEE:", CREAM_D)
    rect(d, 100, 472, 172, 544, fill=mixc, outline=CREAM)
    nm = color_name(lv) if b < 19.5 else ""
    text(img, 236, 500, nm, mixc if sum(mixc) > 120 else CREAM, scale=2, center=True, outline=OUT)
    return img


# ======================= BLACK SCENE (LCD vs OLED) =======================
def night(w, h, oled, b):
    im = Image.new('RGB', (w, h), (0, 0, 0))
    d = ImageDraw.Draw(im)
    blk = (0, 0, 0) if oled else (34, 34, 42)
    d.rectangle([0, 0, w, h], fill=blk)
    rnd = random.Random(9)
    for _ in range(30):
        x, y = rnd.randrange(0, w), rnd.randrange(0, h - 20)
        d.point((x, y), fill=(255, 255, 255))
    d.ellipse([w * 0.62, 10, w * 0.62 + 22, 32], fill=(250, 240, 200))
    d.ellipse([w * 0.62 + 7, 8, w * 0.62 + 29, 30], fill=blk)
    d.polygon([(0, h), (30, h - 18), (60, h - 8), (100, h - 22), (w, h - 6), (w, h)], fill=(14, 14, 18) if oled else (44, 44, 52))
    return im


def draw_black(b):
    img = background(b, beat_pulse(b), warmc=((30, 30, 50), (40, 40, 66), (52, 52, 84)))
    d = ImageDraw.Draw(img)
    panels = [("LCD", 16, 23.0, False), ("OLED", 188, 25.0, True)]
    for (nm, x0, t0, oled) in panels:
        if b < t0:
            continue
        yo = slide_in(b, t0, None, 60)
        y0 = 150 + yo
        inset_frame(img, x0, y0, x0 + 156, y0 + 108, nm, edge=(255, 120, 150) if oled else GOLD[2])
        pic = night(148, 86, oled, b)
        if oled and b >= 27.0:
            pass
        img.paste(pic, (x0 + 4, y0 + 18))
        # cross-section under the picture
        cy0 = y0 + 128
        d = ImageDraw.Draw(img)
        if not oled:
            bl = b >= 24.0
            gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(gl)
            # backlight
            rect(d, x0, cy0 + 60, x0 + 156, cy0 + 72, fill=(250, 250, 236) if bl else (90, 90, 96), outline=OUT)
            if bl:
                for k in range(6):
                    xx = x0 + 10 + k * 27
                    gd.line([(xx, cy0 + 58), (xx, cy0 + 28)], fill=(255, 255, 220, 120), width=3)
            # shutters (closed = "black", but light leaks)
            for k in range(6):
                xx = x0 + 4 + k * 26
                rect(d, xx, cy0 + 22, xx + 22, cy0 + 30, fill=(60, 62, 76), outline=OUT)
                if bl:
                    gd.rectangle([xx + 4, cy0 + 4, xx + 18, cy0 + 20], fill=(200, 200, 220, 60))
            img.alpha_composite(gl)
            d = ImageDraw.Draw(img)
            text(img, x0 + 78, cy0 + 78, "BACKLIGHT: ALWAYS ON", (250, 240, 180) if bl else CREAM_D, center=True)
            text(img, x0 + 78, cy0 + 90, "SHUTTERS LEAK", CREAM_D, center=True)
        else:
            off = b >= 27.0
            for k in range(6):
                xx = x0 + 4 + k * 26
                lit = (k in (1, 4)) or not off
                c = (255, 150, 180) if lit else (24, 22, 30)
                rect(d, xx, cy0 + 22, xx + 22, cy0 + 36, fill=c, outline=OUT)
                if lit:
                    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(gl).rectangle([xx + 4, cy0 + 4, xx + 18, cy0 + 20], fill=(255, 150, 180, 90))
                    img.alpha_composite(gl)
                    d = ImageDraw.Draw(img)
            text(img, x0 + 78, cy0 + 78, "EACH PIXEL = ITS OWN LIGHT", (255, 170, 200), center=True)
            text(img, x0 + 78, cy0 + 90, "OFF = TRUE BLACK" if off else "", CREAM_D, center=True)
    return img


# ======================= LANES SCENE (60 / 144 / 480 Hz) =======================
LANES = [(38.5, 60, 0.5), (39.5, 144, 0.25), (40.5, 480, 0.0625)]


def draw_lanes(b):
    img = background(b, beat_pulse(b), warmc=((50, 26, 60), (70, 32, 80), (92, 40, 100)))
    for i, (t0, hzv, iv) in enumerate(LANES):
        if b < t0:
            continue
        yo = slide_in(b, t0, None, 60)
        x0, y0 = 20, 150 + i * 124 + yo
        inset_frame(img, x0, y0, x0 + 320, y0 + 104, f"{hzv} HZ", edge=(255, 120, 150) if hzv == 480 else GOLD[2])
        strip = Image.new('RGB', (312, 82), (0, 0, 0))
        sd = ImageDraw.Draw(strip)
        for k, c in enumerate(SKY):
            sd.rectangle([0, k * 10, 312, k * 10 + 9], fill=c)
        sd.rectangle([0, 60, 312, 82], fill=(22, 6, 40))
        for k in range(0, 312, 24):
            sd.line([(k, 60), (k - 40, 82)], fill=(220, 60, 200))
        sd.line([(0, 60), (312, 60)], fill=(255, 150, 230))
        tq = math.floor((b - 38.0) / iv) * iv
        speed = 80.0
        lay = Image.new('RGBA', (312, 82), (0, 0, 0, 0))
        for k, al in ((3, 50), (2, 90), (1, 140), (0, 255)):
            tt = tq - k * iv
            x = ((tt * speed) % 360) - 24
            ld = ImageDraw.Draw(lay)
            u = Image.new('RGBA', (312, 82), (0, 0, 0, 0))
            draw_ufo(ImageDraw.Draw(u), x, 34, 2.4, b, blink=False)
            if al < 255:
                u.putalpha(u.split()[3].point(lambda q, al=al: int(q * al / 255)))
            lay.alpha_composite(u)
        strip = strip.convert('RGBA')
        strip.alpha_composite(lay)
        img.paste(strip.convert('RGB'), (x0 + 4, y0 + 18))
        jump = R(speed * iv)
        s = f"JUMPS {jump} PX" if hzv != 480 else f"JUMPS {jump} PX"
        text(img, x0 + 316 - tw(s), y0 + 4, s, YEL if hzv == 480 else CREAM_D)
    return img


# ======================= OVERLAYS =======================
LABELS_F = [
    (8.0, 9.0, "1 PIXEL", lambda b: (UFO_W[0] - 6 + 1.5, UFO_W[1] - 3 + 1.5), (40, -120)),
    (9.3, 12.5, "1 PIXEL", lambda b: (0, -6), (40, -110)),
    (9.6, 12.5, "4 LIGHTS: R  W  B  G", lambda b: (1.5, -3), (20, 90)),
]


def render_frame(b):
    sc = scene_of(b)
    v = IDV
    if sc == 'front':
        img, v = draw_front(b)
    elif sc == 'mix':
        img = draw_mix(b)
    elif sc == 'black':
        img = draw_black(b)
    else:
        img = draw_lanes(b)
    img = img.convert('RGBA')
    speedup_rings(img, b)
    if sc == 'front':
        for (lb0, lb1, s, anc, off) in LABELS_F:
            if lb0 <= b < lb1:
                draw_label(img, v, b, lb0, s, anc(b), off)
        if 9.5 <= b < 12.5:
            yo = slide_in(b, 9.5, 12.5, 60)
            inset_frame(img, 50, 520 + yo, 310, 572 + yo, "THIS SCREEN HAS")
            text(img, SCX, 536 + yo, "2560 x 1440 = 3,686,400", YEL, center=True)
            text(img, SCX, 552 + yo, "PIXELS", CREAM_D, center=True)
        if 30.5 <= b < 38.0 or 46.0 <= b < 51.75:
            yo = slide_in(b, 30.5, 38.0, 60) if b < 38 else slide_in(b, 46.0, 51.75, 60)
            inset_frame(img, 70, 500 + yo, 290, 560 + yo, "NEW PICTURES DRAWN")
            text(img, SCX, 520 + yo, str(frame_no(b)), YEL, scale=3, center=True)
    if POWER <= b < POWER + 1.0:
        pop_word(img, SCX, 400, "ON!", b - POWER, (255, 120, 150), scale=3, life=1.0)
    for (t, c) in COLS:
        if t <= b < t + 0.8 and sc == 'mix':
            pass
    draw_cards(img, b, CARDS, "WHY DOES 480 HZ\nFEEL SO SMOOTH?", "YOUR SCREEN REDRAWS 480 TIMES A SECOND",
               hook_kw="480 HZ", strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: WHAT HZ IS YOUR SCREEN?")
    confetti(img, b)
    draw_hud(img, b, "REFRESH", hz_text(b), lcd_col=(255, 140, 170))
    return finish(img, b, EVENTS, extra_flash={'power': 0.12, 'pix_off': 0.1})


# ======================= AUDIO =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, blip, thump, whoosh, noise, env, hp1, lp1, bp, sine, pulse, tri, hz, SR, mix, delay
    TR = -5
    S.std_music(tr=TR, plan={'hat': [0.4, 0.5, 0.6, 0.7, 0.8]})
    S.apply_music_fx()
    TUNE = {52.0: 81, 52.5: 85, 53.0: 84, 53.5: 89, 54.0: 86, 54.5: 91, 55.0: 93}
    ROOT = 69 + TR

    def chirp(b, vol, f0=1800, f1=5200, dur=0.035, pan=0.0):
        x = sine(f0, dur, f_end=f1) * env(int(dur * SR), a=0.001, d=dur * 0.4)
        x = x + hp1(noise(dur), 4000) * env(int(dur * SR), a=0.0005, d=0.004) * 0.5
        put(sig, b, x, vol, pan)

    def power_on(b, vol):
        put(sig, b, thump(70, 40, 0.5), vol)
        put(sig, b, sine(200, 0.35, f_end=1600) * env(int(0.35 * SR), a=0.01, d=0.15), vol * 0.25)
        for j, m in enumerate((69, 76, 81, 88)):
            put(sig, b + 0.12 + j * 0.06, S.ding(m + TR, 0.5), vol * 0.16)

    def chord_of(c):
        r, g, b_ = c
        notes = []
        if r: notes.append(ROOT + 12)
        if g: notes.append(ROOT + 16)
        if b_: notes.append(ROOT + 19)
        if r and g and b_: notes.append(ROOT + 24)
        return notes

    def extra(b, name, k):
        if name == 'power':
            power_on(b, 0.25 if k.get('soft') else 0.45)
            return True
        if name == 'zoom':
            put(sfx, b, whoosh(0.5, 300, 4000), 0.25)
            for j in range(4):
                put(sig, b + 0.4 + j * 0.0625, blip(88 + TR + j * 2, 0.03, 0.125), 0.06)
            return True
        if name == 'zoom_out':
            put(sfx, b, whoosh(0.5, 4000, 300), 0.22)
            return True
        if name == 'subpix':
            for j, m in enumerate((ROOT + 12, ROOT + 24, ROOT + 19, ROOT + 16)):
                put(sig, b + j * 0.1, S.ding(m, 0.5), 0.08, pan=-0.45 + 0.3 * j)
            return True
        if name == 'color':
            if k.get('c'):
                for j, m in enumerate(chord_of(k['c'])):
                    put(sig, b + j * 0.03, S.ding(m, 0.8), 0.07)
                put(sig, b, thump(140, 70, 0.1), 0.15)
            else:
                prog = [(0, 4, 7), (5, 9, 12), (7, 11, 14), (3, 7, 10), (0, 4, 7)][k['j']]
                for j, m in enumerate(prog):
                    put(sig, b + j * 0.04, S.ding(ROOT + 12 + m, 0.5), 0.06)
            return True
        if name == 'lcd' or name == 'oled':
            put(sfx, b, whoosh(0.35, 300, 2500), 0.2)
            put(sig, b, blip(76 + TR if name == 'lcd' else 81 + TR, 0.08, 0.5), 0.08)
            return True
        if name == 'backlight':
            d_ = 3.0 * SPB
            t = np.arange(int(d_ * SR)) / SR
            x = np.sign(np.sin(2 * np.pi * 120 * t)) * 0.3 + np.sin(2 * np.pi * 240 * t) * 0.3
            x = lp1(x, 900) * np.clip(t / 0.05, 0, 1) * np.clip((d_ - t) / 0.2, 0, 1)
            put(sig, b, x, 0.05)
            return True
        if name == 'pix_off':
            for j in range(4):
                put(sig, b + j * 0.06, blip(88 + TR - j * 3, 0.04, 0.5), 0.08)
            put(sig, b, thump(100, 40, 0.3), 0.3)
            return True
        if name == 'sweep':
            if k.get('tog'):
                chirp(b, 0.22)
            else:
                d_ = k['dur'] * SPB
                chirp(b, 0.3, 900, 4800, min(0.25, d_), pan=0.0)
                put(sig, b, blip(ROOT + 12 + [0, 3, 7, 12][k['j'] % 4], 0.05, 0.25), 0.07)
            return True
        if name == 'lane':
            put(sfx, b, whoosh(0.3, 400, 3000), 0.18)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    # Q5: each lane ticks at its own rate (60 = slow ticks, 480 = a buzz)
    for (t0, hzv, iv) in LANES:
        bb = t0
        while bb < 46.0 - 1e-9:
            if hzv == 480:
                chirp(bb, 0.06, 3000, 6000, 0.02, pan=0.35)
            else:
                chirp(bb, 0.14 if hzv == 60 else 0.1, 1200 if hzv == 60 else 2000, 2400 if hzv == 60 else 4000, 0.03,
                      pan=-0.35 if hzv == 60 else 0.0)
            bb += iv
    # build + drop: the redraw chirp is the hi-hat, the colours sing the tune
    bb = 50.0
    while bb < 56.0 - 1e-9:
        if not (51.75 <= bb < 52.0):
            chirp(bb, 0.12 if bb < 52 else 0.16, pan=0.25 if int(bb * 4) % 2 else -0.25)
        bb += 0.25
    for b0, m in TUNE.items():
        put(sig, b0, S.ding(m + TR, 0.45), 0.08, pan=0.15)
    power_on(56.0, 0.3)
    S.master(out, sig_gain=1.5)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
