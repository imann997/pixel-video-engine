"""Chiptune score + frame-synced sound effects for the lock video.
Every SFX comes from timeline.EVENTS (same beats as the pictures) and is tuned to A minor,
so the effects sit inside the music.   python audio.py audio.wav
"""
import sys, math, wave
import numpy as np
from timeline import *

SR = 48000
N = int(TOTAL_BEATS * SPB * SR)
rng = np.random.default_rng(3)


def bs(b):            # beat -> sample index
    return int(round(b * SPB * SR))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def t_arr(dur):
    return np.arange(int(dur * SR)) / SR


# ---------------- oscillators ----------------
def pulse(f, dur, duty=0.5, slide=0.0):
    t = t_arr(dur)
    fr = f * (2 ** (slide * t / max(dur, 1e-6)))     # slide in octaves over dur
    ph = np.cumsum(fr) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def tri(f, dur, slide=0.0):
    t = t_arr(dur)
    fr = f * (2 ** (slide * t / max(dur, 1e-6)))
    ph = np.cumsum(fr) / SR
    return 2 * np.abs(2 * (ph % 1.0) - 1) - 1


def sine(f, dur, slide=0.0, f_end=None):
    t = t_arr(dur)
    if f_end is not None:
        fr = f * (f_end / f) ** (t / max(dur, 1e-6))
    else:
        fr = f * (2 ** (slide * t / max(dur, 1e-6)))
    ph = np.cumsum(fr) / SR
    return np.sin(2 * np.pi * ph)


def noise(dur):
    return rng.uniform(-1, 1, int(dur * SR))


def env(n, a=0.002, d=0.1, s=0.0, r=0.0, hold=0.0):
    """attack / exponential decay to sustain."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    dec = np.exp(-(t - a - hold).clip(0) / max(d, 1e-6))
    e = e * (s + (1 - s) * dec)
    if r > 0:
        tail = int(r * SR)
        if tail < n:
            e[-tail:] *= np.linspace(1, 0, tail)
    return e


def lp1(x, cutoff):
    """one-pole lowpass (cutoff may be array)."""
    y = np.empty_like(x)
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR)
    acc = 0.0
    xs = x.tolist()
    al = a.tolist()
    out = [0.0] * len(xs)
    for i in range(len(xs)):
        acc += al[i] * (xs[i] - acc)
        out[i] = acc
    return np.array(out)


def hp1(x, cutoff):
    return x - lp1(x, cutoff)


# ---------------- buses ----------------
music = np.zeros((N, 2))
sfx = np.zeros((N, 2))


def put(bus, b_or_s, sig, vol=1.0, pan=0.0, is_sample=False):
    i0 = b_or_s if is_sample else bs(b_or_s)
    if i0 >= N or len(sig) == 0:
        return
    i1 = min(N, i0 + len(sig))
    s = sig[:i1 - i0] * vol
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    bus[i0:i1, 0] += s * l * 1.414
    bus[i0:i1, 1] += s * r * 1.414


# ---------------- music ----------------
A_MIN_PENTA = [57, 60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88]
CHORDS = [(57, [57, 60, 64]), (53, [53, 57, 60]), (60, [60, 64, 67]), (55, [55, 59, 62])]  # Am F C G


def chord_at(b):
    return CHORDS[int(b // 4) % 4]


def layer_level(b, name):
    """which instruments play when: builds with every x2 FASTER."""
    hook = b < 2.5 or b >= 52.0
    if hook:
        return 1.0
    if b < 6.0:
        return {'pad': 0.8}.get(name, 0.0) if b >= 4.3 else 0.0
    sec = 0 if b < 14 else 1 if b < 22 else 2 if b < 30 else 3 if b < 38 else 4 if b < 46 else 5
    plan = {
        'pad':   [1, 1, 0.8, 0.6, 0.4, 0.3],
        'bass':  [0.7, 1, 1, 1, 1, 1],
        'hat':   [0.5, 0.8, 1, 1, 1, 1],
        'kick':  [0, 0, 1, 1, 1, 1],
        'snare': [0, 0, 0, 1, 1, 1],
        'arp':   [0, 0, 0.6, 0.9, 1, 1],
        'lead':  [0, 0, 0, 0, 1, 1],
    }
    return plan.get(name, [0] * 6)[sec]


def music_cutoff(b):
    if b < 2.5 or b >= 52:
        return 16000
    if b >= 46:                       # build: filter sweeps wide open into the drop
        t = min(1.0, (b - 46) / 5.75)
        return 2200 * (16000 / 2200) ** (t ** 1.6)
    if b < 14:
        return 900
    if b < 22:
        return 1600
    if b < 30:
        return 3200
    if b < 38:
        return 6000
    return 12000


LEAD = [  # (beat offset within 8-beat phrase, midi, length beats)
    (0, 69, 0.5), (0.5, 72, 0.5), (1, 76, 0.75), (2, 74, 0.5), (2.5, 72, 0.5), (3, 69, 0.75),
    (4, 67, 0.5), (4.5, 69, 0.5), (5, 72, 0.5), (5.5, 74, 0.5), (6, 76, 1.0), (7, 79, 0.5), (7.5, 76, 0.5),
]


def build_music():
    step = 0.25
    nsteps = int(TOTAL_BEATS / step)
    for k in range(nsteps):
        b = k * step
        if b >= 46.0:          # ALL TOGETHER onwards is scored by build_climax()
            break
        root, tones = chord_at(b)
        beat_in_bar = b % 4
        # pad: soft square chord, re-struck each bar
        if beat_in_bar == 0 and layer_level(b, 'pad') > 0:
            for m in tones:
                s = pulse(hz(m), 4 * SPB, duty=0.5) * env(int(4 * SPB * SR), a=0.25, d=1.8, s=0.35, r=0.3)
                put(music, b, s, 0.035 * layer_level(b, 'pad'), pan=(m - 60) / 30)
        # bass: 8ths, root/octave bounce
        if (k % 2 == 0) and layer_level(b, 'bass') > 0:
            pat = [0, 0, 12, 0, 0, 12, 7, 12]
            m = root - 12 + pat[int(b * 2) % 8]
            s = tri(hz(m), 0.24) * env(int(0.24 * SR), a=0.003, d=0.12, s=0.5, r=0.03)
            put(music, b, s, 0.30 * layer_level(b, 'bass'))
        # arp: 16ths over chord tones
        if layer_level(b, 'arp') > 0:
            seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
            m = seq[k % 8] + 12
            s = pulse(hz(m), 0.11, duty=0.25) * env(int(0.11 * SR), a=0.002, d=0.05)
            put(music, b, s, 0.06 * layer_level(b, 'arp'), pan=0.35 if k % 2 else -0.35)
        # lead
        if layer_level(b, 'lead') > 0:
            ph = b % 8
            for (o, m, L) in LEAD:
                if abs(ph - o) < 1e-6:
                    dur = L * SPB
                    s = pulse(hz(m + 12), dur, duty=0.5) * env(int(dur * SR), a=0.004, d=0.25, s=0.55, r=0.04)
                    vib = 1 + 0.004 * np.sin(2 * np.pi * 6 * t_arr(dur))
                    put(music, b, s * vib, 0.075 * layer_level(b, 'lead'), pan=0.1)
        # drums
        if beat_in_bar in (0.0, 2.0) or (beat_in_bar == 2.5 and int(b // 4) % 2 == 1):
            if layer_level(b, 'kick') > 0:
                s = sine(150, 0.16, f_end=42) * env(int(0.16 * SR), a=0.001, d=0.07)
                put(music, b, s, 0.55 * layer_level(b, 'kick'))
        if beat_in_bar in (1.0, 3.0) and layer_level(b, 'snare') > 0:
            n = hp1(noise(0.14), 1200) * env(int(0.14 * SR), a=0.001, d=0.05)
            tone = sine(190, 0.14, f_end=150) * env(int(0.14 * SR), a=0.001, d=0.04)
            put(music, b, n * 0.6 + tone * 0.5, 0.32 * layer_level(b, 'snare'))
        if layer_level(b, 'hat') > 0:
            sec_slow = b < 22
            if (sec_slow and k % 2 == 0) or (not sec_slow):
                acc = 1.0 if k % 2 == 0 else 0.6
                n = hp1(noise(0.03), 7000) * env(int(0.03 * SR), a=0.0005, d=0.012)
                put(music, b, n, 0.10 * acc * layer_level(b, 'hat'), pan=0.25)
    # crash on the loop point
    put(music, 0.0, crash(1.6), 0.16)
    build_climax()


# ---------------- climax: build -> silence -> drop -> final hit -> lead back to the loop ----------------
AMAJ, FMAJ, GMAJ, EMAJ = (57, [57, 61, 64]), (53, [53, 57, 60]), (55, [55, 59, 62]), (52, [52, 56, 59])


def crash(dur=1.6):
    return hp1(noise(dur), 5000) * env(int(dur * SR), a=0.001, d=dur / 3.2)


def kick(vol=0.55, b=None):
    put(music, b, sine(150, 0.18, f_end=40) * env(int(0.18 * SR), a=0.001, d=0.08), vol)


def snare(b, vol, f=190):
    n = hp1(noise(0.14), 1200) * env(int(0.14 * SR), a=0.001, d=0.05)
    tone = sine(f, 0.14, f_end=f * 0.8) * env(int(0.14 * SR), a=0.001, d=0.04)
    put(music, b, n * 0.6 + tone * 0.5, vol)


def hat(b, vol, open_=False, pan=0.25):
    d = 0.14 if open_ else 0.03
    n = hp1(noise(d), 7000) * env(int(d * SR), a=0.0005, d=0.05 if open_ else 0.012)
    put(music, b, n, vol, pan=pan)


def bass(b, m, dur, vol=0.30):
    s = tri(hz(m), dur) * env(int(dur * SR), a=0.003, d=dur / 2, s=0.5, r=0.02)
    put(music, b, s, vol)


def pad(b, tones, dur, vol, a=0.02, d=1.5, s=0.4, duty=0.5):
    for m in tones:
        x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=a, d=d, s=s, r=min(0.3, dur / 3))
        put(music, b, x, vol, pan=(m - 62) / 30)


def lead_note(b, m, L, vol, pan=0.1, duty=0.5, echo=True):
    dur = L * SPB
    x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=0.004, d=0.3, s=0.6, r=0.03)
    x = x * (1 + 0.004 * np.sin(2 * np.pi * 6 * t_arr(dur)))
    put(music, b, x, vol, pan=pan)
    if echo:   # dotted-8th echo, other side
        put(music, b + 0.75, x, vol * 0.3, pan=-pan * 4)


def build_climax():
    # ---- BUILD 46 -> 51.75 (ALL TOGETHER): F, G, E major; everything doubles up ----
    def bchord(b):
        return FMAJ if b < 48 else GMAJ if b < 50 else EMAJ
    for b0, ch in ((46, FMAJ), (48, GMAJ), (50, EMAJ)):
        pad(b0, ch[1] + [ch[1][0] + 12], 2 * SPB if b0 < 50 else 1.75 * SPB, 0.03 + 0.006 * (b0 - 46),
            a=0.05, d=1.0, s=0.6)
    k = 0
    b = 46.0
    while b < 51.75 - 1e-9:
        root, tones = bchord(b)
        prog = (b - 46) / 5.75                         # 0 -> 1 across the build
        # bass: 8ths, then 16ths for the last stretch
        if b < 50 and k % 2 == 0:
            bass(b, root - 12 + (12 if (k // 2) % 2 else 0), 0.24, 0.30)
        elif b >= 50:
            bass(b, root - 12 + (12 if k % 2 else 0), 0.12, 0.30)
        # arp: 16ths, climbing an octave into the last chord
        seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
        m = seq[k % 8] + 12 + (12 if b >= 50 else 0)
        put(music, b, pulse(hz(m), 0.11, duty=0.25) * env(int(0.11 * SR), a=0.002, d=0.05),
            0.05 + 0.03 * prog, pan=0.35 if k % 2 else -0.35)
        # hats: 16ths, getting louder
        hat(b, (0.07 + 0.06 * prog) * (1.0 if k % 2 == 0 else 0.6))
        # kick: every beat, then 8ths
        if (b < 50 and k % 4 == 0) or (b >= 50 and k % 2 == 0):
            kick(0.55, b)
        k += 1
        b = 46.0 + k * 0.25
    # snare: 8ths -> 16ths -> 32nds, crescendo and rising in pitch
    sn = [48 + i * 0.5 for i in range(4)] + [50 + i * 0.25 for i in range(4)] + [51 + i * 0.125 for i in range(6)]
    for i, b in enumerate(sn):
        p = i / (len(sn) - 1)
        snare(b, 0.18 + 0.20 * p, f=190 + 220 * p)
    # noise riser 48 -> 51.75
    d = 3.75 * SPB
    t = np.linspace(0, 1, int(d * SR))
    x = lp1(noise(d), 400 * (14000 / 400) ** t)
    x = x - lp1(x, 300)
    put(music, 48.0, x * t ** 2 * 1.6, 0.35, pan=0.0)
    # pitch riser 50 -> 51.75 (two detuned squares sweeping up two octaves)
    d = 1.75 * SPB
    r = (pulse(hz(64), d, 0.25, slide=2) + pulse(hz(64) * 1.01, d, 0.25, slide=2)) * np.linspace(0.2, 1, int(d * SR))
    put(music, 50.0, r, 0.05)
    # rising lead over E major
    for (b, m, L) in ((50, 76, 0.5), (50.5, 80, 0.5), (51, 83, 0.25), (51.25, 88, 0.25), (51.5, 92, 0.25)):
        lead_note(b, m, L, 0.07, echo=False)

    # ---- (51.75 -> 52 is silence: zeroed in apply_music_fx) ----

    # ---- DROP 52 -> 56 (REAL SPEED): A, F, G, A  with the tune ----
    put(music, 52.0, crash(2.2), 0.24)
    put(music, 52.0, sine(90, 0.7, f_end=32) * env(int(0.7 * SR), a=0.001, d=0.25), 0.6)   # sub hit
    dch = [(52, AMAJ), (53, FMAJ), (54, GMAJ), (55, AMAJ)]
    for b0, ch in dch:
        pad(b0, ch[1] + [ch[1][0] + 12], 1.0 * SPB, 0.045, a=0.004, d=0.35, s=0.5)
    k = 0
    b = 52.0
    while b < 56 - 1e-9:
        root, tones = [c for (b0, c) in dch if b0 <= b][-1]
        if k % 2 == 0:
            bass(b, root - 12 + (12 if (k // 2) % 2 else 0), 0.24, 0.34)
        seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
        put(music, b, pulse(hz(seq[k % 8] + 24), 0.1, duty=0.125) * env(int(0.1 * SR), a=0.002, d=0.045),
            0.07, pan=0.4 if k % 2 else -0.4)
        if k % 4 == 0 and b < 55.5:
            kick(0.6, b)
        if k % 4 == 2:
            hat(b, 0.13, open_=True, pan=-0.2)
        else:
            hat(b, 0.09 if k % 2 == 0 else 0.055)
        k += 1
        b = 52.0 + k * 0.25
    for b in (53, 55):
        snare(b, 0.36)
    # tom fill into the final hit
    for j, f in enumerate((240, 200, 165, 135)):
        put(music, 55.5 + j * 0.125, sine(f, 0.2, f_end=f * 0.6) * env(int(0.2 * SR), a=0.001, d=0.07), 0.45,
            pan=0.4 - 0.27 * j)
    # the tune: bright lead + a harmony a third below
    tune = [(52, 81, 76, 0.5), (52.5, 85, 81, 0.5), (53, 84, 81, 0.5), (53.5, 89, 84, 0.5),
            (54, 86, 83, 0.5), (54.5, 91, 86, 0.5), (55, 93, 88, 1.0)]
    for (b, m, h, L) in tune:
        lead_note(b, m, L, 0.075, pan=0.1)
        lead_note(b, h, L, 0.04, pan=-0.15, duty=0.25, echo=False)

    # ---- FINAL HIT 56 (FOLLOW): A major stab + boom + crash + sparkle, then ring out ----
    put(music, 56.0, crash(3.0), 0.26)
    put(music, 56.0, sine(60, 1.0, f_end=30) * env(int(1.0 * SR), a=0.001, d=0.4), 0.75)
    pad(56.0, [57, 61, 64, 69, 73, 76], 2.0 * SPB, 0.05, a=0.002, d=0.45, s=0.0, duty=0.5)
    put(music, 56.0, tri(hz(33), 2.0 * SPB) * env(int(2.0 * SPB * SR), a=0.002, d=0.5), 0.40)
    put(music, 56.0, tri(hz(45), 2.0 * SPB) * env(int(2.0 * SPB * SR), a=0.002, d=0.5), 0.25)
    up = [81, 85, 88, 93, 97, 100]
    for j, m in enumerate(up):
        put(music, 56.0 + j * 0.125, blip(m, 0.12, 0.25), 0.07, pan=-0.5 + 0.2 * j)
    for j, m in enumerate(reversed(up)):
        put(music, 56.75 + j * 0.1667, blip(m, 0.1, 0.125), 0.045 * (0.8 ** j), pan=0.5 - 0.2 * j)

    # ---- 58 -> 60: soft E major lead-back into the loop's Am hook ----
    pad(58.0, [52, 56, 59, 64], 2.0 * SPB, 0.03, a=0.3, d=2.0, s=0.7)
    for j in range(8):
        b = 58 + j * 0.25
        hat(b, 0.04 + 0.05 * j / 7 if j % 2 == 0 else 0.03 + 0.03 * j / 7)
    for j in range(4):
        bass(58 + j * 0.5, 40 + (12 if j % 2 else 0), 0.24, 0.18 + 0.04 * j)
    for i, b in enumerate([59 + i * 0.25 for i in range(2)] + [59.5 + i * 0.125 for i in range(4)]):
        snare(b, 0.08 + 0.2 * i / 5, f=200 + 60 * i)


def apply_music_fx():
    global music
    # brightness follows the speed (muffled when slowed down)
    cut = np.array([music_cutoff(i / SR / SPB) for i in range(0, N, 480)])
    cut = np.repeat(cut, 480)[:N]
    for ch in range(2):
        music[:, ch] = lp1(music[:, ch], cut)
    # tape stop on "TOO FAST TO SEE": playback rate 1 -> 0 over 1.5 beats
    i0, i1 = bs(2.5), bs(4.0)
    L = i1 - i0
    rate = np.linspace(1.0, 0.0, L) ** 1.5
    pos = i0 + np.cumsum(rate)
    for ch in range(2):
        src = music[:, ch].copy()
        seg_ = np.interp(pos, np.arange(N), src)
        music[i0:i1, ch] = seg_ * np.linspace(1, 0.2, L)
        music[i1:bs(4.3), ch] *= 0.0
    # half a beat of silence right before the drop (short fade so it doesn't click)
    s0, s1 = bs(51.75), bs(52.0)
    f = int(0.006 * SR)
    music[s0 - f:s0] *= np.linspace(1, 0, f)[:, None]
    music[s0:s1] = 0.0


# ---------------- SFX ----------------
SCALE = A_MIN_PENTA


def ding(m, dur=0.5, vol=1.0):
    f = hz(m)
    n = int(dur * SR)
    s = (sine(f, dur) * 1.0 + sine(f * 2.76, dur) * 0.35 + sine(f * 5.4, dur) * 0.12)
    s += pulse(f, dur, 0.25) * 0.15
    return s * env(n, a=0.001, d=dur / 4) * vol


def blip(m, dur=0.07, duty=0.25, slide=0.0):
    return pulse(hz(m), dur, duty, slide) * env(int(dur * SR), a=0.001, d=dur / 2.5)


def click(freq=3200, dur=0.03):
    n = int(dur * SR)
    return (hp1(noise(dur), 2500) * 0.7 + sine(freq, dur) * 0.6) * env(n, a=0.0003, d=0.006)


def whoosh(dur, f0=300, f1=4000, vol=1.0):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    e = np.sin(np.pi * t) ** 1.5
    cut = f0 * (f1 / f0) ** t
    x = lp1(noise(dur), cut)
    x = x - lp1(x, cut * 0.25)
    return x * e * vol * 2.5


def clank(base=520, dur=0.45):
    parts = [1.0, 2.27, 3.38, 4.63, 6.1]
    s = sum(sine(base * p, dur) * (0.9 / (i + 1)) * env(int(dur * SR), a=0.0005, d=dur / (2 + i))
            for i, p in enumerate(parts))
    s += hp1(noise(0.05), 2000) * env(int(0.05 * SR), a=0.0002, d=0.01) * 1.2 if False else 0
    tr = np.zeros(len(s))
    nz = hp1(noise(0.05), 2000) * env(int(0.05 * SR), a=0.0002, d=0.01)
    tr[:len(nz)] = nz
    return s + tr


def thump(f0=110, f1=40, dur=0.25):
    return sine(f0, dur, f_end=f1) * env(int(dur * SR), a=0.001, d=dur / 3)


def mix(*sigs):
    n = max(len(s) for s in sigs)
    out = np.zeros(n)
    for s in sigs:
        out[:len(s)] += s
    return out


def pin_pan(i):
    return (PX[i] / 100.0) * 0.6


def build_sfx():
    label_n = 0
    for (b, name, k) in EVENTS:
        if name == 'card_pop':
            if k.get('big'):
                put(sfx, b, mix(blip(76, 0.06), np.pad(blip(81, 0.09), (int(0.06 * SR), 0)),
                                np.pad(blip(88, 0.12), (int(0.12 * SR), 0))), 0.22)
                put(sfx, b, hp1(noise(0.4), 6000) * env(int(0.4 * SR), a=0.01, d=0.12), 0.08, pan=0.3)
            else:
                put(sfx, b, mix(blip(79, 0.05), np.pad(blip(84, 0.08), (int(0.05 * SR), 0))), 0.2)
                put(sfx, b, thump(160, 70, 0.12), 0.25)
        elif name == 'sub_pop':
            put(sfx, b, mix(blip(72, 0.05, 0.5), np.pad(blip(76, 0.07, 0.5), (int(0.05 * SR), 0))), 0.16)
        elif name == 'label':
            m = SCALE[4 + (label_n % 6)] + 12
            label_n += 1
            put(sfx, b, blip(m, 0.05, 0.125), 0.16, pan=0.2)
            put(sfx, b + 0.2, blip(m + 7, 0.05, 0.125), 0.10, pan=0.2)
        elif name == 'key_whoosh':
            d = k['dur'] * SPB
            put(sfx, b, whoosh(d, 400, 6000), 0.45)
        elif name == 'key_slide':
            d = k['dur'] * SPB
            x = whoosh(d, 900, 1800, 0.35) * 0.6
            put(sfx, b, x, 0.18)
        elif name == 'key_seat':
            put(sfx, b, mix(click(2400, 0.04), thump(220, 90, 0.1)), 0.5)
        elif name == 'turn_clack':
            put(sfx, b, mix(click(1800, 0.05), clank(700, 0.25) * 0.4, thump(140, 60, 0.18)), 0.55)
        elif name == 'tape_stop':
            put(sfx, b, sine(300, 1.5 * SPB, f_end=30) * env(int(1.5 * SPB * SR), a=0.01, d=0.5), 0.12)
        elif name == 'rewind':
            d = k['dur'] * SPB
            t = t_arr(d)
            x = np.sin(2 * np.pi * np.cumsum(800 + 600 * np.sin(2 * np.pi * 9 * t)) / SR)
            x = x * 0.3 + whoosh(d, 3000, 600, 0.6)[:len(x)]
            put(sfx, b, x * env(len(x), a=0.01, d=0.5), 0.35)
        elif name == 'slow_step':
            m = [76, 72, 69][k['i']]
            put(sfx, b, blip(m, 0.12, 0.5, slide=-0.5), 0.18)
            put(sfx, b, thump(90, 45, 0.2), 0.3)
        elif name == 'pin_boing':
            i = k['i']
            f = hz(SCALE[3 + i])
            d = 0.35
            t = t_arr(d)
            fr = f * (1 + 0.06 * np.sin(2 * np.pi * 18 * t) * np.exp(-8 * t))
            x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(len(t), a=0.001, d=0.1)
            put(sfx, b, x, 0.22, pan=pin_pan(i))
        elif name == 'zoom_whoosh':
            put(sfx, b, whoosh(0.35, 200, 2500), 0.3)
        elif name == 'blocked':
            put(sfx, b, mix(clank(330, 0.6), thump(120, 50, 0.3)), 0.5)
            buzz = (pulse(hz(45), 0.35, 0.5) + pulse(hz(45) * 1.06, 0.35, 0.5)) * env(int(0.35 * SR), a=0.005, d=0.2)
            put(sfx, b + 0.25, lp1(buzz, 1800), 0.18)
            for j in range(3):     # rattling
                put(sfx, b + 0.125 * (j + 1), click(1500 - 200 * j, 0.03), 0.25 * (0.7 ** j))
        elif name == 'speedup':
            if k.get('final'):     # the riser lives in the music build now; silence before the hit
                put(sfx, b, mix(thump(90, 35, 0.6), clank(900, 0.3) * 0.2), 0.7)
            else:
                for j, m in enumerate((69, 72, 76, 81)):
                    put(sfx, b + j * 0.0833, blip(m + 12, 0.07, 0.25), 0.15, pan=-0.3 + 0.2 * j)
                put(sfx, b, thump(120, 50, 0.3), 0.35)
                put(sfx, b - 0.5, whoosh(0.5 * SPB, 400, 7000), 0.25)
        elif name == 'shear_sweep':
            d = 0.8 * SPB
            x = sine(hz(69), d, f_end=hz(93)) * 0.4 + pulse(hz(81), d, 0.125, slide=2) * 0.2
            put(sfx, b, x * env(len(x), a=0.02, d=0.3), 0.18)
        elif name == 'pin_set':
            i = k['i']
            m = [81, 84, 86, 88, 93][i]
            put(sfx, b, ding(m, 0.45 if not k.get('fast') else 0.3), 0.20, pan=pin_pan(i))
            put(sfx, b, click(4000, 0.02), 0.25, pan=pin_pan(i))
        elif name == 'success_small':
            for j, m in enumerate((81, 84, 88, 93)):
                put(sfx, b + j * 0.125, blip(m, 0.09, 0.5), 0.13)
        elif name == 'wrong_buzz':
            buzz = (pulse(hz(52), 0.4, 0.5) + pulse(hz(55), 0.4, 0.5)) * env(int(0.4 * SR), a=0.005, d=0.25)
            put(sfx, b, lp1(buzz, 2200), 0.2)
        elif name == 'x_stamp':
            put(sfx, b, mix(thump(100, 40, 0.35), clank(260, 0.4) * 0.5), 0.6)
        elif name == 'height_tick':
            m = SCALE[k['k'] + 1] + 12
            put(sfx, b, blip(m, 0.06, 0.25), 0.15, pan=0.0)
            put(sfx, b, click(3000, 0.015), 0.2)
        elif name == 'pin_flash':
            m = [88, 91, 93, 96, 100][k['i']]
            put(sfx, b, blip(m, 0.06, 0.125), 0.12, pan=pin_pan(k['i']))
        elif name == 'count_roll':
            d = k['dur']
            nt = 26
            for j in range(nt):
                x = (j / nt) ** 0.6
                bb = b + d * x
                put(sfx, bb, click(2500 + j * 60, 0.02), 0.16)
                if j % 2 == 0:
                    put(sfx, bb, blip(SCALE[j // 2 % 12] + 12, 0.04, 0.25), 0.07)
        elif name == 'count_done':
            put(sfx, b, mix(ding(93, 0.8), ding(100, 0.8) * 0.7), 0.25)
            put(sfx, b, hp1(noise(0.5), 7000) * env(int(0.5 * SR), a=0.002, d=0.15), 0.12)
            put(sfx, b, thump(140, 50, 0.25), 0.35)
        elif name == 'turn_ratchet':
            for j in range(4):
                put(sfx, b + j * 0.25, click(1600 + 150 * j, 0.03), 0.35)
                put(sfx, b + j * 0.25, clank(900 + 60 * j, 0.12) * 0.25, 0.4)
        elif name == 'bolt_clunk':
            put(sfx, b, mix(thump(80, 32, 0.4), clank(220, 0.5) * 0.6, click(1200, 0.04)), 0.65, pan=0.2)
        elif name == 'success_big':
            for j, m in enumerate((69, 72, 76, 81)):
                put(sfx, b + j * 0.125, ding(m + 12, 0.6), 0.14)
            put(sfx, b + 0.5, hp1(noise(0.6), 7000) * env(int(0.6 * SR), a=0.01, d=0.2), 0.1)
        elif name == 'follow_pop':
            for j, m in enumerate((76, 81, 84, 88)):
                put(sfx, b + j * 0.0833, blip(m, 0.08, 0.5), 0.16)
            put(sfx, b, thump(160, 60, 0.2), 0.3)
        elif name == 'explode':
            put(sfx, b, whoosh(0.5 * SPB, 200, 5000), 0.45)
            put(sfx, b, thump(70, 140, 0.25), 0.3)           # upward "pop"
            for j, m in enumerate((84, 79, 76, 72)):
                put(sfx, b + j * 0.0625, blip(m, 0.05, 0.25), 0.10, pan=-0.4 + 0.25 * j)
        elif name == 'snap':
            i = k['i']
            put(sfx, b, click(2600 + 200 * i, 0.03), 0.35, pan=pin_pan(i))
            put(sfx, b, blip([72, 76, 79, 81, 84][i], 0.04, 0.25), 0.10, pan=pin_pan(i))
        elif name == 'assemble_clunk':
            put(sfx, b, mix(thump(110, 40, 0.35), clank(300, 0.4) * 0.5, click(1400, 0.04)), 0.6)
        elif name == 'finale':     # confetti: scattered sparkle ticks over the big hit
            r_ = np.random.default_rng(56)
            for j in range(14):
                bb = b + 0.1 + j * 0.11 + r_.uniform(0, 0.05)
                put(sfx, bb, blip(SCALE[r_.integers(8, 14)] + 12, 0.03, 0.125), 0.05 * (0.9 ** j),
                    pan=float(r_.uniform(-0.8, 0.8)))
        elif name == 'turn_back':
            put(sfx, b, click(1800, 0.04), 0.3)

    # pin clicks straight from the geometry: a click each time a pin drops onto the key
    step = 1 / 240.0
    prev = pin_pin = None
    hist = []
    bb = 0.0
    while bb < TOTAL_BEATS:
        hist.append((bb, pin_bottoms(bb, extra_bounce=False)))
        bb += step
    for i in range(5):
        last_click = -9
        for j in range(1, len(hist) - 1):
            y0 = hist[j - 1][1][i]
            y1 = hist[j][1][i]
            y2 = hist[j + 1][1][i]
            # local maximum of y (pin pushed down by spring into a cut) or contact from rest
            if y1 > y0 + 1e-3 and y2 <= y1 + 1e-6 and hist[j][0] - last_click > 0.06:
                speed = abs(y1 - y0) / step
                vol = min(1.0, 0.25 + speed / 400)
                h = y1
                idx = int(np.clip((46 - h) / 28 * 7, 0, 7))
                m = SCALE[5 + idx] + 12
                b0 = hist[j][0]
                put(sfx, b0, click(2200 + 140 * idx, 0.025), 0.22 * vol, pan=pin_pan(i))
                put(sfx, b0, blip(m, 0.045, 0.25), 0.07 * vol, pan=pin_pan(i))
                last_click = b0


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
    build_music()
    apply_music_fx()
    build_sfx()
    # duck the music under the effects
    envl = np.abs(sfx).max(axis=1)
    envl = lp1(envl, 8.0)
    bt = np.arange(N) / SR / SPB                       # beat of every sample
    depth = np.where((bt >= 52) & (bt < 58), 0.22, 0.45)   # don't let effects punch holes in the drop
    depth = np.where((bt >= 47.5) & (bt < 52), 0.28, depth)  # ...or in the build
    duck = 1 - np.clip(envl * 2.0, 0, depth)
    # music level: steady, then climbs through the build and peaks on the drop + final hit
    gain = np.full(N, 0.62)
    m = (bt >= 46) & (bt < 52)
    gain[m] = 0.66 + 0.30 * np.clip((bt[m] - 46) / 5.75, 0, 1)
    m = (bt >= 52) & (bt < 58)
    gain[m] = 1.0
    m = bt >= 58
    gain[m] = 1.0 - 0.38 * np.clip((bt[m] - 58) / 0.5, 0, 1)
    mixd = music * (duck * gain)[:, None] + sfx * 1.25
    # gentle saturation + normalise
    mixd = np.tanh(mixd * 1.2) / np.tanh(1.2)
    peak = np.abs(mixd).max()
    mixd = mixd / peak * 0.89
    rms = np.sqrt((mixd ** 2).mean())
    print(f'peak {20*np.log10(np.abs(mixd).max()):.1f} dBFS, rms {20*np.log10(rms):.1f} dBFS')
    # loudness by section for checking
    for a, c in ((0, 2.5), (2.5, 6), (6, 14), (14, 22), (22, 30), (30, 38), (38, 46), (46, 48), (48, 50),
                 (50, 51.75), (51.75, 52), (52, 56), (56, 58), (58, 60)):
        s = mixd[bs(a):bs(c)]
        print(f'  beats {a:>4}-{c:<4} rms {20*np.log10(np.sqrt((s**2).mean())+1e-9):6.1f} dBFS')
    pcm = (mixd * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out)


if __name__ == '__main__':
    main()
