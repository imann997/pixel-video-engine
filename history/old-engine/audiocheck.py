"""Draw a soundtrack as a picture, so it can be checked by eye when nobody can listen.
  python audiocheck.py doorbell doorbell_audio.wav check.png            the whole track
  python audiocheck.py doorbell doorbell_audio.wav drop.png 46 58       only beats 46-58
For a standalone video (older/lock, keys, cave), run it from inside that folder with `timeline` as the name.

Top: pitch (low at the bottom, high at the top; bright = loud). Middle: loudness, with a line per beat.
Bottom: the name of every event. Each event should have a visible mark in the sound directly above it.
"""
import sys, os, wave, importlib
import numpy as np
from PIL import Image, ImageDraw

args = sys.argv[1:]
mod, fn, out = args[0].replace('.py', ''), args[1], args[2]
sys.path.insert(0, os.getcwd())
sys.argv = [mod]
m = importlib.import_module(mod)
b0 = float(args[3]) if len(args) > 3 else 0.0
b1 = float(args[4]) if len(args) > 4 else float(m.TOTAL_BEATS)
with wave.open(fn) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(float).mean(1) / 32768
x = x[int(b0 * m.SPB * sr):int(b1 * m.SPB * sr)]
Wd, Hs, He, nfft = 1600, 360, 160, 2048
hop = max(1, len(x) // Wd)
win = np.hanning(nfft)
pad = np.pad(x, (0, nfft + hop))
rows = 40 * (16000 / 40) ** (1 - np.arange(Hs) / Hs)          # 40 Hz .. 16 kHz, log scale
k = (rows / sr * nfft).astype(int)
spec = np.stack([np.abs(np.fft.rfft(pad[c * hop:c * hop + nfft] * win))[k] for c in range(Wd)], axis=1)
v = np.clip((20 * np.log10(spec + 1e-6) + 10) / 60, 0, 1)
rgb = np.stack([255 * v ** 0.8, 200 * v ** 1.5, 120 * v], axis=2).astype(np.uint8)
img = Image.new('RGB', (Wd, Hs + He + 40), (10, 10, 20))
img.paste(Image.fromarray(rgb), (0, 0))
d = ImageDraw.Draw(img)
for c in range(Wd):
    s = x[c * hop:(c + 1) * hop]
    if len(s):
        d.line([(c, Hs + He), (c, Hs + He - np.abs(s).max() * He)], fill=(70, 90, 160))
        d.line([(c, Hs + He), (c, Hs + He - np.sqrt((s ** 2).mean()) * He * 1.5)], fill=(150, 200, 255))
px = lambda b: int((b - b0) / (b1 - b0) * Wd)
for bb in range(int(b0), int(b1) + 1):
    d.line([(px(bb), Hs), (px(bb), Hs + He)], fill=(90, 90, 120) if bb % 4 == 0 else (40, 40, 60))
for i, e in enumerate(m.EVENTS):
    if b0 <= e[0] < b1:
        d.line([(px(e[0]), 0), (px(e[0]), 8)], fill=(255, 80, 80))
        d.text((px(e[0]) + 2, Hs + He + 4 + (i % 3) * 11), e[1][:10], fill=(220, 220, 220))
img.save(out)
print('wrote', out)
