"""Shared timeline for the lock video. Everything is in BEATS (120 BPM -> 2 beats/sec).
Both render.py (pictures) and audio.py (sound) read this, so every sound lands on its frame."""
import math

FPS = 30
BPM = 120
SPB = 60.0 / BPM            # seconds per beat
TOTAL_BEATS = 60
TOTAL_FRAMES = int(TOTAL_BEATS * SPB * FPS)   # 900

# ---------------- lock geometry (world units) ----------------
PX = [-88, -44, 0, 44, 88]          # pin chamber x centres
PIN_W = 12
DRIVER_L = 26
CHAMBER_TOP = -120
REST_Y = 44                          # key-pin tip rests here with no key
GOOD = [3, 7, 2, 8, 5]               # cut depths of the right key (0..9)
BAD = [3, 7, 2, 4, 5]                # wrong key: pin 4 cut too shallow -> pin too high
KEYPIN_L = [20 + 2 * d for d in GOOD]  # key pin lengths: set so the right key puts gaps on y=0
TIP_IN = 118
TIP_OUT = -150
BLADE_LEN = 272                      # tip to shoulder
PLUG_AXIS_Y = 26


def depth_y(d):
    return 20 + 2 * d


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def seg(b, b0, b1):
    if b1 == b0:
        return 1.0
    return max(0.0, min(1.0, (b - b0) / (b1 - b0)))


# ---------------- key motion ----------------
# (start_beat, end_beat, kind, tip_from, tip_to, easing)
KEY_MOVES = [
    (0.50, 1.00, 'good', TIP_OUT, TIP_IN, 'io'),     # hook, real speed
    (2.80, 3.30, 'good', TIP_IN, TIP_OUT, 'io'),     # rewind
    (14.5, 20.5, 'good', TIP_OUT, TIP_IN, 'slide'),  # Q2 slow insert
    (30.5, 31.25, 'good', TIP_IN, TIP_OUT, 'io'),    # Q4 swap out
    (31.5, 33.5, 'bad', TIP_OUT, TIP_IN, 'slide'),   # wrong key in
    (38.0, 38.75, 'bad', TIP_IN, TIP_OUT, 'io'),
    (39.0, 40.0, 'good', TIP_OUT, TIP_IN, 'io'),
    (46.0, 46.5, 'good', TIP_IN, TIP_OUT, 'io'),     # all together: out...
    (47.3, 48.25, 'good', TIP_OUT, TIP_IN, 'io'),    # ...and back in after reassembly
    (52.25, 52.5, 'good', TIP_IN, TIP_OUT, 'io'),    # real speed replay
    (52.6, 53.0, 'good', TIP_OUT, TIP_IN, 'io'),
    (58.4, 58.9, 'good', TIP_IN, TIP_OUT, 'io'),     # back to frame 0
]


def key_state(b):
    """returns (kind, tip_x)."""
    kind, tip = 'good', TIP_OUT
    for (b0, b1, k, x0, x1, e) in KEY_MOVES:
        if b >= b0:
            kind = k
            t = seg(b, b0, b1)
            if e == 'io':
                t = ease(t)
            else:  # slide: mostly constant speed with soft ends
                t = 0.15 * ease(t) + 0.85 * t
            tip = lerp(x0, x1, t)
    return kind, tip


def cut_depths(kind, b):
    d = list(GOOD if kind == 'good' else BAD)
    # Q5: the cut under pin 3 steps through all 10 depths
    if 40.0 <= b < 46.0 and kind == 'good':
        k = int((b - 40.0) / 0.25)
        d[2] = min(9, k) if b < 42.5 else 9
        if b >= 44.0:
            d[2] = 9
    return d


def key_surface(u, depths):
    """top surface y of the key blade at distance u from the tip (None = no key)."""
    if u < 0 or u > BLADE_LEN:
        return None
    y = 18.0
    for i, d in enumerate(depths):
        c = TIP_IN - PX[i]
        v = depth_y(d) - max(0.0, abs(u - c) - 3.0) * 1.15
        y = max(y, v)
    y = max(y, 46 - u * 1.25)    # rounded tip ramp
    return min(y, 46)


def pin_bottoms(b, extra_bounce=True):
    kind, tip = key_state(b)
    depths = cut_depths(kind, b)
    out = []
    for i, x in enumerate(PX):
        best = REST_Y
        for du in (-3, -1.5, 0, 1.5, 3):
            s = key_surface(tip - (x + du), depths)
            if s is not None:
                best = min(best, s)
        if extra_bounce:
            best += pin_bounce(b, i)
        out.append(best)
    return out


def pin_bounce(b, i):
    """decorative bounce when the pin stacks are introduced (Q1)."""
    t0 = 8.0 + i * 0.25
    if t0 <= b < t0 + 1.0:
        x = (b - t0) / 1.0
        return -10 * math.exp(-5 * x) * abs(math.sin(x * math.pi * 3))
    return 0.0


# ---------------- exploded view (ALL TOGETHER) ----------------
EXPLODE_OUT = (46.0, 46.5)
EXPLODE_IN = (46.8, 47.2)


def explode(b):
    """0 = assembled, 1 = fully exploded."""
    if b < EXPLODE_OUT[0] or b >= EXPLODE_IN[1] + 0.01:
        return 0.0
    if b < EXPLODE_OUT[1]:
        return ease_out(seg(b, *EXPLODE_OUT))
    if b < EXPLODE_IN[0]:
        return 1.0
    return 1.0 - ease_in(seg(b, *EXPLODE_IN))


def explode_offsets(b):
    """(tower_dy, plug_dy, [pin_dy x5]) in world units."""
    f = explode(b)
    if f <= 0:
        return 0.0, 0.0, [0.0] * 5
    pins = []
    for i in range(5):
        # pins land one after another on the way back in
        if b >= EXPLODE_IN[0]:
            fi = 1.0 - ease_in(seg(b, EXPLODE_IN[0] + i * 0.05, EXPLODE_IN[1] - 0.2 + i * 0.05))
        else:
            fi = f
        pins.append(-(70 + 14 * (i % 2)) * fi)
    return -46 * f, 30 * f, pins


# ---------------- plug turn (radians) ----------------
def plug_turn(b):
    th = 0.0
    full = math.pi / 2
    if 1.0 <= b < 2.8:
        th = full * ease(seg(b, 1.0, 1.45)) * (1 - ease(seg(b, 2.5, 2.8)))
    # blocked attempts: tiny wiggle
    for bb in (12.5, 35.5):
        if bb <= b < bb + 1.0:
            x = b - bb
            th = 0.10 * math.sin(x * math.pi * 6) * math.exp(-3 * x)
    if 49.0 <= b < 52.25:
        th = full * ease(seg(b, 49.0, 50.0)) * (1 - ease(seg(b, 52.0, 52.25)))
    if 53.0 <= b < 58.4:
        th = full * ease(seg(b, 53.0, 53.5)) * (1 - ease(seg(b, 58.0, 58.4)))
    return th


def bolt_out(b):
    """1 = bolt extended (locked), 0 = retracted (unlocked)."""
    th = plug_turn(b)
    return 1.0 - max(0.0, th) / (math.pi / 2)


# ---------------- on-screen text ----------------
# cards: (b0, b1, number or None, title, sub, sub_beat)
CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHAT LOCKS IT?", "PINS BLOCK THE PLUG", 12.5),
    (14.0, 22.0, 2, "WHAT DOES THE KEY DO?", "EACH CUT LIFTS A PIN", 16.5),
    (22.0, 30.0, 3, "WHY THOSE HEIGHTS?", "GAPS MEET THE SHEAR LINE", 24.0),
    (30.0, 38.0, 4, "WRONG KEY?", "ONE PIN OFF = STUCK", 35.5),
    (38.0, 46.0, 5, "HOW MANY KEYS?", "10 HEIGHTS x 5 PINS", 42.5),
    (46.0, 52.0, None, "ALL TOGETHER", "PINS LINED UP = IT TURNS", 49.0),
    (52.0, 56.0, None, "UNDER 1 SECOND", "REAL SPEED", 52.0),
]
HOOK_SPANS = [(0.0, 2.75), (59.0, 60.01)]

# speed HUD: (beat, text, meter_level)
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


# labels: (b0, b1, text, anchor(b)->(wx,wy) or tuple, (dx,dy) screen offset of tag from anchor)
def _key_anchor(u):
    def f(b):
        kind, tip = key_state(b)
        return (tip - u, 40)
    return f


LABELS = [
    (7.0, 14.0, "PLUG", (-120, 40), (-6, 34)),
    (8.0, 9.5, "5 PIN STACKS", (-88, -30), (-10, -58)),
    (9.75, 14.0, "SPRING", (0, -100), (34, -6)),
    (10.5, 14.0, "DRIVER PIN", (0, -2), (34, -4)),
    (11.25, 14.0, "KEY PIN", (0, 28), (34, 8)),
    (16.0, 21.0, "CUTS", _key_anchor(150), (-20, 30)),
    (23.5, 30.0, "SHEAR LINE", (112, 0), (-40, -40)),
    (33.75, 38.0, "TOO HIGH!", (44, -4), (26, -30)),
    (40.0, 42.5, "10 HEIGHTS", (0, 40), (-70, 30)),
    (49.5, 52.0, "BOLT", None, None),   # drawn inside the inset
]

# ---------------- events for FX + sound ----------------
def build_events():
    E = []
    add = lambda b, n, **k: E.append((b, n, k))
    # hook
    add(0.0, 'card_pop', big=True)
    add(0.5, 'key_whoosh', dur=0.5)
    add(1.0, 'key_seat')
    add(1.45, 'turn_clack')
    add(2.5, 'tape_stop')
    add(2.8, 'rewind', dur=0.5)
    add(2.75, 'card_pop')
    for i, bb in enumerate((3.3, 3.8, 4.3)):
        add(bb, 'slow_step', i=i)
    # Q1
    add(6.0, 'card_pop', num=1)
    add(7.0, 'label', i=0)
    for i in range(5):
        add(8.0 + i * 0.25, 'pin_boing', i=i)
    add(8.0, 'label', i=1)
    add(9.25, 'zoom_whoosh')
    add(9.75, 'label', i=2)
    add(10.5, 'label', i=3)
    add(11.25, 'label', i=4)
    add(12.0, 'zoom_whoosh')
    add(12.5, 'blocked')
    add(12.5, 'sub_pop')
    # speedups
    for bb in SPEEDUPS:
        add(bb, 'speedup', final=(bb == 52.0))
    for n, bb in ((2, 14.0), (3, 22.0), (4, 30.0), (5, 38.0)):
        add(bb + 0.25, 'card_pop', num=n)
    add(46.25, 'card_pop')
    add(52.25, 'card_pop')
    # Q2
    add(14.5, 'key_slide', dur=6.0)
    add(16.0, 'label', i=5)
    add(16.5, 'sub_pop')
    # Q3
    add(23.0, 'shear_sweep')
    add(23.5, 'label', i=6)
    add(24.0, 'sub_pop')
    for i in range(5):
        add(25.0 + i * 0.75, 'pin_set', i=i)
    add(28.75, 'success_small')
    # Q4
    add(30.5, 'key_whoosh', dur=0.75)
    add(31.5, 'key_slide', dur=2.0)
    add(33.5, 'zoom_whoosh')
    add(33.75, 'label', i=7)
    add(34.0, 'wrong_buzz')
    add(35.25, 'zoom_whoosh')
    add(35.5, 'blocked')
    add(35.5, 'sub_pop')
    add(36.0, 'x_stamp')
    # Q5
    add(38.25, 'key_whoosh', dur=0.5)
    add(39.0, 'key_whoosh', dur=1.0)
    add(40.0, 'label', i=8)
    for k in range(10):
        add(40.0 + k * 0.25, 'height_tick', k=k)
    add(42.5, 'sub_pop')
    for i in range(5):
        add(42.5 + i * 0.125, 'pin_flash', i=i)
    add(43.5, 'count_roll', dur=2.0)
    add(45.5, 'count_done')
    # all together
    add(46.0, 'key_whoosh', dur=0.5)
    add(46.0, 'explode')
    for i in range(5):
        add(46.8 + 0.4 - 0.2 + i * 0.05, 'snap', i=i)
    add(47.2, 'assemble_clunk')
    add(47.3, 'key_whoosh', dur=0.95)
    add(48.25, 'key_seat')
    for i in range(5):
        add(48.25 + i * 0.125, 'pin_set', i=i, fast=True)
    add(49.0, 'turn_ratchet', dur=1.0)
    add(49.0, 'sub_pop')
    add(49.5, 'label', i=9)
    add(50.0, 'bolt_clunk')
    add(50.25, 'success_big')
    # real speed replay
    add(52.25, 'key_whoosh', dur=0.25)
    add(52.6, 'key_whoosh', dur=0.4)
    add(53.0, 'key_seat')
    add(53.5, 'turn_clack')
    add(53.5, 'bolt_clunk')
    # outro + loop
    add(56.0, 'follow_pop')
    add(56.0, 'finale')
    add(58.0, 'turn_back')
    add(58.4, 'key_whoosh', dur=0.5)
    add(59.0, 'card_pop', big=True)
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()
