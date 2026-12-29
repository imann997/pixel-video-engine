"""Sound for the night train: the engine puffs in eighths, a music box over soft strings, and at night the whale sings.
0 golden hour | 4 sunset | 8 night: the low end opens, the whale | 18 dawn | 22 morning | 26 back into the gold. 28 beats, loops
  python train_score.py train.wav"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import tempo
BEATS = 28
tempo.set(BEATS)
import sound as Z
from sound import SR, hz, put, env, sine, tri, pulse, noise, lp1, hp1, bp, ding, whoosh, bass, music, sfx, sig

# D major, turning to its minor side after dark
CH = [(0, 50, [62, 66, 69, 73]), (2, 47, [62, 66, 71, 74]), (4, 55, [59, 62, 67, 71]), (6, 57, [61, 64, 69, 73]), (8, 47, [59, 62, 66, 71]), (11, 55, [59, 62, 66, 71]), (14, 52, [59, 64, 67, 71]), (17, 57, [59, 62, 64, 69]),
      (19, 50, [62, 66, 69, 73]), (21, 55, [62, 66, 67, 71]), (23, 47, [62, 66, 71, 74]), (25, 55, [59, 62, 67, 71]), (26.5, 57, [61, 64, 67, 69])]
TUNE = [(0, 81, 1), (1, 78, .5), (1.5, 76, .5), (2, 78, 1.5), (3.5, 74, .5), (4, 71, 1), (5, 74, .5), (5.5, 78, .5), (6, 76, 2),
        (8.5, 83, .5), (9, 81, 1), (10, 78, .5), (10.5, 79, 1.5), (12.5, 78, .5), (13, 76, 1), (14, 79, 1), (15, 78, .5), (15.5, 76, 1.5), (17.5, 74, .5), (18, 76, 1),
        (19, 78, 1), (20, 81, .5), (20.5, 83, .5), (21, 86, 1.5), (22.5, 83, .5), (23, 81, 1), (24, 78, .5), (24.5, 81, .5), (25, 79, 1), (26, 78, .5), (26.5, 76, 1.5)]


def ends(i):
    return CH[i + 1][0] if i + 1 < len(CH) else BEATS


def strings(b, tones, L, vol, cut):
    d = (L + 0.6) * tempo.SPB
    for k, m in enumerate(tones):
        x = sum(pulse(hz(m) * q, d, 0.5) for q in (0.9965, 1.0, 1.0035)) / 3
        x = lp1(lp1(x, cut), cut * 1.4)
        put(music, b, x * env(len(x), a=0.35, d=d, s=0.85, r=0.5), vol, -0.5 + k / 3)


def box(b, m, vol, pan):
    d = 1.6
    x = sum(a * sine(hz(m) * f, d) * env(int(d * SR), a=0.001, d=t) for f, a, t in ((1, 1.0, 0.55), (3.01, 0.22, 0.20), (6.2, 0.10, 0.06)))
    put(sig, b, x, vol, pan), put(sig, b + 0.75, x, vol * 0.24, -pan), put(sig, b + 1.5, x, vol * 0.09, pan)


def puff(b, vol, strong):
    n = int(0.17 * SR)
    x = bp(noise(0.18)[:n], 900 if strong else 1300, 0.9) * env(n, a=0.012, d=0.05) + 0.5 * lp1(noise(0.18)[:n], 260) * env(n, a=0.006, d=0.04)
    put(sfx, b, x, vol, 0.28)


def song_of_the_whale(b, notes, vol):
    """long notes that slide into each other, with a slow tremble"""
    P = np.concatenate([np.linspace(hz(m0), hz(m1), int(L * tempo.SPB * SR)) for m0, m1, L in notes])
    k = 2401
    P = np.convolve(np.pad(P, k // 2, 'edge'), np.ones(k) / k, 'valid')
    t = np.arange(len(P)) / SR
    ph = 2 * np.pi * np.cumsum(P * (1 + 0.006 * np.sin(2 * np.pi * 4.6 * t))) / SR
    x = np.sin(ph) + 0.30 * np.sin(2 * ph) + 0.10 * np.sin(3 * ph)
    x *= env(len(x), a=0.5, d=9, s=0.9, r=0.9) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * t))
    for i, (dly, g) in enumerate(((0, 1), (0.6, 0.42), (1.3, 0.26), (2.1, 0.15))):
        put(sig, b + dly, x, vol * g, (-0.2, 0.4, -0.5, 0.6)[i])


def compose():
    for i, (b, root, tones) in enumerate(CH):
        L, dark = ends(i) - b, 8 <= b < 18
        strings(b, tones, L, 0.050 if dark else 0.046, 900 if dark else 1500)
        for q in np.arange(b, ends(i), 1.0):
            bass(q, root - 12, 0.8, 0.17 if q == b else 0.09)
        for k, q in enumerate(np.arange(b, ends(i), 0.25)):                  # a harp that never stops, like the rails
            m = (tones + [tones[0] + 12])[[0, 2, 1, 3, 2, 4, 3, 1][k % 8]] + 12
            put(music, q, ding(m, 0.35), 0.020 if dark else 0.028, 0.5 * (-1) ** k)
    for b, m, L in TUNE:
        box(b, m, 0.17, 0.15 if m > 78 else -0.15)
    for q in range(BEATS * 2):                                               # the engine: four puffs to a turn of the wheels
        puff(q / 2, 0.50 if q % 4 == 0 else 0.30, q % 4 == 0)
    for q in range(BEATS):                                                   # and the joints of the rails
        for o in (0, 0.14):
            n = int(0.05 * SR)
            put(sfx, q + 0.5 + o, lp1(noise(0.06)[:n], 700) * env(n, a=0.001, d=0.010), 0.40, -0.3)
    d = 13.9                                                                 # water
    x = lp1(hp1(noise(d), 500), 2600)
    t = np.arange(len(x)) / SR
    put(sfx, 0, x * (0.6 + 0.4 * np.sin(2 * np.pi * t / 3.5)), 0.035)
    song_of_the_whale(7.8, ((59, 66, 1.6), (66, 64, 1.2), (64, 62, 1.0), (62, 71, 1.4), (71, 66, 1.8)), 0.12)
    for i in range(16):                                                      # stars
        put(sfx, 7.0 + i * 0.66, ding([86, 90, 93, 98, 95][i * 3 % 5], 0.8), 0.022, -0.7 + (i * 5 % 8) * 0.2)
    put(sfx, 18.0, whoosh(1.6, 250, 3000), 0.05)
    for f in (587, 740, 880):                                                # the whistle greets the morning
        for b, L in ((22.0, 0.35), (22.6, 0.9)):
            n = int(L * SR)
            y = (sine(f, L) + 0.4 * tri(f * 1.004, L)) * env(n, a=0.05, d=L, s=0.9, r=0.12)
            put(sfx, b, y[:n], 0.018, 0.35)


if __name__ == '__main__':
    compose()
    Z.master(sys.argv[1], sections=[(0, 4, 'gold'), (4, 8, 'sunset'), (8, 18, 'night'), (18, 22, 'dawn'), (22, 28, 'morning')], gain=[(0, 1.0), (28, 1.0)], sig_gain=1.1, target=-16.0, rooms=(0.18, 0.45, 0.30))
