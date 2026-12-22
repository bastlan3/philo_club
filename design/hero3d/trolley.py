"""The trolley problem: a wet switch lever in the early fog, two lines running away from it, one lamp far off.

python trolley.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1]   passes, then the finished picture
python trolley.py DIR --passes [--w 1600] [--spp 128]                                            only the passes trolley_post.py needs

The line is a passing loop: it splits here and joins again in the fog, so the tram that comes from the far end has the points
ahead of it. Nothing solid moves. The day (A) and the lamp (L) are rendered apart, the lever apart from the ground so that
fog can pass behind it, and trolley_post.py adds the fog, the far figures and all movement.
"""
import argparse, math, os, shutil, sys, tempfile, time
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
from scipy.ndimage import gaussian_filter, map_coordinates
from kit import *
import trolley_post as P

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--passes', action='store_true'); ap.add_argument('--keep', default=''); ap.add_argument('--lever', action='store_true')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 5, 2, 3, 4
s.cycles.sample_clamp_indirect = 3
rng = np.random.default_rng(1967)
TAU = 2 * math.pi
ss = lambda x, a_, b_: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a_) / (b_ - a_), 0, 1))
g, XC, G2, Y0 = P.split, P.XC, P.GAUGE / 2, P.Y0


def coll(name, hide=False):
    c = bpy.data.collections.new(name); s.collection.children.link(c)
    return c
def into(c, *obs):
    for o in obs:
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
    return obs[0]


def vnoise(p, scale, seed):
    """Smooth 3D noise at points p, about -1..1."""
    q = np.random.default_rng(seed).normal(0, .6, (24, 24, 24))
    return map_coordinates(q, ((np.asarray(p) / scale + seed * 1.7) % 24).T, order=1, mode='grid-wrap')
def fbm2(x, y, scale, seed, oct=4, gain=.5):
    p = np.stack([np.ravel(x), np.ravel(y), 0 * np.ravel(x)], 1)
    return sum(vnoise(p, scale / 2 ** i, seed + i) * gain ** i for i in range(oct)).reshape(np.shape(x))


# ------------------------------------------------------------------ materials
def nm(m, op, x, y=0., clamp=False):
    n = m.node('ShaderNodeMath', operation=op, use_clamp=clamp)
    for q, i in ((x, 0), (y, 1)):
        if hasattr(q, 'links'): m.link(q, n.inputs[i])
        else: n.inputs[i].default_value = q
    return n.outputs[0]
def mix(m, f, x, y, mode='MIX'):
    n = m.node('ShaderNodeMix', data_type='RGBA', blend_type=mode)
    for q, k in ((f, 0), (x, 6), (y, 7)):
        if hasattr(q, 'links'): m.link(q, n.inputs[k])
        else: n.inputs[k].default_value = q if k == 0 else ((q,) * 3 + (1,) if not hasattr(q, '__len__') else (*q, 1))
    return n.outputs[2]
def sep(m, sock):
    n = m.node('ShaderNodeSeparateXYZ'); m.link(sock, n.inputs[0]); return n.outputs
def geo(m, k='Position'): return m.node('ShaderNodeNewGeometry').outputs[k]
def rnd(m): return m.node('ShaderNodeObjectInfo').outputs['Random']
def ao(m, d): return m.node('ShaderNodeAmbientOcclusion', samples=4, i_Distance=d).outputs['AO']
def edge(m, r):
    """1 on sharp edges."""
    b = m.node('ShaderNodeBevel', samples=4); b.inputs['Radius'].default_value = r
    d = m.node('ShaderNodeVectorMath', operation='DOT_PRODUCT'); m.link(b.outputs[0], d.inputs[0]); m.link(geo(m, 'Normal'), d.inputs[1])
    return m.ramp(d.outputs['Value'], [(.86, 1.), (.992, 0.)])


def make_stone():
    m = Mat('stone', rough=.5); co = m.coords(); r = rnd(m)
    base = m.ramp(r, [(0, (.085, .078, .074)), (.2, (.19, .165, .14)), (.42, (.25, .195, .15)), (.60, (.11, .115, .125)), (.78, (.36, .33, .29)), (1., (.21, .12, .078))])
    n1 = m.noise(co, 1.6, 7, .7); n2 = m.noise(co, 9, 5, .7)
    c = mix(m, m.ramp(n1, [(.36, .70), (.58, 0.)]), base, (.045, .038, .035))
    c = mix(m, m.ramp(n2, [(.56, 0.), (.70, .45)]), c, (.24, .22, .20))
    x = nm(m, 'ABSOLUTE', nm(m, 'ADD', sep(m, geo(m))[0], -XC))               # brake dust and rust, thickest along the line
    c = mix(m, m.ramp(nm(m, 'MULTIPLY', x, .33), [(.12, .55), (.55, .12)]), c, (.075, .040, .024))
    m.link(c, m.p.inputs['Base Color'])
    m.link(m.ramp(m.noise(co, 2.6, 5, .6), [(.36, .16), (.62, .58)]), m.p.inputs['Roughness'])
    m.set('Specular IOR Level', .55); m.bump(m.noise(co, 7, 7, .7), .5, .12)
    return m


def make_rust(name, polish=None, c0=(.055, .028, .018), c1=(.14, .062, .030), scale=1.):
    """Dark wet rust. polish = (z0, z1): bright steel above this height, on faces that look up."""
    m = Mat(name); co = m.coords()
    n1, n2 = m.noise(co, 14 * scale, 8, .68), m.noise(co, 90 * scale, 6, .65)
    c = mix(m, m.ramp(n1, [(.36, 0.), (.66, 1.)]), c0, c1); c = mix(m, m.ramp(n2, [(.5, 0.), (.72, .7)]), c, (.020, .014, .012))
    rr = m.ramp(n1, [(.35, .22), (.65, .62)]); met = .0
    if polish:
        z = sep(m, geo(m))[2]; nz = sep(m, geo(m, 'Normal'))[2]
        st = m.noise(m.coords(scale=(60, .8, 60)), 1, 5, .6); w = m.noise(m.coords(scale=(26, 2.2, 1)), 1, 6, .7)
        f = nm(m, 'MULTIPLY', m.ramp(nm(m, 'MULTIPLY', nm(m, 'SUBTRACT', z, polish[0]), 1 / (polish[1] - polish[0])), [(0., 0.), (1., 1.)]), m.ramp(nz, [(.25, 0.), (.8, 1.)]))
        f = nm(m, 'MULTIPLY', f, m.ramp(w, [(.22, .72), (.42, 1.)]))
        c = mix(m, f, c, mix(m, m.ramp(st, [(.3, 0.), (.7, 1.)]), (.42, .41, .40), (.62, .61, .60)))
        rr = mix(m, f, rr, m.ramp(st, [(.3, .13), (.7, .27)])); met = f
    m.link(c, m.p.inputs['Base Color']); m.link(rr, m.p.inputs['Roughness'])
    if polish: m.link(met, m.p.inputs['Metallic'])
    m.set('Coat Weight', .35 if not polish else 0); m.set('Coat Roughness', .12)
    m.bump(n2, .35, .003)
    return m


def make_paint(name, col, chip=.5, under=(.10, .045, .024), wear=.007, cav=.07, grime=.6, rough=(.16, .42)):
    """Old gloss paint on cast iron: chipped where it is knocked, rust running out of the corners, a film of water on it."""
    m = Mat(name); co = m.coords()
    big, med, fine = m.noise(co, 9, 8, .62), m.noise(co, 34, 8, .68), m.noise(co, 170, 5, .7)
    rust = mix(m, m.ramp(med, [(.35, 0.), (.65, 1.)]), (.040, .020, .014), under); rust = mix(m, m.ramp(fine, [(.5, 0.), (.75, .6)]), rust, (.19, .085, .038))
    e = edge(m, wear)
    k = nm(m, 'ADD', nm(m, 'MULTIPLY', e, .62), nm(m, 'MULTIPLY', nm(m, 'ADD', med, nm(m, 'MULTIPLY', big, 1.1)), .58))
    chipf = m.ramp(k, [(.86 - .34 * chip, 0.), (.872 - .34 * chip, 1.)])                       # hard-edged flakes
    oc = m.ramp(ao(m, cav), [(.30, 1.), (.85, 0.)])
    pc = mix(m, m.ramp(big, [(.35, 0.), (.7, .55)]), col, tuple(q * .55 for q in col))
    pc = mix(m, m.ramp(m.noise(m.coords(scale=(26, 26, 2.6)), 1, 6, .65), [(.48, 0.), (.72, .55 * grime)]), pc, (.045, .026, .018))   # runs of rust and soot
    pc = mix(m, nm(m, 'MULTIPLY', oc, .85 * grime), pc, (.050, .025, .015))
    m.link(mix(m, chipf, pc, rust), m.p.inputs['Base Color'])
    m.link(mix(m, chipf, m.ramp(med, [(.3, rough[0]), (.7, rough[1])]), m.ramp(fine, [(.3, .45), (.7, .75)])), m.p.inputs['Roughness'])
    m.set('Coat Weight', .5); m.set('Coat Roughness', .07)
    h = nm(m, 'ADD', nm(m, 'MULTIPLY', chipf, -.6), nm(m, 'MULTIPLY', m.noise(co, 240, 4, .7), .28))
    m.bump(h, .5, .0016)
    return m


def make_steel(name, col=(.40, .385, .37), rough=(.16, .40), dirt=.55):
    m = Mat(name, Metallic=1.); co = m.coords()
    n1 = m.noise(co, 22, 8, .7); st = m.noise(co, 260, 4, .7)
    f = m.ramp(nm(m, 'ADD', n1, nm(m, 'MULTIPLY', m.ramp(ao(m, .03), [(.3, 1.), (.8, 0.)]), .3)), [(.48, 0.), (.70, dirt)])
    m.link(mix(m, f, col, (.075, .042, .028)), m.p.inputs['Base Color'])
    m.link(mix(m, f, m.ramp(st, [(.3, rough[0]), (.7, rough[1])]), .6), m.p.inputs['Roughness'])
    m.link(nm(m, 'SUBTRACT', 1., f), m.p.inputs['Metallic']); m.bump(st, .15, .001)
    return m


def make_wood():
    m = Mat('sleeper', rough=.6); co = m.coords(); r = rnd(m)
    lng = m.coords(scale=(2.2, 42, 42)); fibre = m.noise(lng, 1, 8, .65, .4); big = m.noise(co, 3.2, 6, .6)
    cav = m.node('ShaderNodeAttribute', attribute_name='cav').outputs['Fac']
    c = mix(m, m.ramp(fibre, [(.3, 0.), (.7, 1.)]), (.042, .031, .024), (.165, .135, .108))
    c = mix(m, m.ramp(big, [(.4, 0.), (.68, .7)]), c, (.030, .024, .021))
    c = mix(m, nm(m, 'MULTIPLY', r, .5), c, (.075, .070, .066)); c = mix(m, cav, c, (.008, .006, .005))
    m.link(c, m.p.inputs['Base Color']); m.link(m.ramp(big, [(.36, .72), (.62, .30)]), m.p.inputs['Roughness'])
    m.set('Specular IOR Level', .5); m.bump(fibre, .55, .006)
    return m


def make_mud():
    m = Mat('mud', rough=.6); co = m.coords()
    n1, n2, n3 = m.noise(co, 1.3, 8, .62), m.noise(co, 22, 8, .72), m.noise(co, 80, 5, .7)
    c = mix(m, m.ramp(n1, [(.35, 0.), (.65, 1.)]), (.030, .024, .020), (.070, .056, .044)); c = mix(m, m.ramp(n2, [(.52, 0.), (.72, .7)]), c, (.13, .115, .10))
    m.link(c, m.p.inputs['Base Color']); m.link(m.ramp(n1, [(.38, .22), (.62, .7)]), m.p.inputs['Roughness'])
    h = nm(m, 'ADD', nm(m, 'MULTIPLY', n2, 1.), nm(m, 'MULTIPLY', n3, .35)); m.bump(h, .9, .03)
    return m


oldwood = Mat('oldwood', (.045, .036, .029), .55); _f = oldwood.noise(oldwood.coords(scale=(3, 60, 60)), 1, 8, .65, .4); oldwood.bump(_f, .8, .006); oldwood.link(oldwood.ramp(_f, [(.3, (.016, .012, .010)), (.7, (.075, .060, .048))]), oldwood.p.inputs['Base Color'])
stone_m, mud, wood = make_stone(), make_mud(), make_wood()
railm = make_rust('rail', (.134, .1385)); blade_m = make_rust('blade', (.126, .1335)); rusty = make_rust('rusty', None, (.045, .025, .018), (.115, .055, .030))
greasy = make_steel('greasy', (.20, .19, .18), (.15, .35), .75)
paint = make_paint('frame', (.085, .105, .092), .50)
red = make_paint('bar', (.36, .050, .028), .56, wear=.008)
white = make_paint('weight', (.42, .39, .33), .55, wear=.010, grime=1.)
iron = make_paint('iron', (.060, .060, .062), .46)
digits = make_paint('digits', (.030, .030, .032), .30, wear=.002, grime=.4); worn = make_steel('worn', (.60, .57, .53), (.10, .26), .35); steel = make_steel('steel')
water = Mat('drops', (1, 1, 1), 0., IOR=1.33); water.set('Transmission Weight', 1.)
pool = Mat('pool', (.012, .011, .010), .012, IOR=1.33); pool.bump(pool.noise(pool.coords(), 3.4, 4, .55), .10, .02)
grassm = Mat('grass', rough=.42); r_ = rnd(grassm)
grassm.link(grassm.ramp(r_, [(0, (.052, .050, .020)), (.4, (.11, .088, .040)), (.75, (.16, .125, .065)), (1, (.042, .052, .020))]), grassm.p.inputs['Base Color'])
polem = Mat('pole', (.05, .048, .046), .5)

# ------------------------------------------------------------------ instancing
def scatter(name, group, p, rot, scl, idx):
    """One vertex per copy of an object of the collection `group`, in order of name."""
    me = bpy.data.meshes.new(name); n = len(p); me.vertices.add(n); me.vertices.foreach_set('co', np.asarray(p, 'f').ravel())
    for k, v in (('rot', rot), ('scl', scl)): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(v, 'f').ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.asarray(idx, 'i')); me.update()
    ob = bpy.data.objects.new(name, me); s.collection.objects.link(ob)
    t = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = t.nodes.new; i, o, inst, ci = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = group; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    def at(k, kind): q = N('GeometryNodeInputNamedAttribute'); q.data_type = kind; q.inputs['Name'].default_value = k; return q.outputs['Attribute']
    L = t.links.new; L(i.outputs[0], inst.inputs['Points']); L(ci.outputs[0], inst.inputs['Instance']); inst.inputs['Pick Instance'].default_value = True
    e = N('FunctionNodeEulerToRotation'); L(at('rot', 'FLOAT_VECTOR'), e.inputs[0]); L(e.outputs[0], inst.inputs['Rotation'])
    L(at('idx', 'INT'), inst.inputs['Instance Index']); L(at('scl', 'FLOAT_VECTOR'), inst.inputs['Scale']); L(inst.outputs[0], o.inputs[0])
    ob.modifiers.new('gn', 'NODES').node_group = t
    return ob
def library(name, obs):
    c = bpy.data.collections.new(name)
    for i, o in enumerate(obs):
        o.name = f'{name}{i:03d}'
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
    return c


def crushed(seed):
    """A piece of crushed rock: a ball cut by random planes, corners a little worn."""
    r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    v = np.array([q.co for q in bm.verts]); f = [[q.index for q in p.verts] for p in bm.faces]; bm.free()
    n = r.normal(size=(r.integers(10, 17), 3)); n /= np.linalg.norm(n, axis=1, keepdims=True); d = r.uniform(.52, .95, len(n))
    q = np.maximum(v @ n.T, 1e-3) / d; k = 26
    rad = 1 / (np.sum(q ** k, 1) ** (1 / k)); rad = np.minimum(rad, 1.25)
    p = v * rad[:, None]; p *= 1 + .028 * vnoise(p, .30, seed)[:, None] + .014 * vnoise(p, .11, seed + 50)[:, None]
    p *= r.uniform((.95, .75, .55), (1.25, 1.0, .85))
    o = mesh('s', p * .5, f, stone_m); return o
STONES = library('stone', [crushed(i) for i in range(30)])

# ------------------------------------------------------------------ rails
prof = np.array([(0, .134), (.003, .1385), (.012, .1400), (.050, .1400), (.059, .1385), (.062, .134), (.062, .108), (.040, .098), (.038, .090), (.038, .030), (.045, .020), (.084, .012), (.086, .008), (.086, 0),
                 (-.024, 0), (-.024, .008), (-.022, .012), (.017, .020), (.024, .030), (.024, .090), (.022, .098), (0, .108)])      # from the running edge outwards, up
def sweep(name, x, y, side, clip=None, dz=0., mat=None, z=None):
    """A rail whose running edge follows x(y). side = +1: the metal lies to the right of the edge. clip: planed down to this width."""
    x, y = np.asarray(x, float), np.asarray(y, float); m, n = len(prof), len(y); V = np.empty((n, m, 3))
    nx = 1 / np.sqrt(1 + np.gradient(x, y) ** 2)
    for i in range(n):
        u = prof[:, 0].copy(); h = prof[:, 1] + dz + .0012 * math.sin(y[i] * 1.9 + len(name)) + (0 if z is None else z[i])
        if clip is not None: u = np.minimum(u, clip[i])
        V[i] = np.stack([x[i] + side * u / nx[i], np.full(m, y[i]), h], 1)
    q = np.arange(n * m).reshape(n, m); f = np.stack([q[:-1], np.roll(q[:-1], -1, 1), np.roll(q[1:], -1, 1), q[1:]], -1).reshape(-1, 4)
    if side < 0: f = f[:, ::-1]
    o = mesh(name, V.reshape(-1, 3), list(f) + [tuple(q[0]), tuple(q[-1])], mat or railm); o.data.set_sharp_from_angle(angle=math.radians(32)); return o


wob = lambda y, k: .0022 * np.sin(y * .83 + k) + .0016 * np.sin(y * 2.3 + 2.1 * k)
YE = P.YF + Y0                       # the loop is the same at both ends
near = np.concatenate([np.arange(1.5, 32, .10), np.arange(32, YE + 45, .5)])
gg = g(near)
sweep('stockL', XC - G2 - gg + wob(near, 1), near, -1); sweep('stockR', XC + G2 + gg + wob(near, 2), near, 1)
TX = P.t_at(G2)                      # where the inner rails cross
OPEN = .115
def inner(side):
    """side = +1: right rail of the left line, its blade lies closed against the right stock rail; -1: the mirror image, blade open."""
    t = np.concatenate([np.arange(0, 3, .04), np.arange(3, TX - .1, .08)]); q = g(Y0 + t); o = 0 if side > 0 else OPEN * np.clip(1 - t / 2.7, 0, 1) ** 1.4
    w = np.where(t < 3.2, np.maximum(2 * q - .001, .005), 9.); w = np.where(2 * q > .10, 9., w)
    lower = -.007 * np.clip(1 - t / 1.6, 0, 1)
    sweep('blade', XC + side * (G2 - q - o), Y0 + t, side, w, 0., blade_m, lower)
    t = np.arange(TX - .16, TX + .95, .05); q = g(Y0 + t)                                          # wing rail
    x = np.maximum(G2 - q, q - G2 + .045); x = gaussian_filter(x, 1.2, mode='nearest') + .10 * np.clip((t - TX - .55) / .4, 0, 1) ** 1.5
    sweep('wing', XC + side * x, Y0 + t, side)
    y = np.concatenate([np.arange(Y0 + TX + .10, 32, .08), np.arange(32, P.YF - TX, .5)]); q = g(y)      # the nose, and on into the fog
    sweep('nose', XC + side * (G2 - q), y, side, np.maximum(q - G2 - .0005, .004)); 
    t = np.arange(TX - 1.1, TX + 1.05, .06); q = g(Y0 + t); fl = .05 * np.clip((np.abs(t - TX) - .72) / .33, 0, 1) ** 1.6      # check rail
    sweep('check', XC + side * (G2 + q - .045 - fl), Y0 + t, -side)
    y = np.arange(P.YF - TX, P.YF + .1, .5); sweep('far', XC + side * (G2 - g(y)), y, side)
inner(1); inner(-1)


def rails_at(y):
    """(running edge, side) of every rail that lies on the sleeper at y."""
    q = float(g(y)); t = min(y - Y0, P.YF - y); r = [(XC - G2 - q, -1), (XC + G2 + q, 1)]
    if t > 0:
        o = OPEN * max(0, 1 - t / 2.7) ** 1.4 if y < 40 else 0
        r += [(XC + G2 - q, 1), (XC - G2 + q + o, -1)]
    return r

# ------------------------------------------------------------------ sleepers
def sleeper(seed):
    r = np.random.default_rng(seed); W, H_, n = .225, .13, 300; b = .012
    cs = np.concatenate([np.stack([np.linspace(-W / 2 + b, W / 2 - b, 56), np.full(56, H_ / 2)], 1), [(W / 2 - .3 * b, H_ / 2 - .3 * b)], [(W / 2, H_ / 2 - b), (W / 2, 0), (W / 2, -H_ / 2), (-W / 2, -H_ / 2), (-W / 2, 0), (-W / 2, H_ / 2 - b)], [(-W / 2 + .3 * b, H_ / 2 - .3 * b)]])
    X = np.linspace(-1, 1, n); m = len(cs); V = np.empty((n, m, 3)); V[..., 0] = X[:, None]; V[..., 1] = cs[None, :, 0]; V[..., 2] = cs[None, :, 1]
    top = (V[..., 2] > H_ / 2 - .008); q = V.reshape(-1, 3)
    d = .0042 * vnoise(q * (.12, 1, 1), .018, seed + 1) + .006 * vnoise(q * (.3, 1, 1), .09, seed + 2)
    cav = np.zeros(n * m)
    for _ in range(r.integers(7, 12)):                  # drying cracks along the grain, longest from the ends
        c0, y0 = (r.choice([-1, 1]) * r.uniform(.6, 1.0) if r.random() < .55 else r.uniform(-.7, .7)), r.uniform(-.095, .095); L, w = r.uniform(.12, .55), r.uniform(.0018, .0048)
        yy = y0 + .010 * np.sin(q[:, 0] * r.uniform(3, 7) + r.uniform(0, 6)) + .0025 * vnoise(q * (1, 0, 0), .035, seed + 7)
        k = np.exp(-((q[:, 1] - yy) / w) ** 2) * np.clip(1.6 * (1 - np.abs(q[:, 0] - c0) / L), 0, 1); cav = np.maximum(cav, k)
    d -= .018 * cav; end = np.clip((np.abs(q[:, 0]) - .95) / .05, 0, 1) * np.clip(vnoise(q, .05, seed + 9), 0, 1); d -= .02 * end
    q[:, 2] += np.where(top.ravel(), d, .3 * d); q[:, 1] += .004 * vnoise(q * (1, 0, 0), .22, seed + 11)
    i = np.arange(n * m).reshape(n, m); f = np.stack([i[:-1], i[1:], np.roll(i[1:], -1, 1), np.roll(i[:-1], -1, 1)], -1).reshape(-1, 4)
    o = mesh('sl', q - (0, 0, H_ / 2), list(f) + [tuple(i[0]), tuple(i[-1][::-1])], wood); o.data.attributes.new('cav', 'FLOAT', 'POINT').data.foreach_set('value', (cav * top.ravel()).astype('f')); return o
SL = library('sleeper', [sleeper(100 + i) for i in range(7)])
S_ = []                               # x centre, y, half length, yaw
y = 1.9
while y < YE + 40:
    q = float(g(y)); j = rng.normal(0, .025)
    if q < 1.12: S_.append((XC + rng.normal(0, .03), y + j, 1.0 + q + rng.normal(0, .025), rng.normal(0, .012)))
    else:
        sl = float(g(y + .1) - g(y - .1)) / .2
        for sd in (-1, 1): S_.append((XC + sd * q + rng.normal(0, .03), y + j, 1.0 + rng.normal(0, .02), -sd * sl + rng.normal(0, .012)))
    y += .62
S_ = np.array(S_); n = len(S_)
scatter('sleepers', SL, np.stack([S_[:, 0], S_[:, 1], rng.normal(0, .003, n)], 1), np.stack([rng.normal(0, .012, n), rng.normal(0, .004, n), S_[:, 3] + np.where(rng.random(n) < .5, 0, math.pi)], 1),
        np.stack([S_[:, 2], np.ones(n), np.ones(n)], 1), rng.integers(0, 7, n))
# plates, bolts and clips where rails cross sleepers
hexb = lathe('hexb', [(0, 0), (.017, 0), (.017, .014), (.015, .017), (0, .017)], rusty, 6); wash = lathe('w', [(0, 0), (.024, 0), (.024, .004), (0, .004)], rusty, 20); stud = lathe('st', [(0, .017), (.0095, .017), (.0095, .026), (.007, .028), (0, .028)], rusty, 14)
def joined(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); mats = []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_basis); k = len(bm.faces); bm.from_mesh(me)
        for m_ in me.materials or [None]:
            if m_ not in mats: mats.append(m_)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[k:]: f.material_index = mats.index(me.materials[f.material_index] if len(me.materials) else None)
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m_ in mats: me.materials.append(m_)
    o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return o
bolt = joined('bolt', [hexb, wash, stud])
def chair(seed):
    r = np.random.default_rng(seed); obs = [box('pl', (.27, .165, .014), (.031, 0, .007), rusty, bevel=.003)]
    for sx in (-.062, .124):
        for sy in (-.045, .045) if seed % 2 else (.03 * (1 if sx > 0 else -1),):
            b = bpy.data.objects.new('b', bolt.data); s.collection.objects.link(b); b.location = (sx, sy, .013 + r.uniform(0, .006)); b.rotation_euler = (r.normal(0, .05), r.normal(0, .05), r.uniform(0, 3)); obs.append(b)
        obs.append(box('clip', (.052, .05, .016), (sx + (.028 if sx < 0 else -.028), .0, .021), rusty, (0, -.22 if sx > 0 else .22, 0), .004))
    bpy.context.view_layer.update(); return joined('chair', obs)
CH = library('chair', [chair(i) for i in range(4)])
c_ = [(x, y, sd) for X_, y, hl, yw in S_ if y < 60 for x, sd in rails_at(y) if abs(x - X_) < hl + .02]
c_ = np.array(c_); n = len(c_); 
scatter('chairs', CH, np.stack([c_[:, 0], c_[:, 1], np.full(n, -.004)], 1), np.stack([0 * c_[:, 0], 0 * c_[:, 0], np.where(c_[:, 2] > 0, 0, math.pi) + rng.normal(0, .02, n)], 1), np.ones((n, 3)), rng.integers(0, 4, n))
for o in (bolt,): o.hide_render = True
# fishplates: the rail joints
def fish(x, y, side):
    obs = []
    for u, k in ((-.014 + .012, -1), (.062 + .002, 1)):
        obs.append(box('fp', (.022, .56, .066), (x + side * u, y, .062), rusty, bevel=.005))
        for q in (-.21, -.075, .075, .21):
            b = bpy.data.objects.new('b', bolt.data); s.collection.objects.link(b); b.location = (x + side * (u + k * .010), y + q, .062); b.rotation_euler = (0, side * k * math.pi / 2, 0); b.scale = (1.15,) * 3
    box('gap', (.075, .007, .06), (x + side * .031, y, .112), Mat('gap', (.004, .003, .003), .9), bevel=0)
for x, y, sd in ((XC + G2, 6.05, 1), (XC - G2, 5.72, -1), (float(XC + G2 + g(17.3)), 17.3, 1), (float(XC - G2 - g(18.1)), 18.1, -1), (XC + G2 - float(g(Y0 + 4.3)), Y0 + 4.3, 1), (XC - G2 + float(g(Y0 + 4.6)), Y0 + 4.6, -1)): fish(x, y, sd)
# stretcher bars that hold the two blades apart, and the drive to the points
for t in (.18, 1.35):
    y = Y0 + t; x0, x1 = XC - G2 + float(g(y)) + OPEN * (1 - t / 2.7) ** 1.4, XC + G2 - float(g(y))
    box('stretch', (x1 - x0 + .06, .045, .014), ((x0 + x1) / 2, y, .038), greasy, bevel=.003)
    for x, k in ((x0, 1), (x1, -1)):
        box('lug', (.075, .07, .020), (x + k * .050, y, .052), rusty, bevel=.004)
        b = bpy.data.objects.new('b', bolt.data); s.collection.objects.link(b); b.location = (x + k * .065, y, .058); b.scale = (1.3,) * 3
XR = .40                                # the rod that runs from the lever to the points, and on to the far end of the loop
rod = lambda y: XR + np.maximum(0, g(y) - .30)
ys = np.concatenate([[3.9], np.arange(5, 60, 1.0)])
tube('rod', [(float(rod(y)), y, .055 + .004 * math.sin(y * 2)) for y in ys], .0165, rusty, 5)
tube('rod2', [(float(rod(y)) + .085, y, .055 + .004 * math.sin(y * 1.7)) for y in ys], .0165, rusty, 5)
for y in np.arange(4.9, 40, 2.35):
    x = float(rod(y)) + .042
    box('stool', (.24, .07, .012), (x, y, .008), rusty, bevel=.003); box('stl', (.26, .16, .10), (x, y, -.052), wood, (0, 0, rng.normal(0, .04)), .008)
    for q in (-.105, 0, .105): box('stp', (.010, .055, .085), (x + q, y, .05), rusty, bevel=.002)
    o = lathe('roll', [(0, -.045), (.016, -.045), (.012, 0), (.016, .045), (0, .045)], greasy, 20, (x - .05, y, .028), (0, math.pi / 2, 0)); o2 = lathe('roll', [(0, -.045), (.016, -.045), (.012, 0), (.016, .045), (0, .045)], greasy, 20, (x + .05, y, .028), (0, math.pi / 2, 0))
cy = Y0 + .18
box('crankbase', (.36, .30, .02), (XR - .02, cy, -.01), rusty, bevel=.004)
box('crank1', (.20, .05, .018), (XR - .06, cy, .06), rusty, (0, 0, .08), .006); box('crank2', (.05, .20, .018), (XR + .015, cy - .06, .06), rusty, (0, 0, .06), .006)
o = lathe('crankpin', [(0, 0), (.036, 0), (.036, .06), (.030, .068), (.014, .068), (.014, .085), (0, .085)], greasy, 28, (XR + .01, cy + .01, .01))
box('drive', (XR - .10 - (XC + G2 - .05), .045, .014), ((XR - .10 + XC + G2 - .05) / 2, cy + .005, .040), greasy, bevel=.003)

# ------------------------------------------------------------------ ground
def bed_out(x, y):
    """Distance outside the edge of the ballast, negative on it."""
    q = g(y); return np.maximum(XC - q - 1.22 - x, x - (XC + q + 1.16))
def land(x, y):
    d = bed_out(x, y); n1 = fbm2(x, y, 1.1, 31, 5); n2 = fbm2(x, y, .16, 41, 3)
    bed = -.056 + .012 * n1
    cess = -.150 + .042 * n1 + .012 * n2 + .20 * ss(d, 1.6, 4.0) + .10 * ss(x, .75, 1.5) * ss(d, .1, .6)
    dip = .165 * np.exp(-(np.abs(x - .06 - .05 * np.sin(y * 3)) / .23) ** 3 - (np.abs(y - 5.75) / 1.05) ** 3) + .062 * np.exp(-((x - .55) / .25) ** 2 - ((y - 9.5) / 1.5) ** 2) + .055 * np.exp(-((x + 4.7) / .55) ** 2 - ((y - 11.4) / 1.3) ** 2) + .05 * np.exp(-((x + 5.2) / 1.0) ** 2 - ((y - 13.5) / 2.4) ** 2) + .05 * np.exp(-((x - .95) / .22) ** 2 - ((y - 11.5) / 2.0) ** 2)
    return bed + (cess - bed) * ss(d, -.04, .52) - dip
WL = -.168
field = Mat('field', (.040, .040, .024), .9, Specular_IOR_Level=.15)
def ground(name, xs, ys, mat=mud):
    X, Y = np.meshgrid(xs, ys); Z = land(X, Y); n, m = X.shape; i = np.arange(n * m).reshape(n, m)
    me = bpy.data.meshes.new(name); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); k = len(f)
    me.vertices.add(n * m); me.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype('f').ravel()); me.loops.add(k * 4); me.loops.foreach_set('vertex_index', f.astype('i').ravel())
    me.polygons.add(k); me.polygons.foreach_set('loop_start', np.arange(k, dtype='i') * 4); me.polygons.foreach_set('use_smooth', np.ones(k, bool)); me.update(); me.materials.append(mat.m)
    o = bpy.data.objects.new(name, me); s.collection.objects.link(o)
ground('g1', np.arange(-11, 6, .035), np.arange(1.2, 24, .035)); ground('g2', np.arange(-60, 40, .30), np.arange(23.9, 210, .6), field)
mesh('pool', [(-40, 1, WL), (30, 1, WL), (30, 60, WL), (-40, 60, WL)], [(0, 1, 2, 3)], pool)


def stones():
    P_, R_, S2, I_ = [], [], [], []
    def lay(n, y0, y1, size, lift, keep, power=2.):
        y = (y0 ** (1 / power) + rng.random(n) * (y1 ** (1 / power) - y0 ** (1 / power))) ** power
        x = rng.uniform(-.50 * y - .4, .28 * y + .4); d = bed_out(x, y); k = keep(x, y, d) > rng.random(n); x, y, d = x[k], y[k], d[k]
        sz = size * rng.lognormal(0, .24, len(x)); z = land(x, y) + lift(x, y, d) + sz * rng.uniform(-.10, .30, len(x))
        # clear of the sleepers and rails
        dy = y[:, None] - S_[None, :, 1]; j = np.argsort(np.abs(dy), 1)[:, :2]; ok = np.ones(len(x), bool)
        for c in range(2):
            q = S_[j[:, c]]; on = (np.abs(y - q[:, 1]) < .1125 + .30 * sz) & (np.abs(x - q[:, 0]) < q[:, 2] + .3 * sz)
            stray = rng.random(len(x)) < .009; z = np.where(on & stray, .36 * sz, z); ok &= ~on | stray
        q = g(y); t = y - Y0
        for e in (XC - G2 - q - .031, XC + G2 + q + .031): ok &= np.abs(x - e) > .062 + .42 * sz
        for sd in (1, -1):
            o_ = OPEN * np.clip(1 - t / 2.7, 0, 1) ** 1.4 * (sd < 0); ok &= ~((t > -.2) & (np.abs(x - (XC + sd * (G2 - q - o_ + .02))) < .075 + .42 * sz))
        ok &= ~((np.abs(x - rod(y) - .042) < .10 + .3 * sz) & (z > -.02)) & (z + .5 * sz < .12)
        ok &= ~((np.abs(y - cy) < .06) & (x > XC - G2) & (x < XR + .15))
        x, y, z, sz = x[ok], y[ok], z[ok], sz[ok]; m = len(x)
        P_.append(np.stack([x, y, z], 1)); R_.append(rng.uniform(0, TAU, (m, 3))); S2.append(sz[:, None] * rng.uniform(.82, 1.18, (m, 3))); I_.append(rng.integers(0, 30, m))
    pud = lambda x, y: np.exp(-(np.abs(x - .06 - .05 * np.sin(y * 3)) / .23) ** 3 - (np.abs(y - 5.75) / 1.0) ** 3)
    on = lambda x, y, d: ss(-d, -.42, .02) * (1 - .95 * pud(x, y))
    lay(300000, 3.4, 30, .044, lambda x, y, d: -.004, on)
    lay(170000, 3.4, 30, .043, lambda x, y, d: .017 * ss(-d, -.1, .2), lambda x, y, d: on(x, y, d) * .8)
    lay(9000, 3.4, 30, .066, lambda x, y, d: .004, on)
    lay(60000, 28, 70, .085, lambda x, y, d: .010, on)
    lay(150000, 3.4, 24, .019, lambda x, y, d: 0, lambda x, y, d: ss(d, .05, .4) * (1 - .8 * pud(x, y)) * (.25 + .75 * (fbm2(x, y, .5, 61, 3) > .1)))
    lay(26000, 3.4, 26, .040, lambda x, y, d: 0, lambda x, y, d: ss(d, .1, .5) * .5 * (1 - .9 * pud(x, y)))
    p, r, z, i = map(np.concatenate, (P_, R_, S2, I_)); print('stones', len(p)); return scatter('ballast', STONES, p, r, z, i)
stones()


def tuft(seed):
    r = np.random.default_rng(seed); V, F = [], []
    for _ in range(r.integers(34, 60)):
        a_ = r.uniform(0, TAU); p0 = np.array([*r.normal(0, .035, 2), -.01]); L = r.uniform(.10, .36); w = r.uniform(.0014, .0030); lean = r.uniform(.15, 1.25); d = np.array([math.cos(a_), math.sin(a_), 0]); sd = np.array([-d[1], d[0], 0]); b = len(V)
        for j in range(7):
            u = j / 6; th = lean * u ** 1.3 * 1.25; c = p0 + d * L * u * math.sin(th) + (0, 0, L * u * math.cos(th)); V += [c - sd * w * (1 - .9 * u), c + sd * w * (1 - .9 * u)]
            if j: F.append((b + 2 * j - 2, b + 2 * j - 1, b + 2 * j + 1, b + 2 * j))
    return mesh('t', V, F, grassm)
TF = library('tuft', [tuft(i) for i in range(9)])
n = 26000; y = rng.uniform(3.6 ** .5, 34 ** .5, n) ** 2; x = rng.uniform(-.50 * y - .4, .28 * y + .4); d = bed_out(x, y); z = land(x, y)
k = (ss(d, .35, 1.7) * ss(fbm2(x, y, .8, 71, 3), -.15, .45) + .012 * (d > -.4) > rng.random(n)) & (z > WL + .012) & ~((x > -.05) & (x < .62) & (y < 4.6)) & (np.abs(x - rod(y) - .04) > .16); m = k.sum()
scatter('tufts', TF, np.stack([x, y, z], 1)[k], np.stack([rng.normal(0, .12, m), rng.normal(0, .12, m), rng.uniform(0, TAU, m)], 1), rng.uniform(.55, 1.25, (m, 1)) * (1, 1, 1), rng.integers(0, 9, m))

# ------------------------------------------------------------------ poles and wires
def pole(x, y, side, reach):
    H_ = 6.6; o = lathe('pole', [(.0, -.3), (.125, -.3), (.115, 1.2), (.095, 1.24), (.085, 4.), (.07, H_), (.0, H_ + .05)], polem, 24, (x, y, 0), (rng.normal(0, .006), rng.normal(0, .010), 0))
    tube('arm', [(x, y, 5.95), (x + side * reach, y, 6.10)], .030, polem, 4); tube('stay', [(x, y, 6.5), (x + side * reach * .85, y, 6.09)], .010, polem, 3)
    for q in (.16, .24): lathe('ins', [(0, 0), (.05, .01), (.03, .03), (.05, .05), (.03, .07), (0, .08)], polem, 14, (x + side * q * 4, y, 6.0 - .1))
YP = (17.5, 42, 66, 90, 114)
for y in YP:
    q = float(g(y)); pole(XC + q + 3.95, y, -1, 3.95 - q * 0 + .1); pole(XC - q - 4.3, y + 2.0, 1, 4.4)
for sd in (-1, 1):
    pts = []
    for y0, y1 in zip((-7,) + YP, YP + (138,)):
        for u in np.linspace(0, 1, 7)[:-1]: y = y0 + (y1 - y0) * u; pts.append((XC + sd * float(g(y)), y, 5.62 - .10 * 4 * u * (1 - u)))
    tube('wire', pts, .008, polem, 2)
for sd, dx, h in ((1, 3.95, 6.45), (-1, 4.3, 6.45), (-1, 4.3, 6.25)):
    pts = [(XC + sd * (float(g(y0 + (y1 - y0) * u)) + dx), y0 + (y1 - y0) * u, h - .45 * 4 * u * (1 - u)) for y0, y1 in zip((-7,) + YP, YP + (138,)) for u in np.linspace(0, 1, 9)[:-1]]
    tube('feeder', pts, .009, polem, 2)

# ------------------------------------------------------------------ the lever
SCENE = set(bpy.data.objects); PZ, LEAN = .575, math.radians(21)
def plate(name, loops, y, thick, mat, bevel=.003):
    """A flat casting: outline (and holes) in x, z, centred on y."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions, cu.fill_mode = '2D', 'BOTH'; cu.extrude, cu.bevel_depth, cu.bevel_resolution = thick / 2 - bevel, bevel, 2; cu.offset = -bevel
    for lp in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(lp) - 1); sp.use_cyclic_u = True
        for q, (x, z) in zip(sp.points, lp): q.co = (x, z, 0, 1)
    cu.materials.append(mat.m); o = bpy.data.objects.new(name, cu); s.collection.objects.link(o); o.location = (0, y, 0); o.rotation_euler = (math.pi / 2, 0, 0); return o
def rounded(p, r, n=7):
    """Round the corners of a polygon."""
    p = np.asarray(p, float); out = []; r = np.broadcast_to(r, len(p))
    for i in range(len(p)):
        a_, b_, c = p[i - 1], p[i], p[(i + 1) % len(p)]; u, v = (a_ - b_), (c - b_); lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv
        h = math.acos(np.clip(u @ v, -1, 1)) / 2; k = min(r[i] / math.tan(h), .48 * lu, .48 * lv)
        A, B = b_ + u * k, b_ + v * k
        for t in np.linspace(0, 1, n): out.append(A * (1 - t) ** 2 + b_ * 2 * t * (1 - t) + B * t * t)
    return np.array(out)
def rot(p, a_): c, q = math.cos(a_), math.sin(a_); p = np.asarray(p, float); return np.stack([p[:, 0] * c + p[:, 1] * q, -p[:, 0] * q + p[:, 1] * c], 1)       # clockwise as seen from the camera
circ = lambda r, n=48: np.stack([r * np.cos(np.arange(n) * TAU / n), r * np.sin(np.arange(n) * TAU / n)], 1)
FACE = (math.pi / 2, 0, 0)            # a lathe's axis turned to the camera
def nut(x, y, z, k=1., turn=.3, m=None, mm=None):
    lathe('washer', [(0, 0), (.0225 * k, 0), (.0225 * k, .003 * k), (.021 * k, .004 * k), (0, .004 * k)], mm or steel, 32, (x, y, z), FACE)
    lathe('nut', [(0, .004 * k), (.0155 * k, .004 * k), (.0165 * k, .006 * k), (.0165 * k, .015 * k), (.0145 * k, .0175 * k), (0, .0175 * k)], m or iron, 6, (x, y, z), (math.pi / 2, turn, 0))
    lathe('stud', [(0, .017 * k), (.0088 * k, .017 * k), (.0088 * k, .0235 * k), (.0075 * k, .025 * k), (0, .025 * k)], steel, 24, (x, y, z), FACE)

# two cast cheeks with a bead round the edge
body = rounded([(-.200, .070), (.200, .070), (.200, .098), (.066, PZ + .02), (.045, PZ + .062), (-.045, PZ + .062), (-.066, PZ + .02), (-.200, .098)], [.006, .006, .02, .07, .05, .05, .07, .02])
hole = rounded([(-.115, .155), (.115, .155), (.052, .385), (-.052, .385)], .028)
for y, d in ((-.062, -1), (.062, 1)):
    plate('cheek', [body, hole[::-1]], y, .015, paint)
    for lp, off in ((body, .010), (hole, -.009)):
        c = lp.mean(0); q = lp + (c - lp) / np.linalg.norm(c - lp, axis=1, keepdims=True) * off
        tube('bead', [(x, y + d * .007, z) for x, z in q[::2]], .0068, paint, 3, cyclic=True)
    lathe('boss', [(0, 0), (.060, 0), (.060, .010), (.054, .015), (.040, .017), (.040, .024), (.036, .027), (0, .027)], paint, 64, (0, y + d * .006, PZ), (d * -math.pi / 2, 0, 0))
    for x in (-.155, .155):           # feet
        box('foot', (.105, .075, .020), (x, y + d * .040, .080), paint, bevel=.004); mesh_ = plate('gus', [rounded([(-.032, 0), (.032, 0), (.0, .07)], .004)], 0, .010, paint); mesh_.location = (x, y + d * .040, .088); mesh_.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        lathe('fb', [(0, 0), (.026, 0), (.026, .005), (.0, .005)], steel, 28, (x + .028 * np.sign(x), y + d * .048, .090)); lathe('fn', [(0, .005), (.0195, .005), (.0195, .021), (.0165, .024), (0, .024)], iron, 6, (x + .028 * np.sign(x), y + d * .048, .090), (0, 0, .4)); lathe('fs', [(0, .02), (.010, .02), (.010, .045), (.008, .047), (0, .047)], steel, 20, (x + .028 * np.sign(x), y + d * .048, .090))
box('base', (.50, .32, .022), (0, 0, .060), paint, bevel=.005)
for y in (-.10, .10): box('headblock', (1.05, .24, .16), (.13, y * 1.35, -.030), oldwood, (0, 0, .01), .010)
for z, x in ((.135, -.16), (.135, .16), (.44, 0)):     # distance bolts between the cheeks
    lathe('dist', [(0, -.07), (.012, -.07), (.012, .07), (0, .07)], steel, 20, (x, 0, z), FACE); nut(x, -.070, z, .95, x * 5)
# the shaft, its castle nut and split pin
lathe('shaft', [(0, -.10), (.024, -.10), (.024, .104), (.021, .108), (0, .108)], steel, 40, (0, 0, PZ), FACE)
nut(0, -.092, PZ, 1.72, .12, iron)
tube('pin', [(-.026, -.121, PZ + .004), (-.012, -.123, PZ + .003), (.020, -.123, PZ + .001), (.030, -.118, PZ - .006), (.033, -.110, PZ - .014)], .0024, steel, 3); tube('eye', [(-.026, -.121, PZ + .004), (-.036, -.121, PZ + .011), (-.040, -.121, PZ + .003), (-.033, -.121, PZ - .004)], .0024, steel, 3, cyclic=True)
# quadrant with its two notches, on the far cheek
A0 = math.radians(37); r0, r1 = .238, .282; q = []
th = np.linspace(-A0, A0, 160); nt = lambda a_: r1 - .017 * (min(abs(a_ - LEAN), abs(a_ + LEAN)) < math.radians(2.9)) + .0008 * math.sin(a_ * 60)
arc = [(nt(a_) * math.sin(a_), PZ + nt(a_) * math.cos(a_)) for a_ in th] + [(r0 * math.sin(a_), PZ + r0 * math.cos(a_)) for a_ in th[::-1]]
plate('quadrant', [np.array(arc)], .034, .013, iron, .0018)
for sd in (-1, 1):
    st_ = np.array([(.034 * sd, PZ + .045), (.052 * sd, PZ + .030), (.052 * sd + .118 * sd, PZ + .218), (.128 * sd, PZ + .232)]); plate('strut', [st_ if sd < 0 else st_[::-1]], .046, .012, iron, .0018)
    nut(.146 * sd, .026, PZ + .213, .62, .2); nut(.049 * sd, .036, PZ + .052, .55, .5)
# the lever itself, leaning over
u = lambda x, r_: rot([(x, r_)], LEAN)[0] + (0, PZ)
bar = rounded([(-.030, -.02), (.030, -.02), (.0205, .400), (.0135, .430), (-.0135, .430), (-.0205, .400)], [.01, .01, .012, .01, .01, .012])
plate('bar', [rot(bar, LEAN) + (0, PZ)], 0, .024, red, .0035)
lathe('hub', [(0, -.046), (.049, -.046), (.052, -.043), (.052, .043), (.049, .046), (0, .046)], red, 64, (0, 0, PZ), FACE)
def smooth(p, n=70):
    p = np.array(p, float); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); e = np.linspace(0, d[-1], n * 4); r = np.stack([np.interp(e, d, p[:, i]) for i in (0, 1)], 1); r = gaussian_filter(r, (5, 0), mode='nearest'); r[0], r[-1] = p[0], p[-1]; return [tuple(k) for k in r[::2]]
def along(o, r_, y=0., x=0.): p = u(x, r_); o.location = (p[0], y, p[1]); o.rotation_euler = (0, LEAN, 0); return o
along(lathe('neck', smooth([(0, -.012), (.0165, -.012), (.0175, .004), (.0145, .012), (.0125, .020), (.0125, .032), (.0165, .036), (.0175, .041), (.0165, .046), (.0140, .050), (.0150, .075), (.0172, .11), (.0178, .135), (.0165, .165), (.0145, .185), (.0150, .192),
                     (.0205, .200), (.0245, .213), (.0250, .222), (.0225, .236), (.014, .246), (0, .249)]), worn, 64), .425)
# latch: a small second handle, a rod down the bar and a dog in the notch
yl = -.024
latch = rounded([(-.010, 0), (.012, -.004), (.024, .05), (.034, .125), (.037, .175), (.029, .177), (.022, .128), (.010, .055), (-.010, .018)], .004)
plate('latch', [rot(latch + (.020, .405), LEAN) + (0, PZ)], yl + .004, .009, steel, .0018); p = u(.021, .409); nut(p[0], yl - .001, p[1], .5, .6)
p0, p1 = u(.012, .405), u(.012, .262); tube('lrod', [(p0[0], yl, p0[1]), (p1[0], yl, p1[1])], .0048, steel, 4)
for r_ in (.375, .300): along(box('guide', (.026, .018, .020), (0, 0, 0), iron, bevel=.003), r_, yl, .012); p = u(-.010, r_); nut(p[0], -.012, p[1], .42, .1 + r_)
along(box('dog', (.022, .072, .040), (0, 0, 0), steel, bevel=.003), .274, .004, .012)
along(lathe('spring', [(.0085 + .0022 * math.sin(k * 1.257), k * .0019) for k in range(26)], steel, 24), .312, yl, .012)
# the arm and its weight
AW = math.radians(-99); wx, wz = rot([(0, .262)], AW)[0] + (0, PZ)
v = lambda r_: rot([(0, r_)], AW)[0] + (0, PZ)
o = lathe('arm', [(0, .03), (.0215, .03), (.0195, .06), (.0175, .10), (.0170, .40), (.0150, .405), (0, .405)], steel, 40); o.location = (0, 0, PZ); o.rotation_euler = (0, AW, 0)
o = lathe('collar', [(0, .115), (.027, .115), (.029, .118), (.029, .140), (.027, .143), (0, .143)], iron, 40); o.location = (0, 0, PZ); o.rotation_euler = (0, AW, 0)
WR, WT = .108, .050
lathe('weight', [(r_, -z_) for r_, z_ in [(0, -WT + .020), (.040, -WT + .020), (.044, -WT + .017), (.078, -WT + .017), (.083, -WT + .005), (.087, -WT), (.101, -WT), (.106, -WT + .003), (WR, -WT + .010), (WR + .001, 0), (WR, WT - .010), (.106, WT - .003), (.101, WT), (0, WT)]][::-1], white, 128, (wx, 0, wz), FACE,
      warp=lambda t, r_, z: (r_ * (1 + .0045 * math.sin(3 * t + 1) + .003 * math.sin(7 * t)) , z))
cu = bpy.data.curves.new('yr', 'FONT'); cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.align_x, cu.align_y = '1967', .060, .0060, .0014, 'CENTER', 'CENTER'; cu.space_character = 1.12; cu.materials.append(digits.m)
o = bpy.data.objects.new('yr', cu); s.collection.objects.link(o); o.location = (wx, -WT + .014, wz + .001); o.rotation_euler = (math.pi / 2, math.radians(-7), 0)
o = lathe('setscrew', [(0, 0), (.013, 0), (.013, .016), (.011, .019), (0, .019)], steel, 6); o.location = (wx, 0, wz + WR - .001)
o = lathe('setneck', [(0, -.01), (.018, -.01), (.018, .003), (0, .003)], steel, 28); o.location = (wx, 0, wz + WR)
# down below: the crank that pulls the rod
q = rot(rounded([(-.026, .02), (.026, .02), (.017, -.455), (-.017, -.455)], .012), LEAN * .45) + (0, PZ); plate('tail', [q], 0, .020, iron, .003)

LEV = [o for o in bpy.data.objects if o not in SCENE]
root = bpy.data.objects.new('lever', None); s.collection.objects.link(root)
for o in LEV: o.parent = root
root.location = P.LEVER; root.rotation_euler = (0, 0, math.radians(-17)); root.scale = (P.LS,) * 3
levc = coll('levc'); into(levc, *LEV)
bpy.context.view_layer.update()
W3 = lambda x, y, z: np.array(root.matrix_world @ Vector((x, y, z)))
spots = dict(weight=W3(wx + .012, -WT + .02, wz - WR + .005), grip=W3(*(lambda q: (q[0] + .02, 0, q[1] - .008))(u(0, .640))), pivot=W3(0, 0, PZ), base=W3(0, 0, .09))


def drops():
    """Beads of water on the lever: small everywhere, larger hanging under the edges."""
    dg = bpy.context.evaluated_depsgraph_get(); T = []
    for o in LEV:
        if o.type not in ('MESH', 'CURVE', 'FONT') or o.name.startswith(('headblock', 'spring')): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.calc_loop_triangles(); M = np.array(o.matrix_world)
        v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        i = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', i); T.append(v[i.reshape(-1, 3)])
    T = np.concatenate(T); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1); T, N, A = T[A > 1e-12], N[A > 1e-12], A[A > 1e-12]; N /= A[:, None]
    nz = N[:, 2]; P_, Q_, S2 = [], [], []
    def put(n, w, size, flat, hang):
        w = A * w; j = rng.choice(len(A), n, p=w / w.sum()); r1, r2 = np.sqrt(rng.random(n)), rng.random(n); p = T[j, 0] * (1 - r1)[:, None] + T[j, 1] * (r1 * (1 - r2))[:, None] + T[j, 2] * (r1 * r2)[:, None]
        sz = size * rng.lognormal(0, .38, n); nn = N[j]
        for k in range(n): P_.append(p[k]); Q_.append(tuple(Vector(nn[k] + (0, 0, -hang)).to_track_quat('Z', 'Y').to_euler())); S2.append((sz[k], sz[k] * rng.uniform(.85, 1.25), sz[k] * flat))
    put(5200, (nz > -.4) * 1., .0014, .55, 0); put(2300, (nz > .35) * 1., .0027, .6, 0); put(1500, (np.abs(nz) < .5) * 1., .0026, .55, .25); put(360, (nz < -.75) * 1., .0038, 1.15, .5)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); me = bpy.data.meshes.new('drop'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(water.m)
    o = bpy.data.objects.new('d', me); s.collection.objects.link(o); return scatter('beads', library('drop', [o]), P_, Q_, S2, np.zeros(len(P_), 'i'))
into(levc, drops())
ironc = bpy.data.collections.new('ironc')
for o in levc.objects:
    if not o.name.startswith('headblock'): ironc.objects.link(o)

# ------------------------------------------------------------------ light
w = s.world.node_tree; w.nodes.clear(); wn = w.nodes.new
def wm(op, x, y=0.):
    n = wn('ShaderNodeMath'); n.operation = op
    for q, i in ((x, 0), (y, 1)):
        if hasattr(q, 'links'): w.links.new(q, n.inputs[i])
        else: n.inputs[i].default_value = q
    return n.outputs[0]
tc = wn('ShaderNodeTexCoord'); D = wn('ShaderNodeSeparateXYZ'); w.links.new(tc.outputs['Generated'], D.inputs[0])
def lobe(d, p):
    d = np.array(d) / np.linalg.norm(d); v_ = wn('ShaderNodeVectorMath'); v_.operation = 'DOT_PRODUCT'; w.links.new(tc.outputs['Generated'], v_.inputs[0]); v_.inputs[1].default_value = d
    return wm('POWER', wm('MAXIMUM', v_.outputs['Value'], 0.), p)
up = wm('MAXIMUM', D.outputs[2], 0.)
def bgr(col, st_):
    b = wn('ShaderNodeBackground'); b.inputs[0].default_value = (*col, 1); w.links.new(st_, b.inputs[1]) if hasattr(st_, 'links') else setattr(b.inputs[1], 'default_value', st_); return b.outputs[0]
def adds(*q):
    r = q[0]
    for z_ in q[1:]: n = wn('ShaderNodeAddShader'); w.links.new(r, n.inputs[0]); w.links.new(z_, n.inputs[1]); r = n.outputs[0]
    return r
sky = adds(bgr((.40, .53, .72), wm('ADD', .15, wm('MULTIPLY', up, .12))),                      # the dull vault
           bgr((.62, .73, .86), wm('MULTIPLY', lobe((-.06, 1, .07), 16.), .95)),                # the fog ahead, where the day comes from
           bgr((.52, .66, .88), wm('MULTIPLY', lobe((-1.0, -.35, .75), 9.), 1.05)),            # a paler patch over the left shoulder: gives the iron its form
           bgr((.45, .58, .80), wm('MULTIPLY', lobe((1.0, .30, .55), 14.), .55)))
wo = wn('ShaderNodeOutputWorld'); w.links.new(sky, wo.inputs[0]); black = wn('ShaderNodeBackground'); black.inputs[0].default_value = (0, 0, 0, 1)

lamps, days = coll('lamps'), coll('days')
fill = light('AREA', (-1.9, 1.3, 2.3), tuple(spots['pivot']), 30, (.62, .76, 1.), 1.5); fill.light_linking.receiver_collection = ironc; into(days, fill)      # the open sky behind us, for the iron only
def glow(r_, power, y):
    """The lamp as the fog shows it: a disc that fades outwards, seen only by the things it lights."""
    m = bpy.data.materials.new('glow'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new
    c = N('ShaderNodeTexCoord'); l = N('ShaderNodeVectorMath'); l.operation = 'LENGTH'; t.links.new(c.outputs['Object'], l.inputs[0])
    e, o_, q = N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'), N('ShaderNodeMath'); q.operation = 'SUBTRACT'; q.inputs[0].default_value = 1.; t.links.new(l.outputs['Value'], q.inputs[1])
    q2 = N('ShaderNodeMath'); q2.operation = 'POWER'; q2.inputs[1].default_value = 2.; t.links.new(q.outputs[0], q2.inputs[0]); q3 = N('ShaderNodeMath'); q3.operation = 'MULTIPLY'; q3.inputs[1].default_value = power; t.links.new(q2.outputs[0], q3.inputs[0])
    e.inputs[0].default_value = (*P.LAMPCOL, 1); t.links.new(q3.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], o_.inputs[0])
    n = 48; ob = mesh('glow', [(0, 0, 0)] + [(math.cos(i * TAU / n), 0, math.sin(i * TAU / n)) for i in range(n)], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], None, False); ob.data.materials.append(m)
    ob.location = (P.LAMP[0], y, P.LAMP[2]); ob.scale = (r_, 1, r_); ob.visible_camera = False; ob.visible_shadow = False; into(lamps, ob); return ob
glow(.55, 900, P.LAMP[1] - 1); glow(5.5, 16.0, P.LAMP[1] - 2); glow(17, 1.6, P.LAMP[1] - 3); glow(36, .30, P.LAMP[1] - 4)

# the glowing fog between the lamp and us, as the edges of the iron see it
near_glow = light('AREA', (-1.7, 9.5, 1.5), tuple(spots['pivot']), P.RIM, P.LAMPCOL, 2.2); near_glow.light_linking.receiver_collection = ironc; near_glow.visible_camera = False; into(lamps, near_glow)

# ------------------------------------------------------------------ camera: level, shifted, so that uprights stay upright
cam = camera(P.CAM, (0, 100, P.CAM[2]), lens=P.LENS, fstop=P.FSTOP, focus=(P.CAM[0], spots['pivot'][1] - .05, P.CAM[2]))
cam.data.shift_x = -(P.VP[0] - 800) / 1600; cam.data.shift_y = -(350 - P.VP[1]) / 1600
cam.data.clip_end = 1000


def shot(folder, name, spp, denoise=True, crop=None):
    img = s.render.image_settings; q = s.render; q.film_transparent = True
    s.cycles.samples, s.cycles.use_denoising = spp, denoise
    q.use_border = q.use_crop_to_border = crop is not None
    if crop: q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = crop[0], crop[1], 1 - crop[3], 1 - crop[2]
    img.file_format, img.color_mode, img.color_depth = 'OPEN_EXR', 'RGBA', '32'
    f = os.path.abspath(f'{folder}/{name}.exr'); q.filepath = f; t0, c0 = time.time(), time.process_time(); bpy.ops.render.render(write_still=True); print(f'pass {name}: {time.time() - t0:.0f} s, {time.process_time() - c0:.0f} s of CPU', flush=True)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w_, h_ = im.size
    d = np.empty(w_ * h_ * 4, 'f'); im.pixels.foreach_get(d); d = d.reshape(h_, w_, 4)[::-1]
    if crop:                          # back into a full frame
        full = np.zeros((round(a.w * 7 / 16), a.w, 4), 'f'); y0, x0 = round(crop[2] * full.shape[0]), round(crop[0] * a.w); full[y0:y0 + h_, x0:x0 + w_] = d[:full.shape[0] - y0, :a.w - x0]; d = full
    np.save(f'{folder}/{name}.npy', d); os.remove(f)


def passes(folder, spp):
    os.makedirs(folder, exist_ok=True)
    LV = list(levc.objects); REST = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT') and o not in LV and o.name in s.collection.all_objects and o.name not in lamps.objects]
    def seen(lever):
        for o in LV: o.visible_camera = lever
        for o in REST: o.visible_camera = not lever
    crop = (.585, .885, .06, 1.) 
    def lit(day):
        w.links.new(sky if day else black.outputs[0], wo.inputs[0]); lamps.hide_render, days.hide_render = day, not day
    if a.lever: lit(True); seen(True); shot(folder, 'LA', spp, crop=crop); lit(False); shot(folder, 'LL', spp // 2, crop=crop); return
    lit(True); seen(False); shot(folder, 'A', spp); seen(True); shot(folder, 'LA', int(spp * 1.5), crop=crop)
    lit(False); shot(folder, 'LL', spp, crop=crop); seen(False); shot(folder, 'L', spp)
    # depth, as exp(-d/ZL) averaged over the lens
    m = bpy.data.materials.new('depth'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    c, k, e, o = N('ShaderNodeCameraData'), N('ShaderNodeMath'), N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = -1 / P.ZL; ex = N('ShaderNodeMath'); ex.operation = 'EXPONENT'
    nt.links.new(c.outputs['View Z Depth'], k.inputs[0]); nt.links.new(k.outputs[0], ex.inputs[0]); nt.links.new(ex.outputs[0], e.inputs[1]); nt.links.new(e.outputs[0], o.inputs[0])
    lamps.hide_render = days.hide_render = True; bpy.context.view_layer.material_override = m; mb = s.cycles.max_bounces; s.cycles.max_bounces = 0; levc.hide_render = True; seen(False); shot(folder, 'Z', max(96, spp * 3 // 4))
    bpy.context.view_layer.material_override = None; s.cycles.max_bounces = mb; levc.hide_render = False
    np.save(f'{folder}/spots.npy', np.stack([spots[k] for k in ('weight', 'grip', 'pivot', 'base')]))
    # the view transform as a table: AgX of log2-spaced linear values
    n = 40; ax = 2 ** np.linspace(-13, 5, n); b, g_, r = np.meshgrid(ax, ax, ax, indexing='ij'); img = s.render.image_settings
    im = bpy.data.images.new('lut', n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    q = np.ones((n, n * n, 4), 'f')
    for i, c in enumerate((r, g_, b)): q[..., i] = c.transpose(1, 0, 2).reshape(n, -1)
    im.pixels.foreach_set(q.ravel()); im.update()
    img.color_mode = 'RGB'; img.file_format, img.color_depth = 'PNG', '16'; f = os.path.abspath(f'{folder}/lut.png'); im.save_render(f, scene=s)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'
    q = np.empty(n ** 3 * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{folder}/lut.npy', q.reshape(n, n, n, 4).transpose(1, 0, 2, 3)[..., :3]); os.remove(f)   # [b][g][r]


if a.passes or a.lever: passes(a.out, a.spp)
else:
    from PIL import Image
    d = a.keep or tempfile.mkdtemp(); passes(d, a.spp); P.setup(d)
    def save(t, f):
        im = Image.fromarray((np.clip(P.picture(t), 0, 1) * 255 + .5).astype('u1'))
        if a.part: x0, x1, y0, y1 = map(float, a.part.split(',')); im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        im.save(f)
    if a.frames:
        lo, hi, n = map(int, a.frames.split(':'))
        for i in range(lo, hi): save(i / n, a.out % i)
    else: save(a.t, a.out)
    if not a.keep: shutil.rmtree(d)
