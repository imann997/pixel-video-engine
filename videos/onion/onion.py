"""WHY DO ONIONS MAKE YOU CRY?   41.5 s, 83 beats at 120 BPM, loops.

How it is put together: every scene was first written on a longer clock ("story beats", see story()). CUT lists which stretches of it are shown when; onion_score.py cuts the music with the same list.
hook() is the opening, again() the ending that leads back to it, asks() / trick() / proof() the pay-off, scene() everything in between, ladder() the progress bar. boy.py is the character.

  python onion.py sheet look.png "0,2,5,9,12,17,20,25,30,35,40,46,52,58,62,65,71,77,80,82" 10 0.2
  python onion_score.py onion.wav        python onion.py render onion.mp4 onion.wav

Colours that carry meaning:  GOLD = the ingredient (cysteine sulfoxide), SKY = the enzyme (alliinase), LIME = the gas (propanethial S-oxide), clear blue = tears.
Facts
- ingredient in the cytoplasm, enzyme locked in the vacuole until the cell is torn; a response to being eaten: https://par.nsf.gov/servlets/purl/10111795
  and https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11668612/
- alliinase makes a sulfenic acid, a second enzyme (LF synthase) turns it into the tear gas: https://pubmed.ncbi.nlm.nih.gov/28708375/
- pressing a knife in pressurises the outer layer; drops leave at 5 to 40 m/s: https://news.cornell.edu/stories/2025/10/mist-opportunity-reveals-how-onions-make-cooks-cry
- blunter blades and faster cuts throw out more and faster drops, sharp and slow means fewer: the same Cornell study (it lowers the spray; it does not stop tears completely)
- free nerve endings on the cornea notice the gas and the tear glands are told to wash it out: https://www.scientificamerican.com/article/what-is-the-chemical-proc/
Simplified: real cells hold vastly more, vastly smaller molecules; molecules and enzymes are drawn as symbols."""
import math, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
import stage as S
from stage import Shot, seg, ease, eout, ein, back, lerp, keys, clamp, big
import px
from outside import SKIN
from tissue import cells as cell_paint, jitter, path_at, length
import face as K
import boy as B

LOOP = 72                                                                    # the story, in its own beats: everything that moves uses these
BEATS = 83                                                                   # the film. It is longer because the story slows down twice, see story()
HERE = os.path.dirname(os.path.abspath(__file__))
WHITE, YEL, SKY, LIME, GOLD, TEAR = (255, 255, 255), (255, 226, 110), (130, 220, 255), (196, 255, 96), (255, 206, 92), (170, 226, 255)
CHOPS = [1, 4]                                                               # when the blade meets the board; the score uses the same list
R = np.random.default_rng
INK = (44, 10, 48)
STEEL = px.ramp((150, 164, 190), 11, sh=(30, 26, 66), hi=(255, 255, 250))
FLESH = px.ramp((236, 206, 232), 11, sh=(140, 40, 120), hi=(255, 255, 250))
PURP = px.ramp((168, 44, 122), 10, sh=(52, 8, 66), hi=(255, 190, 214))


def full(A):
    return (slice(0, A.h), slice(0, A.w))


def story(t):
    """film beat -> story beat"""
    if t < 24:
        return t
    if t < 32:                                                               # the burst: full speed, then real slow motion while the number is read
        u, a = t - 24, 2.2 / 6.2
        return 24 + u if u < 1 else 25 + a * (u - 1) + (1 - a) * 0.8 * (1 - math.exp(-(u - 1) / 0.8))
    if t < 53:
        return t - 4
    if t < 62:                                                               # the nerve endings
        return 49 + 2 * (t - 53) / 4 if t < 57 else 51 + 3 * (t - 57) / 5
    return t - 8 if t < 78 else 70.0 if t < 94 else t - 24                       # 78..94 is the trick at the end, with its own clock


# ------------------------------------------------ words: Lilita One (free, open licence, in engine/fonts) ------------------------------------------------
NIGHT = (20, 8, 34)


@lru_cache(None)
def face_of(cap):
    """the font at the size where capitals are cap pixels tall"""
    p = os.path.join(HERE, '..', '..', 'engine', 'fonts', 'LilitaOne.ttf')
    b = ImageFont.truetype(p, 1000).getbbox('H')
    return ImageFont.truetype(p, int(round(cap * 1000 / (b[3] - b[1]))))


def wide(s, cap):
    f = face_of(cap)
    return sum(f.getlength(w) for w in s.split(' ')) + 0.46 * cap * s.count(' ')


@lru_cache(None)
def word(s, cap, col):
    """one word with a dark outline, a thicker lower edge and a soft shadow. Returns the picture and where its baseline-left corner is"""
    f = face_of(cap)
    st, dr, m = max(3, round(cap * 0.12)), max(2, round(cap * 0.09)), round(cap * 0.45) + 6
    w, asc = int(f.getlength(s)) + 2 * m, f.getbbox('H')
    h = cap + 2 * m
    y = m - asc[1]
    sh = Image.new('L', (w, h), 0)
    ImageDraw.Draw(sh).text((m, y + dr * 1.6), s, font=f, fill=150, stroke_width=st, stroke_fill=150)
    im = Image.new('RGBA', (w, h), (10, 2, 24, 0))
    im.putalpha(sh.filter(ImageFilter.GaussianBlur(cap * 0.12)))
    t = Image.new('RGBA', (w, h), NIGHT + (0,))
    d = ImageDraw.Draw(t)
    d.text((m, y + dr), s, font=f, fill=NIGHT + (255,), stroke_width=st, stroke_fill=NIGHT + (255,))
    d.text((m, y), s, font=f, fill=NIGHT + (255,), stroke_width=st, stroke_fill=NIGHT + (255,))
    im.alpha_composite(t)
    t = Image.new('RGBA', (w, h), tuple(col) + (0,))
    ImageDraw.Draw(t).text((m, y), s, font=f, fill=tuple(col) + (255,))
    im.alpha_composite(t)
    return im, m


def stamp(im, s, cap, col, x, y, k=1.0):
    """a word with its capitals' top left corner at x, y; k = opacity"""
    p, m = word(s, cap, col)
    a = p if k >= 0.995 else p.getchannel('A').point(lambda v: int(v * k))
    im.paste(p, (int(round(x)) - m, int(round(y)) - m), a)


def fits(s, cap, room=916):
    while wide(s, cap) > room:
        cap -= 1
    return cap


def label(im, b, b0, b1, s, pos, target=None, col=(255, 255, 255), sc=8, center=True, cap=None):
    """a line of words. They rise into place one after another within 0.3 beats, stay, and fade. pos y = top of the line's box, as before"""
    if not b0 <= b < b1:
        return
    cap = cap or fits(s, int(sc * 10.6))
    x, y = pos[0] - wide(s, cap) / 2, pos[1] + sc * 6.5 - cap / 2
    out = 1 - ease(seg(b, b1 - 0.2, b1))
    if target is not None:
        k = eout(seg(b, b0 + 0.05, b0 + 0.35))
        ax = clamp(target[0], x + 20, x + wide(s, cap) - 20)
        a = (ax, y + cap + 20 if target[1] > y else y - 14)
        e = (lerp(a[0], target[0], k), lerp(a[1], target[1], k))
        if out > 0.5:
            d = ImageDraw.Draw(im)
            d.line([a, e], fill=NIGHT, width=14)
            d.line([a, e], fill=tuple(col), width=6)
            for r_, c in ((13, NIGHT), (7, tuple(col))):
                d.ellipse([e[0] - r_, e[1] - r_, e[0] + r_, e[1] + r_], fill=c)
    ws = s.split(' ')
    for i, w in enumerate(ws):
        k = seg(b, b0 + 0.13 * i / max(1, len(ws) - 1), b0 + 0.17 + 0.13 * i / max(1, len(ws) - 1))
        if k > 0:
            stamp(im, w, cap, tuple(col), x, y + 0.34 * cap * (1 - eout(k)), min(1, k * 1.6) * out)
        x += face_of(cap).getlength(w) + 0.46 * cap


def two(im, b, b0, b1, s1, s2, y, c1=WHITE, c2=YEL, sc=8, gap=0.5):
    cap = min(fits(s1, int(sc * 10.6)), fits(s2, int(sc * 10.6)))
    label(im, b, b0, b1, s1, (540, y), None, c1, sc, cap=cap)
    label(im, b, b0 + gap, b1, s2, (540, y + 1.52 * cap), None, c2, sc, cap=cap)


def clock(im, s, icon='>'):
    """the little marker at the top left"""
    d = ImageDraw.Draw(im)
    n, x, y, h = len(icon), 82, 228, 17
    for g, c in ((7, NIGHT), (0, WHITE)):
        for i in range(n):
            a, e = (x + i * 24, x + i * 24 + 26) if icon[0] == '>' else (x + i * 24 + 26, x + i * 24)
            t = [(a, y - h), (a, y + h), (e, y)]
            d.polygon(t, fill=c)
            if g:
                d.line(t + [t[0], t[1]], fill=c, width=2 * g, joint='curve')
    xx = x + 24 * n + 24
    for w in s.split(' '):
        stamp(im, w, 35, WHITE, xx, y - 17)
        xx += face_of(35).getlength(w) + 16


def saved(name, make, *deps):
    """a slow painting kept on disk, repainted when this script changes"""
    f = os.path.join(HERE, f'cache_onion_{name}.png')
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(os.path.abspath(__file__)):
        t = f + f'.{os.getpid()}.png'
        make().save(t)
        os.replace(t, f)
    im = Image.open(f)
    im.load()
    return im


# ================================================ 1. outside ================================================
def kitchen_(macro=True):
    """teal kitchen in the evening, out of focus"""
    A = px.Art(-300, -760, 300, 440)
    X, Y = A.grid()
    g = R(5)
    t = np.clip((Y + 440) / 560, 0, 1)[..., None]
    c = np.array([12, 34, 58.0]) * (1 - t) + np.array([34, 92, 104.0]) * t
    tx, ty = (X + (np.floor(Y / 34) % 2) * 34) % 68, Y % 34                       # wall tiles
    tile = R(9).uniform(-1, 1, (60, 60))[(np.floor(Y / 34) % 60).astype(int), (np.floor((X + (np.floor(Y / 34) % 2) * 34) / 68) % 60).astype(int)]
    c = c * (1 + 0.10 * tile)[..., None]
    c = np.where(((tx < 3) | (ty < 3))[..., None], c * 0.72, c)
    win = (X > 62) & (X < 250) & (Y > -330) & (Y < -96)                             # window, blue hour
    sky = np.clip((Y + 330) / 230, 0, 1)[..., None]
    c = np.where(win[..., None], np.array([52, 78, 158.0]) * (1 - sky) + np.array([255, 156, 128.0]) * sky, c)
    c = np.where((win & ((np.abs(X - 156) < 5) | (np.abs(Y + 214) < 5)))[..., None], np.array([20, 40, 62.0]), c)
    c = np.where(((X > -290) & (X < 20) & (np.abs(Y + 176) < 6))[..., None], np.array([120, 70, 58.0]), c)          # shelf with jars
    for x, w, h, col in ((-250, 26, 62, (206, 96, 70)), (-190, 22, 84, (232, 176, 84)), (-138, 28, 54, (90, 160, 120)), (-80, 20, 76, (220, 120, 96)), (-30, 24, 58, (240, 214, 160))):
        m = (np.abs(X - x) < w) & (Y < -182) & (Y > -182 - h)
        c = np.where(m[..., None], np.array(col, float) * (0.62 + 0.4 * np.exp(-((X - x + w * 0.4) / (w * 0.5)) ** 2))[..., None], c)
    c = np.where(((X > -290) & (X < 20) & (np.abs(Y + 330) < 5))[..., None], np.array([120, 70, 58.0]), c)          # upper shelf: bowls and a plant
    for x, w, h, col in ((-236, 34, 26, (232, 226, 214)), (-160, 28, 40, (92, 150, 170)), (-96, 34, 22, (226, 120, 90)), (-34, 18, 30, (190, 110, 80))):
        m = (((X - x) / w) ** 2 + ((Y + 336) / h) ** 2 < 1) & (Y < -334)
        c = np.where(m[..., None], np.array(col, float) * (0.60 + 0.45 * np.exp(-((X - x + w * 0.4) / (w * 0.5)) ** 2))[..., None], c)
    for i in range(26):
        x, y = -34 + g.normal(0, 22), -392 + g.normal(0, 16)
        c = np.where((((X - x) / 13) ** 2 + ((Y - y) / 6) ** 2 < 1)[..., None], np.array([60, 140 + 40 * g.random(), 90.0]), c)
    for x, ln in ((-262, 66), (-226, 78), (-190, 60)):                               # ladles on hooks under the shelf
        c = np.where(((np.abs(X - x) < 2.6) & (Y > -168) & (Y < -168 + ln))[..., None], np.array([176, 190, 206.0]), c)
        c = np.where((((X - x) / 12) ** 2 + ((Y + 168 - ln) / 11) ** 2 < 1)[..., None], np.array([150, 164, 186.0]), c)
    lamp = (np.abs(X + 150) < 20 + (Y + 560) * 0.62) & (Y > -560) & (Y < -500)         # a warm lamp
    c = np.where(lamp[..., None], np.array([238, 120, 74.0]), c)
    c = np.where(((np.abs(X + 150) < 1.5) & (Y < -560))[..., None], np.array([20, 20, 40.0]), c)
    c = np.where((((X + 150) / 24) ** 2 + ((Y + 498) / 12) ** 2 < 1)[..., None], np.array([255, 240, 190.0]), c)
    c = c + (np.clip(1 - np.hypot((X + 150) / 260, (Y + 470) / 330), 0, 1) ** 2)[..., None] * np.array([120, 74, 34.0])
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.2))
    c = np.asarray(im, float) * np.array([0.80, 0.82, 0.88])
    for _ in range(34):                                                          # soft lights
        x, y, r = g.uniform(-280, 280), g.uniform(-600, -20), g.uniform(8, 26)
        col = np.array([(255, 190, 110), (255, 150, 130), (130, 220, 220)][int(g.integers(3))], float)
        q = np.hypot(X - x, Y - y) / r
        c += (np.clip((1 - q) * r / 4, 0, 1) * (0.5 + 0.5 * q))[..., None] * col * g.uniform(0.08, 0.26)
    c = np.floor(c / 3) * 3
    # ---- the board: sharp, warm, wet
    top, front, end = 62 + 0.00012 * X * X, 226 + 0.0 * X, 256
    grain = px.vnoise(A.w, A.h, 90, 12, 4, sy=0.10)
    ring = 0.5 + 0.5 * np.sin(20 * grain + Y * 0.10)
    plank = np.floor((Y - 62) / 56)
    v = 0.44 + 0.16 * ring + 0.14 * (grain - 0.5) + 0.05 * np.sin(plank * 2.4) + 0.16 * np.exp(-((X + 90) / 120) ** 2) - 0.10 * np.clip((X - 40) / 200, 0, 1)
    if macro:
        v = v - 0.16 * np.exp(-((X - 14) / 150) ** 2 - ((Y - 112) / 34) ** 2)
    if macro:
        v = v - 0.30 * np.exp(-((X - 22) / 118) ** 2 - ((Y - 104) / 15) ** 2)          # shadow under the onion
    v = np.where(np.abs((Y - 62) % 56) < 1.4, v - 0.18, v)
    wood = px.ramp((214, 132, 72), 11, sh=(72, 22, 44), hi=(255, 236, 180))
    c = np.where((Y > top)[..., None], px.tone(v, wood), c)
    c = np.where((np.abs(Y - top) < 1.3)[..., None], np.array([255, 214, 160.0]), c)
    c = np.where((Y > front)[..., None], px.tone(0.22 + 0.10 * ring + 0.05 * grain, wood), c)
    c = np.where((np.abs(Y - front) < 1.6)[..., None], np.array([255, 206, 146.0]), c)
    cl = ((X + 300) % 46 < 3) | ((Y - end) % 46 < 3)                                # a checked cloth under the board
    cv = 0.44 + 0.16 * (((X + 300) % 46) > 23) + 0.16 * (((Y - end) % 46) > 23) - 0.30 * np.exp(-((Y - end) / 13) ** 2) + 0.12 * cl
    c = np.where((Y > end)[..., None], px.tone(cv, px.ramp((44, 122, 136), 9, sh=(10, 22, 56), hi=(214, 250, 236))), c)
    for i in range(26):                                                          # knife scars
        x, y, ln, an = g.uniform(-190, 190), g.uniform(120, 216), g.uniform(14, 60), g.normal(0.12, 0.16)
        k = np.abs((Y - y) - (X - x) * math.tan(an)) < 0.8
        c = np.where((k & (np.abs(X - x) < ln / 2))[..., None], c * 0.80, c)
    A.blend(full(A), np.ones(X.shape, bool), np.clip(c, 0, 255))
    return A.image().convert('RGB')


@lru_cache(None)
def kitchen():
    return big(saved('kitchen', kitchen_).convert('RGB'))


@lru_cache(None)
def far_kitchen():
    return big(saved('farkitchen', lambda: kitchen_(False)).convert('RGB'))


def rings(X, Y, rx, ry, seed=0, few=False):
    """onion cut across: returns radius 0..1, which layer, position inside the layer 0..1, thickness of the layer"""
    a = np.arctan2(Y / ry, X / rx)
    r = np.hypot(X / rx, Y / ry)
    g = R(40 + seed)
    r = r * (1 + 0.018 * np.sin(2 * a + g.uniform(0, 6)) + 0.012 * np.sin(3 * a + g.uniform(0, 6)))
    e = 1 - r
    q = R(1200 + seed)                                                       # neighbours in one onion: nearly alike, never the same
    hx, hy, tilt, sx, sy = (0.07, -0.05, 0.6, 0.80, 1.34) if seed == 0 else (q.uniform(-0.10, 0.12), q.uniform(-0.10, 0.09), q.uniform(-0.9, 1.5), q.uniform(0.76, 0.92), q.uniform(1.12, 1.42))
    ox, oy = X / rx + hx, Y / ry + hy                                           # the heart sits off centre and is a tilted oval, never a bull's eye
    c, n = math.cos(tilt), math.sin(tilt)
    heart = np.hypot((ox * c + oy * n) * sx, (-ox * n + oy * c) * sy)
    if seed % 5 == 2:                                                        # now and then two hearts close together
        heart = np.minimum(heart, np.hypot((ox - 0.15) * 1.1, (oy + 0.10) * 1.25) + 0.03)
    k = np.clip((r - 0.10) / 0.62, 0, 1)
    rr = heart * (1 - k) + r * k + 0.012 * np.sin(4 * a + 1) * (1 - k)
    edges = np.array([0, 0.055, 0.125, 0.225, 0.30, 0.43, 0.52, 0.665, 0.775, 0.905, 0.968, 1.02, 9]) if not few else np.array([0, 0.12, 0.30, 0.47, 0.66, 0.83, 0.96, 1.02, 9])
    if seed:
        k_ = len(edges) - 4
        edges[1:k_] += q.uniform(-0.024, 0.024, k_ - 1)
    i = np.clip(np.searchsorted(edges, rr, 'right') - 1, 0, len(edges) - 2)
    lo, hi = edges[i], edges[i + 1]
    return r, i, np.clip((rr - lo) / np.maximum(hi - lo, 1e-6), 0, 1), hi - lo, a


@lru_cache(None)
def face(rx=104, ry=100, depth=13, seed=0):
    """a slice standing up: the cut face towards us, its purple rim on the left"""
    A = px.Art(-rx - depth - 5, -ry - 6, rx + 5, ry + 6)
    X, Y = A.grid()
    for d in range(depth, 0, -1):                                                # the edge of the slice
        r = np.hypot((X + d) / rx, (Y + d * 0.25) / ry)
        v = 0.46 - 0.34 * Y / ry * 0.7 - 0.10 * (d < 3) + 0.10 * np.sin(np.arctan2(Y, X) * 46)* 0.4
        A.blend(full(A), r < 1, px.tone(np.broadcast_to(v, X.shape), PURP))
    r, i, u, th, a = rings(X, Y, rx, ry, seed)
    g = R(seed + 3)
    var = g.uniform(-0.05, 0.05, 16)[i]
    fib = px.vnoise(720, 160, 5, 6 + seed, 2, sy=5)[np.clip((r * 150).astype(int), 0, 159), ((a + math.pi) / 6.2832 * 719).astype(int)]
    dome = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)) * np.minimum(th * rx * 0.40, 5.2)      # each layer swells a little: it is full of water
    n = px.vnoise(A.w, A.h, 34, 5 + seed)
    stain = np.clip((u - 0.60) / 0.40, 0, 1) ** 1.5 * 0.34                          # purple gathers at the outer side of each layer
    gap = (u < 1.3 / (th * rx)) & (i > 0)
    A.relief(dome + 5 * n, r < 1, FLESH, dv=var - stain + 0.07 * (fib - 0.5) - 0.05 * (r > 0.8), amb=0.36, dif=0.62, spec=0.30, gloss=30)
    A.blend(full(A), (r < 1) & gap, (150, 44, 120))
    A.blend(full(A), (r < 1) & (u > 1 - 1.7 / (th * rx)) & (i < 10), (206, 92, 168))
    A.blend(full(A), (r < 1) & (r > 0.965), px.tone(0.5 - 0.30 * Y / ry, PURP))
    A.blend(full(A), (r < 0.968) & (r > 0.955), (255, 236, 250))
    sheen = np.sin(a * 23 + i * 2.1 + seed * 1.7) + np.sin(a * 9 + i * 4.0 + seed * 2.9)                      # wet glints that follow the layers
    wet = (sheen > 0.95) & (np.abs(u - 0.30) < 0.10) & (r < 0.95) & (r > 0.16) & (np.cos(a + 2.2) > -0.35)
    A.blend(full(A), wet, (255, 255, 255), 235)
    for j in range(13):                                                          # beads of juice on the cut
        q = R(90 + j + 40 * seed)
        an, d = q.uniform(0, 6.28), q.uniform(0.25, 0.85)
        x, y, z = d * rx * math.cos(an), d * ry * math.sin(an), q.uniform(1.8, 3.8)
        A.ball(x + 0.8, y + 1.2, z, z, px.ramp((176, 84, 160), 3), alpha=120)
        A.ball(x, y, z, z, px.ramp((246, 214, 244), 6, sh=(176, 80, 170), hi=(255, 255, 255)), amb=0.35, spec=0.12)
    A.outline(INK)
    return big(A.image())


@lru_cache(None)
def body_():
    """the rest of the onion behind the blade: papery skin with veins running to the neck"""
    A = px.Art(-140, -128, 130, 116)
    X, Y = A.grid()
    q = (X / 112) ** 2 + (Y / 104) ** 2
    h = 86 * np.sqrt(np.clip(1 - q, 0, 1))
    lon = np.arctan2(Y + 0.0, X + 0.0)
    vein = np.sin(lon * 30 + 2.2 * px.vnoise(A.w, A.h, 40, 3))
    n = px.vnoise(A.w, A.h, 20, 4)
    dv = 0.055 * (vein > 0.55) - 0.10 * (vein < -0.90) + 0.12 * (n - 0.5)
    A.relief(h, q < 1, PURP, dv=dv, spec=0.55, gloss=26)
    A.outline(INK)
    return big(A.image())


@lru_cache(None)
def dot(kind, r2):
    r = r2 / 2
    A = px.Art(-r - 2, -r - 2, r + 2, r + 2)
    X, Y = A.grid()
    q = np.hypot(X, Y) / r
    if kind in ('gold', 'sky', 'lime', 'juice', 'tear'):
        pal = {'gold': px.ramp((248, 178, 52), 7, sh=(130, 44, 40), hi=(255, 252, 206)), 'sky': px.ramp((70, 176, 240), 7, sh=(24, 38, 130), hi=(236, 255, 255)),
               'lime': px.ramp((158, 230, 60), 7, sh=(26, 104, 74), hi=(250, 255, 206)), 'juice': px.ramp((222, 116, 196), 7, sh=(92, 18, 98), hi=(255, 240, 250)),
               'tear': px.ramp((120, 196, 244), 8, sh=(36, 70, 160), hi=(250, 255, 255))}[kind]
        A.ball(0, 0, r, r, pal, amb=0.40, spec=0.09)
        if r2 > 4:
            A.outline({'gold': (96, 32, 40), 'sky': (20, 30, 96), 'lime': (16, 70, 60), 'juice': (70, 12, 76), 'tear': (28, 50, 120)}[kind])
    elif kind == 'wet':
        A.blend(full(A), q < 1, (226, 244, 255), 70)
    elif kind == 'gas':                                                           # soft lime vapour
        A.blend(full(A), q < 1, (190, 250, 110), (92 * np.clip(1.15 - q, 0, 1) ** 1.2).astype(int))
    elif kind == 'cloud':                                                         # a big soft billow
        n = px.vnoise(A.w, A.h, max(6, r * 0.7), 5 + r2 % 7, 2)
        k = np.clip(1.10 - q - 0.55 * (n - 0.35), 0, 1)
        A.blend(full(A), (q < 1) & (k > 0.04), (170, 240, 96), (np.floor(np.clip(k * 1.5, 0, 1) * 6) / 6 * 58).astype(int))
    elif kind == 'mist':
        A.blend(full(A), q < 1, (244, 250, 255), (96 * np.clip(1.2 - q, 0, 1)).astype(int))
    return big(A.image())


@lru_cache(None)
def slice_(i, k_=0):
    """one slice in 97 poses: 0 standing up, 96 lying flat. It tips over towards us, so first its front is seen, then its back"""
    t = i / 96
    th = t * math.pi / 2
    c = math.cos(th + 0.30) / math.cos(0.30)
    big_ = (0, 2, -3, 1, -5)[k_ % 5] * t                                      # not all the same size either
    rx, ry = 104 - 14 * t + big_, max(2.5, abs(c) * (100 - 4 * t + big_))
    if c > 0 and ry > 30:
        return face(int(round(rx)), int(round(ry)), 13, k_)
    A = px.Art(-rx - 18, -ry - 18, rx + 6, ry + 18)
    X, Y = A.grid()
    ox, oy = (-13 * math.cos(th), -3 - 9 * math.sin(th)) if c > 0 else (0, 9 * math.sin(th))
    n = 13
    for d in range(n, 0, -1):
        r = np.hypot((X - ox * d / n) / rx, (Y - oy * d / n) / ry)
        A.blend(full(A), r < 1, px.tone(np.clip(0.46 - 0.22 * X / rx * t - 0.24 * Y / ry * (1 - t) - 0.008 * d + 0.04 * np.sin(np.arctan2(Y, X) * 46), 0, 1), PURP))
    r, k, u, thk, a = rings(X, Y, rx, ry, k_ if c > 0 else 21 + k_, ry < 62)
    stain = np.clip((u - 0.55) / 0.45, 0, 1) ** 1.4 * 0.38
    v = 0.86 - stain - 0.10 * X / rx + R(3 + k_).uniform(-0.05, 0.05, 16)[k] + 0.04 * np.sin(a * 60) * (r > 0.4)
    A.blend(full(A), r < 1, px.tone(v, FLESH))
    slim = 1.25 / (ry + (rx - ry) * np.abs(np.cos(a)) ** 3)
    A.blend(full(A), (r < 1) & (u * thk < slim) & (k > 0), (158, 52, 126))
    A.blend(full(A), (r < 1) & (r > 0.965), (150, 34, 112))
    A.outline(INK)
    return big(A.image())


UP, DOWN = 0.0, 1.0                                                          # above the onion, through it


def blade_y(b):
    """how deep the edge is (y at the middle of the blade). One long pull through the onion, a quick lift, again"""
    for c in CHOPS + [CHOPS[0] + LOOP]:
        t = b - c
        if -2 <= t < 0:
            s = (t + 2) / 2
            return lerp(UP, DOWN, s * s * (1.6 - 0.6 * s)), s
        if 0 <= t < 1:
            return lerp(DOWN, UP, ease((t - 0.12) / 0.88)), 1 - ease(t)
    return UP, 0


REST = [(-82, 194), (84, 168)]                                               # where the slices end up


def gas(sh, b, n, x, y, wide, up, rate, seed, k=1.0, balls=0.25, size=(16, 46), sway=22):
    """green vapour. rate = how many times each puff lives during the film (whole number, so the loop closes)"""
    for i in range(n):
        g = R(seed + i)
        u = (b * rate / LOOP + g.random()) % 1
        px_, py = x + g.normal(0, wide) * (0.6 + u) + sway * math.sin(u * 5 + i), y - up * u
        fade = math.sin(math.pi * min(1, u * 4) / 2) * (1 - u) ** 0.5 * k
        r = int(g.uniform(*size) * (0.5 + u) * fade)
        if i % 3 == 0 and size[1] > 45:
            r3 = int(r * 2.3) // 4 * 4
            if r3 > 7:
                sh.sprite(dot('cloud', r3), px_, py)
        elif r > 3:
            sh.sprite(dot('gas', r), px_, py)
        if i < n * balls:
            r = int(g.uniform(4, 10) * fade + 0.5)
            if r > 1:
                sh.sprite(dot('lime', r), px_ + 9 * math.sin(i + b), py - 6)


def spray(sh, b, c, n=46, far=1.0, seed=100):
    """juice jumping off the cut while the blade goes through"""
    for i in range(n):
        g = R(seed + i)
        u = (b - (c - 1.2 + 1.2 * g.random() ** 0.8) if far <= 1 else b - c + 0.3 - 0.4 * g.random()) / (1.3 if far <= 1 else g.uniform(0.7, 1.5))
        if 0 < u < 1:
            x0 = g.uniform(-1, 1) * 22
            an, sp = g.uniform(-2.8, -0.34), g.uniform(26, 74) * far
            r = int(g.uniform(3, 8) * (1 + 0.5 * (far > 1)) * (1 - u) ** 0.5 + 0.5)
            if r > 1:
                sh.sprite(dot('juice' if i % 4 else 'lime', r), 2 + x0 + sp * u * math.cos(an), 97 + 0.02 * x0 * x0 + sp * u * math.sin(an) + 62 * u * u * far)


@lru_cache(None)
def table_():
    """the table once more: it hides him from the waist down"""
    k = far_kitchen()
    return k.crop((0, (760 + 62) * 3, k.width, k.height))


@lru_cache(None)
def light_():
    """the cutting board seen from very near"""
    k = np.asarray(kitchen().crop((0, (760 + 62) * 3, kitchen().width, (760 + 255) * 3)), float)
    k = np.clip(k * 0.62 + np.array([236, 190, 128.0]) * 0.46, 0, 255).astype(np.uint8)
    X, Y = np.arange(k.shape[1]) // 3 - 300, 62 + np.arange(k.shape[0]) // 3
    on = Y[:, None] > 62.5 + 0.00012 * X[None, :] ** 2                        # its back edge is slightly curved
    return Image.fromarray(np.dstack([k, on.astype(np.uint8) * 255]))


@lru_cache(None)
def part_(name, *a):
    A = getattr(B, name)(*a)
    A = A[0] if isinstance(A, tuple) else A
    return big(A.image()), A.x0, A.y0


@lru_cache(90)
def head_(how, mark):
    A = B.head(*how, mark=mark)
    return big(A.image()), A.x0, A.y0


@lru_cache(90)
def limb_(right, ky, kx):
    """an arm and its hand, made for each other. The arm on the picture's right holds the onion, the left one cuts.
    Returns (sleeve, hand): the sleeve is drawn first, the hand comes out of it"""
    H, at = B.holding() if right else B.fist()
    dx, dy = (0, 0) if right else (kx, ky)
    h = np.array(at['wrist'], float) + (dx, dy, 0)
    e = np.array((90, 30, 4) if right else (-92 - 0.10 * (118 - ky), 28 + 0.40 * (ky - 66), 4), float)
    w = np.array((h[0], h[1], 22), float)
    d = w - e
    d = d / np.linalg.norm(d)
    if right:                                                                # the cuff looks half along the arm, half along the hand
        k = np.array(at['middle-finger-phalanx-proximal'], float) - np.array(at['wrist'], float)
    else:
        k = np.array([0.55, 0.45, 0.70])
    d = d + k / np.linalg.norm(k)
    w = w + d / np.linalg.norm(d) * 2.0
    d = tuple(float(q) for q in d)
    w = tuple(float(q) for q in w)
    A = B.sleeve(1 if right else -1, tuple(float(q) for q in e), w, d, (26, -40, 134, 96) if right else (-160, -44, -10, 140))
    G = B.inside(H, dx, dy, w, d)
    return (big(A.image()), A.x0, A.y0), (big(G.image()), G.x0 + dx, G.y0 + dy)


@lru_cache(None)
def slab(seed, q):
    """one slice, r = 23. q = 0: standing, cut face to us; 12: lying on the board. In between it tips over towards us"""
    A = px.Art(-36, -34, 36, 34)
    X, Y = A.grid()
    th = math.radians(115) * q / 12
    ry, sn, cs = max(1.2, 22.5 * abs(math.cos(th))), math.sin(th), math.cos(th)
    sg = 1 if th > math.pi / 2 else -1
    for d in np.arange(5, 0, -0.5):                                          # the skin round the edge
        r = np.hypot((X - d * max(0, cs)) / 24, (Y - sg * d * max(sn, 0.45 * (1 - q / 12))) / ry)
        A.blend(full(A), r < 1, px.tone(np.clip(0.50 - Y / 95 * max(0, cs) - 0.22 * X / 24 * sn, 0, 0.99), PURP))
    g = R(900 + seed)
    a = np.arctan2(Y / ry, X / 24)
    r = np.hypot(X / 24, Y / ry) * (1 + 0.022 * np.sin(2 * a + g.uniform(0, 6)))
    hx, hy, tl = g.uniform(-0.10, 0.12), g.uniform(-0.12, 0.10), g.uniform(0, 3)
    U, W = (X / 24 + hx) * math.cos(tl) + (Y / ry + hy) * math.sin(tl), -(X / 24 + hx) * math.sin(tl) + (Y / ry + hy) * math.cos(tl)
    k = np.clip((r - 0.15) / 0.55, 0, 1)
    rr = np.hypot(U * 0.82, W * 1.28) * (1 - k) + r * k
    A.blend(full(A), r < 1, px.tone(np.clip(0.82 - 0.14 * (Y / ry + X / 24) * 0.6, 0, 0.99), FLESH))
    for e in np.array([0.14, 0.34, 0.55, 0.76]) + g.uniform(-0.03, 0.03, 4):
        A.blend(full(A), (np.abs(rr - e) < 0.028 + 0.016 * (q / 12)) & (r < 1), (200, 84, 166)), A.blend(full(A), (rr < e - 0.03) & (rr > e - 0.085) & (r < 1), (240, 190, 228))
    A.blend(full(A), (r < 1) & (r > 0.92), px.tone(np.clip(0.52 - Y / 80, 0, 0.99), PURP))
    A.outline(INK)
    return big(A.image())


@lru_cache(None)
def rump():
    """the rest of the onion behind the blade"""
    A = px.Art(-32, -30, 32, 30)
    X, Y = A.grid()
    q = (X / 25) ** 2 + (Y / 23.5) ** 2
    A.relief(20 * np.sqrt(np.clip(1 - q, 0, 1)), q < 1, PURP, dv=0.07 * (np.sin(np.arctan2(Y + 6, X - 8) * 16) > 0.5), spec=0.5, gloss=20)
    A.outline(INK)
    return big(A.image())


def sign(t, up=None, snap=None, down=None):
    """his hair: a mop (100), sucked up into a ? within 0.8 beats, snaps to a !, falls back. None = stays bald with ? from the start"""
    u = 1.0 if up is None else ease((t - up) / 0.80)
    if down is not None:
        u *= 1 - ease((t - down) / 0.6)
    if u < 0.999:
        return 100 + int(round(20 * u))
    return int(round(8 * clamp((t - snap) / 0.16))) if snap is not None else 0


def ring_(t, t0, d=2.4, f=1.5):
    """something soft that has been hit at t0"""
    u = t - t0
    return math.exp(-d * u) * math.sin(2 * math.pi * f * u) if u > 0 else 0.0


def act(t, *rows):
    """acting. rows = (beat, mood, yaw, pitch, roll, open, look x, look y, water, red): what holds from that beat on. Turns take a third of a beat, a change of mood hides in a blink"""
    i = max([k for k, q in enumerate(rows) if t >= q[0]] or [0])
    now, old = rows[i], rows[max(0, i - 1)]
    k = ease((t - now[0]) / 0.40) if i else 1
    v = [lerp(a, b, k) for a, b in zip(old[2:], now[2:])]
    mood = now[1] if t > now[0] + 0.10 or not i else old[1]
    shut = math.exp(-((t - now[0] - 0.10) / 0.07) ** 2) if i and now[1] != old[1] and 'bawl' not in (now[1], old[1]) else 0
    shut = max(shut, math.exp(-(((t + (0.7 if t < 87 else 2.2)) % 3.5 - 1.75) / 0.06) ** 2) * 0.95)
    v[3] *= 1 - 0.92 * shut
    return [mood] + [int(round(q)) for q in v]


PLACE = [(-62, 142), (57, 144)]                                              # where slices lie on the board


def kid(sh, t, p, how, mark=100, front=0, sawing=True, dull=1, nod=0.0, shake=0.0, lying=((3, 0), (4, 1)), falling=()):
    """him at work. p = blade 0 above, 1 through; sawing: the blade is behind the front slice. lying = (which slice, place); falling = fall(...)"""
    put_ = lambda q, x=0.0, y=0.0: sh.put(q[0], q[1] + x, q[2] + y)
    br = 1.0 * math.sin(t * math.pi / 2)
    ky, kx = lerp(64, 118, p), -56 + lerp(-55, -25, ease(p / 0.42))
    put_(part_('torso'), shake * 0.4, br + 0.2 * nod)
    put_(head_(tuple(how), mark), B.H0[0] + shake, B.H0[1] + br * 1.5 + nod)
    sh.put(table_(), -300, 62)
    put_(part_('board'))
    sh.sprite(rump(), 17, 105)
    arm, hand = limb_(True, 0, 0)
    put_(arm, shake * 0.3, br * 0.4), put_(hand, shake * 0.3, br * 0.4)
    iy, ix = int(round(ky)), int(round(kx))

    def blade():                                                             # arm, knife, hand: the fist closes round the handle and comes out of its sleeve
        arm, hand = limb_(False, iy, ix)
        put_(arm, kx - ix, ky - iy), put_(part_('knife', dull), kx, ky), put_(hand, kx - ix, ky - iy)
    if sawing:
        blade()
    for n, (which, where) in enumerate(lying):
        sh.sprite(slab(which, 12), PLACE[where][0], PLACE[where][1])
    sh.sprite(slab(front, 0), 2, 116)
    if not sawing:
        blade()
    for q, which, x, y in falling:
        sh.sprite(slab(which, q), x, y)


def fall(v, which, where, spread=0.0, pile=1):
    """a slice that was cut v ago: tips over towards us and lands"""
    k = clamp(v / 0.95)
    q = int(round(12 * (0.5 * k ** 3 + 0.5 * ease(k))))
    go = eout((v - 0.35) / 0.8)
    ry = max(1.2, 22.5 * abs(math.cos(math.radians(115) * q / 12)))
    hop = 4 * math.sin(math.pi * clamp((v - 1.0) / 0.35)) * (1.0 < v < 1.35)
    x, y = PLACE[where]
    return q, which, lerp(2, x + 4 + spread, go), lerp(138.5 - ry, y - 5.5 * pile, go) - hop


def weep(sh, t, t0, how, rate=0.55, nod=0.0, big_=1.0):
    """tears run down both cheeks and fall"""
    yaw, pitch, roll = how[1:4]
    n = int((t - t0) / rate) + 1
    for i in range(max(0, n - 7), n):
        u = (t - t0 - i * rate) / 1.5
        if not 0 <= u < 1.5:
            continue
        s = 1 if i % 2 else -1
        g = R(640 + i)
        a, m, b = K.spot(s * 31, 24, 60, yaw, pitch, roll), K.spot(s * (42 + g.uniform(-3, 4)), 46, 50, yaw, pitch, roll), K.spot(s * (36 + g.uniform(-3, 4)), 66, 42, yaw, pitch, roll)
        k = clamp(u / 0.8) ** 1.4
        p = (1 - k) ** 2 * a + 2 * k * (1 - k) * m + k * k * b
        dy = 230 * max(0, u - 0.8) ** 2
        for j in range(5):                                                   # the wet line behind it
            q = max(0, k - 0.10 * (j + 1))
            w = (1 - q) ** 2 * a + 2 * q * (1 - q) * m + q * q * b
            if u < 0.8:
                sh.sprite(dot('wet', 7), w[0], w[1] + nod)
        sh.sprite(dot('tear', int((9 + 3 * (i % 3 == 0)) * big_ * min(1, u * 6 + 0.4))), p[0], p[1] + nod + dy)


def fumes(sh, t, rate, seed, k, wide=36, up=380):
    """most of it rises behind the person: the face must stay readable"""
    gas(sh, t, 150, 4, 92, wide, up, rate, seed, k, 0.16, (22, 62), 30)


def room(cx, cy, z):
    sh = Shot(cx, cy, z, (8, 20, 38))
    sh.put(far_kitchen(), -300, -760)
    sh.glow(-150, -400, 260, (255, 176, 100), 0.22)
    return sh


def outside(b, cx, cy, z, haze=0.0, t=0.0):
    """the kitchen at story beat b: 0..6 cutting, 40..44 cutting while the gas climbs, 60..65 in tears, 70..72 back to the start"""
    sh = room(cx, cy, z)
    fumes(sh, b, 12, 7000, max(haze, 0.55 * seg(b, 0.5, 1.6) if b < 20 else 0))
    p, s = blade_y(b)
    c = next((c for c in CHOPS + [CHOPS[0] + LOOP] if -2 <= b - c < 1), None)
    saw = c is not None and b < c
    nod = 3.5 * max([math.exp(-(b - q) * 3.0) * (b >= q) for q in CHOPS] + [0])
    shake, lying = 0.0, ((3, 0), (4, 1))
    if b < 6:
        how = act(b, (-9, 'calm', -2, 13, 0, 10, 0, 9, 0, 0), (1.35, 'oh', 1, 1, 0, 11, 0, -6, 0, 1), (2.45, 'sting', 3, 6, 3, 9, -1, 4, 2, 3), (3.0, 'bawl', -3, 0, -4, 10, 0, 0, 3, 5), (4.35, 'ask', 0, -2, 4, 11, 0, 0, 4, 5))
        mark = sign(b, 1.45)
        how[3] += int(round(6 * ring_(b, 2.2)))
        nod += 6 * ring_(b, 2.2)
        shake = 1.6 * math.sin(b * 16) * seg(b, 3.05, 3.3) * (1 - seg(b, 4.1, 4.4))
    elif b < 50:                                                             # unaware, then it reaches him
        p, saw = lerp(0.12, 0.75, (b - 40) / 4), True
        how = act(b, (0, 'calm', -2, 13, 0, 10, 0, 9, 0, 0), (41.75, 'oh', 1, 1, 0, 11, 0, -5, 0, 1))
        mark = 100
        nod += 4 * ring_(b, 41.9)
    elif b < 69.9:
        p, saw = 0.0, True                                                    # he has given up: the knife is in the air
        how = act(b, (0, 'bawl', 0, -2, 0, 10, 0, 0, 3, 5), (61.7, 'cry', 2, 4, 4, 10, 0, 6, 4, 5), (63.3, 'cross', -3, 11, -3, 10, 0, 9, 3, 4))
        mark = 0
        shake = 1.8 * math.sin(b * 16) * (1 - seg(b, 61.2, 61.7))
    else:                                                                    # the trick has worked: the hair comes down, on he goes
        how = act(t, (0, 'grin', 0, -3, 0, 10, 0, 0, 0, 0), (94.35, 'calm', 0, 4, 0, 10, 0, 3, 0, 0), (95.2, 'calm', -2, 13, 0, 10, 0, 9, 0, 0))
        mark = sign(t, -9, -9, 94.15)
        nod += 6 * ring_(t, 94.7)
    kid(sh, b, p, how, mark, 0 if b < 1 or b > 39 else 1 if b < 4 else 2, saw, 0 if b > 69.9 else 1, nod, shake, lying,
        [fall(b - q, k, k) for k, q in enumerate(CHOPS) if 0 <= b - q < 8 or 59 < b < 69.9])      # what he cut at the start is still there
    if 2.7 < b < 6:
        weep(sh, b, 2.75, how, 0.36, nod)
    elif 59 < b < 69.9:
        weep(sh, b, 57, how, 0.36 if b < 63 else 0.8, nod)
    for q in CHOPS + [CHOPS[0] + LOOP]:
        if -1.4 < b - q < 1.6:
            spray(sh, b, q)
    k = 0.9 * seg(b, 0.6, 1.4) if b < 20 else 0 if b > 69.9 else 1
    if k > 0:
        gas(sh, b, 16, 2, 60, 26, 215, 12, 700, k, 0.5, (10, 28))             # a few wisps in front of him: these reach his face
    return sh


@lru_cache(4)
def behind(how):
    """him behind the onion, seen from the board: large and out of focus. In the units of the near scene, 4.5 times his own"""
    sh = room(2, 80, 1.5)
    put_ = lambda q, x=0.0, y=0.0: sh.put(q[0], q[1] + x, q[2] + y)
    put_(part_('torso')), put_(head_(how, 0), B.H0[0], B.H0[1])
    arm, hand = limb_(True, 0, 0)
    put_(arm), put_(hand)
    arm, hand = limb_(False, 78, -84)
    put_(arm), put_(part_('knife', 1), -84, 78), put_(hand)
    im = sh.finish().filter(ImageFilter.GaussianBlur(9))
    return im.resize((int(im.width * 3), int(im.height * 3)), Image.BILINEAR)


@lru_cache(None)
def mirrored(what):
    return (body_() if what == 'body' else face(104, 100, 13, 0)).transpose(Image.FLIP_LEFT_RIGHT)


def macro(b, cx, cy, z, haze):
    """down on the board, as large as a caterpillar sees it"""
    sh = Shot(cx, cy, z, (8, 20, 38))
    k = behind(('cry', 0, 6, 0, 10, 0, 8, 4, 5))
    sh.put(k, 1 - k.width / 6 + 0.6 * math.sin(b * 1.5), 143 - k.height / 6 + 0.8 * math.sin(b * math.pi / 2))
    sh.put(light_(), -300, 62)
    gas(sh, b, 120, 4, -46, 46, 330, 12, 7000, haze, 0.2, (24, 60), 30)
    sh.sprite(mirrored('body'), 38, -13)
    for (x, yy), i in zip(REST, (3, 4)):
        sh.sprite(slice_(96, i), x, yy)
    sh.sprite(mirrored('face'), 1, 4)
    return sh


# ================================================ 2. the cells ================================================
CX0, CY0, CX1, CY1 = -270, -230, 270, 400
SURF, TIP = -178, 74                                                         # the skin of the layer, and how deep the edge finally gets


def skin_y(x):
    return SURF + 3.5 * np.sin(x * 0.045 + 0.4) + 1.6 * np.sin(x * 0.11 + 2)


@lru_cache(None)
def blob(r, turn):
    """a clear pink drop: bright rim, see-through middle, one glint"""
    A = px.Art(-r * 1.6 - 3, -r * 1.6 - 3, r * 1.6 + 3, r * 1.6 + 3)
    X, Y = A.grid()
    t = turn * math.pi / 6
    U, V = X * math.cos(t) + Y * math.sin(t), -X * math.sin(t) + Y * math.cos(t)
    q = np.hypot(U / (r * 1.4), V / (r * 0.92 * np.clip(1 - 0.28 * U / (r * 1.4), 0.4, 1.4)))
    m = q < 1
    lam = np.clip((X * 0.46 + Y * 0.66) / (r * 1.3), -1, 1)
    A.blend(full(A), m, px.tone(0.52 + 0.36 * lam, px.ramp((232, 112, 196), 8, sh=(110, 22, 122), hi=(255, 236, 250))), (np.where(q > 1 - 2.0 / r, 240, 150)).astype(int))
    if r > 3:
        A.ball(-r * 0.40, -r * 0.46, max(1, r * 0.26), max(1, r * 0.18), px.ramp((255, 255, 255), 3), rot=-0.6)
    A.outline((86, 14, 92))
    return big(A.image())


def tissue_():
    """the outer layer of an onion, cut through: living cells under a thin skin. The moving dots are added later"""
    A = px.Art(CX0, CY0, CX1, CY1)
    X, Y = A.grid()
    g = R(14)
    cw, ch = 64, 94
    seeds = []
    for c, x in enumerate(np.arange(-5 * cw, 5.1 * cw, cw)):
        for r, y in enumerate(np.arange(SURF + 46, CY1 + ch, ch)):
            jx, jy = (g.uniform(-7, 7), g.uniform(-13, 13)) if (abs(x) > 1 or r > 0) else (0, 0)
            seeds.append((x + jx, y + (ch * 0.42 if c % 2 == 0 and r > 0 else 0) + jy * (r > 0) + g.uniform(-3, 3) * (r == 0)))
    live = len(seeds)
    seeds += [(x, 2 * float(skin_y(np.array(x))) - y) for x, y in seeds if y < SURF + 130]          # mirrored seeds above the skin: the first row ends exactly at it
    seeds = np.array(seeds)
    idx, d1, d2, dx, dy = px.voronoi(A.w, A.h, seeds - (CX0, CY0), 0.82, 1.22)
    e = px.soften(px.soften((d2 - d1) * 0.5, 1), 1)
    air = idx >= live
    var = g.uniform(-1, 1, len(seeds))[idx]
    wall, rim = e < 3.0, (e >= 3.0) & (e < 10.5)
    H = px.soften(px.soften(26 * (1 - np.exp(-np.clip(e - 9.0, 0, None) / 8.5)), 3), 3)
    n = px.vnoise(A.w, A.h, 22, 8)
    bags = [px.ramp((176, 56, 158), 11, sh=(50, 10, 84), hi=(255, 196, 234)), px.ramp((146, 62, 186), 11, sh=(40, 14, 92), hi=(236, 200, 255))]
    A.relief(H, np.ones(e.shape, bool), bags, dv=0.05 * var + 0.10 * (n - 0.5) + 0.12 * np.clip(dy / 50, -1, 1), which=(var > 0.1).astype(int), amb=0.24, dif=0.60, spec=0.42, gloss=30)
    cyt = px.ramp((244, 156, 150), 8, sh=(130, 36, 92), hi=(255, 236, 210))
    A.blend(full(A), rim, px.tone(0.52 - 0.012 * (dx * 0.5 + dy * 0.6) + 0.10 * (n - 0.5) - 0.10 * (e > 9.2), cyt))
    A.blend(full(A), wall, px.tone(0.80 - 0.11 * e + 0.10 * (n - 0.5), px.ramp((244, 206, 226), 8, sh=(140, 50, 120), hi=(255, 255, 250))))
    A.blend(full(A), e < 0.8, (150, 60, 128))
    A.blend(full(A), (e > 9.4) & (e < 10.6), (255, 200, 226))
    # the outside of the layer: a waxy skin
    s = Y - skin_y(X)
    A.blend(full(A), (s >= -1) & (s < 7), px.tone(0.92 - 0.10 * s + 0.16 * (n - 0.5), px.ramp((226, 120, 176), 8, sh=(110, 20, 100), hi=(255, 246, 250))))
    A.blend(full(A), (s >= 7) & (s < 8.2), (134, 32, 108))
    paths = np.zeros((live, 40, 2))
    for c in range(live):
        for k in range(40):
            a = k * math.pi / 20
            for q, lim in enumerate((6.8, 13.5)):
                t = np.arange(4, 75.0)
                xx, yy = (seeds[c, 0] - CX0 + t * math.cos(a)).astype(int), (seeds[c, 1] - CY0 + t * math.sin(a)).astype(int)
                ok = (xx >= 0) & (xx < A.w) & (yy >= 0) & (yy < A.h)
                ok[ok] = (e[yy[ok], xx[ok]] > lim) & (idx[yy[ok], xx[ok]] == c)
                paths[c, k, q] = t[np.argmin(ok)] if not ok.all() else 60
    for q in range(2):                                                       # soften the outlines so dots glide round corners
        paths[:, :, q] = (np.roll(paths[:, :, q], 1, 1) + 2 * paths[:, :, q] + np.roll(paths[:, :, q], -1, 1)) / 4
    for c in range(live):                                                    # one nucleus each, pressed against the wall
        k = int(g.integers(40))
        a, r = k * math.pi / 20, paths[c, k, 0] - 1
        x, y = seeds[c, 0] + r * math.cos(a), seeds[c, 1] + r * math.sin(a)
        if c == FOCUS:
            continue
        A.ball(x, y, 6.6, 6.2, px.ramp((120, 60, 150), 7, sh=(40, 10, 70), hi=(255, 200, 250)))
        A.ball(x + 1, y + 1, 2.2, 2.0, px.ramp((230, 130, 200), 4))
    A.a[s < -1] = 0
    np.savez(os.path.join(HERE, 'cache_onion_paths.npz'), seeds=seeds[:live], paths=paths)
    return A.image()


THUDS = [11, 13, 15, 17]                                                      # blows from above, felt inside the cells; the score plays them
FOCUS = 5 * 7                                                                # the cell in the middle of the first row (set right below)


@lru_cache(None)
def tissue():
    im = np.asarray(saved('tissue', tissue_).convert('RGBA'))
    d = np.load(os.path.join(HERE, 'cache_onion_paths.npz'))
    return im, d['seeds'], d['paths']


@lru_cache(None)
def swarm():
    """where every dot lives: cell, phase, speed; the ingredient circles in the rim, the enzyme drifts in the bag"""
    _, seeds, paths = tissue()
    f = int(np.argmin(np.hypot(seeds[:, 0], seeds[:, 1] - SURF - 46)))
    G, B = [], []
    for c in range(len(seeds)):
        g = R(900 + c)
        n, m = (15, 11) if c == f else (8, 6)
        w = g.choice([-1, 1]) * g.uniform(0.10, 0.17)
        off = g.random()
        G += [(c, (off + (i + g.uniform(-0.25, 0.25)) / n) * 40, w * 40 / 6.283) for i in range(n)]
        B += [(c, (i + g.uniform(-0.3, 0.3)) / m * 40 * 1.62, math.sqrt((i + 0.5) / m) * 0.92, g.uniform(0, 6.28)) for i in range(m)]
    return np.array(G), np.array(B)


def gash(y, tip):
    """half the width of the wound at height y"""
    d = np.clip(tip - np.asarray(y, float), 0, None)
    return 10.5 * (d / 10) ** 0.62 * (d > 0)


@lru_cache(None)
def rag():
    return px.vnoise(8, 700, 19, 61, 2)[:, 3], px.vnoise(8, 700, 16, 62, 2)[:, 3]


def ragged(X, Y, tip):
    """half the width of the wound with its torn edge; the same for the hole and the juice in it"""
    y = np.clip(Y[:, 0] - CY0, 0, 699).astype(int)
    n = np.where(X < 0, rag()[0][y][:, None], rag()[1][y][:, None])
    return gash(Y, tip + 12) * (1.10 + 0.50 * (n - 0.5)) + 3 * (Y < tip + 12), n


DX, DY = 150.0, 58.0                                                          # how far "one deep" is to the right and up: the scene is seen at an angle


def steel_v(d):
    """half the thickness of the blade, d above its edge"""
    d = np.asarray(d, float)
    return np.where(d < 44, d * 0.19, 8.4 + (d - 44) * 0.022)


@lru_cache(None)
def blade_():
    """a kitchen knife seen from the front at an angle; its edge starts at (0, 0) and runs away to the right. Broad polished side, ground edge, thin front"""
    A = px.Art(-26, -900, 460, 3)
    X, Y = A.grid()
    w = steel_v(np.clip(-Y, 0, None))
    front = (np.abs(X) < w) & (Y < 0)
    back_ = np.clip(X - w, 0, None)
    e = -(Y + back_ * DY / DX)                                                # height above the edge, at that depth
    side = (X >= w) & (e > 0)
    n = px.vnoise(1400, A.w, 5, 4, 2, sy=1)
    brush = px.vnoise(A.w, 1400, 90, 8, 3, sy=0.03)[np.clip(e.astype(int), 0, 1399), np.arange(A.w)[None, :].repeat(A.h, 0)]      # polishing marks run along the blade
    u = X + e * 0.42                                                          # reflections lean across it
    v = 0.46 + 0.07 * (brush - 0.5) - 0.0005 * back_
    for c_, wd, k in ((40, 15, 0.27), (72, 6, 0.20), (190, 32, 0.28), (258, 8, 0.18), (370, 30, 0.24), (520, 40, 0.22)):
        v = v + k * np.exp(-((u - c_) / wd) ** 2)
    v = v - 0.08 * np.exp(-((u - 130) / 30) ** 2)
    bev = e < 34
    v = np.where(bev, 0.66 + 0.16 * np.sin(u * 0.045) + 0.10 * (e < 9), v)
    v = np.where(np.abs(e - 34) < 1.2, 0.26, v)
    v = np.where((e > 35.2) & (e < 37.4), 0.92, v)
    v = np.where(e < 2.4, 1.0, v)
    c = px.tone(v, STEEL).astype(float)
    pk = (np.exp(-((e - 70) / 70) ** 2) * (0.15 + 0.10 * np.sin(u * 0.06)))[..., None]     # the onion mirrored in it
    c = c * (1 - pk) + np.array([206, 78, 176.0]) * pk
    A.blend(full(A), side, np.clip(c, 0, 255))
    vf = 0.34 - 0.13 * np.clip(X / np.maximum(w, 1), -1, 1)
    A.blend(full(A), front, px.tone(vf, STEEL))
    A.blend(full(A), front & (X > w - 1.5), (246, 250, 255))
    A.outline((24, 14, 54))
    return A, front


@lru_cache(None)
def blade_pics():
    A, front = blade_()
    im = np.asarray(A.image())
    f = im.copy()
    grow = front.copy()
    grow[:, :-1] |= front[:, 1:]
    f[..., 3] = np.where(grow, f[..., 3], 0)
    return big(Image.fromarray(im)), big(Image.fromarray(f)), im


def rind(sh, b, tip, line, wide, cx, z):
    """the outside of the onion running away from us, in front of and behind the blade. line(x) = height of the surface, wide = half the opening (0 = whole)"""
    x0, x1 = int(cx - 186 / z) - 2, int(cx + 186 / z) + 3
    A = px.Art(x0, SURF - DY - 26, x1, SURF + 66)
    X, Y = A.grid()
    xs = X[0]
    near, solid = np.full(X.shape, 9.0), np.full(X.shape, 9.0)
    N = 58
    for k in range(N, -1, -1):
        d = k / N
        q = xs - DX * d
        h = line(q) - DY * d + 9 * d * d                                      # it curves away at the back
        on = Y >= h[None, :]
        solid = np.where(on, d, solid)
        if wide > 0:
            on = on & (np.abs(q) > wide * (1 + 0.16 * np.sin(k * 0.9) + 0.10 * np.sin(k * 2.3)))[None, :]
        near = np.where(on, d, near)
    q = X - DX * near
    n = px.vnoise(700, 80, 9, 41, 2, sy=5)[np.clip((near * 58).astype(int), 0, 79), np.clip((q + 350).astype(int), 0, 699)]
    slope = np.gradient(line(np.arange(-420, 420.0)))[np.clip((q + 420).astype(int), 0, 839)]
    v = 0.74 - 0.34 * near + 0.16 * (n - 0.5) - 0.42 * slope + 0.05 * np.sin(q * 0.42 + 2 * n)
    pal = px.ramp((214, 92, 164), 10, sh=(70, 12, 92), hi=(255, 236, 246))
    w = steel_v(np.clip(tip - Y, 0, None))
    dep = (X - w) / DX                                                        # how deep the blade is at this pixel
    steel = (Y < tip) & (X > -w) & ((X < w) | (Y + (X - w) * DY / DX < tip))
    shown = steel & (np.maximum(dep, 0) < near)
    A.blend(full(A), (near < 2) & ~shown, px.tone(v, pal))
    lip = (near < 2) & ~shown & (wide > 0) & (np.abs(np.abs(q) - wide * (1 + 0.16 * np.sin(near * 52.2) + 0.10 * np.sin(near * 133.4))) < 3.2)
    A.blend(full(A), lip, (244, 168, 210))
    touch = (near < 2) & ~shown & (q > 0) & (q < 7) & (tip > SURF - 3) & (wide == 0)
    A.blend(full(A), touch, (120, 26, 104))
    A.blend(full(A), (near > 2) & (solid < 2) & ~shown, px.tone(0.20 - 0.10 * solid, px.ramp((150, 38, 128), 9, sh=(26, 6, 48))))
    sh.art(A)


@lru_cache(None)
def air_():
    """what is above the onion, far out of focus"""
    im = kitchen().resize((600, 1200), Image.BILINEAR).crop((0, 220, 600, 920)).filter(ImageFilter.GaussianBlur(20))
    a = np.asarray(im, float) * np.array([0.62, 0.50, 0.74]) + np.array([22, 8, 40])
    return big(Image.fromarray((np.floor(np.clip(a, 0, 255) / 3) * 3).astype(np.uint8)))


def torn(sh, tip):
    """the hole itself, with the pale torn walls round it"""
    A = px.Art(-150, SURF - 16, 150, tip + 16)
    X, Y = A.grid()
    w, n = ragged(X, Y, tip)
    top = skin_y(X) - 5
    m = (np.abs(X) < w) & (Y < tip + 12) & (Y > top)
    deep = np.clip(1 - np.abs(X) / np.maximum(w, 1), 0, 1)
    v = 0.12 + 0.42 * np.exp(-((Y - tip) / 70) ** 2) + 0.35 * (1 - deep) ** 3 + 0.04 * np.sin(Y * 0.22 + X * 0.1)
    back_ = tissue()[0]
    yy, xx = np.clip((Y - CY0 + 22).astype(int), 0, back_.shape[0] - 1), np.clip((X * 1.15 - CX0 + 31).astype(int), 0, back_.shape[1] - 1)
    c = px.tone(v, px.ramp((150, 38, 128), 9, sh=(26, 6, 48), hi=(255, 220, 160))) * 0.62 + back_[yy, xx, :3] * np.array([0.26, 0.17, 0.30])
    A.blend(full(A), m, np.clip(c * (0.75 + 0.5 * (1 - deep))[..., None], 0, 255))
    steel = blade_pics()[2]                                                  # on the right we look at the side of the blade, deep in the cut
    jj, ii = np.clip((Y - tip + 900).astype(int), 0, steel.shape[0] - 1), np.clip((X + 26).astype(int), 0, steel.shape[1] - 1)
    px_ = steel[jj, ii]
    A.blend(full(A), m & (X > 0) & (px_[..., 3] > 0), px_[..., :3] * (0.60 - 0.22 * np.clip(X / np.maximum(w, 1), 0, 1))[..., None] + np.array([26, 0, 30]))
    A.blend(full(A), m & (np.abs(X) > w - 3.0), px.tone(0.62 + 0.3 * n, px.ramp((250, 200, 226), 7, sh=(150, 50, 120), hi=(255, 255, 250))))
    A.blend(full(A), m & (Y < top + 4), px.tone(0.80 - 0.10 * (Y - top), px.ramp((226, 120, 176), 8, sh=(110, 20, 100), hi=(255, 246, 250))))
    sh.art(A)


@lru_cache(None)
def swirls():
    return px.vnoise(400, 700, 34, 71, 2), px.vnoise(400, 700, 20, 72, 2)


JUICE, AMBER, LIMES = px.ramp((224, 96, 190), 9, sh=(92, 14, 108), hi=(255, 236, 252)), px.ramp((246, 178, 120), 9, sh=(150, 40, 96), hi=(255, 250, 214)), px.ramp((168, 232, 70), 9, sh=(40, 120, 84), hi=(255, 255, 206))


def pool(sh, b, tip, top, mixed):
    """the juice of all opened cells rising round the blade. mixed 0..1: how much of it has turned green"""
    if top > tip - 4:
        return
    A = px.Art(-140, top - 34, 140, tip + 16)
    X, Y = A.grid()
    w = ragged(X, Y, tip)[0] - 3.0
    d = np.clip(tip - Y, 0, None)
    st = steel_v(d)
    ax = np.abs(X)
    climb = 11 * np.exp(-np.clip(ax - st, 0, 99) / 5) + 11 * np.exp(-np.clip(w - ax, 0, 99) / 6)
    lvl = top + 5.0 * np.sin(X * 0.11 + b * 1.7) + 2.4 * np.sin(X * 0.33 - b * 2.3) - climb
    m = (ax < w) & (ax > st + 0.5) & (Y > lvl) & (Y < tip + 12)
    s1, s2 = swirls()
    yy, xx = (Y - CY0).astype(int) % 700, (X + 200).astype(int)
    sw = 0.5 + 0.5 * np.sin(11 * s1[yy, xx] + 7 * s2[yy, xx] + Y * 0.05 - b * 0.9)
    deep = np.clip((Y - top) / max(1, tip - top), 0, 1)
    k = bloom(X, Y, b, tip) + 9 * (sw - 0.5)
    which = np.where(k > 0, 2, np.where(k > -6, 1, 0))
    v = 0.44 + 0.30 * sw + 0.14 * deep + 0.30 * np.exp(-(k / 5) ** 2) + 0.10 * (k > 0) - 0.16 * np.exp(-np.clip(w - ax, 0, 99) / 3)
    col = np.zeros(X.shape + (3,), np.uint8)
    for q, p in enumerate((JUICE, AMBER, LIMES)):
        col = np.where((which == q)[..., None], px.tone(v, p), col)
    A.blend(full(A), m, col, 238)
    A.blend(full(A), m & (Y < lvl + 2.0), (255, 232, 250))
    A.blend(full(A), m & (Y > lvl + 2.0) & (Y < lvl + 4.2), (244, 150, 214))
    sh.art(A)


def spotlight(sh, k, part, seeds, paths, f):
    """dim everything but one cell"""
    from PIL import ImageDraw
    a = np.arange(40) * math.pi / 20
    M = np.stack([seeds[f, 0] + (paths[f, :, 0] + 5) * np.cos(a), seeds[f, 1] + (paths[f, :, 0] + 5) * np.sin(a)])
    P = M.copy()
    for _ in range(5):
        P = M + np.stack(part(*P))
    m = Image.new('L', sh.im.size, int(150 * k))
    ImageDraw.Draw(m).polygon([(x * S.K - sh.ox, y * S.K - sh.oy) for x, y in P.T], fill=0)
    m = m.resize((m.width // 6, m.height // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.6)).resize(sh.im.size, Image.BILINEAR)
    sh.im.paste(Image.new('RGB', sh.im.size, (34, 8, 62)), (0, 0), m)


def named(kind, mid):
    """the dot of the middle cell that a label should hold on to: the one nearest the top (gold) or the upper middle (blue) at beat mid"""
    _, seeds, paths = tissue()
    f = int(np.argmin(np.hypot(seeds[:, 0], seeds[:, 1] - SURF - 46)))
    sh, _ = inside(mid, 0, SURF + 78, 2.0)
    P, c, nb = sh.dots
    best, bj = 1e9, 0
    for j in range(P.shape[1]):
        if c[j] == f and (j >= nb) == (kind == 'gold'):
            d = math.hypot(P[0, j] - seeds[f, 0], P[1, j] - (SURF + (10 if kind == 'gold' else 32)))
            if d < best:
                best, bj = d, j
    return bj


named = lru_cache(None)(named)


# ---- the moment the two things meet. The score uses the same list
MEET = [28.5, 29.0, 29.25, 29.5, 29.625, 29.75, 29.875] + [30 + 0.045 * i for i in range(30)]
DEEP = [74, 108, 52, 90, 132, 66, 118]


@lru_cache(None)
def meeting(i):
    """where pair i collides: side, height above the edge, place between steel and wall"""
    g = R(7700 + i)
    return (1 if i % 2 else -1), (DEEP[i] if i < len(DEEP) else g.uniform(16, 140 if i < 22 else 200)), g.uniform(0.40, 0.62)


def meet_at(i, tip):
    sg, d, k = meeting(i)
    y = tip - d
    return sg * lerp(steel_(d), float(gash(y, tip + 12)), k), y


def bloom(X, Y, b, tip):
    """> 0 where the juice has turned green: a stain that spreads from every collision"""
    f = np.full(np.shape(X), -99.0)
    for i, t in enumerate(MEET):
        if b > t:
            x, y = meet_at(i, tip)
            rad = (30 if i < 7 else 46) * eout((b - t) / 1.5) + 14 * max(0, b - t)
            f = np.maximum(f, rad - np.hypot(X - x, (Y - y) * 0.85))
    return f


@lru_cache(None)
def ray(k):
    """the burst of a collision, k = 1..10"""
    A = px.Art(-44, -44, 44, 44)
    t = k / 10
    X, Y = A.grid()
    q = np.hypot(X, Y)
    ring = 40 * eout(t)
    w = 4.2 * (1 - t) + 0.6
    A.blend(full(A), np.abs(q - ring) < w, (232, 255, 150), int(235 * (1 - t) ** 0.7))
    A.blend(full(A), np.abs(q - ring) < w * 0.45, (255, 255, 240), int(255 * (1 - t) ** 0.7))
    for j in range(10):
        a = j * 0.628 + 0.2
        r0, r1 = ring * 0.55 + 3, (ring * 0.55 + (16 if j % 2 else 10) * (1 - t) + 3)
        A.tube([(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))], [1.8 * (1 - t) + 0.4, 0.5], px.ramp((255, 240, 150), 3, hi=(255, 255, 255)), amb=0.8)
    return big(A.image())


def collisions(sh, b, tip):
    for i, t in enumerate(MEET):
        u = b - t
        x, y = meet_at(i, tip)
        lead = 1.3 if i < 7 else 0.8
        sg = meeting(i)[0]
        if -lead < u < 0:                                                    # they circle each other, closer and faster
            k = 1 + u / lead
            d = 24 * (1 - k ** 2.6)
            a = 1.2 * i + 5.5 * k * k
            for kind, o in (('gold', 0), ('sky', math.pi)):
                gx, gy = x + d * math.cos(a + o) * 0.55, y + d * math.sin(a + o)
                sh.glow(gx, gy, 16, (255, 190, 70) if kind == 'gold' else (80, 180, 255), 0.55 * k)
                sh.sprite(dot(kind, int(lerp(7, 15 if i < 7 else 12, min(1, k * 2)))), gx, gy)
        elif 0 <= u < 1.4:
            k = eout(u / 1.0)
            sh.glow(x, y, 62 if i < 7 else 44, (150, 230, 60), (0.55 if i < 7 else 0.13) * (1 - u / 1.4) ** 1.5)
            if u < 0.62 and (i < 7 or i % 3 == 0):
                sh.sprite(ray(1 + int(9 * u / 0.62)), x, y)
            for j in range(5):                                               # what is left shoots off as green
                a = -math.pi / 2 + (j - 2) * 0.62 + 0.3 * math.sin(i)
                d = (30 + 6 * (j % 3)) * k
                sh.sprite(dot('lime', max(2, int((13 if j == 2 else 9) * (1 - 0.6 * u / 1.4)))), x + d * math.cos(a) * 0.5, y + d * math.sin(a) - 14 * u)


def erupt(sh, b, tip):
    """30: the green goes over the top"""
    u = b - 30
    if u < 0:
        return
    st = steel_(max(0, tip - SURF))
    for i in range(230):
        g = R(8800 + i)
        t0 = 0.05 + 1.9 * g.random() ** 1.6
        v = (u - t0) / g.uniform(1.6, 2.8)
        if 0 < v < 1:
            sg = 1 if i % 2 else -1
            an = sg * abs(g.normal(0.10, 0.26))
            d = g.uniform(150, 430) * (1 - math.exp(-2.8 * v)) / 0.94
            x, y = sg * g.uniform(st + 2, st + 24) + d * math.sin(an), SURF + 16 - d * math.cos(an) + 60 * v * v
            if i % 5 < 2:
                sh.sprite(dot('cloud', int(g.uniform(36, 92) * (0.45 + v) * (1 - v) ** 0.5) // 4 * 4 + 8), x, y)
            else:
                rr = int(g.uniform(5, 15) * (1 - v) ** 0.4)
                if rr > 1:
                    sh.sprite(dot('lime', rr), x, y)


def inside(b, cx, cy, z):
    """the layer of cells at beat b (18..32 matter): calm, pressed by the blade, torn open"""
    sh = Shot(cx, cy, z, (40, 10, 60))
    sh.put(air_(), -300 + cx * 0.6, -520 + (cy + 100) * 0.6)
    T, seeds, paths = tissue()
    burst = b >= 24
    u = b - 24
    if burst:
        tip = lerp(SURF + 46, TIP - 12, eout(u / 1.6)) + 12 * ease(u / 8)
        dent = 46 * math.exp(-u * 3.0) * math.cos(u * 5)
    else:
        press = ease((b - 19.8) / 1.2) * 0.45 + 0.55 * ease((b - 21) / 2.7)
        tip = lerp(SURF - 165, SURF, ease((b - 17.8) / 2.1)) + 46 * press
        dent = 46 * press
    shiver = 0.7 * math.sin(b * 41) * seg(b, 21.5, 23.8) * (not burst)
    ring = (5.0 * math.exp(-u * 0.9) + 5.0 * math.exp(-(u - 6) * 1.3) * clamp((u - 6) / 0.12) * (u > 6)) if burst else 0

    def part(X, Y):
        dx, dy = np.zeros_like(X), np.zeros_like(X)
        q = np.exp(-(X / 50) ** 2) * np.exp(-np.clip(Y - SURF - dent, 0, None) / 85)
        dy = dy + dent * q
        dx = dx + shiver * q - 0.10 * dent * (X / 50) * np.exp(-(X / 60) ** 2) * np.exp(-((Y - SURF - 70) / 60) ** 2) * -1.6       # squeezed cells bulge sideways
        if burst:
            w = gash(Y, tip + 12)
            f = np.exp(-np.clip(np.abs(X) - w, 0, None) / 74)
            dx = dx + np.sign(X) * w * f
            dy = dy + 12 * np.exp(-((X / 46) ** 2) - np.clip(Y - tip, 0, None) / 42) * (Y > tip - 20) - 10 * f * np.clip((tip - Y) / 40, 0, 1)
            r = np.hypot(X, (Y - tip + 60) * 0.7)
            wave = ring * np.sin(r * 0.06 - (u if u < 6 else u - 6) * 9) * np.exp(-r / 170)              # the shock running through its neighbours
            dx, dy = dx + wave * X / (r + 20), dy + wave * (Y - tip) / (r + 20)
        breathe = 0.8 * np.sin(b * math.pi / 2 + X * 0.02 + Y * 0.013)
        return dx + breathe, dy + 0.6 * breathe
    if b > 17.7:
        full_, front_, _ = blade_pics()
        sh.put(full_, -26, -900 + tip)

    def line(x):
        """the skin as it is now: pushed in by the blade, or lifted at the lips of the cut"""
        x = np.asarray(x, float)
        y = skin_y(x) + 0.5 * np.sin(b * math.pi / 2 + x * 0.02)
        if burst:
            w = float(gash(SURF, tip + 12))
            return y + dent * np.exp(-(x / 50) ** 2) - 10 * min(1, u * 5) * np.exp(-np.clip(np.abs(x) - w, 0, None) / 74) * clamp((tip - SURF) / 40)
        return y + dent * np.exp(-(x / 50) ** 2)
    rind(sh, b, tip if b > 17.7 else -9999, line, float(gash(SURF, tip + 12)) if burst else 0, cx, z)
    sh.warp(T, CX0, CY0, part, step=6)
    # ---- the dots, carried along by the same movement
    G, B = swarm()
    c = G[:, 0].astype(int)
    k = (G[:, 1] + G[:, 2] * b) % 40
    i0, fr = k.astype(int) % 40, k % 1
    r = paths[c, i0, 0] * (1 - fr) + paths[c, (i0 + 1) % 40, 0] * fr
    a = k * math.pi / 20
    gx, gy = seeds[c, 0] + r * np.cos(a), seeds[c, 1] + r * np.sin(a)
    cb = B[:, 0].astype(int)
    kb = (B[:, 1] + 0.5 * np.sin(b * 0.7 + B[:, 3])) % 40
    ib = kb.astype(int) % 40
    rb = paths[cb, ib, 1] * B[:, 2] * (0.90 + 0.06 * np.sin(b * 0.9 + B[:, 3] * 2))
    ab = kb * math.pi / 20
    bx, by = seeds[cb, 0] + rb * np.cos(ab), seeds[cb, 1] + rb * np.sin(ab)
    M = np.stack([np.r_[bx, gx], np.r_[by, gy]])
    P = M.copy()
    for _ in range(5):
        P = M + np.stack(part(*P))
    sh.dots = (P, np.r_[cb, c], len(bx))
    if 13 <= b < 18:
        k = ease((b - 13.0) / 0.7) * (1 - 0.85 * ease((b - 17.4) / 0.6))
        f = int(np.argmin(np.hypot(seeds[:, 0], seeds[:, 1] - SURF - 46)))
        spotlight(sh, k, part, seeds, paths, f)
        gold_, sky_ = seg(b, 13.1, 13.6) * (1 - seg(b, 15.3, 15.6)), seg(b, 15.5, 16.0) * (1 - seg(b, 17.6, 17.95))
        beat = 0.75 + 0.25 * math.cos(b * math.pi * 2)
        for j in np.flatnonzero(sh.dots[1] == f):                             # the ones being named light up
            q = gold_ if j >= len(bx) else sky_
            sh.glow(P[0, j], P[1, j], 15, (255, 190, 60) if j >= len(bx) else (70, 190, 255), 0.95 * q * beat)
    hw, hh = 184 / z, 326 / z
    inw = np.abs(P[0]) < (gash(P[1], tip + 12) * 1.2 + 4 if burst else -1)
    nb = len(bx)
    for j in np.flatnonzero((np.abs(P[0] - cx) < hw) & (np.abs(P[1] - cy) < hh) & ~inw):
        sh.sprite(dot('sky', 7) if j < nb else dot('gold', 6), P[0, j], P[1, j])
    if not burst:
        if b > 18:
            sh.glow(0, tip, 50, (255, 240, 250), 0.35 * seg(b, 20, 23.6))
            sh.put(front_, -26, -900 + tip)
        return sh, tip
    # ---- open
    for yy, k_ in ((-110, 0.30), (-20, 0.40), (50, 0.45)):
        sh.glow(0, yy, 130, (255, 110, 150), k_ * 0.55 * seg(u, 0, 0.5))
    torn(sh, tip)
    mixed = ease((u - 4.5) / 2.0)
    sh.glow(0, tip, 120, (190, 255, 90), 0.20 + 0.22 * mixed)
    sh.put(front_, -26, -900 + tip)
    top = lerp(tip - 5, SURF + 78, eout((u - 0.4) / 3.6)) - 54 * eout((u - 6) / 0.9) + (2.5 * math.sin(b * 9) if u > 6 else 0)
    pool(sh, b, tip, top, mixed)
    for i in range(96):                                                      # what was kept apart, stirred in the juice. Pairs that meet turn green
        g = R(2000 + i)
        t0 = g.uniform(0.1, 3.0)
        if u < t0 or i % 5 > 1:                                              # few enough that the pairs that meet can be seen
            continue
        y0 = tip - 6 - (tip - top - 14) * g.random() ** 0.9
        w, st = float(gash(y0, tip + 12)) * 0.98, steel_(tip - y0)
        s = 0.5 + 0.42 * math.sin(b * g.uniform(0.6, 1.3) + i * 2.4)
        sg = 1 if i % 2 else -1
        x = sg * lerp(st + 4, max(st + 5, w - 3), s)
        y = y0 + 5 * math.sin(b * 1.1 + i)
        green = u > 4.5 and float(bloom(np.array(x), np.array(y), b, tip)) > 0
        r_ = (7 if i % 4 < 2 else 9) * back((u - t0) / 0.5)
        sh.sprite(dot('lime' if green else ('gold', 'sky')[(i // 2) % 2], max(2, int(r_))), x, y)
    for i in range(210):                                                     # the outburst: drops thrown up out of the wound
        g = R(6100 + i)
        t0 = 0.05 + 3.4 * g.random() ** 2.0
        life = g.uniform(2.6, 5.0)
        v = (u - t0) / life
        if 0 < v < 1:
            an = g.normal(0, 0.34) + (0.20 if i % 2 else -0.20)
            sp = g.uniform(130, 420)
            d = sp * (1 - math.exp(-2.6 * v)) / 0.92
            st = steel_(max(0, tip - SURF))
            x0 = (1 if an > 0 else -1) * g.uniform(st + 2, st + 20)
            x, y = x0 + d * math.sin(an), SURF + 6 - d * math.cos(an) + 90 * v * v
            r_ = int(g.uniform(2, 5) if i % 3 else g.uniform(5, 12))
            r_ = int(r_ * (1 - v) ** 0.35)
            if r_ > 1:
                turn = int(round((math.atan2(-math.cos(an), math.sin(an))) * 6 / math.pi)) % 12
                sh.sprite(blob(r_, turn), x, y)
                if r_ > 5:
                    sh.sprite(dot(('gold', 'sky')[i % 2], 5), x + 1, y + 1)
    if u > 2.6:
        collisions(sh, b, tip)
    if u > 6:
        sh.glow(0, tip - 120, 230, (130, 220, 60), 0.26 * eout((u - 6) / 0.5))
        erupt(sh, b, tip)
    return sh, tip


def steel_(d):
    return float(steel_v(max(0.0, d)))


# ================================================ 3. the reaction ================================================
@lru_cache(None)
def enzyme(kind, i):
    """a protein: a lump of thirty lobes with a mouth on top. i = 0 open .. 8 shut"""
    A = px.Art(-96, -96, 96, 96)
    X, Y = A.grid()
    g = R(77 if kind == 'a' else 91)
    X = X + 9 * (px.vnoise(A.w, A.h, 30, 31) - 0.5)
    Y = Y + 9 * (px.vnoise(A.w, A.h, 28, 32) - 0.5)
    gape = lerp(0.66, 0.30, i / 8)
    H = np.full(X.shape, -99.0)
    for k in range(150):
        rr = 70 * math.sqrt((k + 0.5) / 150)
        t = ((k * 0.618034) % 1) * 2 - 1                                          # evenly spread, then pushed out of the pocket
        a = math.pi / 2 + t * (math.pi - (gape if rr > 20 else 1.1) * min(1.25, 0.72 + 14 / max(rr, 8)))
        s = g.uniform(9.5, 15)
        z = 46 * math.sqrt(max(0, 1 - (rr / 80) ** 2)) - 12 * (rr < 30) + g.uniform(-3, 5)
        d2 = (X - rr * math.cos(a)) ** 2 + (Y - 0.95 * rr * math.sin(a)) ** 2
        H = np.maximum(H, np.where(d2 < s * s, z + np.sqrt(np.clip(s * s - d2, 0, None)), -99))
    M = H > -60
    H = np.where(M, H, -20)
    ao = H - px.soften(H, 6)
    pal = px.ramp((62, 156, 232), 10, sh=(22, 24, 116), hi=(226, 252, 255)) if kind == 'a' else px.ramp((158, 96, 230), 10, sh=(44, 16, 112), hi=(244, 222, 255))
    n = px.vnoise(A.w, A.h, 6, 5, 2)
    A.relief(H, M, pal, dv=np.clip(ao / 15, -0.34, 0.16) + 0.06 * (n - 0.5), amb=0.34, dif=0.60, spec=0.35, gloss=20)
    A.outline((16, 14, 70) if kind == 'a' else (40, 10, 76))
    return big(A.image())


@lru_cache(None)
def far_enzyme(kind, i):
    im = enzyme(kind, i)
    im = im.resize((im.width // 3, im.height // 3), Image.BILINEAR).resize((im.width // 2, im.height // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    a = np.asarray(im).astype(float)
    a[..., :3] = a[..., :3] * 0.52 + np.array([120, 50, 110]) * 0.42
    a[..., 3] *= 0.9
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


@lru_cache(None)
def mol(kind):
    """symbols, not chemistry drawings: a gold pair, a spiky orange half, a green flier"""
    A = px.Art(-40, -40, 40, 40)
    if kind == 'gold':
        A.tube([(-13, 6), (12, -6)], 5.5, px.ramp((206, 120, 40), 6, sh=(100, 30, 40)))
        A.ball(-14, 7, 15.5, 15.5, px.ramp((250, 184, 52), 9, sh=(130, 44, 40), hi=(255, 252, 206)), spec=0.08)
        A.ball(14, -8, 13, 13, px.ramp((255, 214, 110), 9, sh=(150, 60, 40), hi=(255, 255, 232)), spec=0.08)
        A.ball(5, 14, 7, 7, px.ramp((255, 244, 214), 7, sh=(160, 90, 70)), spec=0.1)
        A.outline((96, 32, 40))
    elif kind == 'left':                                                     # the two halves right after the cut, colours unchanged
        A.tube([(0, 0), (9, -4)], [5.5, 3.5], px.ramp((206, 120, 40), 6, sh=(100, 30, 40)))
        A.ball(0, 0, 15.5, 15.5, px.ramp((250, 184, 52), 9, sh=(130, 44, 40), hi=(255, 252, 206)), spec=0.08)
        A.outline((96, 32, 40))
    elif kind[:4] == 'grow':                                                 # and one of them begins to bristle
        q = int(kind[4:]) / 6
        for k in range(8):
            a = k * 0.785 + 0.3
            ln = 14 + (13 if k % 2 else 7) * q
            A.tube([(0, 0), (ln * math.cos(a), ln * math.sin(a))], [9, 1.0], px.ramp((255, 122, 50), 7, sh=(140, 20, 50), hi=(255, 236, 160)))
        mid = tuple(lerp(p, w, q) for p, w in zip((250, 184, 52), (255, 132, 44)))
        A.ball(0, 0, 15.5, 15.5, px.ramp(mid, 9, sh=(140, 32, 44), hi=(255, 250, 194)), spec=0.08)
        A.outline((104, 24, 42))
    elif kind == 'acid':                                                     # unstable: it bristles
        for k in range(8):
            a = k * 0.785 + 0.3
            ln = 27 if k % 2 else 21
            A.tube([(0, 0), (ln * math.cos(a), ln * math.sin(a))], [9, 1.0], px.ramp((255, 122, 50), 7, sh=(140, 20, 50), hi=(255, 236, 160)))
        A.ball(0, 0, 15.5, 15.5, px.ramp((255, 132, 44), 9, sh=(150, 20, 50), hi=(255, 246, 180)), spec=0.08)
        A.outline((110, 16, 44))
    elif kind == 'waste':
        A.tube([(0, 0), (-9, 4)], [5.5, 3.5], px.ramp((206, 120, 40), 6, sh=(100, 30, 40)))
        A.ball(0, 0, 13, 13, px.ramp((255, 214, 110), 9, sh=(150, 60, 40), hi=(255, 255, 232)), spec=0.08)
        A.ball(-9, 22, 7, 7, px.ramp((255, 244, 214), 7, sh=(160, 90, 70)), spec=0.1)
        A.outline((96, 32, 40))
    else:
        ln = px.ramp((158, 230, 60), 9, sh=(26, 104, 74), hi=(250, 255, 206))
        A.tube([(-11, 5), (3, -4), (15, 5)], 3.6, px.ramp((110, 190, 70), 6, sh=(20, 80, 70)))
        A.ball(-12, 6, 8, 8, px.ramp((206, 250, 130), 8, sh=(50, 130, 80), hi=(255, 255, 236)), spec=0.08)
        A.ball(15, 6, 6.5, 6.5, px.ramp((226, 255, 160), 8, sh=(60, 140, 90), hi=(255, 255, 240)), spec=0.08)
        A.ball(2, -5, 12.5, 12.5, ln, spec=0.08)
        A.outline((16, 70, 60))
    return big(A.image())


def broth_():
    A = px.Art(-330, -420, 560, 420)
    X, Y = A.grid()
    n1, n2 = px.vnoise(A.w, A.h, 150, 5, 3), px.vnoise(A.w, A.h, 90, 6, 3)
    s = 0.5 + 0.5 * np.sin(9 * n1 + 6 * n2 + Y * 0.004)
    c = px.tone(0.20 + 0.42 * s, px.ramp((176, 48, 140), 14, sh=(40, 8, 70), hi=(255, 170, 200))).astype(float)
    g_ = np.clip((X - 60) / 330 + 0.6 * (n2 - 0.5), 0, 1)[..., None]
    lime = px.tone(0.16 + 0.38 * s, px.ramp((90, 150, 80), 14, sh=(20, 40, 70), hi=(220, 255, 150))).astype(float)
    im = Image.fromarray(np.clip(c * (1 - 0.75 * g_) + lime * 0.75 * g_, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))
    return Image.fromarray((np.floor(np.asarray(im, float) / 3) * 3).astype(np.uint8))


@lru_cache(None)
def broth():
    return big(saved('broth', broth_).convert('RGB'))


def jaw(b, shut, open_):
    return int(round(8 * (ease((b - shut + 0.3) / 0.35) - ease((b - open_) / 0.4))))


def react(b):
    """32..40. one gold molecule is caught and cut, the piece goes to the second enzyme and leaves as gas"""
    c = keys(b, (32, (-14, -44)), (34.6, (4, -44)), (36.7, (226, -44)), (40, (232, -104)))
    z = keys(b, (32, 1.75), (33.2, 1.30), (36.8, 1.30), (40, 1.02))
    sh = Shot(*c, z, (50, 12, 70))
    sh.put(broth(), -330 + c[0] * 0.45, -420 + c[1] * 0.45)
    for i in range(12):                                                      # others at work, far away
        g = R(40 + i)
        x, y = -190 + 56 * i + g.uniform(-14, 14), g.uniform(-270, 270)
        if abs(y) < 90:
            y += 150 * (1 if y > 0 else -1)
        t = (b * 0.5 + g.random()) % 1
        sh.sprite(far_enzyme('a' if i % 2 else 'b', int(8 * math.sin(math.pi * t))), x + c[0] * 0.25 + 5 * math.sin(b * 0.7 + i), y + 5 * math.cos(b * 0.6 + i))
    late = seg(b, 37.8, 39.6)
    for i in range(330):                                                     # the crowd: gold and blue on the left, more and more green on the right
        g = R(3300 + i)
        x, y = g.uniform(-230, 440), g.uniform(-330, 330)
        x += 14 * math.sin(b * g.uniform(0.5, 1.1) + i)
        y += 14 * math.cos(b * g.uniform(0.5, 1.1) + i * 1.7)
        g.random()
        green = False
        if math.hypot(x, y - 8) > 92 and math.hypot(x - 230, y - 8) > 92:
            y -= 60 * late * g.random() * green
            sh.sprite(dot('lime' if green else ('gold', 'sky')[i % 2], int(g.uniform(7, 11) if i % 6 else g.uniform(13, 19))), x, y)
    A0, B0 = (0, 12), (230, 12)
    bob = lambda t: 3 * math.sin(b * 1.3 + t)
    # what goes into the first one
    sh.glow(*A0, 120, (90, 180, 255), 0.30 + 0.4 * math.exp(-abs(b - 34) * 3))
    sh.sprite(enzyme('a', jaw(b, 33.2, 34.1)), A0[0] + (1.2 * math.sin(b * 40) if 33.3 < b < 34.1 else 0), A0[1] + bob(0))
    if b < 34.1:
        k = eout((b - 32) / 1.2)
        x, y = lerp(-120, 0, k), lerp(-170, -30, k) - 22 * math.sin(math.pi * k)
        sh.glow(x, y, 46, (255, 200, 90), 0.45)
        sh.sprite(mol('gold'), x, y + bob(0))
    if b >= 34.1:                                                            # cut: a spiky piece jumps on, a leftover drifts away
        snap = eout((b - 34.1) / 0.5)                                        # apart first, everything else later
        k = ease((b - 34.55) / 2.2)
        if b < 37.75:
            x, y = lerp(-14 - 7 * snap, 230, k), lerp(-23 + bob(0) * (1 - k), -26, k) - 84 * math.sin(math.pi * k)
            sh.glow(x, y, 54, (255, 120, 40), 0.55 * snap)
            q_ = int(round(6 * seg(b, 34.5, 35.1)))
            sh.sprite(mol('left' if q_ == 0 else f'grow{q_}' if q_ < 6 else 'acid'), x + 1.1 * math.sin(b * 33) * (q_ > 0), y + 1.1 * math.cos(b * 29) * (q_ > 0))
        q = seg(b, 34.45, 37)
        sh.sprite(mol('waste'), lerp(14 + 9 * snap, -90, ease(q)), lerp(-38 + bob(0) * (1 - q), -190, ease(q)))
        if b < 34.9:                                                         # the cut itself
            v = (b - 34.1) / 0.8
            sh.sprite(ray(1 + int(9 * clamp(v))), 0, -30)
    sh.glow(*B0, 120, (190, 120, 255), 0.30 + 0.4 * math.exp(-abs(b - 37.6) * 3))
    sh.sprite(enzyme('b', jaw(b, 36.9, 37.7)), B0[0] + (1.2 * math.sin(b * 40) if 37.0 < b < 37.7 else 0), B0[1] + bob(2))
    if b > 37.7:
        sh.glow(230, -40, 190, (170, 255, 90), 0.45 * seg(b, 37.7, 38.3))
        for i in range(130):                                                 # and off it goes, all of it out of the mouth
            g = R(3900 + i)
            t = (b - 37.7 - (0 if i == 0 else g.uniform(0.05, 1.9))) / (2.6 if i == 0 else g.uniform(1.5, 2.6))
            if 0 < t < 1:
                a = g.normal(0, 0.95) if i else 0
                d = (g.uniform(90, 205) if i else 170) * eout(t)                 # it fans out below the words
                x, y = 230 + g.normal(0, 7) * (i > 0) + d * math.sin(a) + 9 * math.sin(b * 3 + i) * t, -22 - d * math.cos(a)
                if i % 6 == 0:
                    sh.sprite(mol('gas'), x, y)
                elif i % 3:
                    sh.sprite(dot('lime', int(g.uniform(7, 15) * min(1, t * 6))+1), x, y)
                else:
                    sh.sprite(dot('gas', int(g.uniform(24, 60) * min(1, t * 5)) + 2), x, y)
    return sh


# ================================================ 4. the eye ================================================
def lids(X, o=1.0):
    """upper and lower edge of the eye. Inner corner on the left. o = 1 wide open, 0 shut"""
    t = np.clip((X + 118) / 232, 0, 1)
    base = 14 - 20 * t
    up = base - 66 * np.sin(math.pi * t ** 0.86) ** 0.78
    lo = base + 40 * np.sin(math.pi * t ** 1.12) ** 0.86
    lo2 = lo - 9 * (1 - o) * np.sin(math.pi * t)
    return lo2 + (up - lo2) * (0.015 + 0.985 * o), lo2


def eye_(o, veins=True):
    A = px.Art(-215, -370, 215, 400)
    X, Y = A.grid()
    up, lo = lids(X, o)
    up0, lo0 = lids(X, 1.0)
    inside_ = (X > -118) & (X < 114) & (Y > up) & (Y < lo)
    tu = np.clip((X + 118) / 232, 0, 1)
    arch = np.sin(math.pi * np.clip((X + 150) / 310, 0, 1))
    sq = 1 - o
    H = -0.00115 * (X - 20) ** 2 - 0.00050 * (Y + 10) ** 2
    H += 74 * np.exp(-((X + 246) / 62) ** 2) * np.clip((Y + 190) / 170, 0, 1)
    H += 26 * np.exp(-(((X - 70) / 150) ** 2 + ((Y - 230) / 110) ** 2))            # cheekbone
    drop_ = 9 * sq
    brow = -140 - 26 * arch + 18 * np.clip((X - 60) / 120, 0, 1) + drop_
    H += 20 * np.exp(-((Y - brow) / 40) ** 2)
    crease = up0 - 24 - 5 * np.sin(math.pi * tu) + 13 * sq
    H += 40 * np.exp(-((X / 118) ** 2 + ((Y + 2) / 74) ** 2) ** 1.25)
    edge = np.clip((132 - np.abs(X)) / 40, 0, 1)
    H -= (9 - 3 * sq) * np.exp(-((Y - crease) / 4.6) ** 2) * edge
    H += 4 * np.exp(-((Y - crease + 11) / 9) ** 2) * np.clip((140 - np.abs(X)) / 40, 0, 1)
    H += 5 * np.exp(-((Y - up + 7) / 6) ** 2) * edge                               # the lid has a thick edge
    bag = lo + 27
    H -= (2.0 + 3 * sq) * np.exp(-((Y - bag) / 5.5) ** 2) * np.clip((112 - np.abs(X + 14)) / 60, 0, 1)
    n = px.vnoise(A.w, A.h, 150, 3, 1)
    ao = -0.16 * np.exp(-np.abs(Y - crease) / 5) * edge
    A.relief(H * 1.25, np.ones(X.shape, bool), SKIN, dv=0.03 * (n - 0.5) + ao, amb=0.30, dif=0.66)
    near = np.exp(-np.maximum(np.maximum(up - Y, Y - lo), 0) / 26) * np.clip((150 - np.abs(X)) / 40, 0, 1)
    k = (0.42 * np.floor(near * 6) / 6)[..., None]
    A.rgb = np.clip(A.rgb.astype(float) * (1 - k) + np.array([232, 84, 92.0]) * k, 0, 255).astype(np.uint8)
    g = R(31)
    off = np.maximum(up0 - 34 - Y, Y - lo0 - 22)
    for i in range(420):                                                     # pores: tiny, sparse, never on the lids
        x, y = g.uniform(-212, 212), g.uniform(-366, 396)
        j, q = int(y - A.y0), int(x - A.x0)
        if 1 < j < A.h - 2 and 1 < q < A.w - 2 and off[j, q] > 0:
            A.rgb[j, q] = A.rgb[j, q] * 0.88
            A.rgb[j + 1, q + 1] = np.minimum(255, A.rgb[j + 1, q + 1] * 1.05)
    for i in range(46):                                                      # freckles on the cheek and the nose
        x, y = g.normal(-60, 90), g.normal(130, 46)
        if y > 74 and abs(x) < 205:
            z = g.uniform(1.0, 2.5)
            A.blend(full(A), ((X - x) / z) ** 2 + ((Y - y) / (z * 0.8)) ** 2 < 1, (178, 96, 74), 120)
    # ---- the ball of the eye
    ix, iy, ir = 2, -10, 50
    zz = np.sqrt(np.clip(1 - (X / 150) ** 2 - (Y / 118) ** 2, 0, 1))
    shadow = np.clip((Y - up) / 24, 0, 1)
    w = 0.34 + 0.50 * zz * (0.42 + 0.58 * shadow) - 0.10 * np.clip(np.abs(X) / 118, 0, 1) ** 2
    A.blend(full(A), inside_, px.tone(w, px.ramp((240, 226, 226), 9, sh=(150, 84, 130), hi=(255, 255, 255))))
    g = R(21)
    B = px.Art(A.x0, A.y0, A.x0 + A.w, A.y0 + A.h)
    for i in range(34 if veins else 0):
        sg = -1 if i % 2 else 1
        x, y = sg * g.uniform(92, 122), g.uniform(-40, 40)
        P = [(x, y)]
        for j in range(int(g.integers(4, 8))):
            x -= sg * g.uniform(5, 9)
            y += g.normal(0, 3.6) - y * 0.03
            P.append((x, y))
        B.line(px.curve(P, 24), (222, 70, 84), g.uniform(0.45, 0.9))
    A.blend(full(A), (B.a > 0) & inside_, (226, 84, 96), 190)
    r = np.hypot(X - ix, Y - iy) / ir
    a = np.arctan2(Y - iy, X - ix)
    ri, ai = np.clip((r * 90).astype(int), 0, 99), ((a + math.pi) / 6.2832 * 1439).astype(int)
    f1, f2 = px.vnoise(1440, 100, 9, 4, 3, sy=8)[ri, ai], px.vnoise(1440, 100, 26, 6, 2, sy=2)[ri, ai]
    lit = 0.22 * np.clip(np.cos(a - 0.95), 0, 1) * np.clip((r - 0.35) * 2, 0, 1)
    v = 0.34 + 0.44 * (f1 - 0.30) + 0.16 * f2 + lit + 0.18 * np.exp(-((r - 0.50) / 0.07) ** 2) - 0.55 * np.clip((r - 0.84) / 0.16, 0, 1) - 0.26 * (1 - shadow)
    A.blend(full(A), inside_ & (r < 1), px.tone(v, px.ramp((196, 104, 34), 11, sh=(60, 14, 34), hi=(255, 232, 130))))
    A.blend(full(A), inside_ & (r < 1.0) & (r > 0.955), (62, 20, 46))
    pr = 0.34 + 0.010 * np.sin(a * 9)
    A.blend(full(A), inside_ & (r < pr), (20, 8, 26))
    A.blend(full(A), inside_ & (r < pr) & (r > pr - 0.05), (66, 22, 40))
    cor = ((X + 110) / 17) ** 2 + ((Y - 12) / 11) ** 2
    A.blend(full(A), inside_ & (cor < 1), px.tone(0.78 - 0.30 * cor - 0.012 * (Y - 6), px.ramp((236, 112, 120), 8, sh=(130, 30, 70), hi=(255, 236, 226))))
    A.blend(full(A), inside_ & (Y > lo - 4.6), px.tone(0.70 + 0.12 * np.sin(X * 0.2) - 0.02 * (Y - lo + 4), px.ramp((244, 150, 146), 8, sh=(150, 44, 80), hi=(255, 246, 236))))
    A.blend(full(A), inside_ & (Y < up + 3.0), (96, 26, 50))
    # ---- mirrored in it: the window and the warm board
    ok = (Y > up + 3) & (Y < lo - 4)
    bx, by = X + 21, Y + 30
    A.blend(full(A), ok & (np.abs(bx + 0.12 * by) < 11) & (np.abs(by - 0.10 * bx) < 13) & (np.abs(bx) > 1.1) & (np.abs(by) > 1.1), (250, 255, 255), 236)
    r, ang = np.hypot(X - 2, Y + 10), np.arctan2(Y + 10, X - 2)
    A.blend(full(A), ok & (np.abs(r - 41) < 2.6 * np.cos((ang - 0.75) * 1.5)) & (np.abs(ang - 0.75) < 1.0), (255, 244, 214), 170)
    A.blend(full(A), ok & (np.abs(X - 74 + 0.3 * Y) < 2.5) & (np.abs(Y + 6) < 9), (255, 255, 255), 200)
    for i in range(230):                                                     # brow
        g = R(300 + i)
        t = g.random()
        x = -150 + 300 * t
        yb = float(np.interp(x, X[0], brow[0]))
        th = 17 * math.sin(math.pi * min(1, 0.12 + t * 0.88)) ** 0.7
        y = yb + g.uniform(-1, 1) * th * 0.8
        an = lerp(-1.25, 0.28, min(1, t * 1.5)) + g.normal(0, 0.13)
        ln = g.uniform(17, 30) * (0.75 + 0.3 * math.sin(math.pi * t))
        c, s = math.cos(an), math.sin(an)
        A.tube([(x, y), (x + c * ln * 0.5, y + s * ln * 0.5 - 1), (x + c * ln, y + s * ln + 1.5)], [1.7, 1.4, 0.4], px.ramp((206, 84, 32), 6, sh=(96, 22, 40), hi=(255, 178, 84)), amb=0.16 + 0.22 * g.random())
    for i in range(30):                                                      # lashes
        g = R(660 + i)
        t = 0.24 + 0.72 * (i + 0.5) / 30
        x = -118 + 232 * t
        y = float(lids(np.array(x), o)[1]) + 1
        q = (t - 0.45) * 1.2 + g.normal(0, 0.12)
        ln = 14 * g.uniform(0.7, 1.15)
        A.tube(px.curve([(x, y), (x + q * ln * 0.6, y + ln * 0.6), (x + q * ln * 1.3, y + ln * 0.86)], 8), np.linspace(1.2, 0.4, 9), px.ramp((84, 36, 48), 3))
    lift = lerp(0.55, -1.0, o ** 0.8)                                           # they point down when the eye shuts
    for i in range(46):
        g = R(600 + i)
        t = 0.10 + 0.88 * (i + 0.5) / 46
        x = -118 + 232 * t
        y = float(lids(np.array(x), o)[0]) + 1.5
        q = (t - 0.42) * 1.5 + g.normal(0, 0.10)
        ln = (24 + 20 * t) * g.uniform(0.82, 1.12)
        A.tube(px.curve([(x, y), (x + q * ln * 0.45, y - 1 + ln * 0.10), (x + q * ln, y + ln * 0.36 * lift + (1 - abs(lift)) * 6), (x + q * ln * 1.25, y + ln * 0.86 * lift + (1 - abs(lift)) * 4)], 15), np.linspace(2.1, 0.45, 16), px.ramp((52, 22, 38), 4, sh=(20, 4, 24), hi=(130, 80, 90)))
    return A.image().convert('RGB')


POSES = 28


@lru_cache(None)
def clear_eye(i):
    return big(saved(f'cleareye{i:02d}', lambda: eye_(i / POSES, False)).convert('RGB'))


@lru_cache(None)
def eye(i):
    return big(saved(f'eye{i:02d}', lambda: eye_(i / POSES)).convert('RGB'))


@lru_cache(None)
def tear_head(r):
    """a heavy drop: see-through, dark where light enters, bright where it leaves"""
    A = px.Art(-r - 3, -r * 2.2 - 3, r + 3, r + 4)
    X, Y = A.grid()
    v = Y / r
    hw = r * 0.86 * np.sqrt(np.clip(1 - np.clip(v, 0, 1) ** 2, 0, 1)) * np.where(v < 0, np.clip(1 + v / 2.15, 0, 1) ** 0.62, 1)
    q = np.abs(X) / np.maximum(hw, 0.01)
    m = (q < 1) & (v > -1.9) & (v < 1)
    lam = X / r * 0.5 + v * 0.55
    A.blend(full(A), m, px.tone(0.56 + 0.34 * lam, px.ramp((120, 200, 250), 9, sh=(48, 104, 206), hi=(240, 254, 255))), 214)
    A.blend(full(A), m & (q > 1 - 1.5 / np.maximum(hw, 1.6)), (40, 74, 160), 215)
    A.ball(-r * 0.34, -r * 0.18, r * 0.17, r * 0.28, px.ramp((255, 255, 255), 3), rot=0.35)
    A.ball(r * 0.30, r * 0.54, r * 0.20, r * 0.11, px.ramp((236, 252, 255), 3), rot=-0.7, alpha=200)
    return big(A.image())


def brim(sh, b, o, lvl_):
    """water standing on the lower lid. lvl_ 0..1.6"""
    wet = clamp((o - 0.22) / 0.30)
    if lvl_ < 0.03 or wet <= 0:
        return
    A = px.Art(-122, -60, 118, 62)
    X, Y = A.grid()
    up, lo = lids(X, o)
    t = np.clip((X + 118) / 232, 0, 1)
    top = np.maximum(lo - 3 - 13 * lvl_ * np.sin(math.pi * t) ** 0.6 + 1.0 * np.sin(X * 0.13 + b * 2.0) + 0.6 * np.sin(X * 0.31 - b * 3), up + 1)
    m = (X > -112) & (X < 108) & (Y > top) & (Y < lo + 1.5 + 1.2 * lvl_)
    A.blend(full(A), m, (150, 214, 250), int(128 * wet))
    A.blend(full(A), m & (Y < top + 1.8), (250, 255, 255), int(235 * wet))
    A.blend(full(A), m & (Y > lo - 1.0), (96, 160, 230), int(170 * wet))
    sh.art(A)


# when each tear runs over the edge, from where, how big, how quickly; the score uses the same times
RUNS = [(54.5, 34, 13, 3.4), (55.5, -46, 11, 3.6), (56.5, 74, 12, 3.0), (57.0, 4, 14, 2.9), (57.75, -78, 10, 2.8), (58.25, 48, 15, 2.6)]


def track(y, x0):
    return x0 + 0.05 * (y - 40) + 4 * math.sin(y * 0.035 + x0)


def running(sh, b, t0, x0, r, slow):
    """one tear: swells on the lid, lets go, slides, leaves a wet line that thins out"""
    u = b - t0
    if u < 0:
        return
    y0 = float(lids(np.array(float(x0)))[1]) + 3
    grow = eout(u / 0.7)
    s = clamp((u - 0.35) / slow)
    y = y0 + 400 * (0.35 * s + 0.65 * s ** 2.2)
    if y > y0 + 6:
        A = px.Art(x0 - 34, y0 - 4, x0 + 50, min(y, 402))
        X, Y = A.grid()
        c = x0 + 0.05 * (Y - 40) + 4 * np.sin(Y * 0.035 + x0)
        w = (4.6 + 0.8 * np.sin(Y * 0.07 + x0) + 4 * np.exp(-((Y - y0) / 9) ** 2)) * r / 13
        q = (X - c) / w
        A.blend(full(A), np.abs(q) < 1, (150, 206, 246), 44)
        A.blend(full(A), np.abs(q) < 0.62, (176, 220, 250), 54)
        A.blend(full(A), (np.abs(q + 0.35) < 0.16) & (np.sin(Y * 0.09 + x0) > 0.1), (240, 252, 255), 120)
        sh.art(A)
    if y < 420:
        sh.tint(track(y, x0) + 7, y + 5, r * 1.6, r * 1.9, (120, 40, 60), 0.42)
        k_ = int(round(r * grow))                                            # it hangs under the edge of the lid, never on the eye
        sh.sprite(tear_head(max(3, k_)), track(y, x0), max(y - r * 0.6, y0 + 1.1 * k_))


def face_shot(b, cx, cy, z, o, water, cloud, runs=(), sore=1.0):
    """the eye. o = how open, water = how full, cloud = how much gas"""
    sh = Shot(cx, cy, z, (190, 120, 100))
    i_ = int(round(clamp(o) * POSES))
    sh.put(eye(i_) if sore >= 1 else clear_eye(i_) if sore <= 0 else Image.blend(clear_eye(i_), eye(i_), sore), -215, -370)
    sh.glow(-90, -260, 220, (255, 190, 120), 0.14)
    sh.tint(0, 390, 260, 190, (62, 92, 70), 0.50 * cloud)
    brim(sh, b, round(clamp(o) * POSES) / POSES, water)
    for t0, x0, r, slow in runs:
        running(sh, b, t0, x0, r, slow)
    paths = [((-150, 400), (-120, 230), (-96, 120), (-44, 30)), ((-20, 410), (-60, 260), (-10, 130), (-10, 14)), ((150, 400), (130, 260), (112, 130), (58, 20))]
    for i in range(300):                                                     # three ribbons of gas climbing to the eye
        g = R(9000 + i)
        if g.random() > cloud:
            continue
        P = paths[i % 3]
        u = (b * 0.11 + g.random()) % 1
        k = [(1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3]
        x, y = sum(c * p[0] for c, p in zip(k, P)), sum(c * p[1] for c, p in zip(k, P))
        sp = 24 * (1 - u) + 7
        x, y = x + g.normal(0, sp) + 8 * math.sin(u * 9 + b), y + g.normal(0, 9)
        fade = min(1, (1 - u) * 7) * min(1, u * 9)
        r = int((g.uniform(20, 58) * (1 - 0.62 * u) if i % 5 < 3 else g.uniform(5, 12) * (1 - 0.35 * u)) * fade)
        if r > 1:
            sh.sprite(dot('gas' if i % 5 < 3 else 'lime', r), x, y)
    if 53.9 < b < 60:
        for i in range(30):                                                  # still there, until the water takes it down and out
            g = R(9500 + i)
            x1 = g.uniform(-88, 88)
            up_, lo_ = lids(np.array(float(x1)), o)
            if float(lo_) - float(up_) < 14:
                continue
            y1 = lerp(float(up_) + 8, float(lo_) - 5, g.uniform(0.12, 0.95))
            v = (b - 54.7 - 0.085 * i) / 0.9
            if v < 0:
                sh.sprite(dot('lime', 9), x1, y1)
            elif v < 1.6:
                k = ein(min(1, v))
                sh.sprite(dot('lime', max(2, int(9 - 3 * v))), x1 + 6 * k, lerp(y1, float(lo_) + 2, k) + 70 * max(0, v - 1))
    if 44 < b < 49:
        for i in range(34):                                                  # drops that touch the white and the iris, sit there, and melt
            g = R(9500 + i)
            t0, x1 = 44.35 + 2.6 * i / 34, g.uniform(-88, 88)
            up_, lo_ = lids(np.array(float(x1)), o)
            y1 = lerp(float(up_) + 8, float(lo_) - 5, g.uniform(0.12, 0.95))
            v = (b - t0) / 0.7
            if v < 0 or float(lo_) - float(up_) < 14:
                continue
            if v < 1:
                k = ein(v)
                sh.sprite(dot('lime', int(lerp(17, 9, k))), lerp(x1 * 1.5 + g.normal(0, 14), x1, k), lerp(150 + g.uniform(0, 60), y1, k) - 26 * math.sin(math.pi * k))
            else:
                w = b - t0 - 0.7
                if w < 0.45:
                    sh.sprite(dot('gas', int(14 + 46 * w / 0.45)), x1, y1)
                if w < 2.2:
                    sh.sprite(dot('lime', max(2, int(9 - 1.4 * w))), x1, y1)
    return sh


# ================================================ 5. the surface of the eye, very close ================================================
FILM, SKIN2 = -96, -38                                                       # top of the tear film, top of the living cells
TRUNK = px.curve([(-260, 214), (-120, 196), (20, 206), (150, 188), (270, 200)], 60)
TWIGS = [px.curve(p, 36) for p in ([(-150, 199), (-138, 140), (-112, 70), (-118, 10), (-108, -20)], [(-60, 200), (-44, 150), (-52, 80), (-30, 20), (-34, -24)],
                                   [(30, 206), (34, 150), (14, 90), (32, 30), (26, -22)], [(92, 197), (82, 140), (100, 80), (84, 20), (92, -24)], [(168, 189), (160, 130), (142, 70), (154, 16), (148, -20)])]


def cornea_():
    A = px.Art(-260, FILM - 6, 260, 380)
    X, Y = A.grid()
    n1, n2 = px.vnoise(A.w, A.h, 60, 1), px.vnoise(A.w, A.h, 15, 2)
    lay = np.sin(Y * 0.36 + 5 * n1 + 0.5 * np.sin(X * 0.02))
    A.blend(full(A), np.ones(X.shape, bool), px.tone(0.34 + 0.17 * lay + 0.14 * (n2 - 0.5) - 0.0005 * (Y - 70), px.ramp((72, 112, 176), 11, sh=(18, 16, 72), hi=(190, 240, 250))))
    g = R(8)
    for i in range(44):                                                      # flat cells between the sheets
        x, y = g.uniform(-255, 255), g.uniform(100, 372)
        A.tube([(x - 17, y + 1), (x, y), (x + 17, y - 1)], [0.6, 3.3, 0.6], px.ramp((132, 120, 214), 7, sh=(36, 20, 100), hi=(226, 226, 255)))
        A.ball(x, y, 4.4, 2.0, px.ramp((84, 60, 170), 5))
    ce, nu = px.ramp((132, 186, 226), 9, sh=(40, 40, 128), hi=(236, 255, 255)), px.ramp((92, 92, 196), 6, sh=(30, 20, 96), hi=(200, 190, 255))
    ba = px.ramp((112, 150, 222), 9, sh=(34, 26, 116), hi=(220, 240, 255))
    wave = 5 * np.sin(X * 0.05) + 2 * np.sin(X * 0.13)
    c1, _, _ = cell_paint((A.h, A.w), jitter(A.w, A.h, 26, 22, 11, 0.30), 1.05, 0.95, ce, nu, gap=1.6, nr=0.50, seed=5)
    c2, _, _ = cell_paint((A.h, A.w), jitter(A.w, A.h, 17, 34, 12, 0.22), 0.7, 1.45, ba, nu, gap=1.5, nr=0.56, seed=6)
    c3, _, _ = cell_paint((A.h, A.w), jitter(A.w, A.h, 50, 11, 13, 0.3), 2.1, 0.55, ce, nu, gap=1.1, nr=0.30, seed=9)
    m = (Y > SKIN2) & (Y < 78 + wave)
    A.blend(full(A), m, c1)
    A.blend(full(A), m & (Y > 40 + wave), c2)
    A.blend(full(A), m & (Y < SKIN2 + 26), c3)
    A.blend(full(A), (Y >= 78 + wave) & (Y < 82 + wave), (214, 240, 255))
    A.blend(full(A), (Y >= 82 + wave) & (Y < 85 + wave), (30, 30, 104))
    for x in np.arange(-256, 258, 6.5):                                      # tiny folds that hold the tear film
        A.tube([(x, SKIN2 + 2), (x + g.uniform(-1, 1), SKIN2 - g.uniform(4, 8))], [1.7, 1.0], ce)
    ner = px.ramp((250, 206, 92), 8, sh=(150, 78, 44), hi=(255, 255, 214))
    for p, r0, r1 in [(t, 4.6, 2.4) for t in TWIGS] + [(TRUNK, 9, 9)]:
        rad = np.linspace(r0, r1, len(p))
        A.tube(p, rad + 1.5, px.ramp((110, 50, 70), 5), amb=0.1, dif=0.3)
        A.tube(p, rad, ner, tex=lambda s, q, side: (0, np.where((s % 17) < 2, -0.28, 0)))
    for t in TWIGS:                                                          # each ends in a few bare tips
        x, y = t[-1]
        for dx, dy in ((-13, -9), (0, -13), (12, -8)):
            q = px.curve([(x, y + 6), (x + dx * 0.6, y + dy * 0.3), (x + dx, y + dy)], 8)
            A.tube(q, 2.6, px.ramp((110, 50, 70), 5), amb=0.1)
            A.tube(q, 1.6, ner)
            A.ball(x + dx, y + dy, 3.4, 3.4, ner, spec=0.1)
    f = (Y > FILM) & (Y <= SKIN2 + 1)                                              # the water on top
    d = (Y - FILM) / (SKIN2 - FILM)
    A.blend(full(A), f, px.tone(0.60 - 0.28 * d + 0.06 * np.sin(X * 0.05 + Y * 0.12), px.ramp((92, 176, 236), 9, sh=(30, 56, 150), hi=(240, 255, 255))), 150)
    A.blend(full(A), (Y > FILM) & (Y < FILM + 2.2), (244, 255, 255))
    A.blend(full(A), (Y > FILM + 2.2) & (Y < FILM + 4.6), (150, 214, 250))
    A.a[Y <= FILM] = 0
    return A.image()


@lru_cache(None)
def cornea():
    return np.asarray(saved('cornea', cornea_).convert('RGBA'))


@lru_cache(None)
def spark(r):
    A = px.Art(-r - 2, -r - 2, r + 2, r + 2)
    A.ball(0, 0, r, r, px.ramp((255, 240, 150), 5, sh=(240, 150, 60), hi=(255, 255, 255)), amb=0.6)
    return big(A.image())


def nerves(b):
    """49..54"""
    u = b - 49
    z = keys(b, (49, 2.0), (50.2, 1.22), (54, 1.34))
    sh = Shot(lerp(-10, 10, u / 5), keys(b, (49, -70), (50.4, -4), (54, 6)), z, (30, 60, 60))
    sh.put(air_(), -300, -600)
    sh.tint(0, -240, 330, 220, (110, 190, 80), 0.55)
    alarm = seg(b, 51.0, 53.6)

    def ripple(X, Y):
        k = np.exp(-np.abs(Y - FILM) / 40)
        dy = 2.2 * np.sin(X * 0.05 + b * 2.4) + 1.2 * np.sin(X * 0.11 - b * 3.1)
        for t, x in LAND:
            v = b - t
            if 0 < v < 2:
                r = np.abs(X - x)
                dy = dy + 6 * np.exp(-v * 1.8) * np.cos(r * 0.16 - v * 9) * np.exp(-r / 46)
        return np.zeros_like(X), dy * k
    sh.warp(cornea(), -260, FILM - 6, ripple, step=6)
    gas(sh, b, 60, 0, FILM + 20, 130, 190, 20, 7600, 0.9, 0, (30, 70), 16)
    for i, (t, x) in enumerate(LAND):                                        # green drops of gas sink in and find the bare tips
        v = b - t
        tw = TWIGS[i % 5][-1]
        if v < 0:
            sh.sprite(dot('lime', 13), x + 10 * math.sin(b * 3 + i), FILM + v * 90 * (1 + 0.2 * (i % 3)))
        elif v < 1.1:
            k = ease(v / 1.1)
            sh.sprite(dot('lime', int(13 - 3 * k)), lerp(x, tw[0] + 9 * math.sin(i * 2.2), k), lerp(FILM, tw[1] - 13, k))
        else:
            sh.sprite(dot('lime', 10), tw[0] + 9 * math.sin(i * 2.2), tw[1] - 13 + 0.8 * math.sin(b * 9 + i))
            sh.glow(tw[0], tw[1] - 8, 36, (255, 220, 90), 0.8 * math.exp(-(v - 1.1) * 0.9))
    for j, t in enumerate(TWIGS):                                            # the alarm runs down every branch and off along the trunk
        L = length(t)
        first = min(tt for i, (tt, _) in enumerate(LAND) if i % 5 == j) + 1.1
        n = 0
        t0 = first
        while t0 < b:
            s = (b - t0) * 420
            if s < L:
                p, _ = path_at(t[::-1], s)
            else:
                k0 = int(np.argmin(np.hypot(*(TRUNK - t[0]).T)))
                s2 = length(TRUNK[:k0 + 1]) + (s - L)
                p = None if s2 > length(TRUNK) - 2 else path_at(TRUNK, s2)[0]
            if p is not None:
                sh.glow(p[0], p[1], 46, (255, 190, 70), 0.95)
                sh.sprite(spark(9 if s >= L else 7), p[0], p[1])
            t0 += max(0.15, 0.6 - 0.10 * n)
            n += 1
    sh.glow(0, 120, 300, (255, 120, 60), 0.26 * alarm)
    return sh


LAND_F = [54, 54.5, 55, 55.5, 56, 56.25, 56.75, 57.25, 57.75, 58.25, 58.75, 59.25]                 # film beats; the score plays a note on each
LAND = [(story(t), x) for t, x in zip(LAND_F, (-96, 22, 100, -40, 150, -126, 40, 78, -20, 136, -84, 8))]


# ================================================ 6. the answer ================================================
class Turned:
    """draw parts of a figure turned by an angle, without ever rotating pixels"""

    def __init__(self, A, rot=0.0):
        self.A, self.r, self.c, self.s = A, rot, math.cos(rot), math.sin(rot)

    def p(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        return np.c_[P[:, 0] * self.c - P[:, 1] * self.s, P[:, 0] * self.s + P[:, 1] * self.c]

    def ball(self, x, y, rx, ry, pal, rot=0.0, **kw):
        q = self.p((x, y))[0]
        self.A.ball(q[0], q[1], rx, ry, pal, rot=rot + self.r, **kw)

    def tube(self, P, r, pal, **kw):
        self.A.tube(self.p(P), r, pal, **kw)

    def line(self, P, col, w):
        self.A.line(self.p(P), col, w)


CREAM, SUN, PLUM = px.ramp((252, 236, 206), 9, sh=(150, 84, 120), hi=(255, 255, 252)), px.ramp((255, 190, 58), 9, sh=(176, 62, 56), hi=(255, 250, 190)), px.ramp((92, 46, 104), 9, sh=(30, 10, 48), hi=(214, 160, 220))
BINK = (56, 16, 50)
ANG = 40


@lru_cache(None)
def ring(kind, r, a):
    """a thin slice of the body: lit like a soft tube, so a hundred of them make one smooth animal. a = direction it points, in 1/40 turns"""
    A = px.Art(-r - 2, -r - 2, r + 2, r + 2)
    X, Y = A.grid()
    t = a * 2 * math.pi / ANG
    q = np.hypot(X, Y) / r
    if kind == 'edge':
        A.blend(full(A), np.hypot(X, Y) < r + 1.3, BINK)
        return big(A.image())
    v = (-X * math.sin(t) + Y * math.cos(t)) / r                                # -1 .. 1 across the body
    nx, ny, nz = -math.sin(t) * v, math.cos(t) * v, np.sqrt(np.clip(1 - v * v, 0, 1))
    lam = np.clip(nx * px.L[0] + ny * px.L[1] + nz * px.L[2], -0.3, 1)
    A.blend(full(A), q < 1, px.tone(0.26 + 0.70 * lam + 0.22 * (lam > 0.965), {'cream': CREAM, 'sun': SUN, 'plum': PLUM}[kind]))
    return big(A.image())


@lru_cache(None)
def foot(far):
    A = px.Art(-6, -8, 6, 7)
    A.tube([(0, -6), (0.4, 0), (-1.4, 3.4)], [3.6, 3.0, 2.3], PLUM, amb=0.12 if far else 0.30, dif=0.4 if far else 0.72)
    A.outline(BINK)
    return big(A.image())


@lru_cache(None)
def head(mood, yaw, tilt, sway, blink=0):
    """the face. yaw -4 looks left .. 0 at us .. 4 right; tilt and sway (of the feelers) in small steps. mood: calm, want, bite, shock, cry"""
    A = px.Art(-46, -52, 46, 34)
    T = Turned(A, tilt * 0.07)
    w = yaw / 4
    for s_ in (-1, 1):                                                       # feelers, bending behind the movement
        bx = s_ * 9 + w * 5
        up_ = {'shock': 1.25, 'cry': 0.86}.get(mood, 1.0)
        c = px.curve([(bx, -14), (bx + s_ * 3 + sway * 0.7, -23 * up_ - 1), (bx + s_ * (8 if mood != 'cry' else 13) + sway * 2.0, -31 * up_ + 0)], 12)
        T.tube(c, np.linspace(2.2, 1.5, len(c)), PLUM)
        T.ball(c[-1][0], c[-1][1], 3.9, 3.9, SUN, spec=0.10)
    T.ball(0, 0, 22.5, 20.5, SUN, amb=0.32, dif=0.68)                              # skull
    T.ball(w * 9, 6.5, 15.5, 11.5, px.ramp((255, 224, 146), 8, sh=(206, 104, 70), hi=(255, 252, 226)), amb=0.42, dif=0.52)     # soft muzzle
    for s_ in (-1, 1):
        k = 1 - 0.42 * max(0, -s_ * w)                                        # the far side of a turned face is narrower
        x = s_ * 14.5 * k + w * 9
        if abs(x) < 21:
            T.ball(x, 7.5, 4.4 * k, 2.9, px.ramp((255, 128, 112), 4, sh=(230, 90, 90), hi=(255, 170, 150)), amb=0.5, alpha=170)       # cheeks
        ex, ey = s_ * 8.6 * k + w * 9.5, -4.0
        if mood == 'cry':                                                    # squeezed shut
            d = -s_
            T.line([(ex + d * -4.6, ey - 4.2), (ex + d * 3.4, ey), (ex + d * -4.6, ey + 4.0)], BINK, 1.25)
            continue
        if blink:
            T.line(px.curve([(ex - 5 * k, ey), (ex, ey + 2.4), (ex + 5 * k, ey)], 8), BINK, 1.1)
            continue
        big_ = {'shock': 1.22, 'want': 1.10}.get(mood, 1.0)
        T.ball(ex, ey, 7.4 * k * big_ + 1.1, 9.0 * big_ + 1.1, np.array([BINK] * 2, np.uint8))
        T.ball(ex, ey, 7.4 * k * big_, 9.0 * big_, px.ramp((250, 246, 255), 5, sh=(190, 160, 210), hi=(255, 255, 255)), amb=0.62, dif=0.4)
        if mood == 'shock':
            T.ball(ex + w * 1.5, ey, 2.0 * k, 2.3, np.array([BINK] * 2, np.uint8))
        else:
            px_ = ex + w * 2.6 * k
            T.ball(px_, ey + 1.0, 5.0 * k, 6.4 * big_, px.ramp((70, 30, 70), 5, sh=(24, 6, 36), hi=(150, 80, 130)), amb=0.2)
            T.ball(px_ - 1.7, ey - 2.2, 1.9, 2.2, np.array([(255, 255, 255)] * 2, np.uint8))
            T.ball(px_ + 1.6, ey + 3.4, 1.1, 1.1, np.array([(255, 236, 250)] * 2, np.uint8))
    for s_ in (-1, 1):                                                       # brows do half the acting
        k = 1 - 0.42 * max(0, -s_ * w)
        x = s_ * 8.6 * k + w * 9.5
        dy, sl = {'calm': (-15.5, 0.0), 'want': (-18, -1.2), 'bite': (-15, 0.5), 'gape': (-19, 1.0), 'shock': (-20, -2.0), 'cry': (-11.5, 2.6)}[mood]
        T.line([(x - 4.2 * k, dy + (sl if s_ < 0 else -sl)), (x + 4.2 * k, dy + (-sl if s_ < 0 else sl))], (120, 44, 60), 1.15)
    mx, my = w * 11.5, 10.5
    RED = px.ramp((200, 50, 76), 5, sh=(80, 10, 50), hi=(255, 140, 140))
    if mood == 'calm':
        T.line(px.curve([(mx - 4.5, my - 0.8), (mx, my + 1.9), (mx + 4.5, my - 0.8)], 10), BINK, 0.95)
    elif mood == 'want':
        T.ball(mx, my + 1, 5.6, 4.8, np.array([BINK] * 2, np.uint8))
        T.ball(mx, my + 1.2, 4.5, 3.7, RED)
        T.ball(mx, my + 3.2, 3.2, 1.8, px.ramp((255, 150, 150), 3), amb=0.6)
    elif mood == 'gape':
        T.ball(mx, my + 2.0, 9.0, 8.4, np.array([BINK] * 2, np.uint8))
        T.ball(mx, my + 2.2, 7.8, 7.2, RED)
        T.ball(mx, my + 5.6, 5.4, 2.8, px.ramp((255, 150, 150), 3), amb=0.6)
    elif mood == 'bite':
        T.line([(mx - 3.6, my), (mx + 3.6, my)], BINK, 1.1)
    elif mood == 'shock':
        T.line([(mx - 5.4, my + 1), (mx - 2.7, my - 1.2), (mx, my + 1), (mx + 2.7, my - 1.2), (mx + 5.4, my + 1)], BINK, 1.0)
    else:                                                                    # wailing
        T.ball(mx, my + 2.4, 7.2, 6.6, np.array([BINK] * 2, np.uint8))
        T.ball(mx, my + 2.8, 6.0, 5.4, RED)
        T.ball(mx, my + 5.8, 4.2, 2.2, px.ramp((255, 150, 150), 3), amb=0.6)
    A.outline(BINK)
    return big(A.image())


# ---- its road: in from the right behind, a turn towards us, out along the front edge of the board
FARY, NEARY, XT = 186.0, 208.0, 58.0
IN, BEND = 262 - XT, math.pi * 15.5


def road(q):
    """where it is after q steps, and which way it looks"""
    if q < IN:
        return 262 - q, FARY, math.pi
    if q < IN + BEND:
        a = (q - IN) / BEND * math.pi
        return XT - 19 * math.sin(a), (FARY + NEARY) / 2 - (NEARY - FARY) / 2 * math.cos(a), math.pi - a
    return XT + q - IN - BEND, NEARY, 0.0


def steps(b):
    """how far it has come. It creeps in with little pauses, and leaves as fast as it can"""
    if b < 67.35:
        u = clamp((b - 62.2) / 2.7)
        return (IN - 6) * (u + 0.028 * math.sin(u * 6 * math.pi) * -1) if u < 1 else IN - 6
    v = b - 67.35
    return IN - 6 + 40 * v + 34 * v * v


@lru_cache(None)
def bitten():
    """the board where the slice has been: three bites out of its edge"""
    A = px.Art(-14, 166, 22, 208)
    X, Y = A.grid()
    n = np.min([np.hypot(X - x, (Y - y) * 1.35) - r_ for x, y, r_ in ((13, 184, 10), (16, 193, 9), (8, 190, 9))], 0)
    n = np.where(((X - 84) / 100) ** 2 + ((Y - 172) / 32) ** 2 < 1, 9, n)      # not out of the other slice
    k = light_().convert('RGB')
    tex = np.asarray(k.resize((k.width // 3, k.height // 3), Image.NEAREST))[(Y - 62).astype(int), (X + 300).astype(int)]
    A.blend(full(A), n < 0, tex)
    A.blend(full(A), (n < 0) & (n > -2.2) & (X < 13), (196, 84, 160))
    A.blend(full(A), (n < -2.2) & (n > -4.2) & (X < 9), (246, 214, 240))
    A.blend(full(A), (n >= 0) & (n < 1.2) & (X < 12), (96, 24, 84))
    return big(A.image()), A.x0, A.y0


def bug(sh, b):
    """a hungry visitor: strolls in, sees supper, leans back, bites (66), freezes, bursts into tears, and is gone"""
    if not 62.2 < b < 71.0:
        return
    if b >= 65.97:
        q_ = bitten()
        sh.put(*q_)
    N, gap = 23, 5.6
    q = steps(b)
    speed = (steps(b + 0.05) - steps(b - 0.05)) / 0.1
    moving = clamp(speed / 40)
    lean = keys(b, (64.9, 0.0), (65.55, 9.0), (65.68, 9.0), (66.0, -25.0), (66.22, -23.0), (66.6, 6.0), (67.0, 5.0), (67.4, 0.0))              # back, then snap forward
    rear = keys(b, (65.0, 0.0), (65.55, 9.0), (65.95, 2.0), (66.15, 3.0), (66.5, 22.0), (66.95, 21.0), (67.4, 5.0), (67.8, 0.0))
    shake = math.sin(b * 44) * 1.3 * seg(b, 66.2, 66.35) * (1 - seg(b, 66.95, 67.3))
    P = []
    for i in range(N):
        x, y, d = road(q - (i + 3.0) * gap)
        hump = 5.6 * moving * max(0.0, math.sin(q * 0.085 + i * 0.52)) ** 2          # the wave runs with the ground it covers, so it never skates
        f = max(0.0, 1 - i / 9) ** 2
        P.append([x + lean * f + shake * f, y - hump - rear * f, d, hump + rear * f, i])
    size = lambda i: (13.4 - 4.6 * max(0, (i - 15) / 7) ** 2) + 0.9 * math.cos(i * math.pi / 2)
    for i in range(0, N, 3):                                                 # it stands on the board
        x, y, d, up_, _ = P[i]
        sh.tint(x + 3, road(q - (i + 3) * gap)[1] + 14, 19, 6, (70, 22, 40), 0.42)
    order = sorted(P, key=lambda p: (round(road(q - (p[4] + 3) * gap)[1] / 4), -p[4]))
    lanes = {}
    for p in order:
        lanes.setdefault(round(road(q - (p[4] + 3) * gap)[1] / 4), []).append(p)
    hx, hy, hd = road(q)
    front = P[0]
    tx = -4 * math.cos(math.pi - hd) if hd > 0 else 4
    yaw = int(round(clamp(math.cos(hd) * 4.4, -3, 3)))
    if 65.95 < b < 67.35:
        yaw = int(round(lerp(-3, 0, ease((b - 66.15) / 0.45))))
    for _, group in sorted(lanes.items()):
        for far in (True, False):
            for p in group:                                                  # little feet, planted while their part of the body is down
                i = p[4]
                if i % 3 == 1 and i < 20:
                    lift = 4.2 * moving * max(0, math.sin(q * 0.17 + i + (1.6 if far else 0)))
                    sh.sprite(foot(far), p[0] + (3.4 if far else 0), road(q - (i + 3) * gap)[1] + 12.5 - lift - (2.0 if far else 0) - (p[3] if i < 5 and rear > 6 else 0))
            if far:
                for p in group:
                    sh.sprite(ring('edge', int(round(size(p[4]))), 0), p[0], p[1])
                for a_, b_ in zip(group, group[1:]):                          # fill between the rings so the outline is one line
                    if abs(a_[4] - b_[4]) == 1:
                        sh.sprite(ring('edge', int(round(size(a_[4]))), 0), (a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2)
                for p in group:
                    i = p[4]
                    j = min(N - 1, i + 1)
                    k_ = max(0, i - 1)
                    a = math.atan2(P[k_][1] - P[j][1], P[k_][0] - P[j][0])
                    if abs(P[k_][0] - P[j][0]) < 2.5:
                        a = 0.0
                    ai = int(round(a * ANG / 2 / math.pi)) % ANG
                    for o in (0.5, 0.0):
                        n = P[min(N - 1, i + 1)]
                        kind = ('sun', 'plum', 'cream', 'plum')[i % 4] if o == 0 else ('sun', 'plum', 'cream', 'plum')[i % 4]
                        sh.sprite(ring(kind, int(round(size(i))), ai), lerp(p[0], n[0], o), lerp(p[1], n[1], o))
    mood = 'calm' if b < 64.75 else 'want' if b < 65.62 else 'gape' if b < 65.97 else 'bite' if b < 66.17 else 'shock' if b < 66.98 else 'cry'
    blink = int(mood == 'calm' and (63.3 < b < 63.42 or 64.3 < b < 64.42))
    nod = 1.3 * math.sin(q * 0.17) * moving
    X = front[0] + (12 if hd < 0.5 else -12 if hd > 2.6 else -12 * math.cos(math.pi - hd)) + lean * 0.25
    Y = front[1] - 10 + nod - rear * 0.28
    sway = int(round(clamp(speed / 28 * (1 if hd > 1.6 else -1) + 1.6 * math.sin(b * 5) - lean * 0.10, -4, 4)))
    tilt = int(round(clamp(-lean * 0.10 + 1.2 * math.sin(b * 3.1) * (mood == 'want') + (2 * math.sin(b * 9) if mood == 'cry' else 0), -4, 4)))
    if b > 66.0:                                                             # onion juice and gas, right in the face
        sx, sy = 14, 187
        for i in range(26):
            g = R(3560 + i)
            v = (b - 66.0 - 0.10 * g.random()) / g.uniform(0.7, 1.2)
            if 0 < v < 1:
                a = g.uniform(-2.5, -0.5)
                d = g.uniform(24, 58) * eout(v)
                sh.sprite(dot('juice' if i % 2 else 'lime', max(2, int(g.uniform(5, 10) * (1 - v) ** 0.5))), sx + d * math.cos(a), sy + d * math.sin(a) + 42 * v * v)
    sh.sprite(head(mood, yaw, tilt, sway, blink), X + shake, Y + 9)
    if b > 66.0:
        for i in range(20):
            g = R(3700 + i)
            v = (b - 66.02 - 0.5 * g.random()) / 1.9
            if 0 < v < 1:
                sh.sprite(dot('gas', int(g.uniform(18, 38) * math.sin(math.pi * v ** 0.7)) + 3), 14 + g.normal(0, 13) + 18 * v, 178 - 58 * v + g.normal(0, 7))
    if mood == 'cry':                                                        # they well up in the eyes, run down the cheeks and drip off
        w = yaw / 4
        for sg in (-1, 1):
            k = 1 - 0.42 * max(0, -sg * w)
            ex, ey = X + shake + sg * 8.6 * k + w * 9.5, Y + 7
            for i in range(4):
                v = (b * 1.9 + i / 4 + (0.13 if sg > 0 else 0)) % 1
                if b - 67.0 < v * 0.5:
                    continue
                sh.sprite(dot('tear', int(5 + 4 * min(1, v * 3))), ex + sg * (2.5 + 5 * v), ey + 25 * v ** 1.5)


def splash(sh, b, t, x, y):
    """the tear lands on the board"""
    u = b - t
    if u < 0:
        k = (b - 60) / (t - 60)
        sh.sprite(dot('tear', 17), lerp(33, x, k), lerp(-84, y - 4, k * (0.35 + 0.65 * k)))
        return
    if u > 5:
        return
    A = px.Art(x - 70, y - 20, x + 70, y + 20)
    X, Y = A.grid()
    wet = np.hypot((X - x) / 13, (Y - y) / 3.6) + 0.10 * np.sin(np.arctan2(Y - y, X - x) * 5)
    k = eout(u / 0.6)
    fade = 1 - seg(u, 1.6, 2.8)
    A.blend(full(A), wet < k, (170, 222, 250), int(120 * fade))
    A.blend(full(A), (wet < k) & (wet > k - 0.16) & (Y < y), (255, 255, 255), int(210 * fade))
    r = np.hypot((X - x) / 24, (Y - y) / 6)
    q = eout(u / 0.9)
    A.blend(full(A), (np.abs(r - q) < 0.045), (236, 250, 255), int(170 * (1 - q)))
    sh.art(A)
    for i in range(5):
        g = R(480 + i)
        v = u / 0.7
        if v < 1:
            sh.sprite(dot('tear', max(2, int(g.uniform(3, 8) * (1 - v) ** 0.4))), x + (i - 2 + g.uniform(-0.5, 0.5)) * 10 * v, y - g.uniform(8, 30) * v * (1 - v) * 2 + 2 * v)
# ================================================ the film ================================================


STEPS = [(9, 24), (24, 30.5), (30.5, 44), (44, 53), (53, 62), (62, 78)]


def ladder(im, t, film=None):
    """six steps and a question mark: everyone can see that something is still to come"""
    a = min(seg(film, 8.0, 8.5), 1 - seg(film, 81.2, 81.9))
    if a <= 0:
        return
    y, x0, w, g = 176 - 60 * (1 - eout(a)), 72, 116, 8
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0 - 8, y - 16, x0 + 7 * w + 2, y + 16], 16, fill=NIGHT)
    won = t >= SNAP                                                          # with his hair
    pulse = 0.5 + 0.5 * math.cos((film or t) * math.pi * 2)
    mix = lambda p, q, k: tuple(int(lerp(u, v, k)) for u, v in zip(p, q))
    for i, (t0, t1) in enumerate(STEPS + [(81, SNAP)]):                      # the seventh is the trick: it waits, green, until the end
        x = x0 + i * w
        d.rounded_rectangle([x, y - 9, x + w - g, y + 9], 9, fill=(86, 66, 116) if i < 6 else mix((58, 78, 70), (104, 150, 60), pulse if 69 <= t < 81 else 0.2))
        k = seg(t, t0, t1)
        if k > 0:
            d.rounded_rectangle([x, y - 9, x + max(18, (w - g) * k), y + 9], 9, fill=LIME if i == 6 else YEL if k >= 1 else (255, 206, 84))
    r = 30 + (4 * pulse if 69 <= t < SNAP else 7 * math.exp(-(t - SNAP) * 1.5) if won else 0)
    x = 952
    badge = LIME if won else (255, 206, 84) if t >= 81 else mix((150, 116, 190), (232, 190, 110), pulse) if t >= 69 else (124, 92, 164)
    d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], fill=NIGHT)
    d.ellipse([x - r, y - r, x + r, y + r], fill=badge)
    f = face_of(34)
    c = '!' if won else '?'
    b_ = f.getbbox(c)
    d.text((x - (b_[0] + b_[2]) / 2, y - (b_[1] + b_[3]) / 2), c, font=f, fill=NIGHT)
    if a >= 1:                                                               # what is still to come, by name, all the time
        stamp(im, 'TRICK', 27, LIME if won else (255, 206, 84) if t >= 81 else (214, 190, 240), x - wide('TRICK', 27) / 2, y + 40)


FAST = [82, 83, 84, 85, 86]                                                  # the score plays these
SLOW = 90.5
SNAP = 92.0                                                                  # he gets it: ? becomes !


def swipe(im, t):
    """a broad band runs across at 87: second try"""
    u = (t - 86.72) / 0.56
    if not 0 < u < 1:
        return
    d = ImageDraw.Draw(im)
    x = lerp(-1500, 1500, u)
    for dx, col in ((-70, YEL), (0, NIGHT), (1330, YEL)):
        w = 70 if col == YEL else 1330
        d.polygon([(x + dx + 260, 0), (x + dx + 260 + w, 0), (x + dx + w - 60, im.height), (x + dx - 60, im.height)], fill=col)


def asks(f):
    """film 64..68: the hungry animal is HIM. He is caught, offended, and begs for the trick. Nothing here may feel like an end.
    His own clock t runs 78..84: he takes it in, then acts faster. Nothing is skipped"""
    u = (f - 65) / 3
    t = f + 14 if u < 0 else 79 * (2 * u ** 3 - 3 * u ** 2 + 1) + 3 * (u ** 3 - 2 * u ** 2 + u) + 84 * (3 * u ** 2 - 2 * u ** 3) + 4.5 * (u ** 3 - u ** 2)
    k = ease((t - 78) / 2.6)
    q = ease((t - 80.7) / 0.5)
    sh = room(0, lerp(-184, -188, k), lerp(lerp(1.10, 1.02, k), 1.10, q) + 0.10 * ease((t - 81.0) / 4))
    fumes(sh, t, 24, 700, 0.7)
    how = act(t, (0, 'bawl', 0, -1, 0, 10, 0, 0, 3, 5), (78.6, 'oh', 0, 0, 0, 11, 0, 0, 4, 5), (79.25, 'cross', 2, 2, 4, 10, 0, 0, 3, 4), (80.5, 'cross', -7, 6, 4, 10, -8, 7, 4, 5), (82.5, 'oh', -7, 6, 4, 11, -8, 7, 4, 5), (84.0, 'ask', 0, -3, 4, 11, 0, 0, 4, 5))
    how[3] += int(round(4 * ring_(t, 78.8) ))    # the ? on his head shakes: he really wants to know
    up = ease((t - 81.8) / 0.6)         # he lifts it and looks: rust, nicks
    kid(sh, t, -0.42 * up, how, 0, falling=[fall(9, 0, 0), fall(9, 1, 1)], nod=-4 * ring_(t, 78.6))
    weep(sh, t, 76.6, how, 0.5, 0, 1.15)
    if t > 82.2:                                                             # crumbs of rust
        for i in range(9):
            v = (t - 82.7 - 0.2 * i) / 0.8
            if 0 < v < 1:
                sh.sprite(dot('gold', int(5 * (1 - v) + 1)), -62 + 11 * i % 60 + 3 * v, 66 + 40 * v * v)
    im = sh.finish()
    label(im, f, 63.6, 65.8, 'LIKE YOU!', (540, 330), None, YEL, 13)
    two(im, f, 65.75, 68.6, "HERE'S", 'THE TRICK:', 290, WHITE, LIME, 8, 0.05)
    return im


def proof(t):
    """88.9..91.5 (trick beats): left as before, right as now. The labels are the caption here"""
    w = S.OW // 2
    a, b_ = trick(82.6 + (t - 88.9), True), trick(t, True)
    im = Image.new('RGB', a.size)
    im.paste(a.crop((w // 2 + 10, 0, w // 2 + 10 + w, a.height)), (0, 0)), im.paste(b_.crop((w // 2 + 10, 0, w // 2 + 10 + w, a.height)), (w, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([w - 5, 0, w + 4, im.height], fill=NIGHT)
    k = eout((t - 88.9) / 0.3)
    for rows, x, c in ((('DULL', '+ FAST'), 292, (255, 150, 150)), (('SHARP', '+ SLOW'), 778, LIME)):
        for n, s_ in enumerate(rows):
            stamp(im, s_, 84, c if n else WHITE, x - wide(s_, 84) / 2, 330 + 118 * n + 40 * (1 - k))
    clock(im, 'THE TRICK')
    return im


def trick(t, bare=False):
    """81..94: how to stop it. Badly, then well"""
    if 88.9 <= t < 91.5 and not bare:
        return proof(t)
    bad = t < 87
    cs, drop, rise = (FAST, 0.42, 0.50) if bad else ([SLOW], 3.4, 9)
    near = True if bare else 82.9 <= t < 85.0 if bad else t < 91.5
    if bad:
        cam = (0, 104 + 1.5 * math.sin(t * 41) * math.exp(-((t - 82.9) % 1.0) * 3), lerp(1.95, 2.10, (t - 82.9) / 2.1)) if near else (0, -116, lerp(0.74, 0.75, (t - 81) / 6))
    else:                                                                    # one long look at the clean cut, then back to his face for the !
        cam = (0, 104, lerp(1.95, 2.18, ease((t - 87) / 4.6))) if t < 91.5 else (0, -116, 0.74)
    sh = room(*cam)
    if bad:
        fumes(sh, t, 24, 12900, 0.3 + 0.7 * seg(t, 82.2, 85), 50, 420)
    c = next((c for c in cs if t < c + rise), cs[-1])
    u = t - c
    if u < 0:
        p = clamp(1 + u / drop) ** (1.5 if bad else 1.0)
    else:
        p = 1 - ease(u / rise) if bad else 1 - ease((u - 1.1) / 1.5)
    hit = max([math.exp(-(t - q) * 2.2) * (t >= q) for q in cs] + [0])
    n = sum(t >= q for q in cs)
    if bad:
        how = act(t, (0, 'oh', -7, 6, 4, 11, -8, 7, 4, 5), (81.4, 'cross', -2, 11, 0, 10, 0, 9, 2, 3), (82.05, 'cry', 0, 6, 3, 10, 0, 6, 4, 4), (82.95, 'bawl', 3, -1, 4, 10, 0, 0, 4, 5))
        nod, shake, mark = 6 * hit, 2.4 * math.sin(t * 17) * seg(t, 82.9, 83.4), 0
        how[3] += int(round(4 * math.sin(t * 6.283) * seg(t, 82.9, 83.4)))
        drops = [fall(9, 0, 0), fall(9, 1, 1)] + [fall((t - q) / 0.8, (i + 2) % 5, i % 2, i * 37 % 13 - 6, 2 + i // 2) for i, q in enumerate(cs) if t >= q]
        lying, front = ((3, 0), (4, 1)), n % 5
    else:
        how = act(t, (0, 'calm', -2, 13, 0, 10, 0, 9, 0, 0), (91.5, 'calm', 0, 2, 0, 10, 0, 2, 0, 0), (SNAP - 0.1, 'oh', 0, 0, 0, 11, 0, 0, 0, 0), (92.35, 'grin', 0, -3, 0, 10, 0, 0, 0, 0))
        nod, shake, mark = 1.5 * hit - 6 * math.sin(math.pi * clamp((t - SNAP) / 0.62)) + 5 * ring_(t, SNAP + 0.62), 0, sign(t, None, SNAP)
        how[3] += int(round(5 * ring_(t, SNAP)))
        drops = [fall(t - SLOW, 4, 1, -4, 0)] if n else []
        lying, front = ((3, 0),), 0 if n else 4
    kid(sh, t, p, how, mark, front, u < 0, 1 if bad else 0, nod, shake, lying, drops)
    if bad:
        for i, q in enumerate(cs):
            spray(sh, t, q, 60, 2.6, 12000 + 100 * i)
        weep(sh, t, 78.5, how, 0.40 if t < 82.9 else 0.24, nod, 1.2)
    else:
        gl = math.exp(-((t - 87.7) / 0.30) ** 2)                              # the edge catches the light once
        if gl > 0.05:
            sh.glow(lerp(-30, 40, seg(t, 87.1, 88.3)), 74, 26, (255, 255, 255), 0.9 * gl)
        for i in range(8):
            g = R(12800 + i)
            v = (t - 87.8 - 0.36 * i) / 1.3
            if 0 < v < 1:
                sh.sprite(dot('juice', int(g.uniform(3, 6) * (1 - v) ** 0.4 + 1)), 2 + g.uniform(-20, 20) * (1 + 0.3 * v), 100 - 12 * v + 18 * v * v)
        if SNAP < t < SNAP + 1.6:                                            # sparks round the !
            v = (t - SNAP) / 1.6
            for i in range(10):
                a = i * math.pi / 5 + 0.3
                sh.sprite(dot('gold', int(11 * (1 - v) + 1)), 2 + (28 + 46 * eout(v)) * math.cos(a), -252 + (44 + 40 * eout(v)) * math.sin(a))
    im = sh.finish()
    if near:
        Y_ = np.arange(im.height)[:, None, None]
        a_ = 0.74 * np.clip((640 - Y_) / 150, 0, 1)
        im = Image.fromarray((np.asarray(im, float) * (1 - a_) + np.array([22, 20, 62.0]) * a_).astype(np.uint8))
    if bare:
        return im
    swipe(im, t)
    clock(im, 'THE TRICK')
    if bad:
        two(im, t, 81.1, 86.95, 'DULL + FAST', '= MORE SPRAY', 290, WHITE, (255, 150, 150), 8, 0.5)
    else:
        if t < 88.9:
            label(im, t, 86.9, 90, 'SHARP + SLOW', (540, 330), None, LIME, 10)
        else:
            two(im, t, 91.1, 93.9, 'SHARP + SLOW', '= LESS SPRAY', 290, WHITE, LIME, 8, 0.1)
    return im


MORE = 4                                                                     # trick() has its own clock, 4 beats behind the long cut
# The film was first made 100 beats long. Every scene still lives at its old beat ("long cut"); this list says what is shown when, and what is left out:
# (beat in the film, from, to). Everything before 8 and after 81 is made for the short cut only: hook(), again().
CUT = [(8, 9, 12), (11, 13, 18), (16, 21, 24), (19, 24, 28), (23, 31, 36), (28, 37, 40), (31, 41, 44), (34, 45, 53), (42, 54, 62), (50, 62, 67), (55, 68, 77), (64, 78, 80), (66, 82, 84), (68, 85, 98)]


def long_(t):
    for n, a, b in CUT:
        if n <= t < n + b - a:
            return a + t - n


def frame(t):
    t = t % BEATS
    if t < 8:
        return hook(t)
    if t >= 81:
        im = again(t)
        ladder(im, 94, t)
        return im
    q = long_(t)
    if 78 <= q < 81 + MORE:
        im = asks(t)
        ladder(im, 78 + (t - 64) * 0.65, t)
        return im
    q = q if q < 78 else q - MORE
    im = trick(q) if 78 <= q else scene(q)
    ladder(im, q, t)
    return im


HACK = [0, 1, 2, 3, 4]                                                       # five wild chops; the score plays them


def hook(t):
    """0..8: no quiet start. The spray is already in his face; then the accusation"""
    c = next((c for c in HACK if t < c + 0.5), HACK[-1])
    u = t - c
    p = clamp(1 + u / 0.42) ** 1.5 if u < 0 else 1 - ease(u / 0.5)
    n = sum(t >= c_ for c_ in HACK)
    hit = max([math.exp(-(t - c_) * 2.4) * (t >= c_) for c_ in HACK])
    z, cam = lerp(0.80, 0.76, ease(t / 3)), (1.6 * math.sin(t * 43) * hit * (t < 5), lerp(-80, -84, ease(t / 3)) + 1.6 * math.cos(t * 37) * hit * (t < 5))
    if t > 7:
        z = z * (12.5 / 0.76) ** ein(t - 7)
        cam = keys(t, (7, (0, -84)), (7.7, (3, 116)))
    sh = room(*cam, z)
    fumes(sh, t, 24, 12900, 0.35 + 0.65 * seg(t, 0, 2.5), 50, 420)
    how = act(t, (0, 'bawl', 3, -2, 4, 10, 0, 0, 3, 5), (4.55, 'oh', -2, 0, 0, 11, 0, 0, 4, 5), (5.5, 'ask', 0, -2, 4, 11, 0, 0, 4, 5))
    shake = 2.4 * math.sin(t * 17) * (1 - seg(t, 4.3, 4.6))
    how[3] += int(round(4 * math.sin(t * 6.283) * (1 - seg(t, 4.3, 4.6)) + 7 * ring_(t, 1.15)))
    nod = 5 * hit + 5 * ring_(t, 1.15)
    kid(sh, t, p, how, sign(t, 0.4), n % 5, u < 0, 1, nod, shake, ((3, 0), (4, 1)), [fall((t - c_) / 0.8, (i + 1) % 5, i % 2, i * 37 % 13 - 6, 1 + i // 2) for i, c_ in enumerate(HACK) if t >= c_])
    for i, c_ in enumerate(HACK):
        spray(sh, t, c_, 70, 2.9, 15000 + 100 * i)
    weep(sh, t, -1.4, how, 0.22 if t < 4.5 else 0.4, nod, 1.25)
    for i in range(34):                                                      # drops that fly at us
        g = R(15900 + i)
        c_ = HACK[i % 5]
        v = (t - c_ + 0.25 - 0.2 * g.random()) / g.uniform(0.55, 0.95)
        if 0 < v < 1:
            a, d = g.uniform(-2.95, -0.2), g.uniform(120, 260) * v ** 1.4
            q = int(g.uniform(10, 30) * (0.35 + 1.9 * v ** 2)) // 2 * 2
            sh.sprite(dot('juice' if i % 3 else 'lime', q), 2 + d * math.cos(a), 96 + d * math.sin(a) + 30 * v * v)
    im = sh.finish()
    two(im, t, -1, 3.36, 'WHY DO ONIONS', 'MAKE YOU CRY?', 205, WHITE, YEL, 10)
    two(im, t, 3.4, 7.08, 'THEY SPRAY YOU', 'AT UP TO 90 MPH!', 205, WHITE, (255, 150, 150), 10, 0.1)
    return im


def again(t):
    """81..83: the hair comes down, he is very pleased with himself, chops like before - and there it is again"""
    k = ease((t - 81.0) / 1.9)
    sh = room(0, lerp(-139 + 23, -80, k), lerp(0.74, 0.80, k))
    u = t - 83
    p = -0.35 * ease((t - 81.7) / 0.7) if u < -0.42 else lerp(-0.35, 1, clamp(1 + u / 0.42) ** 1.5)
    how = act(t, (0, 'grin', 0, -3, 0, 10, 0, 0, 0, 0), (81.7, 'proud', 3, 0, 3, 9, 3, 2, 1, 1), (82.15, 'cry', 0, 1, -3, 10, 0, 3, 4, 4))
    v = 1 - ease((t - 81.1) / 0.55)
    mark = 8 if v > 0.999 else 200 + int(round(20 * v))
    kid(sh, t, p, how, mark, 0, True, 0, 5 * ring_(t, 81.6) - 3 * math.sin(math.pi * seg(t, 82.0, 82.6)), 0)
    if t > 81.75:                                                            # mostly
        weep(sh, t, 81.75, how, 0.3, 0, 1.25)
    spray(sh, t, 83, 70, 2.9, 15000)
    im = sh.finish()
    two(im, t, 80.75, 90, 'WELL...', 'MOSTLY.', 290, WHITE, YEL, 9, 0.5)
    return im


def glide(f, f0, b0, m0, f1, b1, m1):
    """story beat between two moments of the film, without a skip: leaves b0 at speed m0, arrives at b1 at speed m1"""
    d = f1 - f0
    u = clamp((f - f0) / d)
    return b0 * (2 * u ** 3 - 3 * u ** 2 + 1) + d * m0 * (u ** 3 - 2 * u ** 2 + u) + b1 * (3 * u ** 2 - 2 * u ** 3) + d * m1 * (u ** 3 - u ** 2)


def meet(f):
    """film beat 19..24 -> story beat of the burst: slow motion while the number is read, then faster and faster until the two meet. Nothing is skipped"""
    if f < 22:
        return story(f + 5)
    u, p0, m0 = (f - 22) / 2, story(27.0), 0.408 * 2
    return p0 * (2 * u ** 3 - 3 * u ** 2 + 1) + m0 * (u ** 3 - 2 * u ** 2 + u) + 28 * (3 * u ** 2 - 2 * u ** 3) + 2 * (u ** 3 - u ** 2)


def scene(t):
    b = story(t)
    f = t - 5 if t < 28 else t - 8                                           # film beat, for the burst
    if 24 <= t < 32:
        b = meet(f)
    elif 21 <= t < 22:                                                       # the blade comes down into the picture first
        b = glide(t, 21, 18.5, 3.5, 22, 22, 1)
    elif 37 <= t < 44:                                                       # the piece flies over to the second one
        f = t - 9 if t < 40 else t - 10
        b = f + 5 if f < 29.5 else f + 6 if f >= 31.7 else glide(f, 29.5, 34.5, 1, 31.7, 37.7, 1)
    if b < 18:                                                               # ---- calm: the cells, then one of them
        if b < 13:
            z, c = lerp(2.9, 1.12, eout((b - 9) / 2.2)), (lerp(14, 4, ease((b - 9) / 4)), lerp(-52, -66, ease((b - 9) / 4)))
        else:
            z, c = lerp(1.92, 2.12, ease((b - 13) / 5)), (lerp(-7, 6, ease((b - 13) / 5)), SURF + 78)
        q = max([math.exp(-(b - q_) * 3.2) * (b >= q_) for q_ in THUDS] + [0])
        c = (c[0], c[1] + 2.6 * q * math.sin((b % 1.0) * 11))      # somewhere above, he is chopping: the cells shake
        sh, _ = inside(b, *c, z)
        im = sh.finish()
        if b > 10.5:                                                         # and a shadow falls on them, longer each time
            q = 0.5 * seg(b, 10.5, 11.5) + 0.5 * seg(b, 14.6, 17.6)
            Y_ = np.linspace(0, 1, im.height)[:, None, None]
            a_ = np.clip(0.62 * q - Y_ * 0.9, 0, 0.55)
            im = Image.fromarray((np.asarray(im, float) * (1 - a_) + np.array([24, 8, 40.0]) * a_).astype(np.uint8))
        clock(im, 'THE CELL')
        two(im, b, 9.05, 11.98, 'EVERY CELL KEEPS', 'TWO THINGS APART', 300, WHITE, YEL, 8, 0.1)
        if b >= 13:
            P = sh.dots[0]
            for b0, b1, kind, mid, text, col in ((13.1, 15.45, 'gold', 14.3, 'AN INGREDIENT', GOLD), (15.55, 17.95, 'sky', 16.7, 'AND A TRIGGER', SKY)):
                if b0 <= b < b1:
                    j = named(kind, mid)
                    label(im, b, b0, b1, text, (540, 300), sh.at(P[0, j], P[1, j] - 5), col, 9, center=True)
        return im
    if b < 24:                                                               # ---- the knife leans on it
        z = keys(b, (18, 1.30), (24, 1.72))
        c = (0, keys(b, (18, SURF + 22), (21, SURF + 46), (24, SURF + 58)))
        sh, tip = inside(b, *c, z)
        im = sh.finish()
        clock(im, 'THE CELL')
        label(im, t, 20.95, 24.0, 'THE KNIFE PRESSES...', (540, 300), None, YEL, 8, center=True)
        return im
    if b < 32:                                                               # ---- the burst
        u = b - 24
        if b < 30:                                                           # back to see it burst, then one push in to where they meet
            k = ease((f - 22.5) / 2.3)
            z = (lerp(1.72, 1.02, eout(u / 2.0)) + 0.014 * (f - 19)) ** (1 - k) * lerp(2.15, 2.50, ease((b - 28) / 2)) ** k
            c = (0, lerp(lerp(SURF + 58, -86, eout(u / 2.0)), lerp(-8, -22, ease((b - 28) / 2)), k))
        else:                                                                # and it goes over the top
            k = eout((b - 30) / 1.3)
            z, c = lerp(2.50, 1.0, k) + 0.02 * (b - 30), (0, lerp(-22, -122, k))
        if b > 31.45:                                                        # into the green: the next scene is this one, larger
            k = ein((b - 31.45) / 0.55)
            z, c = z * 5.0 ** k, (lerp(c[0], 8, ease(k * 1.6)), lerp(c[1], -30, ease(k * 1.6)))
        im = inside(b, *c, z)[0].finish()
        clock(im, 'THE BURST' if t < 30 else 'THE REACTION')
        label(im, t, 23.9, 26.0, '...UNTIL IT BURSTS!', (540, 300), None, YEL, 9, center=True)
        label(im, t, 25.95, 28.0, 'AT UP TO 90 MPH!', (540, 300), None, WHITE, 10, center=True)      # the number of the hook, where it happens
        label(im, t, 31.0, 33.6, 'NOW THE TWO MIX...', (540, 300), None, WHITE, 8, center=True)      # said before they meet, stays over the cut
        label(im, b, 29.62, 32.5, 'AND REACT!', (540, 292), None, LIME, 13, center=True)
        return im
    if b < 40:                                                               # ---- how the gas is made
        im = react(b).finish()
        clock(im, 'ZOOMED IN')
        two(im, b, 32.7, 35.98, 'THE TRIGGER CUTS', 'THE INGREDIENT', 300, SKY, GOLD, 8, 0.1)
        two(im, b, 36.8, 39.98, 'ANOTHER TRIGGER', 'TURNS IT INTO GAS', 300, (214, 170, 255), LIME, 8, 0.1)
        return im
    if b < 44:                                                               # ---- it climbs, up to the face, and into the eye
        k = ease((b - 40) / 1.15)
        w = ease((b - 43.0) / 0.7)
        z = lerp(2.5, 0.88, k) * (9.0 / 0.88) ** ein((b - 43.0) / 1.0)
        e = K.spot(30, 9, 61, 1, 1, 0)
        c = (0, lerp(100, -46, k))
        im = outside(b, lerp(c[0], e[0], w), lerp(c[1], e[1] - 6.5, w), z, haze=1.0).finish()
        clock(im, 'MOMENTS EARLIER')
        two(im, b, 41.0, 43.4, 'THE GAS', 'DRIFTS UP...', 290, LIME, WHITE, 8, 0.1)
        return im
    if b < 49:                                                               # ---- into the eye
        u = b - 44
        z = lerp(1.35, 1.03, eout(u / 1.6)) if b < 47.8 else lerp(1.03, 4.6, ein((b - 47.8) / 1.2))
        c = (2, lerp(-62, -50, eout(u / 1.6))) if b < 47.8 else keys(b, (47.8, (2, -50)), (48.9, (-34, 12)))
        o = keys(b, (44, 1.0), (45.5, 1.0), (45.75, 0.0), (46.1, 0.92), (46.6, 0.92), (47.2, 0.70), (49, 0.76))
        sh = face_shot(b, *c, z, o, 0.35 * seg(b, 46, 49), lerp(0.35, 1, seg(b, 44, 46)), (), seg(b, 45.0, 46.6))
        im = sh.finish()
        clock(im, 'THE GAS')
        two(im, b, 44.4, 47.7, '...AND LANDS', 'ON YOUR EYE', 290, WHITE, LIME, 8)
        return im
    if b < 54:                                                               # ---- the alarm
        im = nerves(b).finish()
        clock(im, 'SURFACE OF YOUR EYE' if t < 57.5 else 'THE ALARM')
        label(im, t, 54.0, 57.4, 'YOUR NERVES FEEL IT', (540, 300), None, YEL, 8, center=True)
        two(im, t, 57.7, 61.8, 'AND SOUND', 'THE ALARM!', 300, WHITE, (255, 150, 90), 8, 0.4)
        return im
    if b < 60:                                                               # ---- tears
        z = keys(b, (54, 1.22), (56, 1.02), (60, 1.06))
        c = (2, keys(b, (54, 0), (55.4, -50), (58.8, -48), (60, 30)))
        o = keys(b, (54, 0.55), (54.35, 0.78), (55.75, 0.74), (56.0, 0.0), (56.35, 0.80), (57.75, 0.74), (58.0, 0.0), (58.35, 0.84), (60, 0.92))
        water = keys(b, (54, 0.4), (55, 1.0), (57, 1.35), (60, 1.0))
        sh = face_shot(b, *c, z, o, water, 1 - ease((b - 54.5) / 4.0), RUNS)
        im = sh.finish()
        clock(im, 'THE TEARS')
        two(im, b, 54.7, 58.9, 'TEARS RUSH IN', 'TO WASH IT OUT', 290, WHITE, TEAR, 8)
        return im
    # ---- the answer, and round again
    if 65.4 <= b < 70 and t < 78:                                            # down on the board: the next guest
        sh = macro(b, lerp(44, 36, ease((b - 65.4) / 4)), 70, lerp(1.16, 1.22, ease((b - 65.4) / 4.5)), 0.6 * (1 - ease((b - 67) / 3)))
        bug(sh, b)
    elif b < 70 and t < 78:
        k = eout((b - 60) / 1.9)
        sh = outside(b, 0, lerp(-150, -116, k), lerp(1.7, 0.74, k) + 0.02 * seg(b, 62, 65.4), haze=0.9)
        splash(sh, b, 61, 4, 151)
    else:
        k = ease((t - 94.1) / 1.7)
        sh = outside(b, 0, lerp(-116, -103, k), lerp(0.74, 0.75, k), t=t)
    im = sh.finish()
    if t < 78:
        clock(im, 'THE REASON')
        two(im, b, 61.2, 65.35, "IT'S NOT THE SMELL.", "IT'S TEAR GAS.", 290, WHITE, LIME, 8, 1.2)
        two(im, b, 65.45, 68.98, 'MADE TO STOP', 'HUNGRY ANIMALS...', 290, WHITE, YEL, 8, 0.6)
    if b > 71.4:
        two(im, b, 71.4, 80, 'WHY DO ONIONS', 'MAKE YOU CRY?', 205, sc=10, gap=0.1)
    return im


def _pose(i):
    saved(f'eye{i:02d}', lambda: eye_(i / POSES)), saved(f'cleareye{i:02d}', lambda: eye_(i / POSES, False))


def prepare():
    from concurrent.futures import ProcessPoolExecutor
    kitchen(), far_kitchen(), tissue(), broth(), cornea()
    with ProcessPoolExecutor(S.WORKERS) as ex:
        list(ex.map(_pose, range(POSES + 1)))


if __name__ == '__main__':
    S.main('onion', BEATS, frame, prepare=[prepare])
