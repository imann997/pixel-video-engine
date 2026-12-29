"""HOW DOES A CPU WORK?  (PC parts #3)  -- the chip is an AMD Ryzen 7 9800X3D.
  python cpu.py --sheet 0,9,17 sheet.png      python cpu.py --audio cpu_audio.wav
  python cpu.py --video cpu.mp4 --audio cpu_audio.wav

Storyboard (beats, 120 BPM):
  0-2.5   HOOK  the 9800X3D drops into AM5, lever down, POST BEEP. "WHAT DOES A CPU ACTUALLY DO?"
  2.5-6   TOO FAST TO SEE: rewind, slow-mo drop, the lever clicks at 5.75
  6-14    1 WHAT DOES A CPU DO?   X-ray -> into one core: FETCH -> DECODE -> EXECUTE, one step per tick
  14-22   2 WHAT IS 5.2 GHZ?       the ticks speed up: 5.2 billion a second
  22-30   3 WHY 8 CORES?           the cores switch on one by one (each adds a note), 16 threads
  30-38   4 WHAT IS CACHE?         a trip to RAM (~400 ticks of waiting) vs L3 cache (~50)
  38-46   5 WHY STACK THE CACHE?   cross-section: a 64 MB cache chip slides in UNDER the cores -> 96 MB
  46-52   ALL TOGETHER (build)     all 8 cores pumping, cache hits flashing | 51.75 short breath
  52-56   REAL SPEED (drop)        all 8 cores running
  56-58   FINAL HIT + FOLLOW       "COMMENT: AMD OR INTEL?"
The HUD's CLOCK readout is the progress bar: 81 MHZ at 64x slower ... 5.2 GHZ at real speed.
The famous model is only the LOOK (an easter egg). It is never named in cards, labels or prompts.
"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT DOES A CPU DO?", "FOLLOWS TINY INSTRUCTIONS", 9.0),
    (14.0, 22.0, 2, "WHAT IS 5.2 GHZ?", "5.2 BILLION TICKS A SECOND", 18.0),
    (22.0, 30.0, 3, "WHY 8 CORES?", "8 WORKERS AT THE SAME TIME", 26.0),
    (30.0, 38.0, 4, "WHAT IS CACHE?", "MEMORY RIGHT ON THE CHIP", 35.0),
    (38.0, 46.0, 5, "WHY STACK THE CACHE?", "MORE CACHE, RIGHT UNDER THE CORES", 42.0),
    (46.0, 52.0, None, "ALL TOGETHER", "8 CORES, 96 MB, NONSTOP", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "5.2 BILLION TICKS x 8 CORES", 52.0),
]
STRIP2 = [(11.0, 14.0, "FETCH -> DECODE -> EXECUTE"),
          (19.5, 22.0, "EVERY TICK = ONE STEP"),
          (28.0, 30.0, "16 THREADS: 2 JOBS PER CORE"),
          (36.25, 38.0, "RAM IS 8x FURTHER AWAY"),
          (43.5, 46.0, "GAMES WAIT LESS = MORE FPS")]
CLK = {"REAL SPEED": "5.2 GHZ", "REWIND": "5.2 GHZ", "4x SLOWER": "1.3 GHZ", "16x SLOWER": "325 MHZ",
       "64x SLOWER": "81 MHZ", "32x SLOWER": "162 MHZ", "8x SLOWER": "650 MHZ", "2x SLOWER": "2.6 GHZ"}


def clock_text(b):
    st, txt, lvl = speed_at(b)
    if txt in CLK:
        return CLK[txt]
    nxt = [s for s in SPEED if s[0] > b]
    return CLK.get(nxt[0][1], "5.2 GHZ") if nxt else "5.2 GHZ"


# ---------------- the drop-in ----------------
def lift(b):
    """0 = seated; 1 = held above the socket."""
    if b < 0.4:
        return 1.0
    if b < 0.8:
        return 1 - ease_in(seg(b, 0.4, 0.8))
    if b < 2.6:
        return 0.0
    if b < 3.3:
        return ease(seg(b, 2.6, 3.3))
    if b < 5.75:
        return 1 - ease(seg(b, 3.6, 5.5))
    if b < 58.8:
        return 0.0
    return ease(seg(b, 58.8, 59.8))


def lever(b):
    """0 = open (up), 1 = closed."""
    if b < 0.8:
        return 0.0
    if b < 2.6:
        return ease_out(seg(b, 1.0, 1.35))
    if b < 5.5:
        return 1 - seg(b, 2.6, 2.9)
    if b < 58.5:
        return ease_out(seg(b, 5.5, 5.75))
    return 1 - seg(b, 58.5, 58.8)


# ---------------- ticks (the clock) ----------------
TICKS = [8.0 + j for j in range(6)]
TICKS += [15.0 + j * 0.5 for j in range(6)] + [18.0 + j * 0.25 for j in range(8)] + [20.0 + j * 0.125 for j in range(16)]
INSTR = ["LOAD", "ADD", "CMP", "JUMP", "MUL", "STORE", "LOAD", "SUB", "AND", "ADD", "SHIFT", "STORE", "LOAD", "XOR",
         "ADD", "CMP", "JUMP", "MUL", "LOAD", "ADD", "OR", "STORE", "SUB", "LOAD", "ADD", "CMP", "MOV", "STORE",
         "LOAD", "ADD", "JUMP", "MUL", "LOAD", "ADD", "SUB", "STORE", "CMP", "MOV", "LOAD", "ADD"]
CORE_ON = [22.5 + i * 0.5 for i in range(8)]
MISS = (31.0, 32.5, 33.0, 34.5)            # to RAM, lookup, back
HITS = [35.0 + j * 0.25 for j in range(12)]
POST = 1.75


def tick_index(b):
    n = 0
    for t in TICKS:
        if t <= b:
            n += 1
    return n


# ---------------- events ----------------
def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    add(0.8, 'seat')
    add(1.25, 'lever')
    add(POST, 'post')
    add(5.5, 'seat', slow=True)
    add(5.75, 'lever', slow=True)
    add(6.25, 'xray')
    add(6.75, 'dive')
    for j, bb in enumerate((7.4, 7.7, 8.0)):
        add(bb, 'label', i=j)
    for t in TICKS:
        add(t, 'tick', fast=t >= 15.0)
    add(9.0, 'sub_pop')
    add(11.0, 'sub_pop')
    add(18.0, 'sub_pop')
    add(19.5, 'sub_pop')
    add(22.0, 'zoom_whoosh')
    for i, cb in enumerate(CORE_ON):
        add(cb, 'core_on', i=i)
    add(26.0, 'sub_pop')
    add(28.0, 'sub_pop')
    add(30.0, 'zoom_whoosh')
    add(MISS[0], 'req', to='ram')
    add(MISS[1], 'ram_lookup')
    add(MISS[3], 'arrive', slow=True)
    for hb in HITS:
        add(hb, 'hit')
    add(30.5, 'label', i=3)
    add(30.9, 'label', i=4)
    add(35.0, 'sub_pop')
    add(36.25, 'sub_pop')
    add(38.0, 'pan_whoosh')
    add(39.5, 'lid_off')
    add(40.5, 'slide_in')
    add(41.5, 'stack')
    add(42.0, 'sub_pop')
    add(42.5, 'lid_on')
    add(43.5, 'sub_pop')
    add(46.0, 'zoom_whoosh')
    add(47.0, 'sub_pop')
    bb = 46.0
    while bb < 51.75 - 1e-9:
        add(bb, 'pump', j=int((bb - 46) * 8))
        bb += 1.0 if bb < 48 else 0.5 if bb < 50 else 0.25
    for j in range(16):
        add(52.0 + j * 0.25, 'pump', j=j)
    add(58.5, 'lever_up')
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()

# ======================= SCENES =======================
def scene_of(b):
    if b < 7.0 or b >= 52.0:
        return 'socket'
    if 38.0 <= b < 46.0:
        return 'stack'
    return 'die'


SHK = lambda b: [(eb, {'seat': 2.0, 'lever': 1.5, 'post': 1.0, 'speedup': 1.5, 'finale': 3.0, 'stack': 2.5,
                       'arrive': 1.5}.get(n, 0)) for (eb, n, k) in EVENTS if eb <= b and b - eb < 0.75]
HOOKV = (0, 6, 1.2)
CAM_S = Cam([
    (0.0, HOOKV), (2.5, HOOKV), (3.3, (0, 6, 1.1)), (4.3, (10, 10, 1.5)), (5.9, (10, 10, 1.6)),
    (6.25, (0, 4, 1.4)), (6.75, (-30, -28, 2.0)), (7.25, (-30, -28, 7.0)),
    (52.0, (0, 6, 1.25)), (56.0, (0, 6, 1.32)), (57.0, HOOKV), (60.1, HOOKV),
], cuts=(52.0,), shake=SHK)
CORE_XY = [(-120 + i * 80, -78) for i in range(4)] + [(-120 + i * 80, 78) for i in range(4)]
DIEV = (0, 0, 0.98)
CAM_D = Cam([
    (0.0, (CORE_XY[0][0], CORE_XY[0][1], 3.6)), (7.0, (CORE_XY[0][0], CORE_XY[0][1] - 10, 3.6)),
    (14.0, (CORE_XY[0][0], CORE_XY[0][1] - 10, 3.6)), (22.0, (CORE_XY[0][0], CORE_XY[0][1] - 10, 3.6)),
    (22.6, DIEV), (30.0, DIEV), (30.6, (50, 0, 0.8)), (37.9, (50, 0, 0.82)),
    (46.0, (0, 0, 0.92)), (51.75, (0, 0, 1.05)),
], shake=SHK)
CAM_X = Cam([(0.0, (0, 0, 1.15)), (38.0, (0, 0, 1.15)), (46.0, (0, 0, 1.2))], shake=SHK)


# ======================= SOCKET SCENE (top view) =======================
SUB = [(22, 92, 58), (34, 120, 74), (52, 150, 92)]
IHS = [(150, 154, 166), (186, 190, 202), (214, 218, 228), (238, 240, 246)]
_f = {}


def ttf(kind, sz):
    k = (kind, sz)
    if k not in _f:
        _f[k] = load_font(kind, sz)
    return _f[k]


def ihs_shape(s=1.0):
    """AM5 'octopus' heat spreader: a square with two notches cut into each side."""
    h = 66
    pts = []
    notch = [(-40, -24), (24, 40)]
    for side in range(4):
        seq = [(-h, -h)]
        for (a, c) in notch:
            seq += [(a, -h), (a, -h + 12), (c, -h + 12), (c, -h)]
        rot = []
        for (x, y) in seq:
            for _ in range(side):
                x, y = -y, x
            rot.append((x * s, y * s))
        pts += rot
    return pts


def draw_socket_scene(b):
    v = CAM_S(b)
    img = background(b, beat_pulse(b), warmc=((50, 26, 30), (76, 34, 36), (104, 44, 40)))
    grid(img, v)
    d = ImageDraw.Draw(img)
    # board + socket
    v.box(d, -150, -150, 150, 160, fill=(26, 30, 42))
    for k in range(-140, 150, 14):
        v.line(d, [(k, 120), (k + 10, 150)], (34, 40, 56), 1)
    v.box(d, -104, -104, 104, 104, fill=(60, 62, 72), outline=OUT)
    v.box(d, -86, -86, 86, 86, fill=(30, 30, 36))
    # LGA pins (dots)
    if v.z > 0.9:
        for yy in range(-80, 82, 6):
            for xx in range(-80, 82, 6):
                p = v.p(xx, yy)
                d.point((R(p[0]), R(p[1])), fill=(190, 160, 80))
    # the chip (scaled up a little while it is above the socket)
    lf = lift(b)
    s = 1.0 + 0.22 * lf
    oy = -60 * lf
    # shadow
    if lf > 0:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        a, c = v.p(-80 + 12 * lf, -80 + 18 * lf), v.p(80 + 12 * lf, 80 + 18 * lf)
        ImageDraw.Draw(sh).rectangle([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(0, 0, 0, int(110 * lf)))
        img.alpha_composite(sh)
        d = ImageDraw.Draw(img)

    def C(x, y):
        return (x * s, y * s + oy)
    v.poly(d, [C(-80, -80), C(80, -80), C(80, 80), C(-80, 80)], SUB[1], OUT)
    v.poly(d, [C(-80, 80), C(-80, 62), C(-62, 80)], (232, 190, 70))                   # gold triangle
    # capacitors visible in the IHS notches
    for side in range(4):
        for (a_, c_) in ((-40, -24), (24, 40)):
            for k in range(3):
                x0 = a_ + 2 + k * 5
                pts = [(x0, -64), (x0 + 3, -64), (x0 + 3, -58), (x0, -58)]
                for _ in range(side):
                    pts = [(-y, x) for (x, y) in pts]
                v.poly(d, [C(x, y) for x, y in pts], (176, 140, 90))
    xr = xray_s(b)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    if xr > 0:
        # dies under the lid: one CCD (cores) + the IO die
        v.poly(d, [C(-52, -50), C(-6, -50), C(-6, -16), C(-52, -16)], (60, 64, 90), OUT)
        v.poly(d, [C(-50, -48), C(-8, -48), C(-8, -44), C(-50, -44)], (100, 106, 140))
        v.poly(d, [C(-36, 12), C(40, 12), C(40, 50), C(-36, 50)], (70, 74, 90), OUT)
        if v.z > 1.5:
            a = v.p(*C(-48, -36))
            text(img, a[0], a[1], "CCD", (180, 190, 230), bold=False)
            a = v.p(*C(-6, 26))
            text(img, a[0], a[1], "IO DIE", (170, 176, 200), bold=False)
    pts = [C(x, y) for x, y in ihs_shape()]
    v.poly(ld, pts, IHS[1] + (255,), OUT + (255,))
    # brushed bands
    for k, yy in enumerate(range(-62, 64, 10)):
        v.line(ld, [C(-60, yy), C(60, yy)], (IHS[2] if k % 2 else IHS[0]) + (110,), 1)
    v.poly(ld, [C(-66, -66), C(-30, -66), C(-66, -30)], IHS[3] + (180,))
    # etching
    if v.z * s > 0.7:
        f1 = ttf('sans_bold', max(6, R(13 * v.z * s)))
        f2 = ttf('sans_bold', max(5, R(8 * v.z * s)))
        f3 = ttf('sans', max(4, R(6 * v.z * s)))
        ld.fontmode = "1"
        ink = (70, 72, 84, 255)
        for s_, f_, (x_, y_) in (("AMD", f1, (-48, -44)), ("RYZEN 7", f2, (-48, -14)), ("9800X3D", f2, (-48, 0)),
                                 ("100-000001084", f3, (-48, 22)), ("DIFFUSED IN TAIWAN", f3, (-48, 32))):
            p = v.p(*C(x_, y_))
            ld.text((R(p[0]), R(p[1])), s_, font=f_, fill=ink)
    if xr > 0:
        lay.putalpha(lay.split()[3].point(lambda q: int(q * (1 - 0.9 * xr))))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    # retention frame + lever
    v.box(d, -104, -104, 104, -94, fill=(170, 174, 188), outline=OUT)
    v.box(d, -104, 94, 104, 104, fill=(170, 174, 188), outline=OUT)
    lv = lever(b)
    ang = (1 - lv) * 1.1
    L = 200
    hx, hy = 112, 100
    tipx, tipy = hx + 0 * math.cos(ang), hy - L * math.cos(ang)
    v.line(d, [(hx, hy), (hx + 10 * math.sin(ang), tipy)], OUT, max(4, R(v.z * 7)))
    v.line(d, [(hx, hy), (hx + 10 * math.sin(ang), tipy)], (190, 194, 206), max(2, R(v.z * 4)))
    v.box(d, hx - 6, tipy - 6, hx + 6 + 10 * math.sin(ang), tipy + 2, fill=(200, 204, 216), outline=OUT)
    # CPU status LED on the board
    led = (230, 60, 50) if b < POST else (90, 255, 110)
    if (POST <= b < 2.6) or (5.9 <= b < 58.5):
        led = (90, 255, 110)
    v.box(d, 120, 130, 130, 136, fill=led, outline=OUT)
    if v.z > 0.9:
        a = v.p(134, 129)
        text(img, a[0], a[1], "CPU", (150, 154, 180), bold=False)
    # drop: all 8 cores running
    return img, v


def xray_s(b):
    return ease(seg(b, 6.25, 6.7)) if b < 52.0 else 0.0


# ======================= DIE SCENE (inside the CCD) =======================
def core_active(i, b):
    if b < 22.0:
        return i == 0
    if b < 30.0:
        return b >= CORE_ON[i]
    return True


def draw_die(b):
    v = CAM_D(b)
    img = background(b, beat_pulse(b), warmc=((24, 40, 60), (30, 56, 76), (40, 70, 90)))
    d = ImageDraw.Draw(img)
    v.box(d, -170, -130, 170, 130, fill=(44, 48, 70), outline=OUT)
    # L3 cache band in the middle
    v.box(d, -160, -32, 160, 32, fill=(40, 58, 90))
    for x in range(-156, 160, 8):
        for y in range(-28, 30, 8):
            v.box(d, x, y, x + 6, y + 6, fill=(56, 80, 122) if (x // 8 + y // 8) % 2 else (50, 72, 112))
    hitflash = any(0 <= b - hb < 0.15 for hb in HITS) or (46 <= b < 56 and (b * 4) % 1.0 < 0.2)
    if hitflash:
        v.box(d, -160, -32, 160, 32, outline=(140, 220, 255))
    if v.z > 0.7:
        a = v.p(-26, -4)
        text(img, a[0], a[1], "L3 CACHE", (170, 210, 255))
    # cores
    for i, (cx, cy) in enumerate(CORE_XY):
        on = core_active(i, b)
        pulse = 0.0
        if on and b < 22.0:
            lt = max([t for t in TICKS if t <= b], default=-9)
            pulse = math.exp(-8 * (b - lt)) * 0.8
        if on and b >= 22.0:
            rate = 2.0 if b < 46 else 4.0
            pulse = math.exp(-6 * ((b * rate + i * 0.13) % 1.0))
        base = (70, 76, 108) if not on else (90, 60, 50)
        col = tuple(int(lerp(c0, c1, pulse)) for c0, c1 in zip(base, (255, 140, 70))) if on else base
        v.box(d, cx - 34, cy - 44, cx + 34, cy + 44, fill=col, outline=OUT)
        # execution units / L1 / L2
        v.box(d, cx - 30, cy - 40, cx + 30, cy - 4, fill=darken(col, 0.8))
        for k in range(4):
            v.box(d, cx - 28 + k * 15, cy - 38, cx - 16 + k * 15, cy - 20, fill=lighten(col, 0.15) if on else darken(col, 0.9))
        y2 = (cy + 4, cy + 40) if cy < 0 else (cy + 4, cy + 40)
        v.box(d, cx - 30, y2[0], cx + 30, y2[1], fill=(56, 70, 104))
        if v.z > 0.7:
            a = v.p(cx - 24, cy - 2)
            text(img, a[0], a[1], f"CORE {i + 1}", CREAM if on else (130, 136, 170), bold=True)
        if on and 26.5 <= b < 46.0 and v.z > 0.7:
            for th in range(2):
                ph = (b * 2 + th * 0.5 + i * 0.2) % 1.0
                a, c = v.p(cx - 26, cy + 10 + th * 12), v.p(cx - 26 + 52 * ph, cy + 16 + th * 12)
                d.rectangle([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(255, 214, 64) if th == 0 else (108, 236, 206))
    # RAM, far away (Q4)
    if 30.0 <= b < 38.2:
        v.box(d, 220, -70, 250, 70, fill=(196, 200, 214), outline=OUT)
        v.box(d, 220, -78, 250, -70, fill=hsv(b * 0.2, 0.6, 1.0))
        a = v.p(222, 80)
        text(img, a[0], a[1], "RAM", CREAM)
        v.line(d, [(170, -78), (220, -40)], (70, 80, 120), max(1, R(v.z * 2)))
        # packets
        c0 = CORE_XY[3]
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fx)
        if MISS[0] <= b < MISS[1]:
            t = seg(b, MISS[0], MISS[1])
            p = v.p(lerp(c0[0] + 34, 220, t), lerp(c0[1], -40, t))
            fd.rectangle([R(p[0]) - 4, R(p[1]) - 4, R(p[0]) + 4, R(p[1]) + 4], fill=(255, 214, 64, 255), outline=OUT + (255,))
        if MISS[2] <= b < MISS[3]:
            t = seg(b, MISS[2], MISS[3])
            p = v.p(lerp(220, c0[0] + 34, t), lerp(-40, c0[1], t))
            fd.rectangle([R(p[0]) - 4, R(p[1]) - 4, R(p[0]) + 4, R(p[1]) + 4], fill=(108, 236, 206, 255), outline=OUT + (255,))
        for hb in HITS:
            t = (b - hb) / 0.25
            if 0 <= t < 1:
                cc = CORE_XY[(int(hb * 4)) % 8]
                yy = lerp(cc[1], 0, 1 - abs(1 - 2 * t))
                p = v.p(cc[0], yy)
                fd.rectangle([R(p[0]) - 3, R(p[1]) - 3, R(p[0]) + 3, R(p[1]) + 3], fill=(140, 220, 255, 255), outline=OUT + (255,))
        img.alpha_composite(fx)
        d = ImageDraw.Draw(img)
        if MISS[0] <= b < MISS[3] + 0.2:
            waited = int(400 * seg(b, MISS[0], MISS[3]))
            p = v.p(40, -150)
            s = f"WAITING... {waited} TICKS"
            rect(d, p[0] - tw(s) / 2 - 4, p[1] - 3, p[0] + tw(s) / 2 + 4, p[1] + 10, fill=(28, 24, 44), outline=OUT)
            text(img, p[0], p[1], s, (255, 140, 90), center=True)
    # pumping (together)
    if 46.0 <= b < 52.0:
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for (eb, n, k) in EVENTS:
            if n == 'pump' and 0 <= b - eb < 0.5:
                for i, (cx, cy) in enumerate(CORE_XY):
                    p = v.p(cx, cy)
                    ring_burst(fx, R(p[0]), R(p[1]), (b - eb) / 0.5, (255, 160, 90), 10, 50)
        img.alpha_composite(fx)
    return img, v


# ======================= STACK SCENE (cross-section, X3D) =======================
def draw_stack(b):
    v = CAM_X(b)
    img = background(b, beat_pulse(b), warmc=((40, 30, 66), (56, 36, 84), (76, 44, 100)))
    d = ImageDraw.Draw(img)
    # substrate + pins below
    v.box(d, -150, 60, 150, 76, fill=SUB[1], outline=OUT)
    for x in range(-144, 146, 8):
        v.box(d, x, 76, x + 3, 82, fill=(220, 180, 70))
    # IO die (right)
    v.box(d, 40, 40, 120, 60, fill=(70, 74, 90), outline=OUT)
    if v.z > 0.7:
        a = v.p(54, 46)
        text(img, a[0], a[1], "IO DIE", (170, 176, 200), bold=False)
    # cache die slides in from the left, under the cores
    cache_x = lerp(-320, -110, ease(seg(b, 40.5, 41.4)))
    cache_on = b >= 40.5
    ccd_y = 0.0
    if b >= 39.5:
        ccd_y = -24 * ease(seg(b, 39.9, 40.4))
    if b >= 41.4:
        ccd_y = lerp(-24, -20, ease_in(seg(b, 41.4, 41.5)))
    if cache_on:
        v.box(d, cache_x, 40, cache_x + 120, 60, fill=(40, 120, 200), outline=OUT)
        for k in range(10):
            v.box(d, cache_x + 6 + k * 11, 44, cache_x + 12 + k * 11, 56, fill=(70, 160, 240))
        if v.z > 0.7:
            a = v.p(cache_x + 6, 62)
            text(img, a[0], a[1] - 22, "EXTRA CACHE 64 MB", CREAM, outline=OUT)
    # the CCD (cores)
    base_y = 40 if b < 41.4 else 20
    yy = base_y + (ccd_y if b < 41.4 else 0)
    if b >= 41.4:
        yy = lerp(40 - 24, 20, ease_out(seg(b, 41.4, 41.55)))
    v.box(d, -110, yy, 10, yy + 20, fill=(150, 80, 60), outline=OUT)
    for k in range(8):
        v.box(d, -104 + k * 14, yy + 4, -96 + k * 14, yy + 14, fill=(230, 130, 80))
    if v.z > 0.7:
        a = v.p(-104, yy - 12)
        text(img, a[0], a[1], "8 CORES + 32 MB", CREAM, outline=OUT)
    # lid (IHS)
    lid_y = 0.0
    if 39.5 <= b < 42.5:
        lid_y = -140 * ease(seg(b, 39.5, 39.9))
    if b >= 42.5:
        lid_y = -140 * (1 - ease_out(seg(b, 42.5, 42.9)))
    top = -14 + lid_y
    v.box(d, -140, top, 140, top + 12, fill=IHS[1], outline=OUT)
    v.box(d, -140, top + 12, -128, 60, fill=IHS[0], outline=OUT)
    v.box(d, 128, top + 12, 140, 60, fill=IHS[0], outline=OUT)
    v.box(d, -138, top + 1, 138, top + 3, fill=IHS[3])
    # heat goes up from the cores into the lid (and a cooler above)
    if 44.0 <= b < 46.0:
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fx)
        for k in range(14):
            ph = (b * 0.8 + k / 14) % 1.0
            p = v.p(-100 + (k * 37) % 100, lerp(18, -120, ph))
            fd.rectangle([R(p[0]), R(p[1]), R(p[0]) + 1, R(p[1]) + 4], fill=(255, 140, 70, int(220 * (1 - ph))))
        img.alpha_composite(fx)
    # L3 counter
    mb = 32 if b < 41.5 else 96
    x0, y0, x1, y1 = 100, 470, 260, 520
    dd = inset_frame(img, x0, y0, x1, y1, "L3 CACHE")
    s = f"{mb} MB"
    text(img, (x0 + x1) / 2, y0 + 20, s, YEL if mb == 96 else CREAM, scale=2, center=True)
    return img, v


# ======================= THE PIPELINE PANEL (Q1, Q2) =======================
def pipeline_panel(img, b):
    if not (7.5 <= b < 22.0):
        return
    yo = slide_in(b, 7.5, 22.0, 60)
    x0, y0, x1, y1 = 14, 404 + yo, 346, 520 + yo
    d = inset_frame(img, x0, y0, x1, y1, "INSIDE ONE CORE")
    st = ["FETCH", "DECODE", "EXECUTE"]
    sw = 92
    for i, s in enumerate(st):
        sx = x0 + 16 + i * (sw + 12)
        rect(d, sx, y0 + 50, sx + sw, y0 + 96, fill=(30, 34, 56), outline=(90, 100, 150))
        text(img, sx + sw / 2, y0 + 100, s, (150, 160, 210), center=True)
    n = tick_index(b)
    # card positions: instruction k sits in station (n - 1 - k) after tick n
    prev = 0.0
    for t in TICKS:
        if t <= b:
            prev = t
    nxt = next((t for t in TICKS if t > b), prev + 1)
    frac = ease(seg(b, prev, prev + min(0.3, (nxt - prev) * 0.6))) if n else 0
    for k in range(max(0, n - 4), n + 1):
        stn = (n - 1 - k) - (1 - frac)
        if stn < -0.35 or stn > 2.35:
            continue
        sx = x0 + 16 + stn * (sw + 12) + 6
        name = INSTR[k % len(INSTR)]
        if stn < -0.5:
            continue
        col = YEL if 1.5 < stn < 2.5 else CREAM
        rect(d, sx, y0 + 58, sx + sw - 12, y0 + 86, fill=col, outline=OUT)
        text(img, sx + (sw - 12) / 2, y0 + 68, name, INK, center=True)
    # the clock line
    tickcol = (255, 255, 255) if any(0 <= b - t < 0.08 for t in TICKS) else TEAL
    text(img, x0 + 16, y0 + 20, f"TICK {n}", tickcol)
    for t in TICKS:
        xx = x0 + 120 + (t - b) * 60
        if x0 + 110 < xx < x1 - 8:
            d.line([(R(xx), y0 + 20), (R(xx), y0 + 30)], fill=TEAL)
    d.line([(x0 + 120, y0 + 18), (x0 + 120, y0 + 32)], fill=(255, 255, 255))


LABELS_S = []
LABELS_D = [
    (7.4, 14.0, "1 CORE", lambda b: (CORE_XY[0][0] + 20, CORE_XY[0][1] - 30), (30, -40)),
    (30.5, 38.0, "L3 CACHE: 50 TICKS AWAY", lambda b: (60, 20), (-20, 110)),
    (30.9, 38.0, "RAM: 400 TICKS AWAY", lambda b: (235, 0), (-40, -170)),
]


def render_frame(b):
    sc = scene_of(b)
    if sc == 'socket':
        img, v = draw_socket_scene(b)
    elif sc == 'die':
        img, v = draw_die(b)
    else:
        img, v = draw_stack(b)
    if 6.75 <= b < 7.25:
        img = dissolve(draw_socket_scene(b)[0], draw_die(b)[0], seg(b, 6.75, 7.25)).convert('RGBA')
    if 37.75 <= b < 38.25:
        img = dissolve(draw_die(b)[0], draw_stack(b)[0], seg(b, 37.75, 38.25)).convert('RGBA')
    if 45.75 <= b < 46.25:
        img = dissolve(draw_stack(b)[0], draw_die(b)[0], seg(b, 45.75, 46.25)).convert('RGBA')
    img = img.convert('RGBA')
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        t = b - eb
        if n == 'post' and t < 0.8:
            ring_burst(fx, SCX, 330, t / 0.8, (120, 255, 140), 10, 170)
        if n in ('seat', 'lever') and t < 0.6 and sc == 'socket':
            p = v.p(0, 0) if n == 'seat' else v.p(112, -90)
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.6, (255, 240, 180), 6, 90 if n == 'seat' else 40)
            sparks(fx, p[0], p[1], t / 0.6, (255, 230, 160), n=10, seed=int(eb * 10), spread=40)
        if n == 'core_on' and t < 0.5 and sc == 'die':
            cx, cy = CORE_XY[k['i']]
            p = v.p(cx, cy)
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.5, (255, 180, 100), 8, 60)
        if n == 'stack' and t < 0.7 and sc == 'stack':
            p = v.p(-50, 40)
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.7, (140, 210, 255), 10, 140)
            sparks(fx, p[0], p[1], t / 0.7, (180, 230, 255), n=16, seed=41, spread=80)
        if n == 'arrive' and t < 0.6 and sc == 'die':
            p = v.p(*CORE_XY[3])
            ring_burst(fx, R(p[0]), R(p[1]), t / 0.6, (108, 236, 206), 6, 60)
    img.alpha_composite(fx)
    speedup_rings(img, b)
    if sc == 'die':
        for (lb0, lb1, s, anc, off) in LABELS_D:
            if lb0 <= b < lb1:
                draw_label(img, v, b, lb0, s, anc(b), off)
    pipeline_panel(img, b)
    # pops
    if POST <= b < POST + 1.0:
        pop_word(img, SCX, 190, "BEEP!", b - POST, GREEN, scale=3, life=1.0)
    if 5.75 <= b < 6.9:
        pop_word(img, SCX, 200, "CLICK!", b - 5.75, CREAM, scale=3, life=1.1)
    if sc == 'die':
        for i, cb in enumerate(CORE_ON):
            if cb <= b < cb + 0.6:
                cx, cy = CORE_XY[i]
                p = v.p(cx, cy - 56 if cy < 0 else cy + 50)
                pop_word(img, p[0], p[1], f"{i + 1}!", b - cb, (255, 180, 100), life=0.6)
        if 34.5 <= b < 35.6:
            pop_word(img, SCX, 470, "FINALLY.", b - 34.5, (255, 140, 90), life=1.1)
        if 35.0 <= b < 36.0:
            pop_word(img, SCX, 140 + 40, "HIT! HIT! HIT!", b - 35.0, (140, 220, 255), life=1.0)
    if sc == 'stack' and 41.5 <= b < 42.6:
        pop_word(img, SCX, 200, "STACKED!", b - 41.5, (140, 210, 255), scale=3, life=1.1)
    draw_cards(img, b, CARDS, "WHAT DOES A CPU\nACTUALLY DO?", "IT TICKS 5.2 BILLION TIMES A SECOND",
               hook_kw="CPU", strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: AMD OR INTEL?")
    confetti(img, b)
    draw_hud(img, b, "CLOCK", clock_text(b), lcd_col=(255, 160, 90))
    return finish(img, b, EVENTS, extra_flash={'post': 0.15, 'seat': 0.1, 'stack': 0.2})


# ======================= AUDIO =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, blip, thump, whoosh, noise, env, hp1, lp1, sine, pulse, tri, hz, SR, mix, delay
    TR = 3                                       # C minor
    S.std_music(tr=TR, plan={'arp': [0, 0, 0, 0.6, 1.0], 'hat': [0.35, 0.45, 0.6, 0.8, 0.9]})
    S.apply_music_fx()
    ch = [m + TR for m in (57, 60, 64, 69, 72, 76, 81, 84)]          # one note per core

    def post_beep(b, vol):
        d_ = 0.32
        x = pulse(1000.0, d_, 0.5) * env(int(d_ * SR), a=0.002, d=10, s=1.0, r=0.01)
        x = lp1(x, 5000)
        put(sig, b, x, vol)

    def clock_tick(b, vol, hi=False):
        n = int(0.03 * SR)
        x = hp1(noise(0.03), 3000) * env(n, a=0.0005, d=0.006)
        x = x + sine(2400 if hi else 1800, 0.03) * env(n, a=0.0005, d=0.008) * 0.6
        put(sig, b, x, vol, pan=0.15 if hi else -0.15)

    def plastic(b, vol):
        r = np.random.default_rng(int(b * 100))
        n = int(0.03 * SR)
        x = hp1(r.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR / 0.003), 1500)
        put(sig, b, x, vol)
        put(sig, b, thump(160, 60, 0.12), vol * 0.6)

    def extra(b, name, k):
        if name == 'post':
            post_beep(b, 0.12)
            return True
        if name == 'seat':
            put(sig, b, thump(120, 50, 0.2), 0.5 if k.get('slow') else 0.35)
            put(sig, b, hp1(noise(0.05), 2500) * env(int(0.05 * SR), d=0.01), 0.15)
            return True
        if name in ('lever', 'lever_up'):
            plastic(b, 0.5 if k.get('slow') else 0.35)
            put(sig, b + 0.08, blip(76 + TR, 0.04, 0.5), 0.06)
            return True
        if name == 'xray':
            put(sfx, b, sine(800, 0.25, f_end=2400) * env(int(0.25 * SR), a=0.01, d=0.1), 0.08)
            put(sfx, b, whoosh(0.3, 2000, 6000), 0.12)
            return True
        if name == 'dive':
            put(sfx, b, whoosh(0.5, 3000, 250), 0.28)
            return True
        if name == 'tick':
            j = TICKS.index(b)
            clock_tick(b, 0.55 if not k['fast'] else 0.32, hi=j % 2 == 1)
            if b < 14:
                put(sig, b + 0.05, blip(72 + TR + [0, 3, 7][j % 3], 0.06, 0.25), 0.11)
            return True
        if name == 'core_on':
            i = k['i']
            put(sig, b, S.ding(ch[i] + 12, 0.45), 0.08, pan=-0.5 + i / 7)
            return True
        if name == 'req':
            put(sig, b, blip(84 + TR, 0.08, 0.5, slide=-0.3), 0.08)
            return True
        if name == 'ram_lookup':
            for j in range(4):
                put(sig, b + j * 0.125, blip(60 + TR, 0.04, 0.5), 0.05)
            return True
        if name == 'arrive':
            put(sig, b, S.ding(81 + TR, 0.4), 0.09)
            return True
        if name == 'hit':
            put(sig, b, blip(88 + TR + (int(b * 4) % 3) * 3, 0.04, 0.125), 0.09, pan=0.3 if int(b * 4) % 2 else -0.3)
            return True
        if name == 'lid_off' or name == 'lid_on':
            put(sfx, b, whoosh(0.3, 400 if name == 'lid_off' else 3000, 3000 if name == 'lid_off' else 400), 0.2)
            return True
        if name == 'slide_in':
            put(sfx, b, whoosh(0.45, 300, 2000), 0.2)
            return True
        if name == 'stack':
            put(sig, b, thump(90, 35, 0.4), 0.5)
            for j, m in enumerate((69, 76, 81, 88)):
                put(sig, b + j * 0.06, S.ding(m + TR, 0.5), 0.07)
            return True
        if name == 'pump':
            for i in range(8):
                put(sig, b + i * (0.0312 if b >= 50 else 0.0625), blip(ch[i] + 12, 0.05, 0.25), 0.035,
                    pan=-0.5 + i / 7)
            clock_tick(b, 0.18)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    # the cores keep their arpeggio going once they're on (Q3 -> Q5)
    bb = 22.5
    while bb < 46.0:
        n_on = sum(1 for cb in CORE_ON if cb <= bb)
        if n_on and not (38.0 <= bb < 38.5):
            i = int(bb * 4) % max(1, n_on)
            put(sig, bb, blip(ch[i] + 12, 0.05, 0.25), 0.03 if bb >= 30 else 0.045, pan=-0.5 + i / 7)
        bb += 0.25
    # the drop: a POST beep on the one, the clock ticks the 16ths
    post_beep(52.0, 0.07)
    for j in range(32):
        clock_tick(52 + j * 0.125, 0.10 if j % 2 else 0.16, hi=j % 2 == 1)
    post_beep(56.0, 0.06)
    S.master(out, sig_gain=1.2)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
