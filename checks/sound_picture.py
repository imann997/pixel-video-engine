"""Draws a soundtrack, so it can be checked by eye when nobody can listen.

  python sound_picture.py song.wav out.png                                 whole track, 120 BPM
  python sound_picture.py song.wav out.png --beats 36 52                   zoom in on beats 36-52
  python sound_picture.py song.wav out.png --marks "0 hook,8 inside,28 hit"   names on the time line

Top: pitch (low at the bottom, bright = loud). Middle: loudness, one line per beat, brighter on each bar.
Look for: the picture gets taller and brighter towards the climax, every mark has something above it, no constant bright line (a whine), no hard vertical edge in a quiet place (a click)."""
import argparse, wave
import numpy as np
from PIL import Image, ImageDraw

a = argparse.ArgumentParser()
a.add_argument('wav'), a.add_argument('out'), a.add_argument('--bpm', type=float, default=120), a.add_argument('--beats', type=float, nargs=2), a.add_argument('--marks', default='')
a = a.parse_args()
with wave.open(a.wav) as w:
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float).mean(1) / 32768
spb = 60 / a.bpm
b0, b1 = a.beats or (0, len(x) / sr / spb)
x = x[int(b0 * spb * sr):int(b1 * spb * sr)]
Wd, Hs, He, nf = 1600, 400, 170, 2048
hop = max(1, len(x) // Wd)
win = np.hanning(nf)
pad = np.pad(x, (0, nf + hop))
rows = 40 * (16000 / 40) ** (1 - np.arange(Hs) / Hs)
k = (rows / sr * nf).astype(int)
spec = np.stack([np.abs(np.fft.rfft(pad[c * hop:c * hop + nf] * win))[k] for c in range(Wd)], 1)
v = np.clip((20 * np.log10(spec + 1e-6) + 10) / 60, 0, 1)
im = Image.new('RGB', (Wd, Hs + He + 34), (10, 10, 20))
im.paste(Image.fromarray(np.stack([255 * v ** 0.8, 200 * v ** 1.5, 120 * v], 2).astype(np.uint8)), (0, 0))
d = ImageDraw.Draw(im)
for c in range(Wd):
    s = x[c * hop:(c + 1) * hop]
    if len(s):
        d.line([(c, Hs + He), (c, Hs + He - np.abs(s).max() * He)], fill=(70, 90, 160))
        d.line([(c, Hs + He), (c, Hs + He - np.sqrt((s ** 2).mean()) * He * 1.5)], fill=(150, 200, 255))
X = lambda b: int((b - b0) / (b1 - b0) * Wd)
for b in range(int(np.ceil(b0)), int(b1) + 1):
    d.line([(X(b), Hs), (X(b), Hs + He)], fill=(110, 110, 150) if b % 4 == 0 else (44, 44, 66))
    if b % 4 == 0:
        d.text((X(b) + 2, Hs + He + 2), str(b), fill=(150, 150, 170))
for m in filter(None, a.marks.split(',')):
    b, name = m.strip().split(' ', 1)
    d.line([(X(float(b)), 0), (X(float(b)), Hs)], fill=(255, 90, 90))
    d.text((X(float(b)) + 3, Hs + He + 16), name, fill=(255, 190, 170))
im.save(a.out)
print('wrote', a.out)
