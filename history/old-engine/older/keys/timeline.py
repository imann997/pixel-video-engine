"""Shared timeline for "Why do keyboards sound different?". Everything is in BEATS (120 BPM).
render.py and audio.py both read this, so every key sound lands on the frame where the key hits.

Storyboard (beats; 2 beats = 1 s):
  0-2.5   HOOK: 5-switch tester plays a beat, each key its own sound. "WHY DO KEYS SOUND SO DIFFERENT?"
  2.5-6   TOO FAST TO SEE: tape stop, rewind, zoom into the CREAMY switch (64x slower)
  6-14    Q1 WHEN DOES A KEY COUNT?      slow press: leaves touch at 2 mm -> letter typed, bottom out at 4 mm
  14-22   Q2 WHY ARE SOME SO SMOOTH?     dry press scratches, lube goes on, lubed press = creamy; force graph is a line
  22-30   Q3 WHAT IS THE BUMP?           tactile: the leaf rides over a bump on the stem's leg
  30-38   Q4 WHERE'S THE CLICK FROM?     clicky: the click jacket is held, then snaps down
  38-46   Q5 THOCK OR CLACK?             thick PBT cap + foam vs thin ABS cap + hollow case, call and response
  46-52   ALL TOGETHER: 5 KEYS = 1 DRUM KIT (the build, typing speeds up)  51.75 silence
  52-56   DROP: all five slam at once, the keyboard plays the groove
  56-58   FINAL HIT: all five again, confetti, FOLLOW + "COMMENT: THOCK OR CLACK?"
  58-60   soft lead-back into the loop
The drums ARE the keys: thocky = kick, clacky = snare, clicky = hats, creamy = ghost notes, tactile = toms.
One key joins the beat per section (shown on a mini keyboard at the bottom).
"""
import math

FPS = 30
BPM = 120
SPB = 60.0 / BPM
TOTAL_BEATS = 60
TOTAL_FRAMES = int(TOTAL_BEATS * SPB * FPS)

# ---------------- the switch tester ----------------
C, U, L, T, K = 0, 1, 2, 3, 4                       # creamy, tactile, clicky, thocky, clacky
SX = [-128, -64, 0, 64, 128]                         # switch centres (world units)
NAMES = ['CREAMY', 'TACTILE', 'CLICKY', 'THOCKY', 'CLACKY']
WORDS = ['CREAM', 'THUD', 'CLICK', 'THOCK', 'CLACK']
MM = 3.2                                             # world units per millimetre
DMAX = [4.0, 4.0, 4.0, 4.0, 3.6]                     # total travel (clacky = long pole, bottoms early)
CONTACT_MM = 2.0                                     # actuation point
BUMP_MM = 1.2                                        # tactile bump peak
CLICK_MM = 1.9                                       # click jacket release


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


def _inv(f, y):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if f(m) < y:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


# ---------------- presses ----------------
# (switch, bottom_beat, down, hold, up, src, vel, slow)
PRESSES = []


def press(i, hb, down=0.06, hold=0.12, up=0.06, src='groove', vel=1.0, slow=False):
    PRESSES.append((i, hb, down, hold, up, src, vel, slow))


def _down_f(slow):
    return ease if slow else (lambda u: u ** 1.5)


def d_press(p, b):
    i, hb, dn, hold, up, src, vel, slow = p
    if b < hb - dn or b > hb + hold + up:
        return 0.0
    if b < hb:
        f = _down_f(slow)((b - (hb - dn)) / dn)
    elif b < hb + hold:
        f = 1.0
    else:
        f = 1.0 - ease((b - hb - hold) / up)
    return DMAX[i] * f


def groove_hits(i, pattern, vel=1.0):
    for hb in pattern:
        press(i, hb, vel=vel)


def rng(a, b, step):
    out = []
    x = a
    while x < b - 1e-9:
        out.append(round(x, 4))
        x += step
    return out


def build_presses():
    G = groove_hits
    # hook (real speed, visible on the tester)
    for hb, i in ((0.0, T), (0.25, L), (0.5, C), (0.75, L), (1.0, K), (1.25, L), (1.5, T), (1.75, U),
                  (2.0, K), (2.25, C)):
        press(i, hb)
    # Q1: creamy on the backbeat
    G(C, [7, 9, 11, 13], 0.8)
    # Q2: + ghost notes
    G(C, [15, 17, 19, 21], 0.85)
    G(C, [16.75, 18.75, 20.75], 0.45)
    # Q3: + tactile toms
    G(C, [23, 25, 27, 29], 0.9)
    G(U, [24.5, 25.5, 28.5, 29.5], 0.8)
    # Q4: + clicky hats
    G(C, [31, 33, 35, 37], 0.9)
    G(U, [32.5, 33.5, 36.5, 37.5], 0.8)
    for hb in rng(30, 38, 0.5):
        press(L, hb, vel=0.9 if hb % 1 == 0 else 0.55)
    # Q5: thock/clack are the featured keys (below); hats, toms, ghosts keep going
    for hb in rng(38, 46, 0.5):
        press(L, hb, vel=0.9 if hb % 1 == 0 else 0.55)
    G(U, [40.5, 41.5, 44.5, 45.5], 0.8)
    G(C, [39.75, 41.75, 43.75], 0.45)
    # ALL TOGETHER build 46 -> 51.75
    G(T, rng(46, 50, 1.0) + rng(50, 51.75, 0.5))
    G(K, [47, 49] + rng(50, 51, 0.5) + rng(51, 51.75, 0.25))
    G(C, [46.75, 47.75, 48.75, 49.75] + [51.125, 51.375, 51.625], 0.6)
    for hb in rng(46, 48, 0.5) + rng(48, 51.75, 0.25):
        press(L, hb, vel=(0.85 if hb % 0.5 == 0 else 0.5) * (0.8 + 0.2 * (hb - 46) / 5.75))
    G(U, [47.5, 49.5, 49.75, 50.5, 50.75], 0.85)
    # DROP 52 -> 56: all five at once, then the groove
    for i in range(5):
        press(i, 52.0, hold=0.3, vel=1.0)
    G(T, [53, 54, 54.75, 55])
    G(K, [53, 55])
    for hb in rng(52.5, 55.5, 0.5):
        press(L, hb, vel=0.75)
    G(C, [52.75, 53.25, 53.75, 54.25, 55.25], 0.55)
    G(U, [53.5, 54.5], 0.8)
    # fill: high -> low across the tester
    for j, i in enumerate((K, L, C, U)):
        press(i, 55.5 + j * 0.125, hold=0.0, vel=0.9)
    # FINAL HIT 56: all five
    for i in range(5):
        press(i, 56.0, hold=0.5, vel=1.0)
    # lead back into the loop
    for j, hb in enumerate(rng(58, 60, 0.5)):
        press(L, hb, vel=0.35 + 0.1 * j)
    G(C, [59.0, 59.5], 0.5)
    G(K, [59.75], 0.7)

    # ---------- featured (slow-motion) presses ----------
    S = dict(src='feat', slow=True)
    # Q1 creamy: 2 mm contact at 9, bottom out at 11, back up by 13.5
    press(C, 11.0, down=4.0, hold=1.0, up=1.5, **S)
    # Q2 creamy: dry press (scratchy) ... lube ... lubed presses
    press(C, 16.0, down=1.25, hold=0.25, up=0.75, **S)
    press(C, 19.0, down=1.25, hold=0.25, up=0.75, **S)
    press(C, 21.0, down=0.5, hold=0.1, up=0.4, **S)
    # Q3 tactile
    press(U, 24.25, down=1.5, hold=0.25, up=0.75, **S)
    press(U, 27.0, down=1.0, hold=0.25, up=0.5, **S)
    press(U, 29.0, down=0.75, hold=0.25, up=0.5, **S)
    # Q4 clicky
    press(L, 32.0, down=1.25, hold=0.25, up=0.75, **S)
    press(L, 34.5, down=0.75, hold=0.25, up=0.5, **S)
    press(L, 36.25, down=0.5, hold=0.25, up=0.4, **S)
    press(L, 37.4, down=0.4, hold=0.1, up=0.3, **S)
    # Q5 thock vs clack: call and response, landing on the beat
    for hb, i in ((39, T), (40, K), (41, T), (42, K)):
        press(i, hb, down=0.4, hold=0.1, up=0.3, **S)
    for hb, i in ((43.0, T), (43.5, K), (44.0, T), (44.25, K), (44.5, T), (44.75, K), (45.0, T),
                  (45.25, K), (45.5, T), (45.75, K)):
        press(i, hb, down=0.1, hold=0.04, up=0.08, src='feat')


build_presses()
_BY = {}
for _p in PRESSES:
    _BY.setdefault((_p[0], _p[5]), []).append(_p)

FEAT_WIN = {C: [(4.3, 22.0)], U: [(22.0, 30.0)], L: [(30.0, 38.0)], T: [(38.0, 46.0)], K: [(38.0, 46.0)]}


def featured(i, b):
    return any(a <= b < c for a, c in FEAT_WIN[i])


def travel(i, b, src):
    return max([d_press(p, b) for p in _BY.get((i, src), [])] + [0.0])


def world_d(i, b):
    """travel (mm) of tester switch i at beat b."""
    return travel(i, b, 'feat' if featured(i, b) else 'groove')


def is_dry(b):
    """Q2: the first creamy press is unlubed (scratchy)."""
    return 14.0 <= b < 17.25


def leaf_hold(i, d):
    """how far the stem's leg holds the moving leaf away (1 = held open, 0 = touching = pressed)."""
    h = max(0.0, min(1.0, (CONTACT_MM - d) / 0.12))
    if i == U and d < CONTACT_MM:
        h += 0.55 * math.exp(-((d - BUMP_MM) / 0.32) ** 2)
    return h


def jacket_d(d):
    """clicky: the jacket is held back, then snaps down with the stem."""
    return lerp(0.25 * d, d, max(0.0, min(1.0, (d - (CLICK_MM - 0.08)) / 0.1)))


def force(i, d):
    """force curve (cN) for the graph."""
    f = 35 + 10 * d
    if i == U:
        f += 22 * math.exp(-((d - BUMP_MM) / 0.35) ** 2) * (1 if d < CONTACT_MM else 0)
    if i == L:
        if d < CLICK_MM:
            f += 26 * (d / CLICK_MM) ** 2
        else:
            f -= 4 * math.exp(-(d - CLICK_MM) / 0.3)
    return f


# ---------------- events ----------------
def _press_events(p):
    i, hb, dn, hold, up, src, vel, slow = p
    out = []
    fdown = _down_f(slow)
    t0 = hb - dn

    def at_down(mm):
        return t0 + dn * _inv(fdown, mm / DMAX[i])

    def at_up(mm):
        return hb + hold + up * _inv(ease, 1 - mm / DMAX[i])
    base = dict(i=i, src=src, vel=vel, slow=slow)
    if i == U:
        out.append((at_down(BUMP_MM + 0.25), 'key', dict(base, part='bump')))
    if i == L:
        out.append((at_down(CLICK_MM), 'key', dict(base, part='click')))
        out.append((at_up(CLICK_MM), 'key', dict(base, part='click_up')))
    out.append((at_down(CONTACT_MM), 'key', dict(base, part='contact')))
    out.append((hb, 'key', dict(base, part='bottom')))
    out.append((hb + hold + up, 'key', dict(base, part='top')))
    return out


CARDS = [
    (2.75, 6.0, None, "TOO FAST TO SEE", None, None),
    (6.0, 14.0, 1, "WHEN DOES A KEY COUNT?", "2 MM DOWN = METAL TOUCHES", 9.25),
    (14.0, 22.0, 2, "WHY ARE SOME SO SMOOTH?", "NO BUMP + LUBE = CREAMY", 19.0),
    (22.0, 30.0, 3, "WHAT IS THE BUMP?", "A BUMP ON THE STEM'S LEG", 24.5),
    (30.0, 38.0, 4, "WHERE'S THE CLICK FROM?", "A JACKET SNAPS DOWN", 31.75),
    (38.0, 46.0, 5, "THOCK OR CLACK?", "THICK CAP + FOAM = THOCK", 41.5),
    (46.0, 52.0, None, "ALL TOGETHER", "5 KEYS = 1 DRUM KIT", 47.0),
    (52.0, 56.0, None, "FULL SPEED", "THE KEYBOARD IS THE BEAT", 52.0),
]
STRIP2 = (43.25, 46.0, "THIN CAP + HOLLOW = CLACK")
HOOK_SPANS = [(0.0, 2.75), (59.0, 60.01)]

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


def build_events():
    E = []
    add = lambda b, n, **k: E.append((b, n, k))
    for p in PRESSES:
        E.extend(_press_events(p))
    add(0.0, 'card_pop', big=True)
    add(2.5, 'tape_stop')
    add(2.75, 'card_pop')
    add(2.8, 'rewind', dur=0.5)
    for i, bb in enumerate((3.3, 3.8, 4.3)):
        add(bb, 'slow_step', i=i)
    add(6.0, 'card_pop', num=1)
    for j, bb in enumerate((6.5, 7.25, 8.0, 8.6)):
        add(bb, 'label', i=j)
    add(8.6, 'zoom_whoosh')
    add(9.0, 'pressed')
    add(9.25, 'sub_pop')
    add(10.0, 'zoom_whoosh')
    for bb in SPEEDUPS:
        add(bb, 'speedup', final=(bb == 52.0))
    for n, bb in ((2, 14.0), (3, 22.0), (4, 30.0), (5, 38.0)):
        add(bb + 0.25, 'card_pop', num=n)
    add(46.25, 'card_pop')
    add(52.25, 'card_pop')
    # Q2
    add(14.75, 'scratch', dur=1.25)
    add(16.25, 'scratch', dur=0.75)
    add(16.6, 'label', i=4)
    for j in range(3):
        add(17.0 + j * 0.25, 'lube', j=j)
    add(19.0, 'sub_pop')
    # Q3
    add(22.0, 'pan_whoosh')
    add(23.0, 'zoom_whoosh')
    add(23.25, 'label', i=5)
    add(24.5, 'sub_pop')
    add(24.75, 'zoom_whoosh')
    # Q4
    add(30.0, 'pan_whoosh')
    add(30.75, 'zoom_whoosh')
    add(31.0, 'label', i=6)
    add(31.75, 'sub_pop')
    add(32.75, 'zoom_whoosh')
    # Q5
    add(38.0, 'pan_whoosh')
    for j, bb in enumerate((39.25, 39.75, 40.25, 40.75)):
        add(bb, 'label', i=7 + j)
    add(41.5, 'sub_pop')
    add(43.25, 'sub_pop')
    # all together
    add(46.0, 'zoom_whoosh')
    add(47.0, 'sub_pop')
    # outro
    add(56.0, 'follow_pop')
    add(56.0, 'finale')
    add(59.0, 'card_pop', big=True)
    E.sort(key=lambda e: e[0])
    return E


EVENTS = build_events()
