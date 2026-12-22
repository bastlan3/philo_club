"""The ship of Theseus on the slip: every part of her is a piece that ages, is hoisted off, and is replaced in its turn.

python theseus.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--part x0,x1,y0,y1]   one plain render, ages as at time t (nothing in the air)
python theseus.py DIR --passes [--w 1600] [--spp 128]                              what theseus_post.py needs

x runs to the bow, the visible side faces -y. The hull is a loft; every plank is its own solid, bent to it, tapering with it.
"""
import argparse, json, math, os, time
import numpy as np
import bpy
from scipy.interpolate import RectBivariateSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d, map_coordinates, spline_filter
from kit import *
import theseus_post as P

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--part', default='')
ap.add_argument('--passes', action='store_true'); ap.add_argument('--only', default='', help='passes to make: sky, sun, gap, aux, pieces')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 4, 3, 2, 1
s.cycles.adaptive_threshold = .03
ss = lambda x, lo, hi: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
_g = {}


def noise(x, y, seed):
    """Smooth value noise, one feature per unit, about -1..1."""
    if seed not in _g: _g[seed] = spline_filter(np.random.default_rng(seed).normal(0, .6, (64, 64)), mode='grid-wrap')
    x, y = np.broadcast_arrays(x, y)
    return map_coordinates(_g[seed], [np.ravel(x + seed * .37) % 64, np.ravel(y + seed * .73) % 64], order=3, mode='grid-wrap', prefilter=False).reshape(x.shape)


def fbm(x, y, seed, o=4, g=.5):
    return sum(noise(x * 2 ** i, y * 2 ** i, seed + i) * g ** i for i in range(o))


# ------------------------------------------------------------------ the hull: a round-bellied merchantman, 12.5 m, sharp at both ends
US = np.array([-6.3, -5.1, -3.2, -1, 1.2, 3.2, 4.9, 6.1])
GS = np.linspace(0, 1, 6)
half = np.array([.05, 1.02, 1.80, 2.12, 2.12, 1.82, 1.02, .05])
zk = np.array([1.25, .92, .78, .74, .74, .78, .90, 1.15]); zs = np.array([4.05, 3.42, 2.96, 2.78, 2.78, 2.92, 3.28, 3.75])
F0, G0 = np.array([.06, .46, .78, .95, 1., .97]), np.array([0, .06, .20, .44, .72, 1])
F1, G1 = np.array([.05, .25, .48, .69, .86, 1.]), np.array([0, .19, .39, .59, .79, 1])
bl = np.array([1, .75, .25, 0, 0, .25, .75, 1])
net = np.zeros((8, 6, 3))
for i in range(8):
    f, g = F0 + (F1 - F0) * bl[i], G0 + (G1 - G0) * bl[i]
    net[i, :, 0] = US[i] + (1.05 * g ** .8 - .35) * ss(US[i], 3.2, 6.1) - (.95 * g ** .8 - .35) * ss(-US[i], 3.2, 6.3)
    net[i, :, 1] = -np.maximum(half[i] * f, .05); net[i, :, 2] = zk[i] + (zs[i] - zk[i]) * g
uu = np.linspace(-6.3, 6.1, 125)
net2 = PchipInterpolator(US, net, axis=0)(uu)
for c in range(3): net2[:, :, c] = gaussian_filter1d(net2[:, :, c], 3, axis=0, mode='nearest') * ss(6.1 - np.abs(uu + .1), 0, .5)[:, None] + net2[:, :, c] * (1 - ss(6.1 - np.abs(uu + .1), 0, .5)[:, None])
SPL = [RectBivariateSpline(uu, GS, net2[..., c], kx=3, ky=3, s=5e-4) for c in range(3)]

def hull(u, g, d=0.):
    """Point on the hull (u along, g up the girth), pushed d outward; and the outward normal."""
    p = np.stack([q.ev(u, g) for q in SPL], -1)
    tu, tg = np.stack([q.ev(u, g, dx=1) for q in SPL], -1), np.stack([q.ev(u, g, dy=1) for q in SPL], -1)
    n = np.cross(tu, tg); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return p + n * np.asarray(d)[..., None], n

NS, T = 8, .07                                           # strakes, plank thickness
def seam(k, u):
    """The line between strake k-1 and k: eased, not ruled."""
    return k / NS + (.006 * noise(np.asarray(u) * .4 + k * 7.3, k * 3.1, 900) if 0 < k < NS else 0)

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
    fib = grain((2.2, 75, 75), 1, 4, .7)                 # fibres
    fib2 = grain((.8, 26, 26), 1, 4, .65)               # streaks
    blot = grain((.9, 5, 5), 1, 5, .65)                   # patches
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
        bs, bd = .35, .004
    else:
        grey = mix(late, (.315, .300, .275), (.140, .128, .112))
        brown = mix(late, (.20, .128, .078), (.080, .046, .027))
        ed = m.ramp(mth('ADD', at('edge'), mth('MULTIPLY', mth('SUBTRACT', blot, .5), .16)), [(.0, .75), (.06, 0.)])
        w_ = mth('ADD', mth('MULTIPLY', ed, .5), mth('MULTIPLY', m.ramp(blot, [(.40, 0.), (.70, 1.)]), warm), clamp=True)
        col = mix(w_, grey, brown)
        col = mix(m.ramp(fib, [(.36, .75), (.58, 0.)]), col, (.050, .040, .032))
        mic = m.ramp(grain((.6, 24, 24), 1, 4, .55, .3), [(.30, 1.), (.345, 0.)])   # hairline checks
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
        bs, bd = .7, .008
    L(col, m.p.inputs['Base Color']); L(ro, m.p.inputs['Roughness']); m.bump(h, bs, bd)
    return m


NEW, OLD = wood('new', 'new'), wood('old', 'old')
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

PCS = []                                                   # the pieces: name, objects, place along the ship
def piece(name, obs, u, k, n, outline, corner, hooks, turns, thick=T): PCS.append(dict(name=name, obs=obs, u=u, k=k, n=n, outline=outline, corner=corner, hooks=hooks, turns=turns, thick=thick))


def plank(k, u0, u1, seed=0, cut=(0., 0.), thick=T, proud=0.):
    q = np.random.default_rng(seed * 101 + k * 7 + 5)
    um = np.linspace(u0, u1, 80); mid = hull(um, seam(k, um) * .5 + seam(k + 1, um) * .5)[0]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; Ln = arc[-1]
    W0 = float(np.linalg.norm(hull((u0 + u1) / 2, seam(k + 1, (u0 + u1) / 2))[0] - hull((u0 + u1) / 2, seam(k, (u0 + u1) / 2))[0])); r = .009
    A_ = np.unique(np.r_[0, .002, .005, .009, np.linspace(.02, Ln - .02, int(Ln / .03)), Ln - .009, Ln - .005, Ln - .002, Ln])
    e = np.array([0, .06, .22, .5, 1.]) * r
    B_ = np.r_[e, np.linspace(r * 1.6, W0 - r * 1.6, int(W0 / .010)), W0 - e[::-1]] / W0
    A, B = np.meshgrid(A_, B_, indexing='ij'); Bm = B * W0
    u = np.interp(A_, arc, um)[:, None] + (cut[0] * (1 - A_ / Ln) + cut[1] * (A_ / Ln))[:, None] * (B - .5)
    lo, hi = seam(k, u), seam(k + 1, u)
    wander = lambda sd: .0022 * fbm(A * 4, 0 * A, sd, 3) + .010 * ss(noise(A * 1.6, 0 * A, sd + 9), .62, 1.1)
    glo, ghi = .0035 + np.maximum(wander(seed + 40), -.002), .0035 + np.maximum(wander(seed + 60), -.002)
    g = lo + (hi - lo) * (glo / W0 + B * (1 - (glo + ghi) / W0))
    de = np.minimum(np.minimum(Bm, W0 - Bm), np.minimum(A, Ln - A)); dd = np.clip(r - de, 0, r)
    h = -(r - np.sqrt(np.maximum(r * r - dd * dd, 0)))
    crk = np.zeros(A.shape); x_ = (B - .5) * 2
    h += q.uniform(-.004, .004) * x_ ** 2 + .006 * noise(A * .9, B * 1.2, seed + 1) + .0022 * fbm(A * 2.5, Bm * 14, seed + 2, 3)
    for i in range(q.integers(5, 10)):
        end = q.random() < .4; l = q.uniform(.3, 1.3); c0 = (0 if q.random() < .5 else Ln) if end else q.uniform(0, Ln); bc = q.uniform(.08, .92) * W0
        w = q.uniform(.002, .005); path = bc + q.normal(0, .010) * (A - c0) + .010 * noise(A * 1.8, 0 * A, seed * 3 + i)
        tp = np.clip(1 - np.abs(A - c0) / l, 0, 1) ** .6 * (1 + .3 * noise(A * 7, 0 * A, seed + i)); v = np.exp(-((Bm - path) / (w * tp + 1e-5)) ** 2) * (tp > .02)
        h -= .010 * v; crk = np.maximum(crk, v)
    knots = [(q.uniform(0, Ln), q.uniform(.15, .85) * W0, q.uniform(.012, .026)) for _ in range(q.poisson(Ln * .8))]
    rg = (W0 * q.uniform(.2, .8), -q.uniform(.05, .2), (q.normal(0, .02), q.normal(0, .02)), q.uniform(.014, .024), seed * 13 % 97)
    base = proud + q.normal(0, .004) + .004 * noise(A_ * .6, 0 * A_, seed + 77)[:, None]
    Pn, n_ = hull(u, g, h + base)
    nb = len(B_); na = len(A_); c_ = np.linspace(0, -thick, 6)[1:]
    bot = np.stack([Pn[:, 0] + n_[:, 0] * c for c in c_[::-1]], 1); top = np.stack([Pn[:, -1] + n_[:, -1] * c for c in c_], 1)
    back = np.stack([Pn[:, j] + n_[:, j] * -thick for j in (nb - 1, nb // 2, 0)], 1)
    V = np.concatenate([bot, Pn, top, back], 1); nr = V.shape[1]
    cB = np.concatenate([np.zeros((na, 5)), Bm, np.full((na, 5), W0), np.tile([W0, W0 / 2, 0], (na, 1))], 1); cC = np.concatenate([np.tile(c_[::-1], (na, 1)), h, np.tile(c_, (na, 1)), np.full((na, 3), -thick)], 1); cA = np.tile(A_[:, None], (1, nr))
    parts = [(V.reshape(-1, 3), gridq(na, nr, 0, True), cA.ravel(), cB.ravel(), cC.ravel(), np.concatenate([np.zeros((na, 5)), crk, np.zeros((na, 8))], 1).ravel())]
    m = na * nr
    for i, fl in ((0, False), (-1, True)):                   # cut ends
        cl = np.linspace(0, -thick, 8); E = Pn[i][None] + n_[i][None] * cl[:, None, None]
        parts.append((E.reshape(-1, 3), gridq(8, nb, m, fl), np.full(8 * nb, A_[i]), np.tile(Bm[i], 8), np.repeat(cl, nb), np.tile(crk[i], 8) * .8)); m += 8 * nb
    V, Q = np.concatenate([x[0] for x in parts]), np.concatenate([x[1] for x in parts]); cA, cB, cC, ck = (np.concatenate([x[i] for x in parts]) for i in (2, 3, 4, 5))
    rr, kn = figure(cA, cB, cC, rg, knots); ed = np.minimum(np.minimum(cB, W0 - cB), np.minimum(cA, Ln - cA) * .8)
    low = ss(-(V[:, 2] + .10 * noise(cA * .5, cB * 0, 555)), -1.42, -1.05)      # pitch below the water line
    pt = .8 * np.exp(-(np.maximum(ed, 0) / .018) ** 1.3) + .06 + .62 * low
    color = (q.uniform(.30, .85), q.uniform(.15, .8), q.choice([.1, .35, .85], p=[.4, .35, .25]))
    ob = solid(f'plank{k}', V, Q, OLD, dict(wc=np.stack([cA + seed * 3.7, cB + seed * 1.3, cC], 1), rr=rr, crk=ck, knot=kn, edge=ed, pitch=pt), color)
    gs = []                                                # treenails, two at every frame
    for x in np.interp(RIBS[(RIBS > u0 + .08) & (RIBS < u1 - .08)], um, arc):
        for f in (.27, .72):
            aa, bb = x + q.normal(0, .015), W0 * (f + q.normal(0, .03)); i, j = int(np.argmin(abs(A_ - aa))), int(np.argmin(abs(B_ * W0 - bb))); gs.append((Pn[i, j], n_[i, j], .015 * q.uniform(.9, 1.1), q.random()))
    pg = pegs(gs)
    E = lambda i, j: Pn[i, j]
    ij = [(i, 0) for i in np.linspace(0, na - 1, 12).astype(int)] + [(i, -1) for i in np.linspace(na - 1, 0, 12).astype(int)]
    n = n_[na // 2, nb // 2].copy(); n[2] = 0; n /= np.linalg.norm(n); at = [int(na * .2), int(na * .8)]
    piece(f'plank {k}', [ob, pg], (u0 + u1) / 2, k, n, [E(*x) for x in ij], [E(0, 0), E(-1, 0), E(-1, -1), E(0, -1)], [E(i, -1) for i in at], [(E(i, -1), E(i, 0)) for i in at])
    return ob


def pegs(gs):
    m = 12; th = np.arange(m) * 2 * np.pi / m; prof = [(1.25, -.002, 1), (1.22, .001, 1), (1.0, .001, .6), (.95, .003, 0), (.5, .004, 0), (.02, .004, 0)]; V, Q, C, K, b = [], [], [], [], 0
    for p, n, r, w in gs:
        t1 = np.cross(n, (0, 0, 1)); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1)
        for rr_, z, kk in prof:
            V.append(p + n * (z + .001) + r * rr_ * (np.cos(th)[:, None] * t1 + np.sin(th)[:, None] * t2)); C.append(np.stack([np.full(m, z + w * 9), r * rr_ * np.cos(th) + w, r * rr_ * np.sin(th)], 1)); K.append(np.full(m, kk * .9))
        i = np.arange(len(prof) * m).reshape(-1, m) + b; jj = np.roll(i, -1, 1); Q.append(np.stack([i[:-1], jj[:-1], jj[1:], i[1:]], -1).reshape(-1, 4)); b += len(prof) * m
    V, Q, C, K = map(np.concatenate, (V, Q, C, K)); z = np.zeros(len(V))
    return solid('pegs', V, Q, OLD, dict(wc=C, rr=np.hypot(C[:, 1], C[:, 2]) / .006, crk=K, knot=z + .2, edge=z + .1, pitch=z + .15), (.3, .6, .1))


RIBS = np.arange(-5.7, 5.7, .46)
def bar(name, pts, w, h, mat=OLD, seed=0, up=(0, 0, 1), color=(.45, .5, .2), round_=.18, taper=None, tar=0., rough=1., n=None):
    """A squared or rounded timber w wide, h deep, along a path."""
    pts = np.asarray(pts, float); q = np.random.default_rng(seed + 1000); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    n = n or max(6, int(L[-1] / .05)); l = np.unique(np.r_[0, .002, .006, np.linspace(.012, L[-1] - .012, n), L[-1] - .006, L[-1] - .002, L[-1]])
    p = np.stack([np.interp(l, L, pts[:, i]) if len(pts) < 4 else PchipInterpolator(L, pts[:, i])(l) for i in range(3)], 1)
    t = np.gradient(p, l, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.asarray(up, float)
    sd = np.cross(t, up); sd /= np.linalg.norm(sd, axis=1, keepdims=True); u2 = np.cross(sd, t)
    m = 40; th = np.linspace(0, 2 * np.pi, m, endpoint=False) + .001; ex = 1 / (1 + (1 - round_) * 9) if round_ < 1 else 1
    cx, cy = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** ex, np.sign(np.sin(th)) * np.abs(np.sin(th)) ** ex
    # even out the points of the squircle
    cx2, cy2 = np.r_[cx, cx[0]] * w / 2, np.r_[cy, cy[0]] * h / 2; cl = np.r_[0, np.cumsum(np.hypot(np.diff(cx2), np.diff(cy2)))]; e = np.linspace(0, cl[-1], m, endpoint=False)
    cx2, cy2 = np.interp(e, cl, cx2), np.interp(e, cl, cy2); k = np.ones(len(l)) if taper is None else np.interp(l / L[-1], np.linspace(0, 1, len(taper)), taper)
    en = np.minimum(l, L[-1] - l); k = k * (1 - .5 * np.maximum(0, .006 - en) / max(w, h) * 2)
    LL, EE = np.meshgrid(l, e, indexing='ij'); z = rough * (.0022 * fbm(LL * 2, EE * 7, seed + 5, 3) * 1.8 + .0008 * noise(LL * 5, EE * 120, seed + 9))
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

# ---- the planking: joints of each strake, staggered
JOINTS = {0: (-2.4, 2.2), 1: (-3.3, .5, 3.9), 2: (-1.6, 2.7), 3: (-3.0, .9, 4.1), 4: (-1.2, 2.9), 5: (-3.4, .3, 3.8), 6: (-1.9, 2.3), 7: (-3.1, 1.1, 4.2)}
for k in range(NS):
    j = [-6.24, *JOINTS[k], 6.04]
    for i in range(len(j) - 1):
        wale = k == 6                                      # the wale stands proud of the rest
        plank(k, j[i] + (.004 if i else 0), j[i + 1] - (.004 if i < len(j) - 2 else 0), k * 10 + i, (.16 if i else 0, .16 if i < len(j) - 2 else 0), T + (.03 if wale else 0), .035 if wale else 0.)


def timber(name, u, k, n, *args, hook=(.25, .75), **kw):
    """A bar that is a piece of its own."""
    pts = np.asarray(args[0], float); w, h = args[1], args[2]; ob = bar(name, *args, **kw)
    v = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f, r_, u_ = P.camera(); P.W, P.H = 1600, 700
    from scipy.spatial import ConvexHull
    c = v.mean(0); q = np.stack([v @ P._a, v @ P._b], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; at = lambda x: np.array([np.interp(x * L[-1], L, pts[:, i]) for i in range(3)])
    ts = np.linspace(0, 1, 14); mid = np.array([at(x) for x in ts]); tg = np.gradient(mid, axis=0); sd = np.cross(tg, P.SUN); sd /= np.linalg.norm(sd, axis=1, keepdims=True)   # outline as the sun sees it
    out = [*(mid + sd * w / 2), *(mid - sd * w / 2)[::-1]]
    lo, hi = [(v - c) @ e for e in (r_, u_)], None; co = [c + r_ * x + u_ * y for x, y in ((lo[0].min(), lo[1].min()), (lo[0].max(), lo[1].min()), (lo[0].max(), lo[1].max()), (lo[0].min(), lo[1].max()))]
    hk = [at(x) for x in hook]; tn = [(p + r_ * w * .55 + u_ * .0, p - r_ * w * .55) if abs(tg[7][2]) > np.abs(tg[7][:2]).max() else (p + (0, 0, h * .6), p - (0, 0, h * .6)) for p in hk]
    piece(name, [ob], u, k, np.asarray(n, float), out, co, hk, tn, h); return ob


# the rail, in three lengths; stem and sternpost; the mast
for i, (u0, u1) in enumerate(((-6.2, -2.2), (-2.19, 1.79), (1.8, 6.0))):
    g_ = np.linspace(u0, u1, 24); p, n = hull(g_, np.ones(24)); n[:, 2] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True); m_ = n[12]
    timber('rail', (u0 + u1) / 2, 8.3, m_, p + (0, 0, .055) - n * .02, .20, .11, OLD, 330 + i, up=(0, 0, 1), color=(.55, .6, .3), round_=.14, tar=.05, hook=(.2, .8), taper=((.6, 1, 1, 1, 1, 1, 1), None, (1, 1, 1, 1, 1, 1, .6))[i])      # its ends die into the posts
gg = np.linspace(.0, 1, 26)
def post(e, tip):
    p = hull(np.full(26, e), gg)[0]; p[:, 1] = 0; p = np.vstack([p, p[-1] + np.asarray(tip, float)]); p[:, 0] = gaussian_filter1d(p[:, 0], 1.2, mode='nearest'); p[:, 2] = gaussian_filter1d(p[:, 2], .8, mode='nearest'); return p
timber('stem', 6.6, 4, (.93, -.37, 0), post(6.1, [(.16, 0, .22), (.26, 0, .48), (.26, 0, .74), (.17, 0, .96)]) + (.06, 0, 0), .22, .30, OLD, 501, up=(1, 0, 0), color=(.5, .5, .3), round_=.14, tar=.10, hook=(.93,), taper=(1, 1, 1, 1, .9, .75))
timber('sternpost', -6.6, 4, (-.6, -.8, 0), post(-6.3, [(-.22, 0, .30), (-.36, 0, .66), (-.38, 0, 1.06), (-.26, 0, 1.42), (.0, 0, 1.66), (.26, 0, 1.70)]) - (.06, 0, 0), .20, .28, OLD, 502, up=(1, 0, 0), color=(.45, .5, .3), round_=.14, tar=.10, hook=(.93,), taper=(1, 1, 1, 1, .85, .55))
MX = .95
timber('mast', MX, 9.5, (0, 0, 1), [(MX, .0, 1.6), (MX - .01, 0, 5), (MX - .05, 0, 9.5)], .26, .26, OLD, 503, up=(0, 1, 0), color=(.62, .75, .2), round_=1, taper=(1, 1, .9), hook=(.5,))
kp = hull(np.linspace(-6.3, 6.1, 42), np.zeros(42))[0] * (1, 0, 1) - (0, 0, .11); kp = np.vstack([kp[0] - (.24, 0, 0), kp, kp[-1] + (.26, 0, 0)])      # long enough for stem and sternpost to stand on
keel = bar('keel', kp, .22, .28, OLD, 505, up=(0, 0, 1), color=(.35, .7, .1), round_=.12, tar=.4)

# frames, deck beams, and the far side
for i, x in enumerate(RIBS):
    g = np.linspace(.02, .985, 40); p, n = hull(np.full(40, x), g, -T - .072)
    p = p[p[:, 1] < -.09]                                  # in the narrow ends the two sides must not cross
    if len(p) < 6: continue
    for m_ in (1, -1): bar('rib', p * (1, m_, 1), .15, .14, OLD, 300 + i, up=(1, .02, 0), color=(.45, .9, 0), round_=.12, tar=.05)
    if i % 3 == 1:
        e = hull(x, .80, -T)[0]; bar('beam', [e, e * (1, -1, 1)], .16, .16, OLD, 350 + i, color=(.4, .8, .1), round_=.12)
U_, G_ = np.meshgrid(np.linspace(-6.28, 6.08, 90), np.linspace(0, 1, 28), indexing='ij'); far = hull(U_, G_, -.02)[0] * (1, -1, 1); sz = far.shape[:2]; z = np.zeros(U_.size)
solid('far side', far.reshape(-1, 3), gridq(*sz), OLD, dict(wc=np.stack([U_, G_ * 3, 0 * U_], -1).reshape(-1, 3), rr=(G_ * 60).ravel(), crk=(np.abs((G_ * NS) % 1 - .5) > .47).astype('f').ravel(), knot=z, edge=z + .1, pitch=z), (.3, .8, .1))
g_ = np.linspace(-6.2, 6.0, 40); p, n = hull(g_, np.ones(40)); n[:, 2] = 0; bar('far rail', (p + (0, 0, .055) - n * .02) * (1, -1, 1), .20, .11, OLD, 340, color=(.5, .6, .3), round_=.14)

# ------------------------------------------------------------------ the yard
hemp = Mat('hemp', rough=.9); co = hemp.coords()
hemp.link(hemp.ramp(hemp.noise(co, 60, 5, .7), [(.3, (.13, .085, .045)), (.7, (.40, .29, .17))]), hemp.p.inputs['Base Color']); hemp.bump(hemp.noise(co, 150, 4, .7), .8, .002)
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


STATIC0 = set(bpy.data.objects)
def front(f):
    """Things nearer the lens than anything that is hoisted."""
    b = set(bpy.data.objects); f()
    for o in set(bpy.data.objects) - b: o['front'] = True


q = np.random.default_rng(9)
for y in (-.62, .62): bar('ways', [(-9, y, .10), (7.6, y, .10)], .34, .20, OLD, 700 + int(y * 10), color=(.35, .9, .1), round_=.12)
for i, x in enumerate(np.arange(-5.4, 5.6, 1.15)):           # blocks under the keel, poppets at the bilge
    zt = float(np.interp(x, US, zk)) - .26
    for j, z in enumerate(np.arange(.20 + .09, zt - .02, .18)): bar('block', [(x + q.normal(0, .03), -.95 + q.normal(0, .05), z), (x + q.normal(0, .03), .95 + q.normal(0, .05), z)], .30, .18, OLD, 720 + i * 3 + j, color=(q.uniform(.3, .7), .8, .1), round_=.10)
    if i % 2 == 0 and abs(x) < 4.6:
        t_ = hull(x, .16, .05)[0]; bar('poppet', [(x + .03, t_[1] - .42, .05), t_], .15, .15, OLD, 760 + i, up=(1, .1, 0), color=(.5, .8, .2), round_=.12)
earth = Mat('earth', rough=.95); co = earth.coords()
earth.link(earth.ramp(earth.noise(co, 1.8, 10, .7), [(.3, (.040, .029, .019)), (.7, (.125, .090, .058))]), earth.p.inputs['Base Color']); earth.bump(earth.noise(co, 9, 10, .75), .9, .05)
mesh('ground', [(-16, -14, 0), (16, -14, 0), (16, 7.6, 0), (-16, 7.6, 0)], [(0, 1, 2, 3)], earth)
for i in range(1100):                                       # chips and shavings, thick near the ship
    x, y = q.uniform(-6, 9), -1.3 - 6.5 * q.random() ** 1.5; k = q.uniform(.6, 1.5) * (1.25 if q.random() < .1 else 1)
    if i % 3: shaving((x, y, .012 * k), (q.uniform(0, 6), q.uniform(-.3, .3), q.uniform(0, 6)), .030 * k, .007 * k, .017 * k, q.uniform(.8, 1.8), q.uniform(.004, .03), i % 40)
    else: box('chip', (.05 * k, .025 * k, .006 * k), (x, y, .006 * k), CURL, rot=(q.uniform(-.2, .2), q.uniform(-.2, .2), q.uniform(0, 6)), bevel=0)


def horse(x, y, yaw, L=1.3, h=.72, sd=0):
    d, e = np.array([math.cos(yaw), math.sin(yaw), 0]), np.array([-math.sin(yaw), math.cos(yaw), 0]); o = np.array([x, y, 0.])
    bar('horse', [o - d * L / 2 + (0, 0, h), o + d * L / 2 + (0, 0, h)], .12, .13, OLD, 810 + sd, color=(.55, .8, .1))
    for u in (-.38, .38):
        for v in (-1, 1): bar('leg', [o + d * u * L * 1.15 + e * v * .30, o + d * u * L + e * v * .03 + (0, 0, h - .03)], .075, .06, OLD, 820 + sd, up=d, color=(.5, .8, .1))


def stock(x, y, yaw, n, rows, L, mat, z0=.72 + .065, sd=0, w=.24, t=.07, pale=(.5, .75)):
    """A stack of planks across two horses."""
    d, e = np.array([math.cos(yaw), math.sin(yaw), 0]), np.array([-math.sin(yaw), math.cos(yaw), 0]); q = np.random.default_rng(sd)
    for r in range(rows):
        for i in range(n - (r > 1) * q.integers(0, 2)):
            l = L * q.uniform(.86, 1.05); c = np.array([x, y, z0 + t / 2 + r * (t + .006)]) + e * (w + .012) * (i - (n - 1) / 2) + d * q.normal(0, .12) + e * q.normal(0, .012); k = q.normal(0, .012)
            bar('board', [c - d * l / 2 - e * l / 2 * k + (0, 0, .01), c, c + d * l / 2 + e * l / 2 * k + (0, 0, .01)], w * q.uniform(.9, 1), t, mat, 1000 + sd * 50 + r * 7 + i, color=(q.uniform(*pale), q.uniform(.2, .7), .4), round_=.10)


def yard():                                                # new timber waiting in the light, bottom right
    yw = .30; horse(6.3, -5.9, yw + 1.57, sd=1); horse(8.1, -5.35, yw + 1.57, sd=2); stock(7.3, -5.6, yw, 4, 2, 3.6, NEW, sd=1, pale=(.0, .5))
yard()
stock(-1.6, -4.6, .06, 5, 3, 4.6, OLD, z0=.12, sd=3, pale=(.4, .9))      # what has come off, on the ground
for x in (-3.0, .1): bar('bearer', [(x, -5.4, .06), (x + .1, -3.8, .06)], .12, .12, OLD, 870, color=(.4, .8, .1))

# the shed: posts and trusses behind the ship, boarded aft, open to the harbour forward
for i, x in enumerate((-13.5, -9.2, -4.9, -.6, 3.7, 8.0, 12.3)):
    bar('post', [(x, 6.6, 0), (x + q.normal(0, .03), 6.6, 7.2)], .34, .34, OLD, 900 + i, up=(0, 1, 0), color=(.42, .8, .1), round_=.12)
    bar('tie', [(x, -9.6, 6.75), (x, 0, 6.82), (x, 6.9, 6.75)], .26, .34, OLD, 910 + i, color=(.4, .8, .1), round_=.12)
    for sd in (-1, 1): bar('brace', [(x, 6.6, 5.3), (x + sd * 1.56, 6.6, 6.94)], .18, .18, OLD, 920 + i * 2 + sd, up=(0, 1, 0), color=(.42, .8, .1))
bar('plate', [(-16, 6.6, 7.0), (0, 6.6, 7.03), (16, 6.6, 7.0)], .30, .32, OLD, 940, color=(.4, .8, .1))
bar('gantry', [(-16, -2.9, 6.45), (0, -2.9, 6.5), (16, -2.9, 6.45)], .24, .34, OLD, 941, color=(.42, .8, .1))
i, x = 0, -16.
while x < 1.0:                                             # the boarded part
    w = q.uniform(.24, .40); bar('board', [(x + w / 2, 6.95, -.05), (x + w / 2 + q.normal(0, .012), 6.95 + q.normal(0, .01), 7.3)], w, .04, OLD, 950 + i, up=(0, 1, 0), color=(q.uniform(.2, .5), .8, .1), n=40); i += 1; x += w + (q.uniform(.008, .02) if q.random() < .8 else .05)
bar('sill', [(1, 6.9, .35), (16, 6.9, .35)], .3, .18, OLD, 990, color=(.4, .8, .1))
bar('prop', [(-2.3, 6.3, 0), (-1.6, 6.8, 5.2)], .16, .16, OLD, 991, up=(0, 1, 0), color=(.5, .7, .2))
for x in (-6.4, -5.95): bar('ladder', [(x, 5.6, 0), (x + .05, 6.7, 5.0)], .08, .06, OLD, 992, up=(0, 1, 0), color=(.6, .7, .2))
for z in np.arange(.35, 4.9, .33): bar('rung', [(-6.44, 5.6 + z * .22, z), (-5.88, 5.6 + z * .22, z)], .04, .04, OLD, 993, color=(.6, .7, .2), round_=1, n=6)
roof = Mat('roof', (.05, .04, .032), .9); mesh('roof', [(-16, -9.6, 7.3), (16, -9.6, 7.3), (16, 7.2, 7.3), (-16, 7.2, 7.3)], [(0, 1, 2, 3)], roof, smooth=False)
mesh('aft', [(-16, -10, 0), (-16, 7, 0), (-16, 7, 7.4), (-16, -10, 7.4)], [(0, 1, 2, 3)], roof, smooth=False)

# the harbour: a painted distance, softened by haze
def backdrop():
    w, h = 1600, 1180; yy, xx = np.mgrid[0:h, 0:w].astype('f'); v = 1 - yy / h; u = xx / w; hor = .325
    from scipy.ndimage import gaussian_filter as gf
    sky = np.array([.50, .52, .55]) * np.ones((h, w, 1)); k = np.clip((v - hor) / (1 - hor), 0, 1)[..., None]
    sky = np.array([.86, .66, .47]) * (1 - k) ** 1.6 + np.array([.34, .44, .58]) * (1 - (1 - k) ** 1.6)
    cl = fbm(u * 9, v * 26, 71, 5); sky = sky * (1 + .10 * cl[..., None])
    for j, (z, amp, c) in enumerate(((.085, .05, (.50, .47, .46)), (.055, .045, (.33, .34, .36)), (.025, .03, (.20, .22, .24)))):   # headlands
        r = hor + z * (.6 + .4 * np.sin(u * 5 + j * 2)) + amp * fbm(u * (5 + 4 * j), 0 * u, 80 + 5 * j, 6, .5) * .6; m = gf(np.clip((r - v) * h / 1.5, 0, 1), .8)[..., None]; m = m * (v > hor - .01)[..., None]; sky = sky * (1 - m) + np.array(c) * m
    d = np.clip((hor - v) / hor, 0, 1); sea = np.array([.62, .53, .43]) * (1 - d[..., None]) ** 2 + np.array([.13, .18, .22]) * (1 - (1 - d[..., None]) ** 2)
    rip = fbm(u * 40 / (.12 + d), 9 / (.03 + d * .5), 90, 4); sea = sea * (1 + .22 * rip[..., None]); m = (v < hor)[..., None]; im = np.where(m, sea, sky)
    q = np.random.default_rng(6)                           # boats at their moorings
    from PIL import Image, ImageDraw
    L = Image.new('L', (w * 3, h * 3)); dr = ImageDraw.Draw(L)
    for bx, sz, dv in ((.40, 120, .045), (.53, 60, .02), (.66, 90, .035), (.33, 50, .012), (.74, 54, .02)):
        x, y = bx * w * 3, (1 - hor + dv) * h * 3; s_ = sz * 3 / 2
        dr.polygon([(x - s_, y - .26 * s_), (x - s_ * .8, y), (x + s_ * .75, y), (x + s_ * 1.05, y - .34 * s_), (x + .6 * s_, y - .20 * s_), (x - .6 * s_, y - .18 * s_)], fill=225); dr.line([(x, y - .1 * s_), (x - .02 * s_, y - 2.1 * s_)], fill=215, width=5); dr.line([(x - .8 * s_, y - 1.75 * s_), (x + .75 * s_, y - 1.95 * s_)], fill=205, width=7)
    m = gf(np.asarray(L.resize((w, h), 1), 'f') / 255, .8)[..., None]; im = im * (1 - m) + np.array([.12, .12, .125]) * m
    bi = bpy.data.images.new('harbour', w, h, float_buffer=True, alpha=False); bi.colorspace_settings.name = 'Linear Rec.709'; px = np.ones((h, w, 4), 'f'); px[..., :3] = im[::-1]; bi.pixels.foreach_set(px.ravel()); bi.update(); return bi
day = bpy.data.materials.new('day'); day.use_nodes = True; nt = day.node_tree; nt.nodes.clear(); em = nt.nodes.new('ShaderNodeEmission'); om = nt.nodes.new('ShaderNodeOutputMaterial'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = backdrop(); tx.extension = 'EXTEND'
nt.links.new(tx.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], om.inputs[0]); DAY = em.inputs[1].default_value = 1.1
bd = mesh('harbour', [(8, 70, -8), (8, 70, 40), (-30, 70, 40), (-30, 70, -8)], [(3, 0, 1, 2)], None, smooth=False)
bd.data.materials.append(day); uv = bd.data.uv_layers.new()
for l in bd.data.loops: c = bd.data.vertices[l.vertex_index].co; uv.data[l.index].uv = ((c.x + 30) / 38, (c.z + 8) / 30)

# ------------------------------------------------------------------ light
SUN = light('SUN', (0, 0, 0), tuple(P.SUN), 11, (1.0, .77, .48), angle=math.radians(P.SUN_DEG))
blk = Mat('gobo', (0, 0, 0), 1)
for poly in P.boards():
    v = [P.plane_point(x, z) for x, z in poly]; o = mesh('gobo', v, [tuple(range(len(v)))], blk, smooth=False)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
for n_ in ('roof', 'aft', 'harbour'): bpy.data.objects[n_].visible_shadow = False
for o in bpy.data.objects:
    if o.name.split('.')[0] in ('tie', 'gantry', 'plate'): o.visible_shadow = False
amb = [light('AREA', (-2, -13, 5), (1, -1, 1.6), 900, (.70, .83, 1), 9, 5),                 # the open side
       light('AREA', (9, 8.5, 4), (3, 0, 2), 500, (.86, .88, 1), 8, 5),                     # the harbour side, a rim along the rail and stem
       light('AREA', (0, 0, 6.2), (0, 0, 0), 60, (.75, .85, 1), 10, 3)]
for l in amb: l.visible_camera = False
world((.45, .60, .85), .10)
cam = camera(P.CAM, P.LOOK, lens=P.LENS, fstop=2.8, focus=P.FOCUS); cam.data.clip_end = 300


# ------------------------------------------------------------------ whose turn is when: a front that travels from bow to stern
q = np.random.default_rng(3); N = len(PCS)
for p in PCS: p['key'] = -p['u'] + .42 * (p['k'] - 4) + q.normal(0, .25)
PCS.sort(key=lambda p: p['key'])
posts = dict(stem=-9., sternpost=2.4)                      # each post goes while the plank ends it covers are still the old ones
first = .5                                                 # so that the still, too, shows her half renewed
for i, p in enumerate(sorted(PCS, key=lambda p: posts.get(p['name'], p['key']))): p['turn'] = ((i + .5) / N + first) % 1
def touch(p, q_):
    A, B = np.array(p['outline']), np.array(q_['outline']); return np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1)).min() < .45
grp = []
for i, p in enumerate(PCS):                                # pieces taken out together for the picture of the gaps must not be neighbours
    used = {PCS[j]['group'] for j in range(i) if touch(p, PCS[j])}; p['group'] = next(g for g in range(20) if g not in used)
NG = max(p['group'] for p in PCS) + 1; print(N, 'pieces', NG, 'groups')


def mats(p, m):
    for o in p['obs']: o.data.materials[0] = m.m
def hide(p, h, only_cam=False):
    for o in p['obs']: o.hide_render = h


def linear(name, spp, bounces=4, denoise=True, alpha=False, samples1=False):
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.render.film_transparent = spp, denoise, bounces, alpha; img = s.render.image_settings
    img.file_format, img.color_mode, img.color_depth = 'OPEN_EXR', 'RGBA' if alpha else 'RGB', '32'; t0 = time.time()
    f = os.path.abspath(f'{a.out}/{name}.exr'); s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w_, h_ = im.size
    q = np.empty(w_ * h_ * 4, 'f'); im.pixels.foreach_get(q); bpy.data.images.remove(im); os.remove(f); print('pass', name, round(time.time() - t0, 1), 's', flush=True); return q.reshape(h_, w_, 4)[::-1, :, :4 if alpha else 3]


def window(x0=0, x1=1, y0=0, y1=1):
    q = s.render; q.use_border = q.use_crop_to_border = (x0, x1, y0, y1) != (0, 1, 0, 1); q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0


def sun_only(on):
    for l in amb: l.hide_render = on
    world((.45, .60, .85), 0 if on else .10); em.inputs[1].default_value = 0 if on else DAY


def flat(color=None):
    """A material that shows a plain value, or the position in space."""
    m = bpy.data.materials.new('flat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    if color is not None: e.inputs[0].default_value = (color, color, color, 1)
    else:
        g = nt.nodes.new('ShaderNodeNewGeometry'); ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (50, 50, 50); nt.links.new(g.outputs['Position'], ad.inputs[0]); nt.links.new(ad.outputs[0], e.inputs[0])
    return m


def passes():
    os.makedirs(a.out, exist_ok=True); todo = a.only.split(',') if a.only else ['sky', 'sun', 'gap', 'aux', 'pieces']; sv = lambda n, x: np.save(f'{a.out}/{n}.npy', x); H = round(a.w * 7 / 16)
    P.W, P.H = a.w, H
    for v, m in (('o', OLD), ('n', NEW)):
        for p in PCS: mats(p, m)
        if v == 'n': window(.2, 1, 0, .86)
        def put(n, x):
            if v == 'n':                                   # only the ship differs: the rest of the frame is that of the old one
                f = np.load(f'{a.out}/{n[:-1]}o.npy'); y0, x0 = round(0 * H), round(.2 * a.w); f[y0:y0 + x.shape[0], x0:x0 + x.shape[1]] = x; x = f
            sv(n, x)
        if 'sky' in todo: SUN.hide_render = True; put('sky' + v, linear('sky' + v, a.spp)); SUN.hide_render = False
        if 'sun' in todo: sun_only(True); put('sun' + v, linear('sun' + v, a.spp)); sun_only(False)
        window()
    for p in PCS: mats(p, OLD)
    if 'gap' in todo:
        for g in range(NG):
            for p in PCS: hide(p, p['group'] == g)
            window(.2, 1, 0, .86); f = np.load(f'{a.out}/skyo.npy') + np.load(f'{a.out}/suno.npy'); x = linear(f'gap{g}', a.spp * 3 // 4); x0 = round(.2 * a.w); f[:x.shape[0], x0:x0 + x.shape[1]] = x; sv(f'gap{g}', f); window()
        for p in PCS: hide(p, False)
    for l in amb: l.visible_glossy = l.visible_glossy
    box_ = []
    for p in PCS:                                          # where each piece is in the picture
        v = np.concatenate([np.array([o.matrix_world @ x.co for x in list(o.data.vertices)[::7]]) for o in p['obs']]); q = P.project(v)[0]; lo, hi = np.floor(q.min(0) - 5), np.ceil(q.max(0) + 6)
        box_.append((int(np.clip(lo[0], 0, a.w - 8)), int(np.clip(hi[0], 8, a.w)), int(np.clip(lo[1], 0, H - 8)), int(np.clip(hi[1], 8, H))))
        zt = np.array(p['outline'])[:, 2].min(); f, r, u = P.camera(); c = np.array(p['corner']).mean(0) + p['n'] * .6; d = (c - P.CAM) @ f / f[:2].dot(f[:2]) ** .5
        p['rise'] = float(P.CAM[2] + d * (.5 * 700 / 1600 * 36 / P.LENS + f[2]) - zt + .55)
    if 'aux' in todo or 'pieces' in todo:
        json.dump(dict(groups=NG, pieces=[dict(name=p['name'], turn=p['turn'], group=p['group'], n=np.array(p['n']).tolist(), outline=np.array(p['outline']).tolist(), corner=np.array(p['corner']).tolist(), hooks=np.array(p['hooks']).tolist(), turns=np.array(p['turns']).tolist(), rise=p['rise'],
                  out=.0 if p['name'] == 'mast' else .75, drift=0. if p['name'] in ('mast', 'stem', 'sternpost') else .9, roll=0 if p['name'] == 'mast' else 1) for p in PCS]), open(f'{a.out}/pieces.json', 'w'))
    if 'pieces' in todo:
        s.view_layers[0].use = True; shown = {o: o.hide_render for o in bpy.data.objects}
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = True
        for i, p in enumerate(PCS):
            hide(p, False); x0, x1, y0, y1 = box_[i]; window(x0 / a.w, x1 / a.w, y0 / H, y1 / H); q = {}
            for v, m in (('n', NEW), ('o', OLD)):
                mats(p, m); SUN.hide_render = True; q['f' + v] = linear(f'p{i}f{v}', max(16, a.spp // 2), 1, True, True); SUN.hide_render = False; sun_only(True); q['s' + v] = linear(f'p{i}s{v}', 16, 0, True, True); sun_only(False)
            mats(p, OLD); bpy.context.view_layer.material_override = POSM; cam.data.dof.use_dof = False; q['pos'] = linear(f'p{i}pos', 1, 0, False); cam.data.dof.use_dof = True; bpy.context.view_layer.material_override = None
            np.savez(f'{a.out}/piece{i}.npz', at=(x0, y0), **q); hide(p, True)
        for o, h in shown.items(): o.hide_render = h
        window()
    if 'aux' in todo:
        cam.data.dof.use_dof = False; bpy.context.view_layer.material_override = POSM; sv('pos', linear('pos', 1, 0, False))
        tall = [p for p in PCS if p['name'] in ('stem', 'sternpost', 'mast', 'rail')]
        for p in tall: hide(p, True)
        sv('posopen', linear('posopen', 1, 0, False))       # and with nothing standing against the sky
        for p in tall: hide(p, False)
        bpy.context.view_layer.material_override = None
        zero, fr = flat(0), flat(200)                       # which piece every quarter-pixel shows
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE') and o.data.materials: o.data.materials[0] = fr if o.get('front') else zero
        for i, p in enumerate(PCS):
            for o in p['obs']: o.data.materials[0] = flat(i + 1)
        s.render.resolution_x, s.render.resolution_y = a.w * 4, H * 4; s.cycles.pixel_filter_type = 'BOX'; s.cycles.filter_width = .01; sv('id', linear('id', 1, 0, False)[..., :1]); s.render.resolution_x, s.render.resolution_y = a.w, H
        img = s.render.image_settings; n = 40; ax = 2 ** np.linspace(-13, 5, n); b, g_, r = np.meshgrid(ax, ax, ax, indexing='ij')      # the view transform as a table
        im = bpy.data.images.new('lut', n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
        q = np.ones((n, n * n, 4), 'f'); q[..., 0] = r.transpose(1, 0, 2).reshape(n, -1); q[..., 1] = g_.transpose(1, 0, 2).reshape(n, -1); q[..., 2] = b.transpose(1, 0, 2).reshape(n, -1)
        im.pixels.foreach_set(q.ravel()); im.update(); img.file_format, img.color_mode, img.color_depth = 'PNG', 'RGB', '16'; f = os.path.abspath(f'{a.out}/lut.png'); im.save_render(f, scene=s)
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; q = np.empty(n ** 3 * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{a.out}/lut.npy', q.reshape(n, n, n, 4).transpose(1, 0, 2, 3)[..., :3])


POSM = flat()
if a.passes: passes()
else:
    if a.part: window(*map(float, a.part.split(',')))
    for p in PCS: mats(p, NEW if ((a.t - p['turn']) % 1) < .35 else OLD)
    render(a.out)
