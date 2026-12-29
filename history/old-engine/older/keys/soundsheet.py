"""Render every key sound on its own (0.4 s apart) so each can be inspected: python soundsheet.py"""
import wave
import numpy as np
import audio as A
from timeline import C, U, L, T, K, NAMES

order = [(i, p) for i in (C, U, L, T, K) for p in A.SND[i]]
gap = int(0.4 * A.SR)
out = np.zeros(gap * (len(order) + 1))
for j, (i, p) in enumerate(order):
    s = A.key_sound(i, p, 100 + j)
    out[gap // 4 + j * gap: gap // 4 + j * gap + len(s)] += s[:len(out) - gap // 4 - j * gap]
    print(f'{j:2d} {NAMES[i]:8s} {p:9s} peak {np.abs(s).max():.2f} len {len(s) / A.SR * 1000:.0f} ms')
out = out / np.abs(out).max() * 0.9
pcm = (np.stack([out, out], 1) * 32767).astype('<i2')
with wave.open('sounds.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(A.SR); w.writeframes(pcm.tobytes())
print('wrote sounds.wav')
