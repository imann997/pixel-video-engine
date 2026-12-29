"""Sound for "Why do onions make you cry?". The signature sound is the chop: a woody knock with a note in it and a wet crunch, so the knife can play the tune.
Later the falling tears take the same tune over as round drops.
0 chops | 6 taste | 8 tape back | 9 inside, thin | 18 pressure | 23.5 breath | 24 CHORUS 1, the burst | 32 the reaction, playful | 40 gas climbs | 44 eye | 49 alarm, build | 53.5 breath
54 CHORUS 2, the tears | 60 landing in major | 66 the visitor | 70 back to 0
  python onion_score.py onion.wav"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import tempo
BEATS = 100
tempo.set(BEATS)
import sound as Z
from onion import BEATS as SHORT, CUT, FAST, HACK, LAND_F, SLOW, SNAP, STEPS, THUDS

# The music below is written in story beats (see story() in onion.py). The film adds 4 beats after 28 and 4 more after 49:
_put, FORCE = Z.put, [None]


def off(b):
    if FORCE[0] == 'film':                                                   # b is already the time in the film
        return 0
    o = FORCE[0] if FORCE[0] is not None else 0 if b < 28 - 1e-6 else 4 if b < 49 - 1e-6 else 8 if b < 70 - 1e-6 else 24
    return o + 4 if b + o >= 78 - 1e-6 else o                                # the question at 78 is four beats longer than it was


def shifted(bus, b, s, vol=1.0, pan=0.0):
    _put(bus, b + off(b), s, vol, pan)


Z.put = shifted                                                              # the drums inside sound.py use it too
from sound import SR, hz, env, sine, tri, pulse, noise, lp1, hp1, bp, ding, whoosh, thump, kick, snare, hat, bass, crash, music, sfx, sig, modal

put = shifted
T = 3                                                                        # everything three semitones up: C minor, landing in C major
A_, F_, C_, G_, E_, AM = (57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62]), (52, [52, 56, 59]), (57, [57, 61, 64])
D_ = (50, [57, 62, 66])
CH = [(0, A_), (2, F_), (4, G_), (6, F_), (7, G_), (9, A_), (12, F_), (14, C_), (16, G_), (18, A_), (20, F_), (22, E_), (24, F_), (26, G_), (28, A_), (30, C_), (32, F_), (34, G_), (36, A_), (38, E_),
      (40, A_), (42, F_), (44, C_), (46, G_), (48, F_), (50, G_), (52, E_), (54, F_), (55, G_), (56, A_), (57, C_), (58, F_), (59, G_), (60, AM), (64, D_), (66, F_), (68, AM), (70, E_)]
RUNS = [54.5, 55.5, 56.5, 57.0, 57.75, 58.25]                                # the same moments as in onion.py
MEET = [28.5, 29.0, 29.25, 29.5, 29.625, 29.75, 29.875]                     # when gold and blue collide; from 30 on it all goes at once


def chord(b):
    return [c for x, c in CH if x <= b + 1e-9][-1]


_r = np.random.default_rng(9)


def crunch(L, dens, cut=3200):
    """many tiny snaps: wet cells giving way"""
    n = int(L * SR)
    x = np.zeros(n)
    for _ in range(int(dens * L)):
        i = int(_r.uniform(0, 1) * n)
        k = int(_r.uniform(0.002, 0.007) * SR)
        e = _r.uniform(-1, 1, k) * np.exp(-np.arange(k) / (k / 4)) * _r.uniform(0.3, 1)
        x[i:i + k] += e[:max(0, n - i)][:len(x[i:i + k])]
    return bp(x, cut) * 2.2


def chop(b, m, vol=0.3, pan=0.0, wet=1.0):
    """wooden board with a note: marimba-like partials that die at once, plus a crisp crunch"""
    m += T
    d = 0.30
    x = sine(hz(m), d) * env(int(d * SR), a=0.0008, d=0.075) + 0.42 * sine(hz(m) * 3.93, d) * env(int(d * SR), a=0.0004, d=0.018) + 0.16 * sine(hz(m) * 9.2, d) * env(int(d * SR), a=0.0004, d=0.006)
    x += 0.45 * sine(hz(m - 12) * 1.01, d, f_end=hz(m - 12)) * env(int(d * SR), a=0.001, d=0.040)
    k = lp1(noise(0.02), 4200) * env(int(0.02 * SR), a=0.0003, d=0.004)
    x[:len(k)] += k * 0.9
    put(sig, b, x, vol, pan)
    if wet:
        put(sig, b, crunch(0.07, 420) * env(int(0.07 * SR), a=0.001, d=0.03), vol * 0.85 * wet, pan)


def drip(b, m, vol=0.2, pan=0.0, d=0.22):
    """a round water drop with a note: glides up into it, a little ring after"""
    f = hz(m + T)
    t = np.arange(int(d * SR)) / SR
    fr = f * (1 - 0.30 * np.exp(-t / 0.018))
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(len(t), a=0.0015, d=0.070)
    x += 0.22 * np.sin(4 * np.pi * np.cumsum(fr) / SR) * env(len(t), a=0.001, d=0.025)
    put(sig, b, x, vol, pan)
    _put(sig, b + off(b) + 0.375, x, vol * 0.22, -pan)


def warm(b, tones, L, vol, cut=1800, a=0.03):
    d = L * tempo.SPB
    for m in tones:
        x = sum(pulse(hz(m + T) * k, d, 0.5) for k in (0.997, 1.003)) * 0.5
        put(music, b, lp1(x, cut) * env(len(x), a=a, d=d * 0.9, s=0.6, r=min(0.12, d / 4)), vol, pan=(m - 60) / 26)


def pluck(b, m, vol, cut=5000, pan=0.0):
    x = lp1(pulse(hz(m + T), 0.2, 0.25) * env(int(0.2 * SR), a=0.002, d=0.06), cut)
    put(music, b, x, vol, pan), _put(music, b + off(b) + 0.375, x, vol * 0.28, -pan)


def groove(b0, b1, level, run=True):
    for q in range(int(b0 * 4), int(b1 * 4)):
        b, s = q / 4, q % 8
        root, t = chord(b)
        if q % 2 == 0:
            hat(b, (0.022 if s % 4 else 0.034) * (0.6 + 0.6 * level))
        elif level > 0.85:
            hat(b, 0.012, -0.3)
        if level > 0.2 and s in ((0, 4) if level < 0.6 else (0, 3, 4, 6)):
            bass(b, root - 12 + T + (12 if s == 6 else 0), 0.22, 0.20 + 0.10 * level)
        if level > 0.4 and q % 4 == 0:
            kick(b, 0.20 + 0.18 * level)
        if level > 0.6 and s == 4:
            snare(b, 0.14 * level)
        if level > 0.3 and run:
            pluck(b, [t[0], t[1], t[2], t[0] + 12, t[2], t[1], t[0] + 12, t[2]][s] + 12, 0.045 * level, 1400 + 5200 * level, 0.45 if q % 2 else -0.45)


def riser(b0, b1, vol):
    d = (b1 - b0) * tempo.SPB
    u = np.linspace(0, 1, int(d * SR))
    x = lp1(noise(d + 0.01)[:len(u)], 400 * 22 ** u)
    put(music, b0, (x - lp1(x, 350)) * u ** 2, vol)


def saw_in(b0, b1, vol):
    """the blade going through: a crunch that thickens until the board"""
    d = (b1 - b0) * tempo.SPB
    x = crunch(d, 300, 2600)
    put(sig, b0, x * np.linspace(0.15, 1, len(x)) ** 1.5, vol)


def compose():
    # ---- 0-6 the knife plays: contacts on 1 and 4 are the big ones, quiet taps answer
    saw_in(0, 1, 0.55), saw_in(2.4, 4, 0.55)
    for b, m, v in ((0, 69, .26), (0.5, 72, .20), (1, 76, .42), (1.5, 72, .16), (2, 77, .24), (2.5, 76, .20), (3, 72, .24), (3.5, 74, .22), (4, 79, .42), (4.5, 76, .18), (5, 74, .22), (5.5, 71, .20)):
        chop(b, m, v, 0.2 * (-1) ** int(b * 2), 1.0 if b in (0, 1, 4) else 0.35)
    for b in (1, 4):
        put(sfx, b, thump(170, 70, 0.14), 0.45), put(sfx, b + 0.12, whoosh(0.30, 700, 3600), 0.10)
        put(sfx, b + 0.95, thump(210, 110, 0.09), 0.26), put(sfx, b + 0.95, lp1(noise(0.05), 1800) * env(int(0.05 * SR), a=0.001, d=0.012), 0.30)   # the slice lands
    warm(0, A_[1], 2, 0.046, 1500), warm(2, F_[1], 2, 0.050, 1700), warm(4, G_[1], 2, 0.052, 1900), groove(0, 6, 0.50), riser(4.4, 6, 0.22)
    put(sfx, 5.0, whoosh(0.5, 260, 5200), 0.26)
    # ---- 6-8 taste of the burst, 8-9 tape back
    put(sfx, 6, thump(150, 45, 0.35), 0.42), put(music, 6, crash(1.2), 0.08), put(sig, 6, crunch(0.35, 520) * env(int(0.35 * SR), a=0.001, d=0.12), 0.45)
    groove(6, 8, 0.95), warm(6, F_[1], 1, 0.058, 3400), warm(7, G_[1], 1, 0.058, 3400)
    for b, m in ((6, 81), (6.5, 84), (7, 83), (7.5, 86)):
        chop(b, m, 0.30, 0, 0.4)
    # ---- 9-18 inside: quiet and curious; gold is a bell, blue is a drop
    warm(9, A_[1], 3, 0.050, 900, 0.25), warm(12, F_[1], 2, 0.050, 1000, 0.1), warm(14, C_[1], 2, 0.050, 1100, 0.1), warm(16, G_[1], 2, 0.052, 1300, 0.1)
    groove(9, 14, 0.34), groove(14, 18, 0.48)
    for i, (b, m) in enumerate(((9.5, 76), (10, 72), (10.75, 69), (11.5, 72), (12, 77), (12.5, 72))):
        drip(b, m, 0.17, 0.4 * (-1) ** i)
    for i, (b, m) in enumerate(((13.5, 84), (14, 88), (14.5, 91), (15, 88))):
        put(sfx, b, ding(m + T, 0.5), 0.060, -0.3 + 0.2 * i), chop(b, m - 12, 0.12, 0, 0)
    for i, (b, m) in enumerate(((15.75, 79), (16, 83), (16.5, 86), (17, 83), (17.5, 79))):
        drip(b, m, 0.20, -0.3 + 0.15 * i)
    # ---- 18-23.5 the blade leans on it: a tone bends upwards, the skin creaks
    warm(18, A_[1], 2, 0.050, 1500), warm(20, F_[1], 2, 0.054, 1900), warm(22, E_[1] + [64], 1.5, 0.058, 2700)
    groove(18, 20, 0.58), groove(20, 22, 0.70), groove(22, 23.5, 0.84)
    put(sfx, 18.0, whoosh(0.9, 2600, 400), 0.16)
    for b, m in ((18, 69), (18.5, 72), (19, 76), (19.5, 72), (20, 77), (20.5, 81), (21, 77), (21.5, 81), (22, 80), (22.5, 83), (23, 88)):
        chop(b, m, 0.17 + 0.012 * (b - 18), 0.2 * (-1) ** int(b * 2), 0)
    d = 3.4 * tempo.SPB
    k = np.arange(int(d * SR)) / SR / d
    creak = sine(hz(52 + T), d, f_end=hz(64 + T))[:len(k)] * (0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(7 + 22 * k) / SR)) * k ** 1.4                 # stretched skin
    put(sfx, 20.1, lp1(creak, 2400), 0.17)
    riser(20.5, 23.5, 0.26)
    for i in range(12):
        snare(22 + i * 0.125, 0.018 + 0.007 * i)
    for b in (22.6, 22.95, 23.2, 23.35):
        put(sig, b, crunch(0.03, 700), 0.40, 0.2)
    put(sfx, 23.5, whoosh(0.24, 3000, 500), 0.12)                                                # a breath
    # ---- 24-32 chorus 1: it bursts
    put(music, 24, crash(2.4), 0.10), put(sfx, 24, thump(140, 45, 0.4), 0.44), put(sig, 24, crunch(0.6, 560) * env(int(0.6 * SR), a=0.001, d=0.20), 0.55), chop(24, 69, 0.42)
    groove(24, 28, 0.96), groove(28, 30, 0.62), groove(30, 32, 1.0)
    for b, c in ((24, F_), (26, G_), (28, A_), (30, C_)):
        warm(b, c[1] + [c[1][0] + 12], 2, 0.048, 3600 if b != 28 else 1700, 0.01)
    for b, m in ((24.5, 77), (25, 81), (25.5, 84), (26, 83), (26.5, 79), (27, 86), (27.5, 83), (28, 81), (30, 88), (30.5, 91), (31, 96), (31.5, 91)):
        chop(b, m, 0.27, 0.25 * (-1) ** int(b * 2), 0.30)
    for i in range(26):                                                      # flying juice
        drip(24.25 + i * 0.125 + (i > 12) * 0.5, [69, 72, 77, 81, 84, 89][i % 6] + (2 if i >= 14 else 0) * 0, 0.050, -0.7 + 0.055 * i, 0.10)
    for i, (b, m) in enumerate(zip(MEET, (76, 81, 84, 88, 91, 93, 96))):         # every collision: a pop with a bright bell in it, climbing
        chop(b, m, 0.30 + 0.015 * i, 0.35 * (-1) ** i, 0.7), put(sfx, b, ding(m + T + 12, 0.5), 0.050 + 0.004 * i, 0.35 * (-1) ** i)
        put(sfx, b, hp1(noise(0.22), 3800) * env(int(0.22 * SR), a=0.002, d=0.07), 0.10 + 0.01 * i, 0.35 * (-1) ** i)
    riser(28, 30, 0.24)
    put(music, 30, crash(2.2), 0.10), put(sfx, 30, thump(140, 48, 0.4), 0.42)                    # over the top
    for i in range(16):
        drip(30.0 + i * 0.125, [72, 76, 79, 84, 88, 91, 96, 91][i % 8], 0.085, -0.6 + 0.08 * i, 0.12)
    # film 28-32: the slow motion holds; the phrase again, lighter, the tune an octave down
    FORCE[0] = 4
    groove(24, 28, 0.70), warm(24, F_[1] + [65], 2, 0.050, 2100, 0.03), warm(26, G_[1] + [67], 2, 0.050, 2300, 0.03)
    for b, m in ((24, 77), (24.75, 72), (25.5, 69), (26, 71), (26.75, 74), (27.5, 79)):
        chop(b, m, 0.20, 0.2, 0.1)
    for i in range(12):
        drip(24.1 + 0.32 * i, [84, 81, 77, 89, 84, 81, 86, 83, 79, 91, 86, 83][i], 0.060, -0.6 + 0.1 * i, 0.12)
    FORCE[0] = 0                                                             # the counter runs up to 40 and stops with a bell
    for i in range(16):
        put(sfx, 25.6 + 2.0 * (1 - (1 - i / 16) ** (1 / 1.0)), modal([(1319 * 2 ** (i / 16), .006, 1), (1976 * 2 ** (i / 16), .004, .6)], exc_ms=.25), 0.16, 0.2 * (-1) ** i)
    put(sfx, 27.5, ding(83 + T, 0.7), 0.13), put(sfx, 27.5, ding(86 + T, 0.7), 0.09)
    FORCE[0] = None
    fizz = hp1(noise(3 * tempo.SPB), 3600)
    put(sfx, 30, fizz * env(len(fizz), a=0.02, d=0.75, r=0.2), 0.17), put(sfx, 30, whoosh(1.0, 400, 3600), 0.18)
    # ---- 32-40 the reaction: lighter, a little machine
    warm(32, F_[1], 2, 0.046, 1900), warm(34, G_[1], 2, 0.046, 2000), warm(36, A_[1], 2, 0.048, 2200), warm(38, E_[1], 2, 0.052, 2500)
    groove(32, 36, 0.62), groove(36, 40, 0.78)
    clack = modal([(880, .035, .28), (1319, .020, 1.0), (1976, .014, .75), (2960, .009, .55)], exc_ms=.25)
    put(sfx, 32, whoosh(0.55, 900, 2600), 0.12)
    for b in (33.1, 36.8):
        put(sfx, b, clack, 0.30, -0.15 if b < 35 else 0.2), put(sfx, b, thump(160, 90, 0.10), 0.30)          # the mouth shuts
    put(sig, 34.1, crunch(0.08, 700), 0.70), chop(34, 83, 0.34)
    for i, (b, m) in enumerate(((32.5, 77), (33, 81), (33.5, 77), (34.5, 86), (35, 83), (35.5, 79), (36, 76), (36.5, 81), (37, 84), (37.5, 81))):
        (chop if i % 2 else drip)(b, m, 0.20, 0.3 * (-1) ** i)
    slide = sine(hz(74 + T), 1.25, f_end=hz(81 + T)) * (1 + 0.5 * np.sin(2 * np.pi * 17 * np.arange(int(1.25 * SR)) / SR)) * env(int(1.25 * SR), a=0.03, d=1.4, r=0.1)
    put(sfx, 34.15, lp1(slide, 3500), 0.045)                                                      # the bristling piece in flight
    for i, m in enumerate((80, 83, 88, 92)):
        put(sfx, 37.75 + i * 0.125, ding(m + T, 0.6), 0.075, -0.3 + 0.2 * i)
    puff = whoosh(1.1, 500, 3800)
    put(sfx, 37.7, puff, 0.20)
    for i, (b, m) in enumerate(((38.25, 88), (38.5, 92), (39, 95), (39.5, 92))):
        drip(b, m, 0.13, 0.4 * (-1) ** i)
    # ---- 40-49 it drifts up: airy, half the drums
    for b, c in ((40, A_), (42, F_), (44, C_), (46, G_)):
        warm(b, c[1] + [c[1][1] + 12], 2, 0.050, 1500 + 120 * (b - 40), 0.08)
    warm(48, F_[1], 1, 0.052, 2300), groove(40, 44, 0.42), groove(44, 49, 0.60)
    put(sfx, 40, whoosh(1.9, 240, 2400), 0.17), put(sfx, 47.7, whoosh(0.65, 260, 5200), 0.24)
    for i, (b, m) in enumerate(((40, 69), (40.5, 72), (41, 76), (41.5, 79), (42, 81), (42.5, 84), (43, 89), (43.5, 84), (44, 88), (44.5, 84), (45, 79), (46, 83), (46.5, 86), (47, 83), (48, 81), (48.5, 84))):
        drip(b, m, 0.17, -0.4 + 0.05 * i)
    for b in (45.7,):                                                       # a blink
        put(sfx, b, lp1(noise(0.05), 1500) * env(int(0.05 * SR), a=0.004, d=0.015), 0.34)
    # ---- 49-53.5 the alarm: every drop that lands is a note, the pulses run faster and faster
    warm(49, F_[1], 1, 0.052, 1700), warm(50, G_[1], 2, 0.054, 2100), warm(52, E_[1] + [64], 1.5, 0.058, 3000)
    groove(49, 50, 0.60), groove(50, 52, 0.74), groove(52, 53.5, 0.90)
    FORCE[0] = 8                                                             # film 53-57: the first drops land, still calm
    groove(45, 49, 0.55), warm(45, C_[1], 1, 0.048, 1500), warm(46, G_[1], 2, 0.050, 1700), warm(48, F_[1], 1, 0.050, 1800)
    for i, t in enumerate(LAND_F):
        c = chord(t - 8)[1]
        drip(t - 8, c[i % 3] + 12 + 12 * (i % 2), 0.21, 0.5 * (-1) ** i)
    FORCE[0] = None
    b, i = 49.75, 0
    while b < 53.45:                                                         # the alarm signal
        m = chord(b)[1][2] + 12
        x = sine(hz(m + T), 0.07) * env(int(0.07 * SR), a=0.002, d=0.03) + 0.3 * pulse(hz(m + T), 0.07, 0.25) * env(int(0.07 * SR), a=0.002, d=0.02)
        put(sfx, b, lp1(x, 4500), 0.075 + 0.006 * i, 0.3 * (-1) ** i)
        b += 0.25 if b < 52 else 0.125
        i += 1
    riser(50, 53.5, 0.28)
    for i in range(12):
        snare(52 + i * 0.125, 0.020 + 0.007 * i)
    put(sfx, 53.5, whoosh(0.24, 3000, 500), 0.12)
    # ---- 54-60 chorus 2: the same tune, now sung by water and wood together, one octave richer
    put(music, 54, crash(2.6), 0.11), put(sfx, 54, thump(140, 45, 0.4), 0.42), groove(54, 60, 1.0)
    for b, c in ((54, F_), (55, G_), (56, A_), (57, C_), (58, F_), (59, G_)):
        warm(b, c[1] + [c[1][0] + 12, c[1][2] + 12], 1, 0.054, 4200, 0.01)
    for i, (b, m) in enumerate(((54, 77), (54.5, 84), (55, 83), (55.5, 86), (56, 88), (56.5, 93), (57, 91), (57.5, 88), (57.75, 84), (58, 89), (58.25, 93), (58.75, 89), (59, 86), (59.5, 91))):
        drip(b, m, 0.34 if b in RUNS else 0.27, 0.35 * (-1) ** i, 0.30), chop(b, m - 12, 0.20, -0.2 * (-1) ** i, 0)
    # ---- 60-70 landing in major. The drop hits the board on 61
    fall = sine(hz(93 + T), 0.48, f_end=hz(73 + T)) * env(int(0.48 * SR), a=0.02, d=0.6, r=0.05)
    put(sfx, 60, fall, 0.045)
    warm(60, AM[1] + [69, 73], 4, 0.050, 2700, 0.01), put(music, 60, crash(2.6), 0.06), warm(64, D_[1] + [69], 2, 0.048, 2300, 0.02), warm(66, F_[1] + [65], 2, 0.048, 2100, 0.02), warm(68, E_[1] + [64, 68], 2, 0.056, 2600, 0.02)            # not home yet: the chord asks
    riser(68.4, 70, 0.20)
    groove(60, 66, 0.56), groove(66, 70, 0.46)
    drip(61, 85, 0.40, 0, 0.4), put(sfx, 61, lp1(noise(0.12), 3500) * env(int(0.12 * SR), a=0.001, d=0.03), 0.30)
    for i, m in enumerate((88, 93, 97)):
        drip(61.25 + i * 0.125, m, 0.09, -0.4 + 0.4 * i, 0.12)
    for i, (b, m) in enumerate(((62, 81), (62.5, 85), (63, 88), (64, 86), (64.5, 81), (65, 78))):
        put(sfx, b, ding(m + T, 0.6), 0.058, -0.3 + 0.12 * i), chop(b, m - 12, 0.15, 0.2, 0)
    for i in range(9):                                                       # small feet
        put(sfx, 63.25 + i * 0.25, modal([(1319, .006, 1), (1976, .004, .6)], exc_ms=.3), 0.12 + 0.01 * i, 0.6 - 0.07 * i)
    put(sfx, 65.6, whoosh(0.18, 500, 1800), 0.10)
    put(sig, 66, crunch(0.10, 700), 0.75, 0.1), put(sfx, 66.0, thump(260, 150, 0.08), 0.25)                                        # chomp
    put(sfx, 66.25, sine(hz(77 + T), 0.26, f_end=hz(91 + T)) * env(int(0.26 * SR), a=0.01, d=0.14), 0.15, 0.1)                     # "oh!"
    wail = sine(hz(88 + T), 0.62, f_end=hz(81 + T)) * (1 + 0.45 * np.sin(2 * np.pi * 9 * np.arange(int(0.62 * SR)) / SR)) * env(int(0.62 * SR), a=0.03, d=0.5, r=0.15)
    put(sfx, 67.0, lp1(wail, 3000), 0.075, 0.15)
    for i in range(20):
        put(sfx, 67.4 + i * 0.125, modal([(1319, .006, 1), (1976, .004, .6)], exc_ms=.3), 0.14 * (1 - i / 26), 0.1 + 0.035 * i)
    for i, (b, m) in enumerate(((66.5, 81), (67, 84), (67.5, 81), (68, 83), (68.5, 80), (69, 86), (69.5, 88))):
        drip(b, m, 0.15, 0.3 * (-1) ** i)
    # ---- 70-72 the knife comes back with a question
    warm(70, E_[1], 2, 0.050, 1700), groove(70, 72, 0.44), put(sfx, 70.6, whoosh(0.5, 2600, 700), 0.10), saw_in(71.65, 72, 0.16)
    for b, m in ((70, 68), (70.5, 71), (71, 76), (71.5, 80)):
        chop(b, m, 0.21, 0.2 * (-1) ** int(b * 2), 0.2)


def sniff(b, vol, pan=0.0, twice=True):
    """a wet little sniffle: air pulled in through the nose, up in pitch"""
    for k, (at, d, v) in enumerate(((0, 0.13, 1.0), (0.42, 0.10, 0.7))[:2 if twice else 1]):
        n = int(d * SR)
        u = np.linspace(0, 1, n)
        x = bp(noise(d + 0.01)[:n], 1500 + 1900 * u) * np.sin(np.pi * u ** 0.7) ** 1.3 * (1 + 0.35 * np.sin(2 * np.pi * 38 * u * d))
        put(sfx, b + at, x, vol * v * 2.2, pan)


def gasp(b, vol, pan=0.0):
    n = int(0.22 * SR)
    u = np.linspace(0, 1, n)
    put(sfx, b, bp(noise(0.23)[:n], 900 + 1500 * u) * np.sin(np.pi * u ** 0.55) ** 1.6, vol * 1.8, pan)


def slurp(b, up=True, vol=0.13):
    """his hair: sucked up with a rising gulp and a pop, or falling back with a soft plop"""
    d = 0.40 if up else 0.28
    t = np.arange(int(d * SR)) / SR
    k = t / d
    fr = (190 * (1180 / 190) ** k if up else 860 * (190 / 860) ** k) * (1 + 0.03 * np.sin(2 * np.pi * 23 * t))
    x = (np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(fr) / SR)) * np.sin(np.pi * k ** 0.6) ** 0.7
    put(sfx, b, x, vol), put(sfx, b, bp(noise(d + 0.01)[:len(t)], 700 + 2300 * (k if up else 1 - k)) * np.sin(np.pi * k), vol * 0.9)
    put(sfx, b + d * 2, thump(620 if up else 210, 230 if up else 85, 0.10), vol * 2.4)


def ride():
    """the person, the step bar, the trick. All in film beats"""
    FORCE[0] = 0
    gasp(1.35, 0.09), slurp(1.5), sniff(2.7, 0.13), sniff(4.7, 0.12)
    put(sfx, 6, ding(76 + T, 0.4), 0.07), put(sfx, 6.5, ding(83 + T, 0.5), 0.09)                      # six steps, one trick
    gasp(45.75, 0.12), put(sfx, 46.85, whoosh(0.6, 260, 5200), 0.22)                                  # the gas is there, and into the eye
    sniff(68.7, 0.13), sniff(70.4, 0.12), sniff(72.4, 0.08, 0, False)
    for i, b in enumerate(THUDS):
        put(sfx, b, thump(120, 42, 0.35), 0.20 + 0.06 * i)
    for i, (_, t1) in enumerate(STEPS):                                      # each finished step is one note higher: the ear knows there is more
        m = [76, 79, 81, 84, 86, 88][i]
        put(sfx, t1, ding(m + T, 0.8), 0.085, 0.2), put(sfx, t1 + 0.125, ding(m + T + 12, 0.5), 0.035, 0.3)
    # ---- 78-85 "like you!" - "so how do you stop it?". Open chords, a clock, and a climb: it must lean forward
    FORCE[0] = 'film'
    put(sfx, 78, thump(150, 55, 0.3), 0.46), put(music, 78, crash(1.6), 0.07), chop(78, 68, 0.40, 0, 0), chop(78, 74, 0.30, 0, 0)
    warm(78, F_[1] + [65], 3, 0.050, 1900, 0.02), warm(81, G_[1] + [67], 2, 0.052, 2300, 0.02), warm(83, E_[1] + [64, 68], 2, 0.058, 3000, 0.02)
    gasp(78.75, 0.12), sniff(79.6, 0.11), sniff(82.4, 0.09, 0, False)
    for i in range(14):                                                      # tick, tock, faster and louder at the end
        hat(78 + i * 0.5, 0.030 + 0.0025 * i)
        if i >= 6:
            put(sfx, 78 + i * 0.5, ding((88 if i % 2 else 83) + T, 0.25), 0.030 + 0.004 * (i - 6))
    for b in range(79, 85):
        kick(b, 0.20 + 0.035 * (b - 79))
    for i, m in enumerate((67, 71, 74, 76, 80, 83, 86, 88)):
        chop(83 + i * 0.25, m, 0.12 + 0.028 * i, 0, 0)
    riser(82.8, 85, 0.22)
    FORCE[0] = 0
    # ---- 81-87 badly: minor, hectic, wet
    FORCE[0] = 63
    groove(18, 24, 0.95), warm(18, A_[1], 2, 0.054, 2600, 0.01), warm(20, F_[1], 2, 0.054, 2800, 0.01), warm(22, E_[1] + [64], 2, 0.056, 3000, 0.01)
    FORCE[0] = 0
    put(music, 81, crash(1.4), 0.07)
    for i, b in enumerate(FAST):
        put(sig, b - 0.35, crunch(0.24, 620, 2100), 0.80, 0.1), chop(b, [69, 72, 69, 68, 71][i], 0.44, 0, 1.0), put(sfx, b, thump(170, 62, 0.16), 0.46)
        for j in range(5):
            drip(b + 0.10 + j * 0.09, [81, 84, 77, 86, 79][(i + j) % 5], 0.055, -0.7 + 0.33 * j, 0.1)
    for b in (83.3, 84.5, 85.6):
        sniff(b, 0.17)
    put(sfx, 86.7, whoosh(0.30, 700, 4200), 0.26)
    # ---- 87-94 well: major, half the drums, one long clean slice
    FORCE[0] = 27
    groove(60, 67, 0.50), warm(60, AM[1] + [69, 73], 4, 0.052, 2600, 0.03), warm(64, D_[1] + [69], 2, 0.050, 2400, 0.03), warm(66, AM[1] + [69, 73], 1.5, 0.052, 2700, 0.03)
    FORCE[0] = 0
    put(music, 87, crash(2.0), 0.05)
    x = bp(noise(2.2), 3400) * np.linspace(0.3, 1, int(2.2 * SR)) ** 1.2 * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * np.arange(int(2.2 * SR)) / SR))
    put(sig, 87.2, x, 0.075)                                                    # steel gliding through
    for i, (b, m) in enumerate(((87, 81), (88, 85), (89, 88), (90, 85), (90.5, 93), (91.5, 86), (92.5, 90), (93, 88))):
        drip(b, m, 0.24 if b != SLOW else 0.34, 0.3 * (-1) ** i, 0.34)
    chop(SLOW, 81, 0.30, 0, 0.3), put(sfx, SLOW, thump(170, 70, 0.14), 0.30)
    slurp(94.15, False, 0.12), put(sfx, SNAP, thump(700, 260, 0.09), 0.34)                       # ! ... and the mop comes down
    for i, m in enumerate((85, 88, 93, 97)):
        put(sfx, SNAP + i * 0.125, ding(m + T, 0.7), 0.055, -0.3 + 0.2 * i)
    FORCE[0] = None


def head():
    """0..8 of the film: full force from the first frame, then the accusation"""
    FORCE[0] = 'film'
    groove(0, 4.5, 0.95), warm(0, A_[1], 2, 0.056, 3000, 0.01), warm(2, F_[1], 2.5, 0.056, 3200, 0.01), put(music, 0, crash(1.8), 0.09)
    for i, b in enumerate(HACK):
        put(sig, b - 0.35 if b else 0, crunch(0.24, 620, 2100), 0.80, 0.1), chop(b, [69, 76, 72, 77, 81][i], 0.46, 0, 1.0), put(sfx, b, thump(170, 62, 0.16), 0.46), put(sfx, b + 0.05, whoosh(0.30, 700, 4200), 0.13)
        for j in range(5):
            drip(b + 0.10 + j * 0.09, [81, 84, 77, 86, 79][(i + j) % 5], 0.055, -0.7 + 0.33 * j, 0.1)
        chop(b + 0.5, [72, 76, 74, 79][i % 4], 0.16, 0.2, 0.3)
    slurp(0.42), sniff(2.6, 0.12), sniff(5.4, 0.12)
    put(sfx, 4.6, thump(120, 48, 0.3), 0.40)                                 # and stop
    warm(4.6, E_[1] + [64], 3.3, 0.052, 1900, 0.02)
    for i in range(6):
        hat(5 + i * 0.5, 0.028), chop(5 + i * 0.5, [64, 68, 71, 68, 71, 76][i], 0.12 + 0.02 * i, 0.2 * (-1) ** i, 0)
    riser(6.4, 8, 0.24), put(sfx, 7.0, whoosh(0.5, 260, 5200), 0.26)


def tail():
    """81..83: the mop falls back, one bar of home, and a breath in before it starts again"""
    FORCE[0] = 'film'
    slurp(81.12, False, 0.12), warm(81, E_[1] + [64], 2, 0.050, 1900, 0.02), groove(81, 82.5, 0.5), riser(81.6, 83, 0.24)
    for i, m in enumerate((68, 71, 76)):
        chop(81 + i * 0.5, m, 0.2, 0, 0.3)
    gasp(82.55, 0.12), put(sig, 82.65, crunch(0.24, 620, 2100), 0.7, 0.1)


if __name__ == '__main__':
    compose()                                                                # the long version, 100 beats
    ride()
    long_cut = [bus.copy() for bus in (music, sfx, sig)]
    for bus in (music, sfx, sig):
        bus[:] = 0
    k = int(0.030 * SR)
    for old, bus in zip(long_cut, (music, sfx, sig)):                        # cut on the beat, the same list as the picture
        for n, a, b in CUT:
            x = old[Z.bs(a):min(len(old), Z.bs(b) + k)].copy()
            x[:192] *= np.linspace(0, 1, 192)[:, None]
            x[-k:] *= np.linspace(1, 0, k)[:, None]
            bus[Z.bs(n):Z.bs(n) + len(x)] += x
    head(), tail()
    Z.N = Z.bs(SHORT)
    for name in ('music', 'sfx', 'sig'):
        setattr(Z, name, getattr(Z, name)[:Z.N])
    Z.master(sys.argv[1], sections=[(0, 4.6, 'HOOK'), (4.6, 8, 'accused'), (8, 16, 'cells'), (16, 19, 'pressure'), (19, 23, 'BURST'), (23, 28, 'REACT'), (28, 34, 'gas'), (34, 42, 'eye'), (42, 50, 'alarm'), (50, 55, 'TEARS'), (55, 64, 'reason'), (64, 68, 'like you'), (68, 74, 'BAD'), (74, 81, 'GOOD'), (81, 83, 'again')],
             gain=[(0, .98), (4.5, .98), (4.8, .92), (8, 1.0), (16, .94), (19, .95), (23, .88), (28, .92), (31, 1.0), (42, .98), (49.4, .98), (50, 1.06), (54.8, 1.06), (55.5, 1.0), (64, 1.0), (68, .94), (73.9, .94), (74, 1.05), (81, 1.0), (83, .95)],
             breathe=[(0, 4), (19, 23), (23, 26), (50, 55), (68, 74)], sig_gain=1.2)
