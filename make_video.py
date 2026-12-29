"""One command for a finished explainer video.

  python make_video.py popcorn            the song, the frames, the finished file: output/popcorn.mp4
  python make_video.py onion preview      24 moments on one picture (seconds instead of minutes)
  python make_video.py onion check        the automatic quality checks on the finished file

The jet film needs a graphics card and has its own script: videos/jet/make.py"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEOS = {'popcorn': ('popcorn', 'popcorn'), 'mosquito': ('mosquito', 'bite'), 'onion': ('onion', 'onion')}       # name: folder, script


def run(folder, *args):
    subprocess.run([sys.executable, '-W', 'ignore', *args], cwd=folder, check=True)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in VIDEOS:
        raise SystemExit(__doc__)
    name, what = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'render'
    sub, script = VIDEOS[name]
    folder, out = os.path.join(HERE, 'videos', sub), os.path.join(HERE, 'output')
    os.makedirs(out, exist_ok=True)
    film, song = os.path.join(out, name + '.mp4'), os.path.join(out, name + '.wav')
    if what == 'preview':
        code = f'import {script} as m; print(m.BEATS)'
        beats = float(subprocess.run([sys.executable, '-W', 'ignore', '-c', code], cwd=folder, capture_output=True, text=True, check=True).stdout)
        run(folder, script + '.py', 'sheet', os.path.join(out, name + '.png'), ','.join(f'{beats * (i + 0.5) / 24:.2f}' for i in range(24)), '8', '0.25')
        print('wrote', os.path.join(out, name + '.png'))
    elif what == 'check':
        run(HERE, os.path.join('checks', 'check_video.py'), film)
    else:
        run(folder, script + '_score.py', song)
        run(folder, script + '.py', 'render', film, song)


if __name__ == '__main__':
    main()
