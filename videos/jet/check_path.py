"""Does the camera or the hero ever go through something?   python check_path.py      (a few seconds, no graphics card needed)
Run it after every change to fly(), KEYS or the buildings, before rendering anything. A camera inside a tower for three frames is easy to miss on a sheet and ruins the film."""
import numpy as np
import film as R

B = R.blocks()
city = B[B[:, 3] == 1]
towers = np.array([[*(c - [6, 0, 6]), 0, *(c + [6, 74, 6]), 0] for c in R.towers()])
hit, turn, prev = {'camera inside something': set(), 'hero inside something': set(), 'hero hidden behind something': set()}, [], None
for f in range(300, int(R.DUR * R.FPS)):
    t = f / R.FPS
    pos, M = R.fly(round(R.clock(t), 5))
    eye, _, _, fwd, _ = R.camera(t, pos)
    b = towers if t >= 10.98 else np.concatenate([city, towers]) if t >= 6 else np.zeros((0, 8))      # the plain blocks, later the detailed city
    if eye[1] < 1.5 or (t >= 10.98 and abs(eye[0]) > 44.5):
        hit['camera inside something'].add(round(t, 2))
    if len(b):
        if ((eye > b[:, :3] - .8) & (eye < b[:, 4:7] + .8)).all(1).any():
            hit['camera inside something'].add(round(t, 2))
        for p in ([0, 0, -10], [0, 0, 8], [6.7, 0, 2.5], [-6.7, 0, 2.5]):                              # nose, tail, wing tips
            w = pos + M @ np.array(p, float)
            if w[1] < 0 or ((w > b[:, :3]) & (w < b[:, 4:7])).all(1).any():
                hit['hero inside something'].add(round(t, 2))
        d = pos - eye
        d = np.where(abs(d) < 1e-6, 1e-6, d)
        lo, hi = (b[:, :3] - eye) / d, (b[:, 4:7] - eye) / d
        n, x = np.minimum(lo, hi).max(1), np.maximum(lo, hi).min(1)
        if ((n < x) & (x > 0) & (n < .97)).any():
            hit['hero hidden behind something'].add(round(t, 2))
    if prev is not None:
        turn.append((np.degrees(np.arccos(np.clip(fwd @ prev, -1, 1))) * R.FPS, t))
    prev = fwd
for k, v in hit.items():
    print(f"{'GOOD' if not v else 'LOOK'}  {k}: {', '.join(f'{x} s' for x in sorted(v)[:10]) or 'never'}")
v, t = max(turn)
print(f"{'GOOD' if v < 60 else 'LOOK'}  fastest camera turn: {v:.0f} degrees a second, at {t:.1f} s (above about 60 people lose the subject)")
print(f"{'GOOD' if abs(R.clock(28.) - 24) < .01 else 'LOOK'}  loop: the flight clock ends on {R.clock(28.):.3f} (must be a whole number of swings, here 24)")
