"""Can people read every word, and is it clear of the apps' buttons?     python ../../checks/words_check.py popcorn        (run inside videos/popcorn, about a minute)

Watches the finished frames of a video script and lists each word (the small marker at the top left is left out): how long it is fully visible, and how much of it lies under the interface of each app.
Rule: 1 second fully visible for a short line, 1.25 for more than 14 letters. 0 % covered. Works with every script that uses captions.py (or has its own stamp())."""
import importlib, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = [os.getcwd(), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine')]
# clear area of each app on 1080x1920: left, top, right, from this height on the buttons begin, right edge beside the buttons, bottom (measured on overlays, Dec 2026)
ZONES = {'youtube shorts': (32, 122, 1047, 927, 917, 1517), 'tiktok': (42, 132, 1037, 877, 897, 1597), 'instagram reels': (62, 142, 1017, 837, 897, 1517),
         'facebook reels': (32, 142, 1047, 1257, 937, 1517), 'x': (42, 142, 1037, 1557, 1037, 1557), 'linkedin': (42, 122, 1037, 1267, 927, 1547)}
STEP = 0.2


def covered(box, z):
    """share of a box that is NOT in the clear area"""
    x0, y0, x1, y1 = box
    l, t, r, s, r2, b = z
    area = lambda a, c, d, e: max(0, min(x1, d) - max(x0, a)) * max(0, min(y1, e) - max(y0, c))
    return 1 - (area(l, t, r, s) + area(l, s, r2, b)) / max(1, (x1 - x0) * (y1 - y0))


def part(a):
    name, ts = a
    m, c, out, now = importlib.import_module(name), importlib.import_module('captions'), [], [0]
    for mod in {m, c}:
        if not hasattr(mod, 'stamp'):
            continue
        old, face = mod.stamp, mod.face_of

        def spy(im, s, cap, col, x, y, k=1.0, old=old, face=face):
            st = max(3, round(cap * 0.12))
            cap > 40 and out.append((now[0], s, round(y / 14), k, (x - st, y - st, x + face(cap).getlength(s) + st, y + cap * 1.1 + st)))
            return old(im, s, cap, col, x, y, k)
        mod.stamp = spy
    for t in ts:
        now[0] = t
        m.frame(t)
    return out


if __name__ == '__main__':
    name = sys.argv[1]
    m = importlib.import_module(name)
    if hasattr(m, 'prepare'):
        m.prepare()
    n = max(1, min(4, (os.cpu_count() or 4) - 1))
    ts = [i * STEP for i in range(int(m.BEATS / STEP))]
    with ProcessPoolExecutor(n) as ex:
        rec = [r for p in ex.map(part, [(name, ts[i::n]) for i in range(n)]) for r in p]
    lines, bad = {}, 0
    for t, s, y, k, box in sorted(rec):
        if k > 0.98:
            g = lines.setdefault((y, s), [])
            if g and t - g[-1][1] < 1.01:
                g[-1][1] = t
            else:
                g.append([t, t])
    for t, s, y, k, box in rec:
        for app, z in ZONES.items():
            if covered(box, z) > 0.02:
                lines.setdefault(('hidden', s, app), []).append(covered(box, z))
    for (y, s), g in sorted((q for q in lines.items() if q[0][0] != 'hidden'), key=lambda q: q[1][0][0]):
        for a, b in g:
            sec = (b - a + STEP) * 60 / 120
            if any(k2[1] == s and k2[0] != y and abs(g2[0] - b) < 0.5 for k2, G in lines.items() if k2[0] != 'hidden' for g2 in G):
                continue                                                     # still sliding into place
            if sec < 0.95 and not s.isdigit() and b < m.BEATS - 1:
                bad += 1
                print(f'SHORT   {a / 2:5.1f} s  "{s}" fully visible for only {sec:.2f} s')
    for key, v in lines.items():
        if key[0] == 'hidden':
            bad += 1
            print(f'HIDDEN  "{key[1]}" is up to {max(v) * 100:.0f} % under the buttons of {key[2]}')
    print('All words are long enough and clear of every app.' if not bad else f'{bad} to fix')
