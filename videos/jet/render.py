"""Runs the path tracer in a hidden Chrome window on the graphics card and brings the picture back as numpy arrays."""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import portable

HERE = os.path.dirname(os.path.abspath(__file__))


def look(eye, target, hfov, lens=0.0, focus=None, roll=0.0):
    eye, target = np.array(eye, float), np.array(target, float)
    f = target - eye; dist = np.linalg.norm(f); f /= dist
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
    up = np.cross(r, f)
    c, s = np.cos(np.radians(roll)), np.sin(np.radians(roll)); r, up = c * r + s * up, c * up - s * r
    return [*eye, 0, *r, np.tan(np.radians(hfov / 2)), *up, lens, *f, focus or dist]


def render(scene, cam, size=(540, 960), spp=64, bounces=5, mode=0, fog=(0, 0, 0, 0), misc=(0, 1, 1, 40), timeout=1500, quiet=False):
    """scene: dict from geo.pack(). fog = sigma, ambient, spray, vapour. misc = time, flame, wet, firefly cap."""
    m = scene['jet2world']; inv = np.linalg.inv(m)
    job = dict(size=list(size), spp=spp, bounces=bounces, mode=mode, cam=[float(x) for x in cam], report=max(1, spp // 6),
               atlas=list(scene['atlas'].shape[1::-1]), skin=list(scene['skin'].shape[2:0:-1]),
               w2j=[float(x) for x in inv[:3].ravel()], j2w=[float(x) for x in m[:3].ravel()], fog=list(fog), misc=list(misc))
    data = {k: np.ascontiguousarray(scene[k]).tobytes() for k in ('pos', 'attr', 'mat', 'mats', 'lights', 'atlas', 'skin')}
    out, done, errs = {}, threading.Event(), []

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def _send(self, b, t='application/octet-stream'):
            self.send_response(200); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            p = self.path
            if p == '/': self._send(open(os.path.join(HERE, 'pt.html'), 'rb').read(), 'text/html')
            elif p == '/pt.wgsl': self._send(open(os.path.join(HERE, 'pt.wgsl'), 'rb').read(), 'text/plain')
            elif p == '/job.json': self._send(json.dumps(job).encode(), 'application/json')
            elif p.startswith('/data/') and p[6:] in data: self._send(data[p[6:]])
            else: self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers()
        def do_POST(self):
            b = self.rfile.read(int(self.headers.get('Content-Length', 0))); self._send(b'ok')
            if self.path == '/log':
                s = b.decode('utf8', 'replace')
                if not quiet or 'ERROR' in s: print('  ', s[:1500], flush=True)
                if 'ERROR' in s: errs.append(s); threading.Timer(1.5, done.set).start()
            elif self.path.startswith('/result/'): out[self.path[8:]] = np.frombuffer(b, np.float32)
            elif self.path == '/done': done.set()

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); srv.handle_error = lambda *a: None; threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix='pt_chrome_')
    p = subprocess.Popen([portable.chrome()] + portable.browser_flags(prof) + [f'http://127.0.0.1:{srv.server_port}/'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ok = done.wait(timeout)
    finally:
        p.terminate()
        try: p.wait(10)
        except Exception: p.kill()
        srv.shutdown(); time.sleep(0.5); shutil.rmtree(prof, ignore_errors=True)
    if errs or not ok or 'accum' not in out: raise SystemExit('render failed: ' + (errs[0][:300] if errs else 'timeout'))
    w, h = size
    a = out['accum'].reshape(h, w, 4); x = out['aux'].reshape(h, w, 2, 4)
    return a[..., :3] / a[..., 3:], x[:, :, 0], x[:, :, 1]

