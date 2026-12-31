"""Is this computer ready?   python setup_check.py          (about 20 seconds, installs nothing, changes nothing)

Part 1 is needed for every video. Part 2 (the graphics card test) only matters for evolution films."""
import http.server, os, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'engine'))
ok2d = ok3d = True


def line(good, name, text):
    print(f"{'ok     ' if good else 'MISSING'}  {name}: {text}", flush=True)
    return good


print('--- 1. explainer videos')
ok2d &= line(sys.version_info >= (3, 10), 'Python', sys.version.split()[0] + ('' if sys.version_info >= (3, 10) else '  (3.10 or newer, from python.org)'))
need = []
for mod, name in (('numpy', 'numpy'), ('PIL', 'Pillow')):
    try:
        line(True, name, __import__(mod).__version__)
    except ImportError:
        need.append(name)
        line(False, name, 'not installed')
if need:
    raise SystemExit('\nInstall them first:  python -m pip install -r requirements.txt')
import portable
try:
    ff = portable.ffmpeg()
    v = subprocess.run([ff, '-version'], capture_output=True, text=True).stdout.split('\n')[0]
    enc = subprocess.run([ff, '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
    ok2d &= line('libx264' in enc, 'ffmpeg', v[:58] if 'libx264' in enc else 'found, but it cannot write H.264. Run  python -m pip install imageio-ffmpeg')
except SystemExit as e:
    ok2d &= line(False, 'ffmpeg', str(e))
tmp = tempfile.mkdtemp(prefix='video_check_')
pic = os.path.join(tmp, 'starter.png')
r = subprocess.run([sys.executable, 'popcorn.py', 'still', pic, '21.3'], cwd=os.path.join(HERE, 'videos', 'popcorn'), capture_output=True, text=True)
ok2d &= line(r.returncode == 0 and os.path.exists(pic), 'test picture', pic if r.returncode == 0 else r.stderr[-500:])
free = shutil.disk_usage(HERE).free / 1e9
line(free > 5, 'free disk space', f'{free:.0f} GB (an explainer needs about 1 GB while it renders, a 4K evolution film about 5 GB)')
print(f"       {os.cpu_count()} processor threads: frames are drawn {max(1, min(10, (os.cpu_count() or 4) - 2))} at a time (environment WORKERS changes that)")

print('--- 2. version-evolution films (3D)')
PAGE = b"""<!doctype html><script type=module>
let s; try {
  if (!navigator.gpu) throw 'this browser has no WebGPU';
  const a = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' }); if (!a) throw 'no graphics card available to the browser';
  const i = a.info || {}, d = await a.requestDevice(), L = a.limits;
  const t = d.createTexture({ size: [64, 64], format: 'rgba16float', sampleCount: 4, usage: 16 }); t.destroy();
  s = 'OK ' + [i.vendor, i.architecture, i.description].filter(Boolean).join(' ') + '|' + L.maxTextureDimension2D + '|' + L.maxStorageBufferBindingSize + '|' + (a.isFallbackAdapter || i.isFallbackAdapter || /swiftshader|llvmpipe|basic render/i.test(i.description + i.vendor + i.architecture) ? 'soft' : 'card');
} catch (e) { s = 'NO ' + (e.message || e) }
await fetch('/r', { method: 'POST', body: s });</script>"""
ans, got = [], threading.Event()


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200), self.send_header('Content-Type', 'text/html'), self.end_headers(), self.wfile.write(PAGE)

    def do_POST(self):
        ans.append(self.rfile.read(int(self.headers.get('Content-Length', 0))).decode('utf8', 'replace'))
        self.send_response(200), self.end_headers(), got.set()


try:
    exe = portable.chrome()
    line(True, 'browser', os.path.basename(exe))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = os.path.join(tmp, 'profile')
    p = subprocess.Popen([exe] + portable.browser_flags(prof) + [f'http://127.0.0.1:{srv.server_port}/'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    got.wait(40)
    p.terminate()
    srv.shutdown()
    if ans and ans[0].startswith('OK'):
        name, tex, buf, kind = ans[0][3:].split('|')
        ok3d &= line(kind == 'card' and int(tex) >= 8192, 'graphics card', f"{name or 'found'}, largest picture {tex}, buffers up to {int(buf) >> 20} MB" + ('' if kind == 'card' else '  (software only: it would work, but take hours)'))
    else:
        ok3d &= line(False, 'graphics card', ans[0][3:] if ans else 'the browser did not answer. Update Chrome and the graphics driver')
except SystemExit as e:
    ok3d &= line(False, 'browser', str(e))
for k in ('heavy', 'technical', 'japanese'):
    portable.font(k, 20)
print('       letters: ' + ', '.join(f'{k} = {os.path.basename(v)}' for k, v in portable.found.items()))

print()
print('Explainer videos: ' + ('READY.  Try  python make_video.py popcorn' if ok2d else 'not ready, see MISSING above'))
print('Evolution videos: ' + ('READY.  cd videos/jet, then  python film.py sheet look.png "1,5,9,13,17,21" 6   (the first run builds caches for a minute or two)' if ok3d and ok2d else 'not ready, see MISSING above. Explainer videos do not need this'))
sys.exit(0 if ok2d else 1)
