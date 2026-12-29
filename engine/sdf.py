"""Small toolbox for round 3D characters: distances to ellipsoids, soft unions, rotations, and render(), which marches the shape and draws it in the pixel palettes."""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import px
from hand import march, bone, smin, V, unit
INK = (30, 14, 46)
flat = lambda c: np.array([c] * 2, np.uint8)


def rx(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.stack([p[:, 0], p[:, 1] * c - p[:, 2] * s, p[:, 1] * s + p[:, 2] * c], 1)


def ry(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.stack([p[:, 0] * c + p[:, 2] * s, p[:, 1], -p[:, 0] * s + p[:, 2] * c], 1)


def rz(p, a):
    c, s = math.cos(a), math.sin(a)
    return np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)


def ell(p, c, r):
    """distance to an ellipsoid (good enough near it), and the normalised radius"""
    q = (p - c) / r
    k = np.sqrt((q * q).sum(1))
    g = np.sqrt(((q / r) ** 2).sum(1)) + 1e-9
    return k * (k - 1) / g, k


def smax(a, b, k):
    return -smin(-a, -b, k)


def render(sdf, pals, box=(-92, -118, 92, 96), z0=110, extra=None, cam=lambda p: p, scale=1.0, roll=0.0):
    if scale != 1.0 or roll:
        w = int(math.ceil(122 * scale))
        box, z0 = (-w, -w, w, w), z0 * scale
    view = lambda p: cam(rz(p / scale, roll))

    def s(p):
        d, m, u = sdf(view(p))
        return d * scale, m, u
    A, i, p, n, v, mat, u = march(s, *box, z0, 90)
    q = view(p)
    if extra is not None:
        v = extra(q, v, mat, u)
    col = np.zeros((len(i), 3), np.uint8)
    for k, pal in enumerate(pals):
        col = np.where((mat == k)[:, None], px.tone(v, pal), col)
    A.rgb.reshape(-1, 3)[i] = col
    A.a.reshape(-1)[i] = 255
    # thin inner lines where one material meets another
    M = np.full(A.a.shape, -1)
    M.reshape(-1)[i] = mat
    Z = np.full(A.a.shape, -999.0)
    Z.reshape(-1)[i] = p[:, 2]
    e = np.zeros(M.shape, bool)
    for ax in (0, 1):
        d = np.abs(np.diff(Z, axis=ax)) > 9 * scale + 1
        sl = [slice(None)] * 2
        near = np.diff(Z, axis=ax) > 0
        a_, b_ = [slice(None)] * 2, [slice(None)] * 2
        a_[ax], b_[ax] = slice(0, -1), slice(1, None)
        e[tuple(a_)] |= d & near                                              # the line falls on the part further back
        e[tuple(b_)] |= d & ~near
    e &= M >= 0
    A.rgb[e] = (A.rgb[e] * 0.34 + np.array(INK) * 0.66).astype(np.uint8)
    A.outline(INK)
    return A


