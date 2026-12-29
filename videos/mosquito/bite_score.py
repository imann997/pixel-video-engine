"""Soundtrack. The tune is played by the mosquito: her wings really beat 400-600 times a second, which is A4 to D5.
Teaser 5-8, tape rewind 8-9, verses grow 9-36, first chorus 36-44, she leaves 44-48, build 48-52, last chorus 52-66 (scratching = the
percussion), warm landing 66, she comes back 70 and the loop closes."""
import os, sys, wave, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BEATS, SPB = 72, 0.5
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
import tempo
tempo.set(BEATS)
import sound as Z
from sound import SR, N, bs, hz, put, env, sine, tri, pulse, noise, lp1, hp1, bp, mix, delay, blip, ding, whoosh, thump, kick, snare, hat, bass, pad, crash, music, sfx, sig, t_arr

A_, F_, G_, C_, E_, AM = (57, [57, 60, 64]), (53, [53, 57, 60]), (55, [55, 59, 62]), (60, [55, 60, 64]), (52, [52, 56, 59]), (57, [57, 61, 64])
CH = [(0, A_), (2, F_), (4, E_), (5, F_), (6, G_), (7, A_), (8, None), (9, A_), (12, F_), (14, A_), (18, F_), (20, A_), (22, C_), (24, F_), (26, E_), (28, A_), (30, C_),
      (32, F_), (34, G_), (36, F_), (38, G_), (40, A_), (42, C_), (44, F_), (46, A_), (48, F_), (50, E_), (52, F_), (54, G_), (56, A_), (58, C_), (60, F_), (62, G_), (64, E_),
      (66, AM), (70, E_)]


def chord(b):
    return [c for (x, c) in CH if x <= b + 1e-9][-1]


def whine(pts, vol, pan=0.0, breath=0.12, bus=None):
    """the wings: pts = [(beat, midi, loudness)], gliding between them like a real fly-by"""
    b0, b1 = pts[0][0], pts[-1][0]
    n = int((b1 - b0) * SPB * SR)
    t = np.arange(n) / SR
    B = b0 + t / SPB
    m = np.interp(B, [p[0] for p in pts], [p[1] for p in pts])
    v = np.interp(B, [p[0] for p in pts], [p[2] for p in pts])
    k = int(0.012 * SR)
    m = np.convolve(np.pad(m, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    m = m + 0.13 * np.sin(2 * np.pi * 6.1 * t) + 0.05 * np.sin(2 * np.pi * 13.7 * t)
    ph = 2 * np.pi * np.cumsum(hz(m)) / SR
    x = sum(a * np.sin(h * ph + 0.7 * h) for h, a in ((1, 1.0), (2, 0.62), (3, 0.40), (4, 0.20), (5, 0.13), (6, 0.07), (7, 0.05)))
    x = x * (1 + 0.10 * np.sin(2 * np.pi * 27 * t)) + breath * hp1(noise(n / SR + 0.01)[:n], 2500) * (0.5 + 0.5 * np.sin(ph))
    f = int(0.012 * SR)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    put(sig if bus is None else bus, b0, x * v, vol, pan=pan)


def tune(notes, vol, pan=0.0):
    """a melody on the wings: [(beat, midi, length)] with short glides between notes"""
    for i, (b, m, L_) in enumerate(notes):
        prev = notes[i - 1][1] if i and abs(notes[i - 1][0] + notes[i - 1][2] - b) < 0.3 else m - 1.5
        whine([(b, prev, 0.4), (b + 0.09, m, 1.0), (b + L_ * 0.6, m, 0.85), (b + L_, m, 0.15)], vol, pan)


def pluck(b, m, vol, dur=0.22, duty=0.25, pan=0.0, cut=5000):
    x = lp1(pulse(hz(m), dur, duty) * env(int(dur * SR), a=0.002, d=dur / 3), cut)
    put(music, b, x, vol, pan=pan)
    put(music, b + 0.375, x, vol * 0.28, pan=-pan)


def warm(b, tones, L_, vol, a=0.05, cut=1800):
    d = L_ * SPB
    for m in tones:
        x = sum(pulse(hz(m) * k, d, 0.5) for k in (0.997, 1.003)) * 0.5
        x = lp1(x, cut) * env(len(x), a=a, d=d * 0.9, s=0.55, r=min(0.12, d / 4))
        put(music, b, x, vol, pan=(m - 60) / 26)


def drop_(b, m, vol=0.2, pan=0.0):
    """a drop of spit: a round falling-rising bloop in key"""
    x = sine(hz(m), 0.13, f_end=hz(m + 7)) * env(int(0.13 * SR), a=0.002, d=0.04)
    put(sfx, b, x, vol, pan=pan)


def rasp(b, L_, f, vol, pan=0.0):
    """one stroke of a tiny saw: teeth clicking past"""
    n = int(L_ * SPB * SR)
    t = np.arange(n) / SR
    teeth = np.maximum(0, np.sin(2 * np.pi * 92 * t)) ** 6
    x = (bp(noise(n / SR + 0.01)[:n], f) * 2.2 + 0.3 * np.sin(2 * np.pi * f * 0.5 * t)) * teeth * np.sin(np.pi * np.linspace(0, 1, n)) ** 0.7
    put(sfx, b, x, vol, pan=pan)


def slurp(b, L_, vol):
    n = int(L_ * SPB * SR)
    t = np.arange(n) / SR
    u = np.linspace(0, 1, n)
    f = 260 * 2 ** (1.3 * u + 0.16 * np.sin(2 * np.pi * 19 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 19 * t))) * np.sin(np.pi * u) ** 0.8
    put(sfx, b, lp1(x, 2600) + 0.25 * whoosh(n / SR + 0.001, 500, 2600)[:n], vol)


def scratch(b, vol, up=True):
    """fingernail stroke, played like a record scratch"""
    n = int(0.42 * SPB * SR)
    u = np.linspace(0, 1, n)
    sp = np.sin(np.pi * u) ** 0.8
    x = noise(n / SR + 0.01)[:n]
    y = lp1(x, 700 + 4200 * sp * (1.0 if up else 0.7))
    y = y - lp1(y, 500 + 1500 * sp)
    t = np.arange(n) / SR
    y = y * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * np.cumsum(60 + 170 * sp) / SR)))
    put(sfx, b, y * sp * 2.6, vol, pan=-0.35 if up else 0.35)


def pop_burst(b, i):
    """a guard cell bursting: soft pop, then a sprinkle of notes from the chord"""
    r = np.random.default_rng(i)
    put(sfx, b, thump(190, 70, 0.14), 0.34)
    put(sfx, b, lp1(noise(0.05), 3500) * env(int(0.05 * SR), a=0.001, d=0.012), 0.30)
    tones = [m + 24 for m in chord(b)[1]] + [m + 36 for m in chord(b)[1]]
    for j in range(9):
        put(sfx, b + 0.06 + j * 0.09 + r.uniform(0, 0.03), ding(int(r.choice(tones)), 0.22), 0.055 * 0.9 ** j, pan=float(r.uniform(-0.8, 0.8)))


def groove(b0, b1, k=1.0, four=False, arp=1.0, hats=1.0, sn=1.0, bs_=1.0, cut=5000):
    for q in range(int(b0 * 4), int(b1 * 4)):
        b = q / 4
        root, tones = chord(b)
        s = q % 16
        if k and ((four and q % 4 == 0) or (not four and s in (0, 6, 8))):
            kick(b, 0.40 * k)
        if sn and q % 8 == 4:
            snare(b, 0.17 * sn)
        if hats and q % 2 == 0:
            hat(b + 0.0, 0.035 * hats * (1.5 if q % 4 == 2 else 0.8))
        if bs_ and s % 8 in (0, 3, 4, 6):
            bass(b, root - 12 + (12 if s % 8 == 6 else 0), 0.21, 0.30 * bs_)
        if arp:
            seq = [tones[0], tones[1], tones[2], tones[0] + 12, tones[2], tones[1], tones[0] + 12, tones[2]]
            pluck(b, seq[q % 8] + 12, 0.050 * arp, 0.16, 0.25, pan=0.45 if q % 2 else -0.45, cut=cut)


def riser(b0, b1, vol):
    d = (b1 - b0) * SPB
    n = int(d * SR)
    u = np.linspace(0, 1, n)
    x = lp1(noise(d + 0.01)[:n], 400 * (9000 / 400) ** u)
    put(music, b0, (x - lp1(x, 350)) * u ** 2, vol)


def compose():
    # ---- 0-5: she arrives ----
    whine([(0, 69, 0.75), (0.6, 70.2, 0.9), (1.1, 71, 1.0), (1.5, 73, 0.95), (1.88, 66, 0.35), (1.95, 64, 0.0)], 0.13, 0.05)
    warm(0, A_[1], 2, 0.055, a=0.02)
    warm(2, F_[1], 2, 0.055)
    for i, m in enumerate((69, 76, 72, 76, 69, 77, 72, 81)):
        pluck(i * 0.5, m, 0.06, 0.25, pan=-0.3 + 0.08 * i)
    for b in (0, 1, 2, 3):
        bass(b, chord(b)[0] - 12, 0.4, 0.26)
        hat(b + 0.5, 0.04)
    put(sfx, 1.95, thump(150, 70, 0.1), 0.22)             # feet on skin
    for i in range(3):
        put(sfx, 1.95 + i * 0.09, blip(88 - i * 3, 0.03, 0.5), 0.06, pan=0.3 - 0.3 * i)
    rasp(2.6, 1.2, 1500, 0.05)
    warm(4, [52, 56, 59, 64], 1, 0.06)
    riser(3, 5, 0.22)
    put(sfx, 4.1, whoosh(0.45, 250, 5000), 0.22)
    # ---- 5-8: teaser of the chorus, then the tape runs back ----
    put(music, 5, crash(1.4), 0.09)
    warm(5, F_[1], 1, 0.07, 0.01, 3200), warm(6, G_[1], 1, 0.07, 0.01, 3200), warm(7, A_[1], 1, 0.07, 0.01, 3200)
    groove(5, 8, 1, True, 1.2, 1, 1, 1.1, 7000)
    tune([(5, 69, 0.5), (5.5, 72, 0.5), (6, 71, 0.5), (6.5, 74, 0.5), (7, 72, 0.95)], 0.12)
    slurp(5.5, 0.4, 0.13), slurp(6.5, 0.4, 0.13), slurp(7.5, 0.4, 0.13)
    # ---- 9-14: the cover touches down ----
    warm(9, A_[1], 3, 0.050, 0.3, 900), warm(12, F_[1], 2, 0.055, 0.2, 1100)
    for b in range(9, 14):
        bass(b, chord(b)[0] - 12, 0.42, 0.24)
        kick(b, 0.16)
        hat(b + 0.5, 0.025)
    for i, m in enumerate((69, 72, 76, 69, 72, 77, 69, 72, 77, 81)):
        pluck(9 + i * 0.5, m, 0.045, 0.2, cut=2600, pan=0.3 * (-1) ** i)
    put(sfx, 10.5, thump(120, 45, 0.22), 0.40)
    for i, m in enumerate((64, 69, 72)):
        put(sfx, 11 + 0.12 * i, blip(m + 12, 0.05, 0.5), 0.08)
    put(sfx, 13.3, whoosh(0.36, 250, 5000), 0.2)
    # ---- 14-20: six tools, each with its own sound ----
    put(sfx, 14, thump(110, 50, 0.2), 0.3)
    warm(14, A_[1], 4, 0.05, 0.05, 1500), warm(18, F_[1], 2, 0.055, 0.05, 1900)
    put(sfx, 14.15, ding(69, 0.5), 0.10)
    for i, m in enumerate((69, 72, 76, 81, 84, 88)):      # one note becomes six
        put(sfx, 15 + i * 0.11, ding(m, 0.6), 0.11, pan=-0.6 + 0.24 * i)
    for b in range(14, 20):
        bass(b, chord(b)[0] - 12, 0.42, 0.26), kick(b, 0.24)
        hat(b + 0.5, 0.035), hat(b + 0.75, 0.02)
        if b >= 16:
            snare(b + 0.5, 0.07) if b % 2 else None
    for i in range(4):
        rasp(16 + i * 0.25, 0.23, 2100 if i % 2 else 1600, 0.30, pan=-0.6 if i % 2 else 0.6)
    for i, p in enumerate((-0.5, 0.5)):                   # stretching apart
        put(sfx, 17 + i * 0.25, tri(hz(57 + 7 * i), 0.3, slide=0.6) * env(int(0.3 * SR), a=0.02, d=0.1) + 0.3 * whoosh(0.3, 300, 1500), 0.20, pan=p)
    drop_(18, 81, 0.24), drop_(18.5, 84, 0.24), drop_(18.25, 77, 0.12)
    slurp(19, 0.6, 0.24)
    for i, m in enumerate((88, 84, 81, 76, 72, 69)):
        put(sfx, 19.5 + i * 0.07, ding(m, 0.2), 0.07, pan=0.6 - 0.24 * i)
    put(sfx, 19.95, thump(200, 60, 0.12), 0.35)
    # ---- 20-28: sawing, hunting ----
    warm(20, A_[1], 2, 0.05, 0.02, 1700), warm(22, C_[1], 2, 0.05, 0.02, 1900), warm(24, F_[1], 2, 0.055, 0.02, 2100), warm(26, E_[1], 2, 0.06, 0.02, 2500)
    groove(20, 28, 0.75, False, 0.7, 0.6, 0.55, 0.95, 2600)
    for i in range(28):                                   # the saw keeps time instead of a shaker
        rasp(21 + i * 0.125, 0.12, 1900 if i % 2 else 1500, 0.17 * (1.25 if i % 4 == 0 else 0.8) * (1 if i < 24 else 0.5), pan=0.3 * (-1) ** i)
    put(sfx, 20.95, lp1(noise(0.06), 2500) * env(int(0.06 * SR), a=0.001, d=0.015), 0.5)
    for b, m in ((24.0, 65), (25.0, 69), (26.1, 68)):     # each reach, then a dull miss
        put(sfx, b, tri(hz(m), 0.36, slide=0.35) * env(int(0.36 * SR), a=0.02, d=0.16), 0.13)
    for b in (24.8, 25.8, 26.9):
        put(sfx, b, mix(thump(150, 80, 0.1), blip(57, 0.08, 0.5) * 0.35), 0.32)
        drop_(b + 0.12, 77, 0.13), drop_(b + 0.25, 81, 0.09)
    riser(26, 28, 0.20)
    # ---- 28-36: hit! platelets, spit ----
    put(sfx, 28, mix(thump(170, 42, 0.4), lp1(noise(0.05), 4000) * env(int(0.05 * SR), a=0.001, d=0.012)), 0.60)
    put(music, 28, crash(1.8), 0.07)
    for b0, c in ((28, A_), (30, C_), (32, F_), (34, G_)):
        warm(b0, c[1] + [c[1][0] + 12], 2, 0.050, 0.02, 2300)
    groove(28, 36, 0, False, 0.8, 0.8, 0.7, 1.0, 3300)
    for b in range(28, 36):                               # heartbeat: lub-dub
        kick(b, 0.42), kick(b + 0.33, 0.20)
    for i in range(14):
        put(sfx, 28.75 + i * 0.25, ding([69, 72, 74, 76, 79, 81, 84][i % 7] + 12, 0.18), 0.075, pan=-0.7 + 0.1 * i)
    for i in range(8):
        drop_(32 + i * 0.5, [77, 84, 81, 89, 79, 86, 83, 91][i], 0.17, pan=0.3 * (-1) ** i)
    for i in range(12):                                   # they let go: the same bells falling away
        put(sfx, 32.75 + i * 0.25, ding([96, 93, 91, 88, 86, 84, 81, 79, 76, 74, 72, 69][i], 0.2), 0.05, pan=-0.2 + 0.09 * i)
    for i in range(8):
        snare(34 + i * 0.25, 0.03 + 0.012 * i)
    riser(34, 36, 0.22)
    # ---- 36-44: first chorus: she drinks ----
    put(music, 36, crash(2.0), 0.10)
    for b0, c in ((36, F_), (38, G_), (40, A_), (42, C_)):
        warm(b0, c[1] + [c[1][0] + 12], 2, 0.058, 0.01, 3600)
    groove(36, 44, 1, True, 1.15, 1, 1, 1.15, 6500)
    for b in range(36, 40):
        slurp(b + 0.5, 0.42, 0.15)
    tune([(36, 69, 0.5), (36.5, 72, 0.5), (37, 72, 0.75), (37.75, 69, 0.25), (38, 71, 0.5), (38.5, 74, 0.5), (39, 74, 0.9),
          (40, 72, 0.5), (40.5, 69, 0.5), (41, 72, 0.75), (41.75, 74, 0.25), (42, 72, 0.5), (42.5, 71, 0.5), (43, 69, 0.9)], 0.125)
    for i in range(8):
        drop_(40.8 + i * 0.4 + 0.45, [88, 84, 91, 86][i % 4], 0.08, pan=0.6)
    put(sfx, 39.5, whoosh(0.3, 300, 5000), 0.2)
    # ---- 44-48: she leaves, it goes quiet ----
    warm(44, F_[1], 2, 0.055, 0.02, 1500), warm(46, A_[1], 2, 0.050, 0.05, 1100)
    put(sfx, 45.1, mix(blip(76, 0.06, 0.5), thump(160, 80, 0.1)), 0.25)
    whine([(45.0, 66, 0.2), (45.3, 71, 1.0), (45.9, 73, 0.9), (46.6, 72.4, 0.45), (47.6, 70, 0.0)], 0.10, 0.5)
    for b in (44, 45, 46, 47):
        bass(b, chord(b)[0] - 12, 0.42, 0.22)
    for i, m in enumerate((81, 77, 84, 76, 81)):
        drop_(46.25 + i * 0.35, m, 0.16, pan=-0.4 + 0.2 * i)
    # ---- 48-52: guard cells wake up ----
    warm(48, F_[1] + [65], 2, 0.055, 0.05, 1900), warm(50, E_[1] + [64], 2, 0.062, 0.03, 2700)
    groove(48, 52, 0.5, False, 0.9, 0.7, 0, 0.95, 3800)
    for i in range(6):
        put(sfx, 48 + i * 0.3, tri(hz([57, 60, 64, 65, 69, 72][i]), 0.24, slide=0.2) * env(int(0.24 * SR), a=0.01, d=0.09), 0.17, pan=-0.5 + 0.2 * i)
    for i in range(16):
        snare(50 + i * 0.125, 0.02 + 0.0055 * i)
    riser(49, 51.95, 0.24)
    for i, m in enumerate((76, 80, 83, 88)):
        pluck(50 + i * 0.5, m, 0.07, 0.25)
    # ---- 52-66: last chorus ----
    put(music, 52, crash(2.4), 0.10)
    for b0, c in ((52, F_), (54, G_), (56, A_), (58, C_), (60, F_), (62, G_), (64, E_)):
        warm(b0, c[1] + [c[1][0] + 12, c[1][2] + 12], 2, 0.056, 0.01, 4200)
    groove(52, 66, 1, True, 1.2, 1.1, 1, 1.15, 7500)
    for i in range(6):
        pop_burst(52 + i * 0.5, i)
    tune([(52, 69, 0.5), (52.5, 72, 0.5), (53, 72, 0.75), (53.75, 69, 0.25), (54, 71, 0.5), (54.5, 74, 0.5), (55, 74, 0.9),
          (56, 72, 0.25), (56.25, 74, 0.25), (56.5, 72, 0.5), (57, 69, 0.9), (58, 72, 0.25), (58.25, 74, 0.25), (58.5, 72, 0.5), (59, 71, 0.9),
          (60, 69, 0.5), (60.5, 72, 0.5), (61, 74, 0.9), (62, 74, 0.5), (62.5, 71, 0.5), (63, 74, 0.9), (64, 71, 0.5), (64.5, 73, 0.5), (65, 71, 0.9)], 0.125)
    hi = [(52, 84), (53, 81), (54, 86), (55, 83), (56, 84), (57, 88), (58, 88), (59, 84), (60, 89), (61, 88), (62, 86), (63, 91), (64, 88), (65, 92)]
    for b, m in hi:
        Z.lead_note(b, m, 0.9, 0.032, pan=-0.2, duty=0.25)
    for i in range(12):                                   # water seeping
        drop_(56 + i * 0.1667, [64, 69, 72, 76][i % 4], 0.07, pan=-0.6 + 0.1 * i)
    for i in range(8):                                    # the nerve
        put(sfx, 58 + i * 0.25, pulse(hz([88, 91][i % 2]), 0.09, 0.125, slide=0.8) * env(int(0.09 * SR), a=0.001, d=0.035), 0.075, pan=-0.5 + 0.14 * i)
    for i in range(3):                                    # big soft swell under the bump
        put(sfx, 60 + i * 0.5, tri(hz(53 + 2 * i), 0.3, slide=0.3) * env(int(0.3 * SR), a=0.04, d=0.12), 0.18)
    for b in (62.3, 63.3, 64.3, 65.3):
        scratch(b - 0.05, 0.34, True)
        scratch(b + 0.45, 0.26, False)
    for i, b in enumerate((62.5, 63.0, 63.5, 64.0, 64.5, 65.0)):
        pop_burst(b, 20 + i)
    # ---- 66-72: landing, healing, she is back ----
    put(music, 66, crash(3.0), 0.07)
    warm(66, [57, 61, 64, 69, 73, 76], 4, 0.055, 0.01, 3000)
    put(music, 66, tri(hz(45), 3.8 * SPB) * env(int(3.8 * SPB * SR), a=0.01, d=1.1), 0.26)
    kick(66, 0.32)
    for i, m in enumerate((69, 73, 76, 81, 85, 88, 85, 81, 76, 73, 76, 81)):
        pluck(66 + i * 0.25, m, 0.055 * (0.95 ** i), 0.25, pan=-0.4 + 0.08 * i)
    for i in range(4):
        scratch(66 + i * 0.5, 0.17, i % 2 == 0)
    for i, m in enumerate((81, 85, 88, 93)):              # healed
        put(sfx, 69 + i * 0.25, ding(m, 0.5), 0.07, pan=-0.3 + 0.2 * i)
    warm(70, E_[1], 2, 0.055, 0.2, 1500)
    for b in (70, 71):
        bass(b, 40, 0.42, 0.24), hat(b + 0.5, 0.035)
    for i, m in enumerate((76, 80, 83, 80)):
        pluck(70 + i * 0.5, m, 0.055, 0.25, pan=-0.3 + 0.2 * i)
    whine([(70, 66, 0.0), (70.6, 68, 0.3), (71.4, 70, 0.8), (72.0, 69, 0.75)], 0.13, 0.35)


def rewind(bus):
    """beats 8-9: the teaser played backwards at triple speed"""
    a, b, c = bs(5), bs(8), bs(9)
    src = bus[a:b][::-1]
    n = c - b
    pos = np.linspace(0, 1, n) ** 1.25 * (len(src) - 2)
    i = pos.astype(int)
    f = (pos - i)[:, None]
    out = src[i] * (1 - f) + src[i + 1] * f
    k = int(0.02 * SR)
    e = np.ones(n)
    e[:k], e[-k:] = np.linspace(0, 1, k), np.linspace(1, 0, k)
    bus[b:c] = out * e[:, None] * 0.75


def master(out):
    bt = np.arange(N) / SR / SPB
    rewind(music), rewind(sig), rewind(sfx)
    wet = lambda x, k: np.stack([Z.room(lp1(x[:, 0], 6500), 0), Z.room(lp1(x[:, 1], 6500), 1.3)], 1) * k
    s = sig + wet(sig, 0.35)
    m = music + wet(music, 0.10)
    e = sfx + wet(sfx, 0.22)
    kb = np.zeros(N)                                      # the music breathes with the kick in the choruses
    ph = bt % 1
    ch = ((bt >= 36) & (bt < 44)) | ((bt >= 52) & (bt < 66)) | ((bt >= 5) & (bt < 8))
    kb = 1 - 0.20 * np.exp(-ph / 0.16) * ch
    g = np.interp(bt, [0, 5, 5.01, 9, 9.01, 14, 20, 28, 35.9, 36, 43.9, 44, 48, 51.9, 52, 60, 66, 66.5, 72],
                  [0.95, 0.95, 1.10, 1.10, 0.92, 0.92, 0.92, 0.95, 1.0, 1.14, 1.14, 0.88, 0.90, 1.05, 1.18, 1.20, 1.12, 0.95, 0.95])
    x = (m * kb[:, None] + s * 1.05 + e * 1.0) * g[:, None]
    n = bs(0.25)                                          # tails that ring past the end fold back to the start
    x = x - np.stack([lp1(x[:, 0], 24), lp1(x[:, 1], 24)], 1)
    x = x * (10 ** (-14.3 / 20) / np.sqrt((x ** 2).mean()))
    x = 0.92 * np.tanh(x / 0.92)
    f = int(0.004 * SR)
    x[:f] *= np.linspace(0, 1, f)[:, None]
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
    print(f'whole track {rms(x):.1f} dBFS, peak {np.abs(x).max():.2f}')
    for a, c, name in ((0, 5, 'arrives'), (5, 8, 'teaser'), (8, 9, 'rewind'), (9, 14, 'cover'), (14, 20, 'six tools'), (20, 28, 'saw + hunt'), (28, 36, 'plug + spit'), (36, 44, 'CHORUS 1'),
                       (44, 48, 'leaves'), (48, 52, 'build'), (52, 60, 'CHORUS 2'), (60, 66, 'scratch'), (66, 70, 'landing'), (70, 72, 'back')):
        i, j = bs(a), bs(c)
        print(f'  {a:>2}-{c:<2} {name:<12} mix {rms(x[i:j]):6.1f}   music {rms(m[i:j]):6.1f}  wings {rms(s[i:j]):6.1f}  effects {rms(e[i:j]):6.1f}')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    compose()
    master(sys.argv[1])
