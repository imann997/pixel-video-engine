"""Real hands: a jointed anatomical mesh (WebXR Input Profiles 'generic-hand', MIT licence), posed joint by joint and drawn in the pixel palette.
Whatever is held is in the same depth buffer, so fingers go round it. x right, y down, z towards the viewer; units = art pixels."""
import math, os
from functools import lru_cache
import numpy as np
import px
from outside import SKIN
with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hand_model.npz')) as z_:
    D_ = {k: z_[k] for k in z_.files}                                         # all of it now: several processes must not share the open file
FING = ('index', 'middle', 'ring', 'pinky')
unit = lambda v: v / np.linalg.norm(v)


def rot(axis, a):
    x, y, z = unit(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


@lru_cache(None)
def model(side):
    v, f, j, w, p, n = (D_[f'{side}_{k}'] for k in 'vfjwpn')
    at = {str(k): p[i].astype(float) for i, k in enumerate(n)}
    F = unit(at['middle-finger-phalanx-proximal'] - at['wrist'])
    S = at['pinky-finger-phalanx-proximal'] - at['index-finger-phalanx-proximal']
    S = unit(S - F * (S @ F))
    N = np.cross(S, F) if side == 'right' else np.cross(F, S)                 # out of the back of the hand
    return v.astype(float), f, j, w, at, [str(k) for k in n], F, S, N


def posed(side, curl, thumb, spread=(0, 0, 0, 0)):
    """curl = 4 x (knuckle, middle, last) in degrees, index first. thumb = (across the palm, away from it, bend, bend, roll)"""
    v, f, J, W, at, names, F, S, N = model(side)
    M = {}

    def turn(parent, joint, R):
        A = np.eye(4)
        A[:3, :3], A[:3, 3] = R, at[joint] - R @ at[joint]
        return parent @ A
    I = np.eye(4)
    M['wrist'] = I
    for i, g in enumerate(FING):
        a, b, c = (math.radians(q) for q in curl[i])
        d = unit(at[f'{g}-finger-phalanx-intermediate'] - at[f'{g}-finger-phalanx-proximal'])
        ax = unit(np.cross(d, -N))
        M[f'{g}-finger-metacarpal'] = I
        k = turn(I, f'{g}-finger-phalanx-proximal', rot(N, math.radians(spread[i])) @ rot(ax, a))
        M[f'{g}-finger-phalanx-proximal'] = k
        k = turn(k, f'{g}-finger-phalanx-intermediate', rot(ax, b))
        M[f'{g}-finger-phalanx-intermediate'] = k
        k = turn(k, f'{g}-finger-phalanx-distal', rot(ax, c))
        M[f'{g}-finger-phalanx-distal'] = M[f'{g}-finger-tip'] = k
    ac, aw, b1, b2, ro = (math.radians(q) for q in thumb)
    d = unit(at['thumb-phalanx-distal'] - at['thumb-metacarpal'])
    toS = unit(S - d * (S @ d))
    k = turn(I, 'thumb-metacarpal', rot(np.cross(d, toS), ac) @ rot(unit(np.cross(d, -N)), aw) @ rot(d, ro))
    M['thumb-metacarpal'] = k
    bend = unit(np.cross(d, toS))
    k = turn(k, 'thumb-phalanx-proximal', rot(bend, b1))
    M['thumb-phalanx-proximal'] = k
    k = turn(k, 'thumb-phalanx-distal', rot(bend, b2))
    M['thumb-phalanx-distal'] = M['thumb-tip'] = k
    T = np.stack([M[q] for q in names])
    h = np.c_[v, np.ones(len(v))]
    out = np.einsum('nk,nkij,nj->ni', W, T[J], h)[:, :3]
    pts = {q: (M[q] @ np.r_[at[q], 1])[:3] for q in names}
    # nails: skin on the back of the last bone, near the tip
    nail = np.zeros(len(v))
    for g in FING + ('thumb',):
        a = at[f'{g}-finger-phalanx-distal' if g != 'thumb' else 'thumb-phalanx-distal']
        b = at[f'{g}-finger-tip' if g != 'thumb' else 'thumb-tip']
        d = unit(b - a)
        up = N if g != 'thumb' else unit(np.cross(d, S)) * (1 if np.cross(d, S) @ N > 0 else -1)
        up = unit(up - d * (up @ d))
        s = (v - a) @ d / np.linalg.norm(b - a)
        r = v - a - ((v - a) @ d)[:, None] * d
        near = np.linalg.norm(r, axis=1) < 0.013
        nail = np.where(near & (s > 0.50) & (s < 1.02) & ((r @ up) > 0.74 * np.linalg.norm(r, axis=1)), 1, nail)
    return out, f, pts, nail


def draw(side, curl, thumb, fdir, back, scale, at_, box, spread=(0, 0, 0, 0), solids=(), sleeve=None, ss=4, trim=0.004, fat=0.0, pivot='middle-finger-phalanx-proximal', pal=SKIN):
    """fdir = where the fingers would point if they were straight, back = where the back of the hand looks. at_ = place of the pivot joint.
    solids = [(function(X, Y) -> z or -999, palette or None)]: what is held; None hides without being drawn"""
    v, f, pts, nail = posed(side, curl, thumb, spread)
    _, _, _, _, _, _, F, S, N = model(side)
    Fv = unit(np.array(fdir, float))
    Nv = np.array(back, float)
    Nv = unit(Nv - Fv * (Nv @ Fv))
    Sv = np.cross(Nv, Fv) if side == 'right' else np.cross(Fv, Nv)             # y points down, so handedness is mirrored once
    B, C = np.stack([F, S, N]), np.stack([Fv, Sv, Nv])
    R = C.T @ B
    put = lambda q: (q - pts[pivot]) @ R.T * scale + np.array(at_, float)
    P = put(v)
    nrm = np.zeros_like(P)
    tri = P[f]
    c = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(nrm, f[:, k], c)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
    mid = P.mean(0)
    if ((P - mid) * nrm).sum() < 0:
        nrm = -nrm
    P = P + nrm * fat                                                          # rounder, younger fingers
    A = px.Art(*box)
    H_, W_ = A.h * ss, A.w * ss
    Z = np.full((H_, W_), -1e9)
    Nn = np.zeros((H_, W_, 3))
    mat = np.full((H_, W_), -1)
    Q = (P[:, :2] - (A.x0, A.y0)) * ss
    away = (model(side)[0] - model(side)[4]['wrist']) @ F                    # the mesh has a piece of forearm: the sleeve takes over there
    for t in f:
        if away[t].max() < trim or nrm[t, 2].max() < -0.05:                    # cut off, or looking away from us
            continue
        a, b, d = Q[t]
        x0, x1 = max(0, int(min(a[0], b[0], d[0]))), min(W_ - 1, int(max(a[0], b[0], d[0])) + 1)
        y0, y1 = max(0, int(min(a[1], b[1], d[1]))), min(H_ - 1, int(max(a[1], b[1], d[1])) + 1)
        if x0 > x1 or y0 > y1:
            continue
        den = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
        if abs(den) < 1e-9:
            continue
        Y, X = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
        l0 = ((b[1] - d[1]) * (X - d[0]) + (d[0] - b[0]) * (Y - d[1])) / den
        l1 = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / den
        l2 = 1 - l0 - l1
        z = l0 * P[t[0], 2] + l1 * P[t[1], 2] + l2 * P[t[2], 2]
        w = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (z > Z[w])
        Z[w] = np.where(m, z, Z[w])
        Nn[w] = np.where(m[..., None], l0[..., None] * nrm[t[0]] + l1[..., None] * nrm[t[1]] + l2[..., None] * nrm[t[2]], Nn[w])
        mat[w] = np.where(m, np.where(l0 * nail[t[0]] + l1 * nail[t[1]] + l2 * nail[t[2]] > 0.62, 1, 0), mat[w])
    Y, X = np.mgrid[0:H_, 0:W_] / ss
    X, Y = X + A.x0 + 0.5 / ss, Y + A.y0 + 0.5 / ss
    for i, (fn, pl) in enumerate(solids):
        z = fn(X, Y)
        m = (z > Z) & (z > -900)
        gy, gx = np.gradient(z, 1 / ss)
        g = np.stack([-gx, -gy, np.ones_like(z)], -1)
        Nn = np.where(m[..., None], g / np.linalg.norm(g, axis=-1)[..., None], Nn)
        Z, mat = np.where(m, z, Z), np.where(m, 10 + i, mat)
    # to art pixels: the material of the majority, the mean direction, the nearest depth
    blk = lambda q: q.reshape(A.h, ss, A.w, ss, *q.shape[2:]).swapaxes(1, 2).reshape(A.h, A.w, ss * ss, *q.shape[2:])
    mb, nb, zb = blk(mat), blk(Nn), blk(Z)
    ids = [q for q in np.unique(mat) if q >= 0]
    cnt = np.stack([(mb == q).sum(-1) for q in ids], -1)
    best = np.array(ids)[cnt.argmax(-1)]
    ok = cnt.sum(-1) > ss * ss * 0.5
    same = mb == best[..., None]
    n = (nb * same[..., None]).sum(2)
    n /= np.linalg.norm(n, axis=-1)[..., None] + 1e-9
    z = np.where(ok, (np.where(same, zb, 0)).sum(-1) / np.maximum(same.sum(-1), 1), -999.0)
    L = np.array([-0.42, -0.70, 0.58])
    L = L / np.linalg.norm(L)
    lam = np.clip(n @ L, 0, 1)
    zz = np.where(z < -900, z[z > -900].min() if (z > -900).any() else 0, z)
    ao = np.zeros_like(z)
    for r in (2, 5):                                                         # what lies lower than its surroundings is darker
        ao += np.clip((px.soften(zz, r) - zz) / (r * 1.6), 0, 1) * 0.5
    val = 0.33 + 0.60 * lam - 0.24 * ao + 0.05 * n[..., 2]
    rgb = np.zeros((A.h, A.w, 3), np.uint8)
    for q in ids:
        pl = pal if q == 0 else NAIL_ if q == 1 else solids[q - 10][1]
        if pl is not None:
            rgb = np.where((best == q)[..., None], px.tone(np.clip(val, 0, 0.999), pl), rgb)
    vis = ok & np.array([q < 10 or solids[q - 10][1] is not None for q in best.ravel()]).reshape(best.shape)
    e = np.zeros(vis.shape, bool)                                             # a line where one finger passes in front of another
    for ax in (0, 1):
        df = np.diff(z, axis=ax)
        s0, s1 = [slice(None)] * 2, [slice(None)] * 2
        s0[ax], s1[ax] = slice(0, -1), slice(1, None)
        both = vis[tuple(s0)] & vis[tuple(s1)]
        e[tuple(s0)] |= both & (df > 2.6)
        e[tuple(s1)] |= both & (df < -2.6)
    rgb[e] = (rgb[e] * 0.42 + np.array([88, 30, 52]) * 0.58).astype(np.uint8)
    A.rgb[:], A.a[:] = rgb, np.where(vis, 255, 0)
    A.outline((58, 20, 44))
    return A, {q: put(pts[q][None])[0] for q in pts}


NAIL_ = px.ramp((240, 172, 150), 9, sh=(150, 74, 88), hi=(255, 238, 222))
WOODY = px.ramp((112, 60, 58), 9, sh=(34, 12, 40), hi=(236, 176, 140))


def rod(x0, x1, y0, z0, r, slope=0.0):
    """a handle lying across the picture"""
    def fn(X, Y):
        d = (Y - y0 - slope * (X - x0)) / r
        q = 1 - d * d
        return np.where((q > 0) & (X > x0) & (X < x1), z0 + r * np.sqrt(np.clip(q, 0, 1)), -999.0)
    return fn


def egg(cx, cy, cz, rx, ry, rz):
    def fn(X, Y):
        q = 1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2
        return np.where(q > 0, cz + rz * np.sqrt(np.clip(q, 0, 1)), -999.0)
    return fn
