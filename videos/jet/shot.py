"""Level 20 still. python shot.py out.png {"json": "settings"}   (raw light is kept next to it as .npz)"""
import json, os, sys, time
import numpy as np
import jet as J
from city import City, QY
from geo import *
from post import finish
from render import render, look

CFG = dict(yaw=48, pitch=4, bank=99, centre=(1.2, 7.5, -25.), eye=(1.2, 3.0, 0.), target=(.2, 8.7, -25.), hfov=45, lens=.03, focus=23., fog=(.0028, .13, .85, .32), flame=.8, wet=.4,
           base=(.90, .115, .005), metal=.82, rough=.24, accent=(.015, .016, .02), bars=17., exp=1.9, seed=4, w=540, spp=64, b=5, fine=.04, key=6., soft=3.2)


def pose(c):
    y, p, k = np.radians([c['yaw'], c['pitch'], c['bank']]); f = np.array([-np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)]); h = nrm(np.cross(f, [0, 1, 0])); u0 = np.cross(h, f); u = np.cos(k) * u0 + np.sin(k) * (h if h[2] > 0 else -h); z = -f; x = np.cross(u, z)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2] = x, u, z; M[:3, 3] = np.array(c['centre']) - M[:3, :3] @ [0, 0, 10.2]; return M


def scene(c):
    mats = Mats(); C = City(mats, c['seed']); C.build(); M = pose(c); me = C.me; j = J.build(mats, c['fine']); me.add(j, M); r = mats.rows[mats['skin']]; r[0:3] = c['base']; r[4], r[5] = c['rough'], c['metal']; r[12:15] = c['accent']
    P = lambda *q: (M @ [*q, 1])[:3]
    for s in (1, -1):
        for z, e in ((18.3, 150), (20.0, 110), (22.4, 60)): C.li.point(P(s * .92, 0, z), np.array([1., .36, .09]) * e * c['flame'], .3)
    C.li.point(P(6.72, .13, 12.1), np.array([.1, 1, .3]) * 8, .1); C.li.point(P(-6.72, .13, 12.1), np.array([1, .06, .03]) * 9, .1)
    C.li.point(P(0, .62, 3.75), np.array([.35, .9, 1.]) * 1.6, .06); C.li.point(P(0, .30, 4.0), np.array([1., .5, .2]) * .7, .06)
    C.stage(c)
    return pack(me, mats, C.li, C.atlas, J.skinmap(), M, c['centre']), len(C.li.r), me.count()


def shoot(out, **kw):
    t = time.time(); c = {**CFG, **kw}; sc, nl, nt = scene(c); M = pose(c); P = lambda *q: (M @ [*q, 1])[:3]; h = c['w'] * 16 // 9 // 8 * 8
    img, nd, al = render(sc, look(c['eye'], c['target'], c['hfov'], c['lens'], c['focus']), (c['w'], h), c['spp'], c['b'], 0, c['fog'], (3., c['flame'], c['wet'], 60.), quiet=c['spp'] < 300)
    tip, bk = P(-6.72, .13, 12.6) if P(-6.72, 0, 12)[1] < P(6.72, 0, 12)[1] else P(6.72, .13, 12.6), M[:3, 2] * [1, 0, 1]
    np.savez(out.replace('.png', '.npz'), tip=tip, back=nrm(bk), img=img, nd=nd, al=al, cam=np.array(look(c['eye'], c['target'], c['hfov'], c['lens'], c['focus']))); finish(out.replace('.png', '.npz'), c['exp']).save(out); print(os.path.basename(out), nt, 'triangles', nl, 'lights', round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__':
    kw = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}; shoot(sys.argv[1], **kw)
