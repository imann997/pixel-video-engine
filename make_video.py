"""One command for a finished video.

  python make_video.py train              Night Train, the loop at the top of the README: output/train.mp4
  python make_video.py passenger          The Passenger, slow: about 15 minutes on 4 cores
  python make_video.py popcorn            the song, the frames, the finished file: output/popcorn.mp4
  python make_video.py onion preview      24 moments on one picture (seconds instead of minutes)
  python make_video.py onion check        the automatic quality checks on the finished file

The jet film needs a graphics card and has its own script: videos/jet/make.py"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VIDEOS = {'train': ('train', 'train'), 'passenger': ('passenger', 'passenger'), 'popcorn': ('popcorn', 'popcorn'), 'mosquito': ('mosquito', 'bite'), 'onion': ('onion', 'onion')}       # name: folder, script
CUTS = {'popcorn': '4,6,7,20,24,28',                                         # beats with a planned cut: these jumps are no fault
        'onion': '8,11,15,16,28,31,34,37,38,42,50,55,60.4,64,68,69.9,72,73.8,74,74.2,75.9,78.5,78.7,81'}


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
        unit = 'LOOP' if name in ('train', 'passenger') else 'BEATS'         # the two loops count in seconds, the explainers in beats
        code = f'import {script} as m; print(m.{unit})'
        length = float(subprocess.run([sys.executable, '-W', 'ignore', '-c', code], cwd=folder, capture_output=True, text=True, check=True).stdout)
        run(folder, script + '.py', 'sheet', os.path.join(out, name + '.png'), ','.join(f'{length * (i + 0.5) / 24:.2f}' for i in range(24)), '8', '0.25')
        print('wrote', os.path.join(out, name + '.png'))
    elif what == 'check':
        if not os.path.exists(film):
            raise SystemExit(f'render it first: python make_video.py {name}')
        run(HERE, os.path.join('checks', 'check_video.py'), film, *(['--cuts', CUTS[name]] if name in CUTS else []))
    else:
        run(folder, script + '_score.py', song)
        run(folder, script + '.py', 'render', film, song)


if __name__ == '__main__':
    main()
