"""Automatic quality check for a video script.  Takes well under a minute.
  python check.py doorbell                         picture + timeline checks
  python check.py doorbell doorbell_audio.wav      ... and the soundtrack

Every check exists because that mistake really happened. It cannot judge taste: still look at contact
sheets, and still have a person LISTEN before posting.
"""
import sys, os, importlib, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np

STEP = 3                      # look at every 3rd frame (0.1 s apart)


SPY = {'bad': {}, 'out': {}, 'now': [0.0]}


def spy_on_text():
    """watch the caption functions. Lettering painted on objects may leave the frame; captions may not."""
    import pixfont, core
    if 'on' in SPY:
        return
    SPY['on'] = True
    text0, card0, strip0, label0 = pixfont.draw_text, core.draw_card, core.draw_strip, core.draw_label
    now, out = SPY['now'], SPY['out']

    def draw_text(img, x, y, s, *a, **k):
        for ch in s:
            if ch not in pixfont.G and ch.upper() not in pixfont.G:
                SPY['bad'].setdefault((ch, s), now[0])
        return text0(img, x, y, s, *a, **k)

    def draw_card(img, b, b0, title, num=None, big=False, **k):
        f = core.font(23 if big else 15)
        w = max(f.getlength(t) for t in title.split('\n')) + (44 if big else 40)
        if w > core.W - 8:
            out.setdefault(title.replace('\n', ' / '), now[0])
        return card0(img, b, b0, title, num=num, big=big, **k)

    def draw_strip(img, b, b0, s, *a, **k):
        if core.tw(s) + 14 > core.W - 8:
            out.setdefault(s, now[0])
        return strip0(img, b, b0, s, *a, **k)

    def draw_label(img, v, b, b0, s, anchor, *a, **k):
        x, y = v.p(*anchor)
        if b >= b0 + 1 and not (0 <= x <= core.W and 0 <= y <= core.H):
            out.setdefault(s + ' (points at something off screen)', now[0])
        return label0(img, v, b, b0, s, anchor, *a, **k)
    pixfont.draw_text, core.draw_card, core.draw_strip, core.draw_label = draw_text, draw_card, draw_strip, draw_label


def scan(job):
    """render a run of frames; return what the text drawing did and how much each frame changed."""
    mod, frames = job
    sys.argv = [mod]
    spy_on_text()                        # has to happen before the video script copies the names out of core
    m = importlib.import_module(mod)
    from core import beat_of_frame
    bad, seen_out, now = SPY['bad'], SPY['out'], SPY['now']
    out, prev = [], None
    for f in frames:
        now[0] = beat_of_frame(f)
        a = np.asarray(m.render_frame(now[0]).convert('RGB')).astype(np.int16)
        g = a.mean(axis=2)
        out.append((f, float(g.mean()), None if prev is None else float((np.abs(g - prev) > 12).mean())))
        prev = g
    return bad, seen_out, out


def main():
    mod = sys.argv[1].replace('.py', '')
    wav = sys.argv[2] if len(sys.argv) > 2 else None
    sys.path.insert(0, os.getcwd())
    sys.argv = [mod]
    m = importlib.import_module(mod)
    import core
    problems = []

    def report(ok, name, detail):
        print(f"{'ok  ' if ok else 'LOOK'}  {name}: {detail}")
        if not ok:
            problems.append(name)

    # ---- timeline ----
    beats = sorted(e[0] for e in m.EVENTS)
    g, at = max((b - a, a) for a, b in zip(beats, beats[1:]) if a < 56)            # the ending may breathe
    report(g <= 2.01, "something happens all the time", f"longest gap between events {g:.2f} beats (at beat {at:.2f}); aim for 1, never over 2")
    names = {e[1] for e in m.EVENTS}
    report({'speedup', 'finale', 'tape_stop'} <= names, "standard arc", "hook, slow-down, speed-ups and finale are present")
    for (b0, b1, num, title, sub, subb) in m.CARDS:
        if sub and (b1 - subb) * core.SPB < 1.2:
            report(False, "reading time", f'"{sub}" is on screen {(b1 - subb) * core.SPB:.1f}s, give it 1.2s or more')

    # ---- pictures ----
    n = core.TOTAL_FRAMES
    fr = list(range(0, n, STEP)) + [n - 1]
    workers = max(1, min(4, (os.cpu_count() or 2) // 2))
    size = len(fr) // (workers * 2) + 1
    jobs = [(mod, fr[max(0, i - 1):i + size]) for i in range(0, len(fr), size)]
    bad, off, lum, chg = {}, {}, {}, {}
    with ProcessPoolExecutor(workers) as ex:
        for b_, o_, rows in ex.map(scan, jobs):
            bad.update(b_)
            for s, b in o_.items():
                off[s] = min(b, off.get(s, 99))
            for f, l, c in rows:
                lum[f] = l
                if c is not None:
                    chg[f] = c
    report(not bad, "font", "every character exists" if not bad else
           "missing from pixfont.G (draws as '?'): " + ", ".join(f"{c!r} in \"{s}\" (beat {b:.1f})" for (c, s), b in list(bad.items())[:6]))
    report(not off, "captions fit", "every card, strip and label fits" if not off else
           "too wide or off screen: " + ", ".join(f'"{s}" (beat {b:.1f})' for s, b in list(off.items())[:6]))
    still, worst, wb = 0, 0, 0
    for f in sorted(chg):
        still = still + 1 if chg[f] < 0.002 else 0
        if still > worst:
            worst, wb = still, core.beat_of_frame(f)
    report(worst * STEP / core.FPS <= 0.75, "never frozen", f"longest nearly still stretch {worst * STEP / core.FPS:.1f}s (ends at beat {wb:.1f})")
    F = sorted(lum)
    jump = max(((abs(lum[b] - lum[a]), core.beat_of_frame(b)) for a, b in zip(F, F[1:])
                if 51.6 <= core.beat_of_frame(b) < 58 and abs(core.beat_of_frame(b) - 56) > 0.3), default=(0, 0))
    report(jump[0] < 20, "calm climax", f"biggest brightness jump in the drop {jump[0]:.1f} of 255 (beat {jump[1]:.1f}); a white flash is 25+")
    a = np.asarray(m.render_frame(0.0).convert('L')).astype(int)
    z = np.asarray(m.render_frame(core.beat_of_frame(n - 1)).convert('L')).astype(int)
    c = np.asarray(m.render_frame(core.beat_of_frame(1)).convert('L')).astype(int)
    seam, normal = float((np.abs(a - z) > 24).mean()), float((np.abs(c - a) > 24).mean())
    report(seam < max(0.06, 1.6 * normal), "loop",
           f"{seam * 100:.1f}% of the picture changes across the loop, {normal * 100:.1f}% between two ordinary frames")

    # ---- sound ----
    if wav:
        with wave.open(wav) as w:
            sr = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(float) / 32768
        at = lambda b: int(b * core.SPB * sr)
        db = lambda b0, b1: 20 * np.log10(np.sqrt((x[at(b0):at(b1)] ** 2).mean()) + 1e-9)
        verses, build, breath, drop, end = db(6, 46), db(50, 51.75), db(51.78, 51.97), db(52, 56), db(56, 58)
        total = db(0, core.TOTAL_BEATS)
        report(-16 <= total <= -13, "loudness", f"whole track {total:.1f} dBFS (aim for about -14.5)")
        report(2.0 <= drop - verses <= 6.0, "the drop lifts, not blasts", f"drop is {drop - verses:+.1f} dB over the verses (aim for +3 to +5)")
        report(build > verses, "the build climbs", f"last bar of the build is {build - verses:+.1f} dB over the verses")
        report(10 <= drop - breath <= 40, "short breath before the drop", f"{breath:.0f} dBFS for a moment (a dip, not dead silence)")
        report(end < drop, "the ending resolves", f"ending is {end - drop:+.1f} dB against the drop (should be quieter)")
        report(abs(len(x) / sr - core.TOTAL_BEATS * core.SPB) < 0.05, "length", f"{len(x) / sr:.2f}s of sound")
    print("\nAll checks passed. Now look at a contact sheet and have someone listen to it." if not problems else
          f"\n{len(problems)} thing(s) to look at: " + ", ".join(problems))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
