"""The ship of Theseus: an old hull in a boat shed, some planks grey with age, some fresh-cut, one being fitted.

python theseus.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1]   one full render
python theseus.py DIR --passes [--w 1600] [--spp 128]                                              the light passes theseus_post.py needs

The hull is a loft; every plank is its own solid, bent to it, tapering with it. x runs to the bow, the visible side faces -y.
"""
import argparse, math, os, time
import numpy as np
import bpy
from scipy.interpolate import RectBivariateSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates, spline_filter
from kit import *
import theseus_post as P

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--passes', action='store_true'); ap.add_argument('--clay', action='store_true'); ap.add_argument('--only', default='', help='passes to make, by name (S0a, Aa, pos, lut) or state (a, b)')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 4, 3, 2, 1
s.cycles.adaptive_threshold = .03
FINE = 1.0 if a.w > 1000 else 1.6
ss = lambda x, lo, hi: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
_g = {}


def noise(x, y, seed):
    """Smooth value noise, one feature per unit, about -1..1."""
    if seed not in _g: _g[seed] = spline_filter(np.random.default_rng(seed).normal(0, .6, (64, 64)), mode='grid-wrap')
    x, y = np.broadcast_arrays(x, y)
    return map_coordinates(_g[seed], [np.ravel(x + seed * .37) % 64, np.ravel(y + seed * .73) % 64], order=3, mode='grid-wrap', prefilter=False).reshape(x.shape)


def fbm(x, y, seed, o=4, g=.5):
    return sum(noise(x * 2 ** i, y * 2 ** i, seed + i) * g ** i for i in range(o))


# ------------------------------------------------------------------ the hull
US = np.array([-3., -1, 1, 2.5, 3.85, 4.95, 5.6])
GS = np.linspace(0, 1, 6)
half = np.array([1.93, 2.0, 1.97, 1.80, 1.34, .70, .05])
zk = np.array([.62, .58, .58, .60, .66, .78, .95]); zs = np.array([2.5, 2.46, 2.46, 2.52, 2.68, 2.90, 3.10])
F0, G0 = np.array([.03, .36, .70, .92, 1., .985]), np.array([0, .04, .17, .43, .72, 1])
F1, G1 = np.array([.05, .25, .48, .69, .86, 1.]), np.array([0, .19, .39, .59, .79, 1])
bl = np.array([0, 0, .08, .25, .55, .85, 1])
net = np.zeros((7, 6, 3))
for i in range(7):
    f, g = F0 + (F1 - F0) * bl[i], G0 + (G1 - G0) * bl[i]
    net[i, :, 0] = US[i] + (.62 * g ** .8 - .25) * ss(US[i], 2.5, 5.6)
    net[i, :, 1] = -np.maximum(half[i] * f, .05); net[i, :, 2] = zk[i] + (zs[i] - zk[i]) * g
uu = np.linspace(-3, 5.6, 87)
net2 = PchipInterpolator(US, net, axis=0)(uu)
SPL = [RectBivariateSpline(uu, GS, net2[..., c], kx=3, ky=3, s=2e-4) for c in range(3)]


def hull(u, g, d=0.):
    """Point on the hull (u along, g up the girth), pushed d outward; and the outward normal."""
    p = np.stack([q.ev(u, g) for q in SPL], -1)
    tu, tg = np.stack([q.ev(u, g, dx=1) for q in SPL], -1), np.stack([q.ev(u, g, dy=1) for q in SPL], -1)
    n = np.cross(tu, tg); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return p + n * np.asarray(d)[..., None], n


NS, T = 14, .046                                         # strakes, plank thickness
def seam(k, u):
    """The line between strake k-1 and k: eased, not ruled."""
    return k / NS + (.0045 * noise(np.asarray(u) * .55 + k * 7.3, k * 3.1, 900) if 0 < k < NS else 0)


# ------------------------------------------------------------------ wood
def wood(name, kind):
    m = Mat(name, rough=.8, Specular_IOR_Level=.4)
    N, L = m.node, m.link
    at = lambda n, o='Fac': N('ShaderNodeAttribute', attribute_name=n).outputs[o]
    def mth(op, x, y=None, z=None, clamp=False):
        q = N('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    def mix(f, c0, c1, kind='MIX'):
        q = N('ShaderNodeMix', data_type='RGBA', blend_type=kind)
        for v, k in ((f, 0), (c0, 6), (c1, 7)):
            if hasattr(v, 'links'): L(v, q.inputs[k])
            else: q.inputs[k].default_value = v if k == 0 else (*v, 1)
        return q.outputs[2]
    wc = at('wc', 'Vector')
    def grain(sc, scale=1, detail=4, rough=.6, dist=0.):
        q = N('ShaderNodeMapping'); q.inputs['Scale'].default_value = sc; L(wc, q.inputs['Vector']); return m.noise(q.outputs[0], scale, detail, rough, dist)
    oi = N('ShaderNodeObjectInfo'); sep = N('ShaderNodeSeparateColor'); L(oi.outputs['Color'], sep.inputs[0]); tone, warm, salt = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    fib = grain((9, 420, 420), 1, 3, .65)                 # fibres
    fib2 = grain((2.2, 110, 110), 1, 3, .6)               # streaks
    blot = grain((1.6, 7, 7), 1, 5, .6)                   # patches
    rn = mth('ADD', at('rr'), mth('MULTIPLY', mth('SUBTRACT', fib2, .5), .55))
    fr = mth('FRACT', rn)
    late = m.ramp(fr, [(0, .35), (.12, 0.), (.50, .12), (.86, 1.), (1, .35)])
    crk, knot = at('crk'), at('knot')
    if kind == 'new':
        col = mix(late, (.67, .465, .240), (.41, .205, .075))
        col = mix(m.ramp(fib, [(.35, .45), (.6, 0.)]), col, (.40, .225, .105))
        col = mix(m.ramp(blot, [(.4, 0.), (.75, .45)]), col, (.72, .54, .34))
        col = mix(mth('MULTIPLY', knot, .9), col, (.13, .050, .020))
        col = mix(mth('MULTIPLY', crk, .85, clamp=True), col, (.05, .025, .012))
        col = mix(1., col, m.ramp(tone, [(0, .72), (1, 1.15)]), 'MULTIPLY')
        ro = m.ramp(fib2, [(.3, .48), (.7, .66)])
        h = mth('ADD', mth('MULTIPLY', fib, .5), mth('MULTIPLY', late, .22))
        bs, bd = .32, .0011
    else:
        grey = mix(late, (.315, .300, .275), (.140, .128, .112))
        brown = mix(late, (.20, .128, .078), (.080, .046, .027))
        ed = m.ramp(mth('ADD', at('edge'), mth('MULTIPLY', mth('SUBTRACT', blot, .5), .16)), [(.0, .75), (.06, 0.)])
        w_ = mth('ADD', mth('MULTIPLY', ed, .5), mth('MULTIPLY', m.ramp(blot, [(.40, 0.), (.70, 1.)]), warm), clamp=True)
        col = mix(w_, grey, brown)
        col = mix(m.ramp(fib, [(.36, .75), (.58, 0.)]), col, (.050, .040, .032))
        mic = m.ramp(grain((1.3, 75, 75), 1, 3, .5, .3), [(.30, 1.), (.345, 0.)])   # hairline checks
        col = mix(mth('MULTIPLY', mic, .85), col, (.022, .017, .013))
        sl = mth('MULTIPLY', m.ramp(mth('ADD', mth('MULTIPLY', blot, .7), mth('MULTIPLY', grain((5, 40, 40), 1, 4, .7), .35)), [(.50, 0.), (.66, 1.)]), salt)
        col = mix(sl, col, (.50, .485, .45))
        col = mix(mth('MULTIPLY', knot, .85), col, (.045, .030, .020))
        tar = mth('MULTIPLY', at('pitch'), 1.)
        tn = m.ramp(mth('ADD', tar, mth('MULTIPLY', mth('SUBTRACT', grain((7, 28, 28), 1, 5, .7), .5), .95)), [(.46, 0.), (.60, 1.)])
        col = mix(1., col, m.ramp(tone, [(0, .55), (1, 1.35)]), 'MULTIPLY')
        col = mix(mth('MULTIPLY', tn, .93), col, (.016, .012, .009))
        col = mix(mth('MULTIPLY', crk, .95, clamp=True), col, (.010, .007, .005))
        ro = mix(tn, m.ramp(fib2, [(.3, .70), (.7, .92)]), (.36, .36, .36))
        h = mth('SUBTRACT', mth('ADD', mth('MULTIPLY', fib, .55), mth('MULTIPLY', late, .45)), mth('MULTIPLY', mic, .9))
        h = mth('MULTIPLY', h, mth('SUBTRACT', 1., mth('MULTIPLY', tn, .7)))
        bs, bd = .75, .0022
    L(col, m.p.inputs['Base Color']); L(ro, m.p.inputs['Roughness']); m.bump(h, bs, bd)
    return m


NEW, OLD = wood('new', 'new'), wood('old', 'old')
hullc = bpy.data.collections.new('hull'); s.collection.children.link(hullc)


def solid(name, V, quads, mat, attrs, color=(.5, .5, .5), flat=None):
    me = bpy.data.meshes.new(name); n = len(quads)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(n * 4); me.loops.foreach_set('vertex_index', quads.astype('i').ravel()); me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(n, dtype='i') * 4); me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.update(); me.materials.append(mat.m)
    for k, v in attrs.items():
        if v.ndim == 2: me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype('f').ravel())
        else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f').ravel())
    ob = bpy.data.objects.new(name, me); s.collection.objects.link(ob); ob.color = (*color, 1); return ob


def gridq(nr, nc, base=0, flip=False):
    i = np.arange(nr * nc).reshape(nr, nc) + base
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return q[:, ::-1] if flip else q


def figure(A, B, C, rg, knots):
    """Ring number at (along, across, depth) metres in a board sawn from a log: the same figure on face, edge and end."""
    b0, c0, tilt, wid, sd = rg
    yy = B - b0 - tilt[0] * A + .010 * noise(A * 1.1, B * 9, sd) + .004 * noise(A * 3.3, B * 25, sd + 1)
    cc = C - c0 - tilt[1] * A + .010 * noise(A * .9 + 9, B * 5, sd + 2)
    r = np.hypot(yy, cc); kn = np.zeros(np.broadcast(A, B).shape)
    for ka, kb, kr in knots:
        d = np.hypot((A - ka) / 2.6, B - kb); r = r + 1.3 * kr * np.exp(-(d / (1.7 * kr)) ** 2)
        kn = np.maximum(kn, ss(-np.hypot((A - ka) / 1.25, B - kb), -kr, -kr * .72))
    return r / wid, kn


pegs = {'old': [], 'new': []}
RIBS = np.arange(-1.2, 5.2, .37)


def plank(k, u0, u1, new=False, seed=0, off=None, cut=(0., 0.), color=None, peg=True, tar=1.0):
    q = np.random.default_rng(seed * 101 + k * 7 + 5); focus = u1 > .9 and u0 < 4.4 and 4 <= k <= 12
    um = np.linspace(u0, u1, 60); mid = hull(um, seam(k, um) * .5 + seam(k + 1, um) * .5)[0]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; Ln = arc[-1]
    W0 = float(np.linalg.norm(hull(u0, seam(k + 1, u0))[0] - hull(u0, seam(k, u0))[0])); r = .0016 if new else .0045
    da, db = (.007, .0015) if focus else (.02, .004)
    da, db = da * FINE, db * FINE
    A_ = np.unique(np.r_[0, .0006, .0016, .003, .006, np.linspace(.01, Ln - .01, int(Ln / da)), Ln - .006, Ln - .003, Ln - .0016, Ln - .0006, Ln])
    e = np.array([0, .06, .22, .5, 1.]) * r
    B_ = np.r_[e, np.linspace(r * 1.6, W0 - r * 1.6, int(W0 / db)), W0 - e[::-1]] / W0
    A, B = np.meshgrid(A_, B_, indexing='ij'); Bm = B * W0
    u = np.interp(A_, arc, um)[:, None] + (cut[0] * (1 - A_ / Ln) + cut[1] * (A_ / Ln))[:, None] * (B - .5)
    lo, hi = seam(k, u), seam(k + 1, u)
    gap = (.0008 if new else .0014)
    if not new:
        wander = lambda sd: .0011 * fbm(A * 9, 0 * A, sd, 3) + .0065 * ss(noise(A * 2.1, 0 * A, sd + 9), .62, 1.1) * (.6 + .4 * noise(A * 30, 0 * A, sd + 5))
        glo, ghi = gap + np.maximum(wander(seed + 40), -.0008), gap + np.maximum(wander(seed + 60), -.0008)
    else: glo = ghi = gap + 0 * A
    g = lo + (hi - lo) * (glo / W0 + B * (1 - (glo + ghi) / W0))
    # relief of the face
    de = np.minimum(np.minimum(Bm, W0 - Bm), np.minimum(A, Ln - A)); dd = np.clip(r - de, 0, r)
    h = -(r - np.sqrt(np.maximum(r * r - dd * dd, 0)))
    crk = np.zeros(A.shape); x_ = (B - .5) * 2
    if new:
        h += .0009 * noise(A * 9 + .4 * noise(A * 3, B * 2, seed + 3), Bm * 22, seed + 1) + .0012 * noise(A * 1.2, B * 1.5, seed + 2)
    else:
        h += q.uniform(-.0022, .0022) * x_ ** 2 + .0028 * noise(A * 1.6, B * 1.2, seed + 1) + .0009 * fbm(A * 5, Bm * 28, seed + 2, 3) + .0007 * noise(A * 5, Bm * 150, seed + 6)
    n = q.integers(0, 2) if new else q.integers(7, 14)
    for i in range(n):
        end = q.random() < .4; l = q.uniform(.12, .75) * (.5 if new else 1); c0 = (0 if q.random() < .5 else Ln) if end else q.uniform(0, Ln); bc = q.uniform(.08, .92) * W0
        w = q.uniform(.0006, .0021) * (.6 if new else 1); path = bc + q.normal(0, .010) * (A - c0) + .0045 * noise(A * 3.5, 0 * A, seed * 3 + i) + .0012 * noise(A * 17, 0 * A, seed * 5 + i)
        tp = np.clip(1 - np.abs(A - c0) / l, 0, 1) ** .6 * (1 + .3 * noise(A * 14, 0 * A, seed + i)); v = np.exp(-((Bm - path) / (w * tp + 1e-5)) ** 2) * (tp > .02)
        h -= .0055 * v * (w / .002) ** .5; crk = np.maximum(crk, v)
    knots = [(q.uniform(0, Ln), q.uniform(.15, .85) * W0, q.uniform(.006, .014)) for _ in range(q.poisson(Ln * (.55 if new else .7)))]
    rg = (W0 * q.uniform(.2, .8), -q.uniform(.03, .11), (q.normal(0, .012), q.normal(0, .016)), q.uniform(.0042, .0068), seed * 13 % 97)
    base = (0 if new else q.normal(0, .0016)) + .0014 * noise(A_ * .9, 0 * A_, seed + 77)[:, None]
    lift = 0 if off is None else off(A_ / Ln)[:, None]
    Pn, n_ = hull(u, g, h + base + lift)
    nb = len(B_); na = len(A_); c_ = np.linspace(0, -T, 6)[1:]
    bot = np.stack([Pn[:, 0] + n_[:, 0] * c for c in c_[::-1]], 1); top = np.stack([Pn[:, -1] + n_[:, -1] * c for c in c_], 1)
    V = np.concatenate([bot, Pn, top], 1); nr = V.shape[1]
    cB = np.concatenate([np.zeros((na, 5)), Bm, np.full((na, 5), W0)], 1); cC = np.concatenate([np.tile(c_[::-1], (na, 1)), h, np.tile(c_, (na, 1))], 1); cA = np.tile(A_[:, None], (1, nr))
    parts = [(V.reshape(-1, 3), gridq(na, nr, 0, True), cA.ravel(), cB.ravel(), cC.ravel(), np.concatenate([np.zeros((na, 5)), crk, np.zeros((na, 5))], 1).ravel())]
    m = na * nr
    for i, fl in ((0, False), (-1, True)):                   # cut ends
        cl = np.linspace(0, -T, 14); E = Pn[i][None] + n_[i][None] * cl[:, None, None]
        parts.append((E.reshape(-1, 3), gridq(14, nb, m, fl), np.full(14 * nb, A_[i]), np.tile(Bm[i], 14), np.repeat(cl, nb), np.tile(crk[i], 14) * .8)); m += 14 * nb
    V, Q = np.concatenate([x[0] for x in parts]), np.concatenate([x[1] for x in parts]); cA, cB, cC, ck = (np.concatenate([x[i] for x in parts]) for i in (2, 3, 4, 5))
    rr, kn = figure(cA, cB, cC, rg, knots); ed = np.minimum(np.minimum(cB, W0 - cB), np.minimum(cA, Ln - cA) * .8)
    # pitch paid into the seams, thicker toward the keel
    low = ss(-(V[:, 2] + .06 * noise(cA * .8, cB * 0, 555)), -1.02, -.74)
    pt = tar * (.92 * np.exp(-(np.maximum(ed, 0) / .009) ** 1.3) + .10) + .75 * low
    if color is None: color = (.55 + q.normal(0, .12), .0, 0) if new else (q.uniform(.25, .85), q.uniform(.15, .8), q.choice([.1, .35, .85], p=[.4, .35, .25]))
    ob = solid(f'plank{k}', V, Q, NEW if new else OLD, dict(wc=np.stack([cA + seed * 3.7, cB + seed * 1.3, cC], 1), rr=rr, crk=ck, knot=kn, edge=ed, pitch=pt), color)
    ob['new'] = new
    if peg:
        def put(aa, bb, rad):
            i = int(np.argmin(abs(A_ - aa))); j = int(np.argmin(abs(B_ * W0 - bb)))
            pegs['new' if new else 'old'].append((Pn[i, j], n_[i, j], rad, q.random(), ob.name))
        x = q.uniform(.04, .12)
        while x < Ln - .03:
            for bb in (.034, W0 - .034): put(x + q.normal(0, .010), bb + q.normal(0, .003), .0056 * q.uniform(.92, 1.12))
            x += q.uniform(.135, .165)
        for x in np.interp(RIBS[(RIBS > u0 + .05) & (RIBS < u1 - .05)], um, arc):
            for f in (.30, .68): put(x + q.normal(0, .012), W0 * (f + q.normal(0, .03)), .0092 * q.uniform(.95, 1.1))
    return ob


def bar(name, pts, w, h, mat=OLD, seed=0, up=(0, 0, 1), color=(.45, .5, .2), round_=.18, taper=None, tar=0., rough=1., n=None):
    """A squared or rounded timber w wide, h deep, along a path."""
    pts = np.asarray(pts, float); q = np.random.default_rng(seed + 1000); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = n or max(6, int(L[-1] / .02)); l = np.unique(np.r_[0, .002, .006, np.linspace(.012, L[-1] - .012, n), L[-1] - .006, L[-1] - .002, L[-1]])
    p = np.stack([np.interp(l, L, pts[:, i]) if len(pts) < 4 else PchipInterpolator(L, pts[:, i])(l) for i in range(3)], 1)
    t = np.gradient(p, l, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.asarray(up, float)
    sd = np.cross(t, up); sd /= np.linalg.norm(sd, axis=1, keepdims=True); u2 = np.cross(sd, t)
    m = 72; th = np.linspace(0, 2 * np.pi, m, endpoint=False) + .001; ex = 1 / (1 + (1 - round_) * 9) if round_ < 1 else 1
    cx, cy = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** ex, np.sign(np.sin(th)) * np.abs(np.sin(th)) ** ex
    # even out the points of the squircle
    cx2, cy2 = np.r_[cx, cx[0]] * w / 2, np.r_[cy, cy[0]] * h / 2; cl = np.r_[0, np.cumsum(np.hypot(np.diff(cx2), np.diff(cy2)))]; e = np.linspace(0, cl[-1], m, endpoint=False)
    cx2, cy2 = np.interp(e, cl, cx2), np.interp(e, cl, cy2); k = np.ones(len(l)) if taper is None else np.interp(l / L[-1], np.linspace(0, 1, len(taper)), taper)
    en = np.minimum(l, L[-1] - l); k = k * (1 - .5 * np.maximum(0, .006 - en) / max(w, h) * 2)
    LL, EE = np.meshgrid(l, e, indexing='ij'); z = rough * (.0022 * fbm(LL * 4, EE * 14, seed + 5, 3) + .0008 * noise(LL * 5, EE * 120, seed + 9))
    rad = np.hypot(cx2, cy2)[None] ; X, Y = cx2[None] * k[:, None] * (1 + z / rad), cy2[None] * k[:, None] * (1 + z / rad)
    V = p[:, None] + sd[:, None] * X[..., None] + u2[:, None] * Y[..., None]; N = len(l)
    i = np.arange(N * m).reshape(N, m); j = np.roll(i, -1, 1); Q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    Vs, Qs, cs = [V.reshape(-1, 3)], [Q], [np.stack([LL, X + w / 2, Y], -1).reshape(-1, 3)]; b = N * m
    for a_, fl in ((0, 0), (-1, 1)):                        # ends: rings shrinking to the middle
        f = np.array([1, .8, .6, .4, .2, .02])[:, None]; Vs.append((p[a_] + f[..., None] * (V[a_][None] - p[a_])).reshape(-1, 3)); cs.append(np.stack([np.full((6, m), l[a_]), f * X[a_] + w / 2, f * Y[a_]], -1).reshape(-1, 3))
        ii = np.arange(6 * m).reshape(6, m) + b; jj = np.roll(ii, -1, 1); qq = np.stack([ii[:-1], ii[1:], jj[1:], jj[:-1]], -1).reshape(-1, 4); Qs.append(qq if fl else qq[:, ::-1]); b += 6 * m
    c = np.concatenate(cs); kn = [(q.uniform(0, L[-1]), w * q.uniform(.2, .8), .012) for _ in range(q.poisson(L[-1] * .8))]
    rr, kk = figure(c[:, 0], c[:, 1], c[:, 2], (w * q.uniform(.3, .7), q.uniform(-.6, .1) * h, (q.normal(0, .012), q.normal(0, .01)), q.uniform(.004, .006), seed % 97), kn)
    one = np.zeros(len(c))
    return solid(name, np.concatenate(Vs), np.concatenate(Qs), mat, dict(wc=c + np.array([seed * 2.9, seed * .7, 0]), rr=rr, knot=kk, crk=one, edge=one + .1, pitch=one + tar), color)


# ---- which plank goes where: (strake, from, to, new)
R = np.random.default_rng(4)
HOLE = 8                                                   # the strake being replaced
NEWS = {(9, 1): 1}
layout = []
JOINTS = {4: (.2, 2.9), 5: (1.75, 3.9), 6: (-.4, 2.35, 4.5), 7: (1.3, 3.35), 9: (1.0, 3.22), 10: (1.75, 3.7), 11: (-.2, 2.5, 4.7), 12: (1.0, 3.6), 13: (2.0, 4.4), 3: (1.2, 3.4), 2: (0., 2.6), 1: (1.7,), 0: (2.2,)}
FRESH = {(10, 2), (6, 2)}
SWAP = {(7, 1): 'a', (9, 1): 'b'}                         # the two planks that change places over the loop: a old to new, b new to old
END = 5.54
swaps = {'a': [], 'b': []}
for k in range(NS):
    if k == HOLE: continue
    j = [-3.0, *JOINTS[k], END]
    for i in range(len(j) - 1):
        kw = dict(cut=(.10 if i else 0, .10 if i < len(j) - 2 else 0), seed=k * 10 + i)
        u0, u1 = j[i] + (.0012 if i else 0), j[i + 1] - (.0012 if i < len(j) - 2 else 0)
        if (k, i) in SWAP:
            w = SWAP[k, i]; swaps[w] = [plank(k, u0, u1, False, **kw), plank(k, u0, u1, True, **kw)]
        else: plank(k, u0, u1, (k, i) in FRESH, **kw)
G0_, G1_ = 1.62, 2.72                                      # the opening
plank(HOLE, -3.0, G0_, False, 81, cut=(0, .10))
spring = lambda t: .004 + .105 * np.clip(1 - t / .62, 0, 1) ** 1.7
fit = plank(HOLE, G1_, 5.0, True, 82, off=spring, cut=(.10, .10), color=(.72, 0, 0))
plank(HOLE, 5.003, END, False, 83, cut=(.10, 0))


def make_pegs():
    for kind in ('old', 'new'):
        groups = {}
        for g in pegs[kind]: groups.setdefault(g[4], []).append(g)
        for owner, gs in groups.items():
            m = 20; th = np.arange(m) * 2 * np.pi / m; prof = [(1.22, -.0006, 1), (1.20, .00035, 1), (1.02, .00035, 1), (1.0, .0002, 0), (.97, 1.0, 0), (.86, 1.25, 0), (.5, 1.35, 0), (.02, 1.4, 0)]
            V, Q, C, K, b = [], [], [], [], 0
            for p, n, r, w, _ in gs:
                hh = (.0011 if kind == 'new' else .0006) * (.6 + w); t1 = np.cross(n, (0, 0, 1)); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
                for rr_, zz, kk in prof:
                    z = zz if zz < .01 else zz * hh
                    V.append(p + n * z + r * rr_ * (np.cos(th)[:, None] * t1 + np.sin(th)[:, None] * t2)); C.append(np.stack([np.full(m, z + w * 9), r * rr_ * np.cos(th) + w, r * rr_ * np.sin(th)], 1)); K.append(np.full(m, kk * (.55 if kind == 'new' else .9)))
                i = np.arange(len(prof) * m).reshape(-1, m) + b; jj = np.roll(i, -1, 1); Q.append(np.stack([i[:-1], jj[:-1], jj[1:], i[1:]], -1).reshape(-1, 4)); b += len(prof) * m
            V, Q, C, K = map(np.concatenate, (V, Q, C, K)); rr = np.hypot(C[:, 1] % 1 * 0 + C[:, 2], C[:, 2]) / .0025; z = np.zeros(len(V))
            ob = solid('pegs', V, Q, NEW if kind == 'new' else OLD, dict(wc=C, rr=rr, crk=K, knot=z + .15, edge=z + .1, pitch=z + .15), (.35, .6, .1)); ob.parent = bpy.data.objects[owner]
make_pegs()

# ---- frames, tenons, stem, keel
for i, x in enumerate(RIBS):
    g = np.linspace(.02, .985, 40); p, n = hull(np.full(40, x), g, -T - .058)
    bar('rib', p, .115, .11, OLD, 300 + i, up=(1, .02, 0), color=(.35, .9, 0), round_=.12, tar=.05)
u_ = G0_ + .09
q = np.random.default_rng(77)
while u_ < 4.0:                                            # tenons standing in the edge of the strake below, waiting
    c, n = hull(u_, seam(HOLE, u_), -T * .5); up_ = hull(u_, seam(HOLE, u_) + .02, -T * .5)[0] - c; up_ /= np.linalg.norm(up_)
    if u_ < G1_ + .5: bar('tenon', [c - up_ * .01, c + up_ * .020, c + up_ * q.uniform(.040, .048)], .046, .0085, NEW, 400 + int(u_ * 100), up=n, color=(.45, 0, 0), round_=.25, taper=(1, 1, .86), rough=.25)
    u_ += q.uniform(.155, .175)
ku = np.linspace(-3, 5.3, 30); st = np.vstack([hull(ku, 0 * ku)[0] - (0, 0, .085), hull(np.full(30, 5.6), np.linspace(.06, 1, 30))[0] + (.05, 0, 0)]); st[:, 1] = 0
st = np.vstack([st, st[-1] + (.08, 0, .2), st[-1] + (.22, 0, .45)]); st[:, 0] = gaussian_filter1d(st[:, 0], 1.3, mode='nearest'); st[:, 2] = gaussian_filter1d(st[:, 2], 1.3, mode='nearest')
bar('stem', st, .24, .15, OLD, 501, up=(0, 1, 0), color=(.4, .6, .2), round_=.12, tar=.25)     # keel and stem in one sweep

# ------------------------------------------------------------------ rope, tools, staging, what was taken out
hemp = Mat('hemp', rough=.9); co = hemp.coords()
hemp.link(hemp.ramp(hemp.noise(co, 160, 5, .7), [(.3, (.13, .085, .045)), (.7, (.40, .29, .17))]), hemp.p.inputs['Base Color']); hemp.bump(hemp.noise(co, 420, 4, .7), .8, .002)
iron = Mat('iron', (.10, .095, .09), .45, Metallic=.9); iron.link(iron.ramp(iron.noise(iron.coords(), 40, 6, .7), [(.35, .28), (.7, .62)]), iron.p.inputs['Roughness'])


def rope(pts, r=.0085, lay=.045, seed=0, smooth=3):
    """Three strands laid round a path."""
    pts = np.asarray(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; l = np.arange(0, L[-1], .005)
    p = np.stack([np.interp(l, L, pts[:, i]) for i in range(3)], 1); p = gaussian_filter1d(p, smooth, axis=0, mode='nearest')
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); f = np.cross(t[0], (.3, .5, .8)); fr = []
    for v in t:                                            # a frame carried along, without twist
        f = f - v * (f @ v); f /= np.linalg.norm(f); fr.append(f)
    fr = np.array(fr); bi = np.cross(t, fr)
    for j in range(3):
        ph = l / lay * 2 * np.pi + j * 2.094 + seed; tube('rope', p + r * .56 * (np.cos(ph)[:, None] * fr + np.sin(ph)[:, None] * bi), r * .56, hemp, res=3)
    return p


def shaving(loc, rot, w=.026, r0=.007, r1=.017, turns=2.6, pitch=.010, seed=0):
    q = np.random.default_rng(seed); n = int(26 * turns); th = np.linspace(0, turns * 2 * np.pi, n); r = np.linspace(r0, r1, n) * (1 + .08 * np.sin(th * .37 + seed)); V = []
    ww = w * np.clip(np.minimum(np.linspace(.3, 8, n), np.linspace(8, .3, n)), 0, 1)
    x = np.linspace(0, pitch * turns, n)
    for e in np.linspace(-.5, .5, 5): V.append(np.stack([x + e * ww, r * np.cos(th), r * np.sin(th)], 1))
    V = np.stack(V, 1); m = V.shape[:2]; B, A = np.meshgrid(np.linspace(0, w, 5), th * .013)
    ob = solid('shaving', V.reshape(-1, 3), gridq(*m), CURL, dict(wc=np.stack([A + seed * 1.7, B, 0 * A], -1).reshape(-1, 3), rr=(B / .006 + .4 * noise(A * 9, B, 31)).ravel(), crk=0 * A.ravel(), knot=0 * A.ravel(), edge=0 * A.ravel() + .1), (.85, 0, 0))
    ob.location, ob.rotation_euler = loc, rot; return ob


CURL = wood('curl', 'new')
tr = CURL.node('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.75, .48, .22, 1); mx = CURL.node('ShaderNodeMixShader'); mx.inputs[0].default_value = .35
CURL.link(CURL.p.outputs[0], mx.inputs[1]); CURL.link(tr.outputs[0], mx.inputs[2]); CURL.link(mx.outputs[0], CURL.out.inputs['Surface'])

# the lashing: turns round the loose end, a line to the nearest rib, a tail hanging
def girdle(u, t_, r=.0085):
    lf = spring(t_); lo, hi = seam(HOLE, u), seam(HOLE + 1, u); e = r * 1.25; dg = e / .21 / NS
    return [hull(u + o, g, d)[0] for o, g, d in ((0, lo - dg * .2, lf + e), (.002, hi + dg * .2, lf + e), (.004, hi + dg, lf - T * .5), (.006, hi - dg, lf - T - e), (.010, lo + dg, lf - T - e), (.014, lo - dg, lf - T * .5))]
turnsp = []
for i in range(4): turnsp += girdle(G1_ + .150 + i * .0185, .11)
turnsp += girdle(G1_ + .235, .11)[:1]
c = np.array(turnsp[-1]); tail = [c + (0, -.004, -.02), c + (.004, -.004, -.07), c + (.014, .012, -.14), c + (.010, .030, -.21), c + (.022, .045, -.27)]
rope(turnsp + tail, seed=1, smooth=2)
line = girdle(G1_ + .150, .11)[3]; rb = hull(2.50, (HOLE + .55) / NS, -T + .010)[0]
rope([line, (line * .6 + rb * .4) + (0, 0, -.018), rb, rb + (-.07, .02, 0), rb + (-.09, .10, .0)], seed=2)

# staging along the hull, with tools left on it
SZ = 1.10
for i, (y0, sd) in enumerate(((-2.62, 1), (-2.385, 2))):
    bar('stage', [(1.55 + .13 * i, y0 + .02, SZ - .024), (3.4, y0, SZ - .034), (5.6, y0 + .05, SZ - .022)], .225, .046, OLD, 800 + i, color=(.38, .9, .1), round_=.12)
for x in (2.05, 4.7):
    bar('trestle', [(x, -2.86, SZ - .10), (x + .02, -2.12, SZ - .10)], .09, .10, OLD, 810 + int(x), color=(.3, .8, 0))
    for y0, dy in ((-2.80, -.16), (-2.2, .10)):
        for dx in (-.22, .22): bar('leg', [(x + dx, y0 + dy, 0), (x + dx * .15, y0, SZ - .11)], .055, .055, OLD, 820 + int(x * 3 + dx * 10), up=(1, 0, 0), color=(.3, .8, 0))
def at_stage(x, y): return np.array([x, y, SZ - .002])
def mallet(o, yaw):
    d = np.array([math.cos(yaw), math.sin(yaw), 0]); e = np.array([-d[1], d[0], 0]); r = .052
    bar('head', [o + e * -.075 + (0, 0, r), o + e * .075 + (0, 0, r)], 2 * r, 2 * r, OLD, 840, color=(.62, 1., 0), round_=1, taper=(1, 1.06, 1), n=30)
    bar('haft', [o + (0, 0, r) + d * .03, o + (0, 0, r * .8) + d * .18, o + (0, 0, .018) + d * .33], .030, .026, OLD, 841, color=(.75, 1., 0), round_=1, n=30)
def adze(o, yaw):
    d = np.array([math.cos(yaw), math.sin(yaw), 0]); e = np.array([-d[1], d[0], 0]); z = np.array([0, 0, 1.])
    bar('haft', [o + z * .016, o + d * .22 + z * .020, o + d * .42 + z * .045, o + d * .56 + z * .085], .032, .026, OLD, 842, color=(.8, 1., 0), round_=1, taper=(1.15, .9, .95, 1.1), n=40)
    h = o + d * .55 + z * .085; V, n = [], 14
    for i in range(n):                                     # a blade curving down toward the handle
        u = i / (n - 1); c = h + z * (.045 - .17 * u) + d * (.012 - .055 * u ** 2); w = .021 + .024 * u ** 1.5; th = .014 * (1 - u) + .0008
        V += [c - e * w - d * th, c + e * w - d * th, c + e * w + d * th, c - e * w + d * th]
    f = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(n - 1) for j in range(4)] + [(3, 2, 1, 0), (4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)]
    b = mesh('blade', V, f, iron); mod(b, 'BEVEL', width=.003, segments=2, limit_method='ANGLE')
mallet(at_stage(2.56, -2.60), 2.6)
adze(at_stage(3.35, -2.60), .30)
q = np.random.default_rng(3); cp = []                      # the coil
for i in range(260):
    th = i * .115; k = i / 260 * 5; cp.append((2.98 + (.135 + .008 * math.sin(k * 5)) * math.cos(th), -2.45 + (.135 + .008 * math.cos(k * 4)) * math.sin(th), SZ + .012 + .0145 * k + .003 * math.sin(th * 2.3)))
rope(cp + [(2.82, -2.62, SZ + .012), (2.76, -2.72, SZ + .008), (2.75, -2.755, SZ - .08), (2.765, -2.76, SZ - .22)], .0095, seed=4)
for i in range(58):                                        # shavings
    x, y = (1.98 if i % 9 else 1.7) + 1.3 * q.random() ** 1.2, q.uniform(-2.72, -2.30); k = q.uniform(.5, 1.15)
    shaving((x, y, SZ + .017 * k), (q.uniform(0, 6), q.uniform(-.3, .3), q.uniform(0, 6)), .026 * k, .008 * k, .021 * k, q.uniform(.7, 2.6), q.uniform(.004, .030), i)
for i in range(120):
    x, y = q.uniform(1.5, 7.5), q.uniform(-4, -1); k = q.uniform(.8, 1.7)
    shaving((x, y, .013 * k), (q.uniform(0, 6), q.uniform(-.3, .3), q.uniform(0, 6)), .026 * k, .006 * k, .015 * k, q.uniform(1.2, 3), q.uniform(.004, .016), 50 + i)
for i in range(5):                                         # pegs waiting
    x, y, w = 2.10 + q.normal(0, .035), -2.50 + q.normal(0, .025), q.uniform(0, 3); d = np.array([math.cos(w), math.sin(w), 0]) * .05
    bar('peg', [np.array([x, y, SZ + .008]) - d, np.array([x, y, SZ + .008]) + d], .013, .013, NEW, 860 + i, color=(.6, 0, 0), round_=1, taper=(.75, 1), n=8, rough=.3)

# the old planks, taken out, on a trestle beyond the bow
for x in (6.05, 7.4):
    bar('trestle', [(x - .1, -.75, .62), (x + .1, .95, .62)], .10, .11, OLD, 870, color=(.4, .7, .1))
    for y0, dy in ((-.55, -.2), (.75, .2)):
        for dx in (-.2, .2): bar('leg', [(x + dx, y0 + dy, 0), (x + dx * .2, y0, .60)], .06, .06, OLD, 880, up=(1, 0, 0), color=(.4, .7, .1))
for i in range(9):
    lv, sd = (0, 0, 0, 1, 1, 1, 2, 2, 3)[i], (0, 1, 2, 0, 1, 2, 0, 1, 0)[i]; y0 = -.35 + .27 * sd + q.normal(0, .03) + .06 * lv; z = .70 + .052 * lv; x0 = 5.55 + q.uniform(-.25, .25); sk = q.normal(0, .06)
    bar('oldp', [(x0, y0, z + .02), (6.7, y0 + sk, z), (8.0 + q.uniform(-.3, .4), y0 + 2 * sk, z + .03)], .20, .046, OLD, 890 + i, color=(q.uniform(.6, .95), .3, .7), round_=.1)
# shores: timbers propping the hull
def shore(u, g, foot, w, sd): bar('shore', [foot, hull(u, g / NS, .02)[0]], w, w * .92, OLD, sd, up=(1, .1, 0), color=(.42, .8, .2), round_=.5, taper=(1.05, 1, .92))
shore(4.55, 6.2, (4.5, -2.75, 0), .11, 902)
tp = fit_pt = hull(3.62, (HOLE + .45) / NS, .03)[0]
bar('shore', [(3.35, -3.3, 0), tp + (0, -.02, 0)], .075, .07, OLD, 903, up=(1, .1, 0), color=(.55, .7, .2), round_=.4)

dk = Mat('dark', (.02, .016, .012), .95)
box('inside', (7.6, .02, 2.2), (.9, -.03, 1.95), dk, bevel=0)

# ------------------------------------------------------------------ the shed
earth = Mat('earth', rough=.95); co = earth.coords()
earth.link(earth.ramp(earth.noise(co, 6, 9, .65), [(.3, (.030, .022, .015)), (.7, (.085, .062, .042))]), earth.p.inputs['Base Color']); earth.bump(earth.noise(co, 30, 9, .7), .8, .02)
mesh('ground', [(-6, -8, 0), (14, -8, 0), (14, 12, 0), (-6, 12, 0)], [(0, 1, 2, 3)], earth)
# far wall past the bow, daylight in its gaps
q = np.random.default_rng(21); y = -5.0; i = 0
while y < 9.5:
    w = q.uniform(.16, .27); bar('wallb', [(9.0 + q.uniform(-.01, .01), y + w / 2, -.1), (9.0, y + w / 2 + q.normal(0, .012), 4.6)], .03, w, OLD, 600 + i, up=(0, 1, 0), color=(.25, .8, 0), n=30); i += 1; y += w + (q.uniform(.010, .022) if q.random() < .75 else .05)
for z in (1.05, 2.9): bar('rail', [(8.9, -5, z), (8.9, 10, z + .03)], .12, .14, OLD, 700, color=(.2, .8, 0), n=20)
day = bpy.data.materials.new('day'); day.use_nodes = True; nt = day.node_tree; nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); om = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], om.inputs[0]); em.inputs[0].default_value = (1, .80, .56, 1); em.inputs[1].default_value = 5
mesh('sky', [(9.4, -5, -.1), (9.4, 10, -.1), (9.4, 10, 4.6), (9.4, -5, 4.6)], [(0, 1, 2, 3)], day)

# ------------------------------------------------------------------ light
SUN = light('SUN', (0, 0, 0), tuple(P.SUN), 15, (1.0, .755, .45), angle=math.radians(P.SUN_DEG))
blk = Mat('gobo', (0, 0, 0), 1)
gobos = []
for st in range(3):
    ob = []
    for j, poly in enumerate(P.boards(st)):
        v = [P.plane_point(x, z) for x, z in poly]; ob.append(mesh('gobo', v, [tuple(range(len(v)))], blk, smooth=False))
    for o in ob: o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; o.hide_render = st != 0
    gobos.append(ob)
world((.45, .60, .85), .10)
amb = [light('AREA', (-.5, -7.5, 4.5), (2.5, -1.5, 1.3), 170, (.68, .82, 1), 3.5),
       light('AREA', (6.6, -1.6, 3.6), (6.7, .3, .7), 45, (1, .84, .62), 1.0),                    # daylight from a hatch, on the planks taken out              # the open end of the shed, behind us
       light('AREA', (3.0, -.7, 2.45), (3.0, -.9, 1.0), 1.2, (.75, .85, 1), 2.6, .3)]           # what falls into the hull from above

# ------------------------------------------------------------------ camera
cam = camera(P.CAM, P.LOOK, lens=P.LENS, fstop=1.6, focus=P.FOCUS)
def px(p):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    bpy.context.view_layer.update(); v = world_to_camera_view(s, cam, Vector(p)); return round(v.x * 1600), round(700 - v.y * 700)
def pl(p): r_ = np.asarray(p) - P.P0; k_ = (r_ @ P.PN) / (P.SUN @ P.PN); h_ = r_ - P.SUN * k_; return round(float(h_ @ P.PQ), 2), round(float(h_[2]), 2)
for nm, u_, g_ in (('gap left', G0_, 8.5), ('focus', G1_, 8.5), ('fit mid', 3.6, 8.5), ('fit end', 5, 8.5), ('stem', 5.6, 8.5), ('stem top', 5.6, 14), ('stem low', 5.6, 0), ('up', 2.7, 11), ('low', 2.7, 5), ('left', .5, 8), ('win0', .95, 7), ('win1', .95, 10), ('win2', 3.4, 10), ('win3', 3.4, 7)):
    p_ = hull(u_, g_ / NS, .0)[0]; print(nm, p_.round(2), 'px', px(p_), 'gobo', pl(p_))
for x in (1.6, 2, 2.5, 3, 3.5): print('stage', x, px((x, -2.6, SZ)))


def only(sun, ambient, st=0):
    SUN.hide_render = not sun
    for i, g in enumerate(gobos):
        for o in g: o.hide_render = i != st
    for l in amb: l.hide_render = not ambient
    world((.45, .60, .85), .10 if ambient else 0); em.inputs[1].default_value = 5 if ambient else 0


def state(b):
    """b False: as at the start. True: the two planks have changed places."""
    for w, (o, n) in swaps.items():
        new = b if w == 'a' else not b
        for q, on in ((o, not new), (n, new)):
            q.hide_render = not on
            for c in q.children: c.hide_render = not on


def shot(name, spp, bounces=4, denoise=True):
    if a.only and name not in a.only.split(',') and name[-1] not in a.only.split(','): return
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = spp, denoise, bounces; img = s.render.image_settings
    img.file_format, img.color_mode, img.color_depth = 'OPEN_EXR', 'RGB', '32'; t0, c0 = time.time(), time.process_time()
    f = os.path.abspath(f'{a.out}/{name}.exr'); s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w_, h_ = im.size
    q = np.empty(w_ * h_ * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{a.out}/{name}.npy', q.reshape(h_, w_, 4)[::-1, :, :3]); os.remove(f); print('pass', name, round(time.time() - t0, 1), 's, cpu', round(time.process_time() - c0, 1), flush=True)


def window(x0, x1, y0, y1):
    q = s.render; q.use_border = q.use_crop_to_border = (x0, x1, y0, y1) != (0, 1, 0, 1)
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0


def passes():
    """Linear light, one file per source, for theseus_post.py. S0: sun with its bounces; D0-2: the sun alone, leaves in three places; A: the rest of the daylight."""
    os.makedirs(a.out, exist_ok=True); todo = a.only.split(',') if a.only else ['a', 'b', 'pos', 'lut']
    for b in (0, 1):
        if not any(n[-1] == 'ab'[b] for n in todo): continue
        state(bool(b)); window(*(P.WIN if b else (0, 1, 0, 1))); v = 'ab'[b]
        only(True, False); shot('S0' + v, a.spp)
        for st in range(3):                                # the leaves only touch part of the frame
            if not b: window(*(P.LEAF if st else (0, 1, 0, 1)))
            only(True, False, st); shot(f'D{st}{v}', max(8, a.spp * 3 // 4), 0)
        window(*(P.WIN if b else (0, 1, 0, 1)))
        only(False, True); shot('A' + v, a.spp)
    state(False); window(0, 1, 0, 1)
    if 'pos' in todo:                                        # where every pixel is, for the shafts and the dust
        m = bpy.data.materials.new('pos'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
        ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (20, 20, 20)
        nt.links.new(g.outputs['Position'], ad.inputs[0]); nt.links.new(ad.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
        cam.data.dof.use_dof = False; bpy.context.view_layer.material_override = m; only(False, False); shot('pos', 8, 0, False)
    if 'lut' in todo:                                        # the view transform as a table: AgX of log2-spaced linear values
        img = s.render.image_settings; n = 40; ax = 2 ** np.linspace(-13, 5, n); b, g_, r = np.meshgrid(ax, ax, ax, indexing='ij')
        im = bpy.data.images.new('lut', n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
        q = np.ones((n, n * n, 4), 'f'); q[..., 0] = r.transpose(1, 0, 2).reshape(n, -1); q[..., 1] = g_.transpose(1, 0, 2).reshape(n, -1); q[..., 2] = b.transpose(1, 0, 2).reshape(n, -1)
        im.pixels.foreach_set(q.ravel()); im.update()
        img.file_format, img.color_mode, img.color_depth = 'PNG', 'RGB', '16'; f = os.path.abspath(f'{a.out}/lut.png'); im.save_render(f, scene=s)
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'
        q = np.empty(n ** 3 * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{a.out}/lut.npy', q.reshape(n, n, n, 4).transpose(1, 0, 2, 3)[..., :3])   # [b][g][r]


state(False)
if a.passes: passes()
else:
    if a.part: window(*map(float, a.part.split(',')))
    def at(t, out):                                          # nearest rendered state; the soft mixing is done in theseus_post.py
        t %= 1; state(.25 < t < .75); only(True, True, [0, 1, 0, 2][int(t * 4)]); render(out)
    if a.frames:
        f0, f1, n = map(int, a.frames.split(':'))
        for f in range(f0, f1): at(f / n, a.out % f)
    else: at(a.t, a.out)
