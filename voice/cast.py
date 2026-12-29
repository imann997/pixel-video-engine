"""Step 1, casting: describe a character in words, and every one of them reads the same short audition.

  python cast.py              all characters -> takes/cast_A.wav ...
  python cast.py A C          only these

Needs `pip install qwen-tts` and downloads Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign (Apache 2.0, about 4 GB) the first time. Works without a graphics card, slowly."""
import os
import sys
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

MODEL = os.environ.get('VOICE_DESIGN_MODEL', 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign')
AUDITION = "Onions can spray you at ninety miles an hour. And you're cutting them wrong. It's not the smell... it's tear gas. Made to stop hungry animals. Like you. So, here's the trick."
CALM = " Conversational volume all the way through, never shouting, never jumping up high on a word. Natural and human, like a real person talking, never like an advert."
CAST = {
    'A': "A young man in his early twenties, bright and warm, talking like a best friend who cannot wait to tell you a crazy fact.",
    'B': "A man around thirty with a dry, deadpan sense of humour. Relaxed, slightly low voice, small pauses before the punchline.",
    'C': "A cartoon boy character of about eleven, voiced by an adult voice actor. Cheeky, curious, slightly raspy, comic timing.",
    'G': "An older British gentleman with a soft, breathy, wondering voice, like a nature documentary narrator who is quietly amazed.",
}

if __name__ == '__main__':
    os.makedirs('takes', exist_ok=True)
    model = Qwen3TTSModel.from_pretrained(MODEL, device_map='cpu', dtype=torch.float32)
    for i, name in enumerate(sys.argv[1:] or CAST):
        torch.manual_seed(11 + i)
        wav, rate = model.generate_voice_design(text=AUDITION, language='English', instruct=CAST[name] + CALM)
        sf.write(f'takes/cast_{name}.wav', wav[0], rate)
        print('wrote', f'takes/cast_{name}.wav')
