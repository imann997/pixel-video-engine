"""Shared chiptune score + effects + mastering.
Arc (every video): hook -> tape stop -> sections layer up -> BUILD 46-51.75 -> short breath -> DROP 52 -> warm final chord 56 -> lead back.
Each video adds its machine's signature sound on the `sig` bus and can transpose the harmony (tr, semitones)."""
import sys, math, wave
import numpy as np
from core import SPB, TOTAL_BEATS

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
        if 0 < tail < n:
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


def bp(x, f, q=0.6):
    y = lp1(x, f / q)
    return y - lp1(y, f * q)


music = np.zeros((N, 2))
sfx = np.zeros((N, 2))
sig = np.zeros((N, 2))


def put(bus, b, s, vol=1.0, pan=0.0):
    i0 = bs(b)
    if i0 >= N or len(s) == 0:
        return
    if i0 < 0:
        s = s[-i0:]
        i0 = 0
    i1 = min(N, i0 + len(s))
    s = s[:i1 - i0] * vol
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


def delay(s, sec):
    return np.concatenate([np.zeros(int(sec * SR)), s])


def blip(m, dur=0.07, duty=0.25, slide=0.0):
    return pulse(hz(m), dur, duty, slide) * env(int(dur * SR), a=0.001, d=dur / 2.5)


def crash(dur=1.6):
    return hp1(noise(dur), 5000) * env(int(dur * SR), a=0.001, d=dur / 3.2)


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


def kick(b, vol, bus=None):
    put(music if bus is None else bus, b, sine(150, 0.18, f_end=40) * env(int(0.18 * SR), a=0.001, d=0.08), vol)


def snare(b, vol, bus=None):
    n = lp1(noise(0.16), 7000) * env(int(0.16 * SR), a=0.001, d=0.045)
    t = sine(200, 0.08, f_end=140) * env(int(0.08 * SR), a=0.001, d=0.03)
    put(music if bus is None else bus, b, mix(n * 0.8, t * 0.6), vol)


def hat(b, vol, pan=0.25, bus=None):
    n = hp1(noise(0.03), 7000) * env(int(0.03 * SR), a=0.0005, d=0.012)
    put(music if bus is None else bus, b, n, vol, pan=pan)


def bass(b, m, dur, vol=0.30):
    put(music, b, tri(hz(m), dur) * env(int(dur * SR), a=0.003, d=dur / 2, s=0.5, r=0.02), vol)


def pad(b, tones, dur, vol, a=0.02, d=1.5, s=0.4, duty=0.5):
    for m in tones:
        x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=a, d=d, s=s, r=min(0.3, dur / 3))
        put(music, b, x, vol, pan=(m - 62) / 30)


def lead_note(b, m, L_, vol, pan=0.1, duty=0.5, echo=True, bus=None):
    dur = L_ * SPB
    x = pulse(hz(m), dur, duty=duty) * env(int(dur * SR), a=0.004, d=0.3, s=0.6, r=0.03)
    x = x * (1 + 0.004 * np.sin(2 * np.pi * 6 * t_arr(dur)))
    put(music if bus is None else bus, b, x, vol, pan=pan)
    if echo:
        put(music if bus is None else bus, b + 0.75, x, vol * 0.3, pan=-pan * 4)


# ======================= STRUCK OBJECTS (for realistic, non-chiptune sounds) =======================
def modal(modes, exc_ms, glide=0.0, glide_ms=8.0, r=None):
    """A struck plastic/wood/metal object. modes = [(freq Hz, decay s, amp), ...].
    exc_ms = how soft the thing that hits it is: 0.1-0.4 hard and bright, 1-2 soft and round."""
    r = r or np.random.default_rng(1)
    n = int(max(m[1] for m in modes) * 7 * SR) + 64
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, dec, a in modes:
        f = f * r.uniform(0.985, 1.015)
        # plastic is not a bell: each resonance is a small cluster of detuned partials
        for det, aa, dd in ((-0.055, 0.45, 0.8), (0.0, 1.0, 1.0), (0.047, 0.55, 0.7), (0.11, 0.25, 0.5)):
            ff = f * (1 + det + r.uniform(-0.01, 0.01))
            fr = ff * (1 + glide * np.exp(-t / (glide_ms / 1000)))
            ph = 2 * np.pi * np.cumsum(fr) / SR + r.uniform(0, 6.28)
            y += a * aa * r.uniform(0.85, 1.1) * np.exp(-t / (dec * dd)) * np.sin(ph)
        if f < 2500:                                  # resonant noise body around the main partials
            nb = r.uniform(-1, 1, n) * np.exp(-t / (dec * 0.6))
            nb = lp1(nb[:int(dec * 5 * SR) + 32], f * 1.4)
            nb = nb - lp1(nb, f * 0.6)
            y[:len(nb)] += nb * a * 1.2
    k = max(3, int(exc_ms * SR / 1000))
    w = np.hanning(k + 2)[1:-1]
    y = np.convolve(y, w / w.sum())[:n]
    y[:8] *= np.linspace(0, 1, 8)
    return y


def transient(amp, tau_ms, kind, cut, r=None):
    """the tiny contact noise at the front of a hit. kind 'lp' = dull, 'hp' = sharp."""
    r = r or np.random.default_rng(2)
    n = int(tau_ms * 8 * SR / 1000) + 16
    x = r.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR / (tau_ms / 1000))
    x = lp1(x, cut) * 1.6 if kind == 'lp' else hp1(x, cut)
    return x * amp


# ======================= THE STANDARD SCORE =======================
LEAD = [(0, 69, 0.5), (0.5, 72, 0.5), (1, 76, 0.75), (2, 74, 0.5), (2.5, 72, 0.5), (3, 76, 0.5), (3.5, 79, 0.5),
        (4, 81, 0.75), (5, 79, 0.5), (5.5, 76, 0.5), (6, 74, 0.5), (6.5, 72, 0.5), (7, 74, 1.0)]
PLAN = {
    'pad': [1, 1, 0.8, 0.6, 0.45],
    'bass': [0.7, 1, 1, 1, 1],
    'hat': [0.5, 0.7, 0.8, 0.9, 1.0],
    'kick': [0, 0.7, 0.8, 0.85, 0.9],
    'snare': [0, 0, 0.6, 0.7, 0.8],
    'arp': [0, 0.4, 0.6, 0.9, 1],
    'lead': [0, 0, 0, 0, 1],
}


def layer_level(b, name, plan):
    if b < 2.5:
        return {'pad': 1, 'bass': 1, 'arp': 1, 'hat': 0.6, 'kick': 0.7}.get(name, 0)
    if b < 6.0:
        return {'pad': 0.8}.get(name, 0.0) if b >= 4.3 else 0.0
    sec = 0 if b < 14 else 1 if b < 22 else 2 if b < 30 else 3 if b < 38 else 4
    return plan.get(name, [0] * 5)[sec]


def music_cutoff(b):
    if b < 2.5 or b >= 52:
        return 16000
    if b >= 46:
        t = min(1.0, (b - 46) / 5.75)
        return 2200 * (16000 / 2200) ** (t ** 1.6)
    return [900, 1600, 3200, 6000, 12000][0 if b < 14 else 1 if b < 22 else 2 if b < 30 else 3 if b < 38 else 4]


def std_music(tr=0, plan=None, lead=True):
    plan = dict(PLAN, **(plan or {}))
    if not lead:
        plan['lead'] = [0] * 5
    CH = [(57 + tr, [57 + tr, 60 + tr, 64 + tr]), (53 + tr, [53 + tr, 57 + tr, 60 + tr]),
          (60 + tr, [60 + tr, 64 + tr, 67 + tr]), (55 + tr, [55 + tr, 59 + tr, 62 + tr])]
    k = 0
    while True:
        b = k * 0.25
        if b >= 46.0:
            break
        root, tones = CH[int(b // 4) % 4]
        bib = b % 4
        L = lambda n: layer_level(b, n, plan)
        if bib == 0 and L('pad') > 0:
            pad(b, tones, 4 * SPB, 0.035 * L('pad'), a=0.25, d=1.8, s=0.35)
        if k % 2 == 0 and L('bass') > 0:
            pat = [0, 0, 12, 0, 0, 12, 7, 12]
            bass(b, root - 12 + pat[int(b * 2) % 8], 0.24, 0.28 * L('bass'))
        if L('arp') > 0:
            seq = tones + [tones[0] + 12, tones[1] + 12, tones[2] + 12, tones[0] + 24, tones[2] + 12]
            put(music, b, pulse(hz(seq[k % 8] + 12), 0.11, duty=0.25) * env(int(0.11 * SR), a=0.002, d=0.05),
                0.05 * L('arp'), pan=0.35 if k % 2 else -0.35)
        if L('lead') > 0:
            ph = b % 8
            for (o, m, L_) in LEAD:
                if abs(ph - o) < 1e-6:
                    lead_note(b, m + 12 + tr, L_, 0.065 * L('lead'), echo=False)
        if bib in (0.0, 2.0) and L('kick') > 0:
            kick(b, 0.40 * L('kick'))
        if bib in (1.0, 3.0) and L('snare') > 0:
            snare(b, 0.16 * L('snare'))
        if L('hat') > 0 and k % 2 == 1:
            hat(b, 0.05 * L('hat'))
        k += 1
    put(music, 0.0, crash(1.6), 0.12)
    std_climax(tr)


def std_climax(tr=0):
    T = lambda ch: (ch[0] + tr, [m + tr for m in ch[1]])
    AMAJ, FMAJ, GMAJ, EMAJ = T((57, [57, 61, 64])), T((53, [53, 57, 60])), T((55, [55, 59, 62])), T((52, [52, 56, 59]))

    # ---- BUILD 46 -> 51.75: drums double, filter opens, riser ----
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
        rate = 1.0 if b < 48 else 0.5 if b < 50 else 0.25
        if abs((b - 46) / rate - round((b - 46) / rate)) < 1e-6:
            kick(b, 0.26 + 0.06 * prog)
            if b >= 50:
                snare(b, 0.04 + 0.05 * (b - 50) / 1.75)
        k += 1
        b = 46.0 + k * 0.25
    d = 3.75 * SPB
    t = np.linspace(0, 1, int(d * SR))
    x = lp1(noise(d), 400 * (14000 / 400) ** t)
    x = x - lp1(x, 300)
    put(music, 48.0, x * t ** 2 * 1.6, 0.13)
    d = 1.75 * SPB
    r = (pulse(hz(64 + tr), d, 0.25, slide=2) + pulse(hz(64 + tr) * 1.01, d, 0.25, slide=2)) * \
        np.linspace(0.2, 1, int(d * SR))
    put(music, 50.0, r, 0.025)
    for (b, m, L_) in ((50, 76, 0.5), (50.5, 80, 0.5), (51, 83, 0.25), (51.25, 88, 0.25), (51.5, 92, 0.25)):
        lead_note(b, m + tr, L_, 0.065, echo=False)

    # ---- DROP 52 -> 56 ----
    put(music, 52.0, crash(2.2), 0.09)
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
            0.045, pan=0.4 if k % 2 else -0.4)
        if k % 2 == 0:
            kick(b, 0.30)
        if k % 4 == 2:
            snare(b, 0.15)
        hat(b, 0.05 if k % 2 else 0.035)
        k += 1
        b = 52.0 + k * 0.25
    tune = [(52, 81, 76, 0.5), (52.5, 85, 81, 0.5), (53, 84, 81, 0.5), (53.5, 89, 84, 0.5),
            (54, 86, 83, 0.5), (54.5, 91, 86, 0.5), (55, 93, 88, 1.0)]
    for (b, m, h, L_) in tune:
        lead_note(b, m + tr, L_, 0.07, pan=0.1)
        lead_note(b, h + tr, L_, 0.038, pan=-0.15, duty=0.25, echo=False)

    # ---- FINAL HIT 56 ----
    # a warm, resolved chord instead of a big hit
    put(music, 56.0, crash(3.0), 0.07)
    pad(56.0, [m + tr for m in (57, 61, 64, 69, 73, 76)], 2.0 * SPB, 0.045, a=0.01, d=1.2, s=0.3)
    put(music, 56.0, tri(hz(45 + tr), 2.0 * SPB) * env(int(2.0 * SPB * SR), a=0.01, d=0.8), 0.22)
    kick(56.0, 0.25)
    up = [81, 85, 88, 93, 97, 100]
    for j, m in enumerate(up):
        put(music, 56.0 + j * 0.125, blip(m + tr, 0.12, 0.25), 0.07, pan=-0.5 + 0.2 * j)
    for j, m in enumerate(reversed(up)):
        put(music, 56.75 + j * 0.1667, blip(m + tr, 0.1, 0.125), 0.045 * (0.8 ** j), pan=0.5 - 0.2 * j)

    # ---- 58 -> 60 lead back into the loop ----
    pad(58.0, [m + tr for m in (52, 56, 59, 64)], 2.0 * SPB, 0.03, a=0.3, d=2.0, s=0.7)
    for j in range(4):
        bass(58 + j * 0.5, 40 + tr + (12 if j % 2 else 0), 0.24, 0.18 + 0.04 * j)
    for j in range(4):
        hat(58 + j * 0.5 + 0.25, 0.02 + 0.01 * j)


def apply_music_fx():
    global music
    cut = np.array([music_cutoff(i / SR / SPB) for i in range(0, N, 480)])
    cut = np.repeat(cut, 480)[:N]
    for ch in range(2):
        music[:, ch] = lp1(music[:, ch], cut)
    # tape stop at 2.5
    i0, i1 = bs(2.5), bs(4.0)
    Ln = i1 - i0
    rate = np.linspace(1.0, 0.0, Ln) ** 1.5
    pos = i0 + np.cumsum(rate)
    for ch in range(2):
        src = music[:, ch].copy()
        music[i0:i1, ch] = np.interp(pos, np.arange(N), src) * np.linspace(1, 0.2, Ln)
        music[i1:bs(4.3), ch] *= 0.0
    silence(music)


def silence(bus):
    s0, s1 = bs(51.75), bs(52.0)
    f = int(0.006 * SR)
    lo = 0.25                                    # a short breath, not dead air
    bus[s0 - f:s0] *= np.linspace(1, lo, f)[:, None]
    bus[s0:s1] *= lo


# ======================= STANDARD EFFECTS =======================
def std_sfx(events, extra=None):
    label_n = 0
    for (b, name, k) in events:
        if extra and extra(b, name, k):
            continue
        if name == 'card_pop':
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
        elif name == 'follow_pop':
            for j, m in enumerate((76, 81, 84, 88)):
                put(sfx, b + j * 0.0833, blip(m, 0.08, 0.5), 0.14)
        elif name == 'finale':
            r_ = np.random.default_rng(56)
            for j in range(14):
                bb = b + 0.1 + j * 0.11 + r_.uniform(0, 0.05)
                put(sfx, bb, blip(int(r_.choice([81, 84, 86, 88, 91, 93])) + 12, 0.03, 0.125), 0.05 * (0.9 ** j),
                    pan=float(r_.uniform(-0.8, 0.8)))
        elif name == 'pop':
            put(sfx, b, mix(blip(84, 0.05, 0.25), delay(blip(91, 0.06, 0.25), 0.04)), 0.12)


# ---------------- small room reverb ----------------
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


def master(out, sig_gain=1.0, sig_room=0.4):
    wet = np.stack([room(lp1(sig[:, 0], 8000), 0), room(lp1(sig[:, 1], 8000), 1.3)], axis=1)
    sigbus = sig + wet * sig_room
    silence(sigbus)
    silence(sfx)
    envl = lp1(np.abs(sfx + sigbus * 0.5).max(axis=1), 8.0)
    bt = np.arange(N) / SR / SPB
    depth = np.where((bt >= 46) & (bt < 58), 0.12, 0.22)
    duck = 1 - np.clip(envl * 1.4, 0, depth)
    gain = np.full(N, 0.9)
    m = (bt >= 46) & (bt < 52)
    gain[m] = 0.9 + 0.1 * np.clip((bt[m] - 46) / 5.75, 0, 1)
    gain[(bt >= 52) & (bt < 58)] = 1.0
    m = bt >= 58
    gain[m] = 1.0 - 0.1 * np.clip((bt[m] - 58) / 0.5, 0, 1)
    mixd = music * (duck * gain)[:, None] + sigbus * sig_gain + sfx * 1.2
    # loudness: whole track at about -14 dBFS RMS (the drop is a lift, not a blast), soft limiter on peaks
    mixd = mixd * (10 ** (-14.0 / 20) / (np.sqrt((mixd ** 2).mean()) + 1e-9))
    mixd = 0.95 * np.tanh(mixd / 0.95)
    print(f'rms {20 * np.log10(np.sqrt((mixd ** 2).mean())):.1f} dBFS')
    for a, c in ((0, 2.5), (2.5, 6), (6, 14), (14, 22), (22, 30), (30, 38), (38, 46), (46, 48), (48, 50),
                 (50, 51.75), (51.75, 52), (52, 56), (56, 58), (58, 60)):
        s = mixd[bs(a):bs(c)]
        sg = sigbus[bs(a):bs(c)]
        print(f'  beats {a:>5}-{c:<5} mix {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f}   '
              f'sig {20 * np.log10(np.sqrt((sg ** 2).mean()) + 1e-9):6.1f}')
    pcm = (mixd * 32767).astype('<i2')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('wrote', out)
