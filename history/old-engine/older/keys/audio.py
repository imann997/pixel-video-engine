"""Score + key sounds for the keyboard video.   python audio.py audio.wav
Every key sound comes from a press in timeline.PRESSES (same beat the key hits on screen).
The keys are the drum kit; the chiptune only plays pads, bass, arps and the tune (A minor)."""
import sys, math, wave
import numpy as np
from timeline import *

SR = 48000
N = int(TOTAL_BEATS * SPB * SR)
rng = np.random.default_rng(5)


def bs(b):
    return int(round(b * SPB * SR))


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def t_arr(dur):
    return np.arange(int(dur * SR)) / SR


def pulse(f, dur, duty=0.5, slide=0.0):
    t = t_arr(dur)
    fr = f * (2 ** (slide * t / max(dur, 1e-6)))
    ph = np.cumsum(fr) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def tri(f, dur, slide=0.0):
    t = t_arr(dur)
    fr = f * (2 ** (slide * t / max(dur, 1e-6)))
    ph = np.cumsum(fr) / SR
    return 2 * np.abs(2 * (ph % 1.0) - 1) - 1


def sine(f, dur, f_end=None):
    t = t_arr(dur)
    fr = f * (f_end / f) ** (t / max(dur, 1e-6)) if f_end else np.full(len(t), f)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR)


def noise(dur):
    return rng.uniform(-1, 1, int(dur * SR))


def env(n, a=0.002, d=0.1, s=0.0, r=0.0, hold=0.0):
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    e = e * (s + (1 - s) * np.exp(-(t - a - hold).clip(0) / max(d, 1e-6)))
    if r > 0:
        tail = int(r * SR)
        if tail < n:
            e[-tail:] *= np.linspace(1, 0, tail)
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
keys = np.zeros((N, 2))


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


def mix(*sigs):
    n = max(len(s) for s in sigs)
    out = np.zeros(n)
    for s in sigs:
        out[:len(s)] += s
    return out


def delay(sig, sec):
    return np.concatenate([np.zeros(int(sec * SR)), sig])


# ======================= KEY SOUNDS (modal synthesis) =======================
def modal(modes, exc_ms, glide=0.0, glide_ms=8.0, r=None):
    """struck object: decaying partials (freq, decay_s, amp), excited by a short smoothed impulse."""
    r = r or rng
    n = int(max(m[1] for m in modes) * 7 * SR) + 64
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, dec, a in modes:
        f = f * r.uniform(0.985, 1.015)
        # plastic is not a bell: each resonance is a small cluster of detuned partials (broad, woody peak)
        for det, aa, dd in ((-0.055, 0.45, 0.8), (0.0, 1.0, 1.0), (0.047, 0.55, 0.7), (0.11, 0.25, 0.5)):
            ff = f * (1 + det + r.uniform(-0.01, 0.01))
            fr = ff * (1 + glide * np.exp(-t / (glide_ms / 1000)))
            ph = 2 * np.pi * np.cumsum(fr) / SR + r.uniform(0, 6.28)
            y += a * aa * r.uniform(0.85, 1.1) * np.exp(-t / (dec * dd)) * np.sin(ph)
        # resonant noise body around the main partials
        if f < 2500:
            nb = r.uniform(-1, 1, n) * np.exp(-t / (dec * 0.6))
            nb = lp1(nb[:int(dec * 5 * SR) + 32], f * 1.4)
            nb = nb - lp1(nb, f * 0.6)
            y[:len(nb)] += nb * a * 1.2
    k = max(3, int(exc_ms * SR / 1000))
    w = np.hanning(k + 2)[1:-1]
    y = np.convolve(y, w / w.sum())[:n]
    # fade the very start in over a few samples so nothing clicks digitally
    y[:8] *= np.linspace(0, 1, 8)
    return y


def transient(amp, tau_ms, kind, cut):
    n = int(tau_ms * 8 * SR / 1000) + 16
    x = rng.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR / (tau_ms / 1000))
    x = lp1(x, cut) * 1.6 if kind == 'lp' else hp1(x, cut)
    return x * amp


# per switch, per part: modes (Hz, decay s, amp), excitation ms (longer = softer/rounder), pitch glide,
# noise transient (amp, ms, lp/hp, cutoff), gain.   Main partials sit on notes of A minor.
SND = {
    T: {  # THOCKY: thick PBT cap + foam -> deep, round, short
        'bottom': ([(110, .020, .45), (220, .034, 1.0), (330, .022, .55), (494, .013, .28), (880, .006, .1)],
                   1.9, .07, (.22, 4, 'lp', 1500), 1.0),
        'top': ([(440, .012, .6), (659, .009, .35), (1100, .005, .16)], 1.3, .03, (.10, 2, 'lp', 2400), .36),
    },
    K: {  # CLACKY: thin ABS cap, long pole, hollow case -> bright, sharp, ringing
        'bottom': ([(880, .035, .28), (1319, .020, 1.0), (1976, .014, .75), (2960, .009, .55), (4400, .005, .34),
                    (6200, .003, .2)], .25, .02, (.45, 2.5, 'hp', 2000), .82),
        'top': ([(1760, .010, .6), (2637, .007, .4), (3951, .004, .28)], .3, .01, (.25, 1.5, 'hp', 2500), .48),
    },
    C: {  # CREAMY: lubed linear -> smooth rounded "pop", no scratch
        'bottom': ([(330, .020, .55), (440, .019, 1.0), (659, .013, .62), (988, .008, .28), (1319, .005, .1)],
                   1.15, .04, (.16, 3, 'lp', 2600), .9),
        'top': ([(880, .010, .7), (1319, .007, .38), (1760, .004, .14)], .85, .02, (.08, 1.5, 'lp', 3500), .55),
        'dry': ([(392, .012, .7), (784, .010, .7), (1568, .006, .5), (3136, .003, .35)], .4, .0,
                (.4, 3, 'hp', 1800), .8),
    },
    U: {  # TACTILE: muted thud + a soft tick at the bump
        'bottom': ([(196, .018, .4), (262, .025, .9), (392, .016, .6), (587, .010, .3), (1175, .004, .1)],
                   1.4, .05, (.20, 3, 'lp', 2200), .95),
        'bump': ([(196, .010, .5), (392, .006, .3), (784, .003, .15)], 2.0, .0, (.10, 2, 'lp', 1500), .42),
        'top': ([(523, .009, .5), (784, .006, .3)], 1.0, .02, (.06, 1.5, 'lp', 3000), .34),
    },
    L: {  # CLICKY: click jacket snaps (crisp), then a medium bottom-out
        'click': ([(2637, .004, .45), (3520, .0035, 1.0), (5274, .0025, .7), (7040, .0018, .45)], .12, .0,
                  (.6, 1.2, 'hp', 3000), .78),
        'bottom': ([(523, .016, .6), (784, .011, .55), (1568, .006, .35)], .7, .03, (.12, 2, 'lp', 3000), .55),
        'click_up': ([(2960, .003, .6), (4440, .002, .4)], .15, .0, (.35, 1, 'hp', 3500), .45),
        'top': ([(1047, .008, .4), (1568, .005, .2)], .6, .0, (.05, 1, 'lp', 4000), .28),
    },
}


def key_sound(i, part, seed):
    spec = SND[i].get(part)
    if spec is None:
        return None
    modes, exc, glide, (na, nt, nk, nc), g = spec
    r = np.random.default_rng(seed)
    y = modal(modes, exc, glide, r=r)
    tr = transient(na, nt, nk, nc)
    y[:len(tr)] += tr[:len(y)]
    return y * g


def key_pan(i):
    return SX[i] / 128.0 * 0.45


# ======================= MUSIC =======================
CHORDS = [(57, [57, 60, 64]), (53, [53, 57, 60]), (60, [60, 64, 67]), (55, [55, 59, 62])]  # Am F C G


def chord_at(b):
    # bars start on multiples of 4, so the build ends on a bar line and the drop (52) and final hit (56) are downbeats
    return CHORDS[int(b // 4) % 4]


def layer_level(b, name):
    if b < 2.5:
        return {'pad': 1, 'bass': 1, 'arp': 1, 'lead': 0}.get(name, 0)
    if b < 6.0:
        return {'pad': 0.8}.get(name, 0.0) if b >= 4.3 else 0.0
    sec = 0 if b < 14 else 1 if b < 22 else 2 if b < 30 else 3 if b < 38 else 4
    plan = {
        'pad': [1, 1, 0.8, 0.6, 0.45],
        'bass': [0.7, 1, 1, 1, 1],
        'hat': [0.6, 0.8, 0.8, 0, 0],      # the clicky key takes over the hats in Q4
        'kick': [0, 0.8, 0.8, 0.8, 0],     # the thocky key takes over the kick in Q5
        'arp': [0, 0, 0.6, 0.9, 1],
        'lead': [0, 0, 0, 0, 1],
    }
    return plan.get(name, [0] * 5)[sec]


def music_cutoff(b):
    if b < 2.5 or b >= 52:
        return 16000
    if b >= 46:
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


LEAD = [(0, 69, 0.5), (0.5, 72, 0.5), (1, 76, 0.75), (2, 74, 0.5), (2.5, 72, 0.5), (3, 76, 0.5), (3.5, 79, 0.5),
        (4, 81, 0.75), (5, 79, 0.5), (5.5, 76, 0.5), (6, 74, 0.5), (6.5, 72, 0.5), (7, 74, 1.0)]


def kick_s(vol, b):
    put(music, b, sine(150, 0.18, f_end=40) * env(int(0.18 * SR), a=0.001, d=0.08), vol)


def hat_s(b, vol, pan=0.25):
    n = hp1(noise(0.03), 7000) * env(int(0.03 * SR), a=0.0005, d=0.012)
    put(music, b, n, vol, pan=pan)


def bass(b, m, dur, vol=0.30):
    put(music, b, tri(hz(m), dur) * env(int(dur * SR), a=0.003, d=dur / 2, s=0.5, r=0.02), vol)


def pad(b, tones, dur, vol, a=0.02, d=1.5, s=0.4, duty=0.5):
    for m in tones:
        x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=a, d=d, s=s, r=min(0.3, dur / 3))
        put(music, b, x, vol, pan=(m - 62) / 30)


def lead_note(b, m, L_, vol, pan=0.1, duty=0.5, echo=True):
    dur = L_ * SPB
    x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=0.004, d=0.3, s=0.6, r=0.03)
    x = x * (1 + 0.004 * np.sin(2 * np.pi * 6 * t_arr(dur)))
    put(music, b, x, vol, pan=pan)
    if echo:
        put(music, b + 0.75, x, vol * 0.3, pan=-pan * 4)


def blip(m, dur=0.07, duty=0.25, slide=0.0):
    return pulse(hz(m), dur, duty, slide) * env(int(dur * SR), a=0.001, d=dur / 2.5)


def crash(dur=1.6):
    return hp1(noise(dur), 5000) * env(int(dur * SR), a=0.001, d=dur / 3.2)


def build_music():
    k = 0
    while True:
        b = k * 0.25
        if b >= 46.0:
            break
        root, tones = chord_at(b)
        bib = b % 4
        if bib == 0 and layer_level(b, 'pad') > 0:
            pad(b, tones, 4 * SPB, 0.035 * layer_level(b, 'pad'), a=0.25, d=1.8, s=0.35)
        if k % 2 == 0 and layer_level(b, 'bass') > 0:
            pat = [0, 0, 12, 0, 0, 12, 7, 12]
            bass(b, root - 12 + pat[int(b * 2) % 8], 0.24, 0.28 * layer_level(b, 'bass'))
        if layer_level(b, 'arp') > 0:
            seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
            put(music, b, pulse(hz(seq[k % 8] + 12), 0.11, duty=0.25) * env(int(0.11 * SR), a=0.002, d=0.05),
                0.055 * layer_level(b, 'arp'), pan=0.35 if k % 2 else -0.35)
        if layer_level(b, 'lead') > 0:
            ph = b % 8
            for (o, m, L_) in LEAD:
                if abs(ph - o) < 1e-6:
                    lead_note(b, m + 12, L_, 0.07 * layer_level(b, 'lead'), echo=False)
        if bib in (0.0, 2.0) and layer_level(b, 'kick') > 0:
            kick_s(0.42 * layer_level(b, 'kick'), b)
        if layer_level(b, 'hat') > 0 and k % 2 == 0:
            hat_s(b, (0.07 if k % 4 == 0 else 0.045) * layer_level(b, 'hat'))
        k += 1
    put(music, 0.0, crash(1.6), 0.12)
    build_climax()


AMAJ, FMAJ, GMAJ, EMAJ = (57, [57, 61, 64]), (53, [53, 57, 60]), (55, [55, 59, 62]), (52, [52, 56, 59])


def build_climax():
    # ---- BUILD 46 -> 51.75 (the keys play the drums; music brings harmony + risers) ----
    def bchord(b):
        return FMAJ if b < 48 else GMAJ if b < 50 else EMAJ
    for b0, ch in ((46, FMAJ), (48, GMAJ), (50, EMAJ)):
        pad(b0, ch[1] + [ch[1][0] + 12], 2 * SPB if b0 < 50 else 1.75 * SPB, 0.03 + 0.006 * (b0 - 46),
            a=0.05, d=1.0, s=0.6)
    k = 0
    b = 46.0
    while b < 51.75 - 1e-9:
        root, tones = bchord(b)
        prog = (b - 46) / 5.75
        if b < 50 and k % 2 == 0:
            bass(b, root - 12 + (12 if (k // 2) % 2 else 0), 0.24, 0.30)
        elif b >= 50:
            bass(b, root - 12 + (12 if k % 2 else 0), 0.12, 0.30)
        seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
        put(music, b, pulse(hz(seq[k % 8] + 12 + (12 if b >= 50 else 0)), 0.11, duty=0.25) *
            env(int(0.11 * SR), a=0.002, d=0.05), 0.05 + 0.03 * prog, pan=0.35 if k % 2 else -0.35)
        k += 1
        b = 46.0 + k * 0.25
    d = 3.75 * SPB
    t = np.linspace(0, 1, int(d * SR))
    x = lp1(noise(d), 400 * (14000 / 400) ** t)
    x = x - lp1(x, 300)
    put(music, 48.0, x * t ** 2 * 1.6, 0.35)
    d = 1.75 * SPB
    r = (pulse(hz(64), d, 0.25, slide=2) + pulse(hz(64) * 1.01, d, 0.25, slide=2)) * np.linspace(0.2, 1, int(d * SR))
    put(music, 50.0, r, 0.05)
    for (b, m, L_) in ((50, 76, 0.5), (50.5, 80, 0.5), (51, 83, 0.25), (51.25, 88, 0.25), (51.5, 92, 0.25)):
        lead_note(b, m, L_, 0.07, echo=False)

    # ---- DROP 52 -> 56 ----
    put(music, 52.0, crash(2.2), 0.24)
    put(music, 52.0, sine(90, 0.7, f_end=32) * env(int(0.7 * SR), a=0.001, d=0.25), 0.6)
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
        k += 1
        b = 52.0 + k * 0.25
    tune = [(52, 81, 76, 0.5), (52.5, 85, 81, 0.5), (53, 84, 81, 0.5), (53.5, 89, 84, 0.5),
            (54, 86, 83, 0.5), (54.5, 91, 86, 0.5), (55, 93, 88, 1.0)]
    for (b, m, h, L_) in tune:
        lead_note(b, m, L_, 0.075, pan=0.1)
        lead_note(b, h, L_, 0.04, pan=-0.15, duty=0.25, echo=False)

    # ---- FINAL HIT 56 ----
    put(music, 56.0, crash(3.0), 0.26)
    put(music, 56.0, sine(60, 1.0, f_end=30) * env(int(1.0 * SR), a=0.001, d=0.4), 0.75)
    pad(56.0, [57, 61, 64, 69, 73, 76], 2.0 * SPB, 0.05, a=0.002, d=0.45, s=0.0)
    put(music, 56.0, tri(hz(33), 2.0 * SPB) * env(int(2.0 * SPB * SR), a=0.002, d=0.5), 0.40)
    put(music, 56.0, tri(hz(45), 2.0 * SPB) * env(int(2.0 * SPB * SR), a=0.002, d=0.5), 0.25)
    up = [81, 85, 88, 93, 97, 100]
    for j, m in enumerate(up):
        put(music, 56.0 + j * 0.125, blip(m, 0.12, 0.25), 0.07, pan=-0.5 + 0.2 * j)
    for j, m in enumerate(reversed(up)):
        put(music, 56.75 + j * 0.1667, blip(m, 0.1, 0.125), 0.045 * (0.8 ** j), pan=0.5 - 0.2 * j)

    # ---- 58 -> 60 lead back (E major -> loop's Am) ----
    pad(58.0, [52, 56, 59, 64], 2.0 * SPB, 0.03, a=0.3, d=2.0, s=0.7)
    for j in range(4):
        bass(58 + j * 0.5, 40 + (12 if j % 2 else 0), 0.24, 0.18 + 0.04 * j)


def apply_music_fx():
    global music
    cut = np.array([music_cutoff(i / SR / SPB) for i in range(0, N, 480)])
    cut = np.repeat(cut, 480)[:N]
    for ch in range(2):
        music[:, ch] = lp1(music[:, ch], cut)
    i0, i1 = bs(2.5), bs(4.0)
    Ln = i1 - i0
    rate = np.linspace(1.0, 0.0, Ln) ** 1.5
    pos = i0 + np.cumsum(rate)
    for ch in range(2):
        src = music[:, ch].copy()
        music[i0:i1, ch] = np.interp(pos, np.arange(N), src) * np.linspace(1, 0.2, Ln)
        music[i1:bs(4.3), ch] *= 0.0
    s0, s1 = bs(51.75), bs(52.0)
    f = int(0.006 * SR)
    music[s0 - f:s0] *= np.linspace(1, 0, f)[:, None]
    music[s0:s1] = 0.0


# ======================= EFFECTS =======================
def ding(m, dur=0.5):
    f = hz(m)
    s = sine(f, dur) + sine(f * 2.76, dur) * 0.35 + sine(f * 5.4, dur) * 0.12 + pulse(f, dur, 0.25) * 0.15
    return s * env(int(dur * SR), a=0.001, d=dur / 4)


def whoosh(dur, f0=300, f1=4000, vol=1.0):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    cut = f0 * (f1 / f0) ** t
    x = lp1(noise(dur), cut)
    x = x - lp1(x, cut * 0.25)
    return x * np.sin(np.pi * t) ** 1.5 * vol * 2.5


def thump(f0=110, f1=40, dur=0.25):
    return sine(f0, dur, f_end=f1) * env(int(dur * SR), a=0.001, d=dur / 3)


def build_sfx():
    label_n = 0
    for (b, name, k) in EVENTS:
        if name == 'key':
            i, part, src, vel, slow = k['i'], k['part'], k['src'], k['vel'], k['slow']
            feat = src == 'feat'
            seed = int(b * 1000) * 7 + i * 131 + sum(map(ord, part))
            pan = key_pan(i)
            if part == 'contact':
                if feat and slow:
                    put(sfx, b, modal([(4186, .03, .5), (6272, .02, .25)], .1), 0.10, pan)
                continue
            if part == 'bottom' and i == C and is_dry(b):
                part = 'dry'
            s = key_sound(i, part, seed)
            if s is None:
                continue
            v = vel * (1.15 if feat else 1.0)
            put(keys, b, s, 0.55 * v, pan)
            # the keys are the drums: weight under the thocks, a short tail on the clacks
            if part == 'bottom' and i == T and b >= 38:
                put(keys, b, sine(70, 0.16, f_end=44) * env(int(0.16 * SR), a=0.001, d=0.06), 0.30 * v)
            if part == 'bottom' and i == K and b >= 46:
                put(keys, b, hp1(noise(0.09), 1800) * env(int(0.09 * SR), a=0.001, d=0.03), 0.06 * v, pan)
            # slow motion: make the moment readable
            if feat and slow and part in ('bottom', 'click', 'bump'):
                put(sfx, b, thump(140, 60, 0.15), 0.12)
        elif name == 'card_pop':
            if k.get('big'):
                put(sfx, b, mix(blip(76, 0.06), delay(blip(81, 0.09), 0.06), delay(blip(88, 0.12), 0.12)), 0.2)
                put(sfx, b, hp1(noise(0.4), 6000) * env(int(0.4 * SR), a=0.01, d=0.12), 0.07, pan=0.3)
            else:
                put(sfx, b, mix(blip(79, 0.05), delay(blip(84, 0.08), 0.05)), 0.18)
                put(sfx, b, thump(160, 70, 0.12), 0.22)
        elif name == 'sub_pop':
            put(sfx, b, mix(blip(72, 0.05, 0.5), delay(blip(76, 0.07, 0.5), 0.05)), 0.15)
        elif name == 'label':
            m = [79, 81, 84, 86, 88, 91][label_n % 6]
            label_n += 1
            put(sfx, b, blip(m, 0.05, 0.125), 0.14, pan=0.2)
            put(sfx, b + 0.2, blip(m + 7, 0.05, 0.125), 0.09, pan=0.2)
        elif name == 'tape_stop':
            put(sfx, b, sine(300, 1.5 * SPB, f_end=30) * env(int(1.5 * SPB * SR), a=0.01, d=0.5), 0.12)
        elif name == 'rewind':
            d = k['dur'] * SPB
            t = t_arr(d)
            x = np.sin(2 * np.pi * np.cumsum(800 + 600 * np.sin(2 * np.pi * 9 * t)) / SR)
            x = x * 0.3 + whoosh(d, 3000, 600, 0.6)[:len(x)]
            put(sfx, b, x * env(len(x), a=0.01, d=0.5), 0.3)
        elif name == 'slow_step':
            m = [76, 72, 69][k['i']]
            put(sfx, b, blip(m, 0.12, 0.5, slide=-0.5), 0.16)
            put(sfx, b, thump(90, 45, 0.2), 0.28)
        elif name in ('zoom_whoosh', 'pan_whoosh'):
            put(sfx, b, whoosh(0.35 if name == 'zoom_whoosh' else 0.45, 200, 2500), 0.22)
        elif name == 'speedup':
            if k.get('final'):
                put(sfx, b, thump(90, 35, 0.6), 0.6)
            else:
                for j, m in enumerate((69, 72, 76, 81)):
                    put(sfx, b + j * 0.0833, blip(m + 12, 0.07, 0.25), 0.13, pan=-0.3 + 0.2 * j)
                put(sfx, b, thump(120, 50, 0.3), 0.3)
                put(sfx, b - 0.5, whoosh(0.5 * SPB, 400, 7000), 0.2)
        elif name == 'pressed':      # Q1: the key registers -> letter appears
            put(sfx, b, ding(93, 0.6), 0.16)
            put(sfx, b + 0.125, ding(100, 0.5), 0.10)
        elif name == 'scratch':      # dry switch: plastic rubbing (crackly, uneven)
            d = k['dur'] * SPB
            n = int(d * SR)
            x = hp1(noise(d), 1500) * 0.25
            r_ = np.random.default_rng(int(b * 10))
            for _ in range(int(d * 90)):
                p0 = r_.integers(0, max(1, n - 400))
                x[p0:p0 + 200] += r_.uniform(-1, 1, 200) * np.exp(-np.arange(200) / 40) * r_.uniform(0.3, 1.0)
            x = lp1(x, 6000) * (0.6 + 0.4 * np.sin(np.linspace(0, 23, n)) ** 2)
            put(sfx, b, x * env(n, a=0.03, d=10, s=1, r=0.05), 0.20, key_pan(C))
        elif name == 'lube':
            f0 = [300, 360, 420][k['j']]
            put(sfx, b, sine(f0, 0.12, f_end=f0 * 3) * env(int(0.12 * SR), a=0.002, d=0.04), 0.18, key_pan(C))
        elif name == 'follow_pop':
            for j, m in enumerate((76, 81, 84, 88)):
                put(sfx, b + j * 0.0833, blip(m, 0.08, 0.5), 0.14)
        elif name == 'finale':
            r_ = np.random.default_rng(56)
            for j in range(14):
                bb = b + 0.1 + j * 0.11 + r_.uniform(0, 0.05)
                put(sfx, bb, blip(int(r_.choice([81, 84, 86, 88, 91, 93])) + 12, 0.03, 0.125), 0.05 * (0.9 ** j),
                    pan=float(r_.uniform(-0.8, 0.8)))


# ---------------- small room reverb for the keys ----------------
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


def room(x, spread=0):
    acc = np.zeros_like(x)
    for ms, g in ((23.1, 0.70), (29.3, 0.68), (33.7, 0.66), (37.9, 0.64)):
        acc += _comb(x, int((ms + spread) * SR / 1000), g)
    acc = _allpass(acc, int(5.0 * SR / 1000), 0.6)
    acc = _allpass(acc, int(1.7 * SR / 1000), 0.6)
    return acc * 0.25


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
    build_music()
    apply_music_fx()
    build_sfx()
    # keys: small room + gentle brightness tame
    wet = np.stack([room(lp1(keys[:, 0], 7000), 0), room(lp1(keys[:, 1], 7000), 1.3)], axis=1)
    keybus = keys + wet * 0.55
    # the half-beat before the drop is silent for the keys too
    s0, s1 = bs(51.75), bs(52.0)
    keybus[s0:s0 + 480] *= np.linspace(1, 0, 480)[:, None]
    keybus[s0 + 480:s1] = 0.0
    envl = lp1(np.abs(sfx + keys).max(axis=1), 8.0)
    bt = np.arange(N) / SR / SPB
    depth = np.where((bt >= 46) & (bt < 58), 0.15, 0.25)
    duck = 1 - np.clip(envl * 1.6, 0, depth)
    gain = np.full(N, 0.62)
    m = (bt >= 46) & (bt < 52)
    gain[m] = 0.66 + 0.30 * np.clip((bt[m] - 46) / 5.75, 0, 1)
    gain[(bt >= 52) & (bt < 58)] = 1.0
    m = bt >= 58
    gain[m] = 1.0 - 0.38 * np.clip((bt[m] - 58) / 0.5, 0, 1)
    mixd = music * (duck * gain)[:, None] + keybus * 1.8 + sfx * 1.2
    mixd = np.tanh(mixd * 1.2) / np.tanh(1.2)
    mixd = mixd / np.abs(mixd).max() * 0.89
    print(f'rms {20 * np.log10(np.sqrt((mixd ** 2).mean())):.1f} dBFS')
    for a, c in ((0, 2.5), (2.5, 6), (6, 14), (14, 22), (22, 30), (30, 38), (38, 46), (46, 48), (48, 50),
                 (50, 51.75), (51.75, 52), (52, 56), (56, 58), (58, 60)):
        s = mixd[bs(a):bs(c)]
        kb = keybus[bs(a):bs(c)]
        mu = music[bs(a):bs(c)]
        print(f'  beats {a:>5}-{c:<5} mix {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f}   '
              f'keys {20 * np.log10(np.sqrt((kb ** 2).mean()) + 1e-9):6.1f}   music {20 * np.log10(np.sqrt((mu ** 2).mean()) + 1e-9):6.1f}')
    pcm = (mixd * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    # also write each key sound on its own so it can be inspected
    print('wrote', out)


if __name__ == '__main__':
    main()
