"""Step 3: pick the best take of every line, by measuring. A take is out if it screeches (jumps far above the middle of the voice) or is too long for its slot.

  python choose.py C takes/cast_C.wav        -> takes/C.json, for mix.py

Needs `pip install librosa soundfile`."""
import glob
import json
import os
import sys
import librosa
import numpy as np
from lines_popcorn import SLOT, TEXT

LIMIT = 5                                                                    # semitones above the middle of the voice


def pitch(path):
    """middle, highest held and lowest held note in Hz, and the length in seconds"""
    x, _ = librosa.load(path, sr=16000)
    f, _, sure = librosa.pyin(x, fmin=65, fmax=600, sr=16000, frame_length=1024, hop_length=160)
    f[sure < 0.12] = np.nan
    held = np.array([np.nanmedian(f[max(0, i - 3):i + 4]) if np.isfinite(f[max(0, i - 3):i + 4]).sum() >= 5 else np.nan for i in range(len(f))])       # 70 ms or longer
    if np.isfinite(held).sum() < 6:
        return None, None, None, len(x) / 16000
    return float(np.nanmedian(held)), float(np.nanpercentile(held, 97)), float(np.nanpercentile(held, 3)), len(x) / 16000


if __name__ == '__main__':
    name, reference = sys.argv[1:3]
    middle, lines = pitch(reference)[0], []
    for i, (a, b) in enumerate(SLOT):
        best = None
        for path in sorted(glob.glob(f'takes/{name}_*_{i:02d}.wav')):
            _, top, low, length = pitch(path)
            jump = 12 * np.log2(top / middle) if top else 0.0
            range_ = min(12, 12 * np.log2(top / low)) if top else 0.0
            score = 0.1 * range_ - 1.2 * max(0, jump - LIMIT) - 9 * max(0, length / (b - a) - 1.06)
            if best is None or score > best[0]:
                best = (score, path, jump, length)
        if best is None:
            raise SystemExit(f'no take of line {i}: run clone.py first')
        print(f'{i:2d}  {os.path.basename(best[1])}  jump {best[2]:+.0f} semitones  {best[3]:.1f} of {b - a:.1f} s')
        lines.append({'slot': [a, b], 'take': os.path.basename(best[1]), 'text': TEXT[i]})
    with open(f'takes/{name}.json', 'w') as f:
        json.dump({'lines': lines}, f, indent=1)
