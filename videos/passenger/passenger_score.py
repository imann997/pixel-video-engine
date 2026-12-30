"""Sound for the passenger: rails, a slow music box, and the song of the whale. 0 tired | 5.5 the glow | 8.5 in his eye | 14 he laughs | 19 it is gone. 24 beats, loops
  python passenger_score.py passenger.wav"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import tempo
BEATS = 24
tempo.set(BEATS)
import sound as Z
from sound import SR, hz, put, env, sine, pulse, noise, lp1, hp1, ding, whoosh, bass, music, sfx, sig

CH = [(0, 47, [59, 62, 66, 69]), (3, 43, [59, 62, 67, 71]), (5.5, 52, [59, 64, 66, 71]), (8.5, 50, [62, 66, 69, 76]), (11, 55, [62, 66, 71, 74]), (14, 50, [62, 66, 69, 74]), (16.5, 57, [61, 64, 69, 76]), (19, 55, [59, 62, 67, 71]), (21.5, 54, [58, 61, 64, 66])]
TUNE = [(0.5, 74, 1), (1.5, 73, 1), (3, 71, 1.5), (9, 78, 1), (10, 81, .5), (10.5, 83, 1), (12, 81, 1), (13, 79, .5), (13.5, 81, .5), (14, 86, 1.5), (15.5, 85, .5), (16.5, 81, 1), (17.5, 78, 1), (19, 79, 1), (20, 78, 1), (21.5, 76, 1), (22.5, 73, 1)]


def strings(b, tones, L, vol, cut):
    d = (L + 0.6) * tempo.SPB
    for k, m in enumerate(tones):
        x = sum(pulse(hz(m) * q, d, 0.5) for q in (0.9965, 1.0, 1.0035)) / 3
        x = lp1(lp1(x, cut), cut * 1.4)
        put(music, b, x * env(len(x), a=0.35, d=d, s=0.85, r=0.5), vol, -0.5 + k / 3)


def box(b, m, vol, pan):
    d = 1.6
    x = sum(a * sine(hz(m) * f, d) * env(int(d * SR), a=0.001, d=t) for f, a, t in ((1, 1.0, 0.55), (3.01, 0.22, 0.20), (6.2, 0.10, 0.06)))
    put(sig, b, x, vol, pan), put(sig, b + 0.75, x, vol * 0.24, -pan)


def whale(b, notes, vol):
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
        L, near = (CH[i + 1][0] if i + 1 < len(CH) else BEATS) - b, 8.5 <= b < 19
        strings(b, tones, L, 0.056 if near else 0.036, 1700 if near else 800)
        for q in np.arange(b, b + L, 1.0):
            bass(q, root - 12, 0.8, 0.15 if q == b else 0.06)
        if near:
            for k, q in enumerate(np.arange(b, b + L, 0.25)):
                put(music, q, ding((tones + [tones[0] + 12])[[0, 2, 1, 3, 2, 4, 3, 1][k % 8]] + 12, 0.35), 0.026, 0.5 * (-1) ** k)
    for b, m, L in TUNE:
        box(b, m, 0.17, 0.15 if m > 78 else -0.15)
    for q in range(BEATS):                                                   # the joints of the rails, heard from inside
        for o in (0, 0.14):
            n = int(0.07 * SR)
            put(sfx, q + 0.5 + o, lp1(noise(0.08)[:n], 420) * env(n, a=0.002, d=0.018), 0.5 if not 8.5 <= q < 14 else 0.18, -0.2)
    x = lp1(noise(11.9), 160)
    put(sfx, 0, x * 0.9, 0.16)
    put(sfx, 4.9, whoosh(1.5, 200, 2200), 0.07)
    whale(5.6, ((54, 59, 1.4), (59, 57, 1.3)), 0.10)
    whale(8.7, ((62, 69, 1.4), (69, 66, 1.4), (66, 74, 1.6), (74, 69, 1.6)), 0.11)
    for t0, t1, vol in ((0.50, 1.35, 0.05), (3.30, 4.00, 0.09), (7.02, 7.22, 0.06), (7.42, 7.62, 0.06), (7.84, 8.06, 0.05), (9.10, 10.25, 0.11)):
        d = (t1 - t0) * 1.25                                                  # his breath, at the same moments as in the picture
        n = int(d * SR)
        x = lp1(hp1(noise(d + 0.01)[:n], 500), 1500) * np.sin(np.pi * np.linspace(0, 1, n) ** 0.6) ** 1.3
        put(sfx, t0 * 2, x, vol)
    for i in range(14):
        put(sfx, 8.5 + i * 0.6, ding([86, 90, 93, 98, 95][i * 3 % 5], 0.8), 0.022, -0.7 + (i * 5 % 8) * 0.2)


if __name__ == '__main__':
    compose()
    Z.master(sys.argv[1], sections=[(0, 5.5, 'tired'), (5.5, 8.5, 'glow'), (8.5, 14, 'eye'), (14, 19, 'laugh'), (19, 24, 'gone')], gain=[(0, 1.0), (24, 1.0)], sig_gain=1.1, target=-16.0, rooms=(0.18, 0.45, 0.30))
