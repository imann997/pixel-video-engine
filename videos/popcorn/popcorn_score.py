"""Sound for the starter. The signature sound is the pop itself: a short round 'tok' with a note in it, so the pops can play the tune.
0 hook | 4 taste of the chorus | 6 tape back | 7 verse, thin | 12 build, one layer at a time | 19.5 a breath | 20 CHORUS | 28 the pops carry the tune | 34 landing | 38 lead back to 0
  python popcorn_score.py popcorn.wav"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import tempo
BEATS = 40
tempo.set(BEATS)
import sound as Z
from sound import SR, hz, put, env, sine, tri, pulse, noise, lp1, hp1, bp, ding, whoosh, thump, kick, snare, hat, bass, crash, music, sfx, sig

A_, F_, C_, G_, E_, AM = (57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62]), (52, [52, 56, 59]), (57, [57, 61, 64])
CH = [(0, A_), (2, F_), (4, F_), (5, G_), (6, None), (7, A_), (10, F_), (12, C_), (14, G_), (16, F_), (18, E_), (20, F_), (22, G_), (24, A_), (26, C_), (28, F_), (30, G_), (32, AM), (36, F_), (38, E_)]
SMALL_POPS = [28.5, 29.5, 30.25, 31.5, 32.5]                                 # the same moments as POPS in popcorn.py


def chord(b):
    return [c for x, c in CH if x <= b + 1e-9][-1]


def pop(b, m, vol=0.3, pan=0.0):
    """a pop you can sing: a pitch that falls onto its note in 10 ms, a puff of air, a hollow body"""
    d = 0.16
    x = sine(hz(m + 9), d, f_end=hz(m)) * env(int(d * SR), a=0.0008, d=0.030)
    x += 0.5 * sine(hz(m + 12), d) * env(int(d * SR), a=0.0008, d=0.014)
    air = bp(noise(0.09), 2400) * env(int(0.09 * SR), a=0.0005, d=0.016) * 1.6
    x[:len(air)] += air
    put(sig, b, x, vol, pan)


def warm(b, tones, L, vol, cut=1800, a=0.03):
    d = L * tempo.SPB
    for m in tones:
        x = sum(pulse(hz(m) * k, d, 0.5) for k in (0.997, 1.003)) * 0.5
        put(music, b, lp1(x, cut) * env(len(x), a=a, d=d * 0.9, s=0.6, r=min(0.12, d / 4)), vol, pan=(m - 60) / 26)


def pluck(b, m, vol, cut=5000, pan=0.0):
    x = lp1(pulse(hz(m), 0.2, 0.25) * env(int(0.2 * SR), a=0.002, d=0.06), cut)
    put(music, b, x, vol, pan), put(music, b + 0.375, x, vol * 0.28, -pan)


def groove(b0, b1, level):
    """level 0..1: hats, then bass, then kick, then snare and the running notes. Growing one layer at a time is the ramp"""
    for q in range(int(b0 * 4), int(b1 * 4)):
        b, s = q / 4, q % 8
        root, t = chord(b)
        if q % 2 == 0:
            hat(b, (0.022 if s % 4 else 0.034) * (0.6 + 0.6 * level))
        if level > 0.2 and s in ((0, 4) if level < 0.6 else (0, 3, 4, 6)):
            bass(b, root - 12 + (12 if s == 6 else 0), 0.22, 0.20 + 0.10 * level)
        if level > 0.4 and q % 4 == 0:
            kick(b, 0.20 + 0.18 * level)
        if level > 0.6 and s == 4:
            snare(b, 0.14 * level)
        if level > 0.3:
            pluck(b, [t[0], t[1], t[2], t[0] + 12, t[2], t[1], t[0] + 12, t[2]][s] + 12, 0.045 * level, 1400 + 5200 * level, 0.45 if q % 2 else -0.45)


def riser(b0, b1, vol):
    d = (b1 - b0) * tempo.SPB
    u = np.linspace(0, 1, int(d * SR))
    x = lp1(noise(d + 0.01)[:len(u)], 400 * 22 ** u)
    put(music, b0, (x - lp1(x, 350)) * u ** 2, vol)


def compose():
    n = Z.N                                                                  # ---- the oil: always there, rising with the heat
    bt = np.arange(n) / SR / tempo.SPB
    oil = hp1(noise(n / SR + 0.01)[:n], 3800) * np.interp(bt, [0, 3.9, 4.1, 6.9, 7, 12, 19, 19.5, 20, 28, 36, 40], [1, 1.2, .3, .3, .35, .5, 1.3, .2, .4, .8, .9, 1])
    sig[:] += (oil * (0.75 + 0.25 * np.sin(bt * 2 * np.pi * 2)))[:, None] * 0.030
    r = np.random.default_rng(3)
    for b in np.arange(0, 40, 0.25):
        if r.random() < 0.55 and not 4 <= b < 7:
            put(sfx, b, bp(noise(0.02), 5200) * env(int(0.02 * SR), a=0.0004, d=0.004), 0.22 * r.uniform(0.4, 1), pan=r.uniform(-0.6, 0.6))
    # ---- 0-4 hook: the first pop is on beat 0
    for b, m in ((0, 69), (0.5, 72), (1, 76), (1.5, 72), (2, 77), (2.5, 76), (3, 72), (3.5, 76)):
        pop(b, m, 0.26, 0.2 * (-1) ** int(b * 2))
    warm(0, A_[1], 2, 0.050, 1500), warm(2, F_[1], 2, 0.055, 1800), groove(0, 4, 0.45), riser(2.6, 4, 0.20)
    put(sfx, 3.4, whoosh(0.3, 260, 5000), 0.24)
    # ---- 4-6 a taste of the chorus, 6-7 the tape runs back
    put(sfx, 4, thump(150, 45, 0.35), 0.40), put(music, 4, crash(1.2), 0.08), groove(4, 6, 0.95), warm(4, F_[1], 1, 0.06, 3400), warm(5, G_[1], 1, 0.06, 3400)
    for b, m in ((4, 81), (4.5, 84), (5, 83), (5.5, 86)):
        pop(b, m, 0.24)
    # ---- 7-12 inside: quiet, curious. Each drop of water is a small round note
    warm(7, A_[1], 3, 0.050, 900, 0.2), warm(10, F_[1], 2, 0.052, 1100, 0.1), groove(7, 12, 0.35)
    for i in range(12):
        put(sig, 7.4 + i * 0.17, sine(hz([69, 72, 76, 81, 84, 88][i % 6]), 0.12, f_end=hz([69, 72, 76, 81, 84, 88][i % 6] + 5)) * env(int(0.12 * SR), a=0.002, d=0.035), 0.11, pan=-0.5 + 0.09 * i)
    put(sfx, 9.8, thump(130, 60, 0.15), 0.32)
    # ---- 12-20 the build: every two beats something joins, the filter opens, the pitch climbs
    for b, c, k in ((12, C_, 0.5), (14, G_, 0.65), (16, F_, 0.8), (18, E_, 0.95)):
        warm(b, c[1] + [c[1][0] + 12], 2 if b < 18 else 1.5, 0.046 + 0.012 * k, 1100 + 2400 * k), groove(b, b + 2 if b < 18 else 19.5, k)
    for i in range(22):
        m = [67, 72, 76, 79][i % 4] if i < 8 else [65, 69, 72, 77][i % 4] if i < 16 else [68, 71, 76, 80][i % 4]
        put(sig, 12.4 + i * 0.3, sine(hz(m + 12), 0.10, f_end=hz(m + 19)) * env(int(0.10 * SR), a=0.002, d=0.03), 0.17, pan=0.5 * (-1) ** i)       # drops boiling
    riser(15, 19.5, 0.26)
    for i in range(12):
        snare(18 + i * 0.125, 0.020 + 0.007 * i)
    for i, b in enumerate((18, 18.4, 18.7, 18.95, 19.1, 19.2, 19.3)):                                    # the shell ticking as it cracks
        put(sfx, b, bp(noise(0.03), 3000) * env(int(0.03 * SR), a=0.0004, d=0.006), 0.6, pan=0.3)
    put(sfx, 19.5, whoosh(0.25, 3000, 500), 0.12)                                                        # 19.5-20: a breath, not a silence
    # ---- 20-28 chorus: lift comes from the tune and the harmony, not from volume
    put(music, 20, crash(2.4), 0.10), put(sfx, 20, thump(140, 45, 0.4), 0.42), pop(20, 69, 0.40), groove(20, 34, 1.0)
    for b, c in ((20, F_), (22, G_), (24, A_), (26, C_), (28, F_), (30, G_)):
        warm(b, c[1] + [c[1][0] + 12, c[1][2] + 12], 2, 0.050, 3900, 0.01)
    for b, m in ((20.5, 77), (21, 81), (21.5, 84), (22, 83), (22.5, 79), (23, 86), (23.5, 83), (24, 84), (24.5, 81), (25, 88), (25.5, 84), (26, 88), (26.5, 84), (27, 91), (27.5, 88)):
        pop(b, m, 0.28, 0.25 * (-1) ** int(b * 2))
    for i in range(16):                                                      # foam: a run of tiny pops climbing the chord
        pop(24 + i * 0.125, [69, 72, 76, 81, 84, 88, 93, 96][i % 8], 0.075, -0.7 + 0.09 * i)
    # ---- 28-34 outside: every small kernel that pops on screen is a note of the tune
    for b, m in ((28, 77), (28.5, 81), (29, 84), (29.5, 89), (30, 83), (30.25, 86), (31, 83), (31.5, 91), (32, 85), (32.5, 88), (33, 93)):
        pop(b, m, 0.36 if b in SMALL_POPS else 0.24, {28.5: -0.6, 29.5: -0.4, 30.25: 0.5, 31.5: 0.6, 32.5: 0.35}.get(b, 0))
    put(sfx, 28.6, thump(130, 60, 0.18), 0.34)
    # ---- 32-40 landing on A major, then a small question mark back to the start
    warm(32, AM[1] + [69, 73, 76], 4, 0.052, 2900, 0.01), put(music, 32, crash(2.6), 0.06)
    for i, m in enumerate((81, 85, 88, 93)):
        put(sfx, 34 + i * 0.25, ding(m, 0.6), 0.06, pan=-0.3 + 0.2 * i)
    put(sfx, 36, whoosh(0.7, 300, 1800), 0.16), warm(36, F_[1], 2, 0.046, 1500), warm(38, E_[1], 2, 0.050, 1700), groove(34, 40, 0.42)
    for b, m in ((38, 68), (38.5, 71), (39, 76), (39.5, 80)):
        pop(b, m, 0.20)


if __name__ == '__main__':
    compose()
    for bus in (music, sfx, sig):
        Z.rewind(bus, 4, 6, 6, 7)
    Z.master(sys.argv[1], sections=[(0, 4, 'hook'), (4, 6, 'taste'), (6, 7, 'rewind'), (7, 12, 'verse'), (12, 16, 'build 1'), (16, 19.5, 'build 2'), (19.5, 20, 'breath'), (20, 28, 'CHORUS'), (28, 34, 'pops'), (34, 40, 'landing')],
             gain=[(0, .95), (4, 1.0), (7, .95), (12, .95), (19.4, 1.02), (20, 1.08), (33, 1.08), (35, .95), (40, .95)], breathe=[(4, 6), (20, 34)], sig_gain=1.15)
