"""Pixel-art renderer for "How does a key open a lock?".
Canvas 360x640, upscaled x3 (nearest) to 1080x1920.

  python render.py --sheet 0,3,7.5,13      -> sheet.png (frames at those beats)
  python render.py --video out.mp4 --audio audio.wav
"""
import sys, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # studio/
from timeline import *
import pixfont
from portable import load_font, ffmpeg

W, H, SCALE = 360, 640, 3
SCX, SCY = 180, 320
_fonts = {}


def font(sz):
    if sz not in _fonts:
        _fonts[sz] = load_font('serif_bold', sz)
    return _fonts[sz]


# ---------------- palette ----------------
NAVY0 = (11, 14, 32)
NAVY1 = (17, 22, 48)
NAVY2 = (24, 31, 64)
OUT = (22, 14, 20)           # outline
CREAM = (250, 238, 212)
CREAM_D = (222, 200, 160)
INK = (30, 26, 52)
RED = (214, 56, 42)
RED_D = (150, 32, 30)
GOLD = [(96, 58, 18), (156, 100, 28), (214, 150, 40), (248, 196, 64), (255, 230, 140)]
BRASS = [(70, 44, 20), (122, 80, 32), (176, 122, 48), (218, 164, 72), (246, 206, 120)]
PLUGC = [(96, 64, 26), (158, 112, 46), (206, 156, 72), (238, 196, 106), (255, 232, 168)]
STEEL = [(52, 60, 86), (96, 108, 140), (150, 164, 192), (204, 214, 232), (246, 250, 255)]
KEYPIN = [(96, 22, 30), (158, 40, 40), (212, 72, 56), (244, 124, 92), (255, 190, 160)]
BADKEY = [(30, 34, 56), (52, 60, 98), (78, 92, 142), (112, 130, 186), (170, 186, 230)]
CHAMBER = (30, 18, 18)
TEAL = (108, 236, 206)
TEAL_BG = (16, 52, 56)
GREEN = (120, 236, 120)
YEL = (255, 214, 64)


# ---------------- camera ----------------
def _track(b):
    kind, tip = key_state(b)
    return (max(-60, min(70, tip - 10)), 6, 1.8)


CAMK = [
    (0.0, (0, -30, 1.2)), (2.6, (0, -30, 1.2)),
    (4.3, (0, -22, 1.3)), (9.25, (0, -22, 1.3)),
    (9.75, (0, -42, 2.4)), (12.0, (0, -42, 2.4)),
    (12.4, (0, -22, 1.3)), (14.6, (0, -22, 1.3)),
    (15.4, _track), (20.2, _track),
    (21.0, (0, -12, 1.3)), (22.6, (0, -12, 1.3)),
    (23.0, (0, -2, 1.55)), (30.0, (0, -2, 1.55)),
    (30.6, (0, -16, 1.3)), (33.35, (0, -16, 1.3)),
    (33.75, (44, -14, 2.4)), (35.1, (44, -14, 2.4)),
    (35.5, (0, -16, 1.3)), (39.75, (0, -16, 1.3)),
    (40.1, (0, 8, 2.1)), (42.35, (0, 8, 2.1)),
    (42.75, (0, -22, 1.2)), (48.6, (0, -22, 1.2)),
    (49.0, (0, -34, 1.12)), (52.0, (0, -34, 1.12)),
    (52.3, (0, -30, 1.2)), (60.1, (0, -30, 1.2)),
]


def _resolve(t, b):
    return t(b) if callable(t) else t


def camera(b):
    for i in range(len(CAMK) - 1):
        b0, t0 = CAMK[i]
        b1, t1 = CAMK[i + 1]
        if b0 <= b < b1:
            a = _resolve(t0, b)
            c = _resolve(t1, b)
            k = ease(seg(b, b0, b1))
            cx, cy, z = (lerp(a[j], c[j], k) for j in range(3))
            break
    else:
        cx, cy, z = _resolve(CAMK[-1][1], b)
    # gentle hand-held drift so the frame is never frozen
    cx += 1.2 * math.sin(b * 0.9)
    cy += 0.9 * math.sin(b * 1.3 + 1)
    # shake
    sx = sy = 0.0
    for (eb, n, k) in EVENTS:
        amp = {'blocked': 3.0, 'bolt_clunk': 2.0, 'x_stamp': 3.0, 'turn_clack': 2.0, 'assemble_clunk': 3.0,
               'count_done': 2.0, 'key_seat': 1.5, 'speedup': 1.5, 'finale': 3.0}.get(n)
        if amp and eb <= b < eb + 0.75:
            dec = math.exp(-6 * (b - eb))
            sx += amp * dec * math.sin((b - eb) * 70)
            sy += amp * dec * math.cos((b - eb) * 55)
    return cx, cy, z, sx, sy


class View:
    def __init__(self, b):
        self.cx, self.cy, self.z, self.sx, self.sy = camera(b)

    def p(self, x, y):
        return (SCX + (x - self.cx) * self.z + self.sx, SCY + (y - self.cy) * self.z + self.sy)

    def shifted(self, dy):
        """same camera, but the part is moved dy world units (exploded view)."""
        o = View.__new__(View)
        o.cx, o.cy, o.z, o.sx = self.cx, self.cy, self.z, self.sx
        o.sy = self.sy + dy * self.z
        return o


# ---------------- pixel helpers ----------------
def R(v):
    return int(round(v))


def rect(d, x0, y0, x1, y1, fill=None, outline=None):
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    if x1 < x0 or y1 < y0:
        return
    d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline)


def shade_idx(t, light=0.32):
    """cylinder shading: t in [0,1] across the cylinder -> ramp index 0..4"""
    a = (t - 0.5) * math.pi
    n = math.cos(a) * 0.75 + 0.25 * (1 - abs(t - light) * 2.2)
    if t < 0.07 or t > 0.93:
        return 0
    if n > 0.86:
        return 4
    if n > 0.62:
        return 3
    if n > 0.35:
        return 2
    return 1


def vcyl(d, x0, y0, x1, y1, ramp, outline=OUT):
    """vertical cylinder (shading varies along x)."""
    x0, y0, x1, y1 = R(x0), R(y0), R(x1), R(y1)
    w = x1 - x0 + 1
    if w <= 0 or y1 < y0:
        return
    for c in range(w):
        col = ramp[shade_idx((c + 0.5) / w)]
        d.line([(x0 + c, y0), (x0 + c, y1)], fill=col)
    if outline:
        d.rectangle([x0, y0, x1, y1], outline=outline)


def outlined_text(d, xy, s, f, fill, outline=OUT, thick=1):
    x, y = xy
    for dx in range(-thick, thick + 1):
        for dy in range(-thick, thick + 1):
            if dx or dy:
                d.text((x + dx, y + dy), s, font=f, fill=outline)
    d.text((x, y), s, font=f, fill=fill)


# ---------------- background ----------------
_yy, _xx = np.mgrid[0:H, 0:W]
_dist = np.sqrt((_xx - SCX) ** 2 + ((_yy - 330) * 0.9) ** 2)
_bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
_bay = np.tile(_bayer, (H // 4, W // 4))
random.seed(7)
DUST = [(random.uniform(0, W), random.uniform(0, H), random.uniform(0.3, 1.0)) for _ in range(46)]


def background(b, pulse):
    ring = ((_dist - b * 6.0) // 22).astype(int) % 2
    v = np.clip(1.0 - _dist / 430.0, 0, 1)          # vignette (bright centre)
    lvl = v * 2.2 + ring * 0.55 + pulse * 0.6 * v
    q = np.floor(lvl + _bay).clip(0, 3).astype(int)
    pal = np.array([NAVY0, NAVY1, NAVY2, (32, 40, 80)], dtype=np.uint8)
    # warm glow rings behind the object (like the reference's lit backdrop)
    warm = np.clip(1.0 - _dist / (265 + 30 * pulse), 0, 1)
    wq = np.floor(warm * 2.6 + ring * 0.6 + _bay * 0.9).clip(0, 3).astype(int)
    wpal = np.array([NAVY1, (44, 30, 56), (70, 40, 58), (98, 54, 58)], dtype=np.uint8)
    use_w = (warm + _bay * 0.35) > 0.42
    rgb = np.where(use_w[..., None], wpal[wq], pal[q])
    img = Image.fromarray(rgb.astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)
    for (x, y, s) in DUST:
        yy = (y - b * 9 * s) % H
        xx = (x + math.sin(b * 0.7 + y) * 6 * s) % W
        c = (60, 70, 120) if s < 0.7 else (110, 120, 170)
        d.point((R(xx), R(yy)), fill=c)
        if s > 0.85:
            d.point((R(xx) + 1, R(yy)), fill=c)
    return img


# ---------------- lock drawing ----------------
def squash(y, th):
    """plug contents rotate about the plug axis (side view -> y scales by cos)."""
    return PLUG_AXIS_Y + (y - PLUG_AXIS_Y) * math.cos(th)


random.seed(11)
TEX = [(random.uniform(-112, 112), random.uniform(-128, -2), random.random() < 0.5) for _ in range(220)]
TEX = [t for t in TEX if all(abs(t[0] - px) > 9 for px in PX)]


def draw_lock(img, d, v0, b):
    th = plug_turn(b)
    kind, tip = key_state(b)
    depths = cut_depths(kind, b)
    yb = pin_bottoms(b)
    z = v0.z
    tdy, pdy, pins_dy = explode_offsets(b)
    vt = v0.shifted(tdy)      # pin tower
    v = v0.shifted(pdy)       # shell, plug, key

    # --- shell around the plug
    x0, y0 = v.p(-146, -8)
    x1, y1 = v.p(140, 64)
    rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
    for yy in range(R(y0), R(y1) + 1):
        t = (yy - y0) / max(1, (y1 - y0))
        idx = 3 if t < 0.08 else (1 if t > 0.9 else 2)
        d.line([(R(x0), yy), (R(x1), yy)], fill=BRASS[idx])
    # --- pin tower ("bible") with rounded top
    tx0, ty0 = vt.p(-114, -130)
    tx1, ty1 = vt.p(114, 0)
    rr = 10 * z
    d.rounded_rectangle([R(tx0) - 1, R(ty0) - 1, R(tx1) + 1, R(ty1)], radius=R(rr), fill=OUT)
    d.rounded_rectangle([R(tx0), R(ty0), R(tx1), R(ty1)], radius=R(rr), fill=BRASS[2])
    # vertical light falloff with a dithered band
    hgt = ty1 - ty0
    for yy in range(R(ty0 + rr), R(ty1)):
        t = (yy - ty0) / hgt
        if t < 0.22:
            col = BRASS[3]
            d.line([(R(tx0) + 1, yy), (R(tx1) - 1, yy)], fill=col)
        elif t < 0.3:
            for xx in range(R(tx0) + 1 + (yy % 2), R(tx1), 2):
                d.point((xx, yy), fill=BRASS[3])
        elif t > 0.86:
            for xx in range(R(tx0) + 1 + (yy % 2), R(tx1), 2):
                d.point((xx, yy), fill=BRASS[1])
    for yy in range(R(ty0) + 1, R(ty0 + rr)):
        d.line([(R(tx0 + rr), yy), (R(tx1 - rr), yy)], fill=BRASS[3])
    d.line([(R(tx0) + R(rr), R(ty0) + 1), (R(tx1) - R(rr), R(ty0) + 1)], fill=BRASS[4])
    d.line([(R(tx0) + 1, R(ty0) + R(rr)), (R(tx0) + 1, R(ty1) - 2)], fill=BRASS[3])
    d.line([(R(tx1) - 1, R(ty0) + R(rr)), (R(tx1) - 1, R(ty1) - 2)], fill=BRASS[1])
    # cast-metal speckle texture (stuck to the part, so it moves with it)
    for (tx, ty, light) in TEX:
        p = vt.p(tx, ty)
        d.point((R(p[0]), R(p[1])), fill=BRASS[3] if light else BRASS[1])
        if z > 1.8:
            d.point((R(p[0]) + 1, R(p[1])), fill=BRASS[3] if light else BRASS[1])
    # screws on the tower face
    for sxw in (-102, 102):
        sx, sy = vt.p(sxw, -112)
        rs = max(1.5, 3 * z)
        d.ellipse([R(sx - rs), R(sy - rs), R(sx + rs), R(sy + rs)], fill=BRASS[1], outline=OUT)
        d.point((R(sx - rs / 2), R(sy - rs / 2)), fill=BRASS[4])
        d.line([(R(sx - rs + 1), R(sy)), (R(sx + rs - 1), R(sy))], fill=OUT)

    # --- pin chambers (bored holes: dark, lit inner right wall, shadowed rim)
    for i, x in enumerate(PX):
        a = vt.p(x - 7, CHAMBER_TOP - 2)
        c = vt.p(x + 7, 0)
        rect(d, a[0] - 1, a[1] - 1, c[0] + 1, c[1], fill=BRASS[1])
        rect(d, a[0], a[1], c[0], c[1], fill=CHAMBER)
        wcol = max(1, R(z))
        rect(d, c[0] - wcol - 1, a[1] + 1, c[0] - 1, c[1], fill=(70, 40, 30))
        rect(d, a[0] + 1, a[1] + 1, a[0] + wcol, c[1], fill=(18, 10, 12))
        d.line([(R(a[0]), R(a[1])), (R(c[0]), R(a[1]))], fill=(10, 6, 8))

    # --- plug (horizontal cylinder, rotates with th)
    px0, py0 = v.p(-146, 0)
    px1, py1 = v.p(132, 52)
    Rp = 26.0
    for yy in range(R(py0), R(py1) + 1):
        wy = v.cy + (yy - v.sy - SCY) / z
        s = (wy - PLUG_AXIS_Y) / Rp
        s = max(-1, min(1, s))
        phi = math.asin(s)
        # lighting from the top
        lit = math.cos(phi + 0.5)
        idx = 4 if lit > 0.93 else 3 if lit > 0.7 else 2 if lit > 0.35 else 1
        if abs(s) > 0.96:
            idx = 0
        # machining grooves turn with the plug
        for g in range(-6, 7):
            ang = g * 0.45 + th
            if abs(math.sin(phi) - math.sin(ang)) < 0.025 and abs(ang) < 1.45:
                idx = max(0, idx - 1)
        d.line([(R(px0), yy), (R(px1), yy)], fill=PLUGC[idx])
    rect(d, px0, py0, px1, py1, outline=OUT)

    # pin holes inside the plug (rotate away)
    for i, x in enumerate(PX):
        a = v.p(x - 7, squash(0, th))
        c = v.p(x + 7, squash(16, th))
        if c[1] > a[1]:
            rect(d, a[0], a[1], c[0], c[1], fill=CHAMBER)
    # keyway slot
    a = v.p(-146, squash(14, th))
    c = v.p(126, squash(50, th))
    if c[1] - a[1] >= 1:
        rect(d, a[0], a[1], c[0], c[1], fill=(26, 16, 18))
    # front face of plug (left), slightly lighter ring
    fa = v.p(-150, -8)
    fc = v.p(-146, 64)
    vcyl(d, fa[0], fa[1], fc[0], fc[1], BRASS)

    # --- key
    if tip > -160 - BLADE_LEN - 80:
        draw_key(img, d, v, tip, depths, kind, th, b)

    # --- pins + springs
    tops = []
    for i, x in enumerate(PX):
        kp_bot = yb[i]
        kp_top = kp_bot - KEYPIN_L[i]
        dr_top = kp_top - DRIVER_L
        tops.append(kp_top)
        vi = v0.shifted(pins_dy[i])
        # spring: fixed to the tower at the top, pushing the driver pin at the bottom
        draw_spring(d, vt, vi, x, CHAMBER_TOP, dr_top, b)
        # driver pin (steel) + key pin (red). parts below the shear line turn with the plug
        draw_pin(d, vi, x, dr_top, kp_top, STEEL, th, pointed=False)
        draw_pin(d, vi, x, kp_top, kp_bot, KEYPIN, th, pointed=True)
        # twinkling glint on the steel
        tw = math.sin(b * 2.3 + i * 1.7)
        if tw > 0.93:
            gx, gy = vi.p(x - PIN_W / 2 + 3, dr_top + 4)
            s = 1 + R(2 * (tw - 0.93) / 0.07 * z / 1.5)
            d.line([(R(gx) - s, R(gy)), (R(gx) + s, R(gy))], fill=(255, 255, 255))
            d.line([(R(gx), R(gy) - s), (R(gx), R(gy) + s)], fill=(255, 255, 255))

    # shear line
    sa = v.p(-146, 0)
    sc = v.p(132, 0)
    d.line([(R(sa[0]), R(sa[1])), (R(sc[0]), R(sa[1]))], fill=OUT)
    return tops


def draw_pin(d, v, x, ytop, ybot, ramp, th, pointed):
    # split at the shear line: below y=0 the pin rides in the plug and turns with it
    parts = []
    if ytop < 0:
        parts.append((ytop, min(ybot, 0), False))
    if ybot > 0:
        parts.append((max(ytop, 0), ybot, True))
    for (a, c, inplug) in parts:
        ya, yc = (squash(a, th), squash(c, th)) if inplug else (a, c)
        if yc - ya < 0.3:
            continue
        p0 = v.p(x - PIN_W / 2, ya)
        p1 = v.p(x + PIN_W / 2, yc)
        vcyl(d, p0[0], p0[1], p1[0], p1[1], ramp)
        if pointed and c == ybot and (yc - ya) * v.z > 4:
            # chisel tip
            tipw = (PIN_W / 2) * v.z
            ty = p1[1]
            cxs = (p0[0] + p1[0]) / 2
            d.polygon([(R(p0[0]), R(ty - 3 * v.z * math.cos(th))), (R(p1[0]), R(ty - 3 * v.z * math.cos(th))),
                       (R(cxs), R(ty + 0.5))], fill=ramp[2], outline=OUT)
    # rounded end caps: bright top edge, dark band under it
    p0 = v.p(x - PIN_W / 2, ytop)
    d.line([(R(p0[0]) + 2, R(p0[1]) + 1), (R(p0[0] + PIN_W * v.z) - 3, R(p0[1]) + 1)], fill=ramp[4])
    pb = v.p(x - PIN_W / 2, min(ybot, 0) if ytop < 0 else squash(ybot, th))
    if pb[1] - p0[1] > 6:
        d.line([(R(p0[0]) + 1, R(pb[1]) - 1), (R(p0[0] + PIN_W * v.z) - 1, R(pb[1]) - 1)], fill=ramp[1])


def draw_spring(d, vtop, vbot, x, ytop, ybot, b):
    coils = 7
    n = coils * 2
    pts = []
    top_s = vtop.p(x, ytop)[1]
    bot_s = vbot.p(x, ybot)[1]
    v = vtop
    for k in range(n + 1):
        sy = top_s + (bot_s - top_s) * k / n
        xx = x + (-(PIN_W / 2 - 1.5) if k % 2 == 0 else (PIN_W / 2 - 1.5))
        pts.append((v.p(xx, 0)[0], sy))
    w = 2 if v.z >= 1.6 else 1
    d.line([(R(a), R(c)) for a, c in pts], fill=STEEL[1], width=w + 1)
    d.line([(R(a), R(c) - 1) for a, c in pts], fill=STEEL[3], width=w)


def draw_key(img, d, v, tip, depths, kind, th, b):
    ramp = STEEL if kind == 'good' else BADKEY
    # blade polygon: top edge = cut profile, bottom = 47
    top = []
    for u in range(0, BLADE_LEN + 1, 1):
        s = key_surface(u, depths)
        if s is None:
            continue
        top.append((tip - u, s))
    pts_top = [v.p(x, squash(y, th)) for x, y in top]
    pts_bot = [v.p(x, squash(47, th)) for x, y in reversed(top)]
    poly = [(R(a), R(c)) for a, c in pts_top + pts_bot]
    if len(poly) > 2:
        d.polygon(poly, fill=ramp[2], outline=OUT)
        # side milling groove + highlight
        ga = v.p(tip - BLADE_LEN, squash(36, th))
        gb = v.p(tip - 8, squash(36, th))
        if abs(math.cos(th)) > 0.2:
            d.line([(R(ga[0]), R(ga[1])), (R(gb[0]), R(gb[1]))], fill=ramp[1], width=max(1, R(v.z)))
            hb = v.p(tip - 8, squash(41, th))
            d.line([(R(ga[0]), R(hb[1])), (R(gb[0]), R(hb[1]))], fill=ramp[3])
        # metal shading: bright rim on the cut edge, light band under it, dark belly
        d.line([(R(a), R(c) + 2) for a, c in pts_top], fill=ramp[3])
        d.line([(R(a), R(c) + 1) for a, c in pts_top], fill=ramp[4])
        bl = v.p(tip - BLADE_LEN, squash(45, th))
        br = v.p(tip - 6, squash(45, th))
        d.line([(R(bl[0]), R(bl[1])), (R(br[0]), R(br[1]))], fill=ramp[1], width=max(1, R(v.z)))
        # shine sweep when the key seats
        for sb in (1.0, 20.5, 33.5, 40.0, 48.25, 53.0):
            st = (b - sb) / 0.7
            if 0 <= st < 1:
                us = st * (BLADE_LEN + 40) - 20
                for yy in range(14, 47):
                    uu = us + (yy - 14) * 0.6
                    s = key_surface(uu, depths)
                    if s is None or yy < s:
                        continue
                    q0 = v.p(tip - uu, squash(yy, th))
                    q1 = v.p(tip - uu - 3, squash(yy, th))
                    d.line([(R(q0[0]), R(q0[1])), (R(q1[0]), R(q1[1]))], fill=(255, 255, 255))
    # shoulder + bow (outside the lock)
    sh = tip - BLADE_LEN
    bx0, by0 = v.p(sh - 74, squash(-16, th))
    bx1, by1 = v.p(sh, squash(68, th))
    if by1 - by0 > 2:
        d.rounded_rectangle([R(bx0), R(by0), R(bx1), R(by1)], radius=R(16 * v.z * max(0.2, abs(math.cos(th)))),
                            fill=ramp[2], outline=OUT)
        # bevel + hole
        d.line([(R(bx0) + 4, R(by0) + 2), (R(bx1) - 4, R(by0) + 2)], fill=ramp[4])
        hx, hy = v.p(sh - 50, squash(26, th))
        hr = 9 * v.z
        hry = hr * max(0.15, abs(math.cos(th)))
        d.ellipse([R(hx - hr), R(hy - hry), R(hx + hr), R(hy + hry)], fill=NAVY1, outline=OUT)
        # shoulder notch
        na = v.p(sh, squash(8, th))
        nb = v.p(sh + 6, squash(48, th))
        rect(d, na[0], na[1], nb[0], nb[1], fill=ramp[1], outline=OUT)


# ---------------- overlays ----------------
def ease_back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.9
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def hazard(d, x0, y0, x1, y1):
    rect(d, x0, y0, x1, y1, fill=(30, 24, 20))
    for k in range(-20, 40, 6):
        d.polygon([(x0 + k, y1), (x0 + k + 3, y1), (x0 + k + 3 + (y1 - y0), y0), (x0 + k + (y1 - y0), y0)],
                  fill=YEL)
    rect(d, x0 - 30, y0, x0 - 1, y1, fill=None)


def draw_card(img, b, b0, title, num=None, big=False, keyword=None):
    t = (b - b0) / 0.4
    if t < 0:
        return 0
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    lines = title.split('\n')
    f = font(23 if big else 15)
    lh = (f.getbbox("H")[3] - f.getbbox("H")[1])
    widths = [d.textlength(s, font=f) for s in lines]
    tw = max(widths)
    pad = 14 if big else 12
    cw = int(tw + pad * 2 + 16)
    ch = int(len(lines) * (lh + (8 if big else 0)) + (14 if big else 10) + (4 if big else 0))
    cx0 = (W - cw) // 2
    cy0 = 58 if not big else 60
    off = -16 * (1 - ease_back(t))
    cy0 = int(cy0 + off)
    # shadow + outline + gold border + cream
    rect(d, cx0 + 2, cy0 + 2, cx0 + cw + 2, cy0 + ch + 2, fill=(0, 0, 0, 120))
    rect(d, cx0 - 1, cy0 - 1, cx0 + cw + 1, cy0 + ch + 1, fill=OUT)
    rect(d, cx0, cy0, cx0 + cw, cy0 + ch, fill=GOLD[3])
    rect(d, cx0 + 2, cy0 + 2, cx0 + cw - 2, cy0 + ch - 2, fill=CREAM)
    d.line([(cx0 + 2, cy0 + ch - 2), (cx0 + cw - 2, cy0 + ch - 2)], fill=CREAM_D)
    # hazard ends
    for hx in (cx0 + 3, cx0 + cw - 9):
        rect(d, hx, cy0 + 3, hx + 6, cy0 + ch - 3, fill=(34, 26, 22))
        for k in range(cy0 + 3 - 8, cy0 + ch, 5):
            d.line([(hx, k + 6), (hx + 6, k)], fill=YEL, width=2)
        d.rectangle([hx - 1, cy0 + 2, hx + 7, cy0 + ch - 2], outline=(0, 0, 0, 0))
    # text
    ty = cy0 + (7 if big else 5) - f.getbbox("H")[1]
    for li, s in enumerate(lines):
        x = (W - widths[li]) / 2
        if keyword and keyword in s:
            pre, post = s.split(keyword, 1)
            d.text((x, ty), pre, font=f, fill=INK)
            x2 = x + d.textlength(pre, font=f)
            d.text((x2, ty), keyword, font=f, fill=RED)
            d.text((x2 + d.textlength(keyword, font=f), ty), post, font=f, fill=INK)
        else:
            d.text((x, ty), s, font=f, fill=INK)
        ty += lh + 8
    # number badge
    if num is not None:
        bx, by = cx0 - 6, cy0 - 6
        d.ellipse([bx - 1, by - 1, bx + 17, by + 17], fill=OUT)
        d.ellipse([bx, by, bx + 16, by + 16], fill=RED)
        d.ellipse([bx + 3, by + 2, bx + 9, by + 6], fill=(240, 110, 90))
        pixfont.draw_text(layer, bx + 6, by + 5, str(num), CREAM, bold=False)
    # pop flash
    if t < 0.12:
        a = layer.split()[3]
        white = Image.new('RGBA', (W, H), (255, 255, 255, 255))
        layer = Image.composite(white, layer, a)
    img.alpha_composite(layer)
    return cy0 + ch


def draw_strip(img, b, b0, text, ytop, color=RED):
    t = (b - b0) / 0.35
    if t < 0:
        return
    d = ImageDraw.Draw(img)
    tw = pixfont.text_width(text, 1, bold=True)
    w = tw + 14
    x0 = (W - w) // 2
    y0 = int(ytop + 4 - 8 * (1 - ease_back(t)))
    rect(d, x0 - 1, y0 - 1, x0 + w + 1, y0 + 13, fill=OUT)
    rect(d, x0, y0, x0 + w, y0 + 12, fill=color)
    d.line([(x0 + 1, y0 + 1), (x0 + w - 1, y0 + 1)], fill=(240, 110, 90))
    col = CREAM if t > 0.12 else (255, 255, 255)
    pixfont.draw_text(img, x0 + 7, y0 + 3, text, col, bold=True, shadow=RED_D)


def draw_label(img, v, b, b0, text, anchor, off):
    t = b - b0
    if t < 0:
        return
    d = ImageDraw.Draw(img)
    ax, ay = v.p(*anchor)
    tw = pixfont.text_width(text, 1, bold=True)
    lx = ax + off[0]
    ly = ay + off[1]
    if off[0] < 0:
        lx -= tw + 10
    lx = max(8, min(W - tw - 20, lx))
    ly = max(118, min(470, ly))
    grow = ease(t / 0.25)
    ex = ax + (lx + (0 if off[0] < 0 else 0) - ax) * grow
    # leader line to tag edge
    tx = lx + (tw + 10 if off[0] < 0 else 0)
    tyc = ly + 6
    ex, ey = ax + (tx - ax) * grow, ay + (tyc - ay) * grow
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=OUT, width=3)
    d.line([(R(ax), R(ay)), (R(ex), R(ey))], fill=CREAM, width=1)
    d.rectangle([R(ax) - 2, R(ay) - 2, R(ax) + 2, R(ay) + 2], fill=OUT)
    d.rectangle([R(ax) - 1, R(ay) - 1, R(ax) + 1, R(ay) + 1], fill=CREAM)
    if t >= 0.2:
        p = ease_back((t - 0.2) / 0.3)
        yy = ly + 4 * (1 - p)
        rect(d, lx - 1, yy - 1, lx + tw + 11, yy + 13, fill=OUT)
        rect(d, lx, yy, lx + tw + 10, yy + 12, fill=(28, 24, 44))
        rect(d, lx, yy, lx + 2, yy + 12, fill=RED)
        pixfont.draw_text(img, R(lx + 6), R(yy + 3), text, CREAM, bold=True)


def draw_hud(img, b, pins_set):
    d = ImageDraw.Draw(img)
    st, txt, lvl = speed_at(b)
    flash = (b - st) < 0.25 and txt.startswith('x2')
    # speed tag
    x0, y0 = 12, 24
    rect(d, x0 - 1, y0 - 1, x0 + 101, y0 + 15, fill=OUT)
    plate = (255, 255, 230) if flash else ((255, 206, 64) if not txt.startswith('x2') else (255, 230, 90))
    rect(d, x0, y0, x0 + 100, y0 + 14, fill=plate)
    rect(d, x0, y0, x0 + 3, y0 + 14, fill=RED)
    d.line([(x0 + 4, y0 + 1), (x0 + 99, y0 + 1)], fill=(255, 240, 170))
    tw = pixfont.text_width(txt, 1, bold=True)
    pixfont.draw_text(img, x0 + 4 + (96 - tw) // 2, y0 + 4, txt, (176, 36, 30), bold=True)
    # meter
    mx0 = 118
    rect(d, mx0 - 1, y0 - 3, mx0 + 91, y0 + 17, fill=OUT)
    rect(d, mx0, y0 - 2, mx0 + 90, y0 + 16, fill=(20, 22, 40))
    for k in range(8):
        hgt = 4 + k * 1.4
        bx = mx0 + 5 + k * 10.5
        lit = k < lvl
        col = (GOLD[3] if k < 7 else (255, 120, 80)) if lit else (52, 56, 80)
        rect(d, bx, y0 + 13 - hgt, bx + 6, y0 + 13, fill=col)
        if lit:
            d.line([(R(bx), R(y0 + 13 - hgt)), (R(bx) + 6, R(y0 + 13 - hgt))], fill=(255, 240, 180))
    # pins-set box
    bx0 = 216
    rect(d, bx0 - 1, y0 - 1, bx0 + 133, y0 + 15, fill=OUT)
    rect(d, bx0, y0, bx0 + 132, y0 + 14, fill=(255, 206, 64))
    pixfont.draw_text(img, bx0 + 5, y0 + 4, "PINS SET", (120, 60, 20), bold=True)
    rect(d, bx0 + 66, y0 + 2, bx0 + 116, y0 + 12, fill=TEAL_BG)
    s = f"{pins_set}/5"
    col = GREEN if pins_set == 5 else TEAL
    pixfont.draw_text(img, bx0 + 91 - pixfont.text_width(s, 1, True) // 2, y0 + 4, s, col, bold=True)
    # lock icon state
    ix = bx0 + 121
    locked = pins_set < 5 or plug_turn(b) < 0.5
    rect(d, ix, y0 + 6, ix + 7, y0 + 12, fill=OUT)
    rect(d, ix + 1, y0 + 7, ix + 6, y0 + 11, fill=RED if locked else GREEN)
    if locked:
        d.arc([ix + 1, y0 + 1, ix + 6, y0 + 10], 180, 360, fill=OUT, width=2)
    else:
        d.arc([ix + 3, y0 - 1, ix + 8, y0 + 8], 180, 340, fill=OUT, width=2)


def ring_burst(layer, cx, cy, t, col, r0=10, r1=90):
    if not (0 <= t < 1):
        return
    d = ImageDraw.Draw(layer)
    r = r0 + (r1 - r0) * ease_out(t)
    a = int(255 * (1 - t))
    w = max(1, int(4 * (1 - t)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col + (a,), width=w)


def sparks(layer, cx, cy, t, col, n=12, seed=0, spread=60):
    if not (0 <= t < 1):
        return
    d = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for k in range(n):
        ang = rnd.uniform(0, 2 * math.pi)
        sp = rnd.uniform(0.4, 1.0) * spread
        x = cx + math.cos(ang) * sp * ease_out(t)
        y = cy + math.sin(ang) * sp * ease_out(t) + 30 * t * t
        a = int(255 * (1 - t))
        s = 2 if k % 3 == 0 else 1
        d.rectangle([R(x), R(y), R(x) + s - 1, R(y) + s - 1], fill=col + (a,))
        if k % 4 == 0:
            d.point((R(x) - 1, R(y)), fill=(255, 255, 255, a))


def draw_inset(img, b):
    """front view: plug turns, cam pulls the bolt."""
    vis = 0.0
    for (a0, a1) in ((48.75, 52.2), (52.6, 56.0)):
        if a0 <= b < a1:
            vis = min(1.0, (b - a0) / 0.3)
    if vis <= 0:
        return
    th = plug_turn(b)
    bo = bolt_out(b)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = 16, 430, 168, 520
    yo = int((1 - ease_back(vis)) * 30)
    y0 += yo; y1 += yo
    rect(d, x0 - 1, y0 - 1, x1 + 1, y1 + 1, fill=OUT)
    rect(d, x0, y0, x1, y1, fill=NAVY0)
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], outline=GOLD[2])
    pixfont.draw_text(img, x0 + 5, y0 + 4, "FRONT VIEW", CREAM_D, bold=True)
    cx, cy = x0 + 46, y0 + 54
    # door frame strip on the right
    rect(d, x1 - 30, y0 + 14, x1 - 3, y1 - 3, fill=(92, 52, 30))
    for k in range(y0 + 18, y1 - 3, 6):
        d.line([(x1 - 29, k), (x1 - 4, k + 2)], fill=(116, 68, 40))
    rect(d, x1 - 30, cy - 7, x1 - 18, cy + 7, fill=(30, 18, 12))   # strike hole
    # bolt
    bx0 = cx + 22 + 46 * bo
    rect(d, cx + 10, cy - 5, bx0 + 20, cy + 5, fill=OUT)
    vcyl_h = [(R(cx + 11), cy - 4, R(bx0 + 19), cy + 4)]
    for yy in range(cy - 4, cy + 5):
        tt = (yy - (cy - 4)) / 8
        col = STEEL[shade_idx(tt)]
        d.line([(R(cx + 11), yy), (R(bx0 + 19), yy)], fill=col)
    # housing
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=OUT)
    d.ellipse([cx - 29, cy - 29, cx + 29, cy + 29], fill=BRASS[2])
    rect(d, cx - 8, cy - 42, cx + 8, cy - 18, fill=BRASS[2], outline=OUT)
    rect(d, cx - 3, cy - 40, cx + 3, cy - 20, fill=CHAMBER)
    # pin stack in tower (set => sits above the shear line)
    rect(d, cx - 3, cy - 32, cx + 3, cy - 21, fill=STEEL[3])
    # plug
    d.ellipse([cx - 19, cy - 19, cx + 19, cy + 19], fill=OUT)
    d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=PLUGC[3])
    d.ellipse([cx - 14, cy - 15, cx + 2, cy - 4], fill=PLUGC[4])
    # keyway slot + cam lobe rotate by th
    ca, sa = math.cos(th), math.sin(th)

    def rot(px, py):
        return (cx + px * ca - py * sa, cy + px * sa + py * ca)
    slot = [rot(-3, -14), rot(3, -14), rot(3, 12), rot(-3, 12)]
    d.polygon([(R(a), R(c)) for a, c in slot], fill=(26, 16, 18), outline=OUT)
    cam = [rot(-5, 16), rot(5, 16), rot(4, 27), rot(-4, 27)]
    d.polygon([(R(a), R(c)) for a, c in cam], fill=STEEL[2], outline=OUT)
    if 49.5 <= b < 52.0:
        draw_label_static(img, x1 - 44, y0 + 70, "BOLT", (cx + 40 + 46 * bo, cy))


def draw_label_static(img, lx, ly, text, anchor):
    d = ImageDraw.Draw(img)
    tw = pixfont.text_width(text, 1, True)
    d.line([(R(anchor[0]), R(anchor[1])), (lx + tw // 2, ly)], fill=CREAM)
    rect(d, lx - 1, ly - 1, lx + tw + 9, ly + 12, fill=OUT)
    rect(d, lx, ly, lx + tw + 8, ly + 11, fill=(28, 24, 44))
    pixfont.draw_text(img, lx + 4, ly + 2, text, CREAM, bold=True)


# ---------------- frame ----------------
def ev_since(b, name):
    """beats since the latest event `name` (or None)."""
    best = None
    for (eb, n, k) in EVENTS:
        if n == name and eb <= b:
            best = (eb, k)
    return best


def render_frame(b):
    # pulse on each beat for the background rings
    pulse = math.exp(-6 * (b % 1.0)) * (0.5 if b < 46 else 1.0)
    if 46.0 <= b < 51.75:      # build: pulses get faster and stronger
        rate = 1.0 if b < 48 else 2.0 if b < 50 else 4.0
        pulse = math.exp(-7 * ((b * rate) % 1.0)) * (0.6 + 0.12 * (b - 46))
    if 52.0 <= b < 56.0:       # drop: pumping on every 8th
        pulse = 1.3 * math.exp(-7 * ((b * 2) % 1.0))
    for sb in SPEEDUPS:
        if sb <= b < sb + 1:
            pulse = max(pulse, 0.9 * math.exp(-5 * (b - sb)))
    img = background(b, pulse).convert('RGBA')
    v = View(b)
    d = ImageDraw.Draw(img)
    # world grid (parallax) so every camera move reads
    gz = v.z * 0.7
    step = 40 * gz
    ox = (SCX - v.cx * gz + v.sx) % step
    oy = (SCY - v.cy * gz + v.sy) % step
    gcol = (34, 42, 84)
    x = ox
    while x < W:
        for yy in range(0, H, 3):
            d.point((R(x), yy), fill=gcol)
        x += step
    y = oy
    while y < H:
        for xx in range(0, W, 3):
            d.point((xx, R(y)), fill=gcol)
        y += step
    # soft contact shadow under the lock
    sa = v.p(-150, 70)
    sb = v.p(150, 92)
    for k in range(R(sa[1]), R(sb[1])):
        for xx in range(R(sa[0]), R(sb[0])):
            if (xx + k) % 2 == 0:
                d.point((xx, k), fill=NAVY0)
    tops = draw_lock(img, d, v, b)
    kind, tip = key_state(b)
    th = plug_turn(b)
    pins_set = sum(1 for t in tops if abs(t) < 0.75)
    if 20.0 <= b < 29.0:   # Q3 confirms the pins one by one
        pins_set = sum(1 for i in range(5) if b >= 25.0 + i * 0.75)
    if 31.0 <= b < 33.5:   # wrong key still sliding in
        pins_set = 0
    if 46.0 <= b < 49.0:
        pins_set = min(pins_set, sum(1 for i in range(5) if b >= 48.25 + i * 0.125))

    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    # Q3: shear line sweep + set gaps glow
    if 23.0 <= b < 30.5:
        p = ease(seg(b, 23.0, 23.8))
        a = v.p(-146, 0)
        c = v.p(-146 + 278 * p, 0)
        for k in range(R(a[0]), R(c[0]), 4):
            fd.line([(k, R(a[1]) - 1), (k + 2, R(a[1]) - 1)], fill=(130, 255, 230, 255), width=2)
        for i in range(5):
            gb = 25.0 + i * 0.75
            if b >= gb:
                gx, gy = v.p(PX[i], 0)
                w = PIN_W * v.z / 2 + 3
                fd.rectangle([R(gx - w), R(gy) - 2, R(gx + w), R(gy) + 1], fill=GREEN + (255,))
                sparks(fx, gx, gy, (b - gb) / 0.6, (200, 255, 200), n=10, seed=i, spread=26)
                ring_burst(fx, R(gx), R(gy), (b - gb) / 0.5, (160, 255, 190), 4, 24)
    # blocked: red sparks where drivers straddle the shear line
    for bb in (12.5, 35.5):
        if bb <= b < bb + 1.2:
            for i in range(5):
                if tops[i] > 0.75 or tops[i] < -0.75:
                    gx, gy = v.p(PX[i], 0)
                    sparks(fx, gx, gy, (b - bb) / 0.9, (255, 120, 60), n=9, seed=i + 10, spread=28)
                    w = PIN_W * v.z / 2 + 2
                    a = int(255 * max(0, 1 - (b - bb) / 1.2))
                    fd.rectangle([R(gx - w), R(gy) - 2, R(gx + w), R(gy) + 1], fill=(255, 60, 40, a))
    # Q4 too-high pin glow
    if 33.6 <= b < 38.0:
        gx0, gy0 = v.p(PX[3] - PIN_W / 2 - 2, tops[3] - 2)
        gx1, gy1 = v.p(PX[3] + PIN_W / 2 + 2, 2)
        blink = int((b * 4) % 2) == 0
        if blink:
            fd.rectangle([R(gx0), R(gy0), R(gx1), R(gy1)], outline=(255, 70, 50, 255), width=2)
    # Q5 heights ruler + pin flashes
    if 40.0 <= b < 42.6:
        k = min(9, int((b - 40.0) / 0.25))
        for j in range(10):
            ra = v.p(9, depth_y(j))
            rb = v.p(13, depth_y(j))
            col = YEL + (255,) if j == k else (200, 200, 230, 160)
            fd.line([(R(ra[0]), R(ra[1])), (R(rb[0]) + (3 if j == k else 0), R(ra[1]))], fill=col)
        s = f"HEIGHT {k}"
        lx, ly = v.p(16, depth_y(k))
        tw = pixfont.text_width(s, 1, True)
        fd.rectangle([R(lx) + 4, R(ly) - 6, R(lx) + tw + 12, R(ly) + 6], fill=(28, 24, 44, 255), outline=OUT + (255,))
        pixfont.draw_text(fx, R(lx) + 8, R(ly) - 3, s, YEL, bold=True)
    if 42.5 <= b < 46.0:
        for i in range(5):
            fb = 42.5 + i * 0.125
            if b >= fb:
                gx, gy = v.p(PX[i], -126)
                p = ease_back((b - fb) / 0.3)
                s = "x10"
                tw = pixfont.text_width(s, 1, True)
                yy = gy - 14 - 6 * (1 - p)
                fd.rectangle([R(gx - tw / 2) - 3, R(yy) - 2, R(gx + tw / 2) + 3, R(yy) + 9], fill=YEL + (255,),
                             outline=OUT + (255,))
                pixfont.draw_text(fx, R(gx - tw / 2), R(yy), s, (120, 40, 20), bold=True)
                ring_burst(fx, R(gx), R(gy + 60), (b - fb) / 0.5, (255, 220, 120), 6, 40)
    # key seat sparks
    for eb in (1.0, 53.0):
        if eb <= b < eb + 0.6:
            sx, sy = v.p(TIP_IN, 30)
            sparks(fx, sx, sy, (b - eb) / 0.6, (255, 220, 120), n=14, seed=3)
    # speedup ring bursts + x2 sticker
    for sb in SPEEDUPS:
        t = (b - sb) / 0.8
        ring_burst(fx, SCX, 300, t, (255, 230, 150), 20, 200)
        ring_burst(fx, SCX, 300, t - 0.15, (255, 255, 255), 10, 150)
    img.alpha_composite(fx)

    # labels
    for (lb0, lb1, text, anchor, off) in LABELS:
        if anchor is None:
            continue
        if lb0 <= b < lb1:
            an = anchor(b) if callable(anchor) else anchor
            draw_label(img, v, b, lb0, text, an, off)

    # rotation arrow while the plug is turning
    dth = plug_turn(b + 0.06) - plug_turn(b - 0.06)
    if abs(dth) > 0.01 and explode(b) == 0:
        ad = ImageDraw.Draw(img)
        cx_, cy_ = v.p(-118, 92)
        r = 15
        spin = (b * 720) % 360 if dth > 0 else -(b * 720) % 360
        a0 = 200 + (spin % 40)
        for w_, col in ((5, OUT), (3, YEL)):
            ad.arc([R(cx_ - r), R(cy_ - r), R(cx_ + r), R(cy_ + r)], a0, a0 + 250, fill=col, width=w_)
        ang = math.radians(a0 + 250)
        hx, hy = cx_ + r * math.cos(ang), cy_ + r * math.sin(ang)
        tang = ang + math.pi / 2
        pts = [(hx + 6 * math.cos(tang), hy + 6 * math.sin(tang)),
               (hx + 5 * math.cos(ang), hy + 5 * math.sin(ang)),
               (hx - 5 * math.cos(ang), hy - 5 * math.sin(ang))]
        ad.polygon([(R(a), R(c)) for a, c in pts], fill=YEL, outline=OUT)

    draw_inset(img, b)

    # x2 stickers
    for sb in SPEEDUPS[:-1]:
        t = b - sb
        if 0 <= t < 1.4:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            p = ease_back(t / 0.3)
            x, y = 262, 168 - 10 * (1 - p)
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    pixfont.draw_text(lay, x + dx, R(y) + dy, "x2", OUT, scale=3, bold=True)
            pixfont.draw_text(lay, x, R(y), "x2", YEL, scale=3, bold=True)
            pixfont.draw_text(lay, x, R(y), "x2", YEL, scale=3, bold=True)
            if t > 1.0:
                a = lay.split()[3].point(lambda q: int(q * (1.4 - t) / 0.4))
                lay.putalpha(a)
            img.alpha_composite(lay)

    # cards
    bottom = None
    in_hook = any(a <= b < c for a, c in HOOK_SPANS)
    if in_hook:
        hb0 = 0.0 if b < 30 else 59.0
        bottom = draw_card(img, b if hb0 else b + 1.0, hb0, "HOW DOES A KEY\nOPEN A LOCK?", big=True, keyword="KEY")
        draw_strip(img, b if hb0 else b + 1.0, hb0 + 0.15, "UP TO 100,000 DIFFERENT KEYS", bottom)
    else:
        for (cb0, cb1, num, title, sub, subb) in CARDS:
            if cb0 <= b < cb1:
                start = cb0 + (0.25 if num and cb0 in SPEEDUPS else 0)
                if b >= start:
                    bottom = draw_card(img, b, start, title, num=num)
                    if sub and b >= subb:
                        draw_strip(img, b, subb, sub, bottom)

    # "CLICK!" stickers when the plug turns, sparkles on card pops
    for (eb, n, k) in EVENTS:
        if n == 'turn_clack' and eb <= b < eb + 1.2:
            t = b - eb
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            p = ease_back(t / 0.25)
            px_, py_ = v.p(60, 80)
            py_ = py_ + 12 * (1 - p)
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    pixfont.draw_text(lay, R(px_) + dx, R(py_) + dy, "CLICK!", OUT, scale=2, bold=True)
            pixfont.draw_text(lay, R(px_), R(py_), "CLICK!", CREAM, scale=2, bold=True)
            if t > 0.8:
                lay.putalpha(lay.split()[3].point(lambda q: int(q * (1.2 - t) / 0.4)))
            img.alpha_composite(lay)
        if n in ('card_pop', 'follow_pop') and eb <= b < eb + 0.6:
            t = (b - eb) / 0.6
            dd = ImageDraw.Draw(img)
            for (sx_, sy_) in ((70, 58), (292, 100)) if k.get('big') else ((96, 56), (266, 80)):
                s = R(6 * math.sin(math.pi * t))
                if s > 0:
                    dd.line([(sx_ - s, sy_), (sx_ + s, sy_)], fill=(255, 255, 255))
                    dd.line([(sx_, sy_ - s), (sx_, sy_ + s)], fill=(255, 255, 255))
                    dd.point((sx_, sy_), fill=YEL)

    # Q4 X stamp
    if 36.0 <= b < 38.0:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        p = ease_back((b - 36.0) / 0.3)
        s = 34 * (1.6 - 0.6 * p)
        cx, cy = SCX, 300
        for w_, col in ((12, OUT), (8, RED)):
            ld.line([(cx - s, cy - s), (cx + s, cy + s)], fill=col + (255,), width=w_)
            ld.line([(cx - s, cy + s), (cx + s, cy - s)], fill=col + (255,), width=w_)
        img.alpha_composite(lay)

    # Q5 big counter
    if 43.5 <= b < 46.0:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.fontmode = "1"
        a = int(170 * min(1, (b - 43.5) / 0.25))
        ld.rectangle([0, 200, W, 360], fill=(8, 10, 24, a))
        val = int(round(100000 * ease_in(seg(b, 43.5, 45.5)) ** 0.7)) if b < 45.5 else 100000
        s = f"{val:,}"
        pop = 1.0
        f = font(42)
        tw = ld.textlength(s, font=f)
        yb = 236
        if b >= 45.5:
            yb -= 6 * (1 - ease_back((b - 45.5) / 0.3))
        outlined_text(ld, ((W - tw) / 2, yb), s, f, GOLD[4] if b >= 45.5 else GOLD[3], thick=2)
        sub = "POSSIBLE KEYS"
        tw2 = pixfont.text_width(sub, 2, True)
        pixfont.draw_text(lay, (W - tw2) // 2, 306, sub, CREAM, scale=2, bold=True, shadow=OUT)
        if b >= 45.5:
            sparks(lay, SCX, 262, (b - 45.5) / 0.5, (255, 230, 120), n=26, seed=9, spread=120)
        img.alpha_composite(lay)

    # follow panel
    if 56.0 <= b < 58.6:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        ld.fontmode = "1"
        t = (b - 56.0) / 0.4
        out_t = seg(b, 58.3, 58.6)
        yo = -30 * (1 - ease_back(t)) + 400 * ease_in(out_t)
        x0, y0, x1, y1 = 60, 170 + yo, 300, 300 + yo
        ld.rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], fill=(0, 0, 0, 140))
        ld.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=OUT + (255,))
        ld.rectangle([x0, y0, x1, y1], fill=GOLD[3] + (255,))
        ld.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=NAVY1 + (255,))
        f = font(34)
        s = "FOLLOW"
        tw = ld.textlength(s, font=f)
        outlined_text(ld, ((W - tw) / 2, y0 + 14), s, f, GOLD[3], thick=2)
        rect(ld, x0 + 40, y0 + 62, x1 - 40, y0 + 76, fill=RED + (255,))
        s2 = "FOR MORE"
        pixfont.draw_text(lay, (W - pixfont.text_width(s2, 1, True)) // 2, R(y0 + 66), s2, CREAM, bold=True)
        s3 = "HOW THINGS WORK"
        pixfont.draw_text(lay, (W - pixfont.text_width(s3, 2, True)) // 2, R(y0 + 88), s3, CREAM, scale=2,
                          bold=True, shadow=OUT)
        img.alpha_composite(lay)

    # finale: confetti + bursts on the last big hit
    if 56.0 <= b < 58.6:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        t = b - 56.0
        rnd = random.Random(42)
        cols = [YEL, RED, TEAL, GREEN, CREAM, (255, 140, 200), (120, 170, 255)]
        for k in range(90):
            x0 = rnd.uniform(-20, W + 20)
            vx = rnd.uniform(-30, 30)
            vy = rnd.uniform(-260, -120)
            tt = t * SPB
            x = x0 + vx * tt
            y = 360 + vy * tt + 0.5 * 420 * tt * tt + rnd.uniform(-40, 40)
            ph = rnd.uniform(0, 6.28) + tt * rnd.uniform(6, 14)
            wdt = 1 + R(1.5 * abs(math.cos(ph)))
            a = int(255 * min(1, (2.6 - t) / 0.6))
            ld.rectangle([R(x), R(y), R(x) + wdt, R(y) + 2], fill=cols[k % len(cols)] + (a,))
        for j, (bx_, by_) in enumerate(((90, 200), (270, 230), (180, 150))):
            ring_burst(lay, bx_, by_, (t - j * 0.08) / 0.7, (255, 230, 150), 6, 90)
            sparks(lay, bx_, by_, (t - j * 0.08) / 0.8, (255, 240, 180), n=16, seed=20 + j, spread=70)
        img.alpha_composite(lay)

    # tension: the world dims for the half-beat of silence before the drop
    if 51.75 <= b < 52.0:
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 8, 120)))

    draw_hud(img, b, pins_set)

    # rewind glitch
    if 2.8 <= b < 3.3:
        arr = np.array(img)
        rnd = random.Random(int(b * 30))
        for _ in range(7):
            y = rnd.randrange(0, H - 6)
            hgt = rnd.randrange(2, 7)
            arr[y:y + hgt] = np.roll(arr[y:y + hgt], rnd.randrange(-14, 14), axis=1)
        img = Image.fromarray(arr, 'RGBA')

    # flashes
    fl = 0.0
    col = (255, 255, 255)
    for (eb, n, k) in EVENTS:
        if n in ('speedup', 'turn_clack', 'bolt_clunk', 'count_done', 'key_seat', 'finale') and eb <= b < eb + 0.3:
            fl = max(fl, (0.32 if n in ('speedup', 'finale') else 0.12) * (1 - (b - eb) / 0.3))
        if n in ('blocked', 'x_stamp') and eb <= b < eb + 0.35:
            fl = max(fl, 0.28 * (1 - (b - eb) / 0.35))
            col = (255, 60, 40)
    if fl > 0:
        lay = Image.new('RGBA', (W, H), col + (int(255 * fl),))
        img.alpha_composite(lay)
    return img.convert('RGB')


def beat_of_frame(f):
    return f / (FPS * SPB)


def main():
    args = sys.argv[1:]
    if args and args[0] == '--sheet':
        beats = [float(x) for x in args[1].split(',')]
        out = args[2] if len(args) > 2 else 'sheet.png'
        cols = min(4, len(beats))
        rows = (len(beats) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * W, rows * H), (0, 0, 0))
        for i, bb in enumerate(beats):
            fr = render_frame(bb)
            ImageDraw.Draw(fr).text((4, H - 14), f"b{bb}", fill=(255, 0, 0))
            sheet.paste(fr, ((i % cols) * W, (i // cols) * H))
        sheet.save(out)
        print('wrote', out)
        return
    if args and args[0] == '--video':
        out = args[1]
        audio = args[3] if len(args) > 3 and args[2] == '--audio' else None
        ff = ffmpeg()
        cmd = [ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W * SCALE}x{H * SCALE}',
               '-r', str(FPS), '-i', '-']
        if audio:
            cmd += ['-i', audio]
        cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-tune', 'animation']
        if audio:
            cmd += ['-c:a', 'aac', '-b:a', '256k', '-shortest']
        cmd += ['-movflags', '+faststart', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(TOTAL_FRAMES):
            fr = render_frame(beat_of_frame(f)).resize((W * SCALE, H * SCALE), Image.NEAREST)
            p.stdin.write(fr.tobytes())
            if f % 60 == 0:
                print('frame', f, flush=True)
        p.stdin.close()
        p.wait()
        print('wrote', out)


if __name__ == '__main__':
    main()
