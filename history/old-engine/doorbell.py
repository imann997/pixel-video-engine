"""HOW DOES A DOORBELL WORK?   ---  THE STARTER VIDEO: copy this file to begin a new one.
  python doorbell.py --sheet 0,9,17 sheet.png        look at single moments (beats)
  python doorbell.py --audio doorbell_audio.wav      make the soundtrack
  python doorbell.py --video doorbell.mp4 --audio doorbell_audio.wav

It is the smallest complete example of the format. The order of the file is the order you work in:
  1 STORYBOARD   2 TIMING (one list of beats)   3 EVENTS   4 CAMERA   5 DRAWING   6 render_frame   7 SOUND

STORYBOARD (beats, 120 BPM: 2 beats = 1 second)
  0-2.5   HOOK  finger presses, DING, lets go, DONG, at real speed. "TWO NOTES, ONE MOVING PART"
  2.5-6   TOO FAST TO SEE: rewind, slow-mo press, DING at 5.75
  6-14    1 WHAT MAKES THE DING?     a rod hits a metal bar; the bar wobbles
  14-22   2 WHAT MOVES THE ROD?      current runs through the coil -> magnet -> pulls the iron rod in
  22-30   3 WHERE'S THE DONG FROM?   let go: magnet off, the spring throws the rod back into the other bar
  30-38   4 WHY TWO DIFFERENT NOTES? long bar wobbles slower = lower note
  38-46   5 WHERE'S THE POWER FROM?  transformer 120 V -> 16 V, the button closes the loop
  46-52   ALL TOGETHER (build)       faster and faster | 51.75 short breath
  52-56   REAL SPEED (drop)          ding dong plays along with the tune
  56-58   warm ending + FOLLOW       "COMMENT: WHAT DOES YOUR DOORBELL SOUND LIKE?"
  58-60   back to the first frame (loop)

THE SOUND IDEA: the machine is a two-note instrument, so ding and dong ARE the melody. E and C fit most of
the A-minor song. Where a chord would clash, both notes step to the nearest ones that belong to it.
"""
import sys, math
import numpy as np
from PIL import Image, ImageDraw
from core import *

# ======================= 1. STORYBOARD =======================
CARDS = [                       # start, end, number, question, answer strip, beat the answer appears
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT MAKES THE DING?", "A ROD HITS A METAL BAR", 9.0),
    (14.0, 22.0, 2, "WHAT MOVES THE ROD?", "THE COIL BECOMES A MAGNET", 16.5),
    (22.0, 30.0, 3, "WHERE'S THE DONG FROM?", "LET GO: A SPRING THROWS IT BACK", 25.5),
    (30.0, 38.0, 4, "WHY TWO DIFFERENT NOTES?", "LONGER BAR = LOWER NOTE", 32.5),
    (38.0, 46.0, 5, "WHERE'S THE POWER FROM?", "THE BUTTON CLOSES THE LOOP", 40.0),
    (46.0, 52.0, None, "ALL TOGETHER", "PRESS, MAGNET, DING, SPRING, DONG", 47.0),
    (52.0, 56.0, None, "REAL SPEED", "ONE PRESS, TWO NOTES", 52.0),
]
STRIP2 = [(11.0, 14.0, "THE BAR WOBBLES = SOUND"), (19.0, 22.0, "NO CURRENT = NO MAGNET"),
          (35.0, 38.0, "IT WOBBLES FEWER TIMES A SECOND"), (42.5, 46.0, "120 VOLTS TURNED DOWN TO 16")]

# ======================= 2. TIMING: every ding and dong, once =======================
# (beat of the DING, beat of the DONG, how long the rod takes to travel)
PRESSES = [(0.5, 1.25, 0.12), (1.75, 2.25, 0.12), (5.75, 7.5, 1.2),
           (9.0, 10.0, 0.5), (11.0, 12.0, 0.5), (13.0, 14.5, 0.5),
           (17.0, 18.5, 0.5), (20.0, 21.0, 0.45),
           (23.5, 25.5, 0.45), (27.0, 28.0, 0.35), (28.5, 29.5, 0.3),
           (31.0, 32.0, 0.3), (33.0, 34.0, 0.3), (35.0, 35.5, 0.25), (36.0, 36.5, 0.25), (37.0, 37.5, 0.25),
           (40.0, 41.0, 0.25), (42.0, 42.5, 0.2), (43.0, 43.5, 0.2), (44.0, 44.5, 0.2), (45.0, 45.5, 0.2)]
PRESSES += [(46.0 + k, 46.5 + k, 0.2) for k in range(4)]
PRESSES += [(50.0 + 0.5 * k, 50.25 + 0.5 * k, 0.1) for k in range(3)]
PRESSES += [(52.0 + k, 52.5 + k, 0.12) for k in range(4)] + [(56.0, 56.75, 0.12)]
ON_LEAD = 0.75                  # the current comes on this share of the travel time before the hit
HIT, HELD, REST = 22.0, 16.0, -8.0      # rod positions: touching a bar / held by the magnet / resting on the spring


def rod(b):
    """where the rod is. Pictures and sounds both come from PRESSES, so they can never drift apart."""
    for (d, g, tr) in PRESSES:
        if d - tr <= b < d:
            return lerp(REST, HIT, ease_in(seg(b, d - tr, d)) ** 0.7)
        if d <= b < g - tr:
            return lerp(HIT, HELD, ease_out(seg(b, d, d + 0.2)))
        if g - tr <= b < g:
            start = HELD if g - tr >= d else lerp(HIT, HELD, 0.5)
            return lerp(start, -HIT, ease_in(seg(b, g - tr, g)) ** 0.7)
        if g <= b < g + 0.25:
            return lerp(-HIT, REST, ease_out(seg(b, g, g + 0.25)))
    return REST


def powered(b):
    return any(d - tr * ON_LEAD <= b < g - tr for (d, g, tr) in PRESSES)


def ring_amp(b, which):
    """how hard a bar is still wobbling (0..1), and how long ago it was hit."""
    last = max([p[which] for p in PRESSES if p[which] <= b], default=-9)
    return math.exp(-1.5 * (b - last)), b - last


# ======================= 3. EVENTS: one per thing that happens =======================
def build_events():
    E = std_events()
    add = lambda b, n, **k: E.append((b, n, k))
    for (d, g, tr) in PRESSES:
        add(d - tr * ON_LEAD, 'button', down=True, slow=tr > 0.4)
        add(d, 'ding')
        add(g, 'dong')
    for bb in (6.25, 6.75, 7.25, 14.75, 15.25, 22.75, 30.5, 30.75, 38.5, 39.0, 39.5):
        add(bb, 'label')
    for bb in (9.0, 11.0, 16.5, 19.0, 25.5, 32.5, 35.0, 40.0, 42.5, 47.0):
        add(bb, 'sub_pop')
    for bb in (6.0, 14.25, 22.25, 46.0):
        add(bb, 'zoom_whoosh')
    for bb in (30.0, 38.0):
        add(bb, 'pan_whoosh')
    add(24.0, 'pop')
    add(58.5, 'pop')
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()

# ======================= 4. CAMERA =======================
HOOK = (0, 0, 1.3)
CAM = Cam([(0.0, HOOK), (2.5, HOOK), (3.3, (0, 0, 1.25)), (4.3, (30, 0, 1.8)), (6.0, (30, 0, 1.85)),
           (7.0, (44, 0, 2.0)), (13.5, (48, 0, 2.15)), (14.75, (0, 0, 2.7)), (21.9, (4, 0, 2.85)),
           (22.75, (-46, 0, 2.3)), (29.9, (-42, 0, 2.45)), (46.0, (0, 0, 1.6)), (46.75, HOOK), (51.75, (0, 0, 1.45)),
           (52.5, HOOK), (56.0, (0, 0, 1.36)), (57.0, HOOK), (60.1, HOOK)],
          shake=lambda b: [(eb, {'ding': 0.8, 'dong': 0.8, 'speedup': 1.5}.get(n, 0)) for (eb, n, k) in EVENTS
                           if eb <= b and b - eb < 0.75])

# ======================= 5. DRAWING =======================
COPPER = [(92, 44, 24), (150, 76, 36), (206, 118, 58), (246, 172, 98)]
SHORT, LONG = 62, 104           # half lengths of the two bars


def bar(v, img, x, half, amp, age, col=GOLD):
    """a metal bar: 5 flat shades across (that is what makes it read as metal), plus wobble ghosts."""
    d = ImageDraw.Draw(img)
    sway = amp * 2.0 * math.sin(age * 40)
    n = 40
    bend = lambda t: sway * (math.cos((t - 0.5) * math.pi * 2.6) * 1.25 - 0.25)      # ends and middle move, like a real free bar
    for i in range(n):
        y0, y1 = lerp(-half, half, i / n), lerp(-half, half, (i + 1) / n)
        dx = bend((i + 0.5) / n)
        v.box(d, x - 7 + dx, y0, x + 7 + dx, y1 + 0.4, fill=OUT)
        for (a, c, s) in ((-6, -4, 1), (-4, -1, 3), (-1, 1, 4), (1, 4, 2), (4, 6, 1)):
            v.box(d, x + a + dx, y0 + (1 if i == 0 else 0), x + c + dx, y1 + 0.4 - (1 if i == n - 1 else 0), fill=col[s])
    for sy in (-0.55, 0.55):                                                        # rubber mounts
        v.ell(d, x - 3, half * sy - 3, x + 3, half * sy + 3, fill=(60, 56, 70), outline=OUT)
    if amp > 0.08:                                                                   # sound rings
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fx)
        sgn = 1 if x > 0 else -1
        for k in range(3):
            t = (age * 1.1 + k / 3) % 1.0
            p, r = v.p(x + sgn * 9, 0), v.s(14 + 46 * t)
            ang = (-42, 42) if sgn > 0 else (138, 222)
            fd.arc([p[0] - r, p[1] - r, p[0] + r, p[1] + r], ang[0], ang[1], fill=(255, 236, 170, int(200 * amp * (1 - t))), width=2)
        img.alpha_composite(fx)


def draw_chime(img, v, b):
    d = ImageDraw.Draw(img)
    on, pos = powered(b), rod(b)
    v.box(d, -122, -122, 122, 122, fill=OUT)                                        # wall box
    v.box(d, -120, -120, 120, 120, fill=(222, 206, 176))
    v.box(d, -114, -114, 114, 114, fill=(120, 92, 82))
    v.box(d, -110, -110, 110, 114, fill=(74, 56, 66))
    for y in range(-100, 110, 14):                                                  # texture in the back plate
        v.line(d, [(-108, y), (108, y)], (82, 63, 73), 1)
    bar(v, img, -92 - 7, LONG, *ring_amp(b, 1))
    bar(v, img, 92 + 7, SHORT, *ring_amp(b, 0))
    d = ImageDraw.Draw(img)
    if on:                                                                          # magnetic field
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fx)
        for k in range(3):
            t = (b * 0.8 + k / 3) % 1.0
            for s in (-1, 1):
                p, rx, ry = v.p(0, s * 26), v.s(30 + 24 * t), v.s(8 + 22 * t)
                fd.ellipse([p[0] - rx, p[1] - ry, p[0] + rx, p[1] + ry], outline=(120, 200, 255, int(210 * (1 - t))), width=2)
        img.alpha_composite(fx)
        d = ImageDraw.Draw(img)
    # coil, back half
    v.box(d, -33, -26, 33, 26, fill=OUT)
    v.box(d, -31, -24, 31, 24, fill=(46, 34, 44))
    # spring between the coil and the collar on the rod
    col_x = -64 + pos
    pts = [(lerp(col_x + 3, -33, i / 12), 13 * (1 if i % 2 else -1)) for i in range(13)]
    v.line(d, pts, OUT, max(3, R(v.z * 2.6)))
    v.line(d, pts, STEEL[3], max(1, R(v.z * 1.3)))
    # rod: iron on the left, nylon tips
    for (x0, x1, c) in ((-70, -62, None), (-62, 34, STEEL), (34, 70, None)):
        y = 6 if c else 4.5
        v.box(d, x0 + pos - 1, -y - 1, x1 + pos + 1, y + 1, fill=OUT)
        cols = [c[1], c[3], c[4], c[2], c[1]] if c else [CREAM_D, CREAM, (255, 252, 240), CREAM, CREAM_D]
        for i, cc in enumerate(cols):
            v.box(d, x0 + pos, lerp(-y, y, i / 5), x1 + pos, lerp(-y, y, (i + 1) / 5) + 0.3, fill=cc)
    v.box(d, col_x - 3, -15, col_x + 3, 15, fill=STEEL[2], outline=OUT)
    # coil, cut open: wire ends above and below the rod light up when current flows
    for s in (-1, 1):
        v.box(d, -31, s * 17 - 7, 31, s * 17 + 7, fill=COPPER[0])
        for i in range(8):
            for j in range(2):
                x, y = -27 + i * 7.6, s * 17 - 3 + j * 6
                hot = on and (i + j - int(b * 16) * s) % 3 == 0
                v.ell(d, x - 2.8, y - 2.8, x + 2.8, y + 2.8, fill=(255, 240, 150) if hot else COPPER[2 if on else 1], outline=OUT)
                v.box(d, x - 1.4, y - 1.8, x, y - 0.6, fill=COPPER[3])


def draw_button(img, b):
    """little window with the finger, so cause and effect are always on screen together."""
    x0, y0 = 128, 500
    d = inset_frame(img, x0, y0, x0 + 104, y0 + 70, "BUTTON")
    on = powered(b)
    dy = 6 if on else 0
    rect(d, x0 + 30, y0 + 52, x0 + 74, y0 + 64, fill=GOLD[1], outline=OUT)
    rect(d, x0 + 40, y0 + 46 + dy, x0 + 64, y0 + 54, fill=(255, 240, 180) if on else CREAM_D, outline=OUT)
    rect(d, x0 + 45, y0 + 16, x0 + 59, y0 + 34 + dy, fill=(226, 170, 140), outline=OUT)
    d.ellipse([x0 + 45, y0 + 28 + dy, x0 + 59, y0 + 45 + dy], fill=(226, 170, 140), outline=OUT)
    rect(d, x0 + 46, y0 + 17, x0 + 58, y0 + 38 + dy, fill=(226, 170, 140))
    d.rectangle([x0 + 49, y0 + 36 + dy, x0 + 55, y0 + 41 + dy], fill=(250, 214, 194))


def draw_waves(img, b):
    """Q4: the wobble of each bar as a line. The short one packs in more waves."""
    for (y0, which, name, half, waves, col) in ((170, 0, "SHORT BAR", 48, 9, YEL), (330, 1, "LONG BAR", 80, 5, TEAL)):
        amp, age = ring_amp(b, which)
        cy = y0 + 70
        bar(View(SCX - 66, SCY - cy, 1.0), img, 0, half, amp, age)      # a camera that puts (0, 0) at screen (66, cy)
        d = inset_frame(img, 120, cy - 44, 336, cy + 44, name, edge=col)
        pts = []
        for xx in range(126, 331, 2):
            u = (xx - 126) / 204
            a = amp * math.exp(-1.2 * u) * 30
            pts.append((xx, R(cy + 6 + a * math.sin(2 * math.pi * (u * waves - b * 2)))))
        d.line(pts, fill=OUT, width=5)
        d.line(pts, fill=col, width=2)


def draw_circuit(img, b):
    """Q5: wall power -> transformer -> button -> chime. Current only moves while the button is down."""
    d = ImageDraw.Draw(img)
    on = powered(b)
    boxes = {'wall': (24, 190, 104, 260), 'tr': (24, 330, 124, 420), 'btn': (232, 340, 330, 410), 'chime': (222, 180, 332, 270)}
    loop = [(124, 356), (180, 356), (180, 375), (281, 375), (281, 225), (150, 225), (150, 340), (124, 340)]
    mains = [(64, 260), (64, 330)]
    for pts, c in ((loop, (120, 200, 255) if on else (70, 84, 130)), (mains, (255, 120, 80))):
        d.line(pts, fill=OUT, width=7)
        d.line(pts, fill=c, width=3)

    def dots(pts, n, speed, col):
        L = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
        for k in range(n):
            s = ((k / n + b * speed) % 1.0) * sum(L)
            for (p, q, l) in zip(pts, pts[1:], L):
                if s <= l:
                    x, y = lerp(p[0], q[0], s / l), lerp(p[1], q[1], s / l)
                    d.rectangle([R(x) - 3, R(y) - 3, R(x) + 3, R(y) + 3], fill=col, outline=OUT)
                    break
                s -= l
    dots(mains, 3, 0.5, (255, 200, 120))
    if on:
        dots(loop, 12, 0.25, (255, 255, 255))
    for name, (x0, y0, x1, y1) in boxes.items():
        rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
        rect(d, x0, y0, x1, y1, fill=(52, 58, 92))
        rect(d, x0, y0, x1, y0 + 3, fill=(96, 106, 160))
    rect(d, 44, 206, 84, 244, fill=CREAM, outline=OUT)                              # socket
    for x in (56, 70):
        rect(d, x, 214, x + 3, 226, fill=INK)
    d.ellipse([60, 231, 68, 239], fill=INK)
    for x, n in ((40, 7), (84, 3)):                                                  # transformer: many turns, few turns
        for k in range(n):
            h = 60 / n
            d.ellipse([x, R(348 + k * h), x + 22, R(348 + (k + 1) * h)], outline=COPPER[3], width=2)
    rect(d, 68, 344, 78, 412, fill=STEEL[1], outline=OUT)
    dy = 5 if on else 0
    rect(d, 262, 378, 300, 392, fill=GOLD[1], outline=OUT)
    rect(d, 270, 366 + dy, 292, 379, fill=(255, 240, 180) if on else CREAM_D, outline=OUT)
    amp = max(ring_amp(b, 0)[0], ring_amp(b, 1)[0])
    wob = R(2 * amp * math.sin(b * 40))
    for x, h in ((240, 34), (308, 22)):                                              # mini chime
        rect(d, x + wob, 226 - h, x + 8 + wob, 226 + h, fill=GOLD[3], outline=OUT)
    p = R(rod(b) * 0.5)
    rect(d, 262 + p, 222, 296 + p, 230, fill=STEEL[3], outline=OUT)
    for s, x, y, c in (("120 V", 74, 290, (255, 170, 110)), ("16 V", 184, 362, (150, 220, 255))):
        text(img, x, y, s, c, outline=OUT)


# (from, to, text, the point it marks, where the tag sits relative to it)
FRONT_LABELS = [(6.25, 14.0, "THE ROD", lambda b: (50 + rod(b), 0), (-46, 60)),
                (6.75, 14.0, "METAL BAR", lambda b: (99, -40), (-30, -40)),
                (7.25, 14.0, "WIRE COIL", lambda b: (10, -17), (-20, -70)),
                (14.75, 22.0, "COPPER WIRE", lambda b: (18, -20), (24, -70)),
                (15.25, 22.0, "IRON ROD", lambda b: (-20 + rod(b), 4), (-24, 90)),
                (22.75, 30.0, "SPRING", lambda b: ((-64 + rod(b) - 33) / 2, 12), (20, 84))]
CIRCUIT_LABELS = [(38.5, 46.0, "WALL POWER", (64, 190), (6, -34)), (39.0, 46.0, "TRANSFORMER", (74, 420), (10, 24)),
                  (39.5, 46.0, "BUTTON", (281, 410), (-20, 30))]
IDV = View(SCX, SCY, 1.0)


# ======================= 6. ONE FRAME =======================
def render_frame(b):
    img = background(b, beat_pulse(b))
    v = CAM(b)
    scene = 'waves' if 30.0 <= b < 38.0 else 'circuit' if 38.0 <= b < 46.0 else 'front'
    if scene == 'front':
        grid(img, v)
        draw_chime(img, v, b)
    elif scene == 'waves':
        draw_waves(img, b)
    else:
        draw_circuit(img, b)
    speedup_rings(img, b)
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if scene == 'front':
        for (d_, g_, tr) in PRESSES:                                                 # impact sparks + words
            for (t0, x, y, s, col) in ((d_, 92, -70, "DING!", YEL), (g_, -92, -112, "DONG!", TEAL)):
                if 0 <= b - t0 < 0.7:
                    p = v.p(x, 0)
                    ring_burst(fx, p[0], p[1], (b - t0) / 0.6, (255, 240, 190), 4, 44)
                    sparks(fx, p[0], p[1], (b - t0) / 0.6, (255, 230, 150), n=10, seed=int(t0 * 8), spread=34)
        img.alpha_composite(fx)
        for (d_, g_, tr) in PRESSES:
            for (t0, x, s, col) in ((d_, 84, "DING!", YEL), (g_, -84, "DONG!", TEAL)):
                if s == "DING!" and any(0 <= t0 - sb < 1.4 for sb in SPEEDUPS[:-1]):
                    continue                                                    # the x2 sticker is standing there
                if 0 <= b - t0 < 0.45 or (t0 == 5.75 and 0 <= b - t0 < 0.9):
                    p = v.p(x, 0)
                    pop_word(img, max(46, min(W - 46, p[0])), 176, s, b - t0, col, life=0.9 if t0 == 5.75 else 0.45)
        for (l0, l1, s, anchor, off) in FRONT_LABELS:
            if l0 <= b < l1:
                draw_label(img, v, b, l0, s, anchor(b), off, lo=130, hi=480)
        draw_button(img, b)
        if 24.0 <= b < 24.9:
            pop_word(img, SCX, 470, "HOLDING...", b - 24.0, CREAM, life=0.9)
        if 25.05 <= b < 26.0:
            pop_word(img, SCX, 470, "LET GO!", b - 25.05, (255, 150, 120), life=0.95)
    elif scene == 'waves':
        for (l0, s, y, col) in ((30.5, "HIGH NOTE", 294, YEL), (30.75, "LOW NOTE", 454, TEAL)):
            if b >= l0:
                pop_word(img, 228, y + 4, s, min(b - l0, 0.5), col, scale=1, life=99)
        draw_button(img, b)
    else:
        for (l0, l1, s, anchor, off) in CIRCUIT_LABELS:
            if l0 <= b < l1:
                draw_label(img, IDV, b, l0, s, anchor, off, lo=130, hi=480)
    draw_cards(img, b, CARDS, "HOW DOES A\nDOORBELL WORK?", "TWO NOTES, ONE MOVING PART", hook_kw="DOORBELL", strip2=STRIP2)
    card_twinkles(img, b, EVENTS)
    x2_stickers(img, b)
    follow_panel(img, b, "COMMENT: WHAT DOES YOUR DOORBELL SOUND LIKE?", tag="HOW THINGS WORK")
    confetti(img, b)
    last = max([(t, s) for p in PRESSES for (t, s) in ((p[0], "DING"), (p[1], "DONG")) if t <= b], default=(-9, ""))
    draw_hud(img, b, "NOTE", last[1] if b - last[0] < 1.5 else "- - -", fresh=b - last[0] < 0.12)
    return finish(img, b, EVENTS)


# ======================= 7. SOUND =======================
def make_audio(out):
    import sound as S
    from sound import put, sig, sfx, thump, noise, env, hp1, sine, hz, SR, modal, transient
    # the bell plays the tune, so the song's own lead stays out of its way
    S.std_music(tr=0, plan={'lead': [0, 0, 0, 0, 0.6], 'arp': [0, 0.3, 0.5, 0.7, 0.8]})
    S.apply_music_fx()

    def chime(b, m, vol, pan, long_=False):
        """a struck metal bar: its overtones sit at 1, 2.76 and 5.4 times the note, which is what says 'metal bar'."""
        f, dur = hz(m), 1.5 if long_ else 1.1
        n = int(dur * SR)
        t = np.arange(n) / SR
        x = np.zeros(n)
        for (k, a, dec) in ((1.0, 1.0, 0.42), (2.0, 0.18, 0.2), (2.76, 0.4, 0.16), (5.4, 0.16, 0.06), (8.93, 0.06, 0.025)):
            for det in (0.999, 1.0012):                          # two slightly different copies = a gentle shimmer
                x += 0.5 * a * np.sin(2 * np.pi * f * k * det * t) * np.exp(-t / (dec * (1.4 if long_ else 1.0)))
        x *= np.minimum(1, t / 0.0015) * np.minimum(1, (dur - t) / 0.05)
        put(sig, b, x, vol, pan)
        # the nylon tip itself: a small soft knock at the front, so it sounds HIT and not played on a keyboard
        kn = modal([(620, .012, .7), (1250, .007, .4)], 0.6)
        put(sig, b, kn, vol * 0.5, pan)
        put(sig, b, transient(0.5, 1.5, 'hp', 3000), vol * 0.5, pan)

    # (high, low) for each chord of the song, so a ding never clashes with what is playing under it
    AM, F, C, G, E, A = (88, 84), (88, 84), (88, 84), (86, 83), (88, 83), (85, 81)

    def note(b, high):
        if b < 46:
            pair = (AM, F, C, G)[int(b // 4) % 4]                # the verses change chord every 4 beats
        elif b < 51.75:
            pair = F if b < 48 else G if b < 50 else E           # the build
        else:
            pair = {53: (84, 81), 54: G, 55: (88, 85)}.get(int(b), A)      # the drop: A F G A, then the last chord
        return pair[0] if high else pair[1]

    def extra(b, name, k):
        """return True when this video makes its own sound for the event; otherwise the standard one plays."""
        loud = 0.30 if b < 30 else 0.23 if b < 52 else 0.28    # rings come more often later on, so each one is softer
        if name == 'ding':
            chime(b, note(b, True) - 12, loud, 0.35)
            return True
        if name == 'dong':
            chime(b, note(b, False) - 12, loud * 1.05, -0.35, long_=True)
            return True
        if name == 'button':
            put(sig, b, hp1(noise(0.012), 2200) * env(int(0.012 * SR), a=0.0004, d=0.003), 0.16)
            put(sig, b, thump(240, 140, 0.04), 0.12)
            if k['slow']:                                        # slow motion: you can hear the magnet hum
                put(sfx, b, sine(120, 0.35) * env(int(0.35 * SR), a=0.03, d=0.15), 0.10)
            return True
        return False

    S.std_sfx(EVENTS, extra)
    S.master(out, sig_gain=1.0, sig_room=0.5)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--audio':
        make_audio(sys.argv[2])
    else:
        run(render_frame)
