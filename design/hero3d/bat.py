"""What is it like to be a bat? One bat hunting a moth by moonlight.

python bat.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1] [--moth] [--zoom 2]
--t is the position in one wingbeat. The bat is rendered alone, on a transparent film, in linear light.
A single picture is composited over the sky of bat_post.py; --frames writes the layers OUT % i as .npz for it.
"""
import argparse, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default='')
ap.add_argument('--part', default=''); ap.add_argument('--moth', action='store_true', help='render the moth instead')
ap.add_argument('--zoom', type=float, default=1, help='render the window this many times larger, for the post step to scale down')
a = ap.parse_args()
a.part = a.part or ('.5437,.6037,.3457,.4829' if a.moth else '.575,.955,.05,.75')
s = reset(round(a.w * a.zoom), round(a.w * a.zoom * 7 / 16), a.spp)
s.view_settings.view_transform = 'Raw'
s.render.film_transparent = True
s.cycles.transparent_max_bounces = 16; s.cycles.max_bounces = 8; s.cycles.adaptive_threshold = .012
s.cycles.sample_clamp_indirect = 4
s.render.use_motion_blur, s.render.motion_blur_shutter, s.render.motion_blur_position = True, 1.0, 'START'
try: s.cycles_curves.shape = 'RIBBONS'
except Exception: pass
TAU = 2 * math.pi
rng = np.random.default_rng(11)
sm = lambda x, lo=0., hi=1.: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
mix = lambda p, q, u: p + (q - p) * u
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# One unit is 10 cm. The bat's own axes: x to its right, y forwards, z up.
# ---------------------------------------------------------------- the wing: a jointed plan, then bent into the beat
PH = .60                                               # where in the stroke the loop begins
SH = np.array([.10, .20]); SZ = .055


def dirv(deg):
    r = np.radians(deg); return np.stack([np.cos(r), np.sin(r)], -1)


def arc(p, deg, length, curve, n=61, kinks=()):
    """A finger in the plan: a gentle curve with small bends at its joints."""
    u = np.linspace(0, 1, n); d = deg - curve * u
    for at, bend in kinks: d = d - bend * sm(u, at - .03, at + .03)
    st = dirv(d) * length / (n - 1)
    return p + np.vstack([[0, 0], np.cumsum((st[:-1] + st[1:]) / 2, 0)])


def plan(f):
    """The wing seen from above, f = 0 spread, 1 folded."""
    E = SH + .37 * dirv(mix(-20, -52, f)); W = E + .64 * dirv(mix(33, 64, f))
    d3 = arc(W, mix(-7, -62, f), 1.12, 24, kinks=((.52, 8), (.74, 10)))
    d2 = arc(W, mix(1, -56, f), .50, 16)
    d4 = arc(W, mix(-33, -80, f), .98, 14, kinks=((.60, 8), (.80, 6)))
    d5 = arc(W, mix(-55, -96, f), .86, 30, kinks=((.62, 10), (.82, 8)))
    th = arc(W, mix(62, 40, f), .15, 40)
    return dict(E=E, W=W, d2=d2, d3=d3, d4=d4, d5=d5, th=th)


def beat(t):
    """Joint angles through one stroke. t = 0 is late in the downstroke, wings half down and fingers fanned."""
    p = t + PH
    c = lambda k, lag: math.cos(TAU * (k * p - lag))
    up = (.5 - .5 * math.cos(TAU * (p - .26))) ** 1.6      # bell round the middle of the upstroke
    down = (.5 + .5 * math.cos(TAU * (p - .27))) ** 1.1
    return dict(arm=math.radians(8 + 39 * c(1, 0) + 5 * c(2, .1)), hand=math.radians(1 + 48 * c(1, .10) + 7 * c(2, .2)),
                fold=.09 + .50 * up, down=down, up=up, p=p)


class Wing:
    def __init__(self, t):
        b = self.b = beat(t); q = self.q = plan(b['fold'])
        x = np.linspace(SH[0], 2.4, 500); wx = q['W'][0]
        th = mix(b['arm'], b['hand'], sm(x, wx - .22, wx + .34)) - .20 * sm(x, wx + .3, wx + 1.1) * (.35 + .65 * b['down']) + .34 * b['down'] * sm(x, wx + .35, wx + 1.0)
        X = SH[0] + np.r_[0, np.cumsum(np.cos(th[:-1]) * np.diff(x))]; Z = SZ + np.r_[0, np.cumsum(np.sin(th[:-1]) * np.diff(x))]
        self.tab = x, X, Z, th

    def lift(self, P, flex=0):
        """Plan (x, y) to space: bent along the span, swung forward on the way down, twisted towards the tip."""
        x, X, Z, th = self.tab; q, b = self.q, self.b; P = np.asarray(P, float)
        px, py = P[..., 0], P[..., 1]
        i = lambda T: np.interp(px, x, T)
        a_, h = i(th), 0
        dist = sm(px, q['W'][0] * .5, q['W'][0] + .9)
        tw = (.30 * b['down'] - .30 * b['up'] + .04) * dist
        h = tw * (q['W'][1] - py) - .09 * flex
        n = np.stack([-np.sin(a_), 0 * a_, np.cos(a_)], -1)
        out = np.stack([i(X), py - .30 * (i(Z) - SZ), i(Z)], -1) + n * h[..., None]
        return out

    def bones(self):
        q, u = self.q, np.linspace(0, 1, 61); f2 = u ** 2
        o = {k: self.lift(q[k], f2) for k in ('d2', 'd3', 'd4', 'd5')}
        up = np.stack([0 * u, 0 * u, .07 * np.sin(u * 1.9)], -1)
        o['th'] = self.lift(q['th']) + up
        self.S2, self.E2, self.W2 = SH, q['E'], q['W']
        o['hum'] = self.lift(mix(SH, q['E'], u[:, None])); bow = np.sin(u * math.pi)[:, None] * .018
        fa = mix(q['E'], q['W'], u[:, None]) + bow * dirv(mix(33, 64, self.b['fold']) + 90)
        o['fa'] = self.lift(fa)
        # leg: the thigh stays with the body, the foot is drawn a little by the membrane
        k = self.b['arm']
        hip = np.array([.075, -.36, .0]); knee = np.array([.17, -.47, .035 + .02 * k]); ank = np.array([.235, -.64, -.01 + .05 * k])
        o['leg'] = np.vstack([mix(hip, knee, np.linspace(0, 1, 30)[:, None]), mix(knee, ank, np.linspace(0, 1, 31)[:, None])])
        flank = np.vstack([[SH[0] + .0, SH[1], SZ], [.135, .08, .03], [.128, -.10, .015], [.10, -.28, .01], hip, knee, ank])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(flank, axis=0), axis=1))]; L /= L[-1]
        fl = np.stack([np.interp(np.linspace(-.12, 1.12, 77), L, flank[:, j]) for j in range(3)], -1); fl = np.stack([np.convolve(fl[:, j], np.hanning(17) / np.hanning(17).sum(), 'valid') for j in range(3)], -1); o['flank'] = fl + (flank[0] - fl[0]) * (1 - u[:, None]) + (flank[-1] - fl[-1]) * u[:, None]
        tail = np.array([[0, -.38, -.0], [0, -.55, .01 + .02 * k], [0, -.74, -.03 + .03 * k], [0, -.90, -.10 + .03 * k]])
        o['tail'] = np.stack([np.interp(u, [0, .33, .68, 1], tail[:, j]) for j in range(3)], -1)
        o['calc'] = mix(ank, np.array([.10, -.83, -.075 + .03 * k]), u[:, None] * .75)
        return o


def at(c, u):
    """Point on a sampled curve at parameter u."""
    x = np.clip(u, 0, 1) * (len(c) - 1); i = np.minimum(x.astype(int), len(c) - 2); f = (x - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f


NU, NV = 64, 48
UU, VV = np.meshgrid(np.linspace(0, 1, NU), np.linspace(0, 1, NV), indexing='ij')


def panel_normal(P):
    return unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))


def panels(o, b, flat=False):
    """The membranes, each a sheet stretched between two bones: billowed by the air, slack while the wing folds."""
    out = []; u, v = UU, VV; bell = 4 * v * (1 - v); p = b['p']
    def billow(P, amp, sgn, slack=1.):
        if flat: return P
        w = sm(u, 0, .25)
        rip = .009 * b['up'] * slack * np.sin(TAU * (2.6 * v + 1.3 * u * (1 - v)) - TAU * p) * bell + .0045 * b['up'] * np.sin(TAU * (5 * v - 2.1 * u) + TAU * 2 * p) * bell
        am = amp * (b['down'] - .30 * b['up'] + .10)
        return P + sgn * panel_normal(P) * ((am * bell ** .8 * np.sin(np.clip(u * 1.02, 0, 1) * math.pi * .62) + rip) * w)[..., None]
    for ka, kb, sc, amp, ea, eb in (('d4', 'd3', .16, .13, 1, 1), ('d5', 'd4', .22, .17, 1, 1), ('d3', 'd2', .03, .01, .50, 1)):
        uu = u * (1 - sc * bell ** .85 * u ** 1.5)
        P = at(o[ka], uu * ea) * (1 - v)[..., None] + at(o[kb], uu * eb) * v[..., None]
        out.append(billow(P, amp, 1))
    # arm wing: a Coons patch between body, arm and fifth finger
    lead = np.vstack([o['hum'][:-1], o['fa']]); le = np.linspace(0, 1, 121)
    top = at(lead, v[0]); lf = at(o['flank'], u[:, 0]); rt = at(o['d5'], u[:, 0])
    ank, tip = o['flank'][-1], o['d5'][-1]; vv = v[0][:, None]
    sag = (4 * vv * (1 - vv)) ** .9
    bot = ank * (1 - vv) + tip * vv + sag * .37 * (top[60 * NV // 121] - (ank + tip) / 2)
    U, V = u[..., None], v[..., None]
    ld, rd = lf - mix(lf[0], lf[-1], u[:, :1]), rt - mix(rt[0], rt[-1], u[:, :1])
    P = (1 - U) * top[None] + U * bot[None] + (1 - V) ** 3 * ld[:, None] + V ** 1.6 * rd[:, None]
    out.append(billow(P, .27, 1, .8))
    # in front of the elbow
    nk = np.array([.075, .30, .06]); W = o['fa'][-1]
    line = nk * (1 - vv) + (W + (0, .01, 0)) * vv
    lead2 = line + (4 * vv * (1 - vv)) * .10 * (top[60 * NV // 121] - line[NV // 2])
    P = top[None] * (1 - U) + lead2[None] * U
    out.append(billow(P, .05, 1, .3))
    # between the legs and the tail
    edge = np.vstack([o['leg'][:-1], o['calc']])
    uu = u * (1 - .05 * bell * u)
    P = at(o['tail'], uu) * (1 - V) + at(edge, uu) * V
    P = P + np.array([0, 0, 1.]) * (.03 * bell * u * (1 if not flat else 0))[..., None]
    out.append(P)
    return out


REST = dict(fold=.0, down=0, up=0, arm=0, hand=0, p=0)
class Flat(Wing):
    def __init__(self):
        self.b = REST; self.q = plan(0); x = np.linspace(0, 2.6, 9); self.tab = x, x, 0 * x, 0 * x
UV = [P[..., :2] for P in panels(Flat().bones(), REST, True)]
QF = plan(0)

# ---------------------------------------------------------------- blood vessels and elastic fibres, drawn on the flat wing
TX0, TY0, TWX, TWY, TPX = -.05, -1.05, 2.2, 1.65, 900


def wing_maps():
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter, map_coordinates
    w, h = int(TWX * TPX), int(TWY * TPX); im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im); g = np.random.default_rng(4)
    px = lambda p: ((p[0] - TX0) * TPX, h - (p[1] - TY0) * TPX)
    from scipy.spatial import cKDTree
    st = .0065
    def grow(P, roots, count):
        """Vessels grow towards skin that has none yet, and are as thick as what they feed asks for."""
        iu, iv = g.uniform(0, NU - 1.001, count), g.uniform(0, NV - 1.001, count); a0, b0 = iu.astype(int), iv.astype(int); fu, fv = (iu - a0)[:, None], (iv - b0)[:, None]
        T = (P[a0, b0] * (1 - fu) + P[a0 + 1, b0] * fu) * (1 - fv) + (P[a0, b0 + 1] * (1 - fu) + P[a0 + 1, b0 + 1] * fu) * fv
        X = np.array(roots, float); par = [-1] * len(X); live = np.ones(len(T), bool); D = np.zeros_like(X)
        for _ in range(260):
            if live.sum() < 5: break
            dist, k = cKDTree(X).query(T[live]); L = T[live]; near = dist < .42; new = {}
            for q_, m_ in zip(k[near], L[near]): new.setdefault(q_, []).append(unit(m_ - X[q_]))
            A = []
            for q_, vs in new.items():
                d = np.mean(vs, 0) + .55 * D[q_] + g.normal(0, .30, 2)
                d = unit(d); A.append(X[q_] + st * d); par.append(q_); D = np.vstack([D, d])
            if not A: break
            X = np.vstack([X, A]); dist, _k = cKDTree(np.array(A)).query(T); live &= dist > .024
        load = np.zeros(len(X))
        for q_ in range(len(X) - 1, -1, -1):
            load[q_] = max(load[q_], 1)
            if par[q_] >= 0: load[par[q_]] += load[q_]
        rad = np.clip(.00075 * load ** .36, .0013, .0085)
        for q_ in range(len(X)):
            if par[q_] >= 0:
                dr.line([px(X[par[q_]]), px(X[q_])], fill=int(255 * min(1, .34 + rad[q_] / .0060)), width=max(1, round(rad[q_] * 2 * TPX)))
    E, W = QF['E'], QF['W']
    grow(UV[3], [(.13, .06), (.135, -.22), E + (.0, -.02), E * .5 + W * .5 + (0, -.03), W + (0, -.02)], 1500)
    grow(UV[0], [W + (.02, -.004), QF['d4'][20], QF['d3'][26]], 700); grow(UV[1], [W + (.012, -.012), QF['d5'][16], QF['d4'][24]], 800)
    grow(UV[4], [(.14, .24), E + (.02, .03)], 250); grow(UV[5], [(.03, -.42), (.10, -.42)], 220)
    vein = gaussian_filter(np.asarray(im, 'f') / 255, 1.0)
    vein = np.clip(vein * 1.15, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype('f'); X = xx / TPX + TX0; Y = (h - yy) / TPX + TY0
    # elastic fibres: fine pale strands that fan out, about square to the fingers
    R = np.hypot(X - W[0], Y - W[1]); A = np.arctan2(Y - W[1], X - W[0])
    nz = lambda sx, sy, sd: gaussian_filter(np.random.default_rng(sd).normal(0, 1, (700, 700)).astype('f'), (sy, sx), mode='wrap') - gaussian_filter(np.random.default_rng(sd).normal(0, 1, (700, 700)).astype('f'), (sy, sx * 2.2), mode='wrap') * 1.0
    def look(n, u_, v_): n = n / n.std(); return map_coordinates(n, [v_ % 700, u_ % 700], order=1, mode='wrap')
    fan = look(nz(16, 1.1, 1), A * 160, R * 330); arm = look(nz(26, 1.2, 2), (X * .8 - Y * .6) * 160, (X * .6 + Y * .8) * 330)
    side = sm(A, -1.45, -1.15); fib = fan * side + arm * (1 - side)
    mott = gaussian_filter(g.normal(0, 1, (h // 6 + 1, w // 6 + 1)), 5); mott = np.asarray(Image.fromarray((mott / mott.std()).astype('f')).resize((w, h), 3))
    fine = gaussian_filter(g.normal(0, 1, (h, w)), 1.5); fine /= fine.std()
    return np.stack([vein, np.clip(.5 + .16 * fib, 0, 1), np.clip(.5 + .13 * mott + .06 * fine, 0, 1), np.ones_like(vein)], -1)[::-1].astype('f')


def membrane_mat():
    m = Mat('membrane'); t = m
    M = wing_maps(); im = bpy.data.images.new('wing', M.shape[1], M.shape[0], float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(M.ravel()); im.update()
    tx = t.node('ShaderNodeTexImage', image=im, extension='EXTEND'); uv = t.node('ShaderNodeUVMap'); t.link(uv.outputs[0], tx.inputs[0])
    sep = t.node('ShaderNodeSeparateColor'); t.link(tx.outputs[0], sep.inputs[0]); vein, fib, mott = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    ed = t.node('ShaderNodeAttribute', attribute_name='thick').outputs['Fac']
    def mth(op, x, y):
        n = t.node('ShaderNodeMath', operation=op)
        for q_, inp in zip((x, y), n.inputs):
            if hasattr(q_, 'links'): t.link(q_, inp)
            else: inp.default_value = q_
        return n.outputs[0]
    # light coming through: amber where the skin is thinnest, dark along vessels and near the bones
    lit = mth('MULTIPLY', mth('MULTIPLY', t.ramp(vein, [(0, 1.), (.75, .34)]), t.ramp(ed, [(0, 1.), (1, .10)])), t.ramp(fib, [(.15, .82), (.85, 1.14)]))
    lit = mth('MULTIPLY', lit, t.ramp(mott, [(.2, .72), (.8, 1.15)]))
    col = t.ramp(lit, [(0, (.008, .004, .004)), (.35, (.050, .031, .025)), (.72, (.185, .134, .108)), (1, (.40, .305, .246))])
    # skin scatters light forwards: it glows, and warms, where the moon stands behind it
    ds = t.node('ShaderNodeVectorMath', operation='DISTANCE'); t.link(t.node('ShaderNodeNewGeometry').outputs['Position'], ds.inputs[0]); ds.inputs[1].default_value = (HOME.x + 2.3, 1.0, HOME.z + .9)
    fw = t.node('ShaderNodeMapRange'); t.link(ds.outputs['Value'], fw.inputs[0])
    for i_, v_ in ((1, 1.3), (2, 4.4), (3, 0), (4, 1)): fw.inputs[i_].default_value = v_
    tint = t.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); tint.inputs[0].default_value = 1
    t.link(col, tint.inputs[6]); t.link(t.ramp(fw.outputs[0], [(0, (1.0, .86, .73)), (.45, (.62, .575, .53)), (1, (.36, .37, .38))]), tint.inputs[7])
    tr = t.node('ShaderNodeBsdfTranslucent'); t.link(tint.outputs[2], tr.inputs[0])
    t.link(t.ramp(vein, [(0, (.080, .061, .054)), (1, (.040, .029, .027))]), m.p.inputs['Base Color'])
    m.set('Roughness', .58); m.set('Specular IOR Level', .15)
    bh = mth('ADD', mth('MULTIPLY', vein, .9), mth('ADD', mth('MULTIPLY', fib, 1.1), mth('MULTIPLY', mott, .5)))
    b = m.bump(bh, .5, .006); t.link(b.outputs[0], tr.inputs['Normal'])
    mx = t.node('ShaderNodeMixShader'); mx.inputs[0].default_value = .62
    t.link(m.p.outputs[0], mx.inputs[1]); t.link(tr.outputs[0], mx.inputs[2]); t.link(mx.outputs[0], m.out.inputs[0])
    return m


# ---------------------------------------------------------------- moving meshes, with the next moment as a shape key for motion blur
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
root = bpy.data.objects.new('bat', None); s.collection.objects.link(root)


class Moving:
    def __init__(self, name, faces, mat, nv, parent=root):
        self.ob = mesh(name, np.zeros((nv, 3)), faces, mat); self.ob.parent = parent
        self.ob.shape_key_add(name='a'); k = self.k = self.ob.shape_key_add(name='b')
        k.value = 0; k.keyframe_insert('value', frame=1); k.value = 1; k.keyframe_insert('value', frame=2)
    def set(self, A, B):
        me = self.ob.data
        A, B = A.astype('f').ravel(), B.astype('f').ravel()
        me.vertices.foreach_set('co', A)
        me.shape_keys.key_blocks[0].data.foreach_set('co', A); self.k.data.foreach_set('co', B); me.update()


def grid_faces(n, m, off=0, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing='ij'); k = (j + 1) % m
    return (np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + k, i * m + k], -1).reshape(-1, 4) + off).tolist()


def sweep(c, r, n=10):
    """Rings round a curve."""
    T = unit(np.gradient(c, axis=0)); ref = np.array([.13, .21, .97]); A = unit(np.cross(T, ref)); B = np.cross(T, A)
    an = np.arange(n) * TAU / n; r = np.broadcast_to(r, len(c))[:, None, None]
    return c[:, None] + r * (np.cos(an)[None, :, None] * A[:, None] + np.sin(an)[None, :, None] * B[:, None])


U61 = np.linspace(0, 1, 61)
knob = lambda *js: sum(h * np.exp(-((U61 - x) / w) ** 2) for x, h, w in js)
RAD = {  # thickness of each bone with its flesh, swelling at the joints
    'hum': .058 - .022 * U61 + knob((1, .008, .08)), 'fa': .036 - .017 * U61 + knob((0, .008, .06), (1, .010, .05)),
    'd2': .0085 - .004 * U61, 'd3': .0165 - .0115 * U61 + knob((.52, .0050, .025), (.74, .0035, .02), (0, .004, .05)),
    'd4': .0155 - .0110 * U61 + knob((.60, .0045, .025), (.80, .003, .02)), 'd5': .0165 - .0115 * U61 + knob((.62, .0045, .025), (.82, .003, .02)),
    'th': np.where(U61 < .62, .0105 + knob((.55, .003, .06)), .0095 * (1 - (U61 - .62) / .39) ** .8), 'leg': .030 - .018 * U61 + knob((.5, .005, .05)),
    'tail': .015 - .011 * U61, 'calc': .007 - .004 * U61}
BONES = list(RAD)


def wing_verts(t):
    w = Wing(t); o = w.bones(); P = panels(o, w.b); bn = np.concatenate([sweep(o[k], RAD[k]).reshape(-1, 3) for k in BONES])
    toes = []
    ank = o['leg'][-1]
    for i in range(5):  # toes with small hooked claws
        u = U61[::6][:, None]; d = np.array([.04 + (i - 2) * .018, -.10, -.03])
        toes.append(sweep(ank + d * u + np.array([0, 0, -.04]) * u ** 3, .0065 * (1 - u[:, 0] * .8), 6).reshape(-1, 3))
    return np.concatenate([p.reshape(-1, 3) for p in P]), np.concatenate([bn] + toes), o


def build_wings():
    mem, nP = membrane_mat(), len(UV); n = NU * NV
    f = sum((grid_faces(NU, NV, i * n) for i in range(nP)), [])
    skin = Mat('skin', (.040, .028, .025), .40, Subsurface_Weight=.05, Subsurface_Scale=.02); skin.set('Subsurface Radius', (1, .8, .7))
    skin.bump(skin.noise(skin.coords(), 60, 4), .3, .004)
    bf, off = [], 0
    for k in BONES: bf += grid_faces(61, 10, off, True); off += 610
    for i in range(5): bf += grid_faces(11, 6, off, True); off += 66
    th = []
    e = lambda v, w: np.exp(-v / w)
    for i in range(nP):
        q = e(VV, .06) + e(1 - VV, .06) + .35 * e(UU, .3)
        if i == 3: q = e(1 - VV, .06) + 1.0 * e(VV, .20) + .95 * e(UU, .16)
        if i == 4: q = e(UU, .10) + e(1 - UU, .06) + .3
        if i == 5: q = e(VV, .05) + e(1 - VV, .06) + .9 * e(UU, .12) + .38
        if i == 2: q = q + .5
        q = q + .55 * np.exp(-((1 - UU) / .012))       # the free edge is a slightly thicker band
        th.append(np.clip(q, 0, 1).ravel())
    out = []
    for sd in (1, -1):
        A = Moving('membrane', f, mem, nP * n); B = Moving('bones', bf, skin, off)
        me = A.ob.data; ul = me.uv_layers.new(name='UVMap'); uv = np.concatenate([p.reshape(-1, 2) for p in UV])
        uv = (uv - (TX0, TY0)) / (TWX, TWY); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        ul.data.foreach_set('uv', uv[li].astype('f').ravel())
        me.attributes.new('thick', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(th).astype('f'))
        out.append((sd, A, B))
    return out


# ---------------------------------------------------------------- body: blended ellipsoids, opened out from a spine
ELL = [((0, .06, .0), (.150, .27, .155)), ((0, -.16, .0), (.125, .27, .115)), ((0, .17, -.045), (.115, .15, .115)), ((0, .30, .03), (.095, .14, .095)),
       ((0, .455, .045), (.108, .125, .100)), ((0, .535, .015), (.070, .085, .058)), ((0, .598, .012), (.040, .048, .036)), ((.030, .612, .026), (.021, .024, .020)),
       ((.055, .500, -.006), (.050, .070, .046)), ((.090, .19, .035), (.085, .090, .075)), ((0, -.36, .0), (.085, .11, .070))]


def body_sdf(P):
    d = None
    for c, r in ELL:
        q = P.copy()
        if c[0]: q[..., 0] = np.abs(q[..., 0])
        q = (q - c) / r; k = np.linalg.norm(q, axis=-1); v = (k - 1) * min(r)
        w = .035 if c[1] < .4 else .016
        d = v if d is None else (lambda h: v * (1 - h) + d * h - w * h * (1 - h))(np.clip(.5 + .5 * (v - d) / w, 0, 1))
    return d


NECK = np.array([0, .30, .02])


def turn_head(P, nod=0.):
    """The head looks along the flight path while the body hangs below it, and turns a little towards the moth."""
    w = sm(P[:, 1], .24, .42)[:, None]; pit, yaw = math.radians(-34 + nod), math.radians(-30)
    Q = P - NECK
    R = np.array(Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pit, 3, 'X')) 
    return P * (1 - w) + (Q @ R.T + NECK) * w


def build_body():
    n, m = 150, 72; y = np.interp(np.linspace(0, 1, n), [0, .04, .5, .96, 1], [-.462, -.44, .18, .628, .6445]); an = np.arange(m) * TAU / m
    cz = np.interp(y, [-.5, 0, .3, .45, .6, .7], [0, 0, .025, .035, .014, .014]); C = np.stack([0 * y, y, cz], -1)
    D = np.stack([np.cos(an), 0 * an, np.sin(an)], -1); lo, hi = np.zeros((n, m)), np.full((n, m), .35)
    for _ in range(24):
        md = (lo + hi) / 2; ins = body_sdf(C[:, None] + D * md[..., None]) < 0; lo, hi = np.where(ins, md, lo), np.where(ins, hi, md)
    P = C[:, None] + D * lo[..., None]; F = np.array(grid_faces(n, m, 0, True))
    e = 1e-3; p = P.reshape(-1, 3); N = unit(np.stack([body_sdf(p + e * k) - body_sdf(p - e * k) for k in np.eye(3)], -1))
    skin = Mat('hide', (.085, .052, .044), .42, Subsurface_Weight=.2, Subsurface_Scale=.02)
    # bare dark muzzle, a slightly open mouth
    ob = mesh('body', turn_head(p), F, skin); ob.parent = root
    return p, N, F


def ear(sd):
    """A long leaf-shaped ear, hollow towards the front, with cross ribs."""
    n, m = 44, 29; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-1, 1, m), indexing='ij')
    wd = .098 * np.interp(u, np.linspace(0, 1, 11), [.62, .80, .93, 1., 1., .96, .90, .80, .67, .48, .16])
    L = .335; curl = 1.75 - .95 * u                      # half angle of the rolled section
    x = wd * np.sin(v * curl) / np.sin(np.minimum(curl, math.pi / 2)); back = wd * (np.cos(v * curl) - 1) * .95
    ribs = .0035 * np.sin(u * 58) * sm(u, .2, .4) * (1 - v ** 2)
    loc = np.stack([x, back - ribs, u * L - .012 * v ** 2], -1).reshape(-1, 3)   # hollow side faces +y
    loc[:, 1] -= .06 * (loc[:, 2] / L) ** 2
    R = Matrix.Rotation(math.radians(20 * sd), 3, 'Y') @ Matrix.Rotation(math.radians(-6), 3, 'X') @ Matrix.Rotation(math.radians(-22 * sd), 3, 'Z')
    return loc @ np.array(R).T + (sd * .062, .435, .108), u, v


def build_head():
    em = Mat('ear', (.085, .058, .049), .5); tr = em.node('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.30, .15, .10, 1)
    nz = em.noise(em.coords(scale=(26, 26, 5)), 1.0, 4, .6); em.link(em.ramp(nz, [(.30, (.100, .062, .050)), (.70, (.27, .185, .145))]), tr.inputs[0]); em.bump(nz, .3, .006)
    mx = em.node('ShaderNodeMixShader'); mx.inputs[0].default_value = .5; em.link(em.p.outputs[0], mx.inputs[1]); em.link(tr.outputs[0], mx.inputs[2]); em.link(mx.outputs[0], em.out.inputs[0])
    eye = Mat('eye', (.004, .003, .003), .04, Coat_Weight=1); nose = Mat('nose', (.030, .018, .017), .32); mouth = Mat('mouth', (.10, .02, .018), .35)
    # the lower jaw, dropped a little: it is calling
    for nm, c, r, mt in (('mouth', (0, .588, -.024), (.034, .046, .014), mouth), ('jaw', (0, .566, -.050), (.036, .062, .017), nose)):
        th, ph = np.meshgrid(np.linspace(.001, math.pi - .001, 20), np.arange(28) * TAU / 28, indexing='ij')
        q = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1) * r + c
        o = mesh(nm, turn_head(q.reshape(-1, 3)), grid_faces(20, 28, 0, True), mt); o.parent = root
    for sd in (1, -1):
        P, u, v = ear(sd); o = mesh('ear', turn_head(P), grid_faces(44, 29), em); mod(o, 'SOLIDIFY', thickness=.005); o.parent = root
        # tragus: the small spear in front of the opening
        w = np.linspace(0, 1, 16); c = np.stack([sd * (.070 + .02 * w), .462 + .012 * w, .125 + .13 * w], -1); T = sweep(c, .015 * np.sin(np.clip(.25 + .75 * w, 0, 1) * math.pi) ** .7 + .001, 8)
        T[..., 1] = (T[..., 1] - c[:, None, 1]) * .35 + c[:, None, 1]
        o = mesh('tragus', turn_head(T.reshape(-1, 3)), grid_faces(16, 8, 0, True), em); o.parent = root
        for nm, c, r, mt in (('eye', (sd * .073, .532, .062), .0165, eye), ('nostril', (sd * .019, .636, .022), .0062, eye)):
            th, ph = np.meshgrid(np.linspace(.001, math.pi - .001, 14), np.arange(18) * TAU / 18, indexing='ij')
            q = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1) * r + c
            o = mesh(nm, turn_head(q.reshape(-1, 3)), grid_faces(14, 18, 0, True), mt); o.parent = root


# ---------------------------------------------------------------- fur: real hairs
def hair_mat():
    m = Mat('fur'); h = m.node('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'
    hi = m.node('ShaderNodeHairInfo')
    m.link(m.ramp(hi.outputs['Intercept'], [(0, (.030, .017, .012)), (.55, (.13, .075, .046)), (1, (.115, .080, .058))]), h.inputs['Color'])
    for k, v in (('Roughness', .45), ('Radial Roughness', .6), ('Random Roughness', .3), ('Random Color', .25)):
        if k in h.inputs: h.inputs[k].default_value = v
    m.link(h.outputs[0], m.out.inputs[0]); return m


def strands(P, name, mat, r0):
    """P: strands x points x 3."""
    n, k, _ = P.shape; hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * n)
    hc.attributes['position'].data.foreach_set('vector', P.astype('f').ravel()) if 'position' in hc.attributes else None
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.broadcast_to(r0 * np.linspace(1, .15, k), (n, k)).astype('f').ravel())
    hc.materials.append(mat.m); ob = bpy.data.objects.new(name, hc); s.collection.objects.link(ob); ob.parent = root
    return ob


def lay(p, n, flow, length, k=6, lift=.45, clump=.6):
    """Hairs from roots p: they leave along n, lie down along flow, and gather in tufts."""
    N = len(p); u = np.linspace(0, 1, k)[None, :, None]; T = unit(flow - (flow * n).sum(-1, keepdims=True) * n)
    T = unit(T + rng.normal(0, .22, (N, 3))); L = (length * rng.uniform(.65, 1.2, N))[:, None, None]
    P = p[:, None] + L * (np.reshape(lift, (-1, 1, 1)) * n[:, None] * (u - .28 * u ** 2) + T[:, None] * (.35 * u + .65 * u ** 1.7) * .95)
    from scipy.spatial import cKDTree
    c = rng.choice(N, max(1, N // 45), replace=False); _, j = cKDTree(p[c]).query(p); G = P[c[j]] + (p - p[c[j]])[:, None] * .35
    return P * (1 - clump * u ** 1.6) + G * clump * u ** 1.6


def build_fur(p, N, F, mat, count=62000):
    tri = p[F]; ar = np.linalg.norm(np.cross(tri[:, 2] - tri[:, 0], tri[:, 3] - tri[:, 1]), axis=1); c = tri.mean(1)
    bare = sm(c[:, 1], .55, .625); ar = ar * (1 - .97 * bare); ar *= 1 + 1.5 * sm(c[:, 1], .32, .42)
    i = rng.choice(len(F), count, p=ar / ar.sum()); q = rng.random((count, 2, 1)); f = F[i]
    bl = lambda A: (A[f[:, 0]] * (1 - q[:, 0]) + A[f[:, 1]] * q[:, 0]) * (1 - q[:, 1]) + (A[f[:, 3]] * (1 - q[:, 0]) + A[f[:, 2]] * q[:, 0]) * q[:, 1]
    r, n = bl(p), unit(bl(N)); y = r[:, 1]
    L = np.interp(y, [-.46, -.2, .1, .3, .42, .50, .57, .63], [.085, .085, .095, .110, .070, .034, .012, .005])
    flow = np.tile([0., -1., 0.], (count, 1)); flow[:, 0] += .35 * np.sign(r[:, 0]) * sm(y, .3, .0); flow[:, 2] += .5 * sm(y, .40, .55)
    P = lay(r - n * .004, n, flow, L, lift=.52 - .2 * sm(y, .45, .6))
    return strands(turn_head(P.reshape(-1, 3)).reshape(P.shape), 'fur', mat, .0021)


ARM = {}
def arm_fur(o, sd, mat, count=9000):
    """Short fur over the upper arm and thinning on to the wing; its roots ride on the bones."""
    g = np.random.default_rng(7); out = []
    for key, r, L, c, u1 in (('hum', .055, .075, count, 1.), ('fa', .026, .035, count // 3, .55), ('leg', .024, .035, count // 4, .7)):
        u = g.random(c) ** (1.2) * u1; an = g.random(c) * TAU; cv = o[key]; x = at(cv, u); T = unit(at(cv, np.minimum(u + .03, 1)) - at(cv, u - .03))
        A = unit(np.cross(T, [.13, .21, .97])); B = np.cross(T, A); n = A * np.cos(an)[:, None] + B * np.sin(an)[:, None]
        flow = T * .6 + np.array([0, -1., 0]); out.append((x + n * r * (1 - .45 * u)[:, None], n, flow, L * (1 - .5 * u)))
    global rng; keep, rng = rng, np.random.default_rng(9)
    P = np.concatenate([lay(*q_, k=5, lift=.4) for q_ in out]); rng = keep
    P[..., 0] *= sd
    if sd in ARM:
        ARM[sd].data.attributes['position'].data.foreach_set('vector', P.astype('f').ravel()); ARM[sd].data.update_tag(); return
    ARM[sd] = strands(P, 'armfur', mat, .0019)


# ---------------------------------------------------------------- light, lens
PX = 137.                                              # pixels (of a 1600 frame) per unit at the bat
DIST = 30.
def place(px, py): return Vector(((px - 800) / PX, 0, (350 - py) / PX))
HOME = place(1205, 262)
cam = camera((0, -DIST, 0), (0, 0, 0), lens=36 * DIST / (1600 / PX), fstop=.42, focus=(0, -.35, 0))
moon = light('SUN', (HOME.x + 7.5, 7.0, 2.4), HOME, 1.7, (1, .95, .87), angle=.05)
near = light('AREA', (HOME.x + 4.4, 3.6, 1.7), HOME, 560, (1, .94, .85), size=.5)
light('SUN', (HOME.x - 6, -4.5, 3.0), HOME, 1.05, (.55, .72, 1), angle=1.2)
light('SUN', (HOME.x + 5, -6, -2.0), HOME, .05, (.6, .75, 1), angle=1.5)
light('SUN', (HOME.x + 3, 9, 1.5), HOME, .75, (.92, .95, 1), angle=1.6)      # the bright cloud round the moon
world((.30, .42, .66), .085)


def orient(t):
    p = TAU * (t + PH)
    bob = .055 * math.sin(p - 1.9); pitch = 40 + 3.0 * math.sin(p - .6)      # the body rises on the downstroke
    M = Matrix.Rotation(math.radians(160), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X') @ Matrix.Rotation(math.radians(-9), 4, 'Y')
    return Matrix.Translation(HOME + Vector((.02 * math.cos(p), 0, bob))) @ M


# ---------------------------------------------------------------- the moth
def build_moth():
    """A small pale moth; returns pose(t, dt) for one flutter."""
    g = np.random.default_rng(3); piv = bpy.data.objects.new('moth', None); s.collection.objects.link(piv)
    piv.location = place(918, 290)
    piv.rotation_mode = 'QUATERNION'
    piv.rotation_quaternion = (Matrix.Rotation(math.radians(40), 3, 'Z') @ Matrix.Rotation(math.radians(66), 3, 'X') @ Matrix.Rotation(math.radians(14), 3, 'Y')).to_quaternion()
    m = Mat('scales', (.46, .40, .32), .8, Sheen_Weight=.4); c = m.coords(scale=(1, 1, 1)); nz = m.noise(c, 34, 4, .6)
    wv = m.node('ShaderNodeTexWave', bands_direction='DIAGONAL'); wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 5; m.link(c, wv.inputs[0])
    add = m.node('ShaderNodeMath', operation='MULTIPLY'); m.link(nz, add.inputs[0]); m.link(m.ramp(wv.outputs[1], [(.1, .55), (.6, 1.)]), add.inputs[1])
    col = m.ramp(add.outputs[0], [(.15, (.26, .21, .165)), (.40, (.42, .36, .29)), (.62, (.52, .46, .38))]); m.link(col, m.p.inputs['Base Color'])
    tr = m.node('ShaderNodeBsdfTranslucent'); m.link(col, tr.inputs[0]); mx = m.node('ShaderNodeMixShader'); mx.inputs[0].default_value = .5
    m.link(m.p.outputs[0], mx.inputs[1]); m.link(tr.outputs[0], mx.inputs[2]); m.link(mx.outputs[0], m.out.inputs[0])
    n, k = 26, 18; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing='ij'); W_ = []
    for ln, lead, trail in ((.165, [.012, .022, .026, .022, .010, -.018], [-.012, -.040, -.070, -.092, -.094, -.040]), (.112, [-.004, .004, .002, -.012, -.030, -.060], [-.030, -.085, -.112, -.118, -.106, -.070])):
        q_ = np.linspace(0, 1, 6); f_ = lambda T: np.interp(u, np.linspace(0, 1, 60), np.convolve(np.pad(np.interp(np.linspace(0, 1, 60), q_, T), 5, 'edge'), np.ones(11) / 11, 'valid'))
        y = f_(lead) * (1 - v) + f_(trail) * v; W_.append(np.stack([u * ln, y, .008 * np.sin(math.pi * v) * u], -1).reshape(-1, 3))
    P0 = np.concatenate(W_); F = grid_faces(n, k) + grid_faces(n, k, n * k); hind = np.r_[np.zeros(n * k), np.ones(n * k)]; mv = [(sd, Moving('mwing', F, m, len(P0), piv)) for sd in (1, -1)]
    y = np.linspace(0, 1, 30); c = np.stack([0 * y, .055 - .165 * y, -.012 * y ** 2], -1); rr = np.interp(y, [0, .06, .16, .22, .36, .5, .8, 1], [.002, .011, .013, .010, .020, .015, .011, .002])
    B = sweep(c, rr, 14).reshape(-1, 3); o = mesh('mbody', B, grid_faces(30, 14, 0, True), m); o.parent = piv
    N = 5000; i = g.integers(0, 29 * 14, N); nn = unit(B[i] - np.repeat(c, 14, 0)[i]); q = lay(B[i], nn, np.tile([0., -1, 0], (N, 1)), np.full(N, .016), k=4, lift=.6, clump=.3)
    h = strands(q, 'mfur', m, .0010); h.parent = piv
    for sd in (1, -1): tube('ant', [(sd * .005, .05, .004), (sd * .025, .085, .015), (sd * .05, .11, .012)], .0012, m, 3).parent = piv
    def shape(t):
        t = t + .17; a_ = np.radians(14 + 52 * math.cos(TAU * t) + hind * 8 * math.sin(TAU * t)) + .5 * math.sin(TAU * t) * (P0[:, 0] / .165) ** 2 * .6
        tw = .5 * math.sin(TAU * t) * P0[:, 1] * (P0[:, 0] / .165)
        return np.stack([.008 + P0[:, 0] * np.cos(a_), P0[:, 1] + .02 * math.cos(TAU * t) * P0[:, 0] / .165, P0[:, 0] * np.sin(a_) + P0[:, 2] + tw + .006], -1)
    def pose(t, dt):
        for sd, w in mv: w.set(shape(t) * (sd, 1, 1), shape(t + dt) * (sd, 1, 1))
    return pose


# ---------------------------------------------------------------- take the picture
def shoot(path):
    """Render, and return the window as linear premultiplied RGBA."""
    s.frame_set(1); q = s.render; q.image_settings.file_format = 'OPEN_EXR'; q.image_settings.color_mode = 'RGBA'; q.image_settings.color_depth = '16'
    tmp = os.path.abspath(path) + '.exr'; q.filepath = tmp; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    A = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(A); bpy.data.images.remove(im); os.remove(tmp)
    return A.reshape(h, w, 4)[::-1]


def build_bat():
    wings = build_wings(); p, N, F = build_body(); build_head(); fur = hair_mat(); build_fur(p, N, F, fur)
    def pose(t, dt):
        (A, a_, o), (B, b_, _) = wing_verts(t), wing_verts(t + dt)
        for sd, m, bn in wings:
            k = np.array([sd, 1, 1.]); m.set(A * k, B * k); bn.set(a_ * k, b_ * k); arm_fur(o, sd, fur)
        for fr, tt in ((1, t), (2, t + dt)):
            M = orient(tt); root.rotation_mode = 'QUATERNION'; root.location, root.rotation_quaternion = M.to_translation(), M.to_quaternion()
            root.keyframe_insert('location', frame=fr); root.keyframe_insert('rotation_quaternion', frame=fr)
    return pose


def main():
    import time; T0 = time.time()
    x0, x1, y0, y1 = map(float, a.part.split(','))
    q = s.render; q.use_border = q.use_crop_to_border = True
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
    pose = build_moth() if a.moth else build_bat()
    if a.frames:
        lo, hi, n = map(int, a.frames.split(':'))
        for i in range(lo, hi):
            pose(i / n, .5 / n); A = shoot(a.out % i); np.savez_compressed(os.path.splitext(a.out % i)[0], a=A.astype('f2'), box=[x0, y0], scale=a.w * a.zoom / 1600); print('TIME', i, round(time.time() - T0, 1), flush=True)
    else:
        pose(a.t, .5 / 56); A = shoot(a.out)
        np.savez_compressed(os.path.splitext(a.out)[0], a=A.astype('f2'), box=[x0, y0], scale=a.w * a.zoom / 1600)
        from bat_post import still
        still(A, (x0, y0), a.out, a.w, a.zoom)


main()
