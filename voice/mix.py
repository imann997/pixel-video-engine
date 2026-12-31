"""Step 4: put the chosen takes into their slots and let the music step back while somebody speaks.

  python mix.py takes/C.json ../output/popcorn.wav popcorn_voiced.wav

Too long for its slot: pauses are shortened first, and only then the line is sped up a little (12 % at most). Needs numpy, scipy, soundfile, ffmpeg."""
import json
import os
import subprocess
import sys
import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import portable

SR = 48000


def pauses(x):
    e = np.sqrt(np.convolve(x * x, np.ones(720) / 720, 'same'))
    lo = e < 0.055 * np.sort(e)[int(0.95 * len(e))]
    i = np.flatnonzero(np.diff(np.r_[0, lo.astype(int), 0]))
    return [(a, b) for a, b in zip(i[0::2], i[1::2]) if b - a > 0.09 * SR and a > 0.05 * SR and b < len(x) - 0.05 * SR]


def fit(x, room, folder):
    """too long for its slot: shorten the pauses first, and only then speed up a little"""
    note = ''
    if len(x) / SR > room:
        P = pauses(x)
        k = max(0.38, 1 - (len(x) / SR - room) / max(sum(b - a for a, b in P) / SR, 1e-3))
        y, p = [], 0
        for a, b in P:
            keep = int((b - a) * k)
            y.append(x[p:a + keep // 2])
            p = b - (keep - keep // 2)
        x, note = np.concatenate(y + [x[p:]]), f'pauses x{k:.2f}'
    if len(x) / SR > room * 1.005:
        t, tmp = min(1.12, len(x) / SR / room), os.path.join(folder, '_t.wav')
        sf.write(tmp, x, SR)
        subprocess.run([portable.ffmpeg(), '-v', 'error', '-y', '-i', tmp, '-af', f'atempo={t:.4f}', tmp + '.2.wav'], check=True)
        x = sf.read(tmp + '.2.wav')[0]
        os.remove(tmp), os.remove(tmp + '.2.wav')
        note += f'  SPEEDED UP x{t:.2f}: better cut words'
    return x, note


def mix(cfg, folder, song, out):
    music, sr = sf.read(song)
    assert sr == SR, 'the song must be 48 kHz, as sound.py writes it'
    N = len(music)
    vo, on = np.zeros(N), np.zeros(N)
    for n, L in enumerate(cfg['lines']):
        a, b = L['slot']
        x, r = sf.read(os.path.join(folder, L['take']))
        x = x if x.ndim == 1 else x.mean(1)
        x = x if r == SR else resample_poly(x, SR // 100, r // 100)
        x = sosfiltfilt(butter(2, 70, 'hp', fs=SR, output='sos'), x)
        loud = x[np.abs(x) > 0.1 * np.abs(x).max()]
        x = x * 10 ** ((-15.5 + L.get('db', 0)) / 20) / np.sqrt((loud ** 2).mean())          # one level per thought; what happens inside it stays as spoken
        x, note = fit(x, b - a, folder)
        i, f = int(a * SR), 150
        x = x[:N - i].copy()
        x[:f] *= np.linspace(0, 1, f)
        x[-5 * f:] *= np.linspace(1, 0, 5 * f)
        vo[i:i + len(x)] += x
        on[max(0, i - int(0.09 * SR)):i + len(x)] = 1
        print(f'{n:2d}  {len(x) / SR:.2f} of {b - a:.2f} s  {note}')
    i = np.flatnonzero(np.diff(np.r_[1, on, 1]))
    for s, e in zip(i[0::2], i[1::2]):
        if e - s < 0.30 * SR:                                         # no pumping between two words
            on[s:e] = 1
    up, down, c, o = 1 - np.exp(-1 / (0.05 * SR)), 1 - np.exp(-1 / (0.25 * SR)), 0.0, [0.0] * N
    for j, v in enumerate(on.tolist()):
        c += (up if v > c else down) * (v - c)
        o[j] = c
    k = np.array(o)[:, None]
    mid = sosfiltfilt(butter(1, [900, 4500], 'bp', fs=SR, output='sos'), music, axis=0)
    y = (music - 0.45 * k * mid) * (0.86 * 10 ** (-10 * k / 20)) + vo[:, None]               # 10 dB down, and thinner where speech lives
    for _ in range(3):
        y = 0.92 * np.tanh(y * 10 ** (-14.8 / 20) / np.sqrt((y ** 2).mean()) / 0.92)
    f = 192
    y[:f] *= np.linspace(0, 1, f)[:, None]
    y[-f:] *= np.linspace(1, 0, f)[:, None]
    sf.write(out, y, SR, subtype='PCM_16')
    print('wrote', out)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding='utf8') as f:
        mix(json.load(f), os.path.dirname(os.path.abspath(sys.argv[1])), sys.argv[2], sys.argv[3])
