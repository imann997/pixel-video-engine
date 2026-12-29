"""Soundtrack for film.py. The jet is the lead: one swoop and one note per turn, growing from an 8-bit beep to a turbine. Beat 40 slow motion (calm, wide), 51 back to speed, 55 version 1 again.   python film_score.py out.wav"""
import os, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); BEATS, SPB = 56, .5
sys.path.insert(0, os.path.join(HERE, '..', '..', 'engine'))
import tempo; tempo.set(BEATS)
import sound as Z
from sound import SR, N, bs, hz, put, env, sine, tri, pulse, noise, lp1, hp1, bp, ding, whoosh, thump, kick, snare, hat, bass, crash, music, sfx, sig

A_, F_, C_, G_, E_, D_ = (57, [57, 60, 64]), (53, [57, 60, 65]), (48, [55, 60, 64]), (55, [55, 59, 62]), (52, [56, 59, 64]), (50, [57, 62, 65])
CH = [(0, A_), (4, F_), (8, C_), (12, G_), (16, A_), (20, F_), (24, C_), (28, G_), (32, D_), (34, F_), (36, G_), (38, E_), (40, None), (42, A_), (46, F_), (48, G_), (50, A_), (52, C_), (53, G_), (54, E_)]
chord = lambda b: [c for x, c in CH if x <= b + 1e-9][-1]
#        one note per turn (turn k starts on beat 2k)
TUNE = [69, 72, 76, 72, 77, 76, 76, 79, 74, 79, 76, 81, 77, 81, 79, 84, 79, 83, 81, 86, 83, 88]


def swoop(b, m, L, vol, grow, pan0, pan1):
    """the jet going by: note leans in from below, holds, sinks as it leaves. grow 0 = beep, 1 = turbine"""
    n = int(L * SPB * SR); u = np.linspace(0, 1, n); t = np.arange(n) / SR; bend = -1.6 * np.exp(-u / .05) - 1.1 * np.clip((u - .72) / .28, 0, 1) ** 2; f = hz(m + bend + .08 * np.sin(2 * np.pi * 5.5 * t) * np.clip(u * 3 - .6, 0, 1)); ph = 2 * np.pi * np.cumsum(f) / SR
    beep = np.sign(np.sin(ph)) * .5; saw = sum(np.sin(k * ph * (1 + d)) / k for k in range(1, 9) for d in (-.0015, .0015)) * .42; turb = .55 * np.sin(ph) + .22 * np.sin(2 * ph) + .12 * np.sin(3.01 * ph) + .10 * np.sin(5.02 * ph)
    a, b_, c = max(0, 1 - 2.6 * grow), max(0, 1 - abs(grow - .5) * 2.2), max(0, 2 * grow - .9); x = (a * beep + b_ * saw + c * turb) / max(a + b_ + c, .1); e = np.minimum(u / .05, 1) * (1 - u) ** .55; x = lp1(x, 1500 + 3500 * grow)
    if grow > .2: r = noise(n / SR + .01)[:n]; sp = np.exp(-((u - .30) / .22) ** 2); x = x + grow * 1.5 * sp * lp1(hp1(r, 160), 500 + 2800 * sp)
    y = x * e
    for i, s in enumerate(np.array_split(np.arange(n), 8)): g = np.zeros(n); g[s] = 1; put(sig, b, y * g, vol, pan=pan0 + (pan1 - pan0) * i / 7)


def warm(b, tones, L, vol, a=.03, cut=1800, det=.003):
    d = L * SPB
    for m in tones: x = sum(pulse(hz(m) * k, d, .5) for k in (1 - det, 1 + det)) * .5; put(music, b, lp1(x, cut) * env(len(x), a=a, d=d * .9, s=.6, r=min(.15, d / 4)), vol, pan=(m - 62) / 24)


def pluck(b, m, vol, duty=.25, cut=5000, pan=0., dur=.2):
    x = lp1(pulse(hz(m), dur, duty) * env(int(dur * SR), a=.002, d=dur / 3), cut); put(music, b, x, vol, pan=pan); put(music, b + .375, x, vol * .3, pan=-pan)


def riser(b0, b1, vol):
    n = int((b1 - b0) * SPB * SR); u = np.linspace(0, 1, n); x = lp1(noise(n / SR + .01)[:n], 400 * 22 ** u); put(music, b0, (x - lp1(x, 350)) * u ** 2, vol)


def swell(b, tones, vol=.05):
    """soft reversed chord that leans into the next version"""
    n = int(.9 * SPB * SR); u = np.linspace(0, 1, n)
    for m in tones: put(music, b - .9, lp1(sine(hz(m), n / SR + .01)[:n], 4000) * u ** 3, vol, pan=(m - 70) / 30)


def boom(b, vol):
    """sonic boom, musical: a round low drum with an octave of the chord in it, long air after"""
    put(sfx, b, thump(130, 41, .6), vol); n = int(1.6 * SR); u = np.linspace(0, 1, n); put(sfx, b, lp1(noise(1.7)[:n], 900) * np.exp(-u * 5) * np.minimum(u * 60, 1), vol * .55)


def compose():
    for k in range(20):                                     # ---- the turns: one swoop, one note
        b = 2 * k; v = max(1, k); g = np.clip((v - 2) / 15, 0, 1); d = 1 if k % 2 else -1; swoop(b, TUNE[k], 1.92, .115 + .02 * g, g, -.55 * d, .55 * d)
        if k > 1: put(sfx, b - .22, whoosh(.26, 300 + 60 * v, 2600 + 220 * v), .10 + .008 * v, pan=.4 * d); put(sfx, b, ding([69, 72, 74, 76, 79][v % 5] + 12 * (1 + v // 10), .4), .085); put(sfx, b, thump(150, 55, .13), .20 + .008 * v)
        if k > 7: swell(b, [c + 12 for c in chord(b)[1]], .018 + .001 * k)
    for q in range(0, 160):                                 # ---- layers, sixteenths
        b = q / 4; v = max(1, int(b // 2)); root, tn = chord(b); s = q % 8
        if v < 4:
            if q % 2 == 0: pluck(b, (tn + [tn[0] + 12])[(q // 2) % 4] + 12, .045, .5, 9000, pan=.2 * (-1) ** (q // 2))
        else: seq = [tn[0], tn[1], tn[2], tn[0] + 12, tn[2], tn[1], tn[0] + 12, tn[2]]; pluck(b, seq[s] + 12, .036 + .0012 * v, .25, 1800 + 330 * v, pan=.45 if q % 2 else -.45)
        if v >= 2 and s in ((0, 4) if v < 6 else (0, 3, 4, 6)): bass(b, root - 12 + (12 if s == 6 else 0), .22, .22 + .005 * v)
        if v >= 3 and (s == 0 or (v >= 7 and s == 4)): kick(b, min(.40, .20 + .016 * v))
        if v >= 5 and s == 4: snare(b, min(.15, .05 + .008 * v))
        if v >= 7 and q % 2 == 0: hat(b, .022 + .0012 * v if q % 4 else .014)
    for x, c in CH[:12]:
        L = [y for y, _ in CH if y > x][0] - x
        if x >= 12: warm(x, c[1] + ([c[1][0] + 12] if x >= 24 else []), L, .030 + .0008 * x, .04, 900 + 65 * x)
    put(music, 12, crash(1.6), .05), put(music, 22, crash(1.6), .06), riser(35, 39.9, .20); boom(28, .40)
    for i in range(16): snare(38 + i * .125, .018 + .005 * i)
    n = int(2.6 * SR); u = np.linspace(0, 1, n)              # distant thunder, tuned low and soft
    for b, v in ((34.2, .30), (37.1, .22)): put(sfx, b, lp1(lp1(noise(2.7)[:n], 170), 170) * np.minimum(u * 14, 1) * np.exp(-u * 4) * (1 + .5 * np.sin(u * 40)), v * 2.4)
    # ---- one sound of its own for each new jet, all in the key of the bar
    put(sfx, 6.64, whoosh(.95, 420, 4200), .26, pan=-.25); put(sfx, 6.70, whoosh(.90, 520, 4600), .20, pan=.25); put(sfx, 6.64, thump(170, 60, .16), .22)      # rockets
    for i in range(8): pluck(32 + i * .25, [74, 77, 81, 86, 89, 86, 81, 77][i] + 12, .040, .125, 8000, pan=.7 * (-1) ** i, dur=.14)                          # neon runs along the edges
    for i, m in enumerate((89, 93, 96, 101, 105)): put(sfx, 34 + i * .125, ding(m, 1.3), .050, pan=-.6 + .3 * i)                                              # chrome
    for i, m in enumerate((43, 50, 55, 59)): L = 1.9 - i * .12; put(music, 36 + i * .125, lp1(pulse(hz(m), L * SPB, .5), 700 + 500 * i) * env(int(L * SPB * SR), a=.02, d=.8, s=.6, r=.1), .075, pan=-.45 + .3 * i)   # four engines, four voices
    boom(36, .26); n = int(1.0 * SR); u = np.linspace(0, 1, n); put(sfx, 38, hp1(lp1(noise(1.1)[:n], 1500 + 5200 * u), 900) * (.25 + .75 * u) * np.minimum(u * 20, 1) * np.minimum((1 - u) * 30, 1), .13)      # heat
    put(sfx, 44.97, whoosh(1.7, 260, 2600), .26, pan=-.3); put(sfx, 45.10, whoosh(1.6, 320, 3000), .20, pan=.3); put(sfx, 44.98, thump(150, 55, .22), .20)      # the rockets again, slowed down
    # ---- 40-51: version 20. Time slows: wide, calm, half the pulse, the tune sung slowly by the engine
    boom(40, .42); put(music, 40, crash(3.2), .075)
    for x, c, L in ((40, [53, 57, 60, 65, 69], 2), (42, [55, 59, 62, 67, 71], 2), (44, [57, 60, 64, 69, 72], 2), (46, [55, 60, 64, 67, 72], 2), (48, [53, 57, 60, 65, 72], 2), (50, [55, 59, 62, 67, 74], 1)): warm(x, c, L, .046, .02, 2600); put(music, x, tri(hz(c[0] - 24 + (12 if c[0] < 55 else 0)), L * SPB) * env(int(L * SPB * SR), a=.01, d=1.2, s=.4), .26)
    for b, m, L in ((40, 81, 1.5), (41.5, 84, .5), (42, 83, 1.5), (43.5, 79, .5), (44, 81, 1.), (45, 84, 1.), (46, 88, 1.5), (47.5, 86, .5), (48, 84, 1.), (49, 81, 1.), (50, 86, 1.)): swoop(b, m, L, .125, .75, -.15, .15)
    for q in range(44): b = 40 + q / 4; r = MEL(b); pluck(b, (r + [r[0] + 12])[q % 4] + 12, .032, .25, 3600, pan=.5 * (-1) ** q)
    for i in range(9): put(sfx, 40.4 + i * .36, ding(93 + [0, 3, 7, 12, 7, 3, 10, 12, 15][i], .5), .030, pan=.6 * (-1) ** i)       # flares
    for b in range(40, 50, 2): kick(b, .30), snare(b + 1, .09)
    # ---- 51-56: back up to speed, over the top, and round again
    warm(51, [52, 56, 59, 64, 68], 4, .052, .3, 3000); riser(51, 54.9, .17); n = int(1.9 * SR); u = np.linspace(0, 1, n); put(sfx, 51.2, lp1(hp1(noise(2.0)[:n], 200), 700 + 3600 * u ** 2) * np.sin(np.pi * u ** 1.6) ** 1.4, .30); bass(51, 40, .9, .28)
    for i, m in enumerate((64, 68, 71, 76, 80, 83, 88, 92)): pluck(51 + i * .5, m, .044, .25, 2400 + 500 * i, pan=-.4 + .1 * i)
    for i, b in enumerate((51, 52, 53, 54, 54.5)): kick(b, .26 + .02 * i)
    for i in range(12): snare(53.5 + i * .125, .016 + .006 * i)
    swoop(52, 83, 1.9, .125, .9, .5, -.5); swoop(54, 88, .95, .12, .6, -.4, 0)
    put(sfx, 55, thump(150, 55, .15), .34); put(sfx, 55, ding(81, .5), .10); put(sfx, 54.78, whoosh(.26, 900, 5200), .22)      # collapses back to 8 bit
    for i, m in enumerate((76, 80, 83, 88)): pluck(55 + i * .25, m, .055, .5, 9000, pan=-.3 + .2 * i)


def MEL(b): return [[57, 60, 65], [59, 62, 67], [60, 64, 69], [60, 64, 67], [57, 60, 65], [59, 62, 67]][min(5, int((b - 40) // 2))]


def master(out):
    bt = np.arange(N) / SR / SPB; wet = lambda x, k: np.stack([Z.room(lp1(x[:, 0], 6000), 0), Z.room(lp1(x[:, 1], 6000), 1.3)], 1) * k
    big = np.interp(bt, [0, 39, 40, 50, 54, 56], [.10, .18, .42, .42, .25, .10])[:, None]; s = (sig + wet(sig, 1.) * (.12 + big)) * np.interp(bt, [0, 6, 20, 40, 41, 56], [1.7, 2.3, 2.9, 3.1, 2.8, 2.4])[:, None]; m = (music + wet(music, 1.) * big * .8) * .84; e = sfx + wet(sfx, .20)
    duck = 1 - .18 * np.exp(-(bt % 1) / .16) * ((bt >= 14) & (bt < 40)); g = np.interp(bt, [0, 10, 24, 39.9, 40, 50, 54.9, 55, 56], [.95, .92, .98, 1.06, 1.06, 1.04, 1.06, .95, .95]); x = (m * duck[:, None] + s + e) * g[:, None]
    x = x - np.stack([lp1(x[:, 0], 24), lp1(x[:, 1], 24)], 1); x *= 10 ** (-14.5 / 20) / np.sqrt((x ** 2).mean()); x = .92 * np.tanh(x / .92); f = int(.004 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]
    rms = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9); print(f'whole {rms(x):.1f} dB, peak {np.abs(x).max():.2f}')
    for a, c, nm in ((0, 6, 'v1-2'), (6, 14, 'v3-6'), (14, 24, 'v7-11'), (24, 32, 'v12-15'), (32, 40, 'v16-19'), (40, 46, 'SLOW 1'), (46, 51, 'SLOW 2'), (51, 55, 'over'), (55, 56, 'loop')): i, j = bs(a), bs(c); print(f'  {nm:<7} mix {rms(x[i:j]):6.1f}  music {rms(m[i:j]):6.1f}  jet {rms(s[i:j]):6.1f}  effects {rms(e[i:j]):6.1f}')
    with wave.open(out, 'wb') as w: w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR), w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__': compose(); master(sys.argv[1])
