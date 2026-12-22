"""Heraclitus' river: sandals and a staff left on a flat rock at dawn, and water that is never the same twice.

python river.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1] [--mask]
The water is a real displaced surface. Every wave turns a whole number of times per loop, so the loop has no seam.
--mask renders what is not water in white: the stones, which stay still.
"""
import argparse, math, random
import numpy as np
import bpy
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, spline_filter, distance_transform_edt, gaussian_filter
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--mask', action='store_true'); ap.add_argument('--grid', type=float, default=1.4, help='water mesh: pixels (at 1600) per vertex')
ap.add_argument('--crop', default='', help='drafts only: x0,x1,y0,y1 like --part')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0.0, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 4, 1, 2, 2
s.cycles.caustics_refractive = True
LENS, HOR, H = 45, 180, .74             # lens, horizon row in the 1600x700 frame, camera height over the water
F = 1600 * LENS / 36
LOOP = 8.0                              # seconds, for the wave speeds
rng = np.random.default_rng(7)
TAU = 2 * math.pi
sm = lambda x, a_, b_: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a_) / (b_ - a_), 0, 1))

_lat = spline_filter(rng.random((48, 48, 48)), order=2, mode='grid-wrap').astype('f')
def noise3(p, f, oct=4, gain=.5, seed=0):
    """Smooth lattice noise in about -1..1 at points p (..., 3)."""
    o, amp, tot = 0, 1, 0
    for k in range(oct):
        q = np.moveaxis(np.asarray(p) * f * 2 ** k + seed * 7.31 + k * 3.7, -1, 0)
        o = o + amp * (map_coordinates(_lat, q, order=2, mode='grid-wrap', prefilter=False) * 2 - 1); tot += amp * .55; amp *= gain
    return o / tot
def noise1(x, f, oct=5, gain=.5, seed=0):
    x = np.asarray(x, float)
    return noise3(np.stack([x, x * 0 + .37 + seed, x * 0 + 1.9], -1), f, oct, gain, 0)

# ---- sky, hills and far bank: one painted function of azimuth and elevation (degrees)
SUN_AZ, SUN_EL = math.degrees(math.atan((1040 - 800) / F)), 2.35
def lerp(a_, b_, f): return a_ * (1 - f[..., None]) + np.asarray(b_, float) * f[..., None]
def sky(az, el, detail=True):
    e = np.clip(el, 0, 90)
    cols = np.array([(.66, .42, .29), (.46, .37, .37), (.20, .25, .37), (.14, .185, .285), (.105, .13, .195), (.07, .09, .14)])
    c = np.stack([np.interp(e, [0, 2.5, 7, 16, 35, 80], cols[:, k]) for k in range(3)], -1)
    daz = (az - SUN_AZ + 180) % 360 - 180
    d = np.sqrt((daz * np.cos(np.radians(e))) ** 2 + (el - SUN_EL) ** 2)
    wide = np.exp(-np.abs(daz) / 34) * np.exp(-e / 4.5)
    c = c * (np.array([.30, .40, .54]) + np.array([.80, .66, .48]) * np.exp(-(daz / 42) ** 2)[..., None])
    c = c + wide[..., None] * np.array([.42, .24, .13]) + np.exp(-d / 3.6)[..., None] * np.array([1.15, .60, .28]) + np.exp(-d / 1.5)[..., None] * np.array([2.2, 1.35, .75])
    # thin cloud on a flat layer, so it packs into bars near the horizon
    r = 1 / np.tan(np.radians(np.clip(e, .1, 90) + 2.2)); a_ = np.radians(az)
    P = np.stack([r * np.sin(a_) * .55, r * np.cos(a_) * 1.0, r * 0 + 2.2], -1)
    n = noise3(P + .25 * noise3(P, .7, 3, seed=4)[..., None], .55, 6, .55, seed=1)
    m = sm(n, -.12, .55) * sm(e, .8, 2.6)
    lit = np.exp(-d / 9)
    c = lerp(c, c * np.array([.46, .50, .64]) + lit[..., None] * np.array([.80, .36, .17]), m * .95)
    disc = 1 - sm(np.hypot(daz, el - SUN_EL), .25, .35)
    c = c + disc[..., None] * np.array([26, 17, 10.5])
    if detail:                          # ridges, from far to near; each closer one darker and less hazed
        haze = np.array([.50, .37, .33]) * (.45 + .72 * np.exp(-(daz / 48) ** 2))[..., None] + np.exp(-np.abs(daz) / 7)[..., None] * np.array([.62, .36, .20])
        for i, (base, amp, f, rough, dens, col) in enumerate([
                (1.75, .75, .055, .42, .30, (.20, .18, .25)), (1.25, .55, .10, .45, .55, (.12, .11, .15)),
                (.78, .40, .21, .55, .78, (.055, .055, .070)), (None, 0, 0, 0, .93, (.020, .022, .024))]):
            x = az[0]
            if base is None:            # bank trees: overlapping crowns
                t = np.zeros_like(x) + .16; R = random.Random(12); q = -40.
                while q < 40:
                    grp = .5 + .5 * float(noise1(np.array([q]), .16, 3, seed=9)[0])
                    w, h = R.uniform(.16, .5), R.uniform(.28, .75) * (.45 + .95 * grp)
                    u = np.clip(1 - ((x - q) / w) ** 2, 0, 1); crown = u ** (.5 if R.random() < .75 else 1.3)
                    t = np.maximum(t, h * crown * (1 + .16 * noise1(x, 9, 4, .7, seed=q))); q += w * R.uniform(.35, 1.2)
                t = t + .035 * noise1(x, 14, 3, .7, seed=3)
            else:
                t = base + amp * noise1(x, f, 6, rough, seed=i * 5 + 2) + (.035 * noise1(x, 6, 4, .7, seed=i) if i else 0)
                t = t * (1 - .30 * np.exp(-((x - SUN_AZ - 1) / 7) ** 2))       # the valley the sun stands in
            m = 1 - sm(el - t[None], -.02, .02)
            low = np.exp(-np.clip(el, 0, 9) / (.45 if base else .17)) * (.60 if base else .62)          # mist lies on the water
            layer = lerp(np.broadcast_to(np.array(col), c.shape), haze, np.clip(1 - dens + low * (1 - .2 * i), 0, 1))
            c = lerp(c, layer, m)
    return np.maximum(c, 0)
def image(name, arr):
    h, w, _ = arr.shape
    im = bpy.data.images.new(name, w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    px = np.ones((h, w, 4), 'f'); px[..., :3] = arr; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    return im
A0, E0, E1 = 34., -1.5, 14.
az, el = np.meshgrid(np.linspace(-A0, A0, 3600), np.linspace(E0, E1, 960)); front = image('front', sky(az, el))
az, el = np.meshgrid(np.linspace(-180, 180, 1024), np.linspace(-90, 90, 512)); dome_ = sky(az, el, False); dome_[el < 0] = (.03, .03, .035)
dome_ = np.minimum(dome_, 3); dome = image('dome', dome_)
wt = s.world.node_tree
def wn(kind, **k):
    n = wt.nodes.new(kind)
    for q, v in k.items(): setattr(n, q, v)
    return n
def wm(op, x, y=0., z=None):
    n = wn('ShaderNodeMath', operation=op)
    for i, q in enumerate((x, y, z)):
        if q is None: continue
        if hasattr(q, 'links'): wt.links.new(q, n.inputs[i])
        else: n.inputs[i].default_value = q
    return n.outputs[0]
sep = wn('ShaderNodeSeparateXYZ'); wt.links.new(wn('ShaderNodeTexCoord').outputs['Generated'], sep.inputs[0])
AZ = wm('MULTIPLY', wm('ARCTAN2', sep.outputs[0], sep.outputs[1]), 180 / math.pi); EL = wm('MULTIPLY', wm('ARCSINE', sep.outputs[2]), 180 / math.pi)
def look_up(im, u, v):
    t = wn('ShaderNodeTexImage', image=im, extension='EXTEND'); cb = wn('ShaderNodeCombineXYZ'); wt.links.new(u, cb.inputs[0]); wt.links.new(v, cb.inputs[1]); wt.links.new(cb.outputs[0], t.inputs[0]); return t.outputs[0]
cf = look_up(front, wm('DIVIDE', wm('ADD', AZ, A0), 2 * A0), wm('DIVIDE', wm('SUBTRACT', EL, E0), E1 - E0))
cd = look_up(dome, wm('DIVIDE', wm('ADD', AZ, 180.), 360.), wm('DIVIDE', wm('ADD', EL, 90.), 180.))
inside = wm('MULTIPLY', wm('SMOOTH_MIN', 1., wm('MULTIPLY', wm('SUBTRACT', A0, wm('ABSOLUTE', AZ)), .25), 0.), wm('MULTIPLY', wm('SUBTRACT', E1, EL), .5))
cl = wn('ShaderNodeClamp'); wt.links.new(inside, cl.inputs[0])
gate = wm('MULTIPLY', cl.outputs[0], wm('MULTIPLY', wm('GREATER_THAN', wm('SUBTRACT', A0, wm('ABSOLUTE', AZ)), 0.), wm('GREATER_THAN', wm('SUBTRACT', E1, EL), 0.)))
mx = wn('ShaderNodeMix', data_type='RGBA'); wt.links.new(gate, mx.inputs[0]); wt.links.new(cd, mx.inputs[6]); wt.links.new(cf, mx.inputs[7])
bg = next(n for n in wt.nodes if n.type == 'BACKGROUND'); wt.links.new(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = 1
s.world.cycles.sampling_method = 'MANUAL'; s.world.cycles.sample_map_resolution = 512
sa, se = math.radians(SUN_AZ), math.radians(SUN_EL)
sund = np.array([math.sin(sa) * math.cos(se), math.cos(sa) * math.cos(se), math.sin(se)])
fill = light('AREA', (-1.5, -3.5, 4.5), (.9, 4, 0), 95, (.70, .80, 1), 5); fill.visible_glossy = False
light('SUN', (0, 0, 0), tuple(-sund), .4, (1, .64, .37), angle=math.radians(.9)).light_linking.receiver_collection = (glit := bpy.data.collections.new('glitter'))
# the same sun for the stones, a little higher so that it rakes across their tops
light('SUN', (0, 0, 0), (-math.sin(sa - .10), -math.cos(sa - .10), -math.tan(math.radians(13))), 2.6, (1, .60, .34), angle=math.radians(1.6)).light_linking.receiver_collection = (solid_ := bpy.data.collections.new('solid'))

# ---- stones
def m_math(m, op, x, y=0., z=None):
    n = m.node('ShaderNodeMath', operation=op)
    for i, q in enumerate((x, y, z)):
        if q is None: continue
        if hasattr(q, 'links'): m.link(q, n.inputs[i])
        else: n.inputs[i].default_value = q
    return n.outputs[0]
def m_mix(m, f, x, y, mode='MIX'):
    n = m.node('ShaderNodeMix', data_type='RGBA', blend_type=mode)
    for i, q in ((0, f), (6, x), (7, y)):
        if hasattr(q, 'links'): m.link(q, n.inputs[i])
        else: n.inputs[i].default_value = q if i == 0 else (*q, 1)
    return n.outputs[2]
def stone_mat(name, tint, prints=()):
    """River stone: mottled, speckled, dark and shiny where the water keeps it wet."""
    m = Mat(name, rough=.7)
    g = m.node('ShaderNodeNewGeometry').outputs['Position']
    big, mid, fine = m.noise(g, 3.1, 6, .6, .6), m.noise(g, 17, 7, .68, .3), m.noise(g, 210, 4, .7)
    col = m.ramp(m_math(m, 'ADD', m_math(m, 'MULTIPLY', big, .6), m_math(m, 'MULTIPLY', mid, .4)), [(.34, tuple(.42 * q for q in tint)), (.5, tint), (.66, tuple(min(1, 1.6 * q + .02) for q in tint))])
    col = m_mix(m, 1., col, m.ramp(fine, [(.32, .45), (.5, 1.), (.7, 1.45)]), 'MULTIPLY')
    lich = m.ramp(m.noise(g, 9.5, 7, .72, .8), [(.60, 0.), (.68, .55)]); col = m_mix(m, lich, col, (.30, .30, .25))
    sep = m.node('ShaderNodeSeparateXYZ'); m.link(g, sep.inputs[0])
    lvl = m_math(m, 'ADD', sep.outputs[2], m_math(m, 'MULTIPLY', m_math(m, 'SUBTRACT', m.noise(g, 6, 5, .6), .5), -.10))
    wet = m.ramp(lvl, [(.028, 1.), (.058, 0.)])
    if prints:                          # wet marks: an attribute painted on the mesh
        at = m.node('ShaderNodeAttribute', attribute_name='wet'); wet = m_math(m, 'MAXIMUM', wet, m.ramp(m_math(m, 'ADD', at.outputs['Fac'], m_math(m, 'MULTIPLY', m_math(m, 'SUBTRACT', mid, .5), .5)), [(.42, 0.), (.60, 1.)]))
    alg = m.ramp(lvl, [(.0, .8), (.03, 0.)]); col = m_mix(m, alg, col, (.030, .034, .018))
    deep = m_math(m, 'MAXIMUM', m_math(m, 'MINIMUM', m_math(m, 'ADD', m_math(m, 'MULTIPLY', sep.outputs[2], 2.0), 1.12), 1.), .12); wet_col = m_mix(m, wet, col, m_mix(m, 1., col, (.34, .32, .31), 'MULTIPLY'))
    cc = m.node('ShaderNodeCombineColor'); [m.link(deep, q) for q in cc.inputs[:3]]; m.link(m_mix(m, 1., wet_col, cc.outputs[0], 'MULTIPLY'), m.p.inputs['Base Color'])
    dry = m.ramp(mid, [(.3, .62), (.7, .85)])
    m.link(m_math(m, 'ADD', m_math(m, 'MULTIPLY', dry, m_math(m, 'SUBTRACT', 1., wet)), m_math(m, 'MULTIPLY', m.ramp(mid, [(.35, .14), (.7, .34)]), wet)), m.p.inputs['Roughness'])
    m.bump(m_math(m, 'ADD', m_math(m, 'MULTIPLY', mid, 1.), m_math(m, 'MULTIPLY', fine, .28)), .55, .012)
    return m
import bmesh
from mathutils import Vector, Matrix
_ico = {}
def ico(n):
    if n not in _ico:
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=n, radius=1); b.verts.ensure_lookup_table()
        _ico[n] = (np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces])); b.free()
    return _ico[n]
stones = []                             # (centre x, y, waterline polygon)
def stone(size, loc, mat, seed, n=5, lump=.16, box_=.75, tilt=(0, 0), yaw=0., flat=None):
    d, f = ico(n)
    p = np.sign(d) * np.abs(d) ** box_; p /= np.abs(p).max()
    p = p * (1 + lump * noise3(d, 1.15, 3, .5, seed)[..., None] + lump * .28 * noise3(d, 4.2, 4, .55, seed + 9)[..., None])
    p = p * np.asarray(size)
    if flat is not None:                # a worn, nearly level top
        z, k = p[:, 2], .035; top = flat + .010 * noise3(p, 5, 4, .55, seed + 3) + .008 * noise3(p, 1.7, 2, .5, seed + 5)
        p[:, 2] = -k * np.log(np.exp(-z / k) + np.exp(-top / k))
    for ax, t in ((0, tilt[0]), (1, tilt[1]), (2, yaw)):
        i, j = [(1, 2), (2, 0), (0, 1)][ax]; c_, s_ = math.cos(t), math.sin(t); p[:, i], p[:, j] = c_ * p[:, i] - s_ * p[:, j], s_ * p[:, i] + c_ * p[:, j]
    p = p + np.asarray(loc)
    o = mesh('stone', [], [], mat); me = o.data
    me.vertices.add(len(p)); me.vertices.foreach_set('co', p.astype('f').ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.astype('i').ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i')); me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.materials.clear(); me.materials.append(mat.m)
    z = p[:, 2]; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = e[(z[e[:, 0]] < 0) & (z[e[:, 1]] >= 0)]
    if len(e) > 8:
        u = (z[e[:, 0]] / (z[e[:, 0]] - z[e[:, 1]]))[:, None]; q = (p[e[:, 0]] * (1 - u) + p[e[:, 1]] * u)[:, :2]; c0 = q.mean(0)
        q = q[np.argsort(np.arctan2(*(q - c0).T))]; stones.append((c0, q))
    return o, p
warm, grey_, dark_, = stone_mat('st1', (.20, .165, .135)), stone_mat('st2', (.155, .15, .15)), stone_mat('st3', (.085, .08, .082))
slab_m = stone_mat('slab', (.215, .185, .16), prints=True)
RX, RY = .76, 3.78                      # the flat rock
TILT = .105                             # it leans towards us, so its top shows
slab, sp = stone((.60, .44, .26), (RX, RY, -.06), slab_m, 21, n=7, lump=.15, box_=.66, tilt=(TILT, .025), yaw=.12, flat=.175)
def place(px, d): return ((px - 800) / F * d, d)       # a spot on the water, by picture column and distance
R = random.Random(9)
for (px, d, sx, sy, sz, zz, mt, yw) in [
        (1492, 4.3, .27, .21, .25, .03, grey_, .4), (1600, 3.6, .22, .2, .15, -.06, dark_, 1.), (962, 4.75, .12, .10, .08, -.025, dark_, .2),
        (1432, 3.32, .085, .07, .06, -.022, warm, .8), (905, 3.95, .075, .06, .045, -.018, grey_, .1), (1395, 3.22, .05, .04, .035, -.014, dark_, .2), (1500, 3.35, .06, .05, .04, -.010, grey_, 1.2),
        (760, 7.1, .30, .22, .17, -.075, grey_, .3), (672, 7.7, .13, .11, .09, -.03, dark_, .9), (842, 6.6, .07, .06, .05, -.018, warm, .4), (700, 6.7, .05, .05, .04, -.012, dark_, .4),
        (1390, 7.6, .28, .22, .19, -.05, dark_, .5), (1318, 8.2, .13, .11, .08, -.02, warm, .1), (1480, 7.0, .10, .08, .07, -.02, grey_, .1), (1545, 8.4, .22, .16, .15, -.04, warm, .7),
        (300, 13.5, .50, .36, .28, -.10, dark_, .2), (415, 14.6, .20, .17, .13, -.04, grey_, .7), (215, 12.6, .13, .11, .09, -.03, dark_, .7), (905, 16.5, .36, .26, .22, -.08, grey_, .5), (968, 17.6, .15, .13, .11, -.03, dark_, 0.),
        (1240, 15., .16, .14, .11, -.03, grey_, 0.), (1495, 17., .5, .36, .28, -.08, grey_, .3), (1418, 18.4, .22, .2, .15, -.04, dark_, .3), (640, 27., .4, .3, .26, -.08, dark_, 0.), (1290, 30., .5, .4, .30, -.08, dark_, .4)]:
    stone((sx, sy, sz), (*place(px, d), zz), mt, R.randrange(999), n=6 if d < 6 else 5, lump=.13, box_=R.uniform(.80, 1.), tilt=(R.uniform(-.2, .2), R.uniform(-.2, .2)), yaw=yw)

# ---- river bed: stones and gravel, darker with depth
bedm = stone_mat('bed', (.15, .125, .09))
def bed_z(x, y): return -.125 - .03 * (y - 3) - .05 * np.sin(x * 1.1 + .6) + .13 * np.exp(-((x - RX) ** 2 + (y - RY) ** 2) / .5)
gx, gy = np.meshgrid(np.linspace(-9, 9, 260), np.concatenate([np.linspace(1.4, 9, 200), np.linspace(9.1, 40, 40)])); gz = bed_z(gx, np.minimum(gy, 12)) + .012 * noise3(np.stack([gx, gy, gx * 0], -1), 2.2, 4)
k = np.arange(gx.size).reshape(gx.shape); fc = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
mesh('bed', np.stack([gx, gy, gz], -1).reshape(-1, 3), fc, bedm)
mesh('bed', [(-300, -5, -.62), (300, -5, -.62), (300, 900, -.62), (-300, 900, -.62)], [(0, 1, 2, 3)], bedm)
protos = []
for i in range(9):
    n_ = len(stones); o, _ = stone((1, R.uniform(.65, .95), R.uniform(.4, .65)), (0, 0, 0), stone_mat('pb%d' % i, R.choice([(.50, .41, .29), (.36, .35, .31), (.66, .60, .49), (.17, .165, .16), (.44, .31, .21)])), 50 + i, n=3, lump=.22, box_=.9); del stones[n_:]
    protos.append(o.data); bpy.data.objects.remove(o)
for i in range(3400):
    y = 1.9 + 7.5 * R.random() ** 1.6; x = R.uniform(-.55, .55) * y; r = R.choice([.018, .024, .03, .04, .055]) * R.uniform(.75, 1.3)
    o = bpy.data.objects.new('p', protos[R.randrange(9)]); s.collection.objects.link(o)
    o.location = (x, y, min(float(bed_z(x, y)) + r * .25, -.028 - r * .6)); o.scale = (r, r, r); o.rotation_euler = (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6.3))

# ---- water
FL = math.radians(-14); UX, UY = math.cos(FL), math.sin(FL); U = .145      # the current: left to right, a little towards us
rows = np.concatenate([np.geomspace(5.2, 90, round(300 / a.grid)), np.arange(90 + a.grid, 545, a.grid)])[::-1]  # pixels below the horizon
cols = np.arange(-860, 860 + a.grid, a.grid * 1.05)
D = (H * F / rows)[:, None].astype('f'); X = (cols[None] * D / F).astype('f'); Y = np.broadcast_to(D, X.shape).astype('f')
G = .008; gx0, gy0 = -9.5, 2.2; img = Image.new('L', (round(19 / G), round(27 / G))); dr = ImageDraw.Draw(img)
for c0, q in stones: dr.polygon([((x - gx0) / G, (y - gy0) / G) for x, y in q], fill=255)
solid = np.asarray(img) > 0; dist = distance_transform_edt(~solid).astype('f') * G - distance_transform_edt(solid).astype('f') * G; dist = gaussian_filter(dist, .8)
ny, nx = np.gradient(gaussian_filter(dist, 2.5), G)
at_ = lambda f, fill=9.: map_coordinates(f, [(Y - gy0) / G, (X - gx0) / G], order=1, mode='constant', cval=fill)
dl = at_(dist); up = np.clip(-(at_(nx, 0.) * UX + at_(ny, 0.) * UY), 0, 1)   # 1 on the upstream side of a stone
# potential flow round the stones: phi runs along the current, psi across it
phi, psi = X * UX + Y * UY, -X * UY + Y * UX; f0, p0 = phi.copy(), psi.copy(); rough_water = np.zeros_like(X); wake = np.zeros_like(X)
for c0, q in stones:
    rad = float(np.sqrt(((q - c0) ** 2).sum(1)).mean()); u = f0 - (c0[0] * UX + c0[1] * UY); v = p0 - (-c0[0] * UY + c0[1] * UX)
    r2 = np.maximum(u * u + v * v, (rad * .8) ** 2); phi += u * rad ** 2 / r2 * .9; psi -= v * rad ** 2 / r2 * .9
    g = np.abs(v) - rad * .75 - .20 * np.maximum(u, 0) + .03 * np.sin(u * 7 + v * 5 + c0[0] * 9); on = sm(u, -rad * .2, rad * 1.2)
    lam = .055 + .05 * rad; L = 6 * rad + .25
    wake += .0016 * min(1.6, rad / .2 + .35) * on * np.exp(-np.maximum(u, 0) / L) * np.exp(-(g / (lam * 1.3)) ** 2) * np.cos(TAU * g / lam)
    rough_water += on * np.exp(-np.maximum(u, 0) / (L * .9)) * (1 - sm(g, -.02, .10))
rough_water = np.clip(rough_water, 0, 1.3)

def bank(parts, seed):
    """Waves grouped by whole turns per loop: height(t) = sum over n of C[n] cos(2 pi n t) + S[n] sin(2 pi n t)."""
    r = np.random.default_rng(seed); C, S, lost = {}, {}, np.zeros(len(rows))
    dx, dy = D[:, 0] / F, D[:, 0] ** 2 / (H * F)            # size of one pixel on the water, across and in depth
    for lo, hi, count, slope, wind, spread in parts:
        for i in range(count):
            lam = lo * (hi / lo) ** ((i + r.random()) / count); kk = TAU / lam; th = wind + r.normal(0, spread)
            kx, ky = kk * math.cos(th), kk * math.sin(th); amp = slope * math.sqrt(2 / count) / kk * r.uniform(.6, 1.35)
            w = .45 * math.sqrt(9.8 * kk + 7.3e-5 * kk ** 3) + U * kx * .9
            n = int(round(w * LOOP / TAU)); wx, wy = kx * UX - ky * UY, kx * UY + ky * UX
            att = np.exp(-.5 * ((wx * dx * .8) ** 2 + (wy * dy * .6) ** 2)); lost += .5 * (amp * kk) ** 2 * (1 - att ** 2)
            ok = att > .02; j = np.argmax(~ok[::-1]) if (~ok).any() else 0
            A = (kx * phi + ky * psi + r.uniform(0, TAU)).astype('f'); g = (amp * att).astype('f')[:, None]
            C[n] = C.get(n, 0) + g * np.cos(A); S[n] = S.get(n, 0) + g * np.sin(A)
    return C, S, lost
swell = bank([(.35, 1.5, 34, .014, .5, 1.1), (.12, .35, 60, .034, .2, 1.0)], 3)
rip = bank([(.045, .12, 90, .055, -.15, .85), (.018, .045, 70, .040, 0., 1.0)], 4)
patch = bank([(.5, 1.1, 14, 1., math.pi / 2, .30)], 6)                    # streaks along the current: where ripples live
pk = {n: patch[0][n] for n in patch[0]}, {n: patch[1][n] for n in patch[1]}
pn = math.sqrt(sum(float((c ** 2 + pk[1][n] ** 2).mean()) / 2 for n, c in pk[0].items()))
def total(b, t): return sum(c * math.cos(TAU * n * t) + b[1][n] * math.sin(TAU * n * t) for n, c in b[0].items())
wob = noise3(np.stack([X, Y, X * 0], -1), 1.9, 2, seed=5).astype('f')
near = np.exp(-np.maximum(dl, 0) / .20) * sm(up, .05, .8)
# far off, a pixel spans many waves: keep their slopes as normals, sampled where each row falls, for real glitter
missing = np.sqrt(swell[2] + rip[2] * .6); far = missing > .012; nf = np.nonzero(far)[0].max() + 1
def slopes(count, seed):
    r = np.random.default_rng(seed); out = {}
    for i in range(count):
        lam = .07 * 9 ** ((i + r.random()) / count); kk = TAU / lam; th = r.normal(-.9, .75); wx, wy = kk * math.cos(th), kk * math.sin(th)
        n = int(round(.36 * math.sqrt(9.8 * kk) * LOOP / TAU)); att = np.exp(-.5 * (wx * D[:nf, 0] / F * 1.1) ** 2)[:, None]
        A = (wx * X[:nf] + wy * Y[:nf] + r.uniform(0, TAU)).astype('f'); g = (math.sqrt(2 / count) * r.uniform(.6, 1.35) * att * missing[:nf, None]).astype('f')
        c_, s_ = g * np.cos(A), g * np.sin(A); o = out.setdefault(n, [0, 0, 0, 0])
        o[0] += c_ * math.cos(th); o[1] += s_ * math.cos(th); o[2] += c_ * math.sin(th); o[3] += s_ * math.sin(th)
    return out
fine = slopes(110, 8)
Q = {}
def height(t):
    q = .30 + .95 * sm(total(pk, t) / pn, -.9, 1.1)
    q = np.clip(q * (1 - .55 * np.exp(-np.maximum(dl, 0) / .06) * up) + .65 * rough_water, 0, 1.6); Q['q'] = q
    ph = .55 * np.sin(TAU * t + wob * 6) + .35 * np.sin(2 * TAU * t + wob * 11)
    bow = .0017 * near * np.cos(TAU * np.maximum(dl, 0) / (.030 + .05 * np.maximum(dl, 0)) + ph)
    return total(swell, t) + total(rip, t) * q + bow + wake * (1 + .25 * np.sin(TAU * t + wob * 9)) + .0045 * np.exp(-np.maximum(dl, 0) / .006)

w = Mat('water', (1, 1, 1), .02, Transmission_Weight=1, IOR=1.333)
at = w.node('ShaderNodeAttribute', attribute_name='rough'); w.link(at.outputs['Fac'], w.p.inputs['Roughness'])
lp = w.node('ShaderNodeLightPath'); tr = w.node('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.62, .66, .62, 1)
em = w.node('ShaderNodeEmission'); em.inputs[0].default_value = (.62, .44, .36, 1)
hz = w.node('ShaderNodeAttribute', attribute_name='haze'); m1 = w.node('ShaderNodeMixShader'); w.link(hz.outputs['Fac'], m1.inputs[0]); w.link(w.p.outputs[0], m1.inputs[1]); w.link(em.outputs[0], m1.inputs[2])
m2 = w.node('ShaderNodeMixShader'); w.link(lp.outputs['Is Shadow Ray'], m2.inputs[0]); w.link(m1.outputs[0], m2.inputs[1]); w.link(tr.outputs[0], m2.inputs[2]); w.link(m2.outputs[0], w.out.inputs['Surface'])
k = np.arange(X.size).reshape(X.shape); fc = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4).astype('i')
wo = mesh('water', [], [], w); me = wo.data
co = np.stack([X, Y, X * 0], -1).astype('f')
me.vertices.add(X.size); me.vertices.foreach_set('co', co.ravel()); me.loops.add(fc.size); me.loops.foreach_set('vertex_index', fc.ravel())
me.polygons.add(len(fc)); me.polygons.foreach_set('loop_start', np.arange(0, fc.size, 4, dtype='i')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(fc), bool))
if not me.materials: me.materials.append(w.m)
sig = np.sqrt(swell[2] + rip[2] * .6); ro = np.clip(np.sqrt((.20 + .9 * sm(np.log(D[:, 0]), 2.6, 4.6)) * sig), .05, .42)     # slopes too small to model become roughness
me.attributes.new('rough', 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(ro[:, None], X.shape).astype('f').ravel())
hz_ = (1 - np.exp(-np.maximum(D - 12, 0) / 170)) * .85
me.attributes.new('haze', 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(hz_, X.shape).astype('f').ravel())
nor_ = me.attributes.new('nor', 'FLOAT_VECTOR', 'POINT'); na = w.node('ShaderNodeAttribute', attribute_name='nor'); w.link(na.outputs['Vector'], w.p.inputs['Normal'])
import time; T0 = time.time(); print('setup', round(time.process_time(), 1), flush=True)
def pose(t):
    h = height(t); co[..., 2] = h; me.vertices.foreach_set('co', co.ravel()); me.update()
    hv, hu = np.gradient(h); gx_ = hu / (D / F * (cols[1] - cols[0])); gy_ = (hv - gx_ * np.gradient(X, axis=0)) / np.gradient(D[:, 0])[:, None]
    q = np.clip(.62 + .75 * noise3(np.stack([X[:nf] * .16, np.log(Y[:nf]) * 4.2, X[:nf] * 0 + .16 * math.sin(TAU * t)], -1), 1., 4, .55, seed=2), .12, 1.5)
    gx_[:nf] += q * sum(o[0] * math.cos(TAU * n * t) + o[1] * math.sin(TAU * n * t) for n, o in fine.items()); gy_[:nf] += q * sum(o[2] * math.cos(TAU * n * t) + o[3] * math.sin(TAU * n * t) for n, o in fine.items())
    N_ = np.stack([-gx_, -gy_, np.ones_like(gx_)], -1); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True); nor_.data.foreach_set('vector', N_.astype('f').ravel())

# ---- what was left on the rock
bpy.context.view_layer.update()
def top(x, y):
    hit, loc, nor, _ = slab.ray_cast((x, y, 2), (0, 0, -1)); return loc.z if hit else 0.
leather = Mat('leather', rough=.55); c = leather.coords()
leather.link(leather.ramp(leather.noise(c, 26, 6, .65), [(.3, (.10, .052, .028)), (.55, (.19, .105, .058)), (.75, (.27, .165, .10))]), leather.p.inputs['Base Color'])
leather.link(leather.ramp(leather.noise(c, 40, 4), [(.3, .42), (.7, .68)]), leather.p.inputs['Roughness']); leather.bump(leather.noise(c, 240, 5, .65), .3, .0012)
sole_m = Mat('sole', rough=.6); c = sole_m.coords(); ft = sole_m.node('ShaderNodeAttribute', attribute_name='foot')
sole_m.link(m_mix(sole_m, ft.outputs['Fac'], sole_m.ramp(sole_m.noise(c, 30, 6, .6), [(.3, (.17, .10, .058)), (.7, (.30, .19, .115))]), (.050, .028, .017)), sole_m.p.inputs['Base Color']); sole_m.bump(sole_m.noise(c, 200, 5), .3, .001)
def ribbon(pts, width, thick, mat, across, n=60):
    """A leather strap: a rounded band swept along a smooth line; `across` is the direction of its width at each point."""
    from scipy.interpolate import splprep, splev
    P = np.array(pts, float); tck, _ = splprep(P.T, s=0, k=min(3, len(P) - 1)); u = np.linspace(0, 1, n); C = np.array(splev(u, tck)).T; T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True)
    A_ = np.array(across, float); A_ = np.stack([np.interp(u, np.linspace(0, 1, len(A_)), A_[:, i]) for i in range(3)], -1); A_ -= (A_ * T_).sum(1, keepdims=True) * T_; A_ /= np.linalg.norm(A_, axis=1, keepdims=True); N = np.cross(T_, A_)
    ring = [(math.copysign(abs(math.cos(q)) ** .35, math.cos(q)) * width / 2, math.copysign(abs(math.sin(q)) ** .7, math.sin(q)) * thick / 2) for q in np.linspace(0, TAU, 17)[:-1]]
    v = [C[i] + A_[i] * p + N[i] * q for i in range(n) for p, q in ring]; m_ = len(ring)
    f = [(i * m_ + j, i * m_ + (j + 1) % m_, (i + 1) * m_ + (j + 1) % m_, (i + 1) * m_ + j) for i in range(n - 1) for j in range(m_)] + [tuple(range(m_)), tuple(range((n - 1) * m_, n * m_))]
    return mesh('strap', v, f, mat)
def sandal(side, loc, yaw, slump):
    e = bpy.data.objects.new('sandal', None); s.collection.objects.link(e); L = .268
    xs = np.array([0, .03, .12, .30, .48, .66, .80, .90, .97, 1.]); hi = np.array([.0, .016, .029, .030, .031, .040, .042, .034, .019, 0.]); lo = -np.array([.0, .016, .029, .028, .026, .036, .041, .037, .024, 0.])
    u = (1 - np.cos(np.linspace(0, math.pi, 70))) / 2; from scipy.interpolate import PchipInterpolator as PI
    hi, lo = PI(xs, hi)(u) * side, PI(xs, lo)(u) * side; mm = 24; v, ff, foot = [], [], []
    bend = lambda x: .010 * sm(x, .72, 1.05) ** 1.2 + .004 * np.exp(-((x - .42) / .16) ** 2)
    for lay, (th, ins) in enumerate([(.0135, .0008), (.0125, 0), (.0008, 0), (0, .0012)]):
        for i, x in enumerate(u):
            for j in range(mm + 1):
                q = j / mm; y = lo[i] * (1 - q) + hi[i] * q; y *= 1 - ins / .035; press = math.exp(-((x - .13) / .10) ** 2 - ((q - .5) / .28) ** 2) + math.exp(-((x - .73) / .12) ** 2 - ((q - .5) / .30) ** 2)
                z = th + bend(x) - (.0022 * press if lay == 0 else 0); v.append((x * L, y, z)); foot.append(min(1, press * .8) if lay == 0 else 0)
    nrow = mm + 1; nl = len(u) * nrow
    for lay in (0, 3):
        for i in range(len(u) - 1):
            for j in range(mm): k_ = lay * nl + i * nrow + j; ff.append((k_, k_ + nrow, k_ + nrow + 1, k_ + 1) if lay == 0 else (k_, k_ + 1, k_ + nrow + 1, k_ + nrow))
    for lay in range(3):
        for i in range(len(u) - 1):
            for j in (0, mm): k_ = lay * nl + i * nrow + j; ff.append((k_, k_ + nrow, k_ + nrow + nl, k_ + nl))
    o = mesh('sole', v, ff, sole_m); o.parent = e; o.data.attributes.new('foot', 'FLOAT', 'POINT').data.foreach_set('value', np.array(foot, 'f')); o.data.set_sharp_from_angle(angle=math.radians(50))
    z0 = .012; h = 1 - slump; sd = side; X_ = (1, 0, 0)
    def st(pts, w_, across): r_ = ribbon([(x, y * sd, z) for x, y, z in pts], w_, .0026, leather, across); r_.parent = e
    st([(.178, -.040, .004), (.176, -.044, .020), (.170, -.026, .046 * h + .004), (.166, .004, .055 * h + .004), (.168, .030, .042 * h + .004), (.174, .043, .018), (.176, .039, .004)], .021, [X_] * 3)      # over the toes
    st([(.226, .010 , z0), (.222, .009, .026), (.200, .007, .047 * h), (.166, .004, .061 * h + .003), (.128, .002, .080 * h), (.104, .0, .093 * h)], .0085, [(0, 1, 0)] * 3)                               # between the toes, up the instep
    st([(.070, -.030, .004), (.072, -.036, .024), (.084, -.034, .058 * h), (.103, -.012, .092 * h), (.105, .010, .094 * h), (.088, .034, .060 * h), (.074, .036, .024), (.072, .031, .004)], .013, [X_, (1, 0, .2), (.7, 0, .7), (1, 0, .2), X_])   # ankle
    st([(.078, -.036, .040 * h), (.045, -.036, .056 * h), (.008, -.020, .066 * h), (-.002, .0, .067 * h), (.008, .020, .065 * h), (.045, .036, .055 * h), (.078, .036, .042 * h)], .014, [(0, 0, 1)] * 3)     # heel
    st([(.105, .008, .094 * h), (.122, .026, .085 * h), (.140, .050, .040), (.150, .066, .006), (.176, .078, .003)], .006, [(1, 0, 0), (1, 0, 0), (1, 0, 0), (0, 1, 0)])                                          # loose tie
    ax = Vector((math.cos(yaw), math.sin(yaw), 0)); q = [top(loc[0] + ax.x * d_, loc[1] + ax.y * d_) for d_ in (.03, .25)]; sd_ = Vector((-ax.y, ax.x, 0)); mid_ = Vector((loc[0], loc[1], 0)) + ax * .14
    zl, zr = (top(*(mid_ + sd_ * d_)[:2]) for d_ in (.035, -.035)); X3 = (ax * .22 + Vector((0, 0, q[1] - q[0]))).normalized(); Y3 = (sd_ * .07 + Vector((0, 0, zl - zr))).normalized(); Z3 = X3.cross(Y3).normalized(); Y3 = Z3.cross(X3)
    e.scale = (1.08,) * 3; e.rotation_euler = Matrix((X3, Y3, Z3)).transposed().to_euler(); e.location = (loc[0], loc[1], q[0] - .03 * X3.z + .0015)
    return e
sandal(1, (RX + .02, RY - .02), math.radians(200), .04)
sandal(-1, (RX + .19, RY - .17), math.radians(222), .16)

staff_m = Mat('staff', rough=.6); c = staff_m.coords(scale=(1, 1, .06))
staff_m.link(staff_m.ramp(staff_m.noise(c, 90, 6, .65, .4), [(.3, (.075, .048, .030)), (.55, (.20, .135, .085)), (.75, (.31, .225, .15))]), staff_m.p.inputs['Base Color']); staff_m.bump(staff_m.noise(c, 130, 5), .5, .002)
zb = top(RX - .28, RY + .20) + .013; bo = min((o for o in s.objects if o.name.startswith('stone')), key=lambda o: np.hypot(o.data.vertices[0].co.x - 1.49, o.data.vertices[0].co.y - 4.3))
za = bo.ray_cast((1.44, 4.17, 2), (0, 0, -1))[1].z + .014; A_ = np.array([1.44, 4.17, za]); B_ = np.array([RX - .28, RY + .20, zb]); d_ = B_ - A_; A_, B_ = A_ - d_ * .10, B_ + d_ * .36
L = float(np.linalg.norm(B_ - A_)); prof = [(1e-5, 0), (.009, .001), (.0115, .006)] + [(.012 + .003 * i / 60, .006 + (L - .012) * i / 60) for i in range(1, 60)] + [(.013, L - .003), (1e-5, L)]
def knot(th, r_, z):
    k_ = 1 + .05 * math.sin(z * 17 + th) + .03 * math.sin(z * 41 + 2 * th) + sum(.22 * math.exp(-((z - q) / .012) ** 2) * max(0, math.cos(th - w_)) for q, w_ in ((.27, 1.), (.62, 4.), (.95, 2.4), (1.2, 5.)))
    return r_ * k_, z
st_ = lathe('staff', prof, staff_m, 28, warp=knot)
co_ = np.array([v.co[:] for v in st_.data.vertices]); co_[:, 0] += .010 * np.sin(co_[:, 2] * 4.1) + .004 * np.sin(co_[:, 2] * 11); co_[:, 1] += .008 * np.sin(co_[:, 2] * 3.1 + 1); st_.data.vertices.foreach_set('co', co_.astype('f').ravel())
from mathutils import Vector
st_.location = A_; st_.rotation_euler = Vector(B_ - A_).to_track_quat('Z', 'X').to_euler()

# wet footprints, painted on the rock: heel, outer edge, ball and toes
wet = np.zeros(len(sp))
def foot(x, y, ang, side):
    d = sp[:, :2] - (x, y); u_, v_ = d[:, 0] * math.cos(ang) + d[:, 1] * math.sin(ang), (-d[:, 0] * math.sin(ang) + d[:, 1] * math.cos(ang)) * side
    b = lambda cx, cy, rx, ry: np.clip(1.5 - np.sqrt(((u_ - cx) / rx) ** 2 + ((v_ - cy) / ry) ** 2), 0, 1)
    parts = [b(-.085, 0, .034, .026), b(-.03, .014, .06, .016), b(.045, .002, .034, .038)] + [b(.092 + dx, dy, r_, r_ * .85) for dx, dy, r_ in ((.006, -.024, .014), (.010, -.004, .010), (.004, .011, .009), (-.006, .024, .008), (-.018, .034, .007))]
    global wet; wet = np.maximum(wet, np.max(parts, 0) * (sp[:, 2] > .05))
foot(RX - .35, RY + .015, math.radians(192), 1); foot(RX - .37, RY - .125, math.radians(199), -1)
slab.data.attributes.new('wet', 'FLOAT', 'POINT').data.foreach_set('value', wet.astype('f'))

pitch = math.atan((350 - HOR) / F)
camera((0, 0, H), (0, math.cos(pitch), H - math.sin(pitch)), lens=LENS, fstop=7.1, focus=(RX, RY - .1, .15))

sunk = bpy.data.collections.new('sunk')          # low sun hardly reaches the bed
for o in s.objects:
    if o.type == 'MESH': (glit if o == wo else sunk if o.name.split('.')[0] in ('bed', 'p') else solid_).objects.link(o)
if a.mask:
    def flat(v):
        m = bpy.data.materials.new('f'); m.use_nodes = True; t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (v, v, v, 1); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); return m
    W_, B__ = flat(1), flat(0); s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.cycles.use_denoising = False
    for l in bg.inputs[0].links: wt.links.remove(l)
    bg.inputs[0].default_value = (1, 1, 1, 1)
    for o in s.objects:
        if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(B__ if o == wo else W_)
if a.part or a.crop:
    x0, x1, y0, y1 = map(float, (a.part or a.crop).split(','))
    q = s.render; q.use_border = q.use_crop_to_border = True
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
if a.frames:
    lo, hi, n = map(int, a.frames.split(':'))
    for i in range(lo, hi):
        u0 = time.time(); pose(i / n); u1 = time.time(); render(a.out % i); print('frame', i, 'pose %.1f render %.1f' % (u1 - u0, time.time() - u1), flush=True)
else:
    pose(a.t); render(a.out)
