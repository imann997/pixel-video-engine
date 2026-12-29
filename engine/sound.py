"""Sound toolbox: oscillators, envelopes, filters, drums, struck objects, a room, three buses and the final mix.
Everything is computed; there are no samples. Set the length first:  import tempo; tempo.set(beats=48); import sound as Z"""
import math, wave
import numpy as np
import tempo

SPB, TOTAL_BEATS = tempo.SPB, tempo.BEATS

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


# ---------------- final mix ----------------
def rewind(bus, src0, src1, b0, b1, vol=0.75):
    """play beats src0-src1 of a bus backwards, squeezed into b0-b1 (the tape running back after a teaser)"""
    src, n = bus[bs(src0):bs(src1)][::-1], bs(b1) - bs(b0)
    pos = np.linspace(0, 1, n) ** 1.25 * (len(src) - 2)
    i = pos.astype(int)
    f = (pos - i)[:, None]
    k = int(0.02 * SR)
    e = np.ones(n)
    e[:k], e[-k:] = np.linspace(0, 1, k), np.linspace(1, 0, k)
    bus[bs(b0):bs(b1)] = (src[i] * (1 - f) + src[i + 1] * f) * e[:, None] * vol


def master(out, sections=(), gain=((0, 1.0),), breathe=(), sig_gain=1.0, target=-14.5, rooms=(0.10, 0.35, 0.22)):
    """mix the three buses, set the loudness, write the file, print a table.
    sections = [(beat, beat, 'name')] for the table        gain = [(beat, level)] slow volume curve: verses 0.9, drop 1.15
    breathe  = [(beat, beat)] where the music dips on every kick   rooms = reverb on music, sig, sfx"""
    bt = np.arange(N) / SR / SPB
    wet = lambda x, k: x + k * np.stack([room(lp1(x[:, 0], 6500), 0), room(lp1(x[:, 1], 6500), 1.3)], 1)
    m, s, e = wet(music, rooms[0]), wet(sig, rooms[1]), wet(sfx, rooms[2])
    duck = np.ones(N)
    for a, c in breathe:
        duck -= 0.18 * np.exp(-(bt % 1) / 0.16) * ((bt >= a) & (bt < c))
    x = (m * duck[:, None] + s * sig_gain + e) * np.interp(bt, [g[0] for g in gain], [g[1] for g in gain])[:, None]
    x = x - np.stack([lp1(x[:, 0], 24), lp1(x[:, 1], 24)], 1)              # nothing below hearing eats the headroom
    for _ in range(3):                                                     # soft limiter, then back up to the target
        x = 0.92 * np.tanh(x * 10 ** (target / 20) / np.sqrt((x ** 2).mean()) / 0.92)
    f = int(0.004 * SR)
    x[:f] *= np.linspace(0, 1, f)[:, None]                                 # no click where the loop closes
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    db = lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
    print(f'whole track {db(x):.1f} dBFS (aim -14.5), peak {np.abs(x).max():.2f}')
    for a, c, name in sections:
        i, j = bs(a), bs(c)
        print(f'  beats {a:>5}-{c:<5} {name:<14} mix {db(x[i:j]):6.1f}   music {db(m[i:j]):6.1f}   signature {db(s[i:j]):6.1f}   effects {db(e[i:j]):6.1f}')
    with wave.open(out, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    print('wrote', out)
