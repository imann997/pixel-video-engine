"""Renders the whole version-evolution film: pieces side by side, joined, with sound.

  python make.py draft film.mp4       720 wide, for judging motion and timing
  python make.py full  film.mp4       1080 wide
  python make.py 4k    film.mp4       2160 wide, plus a 1080 copy scaled down from it (the sharpest 1080 there is)

It writes film.wav next to the video. An existing video is replaced, but only once the new one is complete."""
import os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP = dict(draft=(720, 3, 3), full=(1080, 3, 3), **{'4k': (2160, 8, 2)})       # width, pieces, pieces at once (4K: two; three ran out of memory)


def main():
    kind, out = sys.argv[1], os.path.abspath(sys.argv[2])
    width, n, at_once = SETUP[kind]
    at_once = int(os.environ.get('AT_ONCE', at_once))
    t0, FF, base = time.time(), portable.ffmpeg(), os.path.splitext(out)[0]
    subprocess.run([sys.executable, os.path.join(HERE, 'film_score.py'), base + '.wav'], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'film.py'), 'prepare'], check=True)         # caches once, before the pieces start
    import film
    edge = [round(film.DUR * film.FPS * i / n) / film.FPS for i in range(n + 1)]
    env = dict(os.environ, FILM_W=str(width))
    part = lambda i: f'{base}_part{i}.mp4'
    todo, run, tries = list(range(n)), {}, {}
    while todo or run:
        while todo and len(run) < (1 if any(tries.get(i) for i in todo[:1]) else at_once):
            i = todo.pop(0)
            run[i] = subprocess.Popen([sys.executable, os.path.join(HERE, 'film.py'), 'film', part(i), str(edge[i]), str(edge[i + 1])], env=env)
        time.sleep(0.5)
        for i, p in list(run.items()):
            if p.poll() is None:
                continue
            del run[i]
            if p.returncode:
                tries[i] = tries.get(i, 0) + 1
                if tries[i] > 2:
                    raise SystemExit(f'piece {i} failed three times. Close other programs, or set AT_ONCE=1')
                print(f'piece {i} stopped (usually memory); trying it again alone')
                todo.append(i)
            else:
                print(f'piece {i + 1} of {n} ready after {time.time() - t0:.0f} s', flush=True)
    lst = base + '_parts.txt'
    with open(lst, 'w', encoding='utf8') as f:
        f.writelines(f"file '{part(i).replace(os.sep, '/')}'\n" for i in range(n))
    subprocess.run([FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', base + '.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', base + '_new.mp4'], check=True)
    for i in range(n):
        os.remove(part(i))
    os.remove(lst)
    if kind == '4k':
        subprocess.run([FF, '-y', '-v', 'error', '-i', base + '_new.mp4', '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', base + '_1080_new.mp4'], check=True)
        portable.swap(base + '_1080_new.mp4', base + '_1080.mp4')
    portable.swap(base + '_new.mp4', out)
    print(f'{out} finished in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
