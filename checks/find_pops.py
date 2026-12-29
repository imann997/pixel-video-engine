"""Finds things that appear or vanish in a single frame, also when they are small.

  python find_pops.py film.mp4

The picture is divided into 48 tiles. For every frame and tile: how much does it change, compared with the frames just before and after?
About x1.5 is normal (key frames of the video file). From x1.8 on, look at that moment. Planned cuts show up as well.
The film is treated as a loop, so the step from the last frame to the first is checked too."""
import subprocess, sys
import numpy as np

W, H, ROWS, COLS = 480, 270, 6, 8


def main(film):
    size = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', film], capture_output=True, text=True, check=True).stdout.strip().split(',')
    a, b = map(int, size[2].split('/'))
    fps = a / b
    w, h = (W, H) if int(size[0]) >= int(size[1]) else (H, W)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    f = np.concatenate([f, f[:1]])
    hh, ww = h // ROWS, w // COLS
    d = np.abs(np.diff(f, axis=0))[:, :hh * ROWS, :ww * COLS].reshape(len(f) - 1, ROWS, hh, COLS, ww).mean((2, 4))
    n, found = len(d), []
    for i in range(n):
        near = np.median(np.stack([d[(i + k) % n] for k in (-4, -3, -2, 2, 3, 4)]), 0)
        q = d[i] / (near + 0.6)
        r, c = np.unravel_index(q.argmax(), q.shape)
        found.append((q[r, c], (i + 1) % n / fps, r, c))
    for q, t, r, c in sorted(found, reverse=True)[:8]:
        print('LOOK' if q > 1.8 else 'ok  ', f'{t:7.2f} s   x{q:.1f}   {100 * r // ROWS} % from the top, {100 * c // COLS} % from the left')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
