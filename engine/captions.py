"""Captions for every video: Lilita One with a dark outline and a soft shadow. Chosen over the old pixel font, which
"makes the whole video seem less professional". Words rise into place one after another and fade out.

    from captions import label, two, clock, counter, WHITE, YEL
    two(im, b, 0, 5, 'WHY DO ONIONS', 'MAKE YOU CRY?', 300)
    label(im, b, 13, 15.4, 'AN INGREDIENT', (540, 300), sh.at(x, y), GOLD, 9)        # with a line that follows a point
    clock(im, 'SLOW MOTION')

ALL words belong in x 63..1017, y 143..780: that area is clear in every app (checks/words_check.py measures it).
A line needs at least 1 second fully on screen, 1.25 when it is longer than 14 letters."""
import math, os
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from stage import seg, ease, eout, ein, lerp, clamp

HERE = os.path.dirname(os.path.abspath(__file__))
WHITE, YEL, SKY, LIME, GOLD = (255, 255, 255), (255, 226, 110), (130, 220, 255), (196, 255, 96), (255, 206, 92)


# ------------------------------------------------ words: Lilita One (free, open licence, in engine/fonts) ------------------------------------------------
NIGHT = (20, 8, 34)


@lru_cache(None)
def face_of(cap):
    """the font at the size where capitals are cap pixels tall"""
    p = os.path.join(HERE, 'fonts', 'LilitaOne.ttf')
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


def counter(im, t, t0, t1, above, top, unit):
    """a number that runs up to its value, e.g. counter(im, t, 25, 30, 'JUICE FLIES AT UP TO', 40, 'M/S'). Put it where the action is: movement gets read"""
    if not t0 <= t < t1:
        return
    label(im, t, t0, t1, above, (540, 300), None, WHITE, 7.4)
    if t > t0 + 0.4:
        n, cap = int(round(top * eout(seg(t, t0 + 0.4, t0 + 2.4)))), 172
        k = seg(t, t0 + 0.4, t0 + 0.65)
        a, u = face_of(cap).getlength(str(top)), face_of(cap).getlength(unit)
        x, y = 540 - (a + u + 0.36 * cap) / 2, 436 + 50 * (1 - eout(k))
        o = min(1, k * 1.6) * (1 - ease(seg(t, t1 - 0.5, t1)))
        stamp(im, str(n), cap, YEL, x + a - face_of(cap).getlength(str(n)), y, o)      # the digits end at the same place, so nothing wobbles
        stamp(im, unit, cap, YEL, x + a + 0.36 * cap, y, o)
