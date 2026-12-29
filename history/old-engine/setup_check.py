"""Is this computer ready to make videos?   python setup_check.py      (a few seconds, installs nothing)"""
import sys, os, subprocess, tempfile

ok = True


def line(good, name, detail):
    global ok
    ok = ok and good
    print(f"{'ok     ' if good else 'MISSING'}  {name}: {detail}")


line(sys.version_info >= (3, 9), "Python", sys.version.split()[0] + ("" if sys.version_info >= (3, 9) else " (3.10 or newer is recommended)"))
need = []
for mod, pip in (("numpy", "numpy"), ("PIL", "Pillow")):
    try:
        m = __import__(mod)
        line(True, pip, m.__version__)
    except ImportError:
        need.append(pip)
        line(False, pip, f"run  python -m pip install {pip}")
if need:
    sys.exit("\nInstall those first:  python -m pip install -r requirements.txt")

import portable  # noqa: E402
try:
    ff = portable.ffmpeg()
    v = subprocess.run([ff, "-version"], capture_output=True, text=True).stdout.split("\n")[0]
    enc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    line("libx264" in enc, "ffmpeg", v[:60] if "libx264" in enc else "found, but without the libx264 encoder. Run  python -m pip install imageio-ffmpeg")
except SystemExit as e:
    line(False, "ffmpeg", str(e))
for kind in portable.FONTS:
    portable.load_font(kind, 15)
best = os.path.basename(portable.found['serif_bold'])
line(True, "title font", best + ("" if "eorgia" in best else "  (works; the examples use Georgia Bold, so titles will look a little different)"))

if ok:
    out = os.path.join(tempfile.mkdtemp(prefix="pixel_check_"), "frame.png")
    r = subprocess.run([sys.executable, "doorbell.py", "--sheet", "0,9,25", out], cwd=portable.HERE, capture_output=True, text=True)
    line(r.returncode == 0 and os.path.exists(out), "test picture", out if r.returncode == 0 else r.stderr[-400:])
print("\nReady. Next:  python doorbell.py --audio doorbell_audio.wav" if ok else "\nNot ready yet, see the MISSING lines.")
sys.exit(0 if ok else 1)
