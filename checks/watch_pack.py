"""The nearest thing to watching a film in real time, for somebody who can only look at pictures.
    python watch_pack.py film.mp4 out/ [--script script.json] [--from 0 --to 6 --fps 6]
Writes timeline_XX.png: read it like a film strip, left to right, row by row. Under every picture: the second, the words being spoken just then, a bar for how loud it is (white)
and a bar for how much of the picture is changing (orange; red = a cut). Then numbers.txt: cuts, how long each shot lasts, the longest stretches where little changes, silent gaps, words a second.
script.json = [[start, end, "what is said"], ...] in seconds. The words of a line are spread over it by their length, so a single word can be off by about 0.2 s."""
import argparse, json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
a = argparse.ArgumentParser()
a.add_argument('film'), a.add_argument('out'), a.add_argument('--script'), a.add_argument('--from', dest='t0', type=float, default=0), a.add_argument('--to', dest='t1', type=float)
a.add_argument('--fps', type=float, default=4)
a = a.parse_args()
os.makedirs(a.out, exist_ok=True)
info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', a.film]))
W, H, dur = info['streams'][0]['width'], info['streams'][0]['height'], float(info['format']['duration'])
t1 = min(a.t1 or dur, dur)


def read(w, h, fps, t0=0.0, t1=dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-t', f'{t1 - t0:.3f}', '-i', a.film, '-vf', f'fps={fps}:round=up,scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


# ---- how much changes: small pictures, 20 a second
F = 20
S = read(54, 96, F).astype(np.int16)
d = np.r_[0, np.abs(np.diff(S, axis=0)).mean((1, 2, 3))]
share = np.r_[0, (np.abs(np.diff(S, axis=0)).max(-1) > 14).mean((1, 2))]                       # part of the picture that is different
calm = np.array([np.median(d[max(0, i - 6):i + 7]) for i in range(len(d))])
cuts = [i / F for i in range(1, len(d)) if d[i] > 14 and d[i] > 4 * calm[i] + 4 and d[i] == d[max(0, i - 4):i + 5].max()]
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', a.film, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], stdout=subprocess.PIPE).stdout, np.float32)
loud = lambda t, w=0.25: 20 * np.log10(np.sqrt((x[int(t * 16000):int((t + w) * 16000)] ** 2).mean() + 1e-9)) if int(t * 16000) < len(x) else -90
lines = json.load(open(a.script)) if a.script else []
words = []
for s, e, text in lines:
    q = text.split()
    n = np.cumsum([0] + [len(k) + 2 + 3 * (k[-1] in '.,!?') for k in q]).astype(float)
    words += [(s + (e - s) * n[i] / n[-1], k) for i, k in enumerate(q)]
if a.t1 or a.t0 or True:
    font = lambda s: ImageFont.load_default(size=s)
    P, w, h = read(230, round(H * 230 / W), a.fps, a.t0, t1), 230, round(H * 230 / W)
    cols, rows, foot = 8, 3, 62
    per = cols * rows
    for k in range(0, len(P), per):
        im = Image.new('RGB', (cols * (w + 8), rows * (h + foot)), (14, 14, 20))
        dr = ImageDraw.Draw(im)
        for i, p in enumerate(P[k:k + per]):
            t = a.t0 + (k + i) / a.fps
            X, Y = i % cols * (w + 8), i // cols * (h + foot)
            im.paste(Image.fromarray(p), (X, Y))
            said = ' '.join(q for s, q in words if t <= s < t + 1 / a.fps)
            dr.text((X + 3, Y + h + 2), f'{t:.2f}', fill=(255, 230, 90), font=font(15)), dr.text((X + 52, Y + h + 2), said[:30], fill=(150, 235, 255), font=font(15))
            m = share[int(t * F):int((t + 1 / a.fps) * F) + 1]
            cut = any(t <= c < t + 1 / a.fps for c in cuts)
            dr.rectangle([X + 3, Y + h + 26, X + 3 + max(1, int((w - 6) * np.clip((loud(t, 1 / a.fps) + 45) / 40, 0, 1))), Y + h + 33], fill=(235, 235, 235))
            dr.rectangle([X + 3, Y + h + 38, X + 3 + max(1, int((w - 6) * min(1, m.mean() * 2.2 if len(m) else 0))), Y + h + 45], fill=(255, 60, 60) if cut else (255, 160, 50))
        name = os.path.join(a.out, f'timeline_{a.t0:.0f}_{k // per:02d}.png')
        im.save(name), print(name, im.size)
if not a.t0 and not a.t1:
    out = [f'length {dur:.2f} s']
    edge = [0] + cuts + [dur]
    out.append('cuts (hard changes of picture): ' + ', '.join(f'{c:.2f}' for c in cuts))
    out.append('shots, seconds each: ' + ', '.join(f'{b - a_:.1f}' for a_, b in zip(edge, edge[1:])) + f'   longest {max(b - a_ for a_, b in zip(edge, edge[1:])):.1f} s')
    m = np.convolve(share, np.ones(F) / F, 'same')
    low, i = [], 0
    lim = max(0.02, np.percentile(m, 25))
    while i < len(m):
        j = i
        while j < len(m) and m[j] <= lim:
            j += 1
        if j - i >= F * 0.8:
            low.append((i / F, j / F))
        i = max(j, i + 1)
    out.append('calmest stretches (little of the picture changes): ' + (', '.join(f'{p:.1f}-{q:.1f}' for p, q in low) or 'none'))
    out.append('part of the picture that changes, per second, %: ' + ' '.join(f'{int(100 * share[i * F:(i + 1) * F].mean())}' for i in range(int(dur))))
    out.append('loudness per half second, dB: ' + ' '.join(f'{loud(i / 2, 0.5):.0f}' for i in range(int(dur * 2))))
    if lines:
        gaps = [(p[1], q[0]) for p, q in zip([[0, 0, '']] + lines, lines + [[dur, dur, '']]) if q[0] - p[1] > 0.35]
        n = sum(len(l[2].split()) for l in lines)
        out.append(f'words: {n}, {n / dur:.1f} a second over the film; words in the first 3 s: {sum(s < 3 for s, _ in words)}')
        out.append('nobody speaks: ' + (', '.join(f'{p:.1f}-{q:.1f}' for p, q in gaps) or 'never longer than 0.35 s'))
        out.append('spoken lines:'), out.extend(f'  {s:5.2f}-{e:5.2f}  {t}' for s, e, t in lines)
    open(os.path.join(a.out, 'numbers.txt'), 'w').write('\n'.join(out) + '\n'), print('numbers.txt written: open it only AFTER the first look at the timeline')
