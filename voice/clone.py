"""Step 2: keep the voice that was liked in the audition and let it read the whole script, line by line.
New directions would make a NEW voice, so the audition itself is the reference. Only for invented voices, never for real people.

  python clone.py takes/cast_C.wav "the exact words of that audition" C 2        2 takes of every line -> takes/C_0_00.wav ...

Needs `pip install qwen-tts` and Qwen/Qwen3-TTS-12Hz-1.7B-Base (Apache 2.0). Three lines at a time need about 10 GB of memory."""
import os
import sys
import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from lines_popcorn import TEXT

MODEL = os.environ.get('VOICE_BASE_MODEL', 'Qwen/Qwen3-TTS-12Hz-1.7B-Base')


def trim(x, rate):
    """cut the silence before and after"""
    loud = np.flatnonzero(np.convolve(np.abs(x), np.ones(240) / 240, 'same') > 0.010)
    return x[max(0, loud[0] - 360):loud[-1] + 1600] if len(loud) else x


if __name__ == '__main__':
    reference, words, name, takes = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    os.makedirs('takes', exist_ok=True)
    model = Qwen3TTSModel.from_pretrained(MODEL, device_map='cpu', dtype=torch.float32)
    voice = model.create_voice_clone_prompt(ref_audio=reference, ref_text=words)
    for k in range(takes):
        for a in range(0, len(TEXT), 3):
            part = TEXT[a:a + 3]
            torch.manual_seed(1000 * k + a + 7)
            wavs, rate = model.generate_voice_clone(text=part, language=['English'] * len(part), voice_clone_prompt=voice * len(part), temperature=0.75 + 0.1 * k, max_new_tokens=160)
            for i, x in enumerate(wavs):
                sf.write(f'takes/{name}_{k}_{a + i:02d}.wav', trim(x, rate), rate)
        print('take', k, 'done')
