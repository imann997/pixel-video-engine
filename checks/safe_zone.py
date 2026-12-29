"""Draws the clear area of an app over real frames, to see whether the ACTION is visible too, not only the words.
    python safe_zone.py film.mp4 look.png 3,12.5,24.8,37.3 [app]        app: youtube shorts (default), tiktok, instagram reels, ..."""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import portable
from words_check import ZONES

film, out, times, app = sys.argv[1], sys.argv[2], sys.argv[3].split(','), (sys.argv[4] if len(sys.argv) > 4 else 'youtube shorts')
l, t, r, s, r2, b = ZONES[app]
sh = Image.new('RGB', (360 * len(times), 640))
tmp = os.path.join(tempfile.mkdtemp(), 'f.png')
for i, q in enumerate(times):
    subprocess.run([portable.ffmpeg(), '-v', 'error', '-y', '-ss', q, '-i', film, '-frames:v', '1', tmp], check=True)
    im = Image.open(tmp).convert('RGB').resize((1080, 1920))
    m = Image.new('L', im.size, 175)
    d = ImageDraw.Draw(m)
    d.rectangle([l, t, r, s], fill=0), d.rectangle([l, s, r2, b], fill=0)
    im.paste((14, 14, 18), (0, 0), m)
    sh.paste(im.resize((360, 640)), (360 * i, 0))
sh.save(out)
print('wrote', out, '- dark = covered by', app)
