"""Finds fonts and ffmpeg on Windows, macOS and Linux, so the video scripts never hard-code a path."""
import os, shutil
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

# first match wins. Drop your own .ttf in studio/fonts/ named serif_bold.ttf, sans.ttf ... to override.
FONTS = {
    'serif_bold': [r"C:\Windows\Fonts\georgiab.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
                   "/Library/Fonts/Georgia Bold.ttf", "/usr/share/fonts/truetype/msttcorefonts/Georgia_Bold.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    'sans_bold': [r"C:\Windows\Fonts\arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    'sans': [r"C:\Windows\Fonts\arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf"],
    'script': [r"C:\Windows\Fonts\segoescb.ttf", "/System/Library/Fonts/Supplemental/Brush Script.ttf",
               "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
}
_cache, found = {}, {}


def load_font(kind, size):
    key = (kind, size)
    if key not in _cache:
        for path in [os.path.join(HERE, 'fonts', kind + '.ttf')] + FONTS[kind]:
            try:
                _cache[key] = ImageFont.truetype(path, size)
                found[kind] = path
                break
            except OSError:
                continue
        else:
            _cache[key] = ImageFont.load_default(size)
            found[kind] = 'Pillow default font (titles will look plainer)'
    return _cache[key]


def ffmpeg():
    """env FFMPEG, then studio/tools/, then PATH, then the copy that `pip install imageio-ffmpeg` brings."""
    exe = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
    for p in (os.environ.get('FFMPEG'), os.path.join(HERE, 'tools', exe), shutil.which('ffmpeg')):
        if p and os.path.exists(p):
            return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg not found. Run:  python -m pip install imageio-ffmpeg")
