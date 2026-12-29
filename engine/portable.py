"""Finds fonts, ffmpeg and a Chrome-like browser on Windows, macOS and Linux, so no script hard-codes a path."""
import os, shutil, sys
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.environ.get

FONT_DIRS = [os.path.join(HERE, 'fonts'), os.path.join(ENV('WINDIR', r'C:\Windows'), 'Fonts'), os.path.join(ENV('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'),
             '/System/Library/Fonts', '/System/Library/Fonts/Supplemental', '/Library/Fonts', os.path.expanduser('~/Library/Fonts'),
             '/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/truetype/liberation', '/usr/share/fonts/truetype/msttcorefonts', '/usr/share/fonts/opentype/noto',
             '/usr/share/fonts/truetype/noto', '/usr/share/fonts/TTF', '/usr/share/fonts/noto-cjk', os.path.expanduser('~/.local/share/fonts')]

# first match wins. To override one, put your own file in engine/fonts/ and call it heavy.ttf, sans.ttf ...
FONTS = {
    'heavy': ['heavy.ttf', 'ariblk.ttf', 'Arial Black.ttf', 'Arial_Black.ttf', 'Impact.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf'],
    'technical': ['technical.ttf', 'bahnschrift.ttf', 'DIN Alternate Bold.ttf', 'Arial Narrow Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'DejaVuSansCondensed-Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'sans': ['sans.ttf', 'arial.ttf', 'Arial.ttf', 'LiberationSans-Regular.ttf', 'DejaVuSans.ttf'],
    'sans_bold': ['sans_bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'LiberationSans-Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'serif_bold': ['serif_bold.ttf', 'georgiab.ttf', 'Georgia Bold.ttf', 'Georgia_Bold.ttf', 'timesbd.ttf', 'LiberationSerif-Bold.ttf', 'DejaVuSerif-Bold.ttf'],
    'script': ['script.ttf', 'segoescb.ttf', 'segoesc.ttf', 'Brush Script.ttf', 'Bradley Hand Bold.ttf', 'georgiab.ttf', 'DejaVuSerif-Bold.ttf'],
    'japanese': ['japanese.ttf', 'YuGothB.ttc', 'meiryob.ttc', 'msgothic.ttc', 'ヒラギノ角ゴシック W6.ttc', 'Hiragino Sans GB.ttc', 'NotoSansCJK-Bold.ttc', 'NotoSansCJK-Regular.ttc'],
}
_cache, found = {}, {}


def fontfile(name):
    """full path of a font file by its name, or None"""
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if d and os.path.exists(p):
            return p
    return None


def font(kinds, size):
    """kinds: 'heavy', or a list of kinds and file names in order of preference"""
    kinds = [kinds] if isinstance(kinds, str) else list(kinds)
    key = (tuple(kinds), int(size))
    if key not in _cache:
        for k in kinds:
            for n in FONTS.get(k, [k]):
                p = fontfile(n)
                try:
                    if p:
                        _cache[key] = ImageFont.truetype(p, int(size))
                        found[k] = p
                        return _cache[key]
                except OSError:
                    continue
        _cache[key] = ImageFont.load_default(int(size))
        found[kinds[0]] = 'Pillow default font (works, looks plainer)'
    return _cache[key]


def ffmpeg():
    """env FFMPEG, then tools/ in the project folder, then PATH, then the copy that `pip install imageio-ffmpeg` brings"""
    exe = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
    for p in (ENV('FFMPEG'), os.path.join(os.path.dirname(HERE), 'tools', exe), shutil.which('ffmpeg')):
        if p and os.path.exists(p):
            return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit('ffmpeg not found. Run:  python -m pip install imageio-ffmpeg')


def chrome():
    """a browser that can use the graphics card (Chrome, Edge, Chromium or Brave). env CHROME overrides"""
    spots = [ENV('CHROME')]
    for base in (ENV('PROGRAMFILES'), ENV('PROGRAMFILES(X86)'), ENV('LOCALAPPDATA')):
        if base:
            spots += [os.path.join(base, *p) for p in (('Google', 'Chrome', 'Application', 'chrome.exe'), ('Microsoft', 'Edge', 'Application', 'msedge.exe'),
                                                       ('BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe'), ('Chromium', 'Application', 'chrome.exe'))]
    for app in ('Google Chrome', 'Microsoft Edge', 'Chromium', 'Brave Browser'):
        spots.append(f'/Applications/{app}.app/Contents/MacOS/{app}')
    spots += [shutil.which(n) for n in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge')]
    for p in spots:
        if p and os.path.exists(p):
            return p
    raise SystemExit('No Chrome or Edge found. The 3D engine draws with the graphics card through it. Install Google Chrome, or set CHROME to its path')


def browser_flags(profile):
    """hidden window, its own throw-away profile, WebGPU on. Your normal browser and its data are never touched"""
    f = ['--headless=new', '--enable-unsafe-webgpu', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-background-networking',
         '--disable-sync', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--user-data-dir=' + profile]
    return f + (['--enable-features=Vulkan', '--use-angle=vulkan'] if sys.platform.startswith('linux') else [])


def swap(new, out):
    """the finished new video takes the place of the old one: one file per video, and never a half-finished one"""
    try:
        os.replace(new, out)
    except PermissionError:
        raise SystemExit(f'{out} is open in another program, so it could not be replaced. Close it and rename {new} yourself, or render again')
