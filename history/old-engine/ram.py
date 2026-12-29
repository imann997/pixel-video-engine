"""HOW DOES RAM WORK?  (PC parts #1)  -- the stick is a silver Trident Z Royal.
  python ram.py --sheet 0,9,17 sheet.png      python ram.py --audio ram_audio.wav
  python ram.py --video ram.mp4 --audio ram_audio.wav

Storyboard (beats, 120 BPM):
  0-2.5   HOOK  the Royal drops into the slot, latches CLICK, the crystal lights up. "IT FORGETS EVERYTHING IN 64 MS"
  2.5-6   TOO FAST TO SEE: rewind, slow-mo insert, slow CLICK at 5.75
  6-14    1 WHAT IS RAM FOR?        wide board: SSD (shelf) -> RAM (desk) -> CPU (worker)
  14-22   2 WHERE DOES A BIT LIVE?  X-ray the heatspreader, dive into a chip: transistor gate + capacitor bucket
  22-30   3 WHY DOES IT FORGET?     buckets leak, refresh sweeps every 64 ms, power off = all gone
  30-38   4 HOW IS ONE BIT FOUND?   row (word line) + column (bit line) = address
  38-46   5 WHAT DOES DDR MEAN?     clock: 1 send per tick -> 2 sends per tick (the hats double)
  46-52   ALL TOGETHER (build)      SSD -> RAM -> CPU nonstop, faster and faster   | 51.75 short breath
  52-56   REAL SPEED (drop)         hero shot, the crystal glows, 28.8 GB/s
  56-58   FINAL HIT + FOLLOW        "COMMENT: HOW MUCH RAM DO YOU HAVE?"
  58-60   the stick lifts back out -> loops to frame 0
The famous model is only the LOOK (an easter egg). It is never named in cards, labels or prompts.
"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

# ======================= TIMELINE =======================
CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT IS RAM FOR?", "A FAST DESK FOR THE CPU", 9.0),
    (14.0, 22.0, 2, "WHERE DOES A BIT LIVE?", "FULL BUCKET = 1, EMPTY = 0", 18.0),
    (22.0, 30.0, 3, "WHY DOES IT FORGET?", "THE BUCKETS LEAK", 23.25),
    (30.0, 38.0, 4, "HOW IS ONE BIT FOUND?", "ROW + COLUMN = ADDRESS", 32.0),
    (38.0, 46.0, 5, "WHAT DOES DDR MEAN?", "DOUBLE DATA RATE", 39.25),
    (46.0, 52.0, None, "ALL TOGETHER", "SSD -> RAM -> CPU, NONSTOP", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "28.8 GB EVERY SECOND", 52.0),
]
STRIP2 = [(11.0, 14.0, "SSD = SHELF, RAM = DESK"),
          (20.25, 22.0, "32 GB = 275 BILLION BUCKETS"),
          (25.0, 28.5, "REFILLED EVERY 64 MS"),
          (28.75, 30.0, "POWER OFF = ALL GONE"),
          (42.0, 44.0, "SENDS ON UP + DOWN TICKS"),
          (44.0, 46.0, "3.6 BILLION SENDS A SECOND")]

# stick insertion: lift (world units above seated)
def lift(b):
    if b < 0.5:
        return 110.0
    if b < 0.95:
        return 110.0 * (1 - ease_in(seg(b, 0.5, 0.95)))
    if b < 2.6:
        return 0.0
    if b < 3.3:                                   # rewind: back out
        return 110.0 * ease(seg(b, 2.6, 3.3))
    if b < 5.75:                                  # slow-mo insert
        return 110.0 * (1 - ease(seg(b, 3.6, 5.75)) ** 0.8)
    if b < 58.6:
        return 0.0
    return 110.0 * ease(seg(b, 58.6, 59.8))


def latch_closed(b):
    """0 = open, 1 = closed (snaps as the stick seats)."""
    if b < 0.95:
        return 0.0
    if b < 2.6:
        return ease_out(seg(b, 0.95, 1.05))
    if b < 3.3:
        return 1 - seg(b, 2.6, 2.8)
    if b < 5.75:
        return 0.0
    if b < 58.6:
        return ease_out(seg(b, 5.75, 6.0))
    return 1 - seg(b, 58.6, 58.8)


def rgb_on(b):
    if b < 1.0 or (2.6 <= b < 5.8) or b >= 58.6:
        return 0.0
    return min(1.0, (b - (1.0 if b < 2.6 else 5.8)) / 0.3)


def xray(b):
    return ease(seg(b, 14.7, 15.2)) * (1 - seg(b, 37.9, 38.0))


# ---------------- data transfers (packets on the board) ----------------
# (launch beat, travel beats, x0, x1, lane, kind)
XFER = []
CPU_X, SLOT_L, SLOT_R, SSD_X = -228, -126, 126, 186


def xfer(b0, dur, x0, x1, lane=1, kind='d'):
    XFER.append((b0, dur, x0, x1, lane, kind))


# hook: a quick burst once the stick is in
for j in range(6):
    xfer(1.5 + j * 0.25, 0.35, SLOT_L, CPU_X, j % 3)
# Q1: game loads from the SSD (slow), then RAM <-> CPU ping-pong (fast)
for j, bb in enumerate((8.5, 9.0, 9.5, 10.0)):
    xfer(bb, 0.9, SSD_X, SLOT_R, j % 3, 'big')
for j in range(14):
    bb = 10.5 + j * 0.25
    if j % 2 == 0:
        xfer(bb, 0.25, SLOT_L, CPU_X, j % 3)
    else:
        xfer(bb, 0.25, CPU_X, SLOT_L, (j + 1) % 3)
# Q5: one send per tick, then two per tick
Q5_SENDS = [38.5 + j for j in range(4)] + [42.0 + j * 0.5 for j in range(8)]
for j, bb in enumerate(Q5_SENDS):
    xfer(bb, 0.5 if bb < 42 else 0.45, SLOT_L, CPU_X, j % 3, 'q5')
# all together: faster and faster
bb = 46.0
j = 0
while bb < 51.75 - 1e-9:
    rate = 1.0 if bb < 48 else 0.5 if bb < 50 else 0.25
    xfer(bb, 0.4, SSD_X, SLOT_R, j % 3, 'd')
    xfer(bb + rate / 2, 0.3, SLOT_L, CPU_X, (j + 1) % 3, 'd')
    j += 1
    bb += rate
# drop: full speed
for j in range(32):
    xfer(52.0 + j * 0.125, 0.2, SLOT_L, CPU_X, j % 3, 'fast')
    if j % 2 == 0:
        xfer(52.0 + j * 0.125, 0.3, SSD_X, SLOT_R, (j // 2) % 3, 'fast')

# ---------------- the chip (cells) ----------------
NR, NC, PITCH = 6, 6, 46
random.seed(11)
BITS = [[1 if random.random() < 0.55 else 0 for c in range(NC)] for r in range(NR)]
FOCUS = (2, 2)
BITS[2][2] = 1
BITS[2][3] = 0
REFRESH = [24.0, 25.0, 26.0, 27.0]
POWER_OFF, POWER_ON = 28.5, 30.1
FETCH = [(31.0, 2, 3), (33.0, 4, 1), (34.0, 1, 4), (35.0, 5, 2), (36.0, 3, 0), (37.0, 0, 5)]


def cell_xy(r, c):
    return ((c - (NC - 1) / 2) * PITCH, (r - (NR - 1) / 2) * PITCH)


def level(r, c, b):
    bit = BITS[r][c]
    if (r, c) == FOCUS and b < 17.75:
        return 0.0 if b < 17.0 else ease(seg(b, 17.0, 17.75))
    if not bit:
        return 0.0
    if b < 22.25:
        return 1.0
    if b < 30.0:
        last = 22.25
        for rb in REFRESH:
            t_row = rb + r * 0.07
            if b >= t_row:
                last = t_row
        lv = 1.0 - min(0.62, (b - last) * (0.55 if last == 22.25 else 0.6))
        if b >= POWER_OFF:
            lv *= max(0.0, 1 - (b - POWER_OFF) / 0.7)
        return max(0.0, lv)
    return ease(seg(b, POWER_ON + r * 0.08, POWER_ON + r * 0.08 + 0.3))


def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    add(0.95, 'latch')
    add(1.0, 'rgb')
    add(5.75, 'latch', slow=True)
    add(5.8, 'rgb')
    for (b0, dur, x0, x1, lane, kind) in XFER:
        add(b0, 'xfer', lane=lane, kind=kind, up=x1 < x0)
    # Q1
    add(6.0, 'zoom_whoosh')
    for j, bb in enumerate((6.75, 7.25, 7.75)):
        add(bb, 'label', i=j)
    add(9.0, 'sub_pop')
    add(10.25, 'pop')
    add(11.0, 'sub_pop')
    # Q2
    add(14.5, 'zoom_whoosh')
    add(14.75, 'xray')
    add(15.25, 'label', i=3)
    add(15.5, 'dive')
    add(16.75, 'label', i=4)
    add(17.25, 'label', i=5)
    add(17.0, 'gate')
    add(17.75, 'fill')
    add(18.0, 'sub_pop')
    add(18.75, 'zero')
    add(19.5, 'zoom_whoosh')
    for r in range(NR):
        add(19.75 + r * 0.125, 'digits', r=r)
    add(20.25, 'sub_pop')
    # Q3
    add(23.25, 'sub_pop')
    for j in range(5):
        add(22.75 + j * 0.25, 'drip', j=j)
    for rb in REFRESH:
        add(rb, 'refresh')
    add(25.0, 'sub_pop')
    add(POWER_OFF, 'power_off')
    add(28.75, 'sub_pop')
    # Q4
    add(POWER_ON, 'power_on')
    add(31.0 - 0.25, 'label', i=6)
    add(31.5 - 0.25, 'label', i=7)
    add(32.0, 'sub_pop')
    for (fb, r, c) in FETCH:
        add(fb, 'fetch', r=r, c=c)
    # Q5
    add(38.0, 'dive_out')
    add(39.25, 'sub_pop')
    add(42.0, 'sub_pop')
    add(44.0, 'sub_pop')
    # together / outro
    add(46.0, 'zoom_whoosh')
    add(47.0, 'sub_pop')
    add(58.5, 'unlatch')
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()


# ======================= CAMERA =======================
HOOK = (0, -78, 1.25)
WIDE = (-40, -24, 0.6)
CHIP_X = -72
CAM_A = Cam([
    (0.0, HOOK), (2.5, HOOK),
    (3.3, (0, -60, 1.1)), (4.3, (0, -30, 1.45)), (5.6, (-8, -20, 1.55)), (6.0, (-8, -20, 1.55)),
    (7.0, WIDE), (10.25, WIDE), (11.0, (-50, -20, 0.68)), (14.0, (-60, -20, 0.72)),
    (14.6, (-10, -46, 1.3)), (15.4, (-10, -46, 1.3)), (16.0, (CHIP_X, -40, 9.0)), (37.75, (CHIP_X, -40, 9.0)),
    (38.0, (-160, -36, 1.5)), (46.0, (-160, -36, 1.6)),
    (46.75, WIDE), (51.75, (-40, -24, 0.68)),
    (52.0, (0, -52, 1.3)), (56.0, (0, -52, 1.38)),
    (57.0, HOOK), (60.1, HOOK),
], cuts=(16.0, 38.0, 52.0),
    shake=lambda b: [(eb, {'latch': 2.0, 'speedup': 1.5, 'finale': 3.0, 'power_off': 2.0, 'fill': 1.0,
                            'xray': 1.0}.get(n, 0)) for (eb, n, k) in EVENTS if eb <= b and b - eb < 0.75])

GRID = (0, 0, 1.15)
CAM_B = Cam([
    (0.0, (0, 0, 0.6)), (16.0, (0, 0, 0.6)),
    (16.6, (cell_xy(*FOCUS)[0] + 6, cell_xy(*FOCUS)[1], 3.2)), (19.25, (cell_xy(*FOCUS)[0] + 6, cell_xy(*FOCUS)[1], 3.2)),
    (19.9, GRID), (22.0, GRID), (30.0, GRID), (38.0, (0, 0, 1.2)),
], shake=lambda b: [(eb, {'speedup': 1.5, 'power_off': 2.5, 'fill': 1.2, 'refresh': 0.6, 'power_on': 1.5}.get(n, 0))
                    for (eb, n, k) in EVENTS if eb <= b and b - eb < 0.75])


def scene_b_mix(b):
    """0 = board, 1 = inside the chip."""
    if b < 15.75 or b >= 38.25:
        return 0.0
    if b < 16.25:
        return seg(b, 15.75, 16.25)
    if b < 37.75:
        return 1.0
    return 1.0 - seg(b, 37.75, 38.25)


# ======================= DRAWING: THE BOARD =======================
BOARD = (26, 30, 42)
_logo_cache = {}


def logo_font(sz):
    if sz not in _logo_cache:
        _logo_cache[sz] = load_font('script', sz)
    return _logo_cache[sz]


def draw_board(img, d, v, b):
    # slab
    v.box(d, -380, 0, 380, 30, fill=BOARD)
    v.line(d, [(-380, 0), (380, 0)], (40, 44, 58), max(1, R(v.z)))
    # traces inside the board (the data highway)
    for lane, y in enumerate((9, 15, 21)):
        v.line(d, [(CPU_X, y), (SLOT_L, y)], (40, 46, 70), max(1, R(v.z * 1.2)))
        v.line(d, [(SLOT_R, y), (SSD_X, y)], (40, 46, 70), max(1, R(v.z * 1.2)))
    # silkscreen
    if v.z > 0.9:
        a = v.p(-40, 22)
        text(img, a[0], a[1], "DIMM A2", (120, 124, 150), bold=False)
    # vias
    for x in range(-370, 380, 23):
        a = v.p(x, 26)
        d.point((R(a[0]), R(a[1])), fill=(70, 70, 90))
    # CPU (socket + substrate + lid)
    v.box(d, CPU_X - 100, -10, CPU_X + 4, 0, fill=(40, 42, 50))
    v.box(d, CPU_X - 92, -16, CPU_X - 4, -10, fill=(36, 110, 66))
    v.box(d, CPU_X - 84, -28, CPU_X - 12, -16, fill=(186, 190, 200))
    v.box(d, CPU_X - 84, -28, CPU_X - 12, -25, fill=(226, 230, 238))
    v.box(d, CPU_X - 84, -19, CPU_X - 12, -16, fill=(140, 144, 160))
    # SSD (M.2 2280) + its slot
    v.box(d, SSD_X - 6, -9, SSD_X + 6, 0, fill=(30, 30, 36))
    v.box(d, SSD_X + 4, -7, SSD_X + 150, -2, fill=(24, 24, 28))
    v.box(d, SSD_X + 20, -10, SSD_X + 60, -7, fill=(40, 40, 46))
    v.box(d, SSD_X + 70, -10, SSD_X + 110, -7, fill=(40, 40, 46))
    v.box(d, SSD_X + 24, -9, SSD_X + 104, -7, fill=(228, 228, 236))
    v.box(d, SSD_X + 24, -9, SSD_X + 40, -7, fill=(200, 60, 50))
    v.box(d, SSD_X + 140, -6, SSD_X + 146, -3, fill=(180, 160, 90))


def packets(img, v, b, alpha=255):
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    cols = [(108, 236, 206), (255, 214, 64), (255, 120, 200)]
    lanes = (9, 15, 21)
    lit = set()
    for (b0, dur, x0, x1, lane, kind) in XFER:
        t = (b - b0) / dur
        if not (0 <= t < 1):
            continue
        x = lerp(x0, x1, ease(t) if kind == 'big' else t)
        y = lanes[lane]
        col = cols[lane]
        ln = 10 if kind == 'big' else 6 if kind != 'fast' else 14
        sgn = 1 if x1 > x0 else -1
        a, c = v.p(x - sgn * ln, y), v.p(x, y)
        hh_ = max(2, R(1.5 * v.z))
        fd.rectangle([R(min(a[0], c[0])), R(a[1]) - hh_, R(max(a[0], c[0])) + 1, R(c[1]) + hh_], fill=col + (alpha,))
        for k in range(1, 4):
            a2 = v.p(x - sgn * (ln + 4 * k), y)
            fd.point((R(a2[0]), R(a2[1])), fill=col + (int(alpha * (1 - k / 4)),))
        lit.add((lane, x0, x1))
    # traces glow while busy
    img.alpha_composite(fx)


# ---------------- the Trident Z Royal ----------------
MIR = [(240, 242, 248), (218, 222, 232), (198, 202, 214), (182, 186, 200), (214, 218, 228), (236, 238, 244),
       (166, 170, 186)]


def crystal_col(x, b, k=0.0):
    on = rgb_on(b)
    speed = 0.18 if b < 46 else 0.35 if b < 52 else 0.6
    hue = (x / 260.0 + b * speed) % 1.0
    beat = 0.0
    c = hsv(hue, 0.62 - 0.3 * beat, 1.0)
    off = (196, 200, 214)
    c = tuple(int(lerp(o, cc, on)) for o, cc in zip(off, c))
    if k:
        c = lighten(c, k) if k > 0 else darken(c, 1 + k)
    return c


def draw_stick(img, d, v, b, sb, xr=0.0):
    """front elevation of the Royal. sb = y of the contact edge (seated: -4)."""
    L, Rx = -120, 120
    # PCB + DRAM chips (seen when X-rayed)
    v.box(d, L + 2, sb - 66, Rx - 2, sb - 8, fill=(20, 20, 24))
    for k in range(8):
        cx = L + 18 + k * 28.5
        v.box(d, cx - 11, sb - 52, cx + 11, sb - 26, fill=(34, 34, 40))
        v.box(d, cx - 11, sb - 52, cx + 11, sb - 50, fill=(60, 60, 70))
        if v.z > 2:
            a = v.p(cx - 8, sb - 46)
            text(img, a[0], a[1], "D4", (110, 110, 130), bold=False)
    # gold fingers + notch
    v.box(d, L + 2, sb - 8, Rx - 2, sb, fill=(30, 30, 34))
    x = L + 4
    while x < Rx - 4:
        if not (-14 <= x <= -9):
            v.box(d, x, sb - 7, x + 2, sb, fill=(222, 178, 64))
        x += 3
    if sb < -16:
        v.box(d, -14, sb - 6, -9, sb + 1, fill=NAVY1)
    # heatspreader on its own layer (so it can be X-rayed)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    top, bot = sb - 66, sb - 10
    hgt = bot - top
    edges = [0, 0.12, 0.3, 0.52, 0.7, 0.86, 0.94, 1.0]
    for i in range(len(edges) - 1):
        v.box(ld, L, top + hgt * edges[i], Rx, top + hgt * edges[i + 1] + 0.6, fill=MIR[i] + (255,))
    # reflections: two diagonal sheen bands that drift with the camera
    off = (v.cx * 0.15) % 60
    for x0 in (-80 + off, 10 + off * 0.7):
        v.poly(ld, [(x0, top), (x0 + 16, top), (x0 - 6, bot), (x0 - 22, bot)], (252, 252, 255, 140))
    # the angled seam between the two plates
    v.line(ld, [(-38, top), (-30, top + 10), (-30, bot)], (120, 124, 140, 255), max(1, R(v.z * 0.8)))
    v.line(ld, [(-29, top + 10), (-29, bot)], (250, 250, 255, 255), 1)
    # outline + dark end cap (right)
    v.box(ld, Rx - 7, top, Rx, bot, fill=(46, 46, 56, 255))
    v.box(ld, Rx - 5, top, Rx - 3, bot, fill=(140, 144, 162, 255))
    ol = (60, 62, 76, 255)
    a, c = v.p(L, top), v.p(Rx, bot)
    ld.rectangle([R(a[0]), R(a[1]), R(c[0]) - 1, R(c[1]) - 1], outline=ol)
    # logo
    if v.z > 0.45:
        for line_, dx, dy in (("Trident Z", 30, top + 16), ("Royal", 52, top + 31)):
            sz = max(6, R(9.5 * v.z))
            f = logo_font(sz)
            p = v.p(dx, dy)
            ld.fontmode = "1"
            ld.text((R(p[0]), R(p[1])), line_, font=f, fill=(30, 30, 38, 255))
    # the two light clips that hang off the crystal
    for cx in (-6, 14):
        col = crystal_col(cx, b, 0.25)
        v.line(ld, [(cx, top - 1), (cx, top + 13), (cx + 5, top + 13), (cx + 5, top - 1)], OUT + (255,),
               max(2, R(v.z * 2.6)))
        v.line(ld, [(cx, top - 1), (cx, top + 13), (cx + 5, top + 13), (cx + 5, top - 1)], col + (255,),
               max(1, R(v.z * 1.4)))
    if xr > 0:
        al = lay.split()[3].point(lambda q: int(q * (1 - 0.88 * xr)))
        lay.putalpha(al)
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    # crystal light bar: faceted gems
    ctop, cbot = top - 15, top
    step = 8
    x = L
    k = 0
    while x < Rx:
        x2 = min(Rx, x + step)
        mid = (x + x2) / 2
        up = k % 2 == 0
        c0 = crystal_col(mid, b)
        v.poly(d, [(x, cbot), (x2, cbot), (mid, ctop + 3)], crystal_col(mid, b, 0.18 if up else -0.12))
        v.poly(d, [(x, ctop + 3), (x2, ctop + 3), (mid, cbot)], crystal_col(mid + 4, b, -0.25 if up else 0.3))
        v.poly(d, [(x, ctop + 3), (mid, ctop + 3 + (cbot - ctop - 3) / 2), (x, cbot)], c0)
        k += 1
        x += step
    v.line(d, [(L, ctop + 3), (Rx, ctop + 3)], crystal_col(0, b, 0.5), max(1, R(v.z * 0.6)))
    # trident fins (left section), mirror chrome with a coloured edge
    for j, fx in enumerate((-114, -90, -66)):
        pts = [(fx, ctop + 3), (fx + 18, ctop + 3), (fx + 22, ctop - 9), (fx + 6, ctop - 9)]
        v.poly(d, pts, (224, 228, 238), OUT)
        v.poly(d, [(fx + 2, ctop + 2), (fx + 9, ctop + 2), (fx + 12, ctop - 8), (fx + 7, ctop - 8)], (250, 250, 255))
        v.line(d, [(fx + 6, ctop - 9), (fx + 22, ctop - 9)], crystal_col(fx + 10, b, 0.2), max(1, R(v.z)))
    # glow above the crystal when lit
    on = rgb_on(b)
    if on > 0 and v.z > 0.4:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        for x in range(L, Rx, 12):
            c = crystal_col(x + 6, b)
            a, c2 = v.p(x, ctop - 6), v.p(x + 12, ctop + 1)
            gd.rectangle([R(a[0]), R(a[1]), R(c2[0]), R(c2[1])], fill=c + (int(60 * on),))
        img.alpha_composite(gl)
    return top, ctop


def draw_slot(d, v, b):
    # black DIMM slot with latches
    v.box(d, -136, -14, 136, 0, fill=(26, 26, 32))
    v.box(d, -136, -14, 136, -12, fill=(56, 56, 66))
    v.line(d, [(-130, -6), (130, -6)], (10, 10, 14), max(1, R(v.z)))
    k = latch_closed(b)
    for sgn in (-1, 1):
        hx, hy = sgn * 138, 0
        ang = (1 - k) * 0.55 * sgn
        pts = [(-5, 0), (5, 0), (5, -30), (-5, -30), (-5 if sgn > 0 else 5, -30)]
        rot = [(hx + px * math.cos(ang) - py * math.sin(ang), hy + px * math.sin(ang) + py * math.cos(ang))
               for px, py in pts[:4]]
        v.poly(d, rot, (60, 60, 72), OUT)
        tip = [(hx + px * math.cos(ang) - py * math.sin(ang), hy + px * math.sin(ang) + py * math.cos(ang))
               for px, py in ((-sgn * 8, -26), (0, -26), (0, -20), (-sgn * 5, -20))]
        v.poly(d, tip, (84, 84, 98), OUT)


def render_board(b):
    v = CAM_A(b)
    img = background(b, beat_pulse(b))
    grid(img, v)
    d = ImageDraw.Draw(img)
    draw_board(img, d, v, b)
    sb = -4 - lift(b)
    # contact glow on the slot when seated + data is flowing
    draw_slot(d, v, b)
    top, ctop = draw_stick(img, d, v, b, sb, xray(b))
    draw_slot_front(d, v, b, sb)
    packets(img, v, b)
    return img, v, top, ctop


def draw_slot_front(d, v, b, sb):
    # slot lips in front of the stick's contacts (stick sits IN the slot)
    if sb > -16:
        v.box(d, -136, -14, 136, -9, fill=(26, 26, 32))
        v.box(d, -136, -14, 136, -12, fill=(56, 56, 66))


# ======================= DRAWING: INSIDE THE CHIP =======================
def render_chip(b):
    v = CAM_B(b)
    pulse = beat_pulse(b)
    img = background(b, pulse, warmc=((22, 40, 56), (30, 56, 70), (40, 72, 84)))
    d = ImageDraw.Draw(img)
    dark = 0.0
    if POWER_OFF <= b < POWER_ON:
        dark = min(1.0, (b - POWER_OFF) / 0.4) * (1 - seg(b, POWER_ON - 0.1, POWER_ON))
    # silicon die
    hw = NC * PITCH / 2 + 26
    hh = NR * PITCH / 2 + 26
    v.box(d, -hw, -hh, hw, hh + 30, fill=(36, 40, 58))
    v.box(d, -hw, -hh, hw, -hh + 4, fill=(56, 62, 88))
    w1 = max(1, R(v.z * 1.2))
    fetch = None
    for (fb, r, c) in FETCH:
        if fb <= b < fb + 1.0:
            fetch = (fb, r, c)
    # word lines (rows) + bit lines (columns)
    for r in range(NR):
        x0, y0 = cell_xy(r, 0)
        x1, _ = cell_xy(r, NC - 1)
        col = (70, 80, 120)
        if fetch and fetch[1] == r and b < fetch[0] + 0.9:
            col = YEL
        if 24 <= b < 28.5 and any(0 <= b - (rb + r * 0.07) < 0.18 for rb in REFRESH):
            col = (140, 255, 230)
        v.line(d, [(x0 - 30, y0 - 15), (x1 + 20, y0 - 15)], col, w1)
    for c in range(NC):
        x0, y0 = cell_xy(0, c)
        _, y1 = cell_xy(NR - 1, c)
        col = (70, 80, 120)
        if fetch and fetch[2] == c and fetch[0] + 0.3 <= b < fetch[0] + 0.9:
            col = (255, 140, 200)
        v.line(d, [(x0 - 17, y0 - 22), (x0 - 17, y1 + 40)], col, w1)
    # sense amps along the bottom
    sy = cell_xy(NR - 1, 0)[1] + 34
    for c in range(NC):
        x0, _ = cell_xy(0, c)
        v.box(d, x0 - 24, sy, x0 - 10, sy + 10, fill=(60, 66, 96), outline=OUT)
    # cells
    for r in range(NR):
        for c in range(NC):
            cx, cy = cell_xy(r, c)
            lv = level(r, c, b)
            # transistor (gate)
            gate_open = False
            if (r, c) == FOCUS and 17.0 <= b < 17.9:
                gate_open = True
            if fetch and fetch[1] == r and fetch[0] <= b < fetch[0] + 0.9:
                gate_open = True
            if 24 <= b < 28.5 and any(0 <= b - (rb + r * 0.07) < 0.18 for rb in REFRESH):
                gate_open = True
            v.box(d, cx - 21, cy - 13, cx - 8, cy, fill=(90, 98, 136), outline=OUT)
            v.box(d, cx - 18, cy - 11, cx - 11, cy - 9, fill=YEL if gate_open else (50, 56, 84))
            v.line(d, [(cx - 15, cy - 15), (cx - 15, cy - 12)], (70, 80, 120), w1)
            v.line(d, [(cx - 17, cy - 6), (cx - 21, cy - 6)], (70, 80, 120), w1)
            v.line(d, [(cx - 8, cy - 6), (cx - 2, cy - 6)], (110, 120, 160), w1)
            # capacitor bucket
            bx0, bx1, by0, by1 = cx - 2, cx + 14, cy - 14, cy + 6
            v.box(d, bx0, by0, bx1, by1, fill=(24, 26, 40))
            if lv > 0.01:
                fy = by1 - (by1 - by0 - 2) * lv
                cc = (80, 220, 255) if dark < 0.5 else (60, 90, 120)
                v.box(d, bx0 + 1, fy, bx1 - 1, by1 - 1, fill=cc)
                v.box(d, bx0 + 1, fy, bx1 - 1, fy + 1.5, fill=(200, 250, 255))
            v.line(d, [(bx0, by0), (bx0, by1), (bx1, by1), (bx1, by0)], (170, 180, 220), max(1, R(v.z * 0.9)))
            # bit digits
            if b >= 19.75 + r * 0.125 and not (POWER_OFF + 0.6 <= b < POWER_ON):
                if v.z < 2.0:
                    s = "1" if lv > 0.5 else "0"
                    a = v.p(cx + 6, cy + 9)
                    text(img, a[0] - 3, a[1], s, (140, 255, 200) if lv > 0.5 else (110, 116, 150))
    # charge flowing in (Q2) along the bit line
    if 17.0 <= b < 17.75:
        cx, cy = cell_xy(*FOCUS)
        t = seg(b, 17.0, 17.75)
        for j in range(5):
            tt = (t * 3 + j * 0.2) % 1.0
            px, py = lerp(cx - 17, cx + 6, tt), cy - 6 - 30 * (1 - tt) * (1 if tt < 0.5 else 0)
            a = v.p(px, py)
            d.rectangle([R(a[0]) - 2, R(a[1]) - 2, R(a[0]) + 2, R(a[1]) + 2], fill=(180, 250, 255))
    # leaking drips (Q3)
    if 22.25 <= b < 29.0:
        for r in range(NR):
            for c in range(NC):
                if not BITS[r][c]:
                    continue
                cx, cy = cell_xy(r, c)
                ph = (b * 1.3 + r * 0.37 + c * 0.61) % 1.0
                a = v.p(cx + 6, cy + 7 + ph * 10)
                d.rectangle([R(a[0]), R(a[1]), R(a[0]) + 1, R(a[1]) + 2], fill=(80, 200, 240))
    # fetched bit drops to the sense amp
    if fetch and fetch[0] + 0.4 <= b < fetch[0] + 0.9:
        fb, r, c = fetch
        cx, cy = cell_xy(r, c)
        t = seg(b, fb + 0.4, fb + 0.9)
        a = v.p(cx - 17, lerp(cy, sy, ease_in(t)))
        d.rectangle([R(a[0]) - 3, R(a[1]) - 3, R(a[0]) + 3, R(a[1]) + 3], fill=(255, 140, 200), outline=OUT)
    if dark > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 10, int(150 * dark))))
    return img, v


# ======================= OVERLAYS =======================
def lcd_text(b):
    last = None
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        if n in ('xfer', 'fetch', 'fill', 'zero', 'refresh', 'power_off', 'power_on'):
            last = (eb, n, k)
    if b < 1.0:
        return "EMPTY", False
    if last is None:
        return "", False
    eb, n, k = last
    fresh = b - eb < 0.12
    if n == 'fill':
        return "1", fresh
    if n == 'zero':
        return "0", fresh
    if n == 'refresh':
        return "REFRESH", fresh
    if n == 'power_off':
        return "--------", False
    if n == 'power_on':
        return "ON", fresh
    if n == 'fetch':
        return f"R{k['r']} C{k['c']}", fresh
    rr = random.Random(int(eb * 100))
    return "".join(rr.choice("01") for _ in range(8)), fresh


def clock_panel(img, b):
    if not (38.25 <= b < 46.0):
        return
    yo = slide_in(b, 38.25, 46.0)
    x0, y0, x1, y1 = 20, 440 + yo, 340, 520 + yo
    d = inset_frame(img, x0, y0, x1, y1, "CLOCK")
    gx0, gx1 = x0 + 10, x1 - 10
    hi_, lo_ = y0 + 22, y0 + 46
    px_per_beat = 64
    nowx = gx0 + 70
    pts = []
    for xx in range(gx0, gx1):
        bb = b + (xx - nowx) / px_per_beat
        level_ = 1 if (bb % 1.0) < 0.5 else 0
        pts.append((xx, hi_ if level_ else lo_))
    for i in range(1, len(pts)):
        d.line([pts[i - 1], (pts[i][0], pts[i - 1][1]), pts[i]], fill=TEAL)
    d.line([(nowx, y0 + 16), (nowx, y0 + 52)], fill=(255, 255, 255))
    # send markers
    for sb in Q5_SENDS:
        xx = nowx + (sb - b) * px_per_beat
        if gx0 <= xx < gx1:
            col = YEL if sb < 42 else (255, 120, 200)
            d.polygon([(R(xx), lo_ + 6), (R(xx) - 4, lo_ + 13), (R(xx) + 4, lo_ + 13)], fill=col, outline=OUT)
    s = "1 SEND PER TICK" if b < 42 else "2 SENDS PER TICK!"
    pixfont.draw_text(img, (x0 + x1) // 2 - tw(s) // 2, y1 - 12, s, YEL if b < 42 else (255, 140, 200), bold=True)


def address_panel(img, b):
    if not (30.5 <= b < 38.0):
        return
    yo = slide_in(b, 30.5, 38.0)
    x0, y0, x1, y1 = 70, 520 + yo, 290, 560 + yo
    inset_frame(img, x0, y0, x1, y1, "ADDRESS")
    fetch = None
    for (fb, r, c) in FETCH:
        if fb <= b:
            fetch = (fb, r, c)
    if fetch:
        fb, r, c = fetch
        s1 = f"ROW {r}"
        s2 = f"COL {c}"
        text(img, x0 + 20, y0 + 20, s1, YEL)
        if b >= fb + 0.3:
            text(img, x0 + 110, y0 + 20, s2, (255, 140, 200))


def timer_panel(img, b):
    if not (23.75 <= b < 28.5):
        return
    yo = slide_in(b, 23.75, 28.5)
    x0, y0, x1, y1 = 110, 524 + yo, 250, 560 + yo
    d = inset_frame(img, x0, y0, x1, y1, "REFRESH IN")
    last = 22.25
    for rb in REFRESH:
        if b >= rb:
            last = rb
    nxt = next((rb for rb in REFRESH if rb > b), 28.0)
    frac = seg(b, last, nxt)
    ms = int(64 * (1 - frac))
    rect(d, x0 + 8, y0 + 18, x0 + 8 + 70 * (1 - frac), y0 + 28, fill=TEAL)
    text(img, x0 + 86, y0 + 19, f"{ms} MS", CREAM)


def speed_tags(img, v, b):
    if not (8.25 <= b < 14.0):
        return
    for (bb, x, s, col) in ((8.25, (SSD_X + SLOT_R) / 2, "7 GB/S", (255, 160, 90)),
                            (10.5, (CPU_X + SLOT_L) / 2, "28.8 GB/S", GREEN)):
        if b >= bb:
            p = v.p(x, 40)
            t = ease_back((b - bb) / 0.3)
            w = tw(s)
            d = ImageDraw.Draw(img)
            yy = p[1] + 10 * (1 - t)
            rect(d, p[0] - w / 2 - 4, yy, p[0] + w / 2 + 4, yy + 12, fill=(28, 24, 44), outline=OUT)
            text(img, p[0] - w / 2, yy + 3, s, col)


LABELS_A = [
    (6.75, 14.0, "CPU: THE WORKER", lambda b: (CPU_X - 48, -28), (-10, -70)),
    (7.25, 14.0, "RAM: THE DESK", lambda b: (0, -84), (10, -60)),
    (7.75, 14.0, "SSD: THE SHELF", lambda b: (SSD_X + 70, -10), (-10, 60)),
    (15.25, 16.0, "MEMORY CHIPS", lambda b: (-50, -44), (20, 50)),
]
LABELS_B = [
    (16.75, 19.5, "TRANSISTOR = GATE", lambda b: (cell_xy(*FOCUS)[0] - 15, cell_xy(*FOCUS)[1] - 7), (-30, -70)),
    (17.25, 19.5, "CAPACITOR = BUCKET", lambda b: (cell_xy(*FOCUS)[0] + 12, cell_xy(*FOCUS)[1] + 2), (10, 60)),
    (30.75, 38.0, "ROW", lambda b: (cell_xy(0, NC - 1)[0] + 20, cell_xy(0, 0)[1] - 15), (8, -40)),
    (31.25, 38.0, "COLUMN", lambda b: (cell_xy(NR - 1, 0)[0] - 17, cell_xy(NR - 1, 0)[1] + 30), (-20, 40)),
]


def render_frame(b):
    mixv = scene_b_mix(b)
    va = vb = None
    a_img = b_img = None
    if mixv < 1.0:
        a_img, va, top, ctop = render_board(b)
    if mixv > 0.0:
        b_img, vb = render_chip(b)
    img = dissolve(a_img, b_img, mixv) if a_img is not None and b_img is not None else (a_img or b_img)
    img = img.convert('RGBA')
    v = va if mixv < 0.5 else vb
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # X-ray scan line
    if 14.75 <= b < 15.3 and va:
        t = seg(b, 14.75, 15.25)
        a = va.p(-130 + 260 * t, 0)
        ImageDraw.Draw(fx).rectangle([R(a[0]) - 2, 0, R(a[0]) + 2, H], fill=(140, 255, 220, 160))
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        t = b - eb
        if n == 'latch' and t < 0.6 and va:
            for sgn in (-1, 1):
                p = va.p(sgn * 138, -28)
                ring_burst(fx, R(p[0]), R(p[1]), t / 0.6, (255, 240, 180), 4, 40)
                sparks(fx, p[0], p[1], t / 0.6, (255, 230, 160), n=10, seed=int(eb * 10) + sgn, spread=30)
        if n == 'rgb' and t < 0.8 and va:
            p = va.p(0, -4 - lift(b) - 74)
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.8, (255, 255, 255), 10, 160)
        if n == 'fill' and t < 0.6 and vb:
            p = vb.p(cell_xy(*FOCUS)[0] + 6, cell_xy(*FOCUS)[1] - 4)
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.6, (140, 240, 255), 6, 70)
            sparks(fx, p[0], p[1], t / 0.6, (180, 250, 255), n=12, seed=17, spread=50)
        if n == 'fetch' and 0.3 <= t < 0.9 and vb:
            cx, cy = cell_xy(k['r'], k['c'])
            p = vb.p(cx + 6, cy - 4)
            ring_burst(fx, R(p[0]), R(p[1]), (t - 0.3) / 0.6, (255, 160, 210), 4, 40)
        if n == 'power_on' and t < 0.7 and vb:
            ring_burst(fx, SCX, 330, t / 0.7, (140, 240, 255), 20, 220)
    img.alpha_composite(fx)
    speedup_rings(img, b)

    # labels
    if va and mixv < 0.5:
        for (lb0, lb1, s, anc, off) in LABELS_A:
            if lb0 <= b < lb1:
                draw_label(img, va, b, lb0, s, anc(b), off)
    if vb and mixv >= 0.5:
        for (lb0, lb1, s, anc, off) in LABELS_B:
            if lb0 <= b < lb1:
                draw_label(img, vb, b, lb0, s, anc(b), off)
    if va and mixv < 0.5:
        speed_tags(img, va, b)
    clock_panel(img, b)
    address_panel(img, b)
    timer_panel(img, b)

    # pop words
    if va:
        p = va.p(0, -100)
        if 0.95 <= b < 1.9:
            pop_word(img, p[0], p[1] - 20, "CLICK!", b - 0.95, CREAM, life=0.9)
        if 5.75 <= b < 7.0:
            pop_word(img, p[0], p[1] - 10, "CLICK!", b - 5.75, CREAM, scale=3, life=1.2)
        if 10.25 <= b < 11.3:
            q = va.p(SLOT_R + 40, -60)
            pop_word(img, q[0], q[1], "GAME LOADED", b - 10.25, GREEN, scale=1, life=1.0)
    if vb:
        cx, cy = cell_xy(*FOCUS)
        p = vb.p(cx + 6, cy - 20)
        if 17.75 <= b < 18.75:
            pop_word(img, p[0] + 20, p[1] - 10, "1!", b - 17.75, (140, 255, 220), scale=3, life=1.0)
        if 18.75 <= b < 19.6:
            q = vb.p(cell_xy(2, 3)[0] + 6, cell_xy(2, 3)[1] - 20)
            pop_word(img, q[0], q[1] - 10, "0", b - 18.75, (170, 176, 210), scale=3, life=0.85)
        if 24.0 <= b < 25.0:
            pop_word(img, SCX, 160, "REFRESH!", b - 24.0, (140, 255, 220), life=1.0)
        if POWER_OFF <= b < POWER_OFF + 1.2:
            pop_word(img, SCX, 300, "POWER OFF", b - POWER_OFF, (255, 120, 90), scale=3, life=1.2)
        if 22.5 <= b < 23.6:
            pop_word(img, SCX, 170, "LEAKING...", b - 22.5, (120, 200, 255), life=1.1)

    draw_cards(img, b, CARDS, "WHAT DOES RAM\nACTUALLY DO?", "IT FORGETS EVERYTHING IN 64 MS", hook_kw="RAM",
               strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: HOW MUCH RAM DO YOU HAVE?")
    confetti(img, b)
    s, fresh = lcd_text(b)
    draw_hud(img, b, "DATA", s, fresh=fresh)
    return finish(img, b, EVENTS, extra_flash={'latch': 0.12, 'power_on': 0.2, 'rgb': 0.12})


# ======================= AUDIO =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, blip, thump, whoosh, noise, env, hp1, lp1, sine, pulse, tri, hz, SR, mix, delay
    # music: A minor; the data ticks are the hi-hats, so the music's own hats stay low
    S.std_music(tr=0, plan={'hat': [0.25, 0.3, 0.35, 0.35, 0.0], 'kick': [0, 0.6, 0.75, 0.8, 0.85]})
    S.apply_music_fx()

    def plastic_click(vol, b, slow=False):
        # DIMM latch: a sharp plastic snap (two quick transients) + a low knock
        r = np.random.default_rng(int(b * 100))
        for j, dt in enumerate((0.0, 0.035 if not slow else 0.06)):
            n = int(0.03 * SR)
            x = r.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR / 0.0025)
            x = hp1(x, 1800) + sine(2900 + 500 * j, 0.03) * np.exp(-np.arange(n) / SR / 0.004) * 0.5
            put(sig, b + dt / 0.5, x, vol * (1.0 if j == 0 else 0.8), pan=-0.4 if j == 0 else 0.4)
        put(sig, b, thump(180, 70, 0.12), vol * 0.5)

    def tick(b, vol, pan, m=96):
        # a data transfer = a tiny bright tick (the hi-hat of this song)
        n = int(0.045 * SR)
        x = hp1(noise(0.045), 5000) * env(n, a=0.0005, d=0.014)
        x = x + pulse(hz(m), 0.045, 0.125) * env(n, a=0.0005, d=0.01) * 0.45
        put(sig, b, x, vol, pan=pan)

    def crystal(b, m, vol, pan=0.0):
        f = hz(m)
        d_ = 0.6
        x = (sine(f, d_) + 0.5 * sine(f * 2.01, d_) + 0.25 * sine(f * 3.98, d_)) * env(int(d_ * SR), a=0.001, d=0.18)
        put(sig, b, x, vol, pan=pan)

    def extra(b, name, k):
        if name == 'latch':
            plastic_click(0.55 if not k.get('slow') else 0.7, b, k.get('slow'))
            return True
        if name == 'unlatch':
            plastic_click(0.3, b)
            return True
        if name == 'rgb':
            for j, m in enumerate((81, 85, 88, 93)):
                crystal(b + j * 0.0833, m, 0.08, pan=-0.3 + 0.2 * j)
            return True
        if name == 'xfer':
            kind = k['kind']
            pan = [-0.3, 0.0, 0.3][k['lane']]
            if kind == 'big':
                put(sig, b, blip(69 + 7 * k['lane'], 0.12, 0.5, slide=0.3), 0.06, pan)
            elif kind == 'q5':
                tick(b, 0.42, pan, m=100)
            elif kind == 'fast':
                tick(b, 0.22, pan, m=96 + 3 * k['lane'])
            else:
                tick(b, 0.3, pan, m=93 + 3 * k['lane'])
            return True
        if name == 'xray':
            x = sine(800, 0.25, f_end=2400) * env(int(0.25 * SR), a=0.01, d=0.1)
            put(sfx, b, x, 0.08)
            put(sfx, b, whoosh(0.3, 2000, 6000), 0.12)
            return True
        if name in ('dive', 'dive_out'):
            put(sfx, b, whoosh(0.5, 3000 if name == 'dive' else 300, 250 if name == 'dive' else 3000), 0.28)
            return True
        if name == 'gate':
            put(sig, b, blip(76, 0.06, 0.5), 0.10)
            return True
        if name == 'fill':
            put(sig, b - 0.75, sine(220, 0.75 * 0.5, f_end=880) * np.linspace(0.2, 1, int(0.375 * SR)), 0.10)
            crystal(b, 88, 0.12)
            return True
        if name == 'zero':
            put(sig, b, blip(64, 0.1, 0.5), 0.09)
            return True
        if name == 'digits':
            put(sig, b, blip(84 + 2 * k['r'], 0.04, 0.25), 0.07, pan=-0.3 + 0.12 * k['r'])
            return True
        if name == 'drip':
            put(sig, b, sine(1800 - 200 * k['j'], 0.08, f_end=600) * env(int(0.08 * SR), a=0.001, d=0.03), 0.07)
            return True
        if name == 'refresh':
            for r in range(NR):
                crystal(b + r * 0.07, [76, 79, 81, 84, 88, 91][r], 0.05, pan=-0.4 + 0.16 * r)
            return True
        if name == 'power_off':
            put(sig, b, sine(440, 1.2, f_end=40) * env(int(1.2 * SR), a=0.005, d=0.4), 0.2)
            put(sig, b, thump(80, 30, 0.4), 0.4)
            return True
        if name == 'power_on':
            put(sig, b, sine(60, 0.5, f_end=600) * env(int(0.5 * SR), a=0.01, d=0.2), 0.14)
            for j, m in enumerate((69, 76, 81)):
                crystal(b + 0.1 + j * 0.08, m + 12, 0.06)
            return True
        if name == 'fetch':
            put(sig, b, blip(72, 0.07, 0.5), 0.09, pan=-0.2)
            put(sig, b + 0.3, blip(79, 0.07, 0.25), 0.09, pan=0.2)
            put(sig, b + 0.6, blip(84, 0.05, 0.125), 0.08)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    # the drop: the crystal sparkles on every beat
    for j in range(8):
        crystal(52 + j * 0.5, [88, 93, 91, 96, 88, 93, 95, 100][j], 0.05, pan=-0.3 if j % 2 else 0.3)
    S.master(out, sig_gain=1.25)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
