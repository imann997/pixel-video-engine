"""Measures a finished video, so quality is a number and not an opinion.

  python check_video.py film.mp4                                   everything
  python check_video.py film.mp4 --cuts 5,8,14,20 --bpm 120        planned cuts, in beats (they are allowed to jump)
  python check_video.py film.mp4 --cutsec 2,3,4,27.5 --hold 0.4 --limit 20    planned changes in seconds, each lasting up to `hold` seconds;
                                                                   limit 20 for films full of rain, sparks or rushing city lights

GOOD = inside the bar.  LOOK = open those frames and know the reason.  Numbers of the finished examples are in references/quality-bar.md"""
import argparse, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import portable

a = argparse.ArgumentParser()
a.add_argument('film'), a.add_argument('--cuts', default=''), a.add_argument('--cutsec', default=''), a.add_argument('--bpm', type=float, default=120), a.add_argument('--hold', type=float, default=0.06), a.add_argument('--limit', type=float, default=10)
a = a.parse_args()
FF = portable.ffmpeg()
info = subprocess.run([FF, '-hide_banner', '-i', a.film], capture_output=True, text=True, errors='replace').stderr
W, H = map(int, re.search(r'Video:.*? (\d{3,5})x(\d{3,5})', info).groups())
FPS = float(re.search(r'([\d.]+) fps', info).group(1))
cuts = [float(x) * 60 / a.bpm for x in a.cuts.split(',') if x] + [float(x) for x in a.cutsec.split(',') if x]
bad = 0


def say(good, name, text):
    global bad
    bad += not good
    print(f"{'GOOD' if good else 'LOOK'}  {name}: {text}")


# ---- picture, at a quarter of the size and in grey: plenty for motion
w, h = 270, 480
p = subprocess.Popen([FF, '-v', 'error', '-i', a.film, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
raw = p.communicate()
fr = np.frombuffer(raw[0], np.uint8).reshape(-1, h, w)
n = len(fr)
say(not raw[1].strip(), 'file', f'{W}x{H}, {FPS:g} fps, {n} frames, {n / FPS:.1f} s, {os.path.getsize(a.film) / 1e6:.0f} MB' + (', decoder complained: ' + raw[1].decode(errors='replace')[:120] if raw[1].strip() else ', no decoding errors'))
say(W >= 1080 and H >= 1920 and FPS >= 59, 'size', '1080x1920 or more at 60 fps is the bar')
diff = np.array([np.abs(fr[(i + 1) % n].astype(np.int16) - fr[i]).mean() for i in range(n)])
planned = lambda t: any(-0.06 < t - c < a.hold for c in cuts)
jumps = []
for i in range(n - 1):
    if planned((i + 1) / FPS):
        continue
    m = np.median(np.r_[diff[max(0, i - 5):i], diff[i + 1:min(n - 1, i + 6)]])
    if diff[i] > 2.6 * m + 1.8:
        jumps.append(f'{(i + 1) / FPS:.2f}s')
say(not jumps, 'sudden jumps', ', '.join(jumps[:12]) or 'none outside planned cuts')
skips = []                                                                   # a cut must change the view. The same shot before and after a cut looks like a mistake, planned or not
for i in range(1, n - 2):
    if diff[i] > 4 and diff[i] > 2.2 * max(diff[i - 1], diff[i + 1]):
        x, y = (fr[k][int(0.41 * h):].astype(float) for k in (i, i + 1))     # below the captions
        x, y = x - x.mean(), y - y.mean()
        like = (x * y).sum() / (np.sqrt((x * x).sum() * (y * y).sum()) + 1e-9)
        if like > 0.45:
            skips.append(f'{(i + 1) / FPS:.2f}s ({100 * like:.0f} % alike)')
say(not skips, 'skips inside a shot', ', '.join(skips) or 'none')
still = [i for i in range(n - 1) if diff[i] < 0.02]
say(len(still) < 0.02 * n, 'frozen frames', f'{len(still)} of {n}' + (', first at ' + ', '.join(f'{i / FPS:.1f}s' for i in still[:6]) if still else ''))
near = float(np.median(np.r_[diff[:12], diff[-13:-1]]))
say(diff[-1] < 2.5 * near + 1.5, 'loop', f'last to first frame changes {diff[-1]:.2f}; a normal step there is {near:.2f}')

# ---- jitter: of all pixels that move, how many jump and jump straight back (what people call "glitchy")
jit, sec_ = [], {}
for i in range(1, n - 1):
    if planned(i / FPS) or planned((i + 1) / FPS):
        continue
    x, y, z = fr[i - 1].astype(np.int16), fr[i].astype(np.int16), fr[i + 1].astype(np.int16)
    mv = np.abs(y - x) > 20
    bk = mv & (np.abs(z - y) > 20) & (np.abs(z - x) < 10)
    if mv.mean() > 0.004:
        jit.append(bk.sum() / mv.sum())
        sec_.setdefault(int(i / FPS), []).append(jit[-1])
j = 100 * float(np.mean(jit)) if jit else 0.0
say(j < a.limit, 'jitter', f'{j:.1f} % of moving pixels jump and jump straight back (limit {a.limit:g}; the old glitchy engine measured 10 to 28, with seconds up to 45)')
print('      jitter per second:', ' '.join(f'{100 * np.mean(sec_[k]):.0f}' if k in sec_ else '-' for k in range(int(n / FPS))))
b = fr.reshape(n, -1).mean(1)
fl = [f'{i / FPS:.2f}s' for i in range(2, n - 2) if b[i] - max(b[i - 2], b[i + 2]) > 12 and not planned(i / FPS)]
say(not fl, 'single-frame flashes', ', '.join(fl[:10]) or 'none')
dark = [f'{k}s' for k in range(int(n / FPS)) if b[int(k * FPS):int((k + 1) * FPS)].mean() < 22]
say(not dark, 'too dark to read on a phone', ', '.join(dark[:12]) or 'never')

# ---- sound
snd = subprocess.run([FF, '-v', 'error', '-i', a.film, '-vn', '-ac', '2', '-ar', '48000', '-f', 's16le', '-'], capture_output=True).stdout
if len(snd) < 48000:
    say(False, 'sound', 'no soundtrack in this file')
else:
    x = np.frombuffer(snd, '<i2').reshape(-1, 2) / 32768
    db = lambda v: 20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-6)
    sec = [db(x[k * 48000:(k + 1) * 48000]) for k in range(max(1, len(x) // 48000))]
    say(-17 < db(x) < -12.5, 'loudness', f'{db(x):.1f} dBFS on average (aim for -14.5), highest peak {np.abs(x).max():.2f} of 1')
    q = max(2, len(sec) // 4)
    say(1 < max(sec[q:]) - np.median(sec[:q * 2]) < 7.5, 'energy', f'loudest second is {max(sec[q:]) - np.median(sec[:q * 2]):+.1f} dB against the first half (+3 to +5 feels right)')
    print('      loudness per second:', ' '.join(f'{v:.0f}' for v in sec))
print(f"\n{'All inside the bar' if not bad else str(bad) + ' to look at'}. This cannot judge taste: look at a sheet of frames, and have a person listen.")
