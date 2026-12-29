"""HOW DOES A GPU WORK?  (PC parts #2)  -- the card is an RTX 5090 Founders Edition.
  python gpu.py --sheet 0,9,17 sheet.png      python gpu.py --audio gpu_audio.wav
  python gpu.py --video gpu.mp4 --audio gpu_audio.wav

Storyboard (beats, 120 BPM):
  0-2.5   HOOK  5090 in its slot, fans a blur, the monitor runs at 240 FPS. "WHY DOES A GPU HAVE 21,760 CORES?"
  2.5-6   TOO FAST TO SEE: fans slow until you can count the blades; monitor drops to 4 FPS
  6-14    1 WHAT DOES A GPU DO?       paints every pixel you see: 4K = 8.3 million of them
  14-22   2 WHY SO MANY CORES?        race: CPU paints 1 pixel at a time vs GPU paints them all at once
  22-30   3 HOW DOES IT MAKE 3D?      points -> triangles -> pixels -> light
  30-38   4 WHY 32 GB OF VRAM?        X-ray: the die + 16 memory chips around it, 1,792 GB/s
  38-46   5 WHY IS IT SO HOT?         575 W, the fans ramp up, air blows right through
  46-52   ALL TOGETHER (build)        FPS 30 -> 60 -> 120 -> 240, the coil whine climbs with it | 51.75 short breath
  52-56   REAL SPEED (drop)           240 FPS, 2 BILLION PIXELS A SECOND; coil whine sings the tune
  56-58   FINAL HIT + FOLLOW          "COMMENT: WHAT GPU DO YOU HAVE?"
  58-60   back to the hook frame (loop)
The HUD's FPS counter IS the progress bar: it doubles with every speed-up.
The famous model is only the LOOK (an easter egg). It is never named in cards, labels or prompts.
"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

# ======================= TIMELINE =======================
CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT DOES A GPU DO?", "IT PAINTS EVERY PIXEL", 8.0),
    (14.0, 22.0, 2, "WHY SO MANY CORES?", "1 PIXEL EACH, ALL AT ONCE", 18.0),
    (22.0, 30.0, 3, "HOW DOES IT MAKE 3D?", "TRIANGLES -> PIXELS -> LIGHT", 27.0),
    (30.0, 38.0, 4, "WHY 32 GB OF VRAM?", "TEXTURES LIVE RIGHT NEXT TO IT", 32.5),
    (38.0, 46.0, 5, "WHY IS IT SO HOT?", "575 WATTS OF HEAT", 39.5),
    (46.0, 52.0, None, "ALL TOGETHER", "A NEW FRAME, AGAIN AND AGAIN", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "2 BILLION PIXELS A SECOND", 52.0),
]
STRIP2 = [(10.0, 14.0, "4K = 8.3 MILLION PIXELS"),
          (20.0, 22.0, "THIS ONE HAS 21,760 CORES"),
          (34.5, 38.0, "1,792 GB EVERY SECOND"),
          (42.0, 46.0, "AIR BLOWS RIGHT THROUGH IT")]
FPS_OF = {"REAL SPEED": 240, "REWIND": 240, "4x SLOWER": 60, "16x SLOWER": 15, "64x SLOWER": 4, "32x SLOWER": 8,
          "8x SLOWER": 30, "2x SLOWER": 120, "x2 FASTER!": None}


def fps_at(b):
    st, txt, lvl = speed_at(b)
    f = FPS_OF.get(txt)
    if f is None:          # x2 FASTER! -> show the new value
        nxt = [s for s in SPEED if s[0] > b]
        f = FPS_OF.get(nxt[0][1], 240) if nxt else 240
    if 46.0 <= b < 52.0:
        f = 30 if b < 47.5 else 60 if b < 49 else 120 if b < 50.5 else 240
    return f


def slow_of(b):
    """time stretch: 1 = real speed."""
    return 240.0 / fps_at(b)


# fan angle: integrate the rotation rate
_FAN = None


def fan_rate(b):
    r = 5.0 / slow_of(b)               # revolutions per beat
    if 38.0 <= b < 46.0:                # the fans ramp up with the heat
        r *= 1 + 3.0 * ease(seg(b, 39.5, 43.5))
    if 51.75 <= b < 52.0:
        r *= 0.3
    return r


def fan_angle(b):
    global _FAN
    if _FAN is None:
        bb = np.arange(0, 60.02, 0.01)
        rr = np.array([fan_rate(x) for x in bb])
        _FAN = np.concatenate([[0], np.cumsum(rr[:-1] * 0.01)])
    i = min(len(_FAN) - 1, int(b / 0.01))
    return _FAN[i] * 2 * math.pi


def xray(b):
    return ease(seg(b, 30.3, 30.9)) * (1 - ease(seg(b, 37.6, 38.1)))


def scene_of(b):
    """'card' | 'race' | 'raster' with dissolve windows."""
    if 14.5 <= b < 22.0:
        return 'race'
    if 22.0 <= b < 30.0:
        return 'raster'
    return 'card'


def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    add(0.0, 'frame_hit')
    # Q1: painting the screen
    add(6.5, 'zoom_whoosh')
    for j, bb in enumerate((7.0, 7.5)):
        add(bb, 'label', i=j)
    for j in range(16):
        add(8.25 + j * 0.25, 'paint', j=j)
    add(8.0, 'sub_pop')
    add(10.0, 'sub_pop')
    # Q2: the race
    add(14.5, 'pan_whoosh')
    for j in range(28):
        add(15.0 + j * 0.25, 'cpu_px', j=j)
    for j in range(7):
        add(15.0 + j, 'gpu_frame', j=j)
    add(18.0, 'sub_pop')
    add(20.0, 'sub_pop')
    # Q3: 3D
    add(22.0, 'pan_whoosh')
    for j in range(12):
        add(22.75 + j * 0.0833, 'vertex', j=j)
    add(24.25, 'edges')
    add(25.75, 'raster')
    add(27.0, 'sub_pop')
    add(27.5, 'light')
    # Q4: vram
    add(30.0, 'zoom_whoosh')
    add(30.3, 'xray')
    add(31.0, 'label', i=2)
    add(31.5, 'label', i=3)
    add(32.5, 'sub_pop')
    for j in range(24):
        add(33.0 + j * 0.25, 'vram', j=j)
    add(34.5, 'sub_pop')
    # Q5: heat
    add(38.25, 'zoom_whoosh')
    add(39.5, 'sub_pop')
    add(39.5, 'spinup')
    add(40.5, 'label', i=4)
    add(42.0, 'sub_pop')
    # together
    add(46.0, 'zoom_whoosh')
    add(47.0, 'sub_pop')
    for f in (47.5, 49.0, 50.5):
        add(f, 'fps_up')
    add(52.0, 'frame_hit')
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()

# ======================= CAMERA =======================
HOOK = (0, -84, 1.2)
CAM = Cam([
    (0.0, HOOK), (2.5, HOOK),
    (3.3, (-60, -70, 1.6)), (4.3, (-70, -70, 2.2)), (6.0, (-70, -70, 2.3)),
    (7.0, (0, -74, 1.15)), (14.0, (0, -74, 1.15)),
    (30.0, (0, -90, 1.2)), (31.0, (0, -72, 2.6)), (37.5, (0, -72, 2.7)), (38.25, (0, -90, 1.15)),
    (46.0, (0, -90, 1.15)), (46.75, (0, -96, 1.0)), (51.75, (0, -92, 1.15)),
    (52.0, (0, -86, 1.25)), (56.0, (0, -86, 1.32)),
    (57.0, HOOK), (60.1, HOOK),
], cuts=(52.0,), shake=lambda b: [(eb, {'speedup': 1.5, 'finale': 3.0, 'spinup': 1.5, 'xray': 1.0,
                                        'frame_hit': 1.5}.get(n, 0)) for (eb, n, k) in EVENTS
                                  if eb <= b and b - eb < 0.75])

# ======================= THE CARD =======================
GUN = [(30, 31, 36), (44, 46, 52), (62, 64, 72), (86, 88, 98)]
SILV = [(120, 124, 136), (170, 174, 186), (212, 216, 226), (240, 242, 248)]
CL, CR, CT, CB = -132, 132, -128, -12
FANS = [(-68, -70), (68, -70)]
FAN_R = 44
_f = {}


def ttf(kind, sz):
    k = (kind, sz)
    if k not in _f:
        _f[k] = load_font(kind, sz)
    return _f[k]


def draw_board(img, d, v):
    v.box(d, -380, 0, 380, 30, fill=(26, 30, 42))
    v.line(d, [(-380, 0), (380, 0)], (40, 44, 58), max(1, R(v.z)))
    for x in range(-370, 380, 23):
        a = v.p(x, 26)
        d.point((R(a[0]), R(a[1])), fill=(70, 70, 90))
    # PCIe x16 slot
    v.box(d, -118, -12, 40, 0, fill=(24, 24, 30))
    v.box(d, -118, -12, 40, -10, fill=(70, 70, 82))
    v.box(d, 34, -16, 44, 0, fill=(80, 80, 92), outline=OUT)
    if v.z > 0.9:
        a = v.p(-110, 18)
        text(img, a[0], a[1], "PCIE 5.0 X16", (120, 124, 150), bold=False)


def draw_fan(img, d, v, cx, cy, b, idx):
    ang0 = fan_angle(b) * (1 if idx == 0 else 1) + idx * 0.4
    rate = fan_rate(b)
    blur = min(1.0, max(0.0, (rate - 0.6) / 2.5))
    # fan well
    v.ell(d, cx - FAN_R - 3, cy - FAN_R - 3, cx + FAN_R + 3, cy + FAN_R + 3, fill=(14, 14, 18))
    v.ell(d, cx - FAN_R, cy - FAN_R, cx + FAN_R, cy + FAN_R, fill=(22, 22, 28))
    # blades
    nb = 7
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    copies = 1 if blur < 0.15 else 4
    for c in range(copies):
        a_off = -c * 0.11 * blur
        alpha = 255 if copies == 1 else int(255 * (0.55 - 0.1 * c))
        for k in range(nb):
            a = ang0 + a_off + k * 2 * math.pi / nb
            pts = []
            for (rr, da) in ((12, -0.20), (FAN_R - 2, -0.05), (FAN_R - 2, 0.32), (12, 0.22)):
                pts.append((cx + rr * math.cos(a + da), cy + rr * math.sin(a + da)))
            col = (40, 42, 50) if k % 2 else (46, 48, 56)
            ld.polygon([tuple(map(R, v.p(x, y))) for x, y in pts], fill=col + (alpha,), outline=(70, 72, 84, alpha))
    img.alpha_composite(lay)
    if blur > 0.3:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        a, c = v.p(cx - FAN_R + 2, cy - FAN_R + 2), v.p(cx + FAN_R - 2, cy + FAN_R - 2)
        gd.ellipse([R(a[0]), R(a[1]), R(c[0]), R(c[1])], fill=(70, 72, 84, int(90 * blur)))
        for rr in (20, 30, 38):
            a, c = v.p(cx - rr, cy - rr), v.p(cx + rr, cy + rr)
            gd.ellipse([R(a[0]), R(a[1]), R(c[0]), R(c[1])], outline=(110, 112, 126, int(70 * blur)))
        img.alpha_composite(gl)
    d = ImageDraw.Draw(img)
    # hub
    v.ell(d, cx - 13, cy - 13, cx + 13, cy + 13, fill=(30, 30, 36), outline=(90, 92, 104))
    v.ell(d, cx - 8, cy - 8, cx + 8, cy + 8, fill=(18, 18, 22))
    v.ell(d, cx - 3, cy - 3, cx + 3, cy + 3, fill=(120, 124, 136))
    # silver ring
    v.ell(d, cx - FAN_R - 3, cy - FAN_R - 3, cx + FAN_R + 3, cy + FAN_R + 3, outline=SILV[1], width=max(1, R(v.z * 1.6)))


def draw_card(img, d, v, b):
    xr = xray(b)
    # I/O bracket (left end) + PCIe fingers
    v.box(d, CL - 10, CT - 14, CL - 2, CB + 4, fill=SILV[1])
    for y in range(CT - 6, CB, 9):
        v.box(d, CL - 8, y, CL - 4, y + 5, fill=(60, 62, 72))
    v.box(d, -114, CB, 36, CB + 8, fill=(20, 40, 30))
    x = -112
    while x < 34:
        v.box(d, x, CB + 2, x + 2, CB + 8, fill=(222, 178, 64))
        x += 3
    # 12V-2x6 power cable at the top middle
    v.line(d, [(4, CT), (4, CT - 26), (10, CT - 50), (30, CT - 90), (40, CT - 160)], OUT, max(3, R(v.z * 9)))
    v.line(d, [(4, CT), (4, CT - 26), (10, CT - 50), (30, CT - 90), (40, CT - 160)], (36, 36, 42), max(2, R(v.z * 7)))
    v.box(d, -6, CT - 8, 14, CT + 1, fill=(24, 24, 28), outline=OUT)
    # PCB (seen in the X-ray)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    if xr > 0:
        v.box(d, -62, CT + 6, 62, CB - 4, fill=(16, 22, 20))
        draw_pcb(img, d, v, b)
    # ---- shroud (Founders-style: rounded gunmetal body, silver rim, an X between two mesh panels) ----
    fade = lambda lyr: lyr.putalpha(lyr.split()[3].point(lambda q: int(q * (1 - 0.9 * xr)))) if xr > 0 else None
    k = 9
    body = [(CL + k, CT), (CR - k, CT), (CR, CT + k), (CR, CB - k), (CR - k, CB), (CL + k, CB), (CL, CB - k), (CL, CT + k)]
    # top side band (the card is seen slightly from above) with the lit GEFORCE RTX
    v.poly(ld, [(CL + k, CT - 13), (CR - k, CT - 13), (CR - k + 4, CT), (CL + k - 4, CT)], SILV[0] + (255,), OUT + (255,))
    v.line(ld, [(CL + k, CT - 12), (CR - k, CT - 12)], SILV[2] + (255,), 1)
    v.poly(ld, body, SILV[2] + (255,), OUT + (255,))
    ins = [(CL + k + 1, CT + 3), (CR - k - 1, CT + 3), (CR - 3, CT + k + 1), (CR - 3, CB - k - 1), (CR - k - 1, CB - 3),
           (CL + k + 1, CB - 3), (CL + 3, CB - k - 1), (CL + 3, CT + k + 1)]
    v.poly(ld, ins, GUN[1] + (255,))
    MID = (CT + CB) / 2
    TIP, EDGE = 9, 40
    PL = [(CL + 7, CT + 7), (-EDGE, CT + 7), (-TIP, MID), (-EDGE, CB - 7), (CL + 7, CB - 7)]
    PR = [(-x, y) for (x, y) in PL]
    # centre triangles: smooth gunmetal, lighter at the top
    v.poly(ld, [(-EDGE, CT + 3), (EDGE, CT + 3), (TIP, MID), (-TIP, MID)], GUN[2] + (255,))
    v.poly(ld, [(-EDGE, CB - 3), (EDGE, CB - 3), (TIP, MID), (-TIP, MID)], GUN[1] + (255,))
    if v.z > 0.6:
        f = ttf('sans_bold', max(5, R(6.5 * v.z)))
        ld.fontmode = "1"
        s = "RTX 5090"
        w_ = ld.textlength(s, font=f)
        p = v.p(0, CT + 10)
        ld.text((R(p[0] - w_ / 2), R(p[1])), s, font=f, fill=(176, 180, 192, 255))
        f2 = ttf('sans_bold', max(7, R(8.5 * v.z)))
        s2 = "GEFORCE RTX"
        w2 = ld.textlength(s2, font=f2)
        p = v.p(CR - 62, CT - 6.5)
        tx, ty = R(p[0] - w2 / 2), R(p[1] - 4.6 * v.z)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                ld.text((tx + dx, ty + dy), s2, font=f2, fill=(190, 200, 255, 120))
        ld.text((tx, ty), s2, font=f2, fill=(255, 255, 255, 255))
    fade(lay)
    img.alpha_composite(lay)
    # fans sit under the mesh (you see them through it)
    if xr < 0.6:
        for i, (fx, fy) in enumerate(FANS):
            draw_fan(img, ImageDraw.Draw(img), v, fx, fy, b, i)
    # mesh panels (fin stack) over the fans
    mesh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mesh)
    x = CL
    while x < CR:
        v.line(md, [(x, CT), (x, CB)], (12, 12, 15, 150), max(1, R(v.z * 1.1)))
        x += 2.6
    mask = Image.new('L', (W, H), 0)
    mk = ImageDraw.Draw(mask)
    for P in (PL, PR):
        mk.polygon([tuple(map(R, v.p(px, py))) for px, py in P], fill=255)
    tint = Image.new('RGBA', (W, H), (20, 20, 25, 110))
    tint.alpha_composite(mesh)
    tint.putalpha(Image.composite(tint.split()[3], Image.new('L', (W, H), 0), mask))
    fade(tint)
    img.alpha_composite(tint)
    # the X: silver arms along the inner edges of both panels, plus a bevel round each panel
    top = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for P in (PL, PR):
        td.polygon([tuple(map(R, v.p(px, py))) for px, py in P], outline=GUN[3] + (255,))
        arm = [P[1], P[2], P[3]]
        v.line(td, arm, OUT + (255,), max(3, R(v.z * 4.5)))
        v.line(td, arm, SILV[2] + (255,), max(2, R(v.z * 3)))
        v.line(td, [P[1], P[2]], SILV[3] + (255,), 1)
    fade(top)
    img.alpha_composite(top)
    d = ImageDraw.Draw(img)


VRAM = [(-40, -104), (-40, -88), (-40, -52), (-40, -36), (40, -104), (40, -88), (40, -52), (40, -36),
        (-22, -112), (-8, -112), (8, -112), (22, -112), (-22, -28), (-8, -28), (8, -28), (22, -28)]


def draw_pcb(img, d, v, b):
    # GB202 die on its package
    v.box(d, -24, -94, 24, -46, fill=(36, 110, 66), outline=OUT)
    heat = heat_at(b)
    die = tuple(int(lerp(c0, c1, heat)) for c0, c1 in zip((60, 64, 80), (255, 120, 60)))
    v.box(d, -15, -85, 15, -55, fill=die, outline=OUT)
    v.box(d, -13, -83, 0, -80, fill=lighten(die, 0.4))
    if v.z > 1.5:
        a = v.p(-11, -73)
        text(img, a[0], a[1], "GB202", (200, 204, 220) if heat < 0.5 else (255, 240, 200), bold=False)
    for (x, y) in VRAM:
        w_, h_ = (6, 5) if abs(x) == 40 else (5, 6)
        v.box(d, x - w_, y - h_, x + w_, y + h_, fill=(30, 30, 36), outline=OUT)
        v.box(d, x - w_ + 1, y - h_ + 1, x + w_ - 1, y - h_ + 2, fill=(70, 70, 84))
    # traces die <-> chips
    for (x, y) in VRAM:
        v.line(d, [(x * 0.6, y * 0.6 + (-70) * 0.4), (x, y)], (60, 120, 90), 1)


def heat_at(b):
    if b < 38:
        return 0.15
    if b < 46:
        return 0.15 + 0.85 * ease(seg(b, 38.5, 41.0))
    return 0.6


# ======================= THE MONITOR (a tiny game) =======================
GW, GH = 96, 54


def game_frame(t):
    im = Image.new('RGB', (GW, GH))
    d = ImageDraw.Draw(im)
    sky = [(64, 120, 220), (90, 150, 236), (124, 180, 246), (170, 210, 252)]
    for i, c in enumerate(sky):
        d.rectangle([0, i * 6, GW, i * 6 + 6], fill=c)
    d.ellipse([70, 3, 82, 15], fill=(255, 236, 140))
    for k in range(5):
        x0 = ((k * 28 - t * 4) % 140) - 30
        d.polygon([(x0, 30), (x0 + 16, 14), (x0 + 32, 30)], fill=(110, 100, 170))
        d.polygon([(x0 + 11, 19), (x0 + 16, 14), (x0 + 21, 19)], fill=(240, 240, 255))
    d.rectangle([0, 28, GW, GH], fill=(80, 170, 80))
    d.polygon([(40, 28), (56, 28), (GW + 30, GH), (-30, GH)], fill=(70, 70, 82))
    for k in range(6):
        z = ((k / 6 + t * 0.9) % 1.0)
        y = 28 + z * z * 26
        hw = 0.6 + z * 2.5
        d.rectangle([48 - hw / 2, y, 48 + hw / 2, y + 1 + z * 2], fill=(250, 240, 200))
    for k in range(4):
        z = ((k / 4 + t * 0.9 + 0.13) % 1.0)
        y = 28 + z * z * 26
        for sgn in (-1, 1):
            x = 48 + sgn * (10 + z * z * 60)
            s = 1 + z * 6
            d.rectangle([x - s / 3, y - s * 1.6, x + s / 3, y], fill=(90, 60, 40))
            d.ellipse([x - s, y - s * 2.8, x + s, y - s * 1.2], fill=(40, 130, 60))
    bx = 48 + math.sin(t * 2.3) * 6
    by = 46 + (1 if int(t * 8) % 2 else 0)
    d.rectangle([bx - 8, by - 4, bx + 8, by + 3], fill=(220, 50, 50))
    d.rectangle([bx - 5, by - 7, bx + 5, by - 4], fill=(240, 90, 80))
    d.rectangle([bx - 4, by - 6, bx + 4, by - 5], fill=(150, 210, 255))
    d.rectangle([bx - 9, by + 1, bx - 6, by + 4], fill=(20, 20, 24))
    d.rectangle([bx + 6, by + 1, bx + 9, by + 4], fill=(20, 20, 24))
    return im


def game_time(b):
    """game time advances at real speed / slow factor, and frames are quantised to the current FPS."""
    fps = fps_at(b)
    t = b * SPB / slow_of(b) * 3.0 + b * 0.05
    return math.floor(t * fps / 3.0) / (fps / 3.0) if fps < 60 else t


def monitor(img, b):
    show = b < 14.5 or b >= 30.0
    if not show:
        return
    big = 6.0 <= b < 14.5
    if 2.5 <= b < 6.0:
        big = False
    x0, y0, sc = (36, 418, 3) if big else (60, 446, 2.5)
    gw, gh = int(GW * sc), int(GH * sc)
    d = ImageDraw.Draw(img)
    # bezel + stand
    rect(d, x0 - 7, y0 - 7, x0 + gw + 6, y0 + gh + 6, fill=OUT)
    rect(d, x0 - 6, y0 - 6, x0 + gw + 5, y0 + gh + 5, fill=(34, 34, 40))
    rect(d, x0 + gw / 2 - 12, y0 + gh + 6, x0 + gw / 2 + 12, y0 + gh + 14, fill=(34, 34, 40), outline=OUT)
    fr = game_frame(game_time(b))
    # Q1: the frame is painted pixel by pixel (shown slowly)
    if 8.25 <= b < 12.25:
        k = seg(b, 8.25, 12.25)
        n = int(k * GW * GH)
        a = np.array(fr)
        flat = a.reshape(-1, 3)
        flat[n:] = (16, 16, 22)
        fr = Image.fromarray(flat.reshape(GH, GW, 3))
    fr = fr.resize((gw, gh), Image.NEAREST)
    img.paste(fr, (x0, y0))
    if 8.25 <= b < 12.25:
        k = seg(b, 8.25, 12.25)
        n = int(k * GW * GH)
        py, px = divmod(n, GW)
        rect(d, x0 + px * sc - 1, y0 + py * sc - 1, x0 + px * sc + sc, y0 + py * sc + sc, outline=(255, 255, 255))
        s = f"{n * 1600:,} PIXELS"
        text(img, x0 + 4, y0 + gh - 10, s, YEL, outline=OUT)
    # FPS badge
    s = f"{fps_at(b)} FPS"
    rect(d, x0 + 2, y0 + 2, x0 + tw(s) + 7, y0 + 12, fill=(0, 0, 0))
    text(img, x0 + 5, y0 + 4, s, GREEN if fps_at(b) >= 120 else YEL if fps_at(b) >= 30 else (255, 120, 90))


# ======================= Q2: THE RACE =======================
def render_race(b):
    img = background(b, beat_pulse(b), warmc=((30, 34, 70), (40, 44, 86), (52, 56, 100)))
    d = ImageDraw.Draw(img)
    fr = game_frame(1.0)
    for row, (y0, title, sub, col) in enumerate(((132, "CPU", "16 BIG CORES", (110, 170, 255)),
                                                  (352, "GPU", "21,760 SMALL CORES", GREEN))):
        yo = slide_in(b, 14.6 + row * 0.25, 22.0, 60)
        y0 += yo
        x0, x1, y1 = 14, 346, y0 + 196
        dd = inset_frame(img, x0, y0, x1, y1, title + ": " + sub, edge=col)
        # the chip
        cx0, cy0 = 26, y0 + 30
        rect(dd, cx0, cy0, cx0 + 110, cy0 + 110, fill=(36, 110, 66), outline=OUT)
        rect(dd, cx0 + 8, cy0 + 8, cx0 + 102, cy0 + 102, fill=(40, 42, 54), outline=OUT)
        if row == 0:
            for i in range(16):
                gx, gy = cx0 + 12 + (i % 4) * 23, cy0 + 12 + (i // 4) * 23
                busy = 15.0 <= b < 22.0 and (int(b * 4) + i) % 4 == 0
                rect(dd, gx, gy, gx + 18, gy + 18, fill=(110, 170, 255) if busy else (60, 80, 130), outline=OUT)
        else:
            flash = 15.0 <= b < 22.0 and (b % 1.0) < 0.2
            for i in range(44):
                for j in range(44):
                    gx, gy = cx0 + 10 + i * 2.1, cy0 + 10 + j * 2.1
                    c = (180, 255, 180) if flash else (60, 130, 70) if (i + j) % 2 else (50, 100, 60)
                    dd.point((R(gx), R(gy)), fill=c)
        # its screen
        sx0, sy0 = 150, y0 + 40
        sw, sh = GW * 2, GH * 2
        rect(dd, sx0 - 2, sy0 - 2, sx0 + sw + 1, sy0 + sh + 1, fill=OUT)
        a = np.array(fr)
        if row == 0:
            n = 0 if b < 15.0 else int((b - 15.0) * 4 + 1) * 16
            flat = a.reshape(-1, 3).copy()
            flat[n:] = (16, 16, 22)
            shown = Image.fromarray(flat.reshape(GH, GW, 3))
            pct = n / (GW * GH) * 100
            msg = f"FRAME 1: {pct:.1f}%"
        else:
            nfr = 0 if b < 15.0 else int(b - 15.0) + 1
            g = game_frame(nfr * 0.4)
            shown = g if nfr > 0 else Image.new('RGB', (GW, GH), (16, 16, 22))
            msg = f"FRAME {nfr}: 100%" if nfr else "READY"
        img.paste(shown.resize((sw, sh), Image.NEAREST), (sx0, sy0))
        if row == 0 and b >= 15.0:
            n = int((b - 15.0) * 4 + 1) * 16
            py, px = divmod(n, GW)
            rect(dd, sx0 + px * 2 - 1, sy0 + py * 2 - 1, sx0 + px * 2 + 32, sy0 + py * 2 + 2, outline=(255, 255, 255))
        text(img, sx0, sy0 + sh + 8, msg, col)
        tag = "1 PIXEL AT A TIME" if row == 0 else "ALL AT ONCE"
        if b >= 16.0 + row * 0.5:
            pop_t = b - (16.0 + row * 0.5)
            text(img, 26, y0 + 150, tag, CREAM, outline=OUT)
    return img


# ======================= Q3: TRIANGLES -> PIXELS -> LIGHT =======================
_phi = (1 + 5 ** 0.5) / 2
ICO_V = [(-1, _phi, 0), (1, _phi, 0), (-1, -_phi, 0), (1, -_phi, 0), (0, -1, _phi), (0, 1, _phi), (0, -1, -_phi),
         (0, 1, -_phi), (_phi, 0, -1), (_phi, 0, 1), (-_phi, 0, -1), (-_phi, 0, 1)]
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
FACE_COLS = [hsv(i / 20.0, 0.55, 0.95) for i in range(20)]


def project(b, cx, cy, s):
    a = b * 0.55
    c, sn = math.cos(a), math.sin(a)
    c2, s2 = math.cos(0.5), math.sin(0.5)
    out = []
    for (x, y, z) in ICO_V:
        x, z = x * c + z * sn, -x * sn + z * c
        y, z = y * c2 - z * s2, y * s2 + z * c2
        out.append((cx + x * s, cy - y * s, z))
    return out


def render_raster(b):
    img = background(b, beat_pulse(b), warmc=((44, 30, 70), (60, 36, 86), (80, 44, 100)))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 30, 150, 330, 450
    inset_frame(img, x0, y0, x1, y1, "ONE OBJECT IN A GAME", edge=(255, 140, 200))
    cx, cy, s = 180, 305, 72
    P = project(b, cx, cy, s)
    phase = 0 if b < 24.25 else 1 if b < 25.75 else 2 if b < 27.5 else 3
    nv = sum(1 for j in range(12) if b >= 22.75 + j * 0.0833)
    lightdir = np.array([-0.5, 0.7, 0.6])
    lightdir /= np.linalg.norm(lightdir)
    if phase >= 2:
        # rasterise into a coarse pixel grid, then blow it up
        G = 56
        small = Image.new('RGBA', (G, G), (0, 0, 0, 0))
        sd = ImageDraw.Draw(small)
        faces = []
        for fi, (a_, b_, c_) in enumerate(ICO_F):
            pa, pb, pc = P[a_], P[b_], P[c_]
            nz = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
            if nz <= 0:
                continue
            faces.append(((pa[2] + pb[2] + pc[2]) / 3, fi, pa, pb, pc))
        faces.sort()
        k = (G - 1) / 300.0
        for _, fi, pa, pb, pc in faces:
            if phase == 2:
                col = FACE_COLS[fi]
            else:
                # normal from the projected (rotated) vertices; screen y points down, so flip it
                v3 = [np.array([p[0], -p[1], p[2] * s]) for p in (pa, pb, pc)]
                nrm = np.cross(v3[1] - v3[0], v3[2] - v3[0])
                nrm /= (np.linalg.norm(nrm) + 1e-9)
                if nrm[2] < 0:
                    nrm = -nrm
                lam = max(0.0, float(nrm @ lightdir))
                base = (230, 90, 160)
                q = math.floor((0.4 + 0.75 * lam) * 5) / 5
                col = tuple(int(min(255, c0 * q)) for c0 in base)
                if lam > 0.92:
                    col = (255, 220, 240)
            sd.polygon([((p[0] - 30) * k, (p[1] - 155) * k) for p in (pa, pb, pc)], fill=col + (255,))
        big = small.resize((300, 300), Image.NEAREST)
        img.alpha_composite(big, (30, 155))
        # the pixel grid
        if phase == 2:
            for gx in range(G + 1):
                xx = 30 + gx * 300 / G
                d.line([(R(xx), 155), (R(xx), 455 - 6)], fill=(60, 60, 90))
            for gy in range(G + 1):
                yy = 155 + gy * 300 / G
                if yy < y1:
                    d.line([(31, R(yy)), (329, R(yy))], fill=(60, 60, 90))
    if phase >= 1 and phase < 3:
        k = seg(b, 24.25, 25.0)
        for (a_, b_, c_) in ICO_F:
            for (u, w) in ((a_, b_), (b_, c_), (c_, a_)):
                pu, pw = P[u], P[w]
                ex, ey = lerp(pu[0], pw[0], k), lerp(pu[1], pw[1], k)
                d.line([(R(pu[0]), R(pu[1])), (R(ex), R(ey))], fill=(255, 255, 255) if phase == 1 else (255, 255, 255, 120))
    if phase <= 1:
        for j in range(nv):
            x, y, z = P[j]
            r = 3 if z > 0 else 2
            d.rectangle([R(x) - r, R(y) - r, R(x) + r, R(y) + r], fill=YEL, outline=OUT)
    steps = ["1. POINTS", "2. TRIANGLES", "3. PIXELS", "4. LIGHT + COLOUR"]
    for i, s_ in enumerate(steps):
        on = i <= phase
        yy = 470 + i * 18
        col = (255, 140, 200) if i == phase else CREAM if on else (80, 84, 120)
        if on:
            text(img, 60, yy, s_, col, scale=1, outline=OUT if i == phase else None)
    return img


# ======================= FRAME =======================
def lcd(b):
    return f"{fps_at(b)}", False


LABELS = [
    (7.0, 14.0, "GRAPHICS CARD", lambda b: (-100, -120), (-10, -50)),
    (7.5, 14.0, "THE SCREEN", lambda b: None, None),
    (31.0, 38.0, "GPU DIE: 92 BILLION TRANSISTORS", lambda b: (0, -70), (-60, -110)),
    (31.5, 38.0, "32 GB GDDR7", lambda b: (40, -36), (10, 80)),
    (40.5, 46.0, "575 W", lambda b: (0, -70), (40, -90)),
]


def render_card(b):
    v = CAM(b)
    img = background(b, beat_pulse(b))
    grid(img, v)
    d = ImageDraw.Draw(img)
    draw_board(img, d, v)
    draw_card(img, d, v, b)
    d = ImageDraw.Draw(img)
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    # VRAM traffic (Q4)
    if 30.5 <= b < 38.0:
        for (eb, n, k) in EVENTS:
            if n == 'vram' and 0 <= b - eb < 0.5:
                cx_, cy_ = VRAM[(k['j'] * 5) % 16]
                t = (b - eb) / 0.5
                tt = t if k['j'] % 2 else 1 - t
                p = v.p(lerp(0, cx_, tt), lerp(-70, cy_, tt))
                fd.rectangle([R(p[0]) - 2, R(p[1]) - 2, R(p[0]) + 2, R(p[1]) + 2],
                             fill=(108, 236, 206, 255) if k['j'] % 2 else (255, 214, 64, 255))
    # heat + airflow (Q5)
    if 38.5 <= b < 52.0:
        h = heat_at(b)
        rnd = random.Random(5)
        speed = 1 + 3 * ease(seg(b, 39.5, 43.5))
        for k in range(60):
            fx_ = rnd.choice(FANS)[0] + rnd.uniform(-40, 40)
            ph = (rnd.random() + b * 0.35 * speed) % 1.0
            y = lerp(40, CT - 60, ph)
            col = (255, int(lerp(220, 120, ph * h)), int(lerp(200, 60, ph * h)), int(200 * math.sin(math.pi * ph)))
            p = v.p(fx_ + math.sin(ph * 6 + k) * 4, y)
            fd.rectangle([R(p[0]), R(p[1]), R(p[0]) + 1, R(p[1]) + 3], fill=col)
        if 39.0 <= b < 46.0:
            for (fxx, fyy) in FANS:
                p = v.p(fxx, fyy)
                r_ = 30 + 6 * math.sin(b * 6)
                fd.ellipse([p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_], outline=(255, 120, 60, int(120 * h)), width=2)
    img.alpha_composite(fx)
    return img, v


def render_frame(b):
    sc = scene_of(b)
    v = None
    if sc == 'card':
        img, v = render_card(b)
    elif sc == 'race':
        img = render_race(b)
    else:
        img = render_raster(b)
    # dissolves into / out of the side scenes
    for (t0, a_fn, c_fn) in ((14.25, lambda: render_card(b)[0], lambda: render_race(b)),
                             (29.75, lambda: render_raster(b), lambda: render_card(b)[0])):
        if t0 <= b < t0 + 0.5:
            img = dissolve(a_fn(), c_fn(), seg(b, t0, t0 + 0.5)).convert('RGBA')
            if t0 == 29.75:
                v = CAM(b)
    if 21.75 <= b < 22.25:
        img = dissolve(render_race(b), render_raster(b), seg(b, 21.75, 22.25)).convert('RGBA')
    img = img.convert('RGBA')
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for (eb, n, k) in EVENTS:
        if eb > b:
            break
        t = b - eb
        if n == 'frame_hit' and t < 0.8 and eb < 51:
            ring_burst(fx, SCX, 300, t / 0.8, (120, 255, 140), 10, 180)
        if n == 'gpu_frame' and t < 0.5:
            ring_burst(fx, 245, 446, t / 0.5, (140, 255, 160), 6, 80)
        if n == 'light' and t < 0.6:
            ring_burst(fx, 180, 305, t / 0.6, (255, 200, 230), 10, 150)
        if n == 'spinup' and t < 0.8 and v:
            for (fxx, fyy) in FANS:
                p = v.p(fxx, fyy)
                ring_burst(fx, R(p[0]), R(p[1]), t / 0.8, (200, 220, 255), 10, 90)
        if n == 'fps_up' and t < 0.6:
            ring_burst(fx, 180, 520, t / 0.6, (120, 255, 140), 6, 120)
    img.alpha_composite(fx)
    speedup_rings(img, b)
    if v and sc == 'card':
        for (lb0, lb1, s, anc, off) in LABELS:
            if lb0 <= b < lb1 and anc(b) is not None:
                draw_label(img, v, b, lb0, s, anc(b), off)
    monitor(img, b)
    # pops
    if v:
        if 39.5 <= b < 40.8:
            pop_word(img, SCX, 190, "FANS UP!", b - 39.5, (200, 220, 255), life=1.3)
        if 0.0 <= b < 1.0:
            pass
    if 15.0 <= b < 16.2:
        pop_word(img, 250, 330, "SLOW...", b - 15.0, (110, 170, 255), life=1.2)
    if 15.0 <= b < 16.0:
        pop_word(img, 250, 550, "DONE!", b - 15.0, GREEN, life=1.0)
    if 25.75 <= b < 26.8:
        pop_word(img, SCX, 200, "PIXELS!", b - 25.75, (255, 140, 200), life=1.0)
    for f_, s_ in ((47.5, "60 FPS"), (49.0, "120 FPS"), (50.5, "240 FPS")):
        if f_ <= b < f_ + 1.0:
            pop_word(img, SCX, 400, s_, b - f_, GREEN, scale=3, life=1.0)

    draw_cards(img, b, CARDS, "WHY DOES A GPU HAVE\n21,760 CORES?", "YOUR CPU HAS ABOUT 16", hook_kw="21,760",
               strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: WHAT GPU DO YOU HAVE?")
    confetti(img, b)
    s, fresh = lcd(b)
    draw_hud(img, b, "FPS", s, lcd_col=GREEN if fps_at(b) >= 120 else YEL)
    return finish(img, b, EVENTS, extra_flash={'frame_hit': 0.15, 'raster': 0.12, 'light': 0.15})


# ======================= AUDIO =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, blip, thump, whoosh, noise, env, hp1, lp1, sine, pulse, tri, hz, SR, mix, \
        delay, bs, N
    TR = -2
    S.std_music(tr=TR, plan={'hat': [0.5, 0.6, 0.7, 0.8, 0.9]})
    S.apply_music_fx()

    # ---- fan bed: blade-pass hum + air, follows the fan speed ----
    hop = 480
    rates = np.array([fan_rate(i / SR / SPB) for i in range(0, N, hop)])
    rate = np.repeat(rates, hop)[:N]
    rps = rate / SPB
    bpf = rps * 7
    ph = np.cumsum(bpf) / SR
    lvl = np.clip(rps / 10.0, 0, 1.6) ** 1.3
    air = lp1(np.random.default_rng(9).uniform(-1, 1, N), 300 + 2500 * np.clip(lvl, 0, 1))
    air = air - lp1(air, 120)
    hum = np.sin(2 * np.pi * ph) * 0.5 + np.sin(4 * np.pi * ph) * 0.2
    fan = (air * 1.6 + hum * 0.25) * lvl * (1 + 0.25 * np.sin(2 * np.pi * ph))
    fan[bs(51.75):bs(52.0)] *= 0.25
    sig[:, 0] += fan * 0.10
    sig[:, 1] += fan * 0.10

    def whine(b, m, dur, vol, pan=0.0):
        """coil whine: a thin high tone with a buzzy edge (the card 'sings' while it renders)."""
        t = t_arr = np.arange(int(dur * SR)) / SR
        f = hz(m)
        x = np.sin(2 * np.pi * f * t) + 0.18 * np.sign(np.sin(2 * np.pi * f * t)) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t))
        x *= env(len(t), a=0.006, d=dur * 0.6, s=0.5, r=0.02)
        put(sig, b, x, vol, pan)

    def extra(b, name, k):
        if name == 'frame_hit':
            for j, m in enumerate((81, 88, 93)):
                whine(b + j * 0.08, m + TR + 12, 0.25, 0.035)
            return True
        if name == 'paint':
            put(sig, b, blip(84 + TR + [0, 3, 7, 10][k['j'] % 4], 0.05, 0.25), 0.08, pan=-0.3 + 0.04 * k['j'])
            return True
        if name == 'cpu_px':
            put(sig, b, blip(72 + TR, 0.03, 0.5), 0.07, pan=-0.3)
            return True
        if name == 'gpu_frame':
            put(sig, b, mix(*[delay(blip(m + TR, 0.05, 0.125), j * 0.012) for j, m in enumerate((84, 88, 91, 96, 100))]),
                0.09, pan=0.3)
            whine(b, 93 + TR + 12, 0.18, 0.03, 0.3)
            return True
        if name == 'vertex':
            put(sig, b, blip(79 + TR + k['j'], 0.04, 0.25), 0.08, pan=-0.5 + k['j'] / 12)
            return True
        if name == 'edges':
            put(sfx, b, whoosh(0.4, 800, 5000), 0.15)
            for j in range(8):
                put(sig, b + j * 0.0625, blip(91 + TR - j, 0.03, 0.125), 0.05)
            return True
        if name == 'raster':
            x = np.sign(np.sin(np.cumsum(np.random.default_rng(3).uniform(400, 3000, int(0.3 * SR))) / SR * 6.28))
            put(sig, b, x * env(len(x), a=0.002, d=0.08), 0.06)
            return True
        if name == 'light':
            for j, m in enumerate((81, 85, 88, 93)):
                put(sig, b + j * 0.06, S.ding(m + TR, 0.5), 0.07)
            return True
        if name == 'xray':
            put(sfx, b, sine(800, 0.25, f_end=2400) * env(int(0.25 * SR), a=0.01, d=0.1), 0.08)
            put(sfx, b, whoosh(0.3, 2000, 6000), 0.12)
            return True
        if name == 'vram':
            n = int(0.04 * SR)
            x = hp1(noise(0.04), 5000) * env(n, a=0.0005, d=0.012) + pulse(hz(96 + TR), 0.04, 0.125) * env(n, d=0.008) * 0.4
            put(sig, b, x, 0.3, pan=0.3 if k['j'] % 2 else -0.3)
            return True
        if name == 'spinup':
            d_ = 4 * SPB
            put(sig, b, whoosh(d_, 200, 3500) * np.linspace(0.3, 1, int(d_ * SR)), 0.22)
            return True
        if name == 'fps_up':
            m = {47.5: 81, 49.0: 86, 50.5: 93}[round(b, 2)]
            whine(b, m + TR + 12, 0.45, 0.05)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    # the drop: the coil whine sings the tune an octave up
    tune = [(52, 81, 0.5), (52.5, 85, 0.5), (53, 84, 0.5), (53.5, 89, 0.5), (54, 86, 0.5), (54.5, 91, 0.5), (55, 93, 1.0)]
    for (b, m, L_) in tune:
        whine(b, m + TR + 12, L_ * SPB, 0.035, pan=0.2)
    # build: the whine climbs with the fps
    for (b0, b1, m) in ((47.5, 49.0, 69), (49.0, 50.5, 76), (50.5, 51.75, 81)):
        bb = b0
        while bb < b1 - 1e-9:
            whine(bb, m + TR + 12, 0.1, 0.02)
            bb += 0.25 if b0 < 50 else 0.125
    S.master(out, sig_gain=1.2)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
