"""Pictures for the critic. Whole film:   review_pack.py film.mp4 out/ [--script script.json]
One moment:   review_pack.py film.mp4 out/ --at 12.5 [--crop x,y,w,h] [--zoom 2]
Slow motion:  review_pack.py film.mp4 out/ --from 1.2 --to 2.2 --step 0.05 [--crop x,y,w,h]
Prints the files it wrote."""
import argparse, os, subprocess, json
import numpy as np
from PIL import Image, ImageDraw
a = argparse.ArgumentParser()
a.add_argument('film'), a.add_argument('out')
a.add_argument('--at', type=float), a.add_argument('--from', dest='t0', type=float), a.add_argument('--to', dest='t1', type=float)
a.add_argument('--script')
a.add_argument('--step', type=float, default=1 / 6), a.add_argument('--crop'), a.add_argument('--zoom', type=float, default=1)
a = a.parse_args()
os.makedirs(a.out, exist_ok=True)
info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate:format=duration', '-of', 'json', a.film]))
W, H = info['streams'][0]['width'], info['streams'][0]['height']
n, d = map(int, info['streams'][0]['r_frame_rate'].split('/'))
fps, dur = n / d, float(info['format']['duration'])


def frames(t0, t1, step, w, h, crop=''):
    """every step-th frame between t0 and t1, exact to the frame"""
    k, f0 = max(1, round(step * fps)), round(t0 * fps)
    m = max(1, int((round(t1 * fps) - f0) / k + 1e-6))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, f0 / fps - 0.001):.4f}', '-i', a.film, '-vf', f"select='not(mod(n,{k}))',{crop}scale={w}:{h}:flags=lanczos", '-fps_mode', 'vfr', '-frames:v', str(m), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, check=True).stdout
    return [((f0 + i * k) / fps, Image.frombytes('RGB', (w, h), raw[i * w * h * 3:(i + 1) * w * h * 3])) for i in range(len(raw) // (w * h * 3))]


def sheet(F, cols, name):
    w, h = F[0][1].size
    rows = -(-len(F) // cols)
    S = Image.new('RGB', (cols * (w + 6), rows * (h + 20)), (16, 16, 22))
    dr = ImageDraw.Draw(S)
    for i, (t, im) in enumerate(F):
        x, y = i % cols * (w + 6), i // cols * (h + 20)
        S.paste(im, (x, y)), dr.text((x + 4, y + h + 4), f'{t:.2f} s', fill=(255, 230, 90))
    S.save(name), print(name, S.size)


cx, cy, cw, ch = map(int, a.crop.split(',')) if a.crop else (0, 0, W, H)
crop = f'crop={cw}:{ch}:{cx}:{cy},' if a.crop else ''
if a.at is not None:
    F = frames(a.at, a.at + 1 / fps, 1 / fps, int(cw * a.zoom), int(ch * a.zoom), crop)
    p = os.path.join(a.out, f'at_{a.at:.2f}_{cx}_{cy}.png')
    F[0][1].save(p), print(p, F[0][1].size)
elif a.t0 is not None:
    w = min(400, cw)
    F = frames(a.t0, a.t1, a.step, w, round(ch * w / cw / 2) * 2, crop)
    c = max(2, min(5, 2000 // (w + 6)))
    per = c * max(1, 1700 // (F[0][1].height + 20))
    for i in range(0, len(F), per):
        sheet(F[i:i + per], c, os.path.join(a.out, f'slow_{a.t0:.2f}_{a.t1:.2f}_{cx}_{cy}_{i // per}.png'))
else:
    F = frames(0, dur, a.step, 244, round(H * 244 / W / 2) * 2)
    for i in range(0, len(F), 24):
        sheet(F[i:i + 24], 8, os.path.join(a.out, f'sheet_{i // 24:02d}.png'))
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.film, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], stdout=subprocess.PIPE).stdout, np.float32)
    with open(os.path.join(a.out, 'sound.txt'), 'a') as f:
        f.write('loudness in dB per half second:\n' + ' '.join(f'{i / 2:.1f}:{20 * np.log10(np.sqrt((x[i * 8000:(i + 1) * 8000] ** 2).mean()) + 1e-6):.0f}' for i in range(len(x) // 8000)) + '\n')
        if a.script:
            f.write('what is said, in seconds:\n' + ''.join(f'{p:.2f}-{q:.2f}  {t}\n' for p, q, t in json.load(open(a.script))))
    print(os.path.join(a.out, 'sound.txt'))
