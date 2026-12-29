"""Shared timeline for "Plato's Cave".  Everything is in BEATS (96 BPM: 1 beat = 0.625 s, 1 bar = 4 beats).
render.py and audio.py both read this, so every hit in the score lands on the frame where it happens.
This one is deliberately SLOWER than the lock / keys videos: one idea per 3 bars, longer holds.

Storyboard (beats):
  0-4     HOOK: sunny hillside, cave mouth. "PLATO'S CAVE / WHAT IF NOTHING YOU SEE IS REAL?"  organ flourish
          2-4.5 zoom into the mouth and dive down through the cut-away hill into the cave
  4-16    1 THE PRISONERS   chained facing the wall, fire behind them       (cave theme: triplet arpeggios)
  15-27   THEIR VIEW: the wall up close, shadows parade across it on the beat, prisoners name them
  16-28   2 THE SHADOWS     "THIS IS THEIR WHOLE WORLD"                       (melody enters)
  28-40   3 THE FIRE        zoom out: puppets in front of a fire.  32 CHAIN SNAPS, one breaks free,
                            34 the fire blinds him, 36-40 he runs for the tunnel
  40-52   4 THE WAY OUT     the climb: every footstep is a timpani hit, steps speed up  (THE BUILD 44-51.75)
  51.75   silence, white
  52-60   5 THE REAL WORLD  DROP: sunrise fanfare in C MAJOR. first shadows, then reflections, then real things
  60      FINAL HIT: he looks up -> THE SUN.  "THE SUN = THE TRUTH" (Plato: the Good, source of all that is real)
  64-72   6 THE RETURN      (Republic VII) he goes back down to free them; his eyes can't see in the dark,
                            they laugh "HE CAME BACK BLIND!" and would kill anyone who tried to drag them out
  72-76   THE LESSON        whole world in one shot: "LEARNING = TURNING TO THE LIGHT" (Plato's own image of
                            education); "PLATO'S TEACHER SOCRATES WAS KILLED FOR IT"   (cave theme now in major)
  76-80   FOLLOW + "COMMENT: WHAT'S YOUR CAVE?" -> loop
"""
import math

FPS = 30
BPM = 96
SPB = 60.0 / BPM
TOTAL_BEATS = 80
TOTAL_FRAMES = int(round(TOTAL_BEATS * SPB * FPS))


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


# ---------------- world geometry (world units, y points DOWN, surface ~ y=0) ----------------
def ground(x):
    """surface height: a hill on the left, meadow on the right."""
    return -150.0 * math.exp(-((x + 100) / 115.0) ** 2)


FLOOR = 560                     # cave floor
PRISONERS = [-140, -110, -80]    # seated prisoners (face left, toward the wall); the last one escapes
HERO_X0 = PRISONERS[2]
LOWWALL = (-40, -30, 528)        # x0, x1, top
PUPPETEERS = [-14, 12]           # people behind the low wall holding puppets up
FIRE = (72, 556)                 # base of the fire
MOUTH_X = 60
PATH = [(120, 560), (200, 520), (236, 450), (196, 380), (236, 300), (180, 230), (210, 160), (150, 100), (104, 52),
        (MOUTH_X, ground(MOUTH_X))]
TUN_R, TUN_UP = 25, 24          # tunnel radius and how far its centre sits above the walking line
SEGLEN = [math.hypot(PATH[i + 1][0] - PATH[i][0], PATH[i + 1][1] - PATH[i][1]) for i in range(len(PATH) - 1)]
PATH_LEN = sum(SEGLEN)
POND = (120, 176)
TREE_X = 222
SUN = (238, -405)


def path_at(dist):
    dist = max(0.0, min(PATH_LEN, dist))
    for i, L in enumerate(SEGLEN):
        if dist <= L or i == len(SEGLEN) - 1:
            t = min(1.0, dist / L)
            (x0, y0), (x1, y1) = PATH[i], PATH[i + 1]
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, (x1 - x0) / L, (y1 - y0) / L
        dist -= L


# ---------------- the climb: each footstep is a timpani hit ----------------
STEPS = [40.0 + k for k in range(6)] + [46.0 + 0.5 * k for k in range(6)] + [49.0 + 0.25 * k for k in range(11)]
STEP_END = 51.75
STEP_D = PATH_LEN / len(STEPS)
RUN_STEPS = [36.0 + 0.25 * k for k in range(16)]          # running across the cave to the tunnel
WALK_OUT = [53.5 + 0.25 * k for k in range(6)]            # outside, to the pond
WALK_BACK = [64.0 + 0.25 * k for k in range(5)]           # back to the cave mouth
DARK_STEPS = [65.75 + 0.25 * k for k in range(4)]         # groping in the dark cave
RETURN_X = -54                                           # where he stands when he's back with them


def climb_dist(b):
    if b < STEPS[0]:
        return 0.0
    times = STEPS + [STEP_END]
    for i in range(len(STEPS)):
        if times[i] <= b < times[i + 1]:
            f = (b - times[i]) / (times[i + 1] - times[i])
            return (i + ease(f)) * STEP_D
    return PATH_LEN


def step_phase(b, steps):
    """0..1 progress through the current step and the step index (for leg animation)."""
    for i in range(len(steps)):
        t1 = steps[i + 1] if i + 1 < len(steps) else steps[i] + (steps[i] - steps[i - 1] if i else 0.25)
        if steps[i] <= b < t1:
            return i, (b - steps[i]) / (t1 - steps[i])
    return 0, 0.0


def hero(b):
    """the prisoner who escapes: position (feet), facing (+1 right), pose, animation phase, alpha."""
    h = dict(x=HERO_X0, y=FLOOR, face=-1, pose='sit', ph=0.0, a=1.0)
    if b < 32.0:
        return h
    if b < 33.0:
        h.update(pose='sit' if b < 32.35 else 'stand')
        return h
    if b < 34.0:
        h.update(pose='stand', face=-1 if b < 33.5 else 1)
        return h
    if b < 36.0:
        h.update(pose='squint', face=1)
        return h
    if b < 40.0:
        i, f = step_phase(b, RUN_STEPS)
        t = seg(b, 36.0, 40.0)
        h.update(pose='walk', face=1, x=lerp(HERO_X0, PATH[0][0], t), ph=(i + f) / 2.0)
        return h
    if b < STEP_END:
        x, y, dx, dy = path_at(climb_dist(b))
        i, f = step_phase(b, STEPS)
        h.update(pose='climb', face=1 if dx >= 0 else -1, x=x, y=y, ph=(i + f) / 2.0)
        return h
    mx, my = MOUTH_X, ground(MOUTH_X)
    if b < 53.5:
        h.update(pose='squint' if b >= 52.0 else 'stand', face=1, x=mx, y=my)
        return h
    if b < 55.0:
        i, f = step_phase(b, WALK_OUT)
        x = lerp(mx, 112, seg(b, 53.5, 55.0))
        h.update(pose='walk', face=1, x=x, y=ground(x), ph=(i + f) / 2.0)
        return h
    x = 112
    if b < 64.0:
        pose = 'look_down' if b < 57.0 else 'stand' if b < 59.0 else 'look_up' if b < 60.0 else 'arms_up'
        h.update(pose=pose, face=1, x=x, y=ground(x))
        return h
    if b < 65.75:      # back to the mouth and in (hidden while the camera dives down)
        i, f = step_phase(b, WALK_BACK)
        x = lerp(112, mx - 4, seg(b, 64.0, 65.2))
        h.update(pose='walk', face=-1, x=x, y=ground(x), ph=(i + f) / 2.0, a=1.0 - seg(b, 64.95, 65.25))
        return h
    if b < 66.75:      # in the dark again: he can't see, arms out
        i, f = step_phase(b, DARK_STEPS)
        h.update(pose='grope', face=-1, x=lerp(RETURN_X + 34, RETURN_X, seg(b, 65.75, 66.75)), ph=(i + f) / 2.0)
        return h
    h.update(pose='stand' if b < 69.5 or b >= 72 else 'grope', face=-1, x=RETURN_X)
    return h


# ---------------- their view: the shadow parade (art pixels of the 180x320 wall view) ----------------
PARADE = [  # kind, b0, b1, x0, x1, y (top), step length in beats
    ('horse', 15.25, 19.75, -70, 210, 88, 0.5),
    ('bird', 18.5, 22.5, 200, -60, 66, 0.5),
    ('jug', 21.25, 25.0, -50, 200, 92, 1.0),
    ('person', 24.0, 27.75, 200, -40, 84, 0.5),
]
SAYS = [(16.75, 0, "A HORSE!"), (18.9, 1, "A BIRD!"), (22.75, 0, "A JUG!"), (25.25, 2, "IT'S ALL REAL!")]


def parade_x(p, b):
    kind, b0, b1, x0, x1, y, st = p
    n = (b - b0) / st
    N = (b1 - b0) / st
    k = math.floor(n)
    f = n - k
    prog = (k + ease(min(1.0, f * 1.6))) / N
    return lerp(x0, x1, max(0.0, min(1.0, prog))), k


# ---------------- overlays ----------------
# (b0, b1, num, title, sub, sub_b)
CARDS = [
    (4.75, 15.5, 1, "THE PRISONERS", "CHAINED FOR LIFE, FACING A WALL", 5.5),
    (16.0, 27.75, 2, "THE SHADOWS", "THIS IS THEIR WHOLE WORLD", 17.0),
    (28.25, 39.75, 3, "THE FIRE", "THE SHADOWS WERE JUST PUPPETS", 29.25),
    (40.0, 51.75, 4, "THE WAY OUT", "STEEP, DARK AND PAINFUL", 41.0),
    (52.75, 59.5, 5, "THE REAL WORLD", "HIS EYES SLOWLY ADJUST", 53.5),
    (60.0, 64.0, None, "THE SUN =\nTHE TRUTH", "THE SOURCE OF ALL THAT IS REAL", 60.75),
    (64.75, 71.75, 6, "THE RETURN", "HE GOES BACK TO FREE THEM", 65.5),
    (72.0, 76.0, None, "THE LESSON", "LEARNING = TURNING TO THE LIGHT", 72.5),
]
STRIP2 = [(32.5, 39.75, "ONE OF THEM BREAKS FREE"), (70.0, 71.75, "...AND THEY'D KILL HIM FOR IT"),
          (74.0, 76.0, "PLATO'S TEACHER SOCRATES WAS")]
STRIP3 = [(74.5, 76.0, "KILLED FOR DOING THIS")]
HOOK_SPANS = [(0.0, 4.0), (79.0, 80.1)]
PARTS = [(4.75, "PART 1 OF 6"), (16.0, "PART 2 OF 6"), (28.25, "PART 3 OF 6"), (40.0, "PART 4 OF 6"),
         (52.75, "PART 5 OF 6"), (64.75, "PART 6 OF 6"), (72.0, "THE LESSON"), (76.0, "PLATO, 375 BC")]
SEES = [(0, "SHADOWS"), (28.5, "FIRE"), (40.0, "DARK"), (47.0, "LIGHT?"), (52.0, "LIGHT!"), (54.0, "WORLD"),
        (59.75, "THE SUN"), (65.75, "DARKNESS"), (72.0, "TRUTH")]
# back in the cave: (beat, who: 0/1 prisoners, 2 = him, text)
RSAYS = [(66.75, 2, "IT'S ALL FAKE! COME SEE!"), (68.0, 0, "HE CAME BACK BLIND!")]
LAUGHS = [68.75, 69.0, 69.25]


def part_at(b):
    s = "PLATO'S CAVE"
    for (pb, t) in PARTS:
        if b >= pb:
            s = t
    return s


def sees_at(b):
    s, sb = SEES[0][1], 0.0
    for (pb, t) in SEES:
        if b >= pb:
            s, sb = t, pb
    return s, sb


def truth_level(b):
    if b < 28.5:
        return 1
    if b < 32.0:
        return 2
    if b < 40.0:
        return 3
    if b < 52.0:
        return 3 + int(4 * climb_dist(b) / PATH_LEN)
    return 8


# ---------------- events ----------------
def build_events():
    ev = []
    ev.append((0.0, 'card_pop', {'big': True}))
    ev.append((2.0, 'zoom_in', {}))
    ev.append((3.0, 'dive', {}))
    for (cb0, cb1, num, title, sub, subb) in CARDS:
        ev.append((cb0, 'card_pop', {'big': num is None}))
        if sub:
            ev.append((subb, 'sub_pop', {}))
    for (sb, _, _) in STRIP2:
        ev.append((sb, 'sub_pop', {}))
    for b in range(5, 28):
        if b % 2 == 1 and not (14 <= b < 16):
            ev.append((float(b), 'clink', {'j': b}))
    ev.append((14.5, 'dissolve', {}))
    ev.append((27.0, 'dissolve', {}))
    for cb in (9.5, 20.0, 22.0, 46.0, 68.0, 70.0):
        ev.append((cb, 'cut', {}))
    for (sb, who, text) in SAYS:
        ev.append((sb, 'say', {'who': who, 'text': text}))
    ev.append((28.0, 'reveal', {}))
    for j, lb in enumerate((29.75, 30.25, 30.75)):
        ev.append((lb, 'label', {'j': j}))
    ev.append((32.0, 'snap', {}))
    ev.append((34.0, 'bright', {}))
    for sb in RUN_STEPS:
        ev.append((sb, 'run', {}))
    for sb in STEPS:
        ev.append((sb, 'step', {}))
    ev.append((52.0, 'blind', {}))
    for j, lb in enumerate((54.0, 55.0, 56.0)):
        ev.append((lb, 'label', {'j': j + 3}))
    for j in range(8):
        ev.append((56.0 + 0.25 * j, 'bloom_pop', {'j': j}))
    for sb in WALK_OUT + WALK_BACK + DARK_STEPS:
        ev.append((sb, 'walk', {}))
    ev.append((60.0, 'finale', {}))
    # the return
    ev.append((64.75, 'dive', {}))
    for b in (67.0, 69.0, 71.0):
        ev.append((b, 'clink', {'j': int(b)}))
    for (sb, who, text) in RSAYS:
        ev.append((sb, 'say', {'who': who, 'text': text}))
    for j, lb in enumerate(LAUGHS):
        ev.append((lb, 'laugh', {'j': j}))
    ev.append((70.0, 'doom', {}))
    for (sb, _, _) in STRIP3:
        ev.append((sb, 'sub_pop', {}))
    for j, lb in enumerate((73.0, 73.5)):
        ev.append((lb, 'label', {'j': j + 6}))
    ev.append((76.0, 'follow_pop', {}))
    ev.sort(key=lambda e: e[0])
    return ev


EVENTS = build_events()
