"""Score + SFX for "Plato's Cave".   python audio.py audio.wav
An 8-bit orchestra (additive strings, brass, pipe organ, harp, timpani, cymbals) playing a classical-style score.
All tunes are written for this video in the style of public-domain classics:
  hook    organ flourish (Toccata-style), C minor
  cave    moonlit triplet arpeggios (Moonlight-style), C minor; the chains clink on beats 2 and 4
  climb   every footstep is a timpani hit and the steps speed up -> THE BUILD
  drop    sunrise fanfare (rising fifth + octave), C MAJOR -> final hit on THE SUN
  lesson  the cave theme again, now in major, ending on G7 so the loop's flourish resolves it
The UI sounds (cards, labels, pops, speech) stay chiptune so it still sounds like the 8-bit channel."""
import sys, math, wave
import numpy as np
from timeline import *

SR = 48000
N = int(round(TOTAL_BEATS * SPB * SR))
rng = np.random.default_rng(11)


def bs(b):
    return int(round(b * SPB * SR))


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def noise(dur):
    return rng.uniform(-1, 1, int(dur * SR))


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(a, 1e-6)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-6))


def adsr(n, a=0.01, d=0.2, s=0.7, r=0.1):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-np.maximum(0, t - a) / max(d, 1e-6)))
    rn = min(n, int(r * SR))
    if rn > 0:
        e[-rn:] *= np.linspace(1, 0, rn)
    return e


def lp1(x, cutoff):
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = (1 - np.exp(-2 * np.pi * c / SR)).tolist()
    xs = x.tolist()
    out = [0.0] * len(xs)
    acc = 0.0
    for i in range(len(xs)):
        acc += a[i] * (xs[i] - acc)
        out[i] = acc
    return np.array(out)


def hp1(x, cutoff):
    return x - lp1(x, cutoff)


music = np.zeros((N, 2))
sfx = np.zeros((N, 2))


def put(bus, b, sig, vol=1.0, pan=0.0):
    i0 = bs(b)
    if i0 >= N or len(sig) == 0:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    i1 = min(N, i0 + len(sig))
    s = sig[:i1 - i0] * vol
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    bus[i0:i1, 0] += s * l * 1.414
    bus[i0:i1, 1] += s * r * 1.414


# ======================= THE 8-BIT ORCHESTRA =======================
def harm(f, n, amps, vib=0.0, vrate=5.0, cents=0.0, seed=0, fmul=None, vdelay=0.18):
    """additive tone: harmonic k gets amps[k-1]; optional delayed vibrato and pitch curve."""
    t = np.arange(n) / SR
    fr = np.full(n, f * 2 ** (cents / 1200.0))
    if vib:
        fr = fr * (1 + vib * np.sin(2 * np.pi * vrate * t) * np.clip((t - vdelay) / 0.35, 0, 1))
    if fmul is not None:
        fr = fr * fmul
    ph = 2 * np.pi * np.cumsum(fr) / SR
    r_ = np.random.default_rng(seed)
    out = np.zeros(n)
    for k, a in enumerate(amps, 1):
        if a < 1e-4 or k * f > 14000:
            continue
        out += a * np.sin(k * ph + r_.uniform(0, 6.283))
    return out


def strings(m, beats, vol=1.0, a=0.12, r=0.3, bright=8.0, vib=0.004, trem=0.0, swell=False, voices=3, s=0.85):
    f = hz(m)
    n = int((beats * SPB + r) * SR)
    K = max(1, min(24, int(12000 / f)))
    amps = [(1.0 / k) * math.exp(-k / bright) for k in range(1, K + 1)]
    out = np.zeros(n)
    for v, dc in enumerate((-7, 0, 6)[:voices]):
        out += harm(f, n, amps, vib=vib, vrate=4.8 + 0.5 * v, cents=dc, seed=m * 7 + v)
    e = adsr(n, a, 0.4, s, r)
    if swell:
        e = e * np.linspace(0.12, 1.0, n) ** 2
    if trem:
        e = e * (0.5 + 0.5 * np.abs(np.sin(np.pi * trem * np.arange(n) / SR)))
    return out / voices * e * vol


def brass(m, beats, vol=1.0, a=0.035, r=0.18, swell=False):
    f = hz(m)
    n = int((beats * SPB + r) * SR)
    t = np.arange(n) / SR
    scoop = 1 - 0.03 * np.exp(-t / 0.035)
    K = max(1, min(30, int(12000 / f)))
    dark = [(1.0 / k) * math.exp(-k / 2.5) for k in range(1, K + 1)]
    brt = [(1.0 / k) * math.exp(-k / 9.0) for k in range(1, K + 1)]
    d = harm(f, n, dark, vib=0.003, fmul=scoop, seed=m)
    bb = harm(f, n, brt, vib=0.003, fmul=scoop, seed=m + 1)
    out = d * adsr(n, a, 0.3, 0.9, r) * 0.8 + bb * adsr(n, a * 1.6, 0.22, 0.5, r) * 0.7
    if swell:
        out = out * np.linspace(0.04, 1.0, n) ** 1.7
    return out * vol


def organ(m, beats, vol=1.0, full=False, r=0.16):
    f0 = hz(m) / 2
    n = int((beats * SPB + r) * SR)
    t = np.arange(n) / SR
    bars = [(1, 0.45), (2, 1.0), (4, 0.6), (6, 0.32), (8, 0.32)]
    if full:
        bars += [(3, 0.25), (12, 0.18), (16, 0.15)]
    out = np.zeros(n)
    for k, a in bars:
        if k * f0 > 14000:
            continue
        out += a * np.sin(2 * np.pi * k * f0 * t + k)
        out += 0.4 * a * np.sin(2 * np.pi * k * f0 * 1.0018 * t + 2 * k)
    return out * adsr(n, 0.012, 0.4, 0.9, r) * vol * 0.55


def harp(m, vol=1.0, tau=0.9, K=10):
    f = hz(m)
    n = int(tau * 3.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, K + 1):
        if k * f > 13000:
            break
        out += (1.0 / k ** 1.3) * np.sin(2 * np.pi * k * f * (1 + 0.0003 * k * k) * t + k) * \
            np.exp(-t / (tau / (1 + 0.45 * (k - 1))))
    att = np.minimum(1.0, t / 0.003)
    return out * att * vol


def pizz(m, vol=1.0):
    return harp(m, vol, tau=0.22, K=6)


def timpani(m, vol=1.0, dur=2.4):
    f = hz(m)
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 0.06 * np.exp(-t / 0.03))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = (np.sin(ph) * np.exp(-t / 1.0) + 0.5 * np.sin(1.504 * ph) * np.exp(-t / 0.5)
         + 0.32 * np.sin(1.742 * ph) * np.exp(-t / 0.35) + 0.22 * np.sin(2.0 * ph) * np.exp(-t / 0.3)
         + 0.14 * np.sin(2.245 * ph) * np.exp(-t / 0.2))
    th = np.zeros(n)
    th[:int(0.06 * SR)] = lp1(noise(0.06), 700)
    s = s + th * 2.2 * np.exp(-t / 0.015)
    return s * np.minimum(1.0, t / 0.002) * vol


def cymbal(vol=1.0, dur=2.6, swell=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = hp1(noise(dur), 2500)
    r_ = np.random.default_rng(int(dur * 100) + int(swell * 10))
    for _ in range(14):
        fq = r_.uniform(3000, 9500)
        x += 0.08 * np.sin(2 * np.pi * fq * t + r_.uniform(0, 6))
    if swell:          # suspended cymbal roll: grows into the downbeat
        e = (t / dur) ** 2.2
    else:
        e = np.minimum(1.0, t / 0.003) * np.exp(-t / 0.9)
    return x * e * vol


def bell(m, vol=1.0, dur=1.2):
    f = hz(m)
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / (dur / 3)) + 0.3 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.12) \
        + 0.15 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.2)
    return s * np.minimum(1.0, t / 0.002) * vol


# ======================= THE SCORE (C minor -> C major) =======================
CH = [  # b0, b1, bass (midi), arp tones low->high
    (4, 8, 36, [67, 72, 75]), (8, 10, 34, [67, 72, 75]), (10, 12, 32, [68, 72, 75]),
    (12, 14, 29, [68, 72, 77]), (14, 16, 31, [67, 71, 77]),
    (16, 20, 36, [67, 72, 75]), (20, 24, 32, [68, 72, 75]), (24, 26, 29, [68, 72, 77]), (26, 28, 31, [67, 71, 77]),
    (28, 30, 36, [67, 72, 75]), (30, 32, 29, [68, 73, 77]), (32, 34, 36, [67, 72, 75]), (34, 36, 31, [67, 71, 74]),
    (36, 38, None, [67, 72, 75]), (38, 40, None, [68, 72, 77]),
    (40, 44, 36, [72, 75, 79]), (44, 46, 32, [72, 75, 80]), (46, 48, 34, [74, 77, 82]), (48, 51.75, 31, [74, 79, 83]),
    # the return: back into the dark, back to C minor
    (66, 68, 36, [67, 72, 75]), (68, 70, 32, [68, 72, 75]), (70, 72, 31, [67, 71, 74]),
    # the lesson: the cave theme in C major
    (72, 74, 36, [67, 72, 76]), (74, 76, 33, [69, 72, 76]), (76, 78, 29, [69, 72, 77]), (78, 80, 31, [67, 71, 77]),
]
MELODY = [  # the shadows tune (violins), then its major reprise in the lesson
    (16, 79, 1.5), (17.5, 79, 0.5), (18, 80, 1.0), (19, 79, 1.0),
    (20, 84, 1.5), (21.5, 82, 0.5), (22, 80, 1.0), (23, 79, 1.0),
    (24, 77, 1.0), (25, 80, 1.0), (26, 79, 0.75), (26.75, 77, 0.25), (27, 74, 1.0),
    (28, 75, 2.0), (30, 77, 2.0),
    (72, 79, 1.5), (73.5, 79, 0.5), (74, 81, 1.0), (75, 79, 1.0), (76, 77, 1.5), (77.5, 76, 0.5), (78, 74, 2.0),
]


def arp_vol(b):
    if b < 16:
        return 0.15
    if b < 28:
        return 0.12
    if b < 40:
        return 0.13
    if b < 52:
        return 0.12 + 0.05 * seg(b, 44, 51.75)
    return 0.12


def build_music():
    # ---- HOOK: organ flourish + pedal + timpani
    fl = [(0, 79, 0.125), (0.125, 77, 0.125), (0.25, 79, 1.0),
          (1.25, 77, 0.125), (1.375, 75, 0.125), (1.5, 74, 0.125), (1.625, 72, 0.125), (1.75, 71, 0.25),
          (2.0, 72, 1.75)]
    for (b, m, d) in fl:
        put(music, b, organ(m, d, r=0.05 if d < 0.2 else 0.2), 0.30)
        put(music, b, organ(m - 12, d, r=0.05 if d < 0.2 else 0.2), 0.24)
    for m in (48, 51, 55, 60):
        put(music, 2.0, organ(m, 1.75, r=0.4), 0.14)
    for m in (24, 36):
        put(music, 0.0, organ(m, 3.75, r=0.5), 0.22)
    put(music, 0.0, timpani(36), 0.55)
    for j in range(8):
        put(music, 1.5 + j * 0.0625, timpani(31, dur=0.6), 0.10 + 0.05 * j)
    put(music, 2.0, timpani(36), 0.7)
    put(music, 2.0, cymbal(dur=2.6), 0.22, pan=0.3)
    for m in (36, 43):
        put(music, 2.0, strings(m, 1.75, a=0.02, r=0.6, bright=5), 0.14, pan=-0.2)

    # ---- chords: bass, pads, harp arpeggios
    for (b0, b1, bass_m, tones) in CH:
        L = b1 - b0
        if bass_m is not None:
            pv = 0.09 if b0 < 16 else 0.11
            put(music, b0, strings(bass_m + 12, L, a=0.15, r=0.35, bright=5), pv, pan=-0.25)
            put(music, b0, strings(bass_m, L, a=0.2, r=0.4, bright=3.5, voices=2), pv * 0.9, pan=-0.1)
        build = 44 <= b0 < 52
        pad_v = 0.030 if b0 < 16 else 0.040 if b0 < 28 else 0.045 if b0 < 64 else 0.035
        if 28 <= b0 < 36:
            pad_v = 0.05
        for m in tones:
            put(music, b0, strings(m - 12, L, a=0.25 if not build else 0.1, r=0.4, bright=7,
                                   trem=13 if (build or 32 <= b0 < 36) else 0.0, swell=build),
                pad_v * (1.6 if build else 1.0), pan=0.2)
        # harp: triplets; the build turns them into rising sextuplets
        b = float(b0)
        while b < b1 - 1e-6:
            if b >= 46:
                up = 12 if b >= 49 else 0
                pat = [tones[0], tones[1], tones[2], tones[0] + 12, tones[2], tones[1]]
                for j, m in enumerate(pat):
                    put(music, b + j / 6.0, harp(m + up, tau=0.5), arp_vol(b) * 0.8, pan=-0.35)
            else:
                for j, m in enumerate(tones):
                    put(music, b + j / 3.0, harp(m, tau=0.9), arp_vol(b), pan=-0.35)
            b += 1.0
    # walking bass while he runs for the tunnel
    for (b, m) in ((36, 36), (37, 38), (38, 39), (39, 41)):
        put(music, b, strings(m + 12, 1.0, a=0.03, r=0.2, bright=5), 0.13, pan=-0.25)
        put(music, b, pizz(m, 1.0), 0.45, pan=-0.1)
    # pizzicato on every beat while the shadows step across the wall
    for b in range(16, 28):
        root = [c for c in CH if c[0] <= b < c[1]][0][2]
        put(music, float(b), pizz(root + (12 if b % 2 == 0 else 19)), 0.30, pan=0.1)

    # ---- melody (violins)
    for (b, m, d) in MELODY:
        v = 0.15 if b < 64 else 0.11
        put(music, b, strings(m, d, a=0.06, r=0.35, bright=11, vib=0.006, voices=2, s=0.9), v, pan=0.15)

    # ---- the fire / the chain
    for j in range(8):
        put(music, 27.5 + j * 0.0625, timpani(31, dur=0.6), 0.08 + 0.04 * j)
    put(music, 28.0, timpani(36), 0.6)
    put(music, 28.0, cymbal(dur=2.0), 0.10, pan=0.3)
    for m in (60, 63, 67, 72):                       # 32: stab when the chain snaps
        put(music, 32.0, brass(m, 0.6), 0.16, pan=0.25)
        put(music, 32.0, strings(m - 12, 0.5, a=0.01, r=0.3, bright=10), 0.08)
    put(music, 32.0, timpani(36), 0.8)
    put(music, 32.0, cymbal(), 0.30, pan=0.3)
    for m in (86, 91):                               # 34: the fire is blinding
        put(music, 34.0, strings(m, 1.5, a=0.02, r=0.5, bright=14, trem=16, s=0.5), 0.06, pan=0.3)
    put(music, 34.0, timpani(31), 0.45)

    # ---- the climb: every footstep is a timpani hit (alternating C / G), getting louder
    for j, sb in enumerate(STEPS):
        put(music, sb, timpani(36 if j % 2 == 0 else 31, dur=1.4), 0.32 + 0.30 * seg(sb, 40, 51.5))
    for j in range(8):                               # final roll into the silence
        put(music, 50.75 + j * 0.125, timpani(31, dur=0.5), 0.14 + 0.04 * j)
    for (b, m, d) in ((44, (56, 60, 63), 2.0), (46, (58, 62, 65), 2.0), (48, (55, 59, 62, 65), 3.75)):
        for mm in m:
            put(music, b, brass(mm, d, swell=True, r=0.05), 0.07 if b < 48 else 0.10, pan=0.25)
    for (b, m, d) in ((48, 79, 1.0), (49, 80, 0.5), (49.5, 81, 0.5), (50, 82, 0.5), (50.5, 83, 1.25)):
        put(music, b, strings(m, d, a=0.04, r=0.05, bright=12, vib=0.005, voices=2), 0.14, pan=0.15)
        put(music, b, strings(m - 12, d, a=0.04, r=0.05, bright=9, voices=2), 0.09, pan=0.15)
    put(music, 49.0, cymbal(dur=2.75 * SPB, swell=1.0), 0.22, pan=0.3)

    # ---- DROP: sunrise fanfare in C major
    for m in (24, 36):
        put(music, 52.0, organ(m, 8.0, r=0.3), 0.20)
    for m in (36, 48):
        put(music, 52.0, strings(m, 8.0, a=0.05, r=0.4, bright=4), 0.12, pan=-0.2)
    put(music, 52.0, timpani(36), 1.0)
    put(music, 52.0, cymbal(), 0.40, pan=0.3)
    for (b, m, d) in ((52, 72, 1.0), (53, 79, 1.0), (54, 84, 1.5)):
        put(music, b, brass(m, d), 0.34, pan=0.2)
        put(music, b, brass(m - 12, d), 0.24, pan=-0.1)
        if b > 52:
            put(music, b, timpani(36 if m == 84 else 31, dur=1.6), 0.7)
    for m in (48, 55, 60):                           # horns hold the chord under the fanfare
        put(music, 52.0, brass(m, 3.5, r=0.1), 0.09, pan=-0.2)
    for m in (60, 64, 67, 72):
        put(music, 52.0, strings(m, 3.5, a=0.03, r=0.2, bright=10, trem=13), 0.07, pan=0.25)
    for j, m in enumerate((60, 64, 67, 72, 76, 79, 84, 88, 91, 96)):   # harp glissando up into the light
        put(music, 52.0 + j * 0.05, harp(m, tau=1.2), 0.12, pan=-0.35)
    for m in (64, 67, 72):
        put(music, 55.5, brass(m, 0.25, r=0.06), 0.16, pan=0.2)
    for m in (60, 64, 67, 72, 76):
        put(music, 56.0, brass(m, 2.0), 0.14, pan=0.2)
    for m in (52, 55, 60, 64, 67, 72):
        put(music, 52.0 if m < 60 else 56.0, strings(m, 4.0, a=0.08, r=0.3, bright=8), 0.06, pan=0.15)
    put(music, 56.0, timpani(36), 0.9)
    put(music, 56.0, cymbal(), 0.35, pan=0.3)
    for j in range(8):                               # timpani pounding: C G C G ...
        put(music, 56.0 + 0.25 * j, timpani(36 if j % 2 == 0 else 31, dur=1.0), 0.75)
    for (b, m, d) in ((58, 72, 0.5), (58.5, 79, 0.5), (59, 84, 1.0)):
        put(music, b, brass(m, d), 0.26, pan=0.2)
        put(music, b, brass(m - 12, d), 0.16, pan=-0.1)
    for m in (55, 59, 62, 65):
        put(music, 58.0, strings(m, 2.0, a=0.1, r=0.05, bright=9, swell=True), 0.10, pan=0.15)
    for j, m in enumerate((79, 81, 83, 84, 86, 88, 89, 91)):     # string run up into the sun
        put(music, 59.0 + 0.125 * j, strings(m, 0.125, a=0.008, r=0.06, bright=12, voices=2), 0.15, pan=0.15)
    for j in range(8):
        put(music, 59.0 + j * 0.125, timpani(31, dur=0.6), 0.25 + 0.07 * j)
    put(music, 59.0, cymbal(dur=SPB, swell=1.0), 0.32, pan=0.3)

    # ---- FINAL HIT: THE SUN
    for m in (36, 48, 55, 60, 64, 67, 72, 79):
        put(music, 60.0, organ(m, 3.5, full=True, r=1.2), 0.10)
    put(music, 60.0, organ(24, 3.5, r=1.2), 0.20)
    for m in (60, 64, 67, 72, 76):
        put(music, 60.0, brass(m, 2.5, r=0.6), 0.14, pan=0.2)
    for m in (48, 55, 64, 72, 76, 79, 84):
        put(music, 60.0, strings(m, 3.5, a=0.02, r=1.0, bright=9), 0.06, pan=0.15)
    put(music, 60.0, timpani(36), 1.0)
    put(music, 60.0, cymbal(dur=3.0), 0.5, pan=0.3)
    for j, m in enumerate((84, 88, 91, 96, 91, 88, 84, 88, 91, 96, 100, 96)):
        put(music, 60.5 + 0.25 * j, bell(m, dur=1.0), 0.07 * (0.93 ** j), pan=0.4 * math.sin(j))

    # ---- THE RETURN: the harp falls back down into the dark (the rise at 52, reversed, in minor)
    for j, m in enumerate((96, 91, 87, 84, 79, 75, 72, 67, 63, 60)):
        put(music, 64.75 + j * 0.06, harp(m, tau=1.0), 0.10, pan=-0.35)
    put(music, 66.0, timpani(36), 0.5)
    # 70: "...and they'd kill him for it": low brass + timpani on the dominant, resolved at the lesson
    for m in (43, 50, 53, 59):
        put(music, 70.0, brass(m, 1.6, r=0.4), 0.13, pan=0.2)
    put(music, 70.0, timpani(31), 0.8)
    put(music, 70.0, cymbal(dur=2.0), 0.16, pan=0.3)
    put(music, 72.0, timpani(36), 0.45)
    for m in (60, 64, 67):
        put(music, 72.0, strings(m, 4.0, a=0.3, r=0.6, bright=9), 0.05, pan=0.2)


def music_fx():
    """the build opens up: a low-pass sweep from 44 to the silence."""
    a, c = bs(43.0), bs(52.0)
    bt = np.arange(a, c) / SR / SPB
    cut = np.where(bt < 44, 16000, 1800 * (16000 / 1800) ** np.clip((bt - 44) / 7.75, 0, 1))
    for ch in range(2):
        music[a:c, ch] = lp1(music[a:c, ch], cut)


# ======================= SOUND EFFECTS =======================
def blip(m, dur=0.07, duty=0.25, slide=0.0):
    f = hz(m)
    t = np.arange(int(dur * SR)) / SR
    fr = f * (2 ** (slide * t / max(dur, 1e-6)))
    ph = np.cumsum(fr) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0) * env(len(t), a=0.001, d=dur / 2.5)


def thump(f0=110, f1=40, dur=0.25):
    t = np.arange(int(dur * SR)) / SR
    fr = f0 * (f1 / f0) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(len(t), a=0.001, d=dur / 3)


def whoosh(dur, f0=300, f1=4000, vol=1.0):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    cut = f0 * (f1 / f0) ** t
    x = lp1(noise(dur), cut)
    x = x - lp1(x, cut * 0.25)
    return x * np.sin(np.pi * t) ** 1.5 * vol * 2.5


def clink(seed, vol=1.0):
    """chain links knocking together: short metallic partials, 2-3 quick hits."""
    r_ = np.random.default_rng(seed)
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    f0 = [2093.0, 3136.0, 2637.0][seed % 3]         # C7 / G7 / E7: the chains are tuned to the key
    for h in range(r_.integers(2, 4)):
        o = int(r_.uniform(0, 0.07) * SR) if h else 0
        tt = t[:n - o]
        s = np.zeros(n - o)
        for ratio, tau, a in ((1.0, 0.09, 1.0), (1.58, 0.05, 0.5), (2.31, 0.04, 0.35), (3.12, 0.025, 0.25)):
            s += a * np.sin(2 * np.pi * f0 * ratio * (1 + r_.uniform(-0.01, 0.01)) * tt) * np.exp(-tt / tau)
        out[o:] += s * (0.6 ** h)
    return out * vol


def crackle(b0, b1, level):
    """fire: random pops + a soft roar."""
    n = bs(b1) - bs(b0)
    r_ = np.random.default_rng(int(b0 * 10))
    x = lp1(rng.uniform(-1, 1, n), 380) * 0.5
    x *= 0.7 + 0.3 * np.sin(np.linspace(0, 40, n)) ** 2
    nt = int((b1 - b0) * SPB * 9)
    for _ in range(nt):
        p = r_.integers(0, max(1, n - 600))
        L = int(r_.uniform(60, 400))
        x[p:p + L] += r_.uniform(-1, 1, L) * np.exp(-np.arange(L) / (L / 4)) * r_.uniform(0.2, 1.0) ** 2 * 0.9
    put(sfx, b0, x * level, 1.0, pan=0.25)


def say(text, seed):
    """chiptune 'voice': one blip per syllable-ish."""
    r_ = np.random.default_rng(seed)
    n_syl = max(2, len(text.replace(' ', '')) // 2)
    out = np.zeros(int((n_syl * 0.07 + 0.1) * SR))
    for j in range(n_syl):
        m = int(r_.choice([72, 74, 76, 79])) + (3 if j == n_syl - 1 else 0)
        s = blip(m, 0.055, 0.5, slide=0.1)
        o = int(j * 0.07 * SR)
        out[o:o + len(s)] += s
    return out


def build_sfx():
    crackle(3.5, 15.0, 0.30)
    crackle(15.0, 27.0, 0.18)
    crackle(27.0, 40.0, 0.36)
    crackle(40.0, 46.0, 0.12)
    crackle(65.5, 72.0, 0.30)
    label_n = 0
    for (b, name, k) in EVENTS:
        if name == 'card_pop':
            if k.get('big'):
                put(sfx, b, blip(76, 0.06), 0.18)
                put(sfx, b + 0.1, blip(81, 0.09), 0.18)
                put(sfx, b + 0.2, blip(88, 0.12), 0.18)
            else:
                put(sfx, b, blip(79, 0.05), 0.16)
                put(sfx, b + 0.08, blip(84, 0.08), 0.16)
                put(sfx, b, thump(160, 70, 0.12), 0.2)
        elif name == 'sub_pop':
            put(sfx, b, blip(72, 0.05, 0.5), 0.13)
            put(sfx, b + 0.08, blip(76, 0.07, 0.5), 0.13)
        elif name == 'label':
            m = [79, 81, 84, 79, 81, 84, 86, 88][label_n % 8]
            label_n += 1
            put(sfx, b, blip(m, 0.05, 0.125), 0.13, pan=0.2)
            put(sfx, b + 0.2, blip(m + 7, 0.05, 0.125), 0.08, pan=0.2)
        elif name == 'clink':
            put(sfx, b, clink(k['j']), 0.07 if 15 <= b < 27 else 0.10, pan=-0.4)
        elif name == 'zoom_in':
            put(sfx, b, whoosh(0.6, 200, 2500), 0.18)
        elif name == 'dive':
            put(sfx, b, whoosh(1.6 * SPB, 3000, 250), 0.30)
            put(sfx, b, thump(70, 30, 1.2), 0.25)
        elif name == 'cut':
            put(sfx, b - 0.12, whoosh(0.16, 900, 4200), 0.07)
        elif name == 'dissolve':
            put(sfx, b, whoosh(0.5, 600, 6000), 0.10)
            for j, m in enumerate((84, 88, 91, 96)):
                put(sfx, b + j * 0.08, bell(m, dur=0.5), 0.035)
        elif name == 'say':
            put(sfx, b, say(k['text'], int(b * 10)), 0.11, pan=-0.2 + 0.2 * k['who'])
        elif name == 'reveal':
            put(sfx, b - 0.5, whoosh(0.5 * SPB + 0.1, 300, 5000), 0.16)
        elif name == 'snap':
            put(sfx, b, hp1(noise(0.03), 2000) * env(int(0.03 * SR), d=0.006), 0.5)
            for j in range(5):
                put(sfx, b + 0.05 + j * 0.11, clink(40 + j), 0.16 * 0.8 ** j, pan=-0.3 + 0.1 * j)
            put(sfx, b, thump(120, 40, 0.3), 0.3)
        elif name == 'bright':
            x = hp1(noise(0.9), 5000) * np.linspace(1, 0, int(0.9 * SR)) ** 2
            put(sfx, b, x, 0.10, pan=0.3)
        elif name == 'run':
            put(sfx, b, thump(140, 70, 0.07), 0.10)
            put(sfx, b, lp1(noise(0.04), 2500) * env(int(0.04 * SR), d=0.01), 0.05)
        elif name == 'step':
            put(sfx, b, lp1(noise(0.06), 3000) * env(int(0.06 * SR), d=0.015), 0.08, pan=0.1)
        elif name == 'blind':
            x = hp1(noise(1.2), 3000) * np.exp(-np.arange(int(1.2 * SR)) / SR / 0.35)
            put(sfx, b, x, 0.08)
        elif name == 'bloom_pop':
            m = [72, 76, 79, 84, 76, 79, 84, 88][k['j']]
            put(sfx, b, blip(m + 12, 0.06, 0.25, slide=0.3), 0.07, pan=-0.6 + 0.17 * k['j'])
        elif name == 'laugh':        # "HA HA HA" from the prisoners
            for q in range(3):
                put(sfx, b + q * 0.1, blip(76 - 2 * q - 3 * k['j'], 0.07, 0.5, slide=-0.25), 0.09,
                    pan=-0.3 + 0.2 * k['j'])
        elif name == 'doom':
            put(sfx, b, thump(80, 30, 0.8), 0.25)
        elif name == 'walk':
            put(sfx, b, lp1(noise(0.05), 1800) * env(int(0.05 * SR), d=0.012), 0.05)
        elif name == 'follow_pop':
            for j, m in enumerate((76, 81, 84, 88)):
                put(sfx, b + j * 0.0833, blip(m, 0.08, 0.5), 0.12)
        elif name == 'finale':
            r_ = np.random.default_rng(60)
            for j in range(14):
                bb = b + 0.1 + j * 0.11 + r_.uniform(0, 0.05)
                put(sfx, bb, blip(int(r_.choice([84, 88, 91, 96])) + 12, 0.03, 0.125), 0.045 * (0.9 ** j),
                    pan=float(r_.uniform(-0.8, 0.8)))


# ======================= reverb =======================
def _comb(x, D, g):
    y = x.copy()
    for k in range(D, len(y), D):
        e = min(len(y), k + D)
        y[k:e] += g * y[k - D:k - D + (e - k)]
    return y


def _allpass(x, D, g):
    z = -g * x
    z[D:] += x[:-D]
    y = z.copy()
    for k in range(D, len(y), D):
        e = min(len(y), k + D)
        y[k:e] += g * y[k - D:k - D + (e - k)]
    return y


def hall(x, spread=0.0, big=True):
    acc = np.zeros_like(x)
    combs = ((50.3, 0.84), (56.9, 0.83), (61.7, 0.82), (68.3, 0.81)) if big else \
        ((23.1, 0.70), (29.3, 0.68), (33.7, 0.66), (37.9, 0.64))
    for ms, g in combs:
        acc += _comb(x, int((ms + spread) * SR / 1000), g)
    acc = _allpass(acc, int(6.1 * SR / 1000), 0.6)
    acc = _allpass(acc, int(2.3 * SR / 1000), 0.6)
    return acc * 0.25


def stereo_hall(bus, big=True, pre_lp=6500):
    return np.stack([hall(lp1(bus[:, 0], pre_lp), 0.0, big), hall(lp1(bus[:, 1], pre_lp), 1.7, big)], axis=1)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
    build_music()
    music_fx()
    build_sfx()
    # hall reverb; the build's tail is cut at the silence so the drop lands clean
    cut = bs(51.75)
    pre = music.copy()
    pre[cut:] = 0
    post = music.copy()
    post[:cut] = 0
    wet = stereo_hall(pre)
    wet[cut:] = 0
    wet += stereo_hall(post)
    swet = stereo_hall(sfx, big=False, pre_lp=8000)
    bt = np.arange(N) / SR / SPB
    gain = np.select([bt < 4, bt < 16, bt < 28, bt < 40, bt < 44, bt < 52, bt < 64],
                     [0.95, 0.88, 0.88, 0.85, 0.82, 0.78 + 0.12 * np.clip((bt - 44) / 7.75, 0, 1), 1.0], 0.95)
    mixd = (music + wet * 0.32) * gain[:, None] + (sfx + swet * 0.25) * 1.0
    # the half-beat before the drop is silent
    s0, s1 = bs(51.75), bs(52.0)
    mixd[s0:s0 + 480] *= np.linspace(1, 0, 480)[:, None]
    mixd[s0 + 480:s1] = 0.0
    mixd = np.tanh(mixd * 1.1) / np.tanh(1.1)
    mixd = mixd / np.abs(mixd).max() * 0.89
    print(f'rms {20 * np.log10(np.sqrt((mixd ** 2).mean())):.1f} dBFS')
    for a, c in ((0, 4), (4, 16), (16, 28), (28, 32), (32, 40), (40, 44), (44, 48), (48, 51.75), (51.75, 52),
                 (52, 56), (56, 60), (60, 64), (64, 68), (68, 72), (72, 76), (76, 80)):
        s = mixd[bs(a):bs(c)]
        print(f'  beats {a:>5}-{c:<5} mix {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f} dB')
    pcm = (mixd * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out)


if __name__ == '__main__':
    main()
