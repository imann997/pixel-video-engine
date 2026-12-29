"""Mesh toolkit: collects triangles with normals, uv, material and a seed, and packs them for the renderer."""
import numpy as np

STD, SKIN, WINDOW, GLASS, WATER, SIGN, WALL, NOZZLE, EMIT, PAVE = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9


def nrm(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Mats:
    def __init__(self): self.names, self.rows = {}, []
    def add(self, name, base=(.5, .5, .5), kind=STD, rough=.5, metal=0., coat=0., crough=.05, emit=(0, 0, 0), light=0, ext=(0, 0, 0, 0)):
        self.names[name] = len(self.rows); self.rows.append([*base, kind, rough, metal, coat, crough, *emit, light, *ext]); return self.names[name]
    def __getitem__(self, k): return self.names[k]


class Mesh:
    def __init__(self): self.p, self.n, self.t, self.m, self.s = [], [], [], [], []

    def tris(self, p, n=None, uv=None, mat=0, seed=0):
        p = np.asarray(p, float).reshape(-1, 3, 3)
        if not len(p): return
        if n is None: n = np.repeat(nrm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))[:, None], 3, 1)
        uv = np.zeros((len(p), 3, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 3, 2)
        self.p.append(p.astype(np.float32)); self.n.append(np.asarray(n, float).reshape(-1, 3, 3).astype(np.float32)); self.t.append(uv.astype(np.float32))
        self.m.append(np.broadcast_to(np.asarray(mat, np.uint32), len(p)).copy()); self.s.append(np.broadcast_to(np.asarray(seed, np.uint32), len(p)).copy())

    def quads(self, q, mat=0, seed=0, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """q: (n,4,3) corners in order (0,0)(1,0)(1,1)(0,1)."""
        q = np.asarray(q, float).reshape(-1, 4, 3); uv = np.broadcast_to(np.asarray(uv, float), (len(q), 4, 2))
        i = [0, 1, 2, 0, 2, 3]
        self.tris(q[:, i].reshape(-1, 3, 3), None, uv[:, i].reshape(-1, 3, 2), np.repeat(np.broadcast_to(mat, len(q)), 2), np.repeat(np.broadcast_to(seed, len(q)), 2))

    def boxes(self, lo, hi, mat=0, seed=0):
        lo, hi = np.atleast_2d(np.asarray(lo, float)), np.atleast_2d(np.asarray(hi, float)); lo, hi = np.broadcast_arrays(lo, hi); n = len(lo)
        c = lambda a, b, d: np.stack([np.where(a, hi[:, 0], lo[:, 0]), np.where(b, hi[:, 1], lo[:, 1]), np.where(d, hi[:, 2], lo[:, 2])], -1)
        f = [((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),
             ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0))]
        q = np.concatenate([np.stack([c(*k) for k in g], 1) for g in f])
        self.quads(q, np.tile(np.broadcast_to(mat, n), 6), np.tile(np.broadcast_to(seed, n), 6))

    def grid(self, P, mat=0, N=None, flip=False, seed=0, wrap=False):
        """Smooth surface from a (a,b,3) grid of points."""
        P = np.asarray(P, float)
        if N is None:
            if wrap:
                Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1); dv = (Q[:, 2:] - Q[:, :-2])
            else: dv = np.gradient(P, axis=1)
            N = nrm(np.cross(np.gradient(P, axis=0), dv)); bad = np.linalg.norm(N, axis=-1) < .5
            if bad.any(): N[bad] = (0, 1, 0)
        if flip: N = -N
        ix = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, 3)
        q, n = ix(P), ix(N); i = [0, 3, 2, 0, 2, 1] if flip else [0, 1, 2, 0, 2, 3]
        p, n = q[:, i].reshape(-1, 3, 3), n[:, i].reshape(-1, 3, 3)
        ok = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-10
        self.tris(p[ok], n[ok], None, mat, seed)

    def lathe(self, prof, centre, mat=0, n=64, flip=False, axis='z'):
        a = np.linspace(0, 2 * np.pi, n + 1); prof = np.asarray(prof, float)
        P = np.stack([prof[:, None, 1] * np.cos(a), prof[:, None, 1] * np.sin(a), np.repeat(prof[:, None, 0], n + 1, 1)], -1)
        if axis == 'y': P = P[..., [0, 2, 1]]; flip = not flip
        self.grid(P + np.asarray(centre), mat, flip=flip, wrap=True)

    def sphere(self, c, r, mat=0, n=20, sq=(1, 1, 1)):
        a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n), indexing='ij')
        N = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1); sq = np.asarray(sq, float)
        self.grid(N * r * sq + np.asarray(c, float), mat, nrm(N / sq), flip=False)

    def tube(self, pts, r, mat=0, n=8):
        pts = np.asarray(pts, float); T = nrm(np.gradient(pts, axis=0)); up = np.where(np.abs(T[:, 1:2]) > .9, [[1., 0, 0]], [[0, 1., 0]])
        A = nrm(np.cross(T, up)); B = np.cross(A, T); a = np.linspace(0, 2 * np.pi, n + 1); r = np.broadcast_to(np.asarray(r, float), len(pts))[:, None, None]
        N = A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]
        self.grid(pts[:, None] + N * r, mat, N)

    def add(self, o, M=None, mirror=False):
        for p, n, t, m, s in zip(o.p, o.n, o.t, o.m, o.s):
            if mirror: p, n, t = (p * [-1, 1, 1])[:, ::-1], (n * [-1, 1, 1])[:, ::-1], t[:, ::-1]
            if M is not None: p, n = p @ M[:3, :3].T + M[:3, 3], n @ M[:3, :3].T
            self.p.append(np.asarray(p, np.float32)); self.n.append(np.asarray(n, np.float32)); self.t.append(t); self.m.append(m); self.s.append(s)

    def count(self): return sum(len(p) for p in self.p)


def octa(n):
    n = n / np.maximum(np.abs(n).sum(-1, keepdims=True), 1e-9); xy = n[..., :2].copy(); neg = n[..., 2] < 0
    f = (1 - np.abs(xy[..., ::-1])) * np.where(xy >= 0, 1, -1); xy[neg] = f[neg]
    q = np.round(np.clip(xy, -1, 1) * 32767).astype(np.int16).astype(np.uint16).astype(np.uint32)
    return q[..., 0] | (q[..., 1] << 16)


class Lights:
    def __init__(self): self.r = []
    def quad(self, c, e1, e2, col, two=False): self.r.append((*c, 2 if two else 0, *e1, 0, *e2, 0, *col, 0))
    def point(self, c, col, r=.3): self.r.append((*c, 1, r, 0, 0, 0, 0, 0, 0, 0, *col, 0))
    def pack(self, focus=(0, 0, 0), near=30):
        if not self.r: return np.zeros((1, 16), np.float32)
        a = np.array(self.r, float); L = a[:, 12:15] @ [.2126, .7152, .0722]
        ar = np.where(a[:, 3] == 1, 4., 4 * np.linalg.norm(np.cross(a[:, 4:7], a[:, 8:11]), axis=1))
        d2 = ((a[:, :3] - focus) ** 2).sum(1); w = L * ar / (d2 + near ** 2); p = w / w.sum() * .9 + .1 / len(w)
        n = len(p); q = p * n; al = np.arange(n); pr = np.ones(n); small = [i for i in range(n) if q[i] < 1]; big = [i for i in range(n) if q[i] >= 1]
        while small and big:
            s, b = small.pop(), big.pop(); pr[s] = q[s]; al[s] = b; q[b] -= 1 - q[s]; (small if q[b] < 1 else big).append(b)
        a[:, 7], a[:, 11], a[:, 15] = pr, al, p
        return a.astype(np.float32)


def pack(mesh, mats, lights, atlas, skin, jet2world, focus=(0, 0, 0)):
    p, n, t = np.concatenate(mesh.p), np.concatenate(mesh.n), np.concatenate(mesh.t); m, s = np.concatenate(mesh.m), np.concatenate(mesh.s)
    a = np.zeros((len(p), 10), np.uint32); o = octa(n.astype(float))
    for k in range(3): a[:, k * 3] = o[:, k]; a[:, k * 3 + 1:k * 3 + 3] = np.ascontiguousarray(t[:, k], np.float32).view(np.uint32)
    a[:, 9] = s
    return dict(pos=p.astype(np.float32), attr=a, mat=m, mats=np.array(mats.rows, np.float32), lights=lights.pack(focus), atlas=atlas, skin=skin, jet2world=np.asarray(jet2world, float))


def spline(xs, ys, lo=None, hi=None, n=6000):
    """Natural cubic spline as a fast lookup."""
    x, y = np.asarray(xs, float), np.asarray(ys, float); k = len(x); h = np.diff(x); A = np.eye(k); r = np.zeros(k)
    for i in range(1, k - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, r); X = np.linspace(x[0], x[-1], n); i = np.clip(np.searchsorted(x, X) - 1, 0, k - 2); a, b = x[i + 1] - X, X - x[i]; H = h[i]
    Y = M[i] * a ** 3 / (6 * H) + M[i + 1] * b ** 3 / (6 * H) + (y[i] / H - M[i] * H / 6) * a + (y[i + 1] / H - M[i + 1] * H / 6) * b
    return lambda q: np.interp(q, X, Y)


def surface_nets(f, lo, hi, h, half=True):
    """Polygonise f<0 on a grid; vertices are pulled onto the true surface. half: keep x>=0 with a clean seam at x=0."""
    nx, ny, nz = [int(np.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi)]; x0 = -h / 2 if half else lo[0]
    X, Y, Z = x0 + np.arange(nx) * h, lo[1] + np.arange(ny) * h, lo[2] + np.arange(nz) * h
    V = np.empty((nx, ny, nz), np.float32)
    for k in range(0, nz, 48):
        g = np.meshgrid(X, Y, Z[k:k + 48], indexing='ij'); V[:, :, k:k + 48] = f(*g)
    S = V < 0; quads = []
    for ax in range(3):
        a = np.moveaxis(S, ax, 0); e = np.argwhere(a[:-1] != a[1:]); e = e[(e[:, 1] > 0) & (e[:, 2] > 0)]
        e = e[(e[:, 1] < a.shape[1] - 1) & (e[:, 2] < a.shape[2] - 1)]; ins = a[e[:, 0], e[:, 1], e[:, 2]]
        c = np.stack([e + d for d in ([0, -1, -1], [0, 0, -1], [0, 0, 0], [0, -1, 0])], 1)
        c = np.stack([c[..., [0, 1, 2].index(j)] for j in np.argsort([ax] + [q for q in range(3) if q != ax])], -1)
        fl = ins ^ (ax == 1); c = np.where(fl[:, None, None], c, c[:, ::-1]); quads.append(c)
    q = np.concatenate(quads); key = q[..., 0] * ny * nz + q[..., 1] * nz + q[..., 2]; uq, inv = np.unique(key, return_inverse=True); inv = inv.reshape(key.shape)
    c = np.stack([uq // (ny * nz), uq // nz % ny, uq % nz], -1); P = np.stack([X[c[:, 0]], Y[c[:, 1]], Z[c[:, 2]]], -1) + h / 2; C = P.copy()
    G = lambda P, e: np.stack([f(*(P + d).T) - f(*(P - d).T) for d in np.eye(3) * e], -1) / (2 * e)
    for _ in range(6):
        g = G(P, h * .25); v = f(*P.T); P -= (v / np.maximum((g ** 2).sum(-1), 1e-3))[:, None] * g * .9; P = np.clip(P, C - h * .7, C + h * .7)
        if half: P[c[:, 0] == 0, 0] = 0
    N = nrm(G(P, h * .35))
    if half: N[c[:, 0] == 0, 0] = 0; N = nrm(N)
    i = [0, 1, 2, 0, 2, 3]; T = P[inv][:, i].reshape(-1, 3, 3); TN = N[inv][:, i].reshape(-1, 3, 3)
    g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ok = np.linalg.norm(g, axis=1) > 1e-12; T, TN, g = T[ok], TN[ok], g[ok]
    bad = (g * TN.sum(1)).sum(1) < 0; T[bad] = T[bad][:, ::-1]; TN[bad] = TN[bad][:, ::-1]
    return T, TN
