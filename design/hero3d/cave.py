"""Plato's cave: firelight on a rough limestone wall, the shadows of carried things, prisoners' heads in front.

python cave.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1]   a full render, real cut-outs before the fire
python cave.py DIR --passes [--w 1600] [--spp 128]                                               the light passes cave_post.py needs
"""
import argparse, math, os, random
import numpy as np
import bpy
from scipy.ndimage import gaussian_filter, zoom, map_coordinates
from scipy.spatial import cKDTree
from kit import *
import cave_post as P

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--passes', action='store_true'); ap.add_argument('--clay', action='store_true')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces = 4, 3, 2, 0
rng = np.random.default_rng(11)

# ------------------------------------------------------------------ the wall: a displaced grid, 1.3 million points
DX = .0055 if a.w > 1000 else .0075
xs, zs = np.arange(-4.5, 4.7, DX), np.arange(-.7, 3.9, DX)
X, Z = np.meshgrid(xs, zs); SH = X.shape


def noise(lx, lz, seed):
    """Smooth value noise with features lx by lz metres, about -1..1."""
    r = np.random.default_rng(seed); nx, nz = int(9.2 / lx) + 5, int(4.6 / lz) + 5
    g = r.normal(0, .6, (nz, nx))
    return map_coordinates(g, [(Z + .7) / lz + 1.3, (X + 4.5) / lx + 1.3], order=3, mode='nearest')


def fbm(lx, lz, seed, octaves=5, gain=.5):
    return sum(noise(lx / 2 ** i, lz / 2 ** i, seed + i) * gain ** i for i in range(octaves))


def facets(size, tilt, seed, sx=1.0, up=True, warp=.25, k=6, sharp=1.0):
    """Broken rock: each seed point owns a tilted plane; the outermost (or innermost) of the nearest ones wins."""
    r = np.random.default_rng(seed)
    qx = X / sx + warp * size * fbm(size * 1.4, size * 1.4, seed + 50, 3); qz = Z + warp * size * fbm(size * 1.4, size * 1.4, seed + 60, 3)
    n = int(12 / sx * 7 / size ** 2)
    c = np.stack([r.uniform(-6 / sx, 6 / sx, n), r.uniform(-2, 5, n)], 1)
    g = r.normal(0, tilt, (n, 2)); off = r.normal(0, tilt * size * .35, n)
    d, i = cKDTree(c).query(np.stack([qx.ravel(), qz.ravel()], 1).astype('f'), k=k, workers=4)
    dx, dz = qx.ravel()[:, None] - c[i, 0], qz.ravel()[:, None] - c[i, 1]
    h = off[i] + g[i, 0] * dx + g[i, 1] * dz
    h = (h - sharp * tilt * d * d / size * 1.6).max(1) if up else (h + sharp * tilt * d * d / size * 1.6).min(1)
    return h.reshape(SH)


ss = lambda x, lo, hi: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
wob = fbm(1.6, .8, 100, 4)
flow = ss(fbm(1.5, 2.5, 120, 3) + 1.0 * np.exp(-((X - 3.25) / .40) ** 2) + .8 * np.exp(-((X + .75) / .45) ** 2) - .75 * np.exp(-((X - 1.7) / 1.1) ** 2), .45, .95)   # where flowstone covers the rock
edge_ = ss(np.abs(X - .9), 2.3, 3.6)                                       # calmer where the shadows must read
H = (.05 + .12 * edge_) * fbm(2.6, 1.7, 1, 3) + (.025 + .06 * edge_) * noise(1.1, .8, 9)
spot = np.exp(-((X - 1.82) / .30) ** 2 - ((Z - 1.34) / .16) ** 2) + np.exp(-((X - 1.18) / .22) ** 2 - ((Z - 1.70) / .16) ** 2)   # two deep notches, filled below
calm0 = np.exp(-((X - 1.5) / 1.2) ** 2 - ((Z - 1.6) / .6) ** 2)
H += (.22 + .5 * edge_) * facets(1.15, .26, 21, 1.35) + (.44 - .14 * calm0) * facets(.46, .24, 22, 1.5) * (1 - .6 * flow)
# strata: beds of unequal thickness, some standing proud, dipping gently to the right
bed = Z + .10 * X + .07 * wob
edges = np.cumsum(rng.uniform(.10, .46, 40)) - 2.6; depth = rng.normal(0, .019, 41)
j = np.searchsorted(edges, bed); j = np.clip(j, 1, 39); near = np.minimum(bed - edges[j - 1], edges[j] - bed)
lay = depth[j] + (depth[np.where(bed - edges[j - 1] < edges[j] - bed, j - 1, np.minimum(j + 1, 40))] - depth[j]) * .5 * (1 - ss(near, 0, .035))
seam = np.exp(-(near / .010) ** 2) * ss(noise(.6, .4, 130), -.2, .5)
calm = np.exp(-((X - 1.5) / 1.15) ** 2 - ((Z - 1.55) / .55) ** 2)
H += (lay - .035 * seam) * (1 - .8 * flow) * (1 - .62 * calm)
rough = (1 - .85 * flow)
H += rough * (.9 * facets(.17, .26, 23, 1.4, up=False, k=5) + .5 * facets(.070, .30, 24, 1.3, up=False, k=5) * ss(noise(.8, .6, 140), -.6, .5))
# cracks
def crack(size, seed, width, warp=.5):
    r = np.random.default_rng(seed); n = int(70 / size ** 2)
    c = np.stack([r.uniform(-6, 6, n), r.uniform(-2, 5, n)], 1)
    q = np.stack([X + warp * size * fbm(size, size, seed + 1, 5, .6), .75 * Z + warp * size * fbm(size, size, seed + 9, 5, .6)], -1).reshape(-1, 2)
    d, _ = cKDTree(c).query(q, k=2, workers=4)
    return np.exp(-((d[:, 1] - d[:, 0]).reshape(SH) / width) ** 2)
cr = crack(1.5, 33, .010, .30) * ss(noise(.8, .8, 150), -.05, .4) * (.4 + .6 * ss(noise(.16, .16, 152), -.4, .3)) + .5 * crack(.42, 41, .008, .16) * ss(noise(.7, .7, 151), .35, .8)
H -= .045 * cr * (1 - .7 * flow)
# flowstone: rounded draperies running down
rx = X + .05 * fbm(.7, 1.6, 160, 3)
ribs = np.abs(np.sin(rx * 13 + 4.5 * noise(.45, 2.2, 161))) ** .7 * .7 + np.abs(np.sin(rx * 31 + 5 * noise(.3, 1.6, 162))) ** .8 * .16 * ss(noise(.4, .7, 165), -.4, .6)
H += flow * (.045 * ribs + .05 + .035 * noise(.35, .28, 163) + .010 * noise(.07, .05, 164))
H += rough * (.0100 * fbm(.10, .08, 170, 4, .7) - .010 * ss(fbm(.055, .045, 180, 2), .45, 1.1))
H += .0028 * fbm(.030, .030, 190, 2) * (1 - .6 * flow)
small = lambda q, sg: gaussian_filter(q, sg / DX)
H += np.minimum(spot, 1) * .9 * (small(H, .11) - small(H, .012))
# roof coming forward, foot of the wall too
H += .75 * ss(Z + .10 * wob, 2.35, 4.3) ** 1.3 + .25 * (1 - ss(Z, -.6, .9))

cav = np.clip((small(H, .035) - H) / .012, -1, 1) * .6 + np.clip((small(H, .16) - H) / .05, -1, 1) * .4   # hollows +, edges -
drip = ss(fbm(.16, 2.2, 200, 4, .6) + .5 * noise(1.2, 1.5, 210) + .35 * flow, .35, 1.25)                    # dark mineral streaks
wet = ss(fbm(.30, 1.3, 220, 4, .55) + .5 * noise(1.5, 1.2, 230) + .7 * flow, .15, .95)
pale = ss(fbm(.8, .6, 240, 5, .6) + .5 * flow, .1, 1.2)

rock = Mat('rock', rough=.8, Specular_IOR_Level=.5)
def attr(name):
    n = rock.node('ShaderNodeAttribute', attribute_name=name); return n.outputs['Fac']
def mixc(f, c0, c1, kind='MIX'):
    m = rock.node('ShaderNodeMix', data_type='RGBA', blend_type=kind)
    for q, k in ((f, 0), (c0, 6), (c1, 7)):
        if hasattr(q, 'links'): rock.link(q, m.inputs[k])
        else: m.inputs[k].default_value = q if k == 0 else (*q, 1)
    return m.outputs[2]
co = rock.coords()
grit = rock.noise(co, 55, 8, .7); blot = rock.noise(co, 5, 8, .65)
col = rock.ramp(blot, [(.30, (.17, .125, .085)), (.5, (.31, .245, .175)), (.72, (.42, .345, .26))])
col = mixc(attr('pale'), col, (.56, .48, .38))
col = mixc(rock.ramp(grit, [(.35, .62), (.60, 0.)]), col, (.10, .07, .045))
col = mixc(attr('stain'), col, (.060, .042, .030))
col = mixc(attr('cav'), col, (.050, .034, .024))
col = mixc(1.0, col, rock.ramp(attr('wet'), [(0, 1.), (1, .62)]), 'MULTIPLY')
rock.link(col, rock.p.inputs['Base Color'])
rr = mixc(attr('wet'), rock.ramp(grit, [(.3, .92), (.7, .68)]), rock.ramp(rock.noise(co, 24, 6, .7), [(.35, .16), (.65, .42)]))
rock.link(rr, rock.p.inputs['Roughness'])
fine = rock.noise(co, 130, 7, .72)
rock.bump(fine, .8, .008)
wetn = rock.noise(co, 60, 6, .65)                    # a film of water: smoother than the rock under it
cw = rock.node('ShaderNodeMath', operation='MULTIPLY'); rock.link(attr('wet'), cw.inputs[0]); cw.inputs[1].default_value = .55
rock.link(cw.outputs[0], rock.p.inputs['Coat Weight']); rock.set('Coat Roughness', .13)
wb = rock.node('ShaderNodeBump'); wb.inputs['Strength'].default_value = .6; wb.inputs['Distance'].default_value = .008
rock.link(wetn, wb.inputs['Height']); rock.link(wb.outputs[0], rock.p.inputs['Coat Normal'])


def grid_mesh(name, V, mat):
    nz, nx = SH; me = bpy.data.meshes.new(name); i = np.arange(nz * nx, dtype='i').reshape(nz, nx)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1)
    me.vertices.add(nz * nx); me.vertices.foreach_set('co', V.astype('f').ravel()); n = len(f) // 4
    me.loops.add(n * 4); me.loops.foreach_set('vertex_index', f); me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(n, dtype='i') * 4); me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.update(); me.validate(); me.materials.append(mat.m)
    ob = bpy.data.objects.new(name, me); s.collection.objects.link(ob); return ob
wall = grid_mesh('wall', np.stack([X, -H, Z], -1), rock)
for k, v in dict(cav=np.clip(cav, 0, 1) * .8, stain=drip * .72, wet=wet, pale=pale * .75).items():
    wall.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f').ravel())
surf = lambda x, z: -map_coordinates(H, [[(z + .7) / DX], [(x + 4.5) / DX]], order=1)[0]
print('wall relief', H.min(), H.max(), H.std())

# ------------------------------------------------------------------ before the fire: the parapet and the things carried behind it
black = Mat('black', (.02, .015, .01), .9)
RR = random.Random(3)
def flat(polys, y, thick):
    """Cut-outs: outlines in x, z made into plates."""
    obs = []
    for p in polys:
        n = len(p); v = [(x, y - thick / 2, z) for x, z in p] + [(x, y + thick / 2, z) for x, z in p]
        obs.append(mesh('cut', v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], black, smooth=False))
    return obs
# parapet: the edge it throws on the wall, higher on the left, uneven like a dry-stone wall
px = np.linspace(-6, 7, 260)
edge = .86 + .045 * np.maximum(0, 1.0 - px) ** 1.3 + .035 * np.interp(px, np.linspace(-6, 7, 34), rng.normal(0, 1, 34)) + .012 * np.interp(px, np.linspace(-6, 7, 120), rng.normal(0, 1, 120))
gx, gz = P.to_plane(px, edge)
par = flat([np.vstack([np.stack([gx, gz], 1), [(gx[-1], -3), (gx[0], -3)]])], P.PLANE, .04)
cuts = {}
for polys, name, x, z, tilt, size in P.train(0):
    e = bpy.data.objects.new(name, None); s.collection.objects.link(e); cuts[name] = e
    for o in flat(polys, 0, .01): o.parent = e; par.append(o)
for o in par:
    o.visible_camera = o.visible_glossy = o.visible_diffuse = False
par0 = par[0]

# ------------------------------------------------------------------ things in front of the wall
def vnoise(p, scale, seed):
    """Smooth 3D noise at points p."""
    g = np.random.default_rng(seed).normal(0, .6, (24, 24, 24))
    return map_coordinates(g, ((np.asarray(p) / scale + seed * 1.7) % 24).T, order=1, mode='grid-wrap')


crowd = bpy.data.collections.new('crowd'); s.collection.children.link(crowd)
skin = Mat('skin', (.11, .062, .040), .5)
hairm = Mat('hair', (.030, .018, .012), .42)
clothm = [Mat('cloth', c, .9, Sheen_Weight=.3) for c in ((.12, .085, .055), (.085, .055, .042), (.10, .085, .068))]
iron = Mat('iron', (.10, .085, .075), .42, Metallic=.9)


def blob(name, parts, mat, res=.011):
    """Fuse soft ellipsoids (x, y, z, a, b, c) into one skin."""
    mb = bpy.data.metaballs.new(name); mb.resolution = mb.render_resolution = res; mb.threshold = .6
    for x, y, z, a_, b_, c_ in parts:
        e = mb.elements.new(type='ELLIPSOID'); e.co = (x, y, z); e.radius = 1 / .575; e.stiffness = 2; e.size_x, e.size_y, e.size_z = a_, b_, c_
    tmp = bpy.data.objects.new(name + 'mb', mb); s.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    ob = bpy.data.objects.new(name, me); crowd.objects.link(ob); me.materials.clear(); me.materials.append(mat.m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return ob


def push(ob, fn):
    me = ob.data; n = len(me.vertices); v, nn = np.empty(n * 3, 'f'), np.empty(n * 3, 'f')
    me.vertices.foreach_get('co', v); me.vertex_normals.foreach_get('vector', nn); v, nn = v.reshape(-1, 3), nn.reshape(-1, 3)
    me.vertices.foreach_set('co', (v + nn * fn(v)[:, None]).astype('f').ravel()); me.update()
    return v, nn


def prisoner(loc, yaw, nod, lean, k, long=False, shawl=0, size=1.0):
    root = bpy.data.objects.new('p', None); crowd.objects.link(root); root.location = loc; root.rotation_euler = (0, lean, yaw); root.scale = (size,) * 3
    S = -1 if k % 2 else 1
    body = blob('body', [(0, 0, .08, .25, .20, .20), (0, .02, .30, .185, .125, .26), (0, .035, .475, .185, .105, .12), (-.165, .05, .50, .085, .085, .075), (.165, .05, .485, .085, .085, .075),
                         (-.215, .08, .34, .065, .075, .17), (.215, .08, .33, .065, .075, .17), (0, .045, .57, .075, .07, .07)]
                + ([(S * .09, -.005, .52, .13, .085, .075), (S * .02, -.03, .42, .15, .09, .14)] if shawl else []), clothm[k % 3])
    d_ = np.array([.75 * S, .1, 1.0])
    push(body, lambda v: .017 * np.sin(v @ d_ * 55 + 5 * vnoise(v, .13, k + 1)) * np.clip(.4 + vnoise(v, .16, k + 5), 0, 1.2) + .012 * vnoise(v, .09, k + 9))
    neck = blob('neck', [(0, .045, .60, .056, .060, .10)], skin)
    head = bpy.data.objects.new('h', None); crowd.objects.link(head); head.parent = root; head.location = (0, .045, .64); head.rotation_euler = nod
    skull = blob('skull', [(0, .045, .115, .074, .092, .105), (0, .075, .05, .055, .06, .06), (-.078, .035, .105, .012, .02, .032), (.078, .035, .105, .012, .02, .032)], skin, .009)
    H_ = [(0, .025, .150, .086, .096, .088), (0, -.018, .10, .080, .062, .085)] + ([(0, -.045, .02, .078, .045, .09), (.01, -.06, -.07, .062, .035, .08)] if long else [(0, -.02, .045, .060, .045, .05)])
    hair = blob('hair', H_, hairm, .009)
    v, nn = push(hair, lambda v: .010 * vnoise(v * (1, 1, .45), .022, k + 20) + .012 * vnoise(v, .05, k + 21))
    # loose strands
    q = np.random.default_rng(k + 40); cu = bpy.data.curves.new('strands', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0007; cu.bevel_resolution = 0
    for i_ in q.integers(0, len(v), 2600):
        L = q.uniform(.02, .055); p0 = v[i_]; d0 = nn[i_] * .55 + (0, 0, -.75) + q.normal(0, .38, 3); c1 = q.normal(0, .5, 3)
        sp = cu.splines.new('POLY'); sp.points.add(4)
        for j_ in range(5):
            u = j_ / 4; p_ = p0 + d0 * L * u + (c1 + (0, 0, -.5)) * L * u * u * .6
            sp.points[j_].co = (*p_, 1); sp.points[j_].radius = 1 - .7 * u
    st_ = bpy.data.objects.new('strands', cu); cu.materials.append(hairm.m); crowd.objects.link(st_)
    for o in (skull, hair, st_): o.parent = head
    for o in (body, neck): o.parent = root
    # iron collar, and a chain down the back
    def ring(R_, r_, M, sx=1.0):
        v_, f_ = [], []
        for i_ in range(28):
            for j_ in range(10):
                a1, b1 = 2 * math.pi * i_ / 28, 2 * math.pi * j_ / 10
                v_.append(((R_ + r_ * math.cos(b1)) * math.cos(a1) * sx, (R_ + r_ * math.cos(b1)) * math.sin(a1), r_ * math.sin(b1)))
                f_.append((i_ * 10 + j_, ((i_ + 1) % 28) * 10 + j_, ((i_ + 1) % 28) * 10 + (j_ + 1) % 10, i_ * 10 + (j_ + 1) % 10))
        o = mesh('ring', v_, f_, iron); s.collection.objects.unlink(o); crowd.objects.link(o); o.parent = root; o.location, o.rotation_euler = M; return o
    if not long:
        ring(.078, .010, ((0, .045, .625), (.25, 0, 0)))
        for i_ in range(13):
            ring(.014, .0042, ((.004 * math.sin(i_ * 1.3), -.045 - .085 * min(1, i_ / 5) ** .7, .605 - i_ * .027), (math.pi / 2 * .15 + math.pi / 2, (i_ % 2) * math.pi / 2, math.pi / 2)), 1.5)
    return root


prisoner((.95, -5.10, .49), .10, (.05, .03, -.10), .02, 0, shawl=1)
prisoner((.36, -4.55, .47), -.22, (.16, -.05, .30), -.03, 1, long=True)
prisoner((.86, -4.15, .33), .30, (-.16, .10, .35), .04, 2)
# the lip of the roof close overhead, out of focus: a dark frame at the top left
lip = Mat('lip', (.07, .055, .042), .75); lip.bump(lip.noise(lip.coords(), 30, 8, .65), .7, .01)
q_ = np.random.default_rng(5); L_ = []
for i_ in range(26):
    u = i_ / 25; x = -1.45 + 1.75 * u
    L_.append((x, -5.0 + q_.uniform(-.08, .08), 2.10 - .20 * (1 - u) ** 1.5 + q_.uniform(-.03, .02), q_.uniform(.09, .15), .16, q_.uniform(.09, .16)))
L_ += [(x, -5.0, z, w_, w_, h_) for x, z, w_, h_ in ((-1.02, 1.84, .030, .11), (-.90, 1.88, .020, .08), (-.52, 1.93, .024, .10), (-.12, 1.985, .016, .06))]
roof = blob('roof', L_, lip, .016)
push(roof, lambda v: .035 * vnoise(v, .16, 71) + .020 * vnoise(v, .06, 72) + .008 * vnoise(v, .025, 73))
seat = Mat('seat', (.10, .08, .06), .8); seat.bump(seat.noise(seat.coords(), 14, 8, .6), .8, .02)
b_ = box('bench', (4.2, .42, .5), (1.2, -4.75, .32), seat, (0, 0, .06), .03); s.collection.objects.unlink(b_); crowd.objects.link(b_)
rimc = bpy.data.collections.new('rimc')
for o in crowd.objects:
    if o.type in ('MESH', 'CURVE'): rimc.objects.link(o)
# everything but the prisoners, for the fire: they sit in the shade of the parapet
stage = bpy.data.collections.new('stage')
for o in s.collection.objects:
    if o.type == 'MESH' and o.name.split('.')[0] in ('wall', 'stal'): stage.objects.link(o)

# ------------------------------------------------------------------ light
FIRECOL = (1.0, .56, .25)
def fire(dx=0, dz=0):
    f = light('SPOT', tuple(P.FIRE + (dx, 0, dz)), (1.30, 0, 1.80), 6500, FIRECOL, size=P.FIRE_R)
    f.data.spot_size = math.radians(43); f.data.spot_blend = 1.0
    f.light_linking.receiver_collection = stage
    return f
fires = [fire(), fire(-.42, .30)]
fires[1].hide_render = True
world((.30, .36, .48), .012)
glow = [light('AREA', (-1.5, -6.5, 3.6), (.8, 0, 1.4), 22, (1, .58, .33), 2.5),
        light('AREA', (-5.2, -3.4, 4.0), (-2.2, 0, 1.7), 15, (.42, .62, 1), 1.2)]          # a trace of day from the long way out     # the cave behind, glowing faintly
for l in glow: l.light_linking.receiver_collection = stage
rim = light('AREA', (1.5, -3.2, 2.9), (.8, -4.8, 1.2), 25, (1, .55, .24), 2.4, .5)    # the bright wall, as the prisoners' edges see it
rim.light_linking.receiver_collection = rimc
rim2 = light('AREA', (3.1, -4.2, 2.3), (.8, -4.8, 1.2), 21, (1, .50, .20), .5); rim2.light_linking.receiver_collection = rimc
lipc = bpy.data.collections.new('lipc'); lipc.objects.link(roof); rimc.objects.unlink(roof)
rim3 = light('AREA', (-.1, -4.6, .5), (-.5, -5.0, 1.95), 6, (1, .52, .22), .8); rim3.light_linking.receiver_collection = lipc
glow += [rim, rim2, rim3]

# ------------------------------------------------------------------ camera
CAM = (0, -7.5, 1.5)
cam = camera(CAM, (0, 0, 1.5), lens=40, fstop=1.4, focus=(0, -.15, 1.5))


def pose(t):
    for polys, name, x, z, tilt, size in P.train(t):
        e = cuts[name]; e.location = (x, P.PLANE, z); e.rotation_euler = (0, -tilt, 0); e.scale = (size, 1, size)


def passes():
    """Linear light, one file per source, for cave_post.py."""
    os.makedirs(a.out, exist_ok=True); img = s.render.image_settings
    def shot(name, spp, bounces=4, denoise=True):
        s.cycles.samples, s.cycles.use_denoising = spp, denoise
        s.cycles.max_bounces = bounces
        img.file_format, img.color_mode, img.color_depth = 'OPEN_EXR', 'RGB', '32'
        f = os.path.abspath(f'{a.out}/{name}.exr'); s.render.filepath = f; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w_, h_ = im.size
        q = np.empty(w_ * h_ * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{a.out}/{name}.npy', q.reshape(h_, w_, 4)[::-1, :, :3]); os.remove(f)
    for o in par[1:]: o.hide_render = True
    def only(fi, amb):
        for i, f in enumerate(fires): f.hide_render = i != fi
        for l in glow: l.hide_render = not amb
        world((.30, .36, .48), .012 if amb else 0)
    only(0, False); shot('D1', a.spp, 0); shot('F1', a.spp)
    only(1, False); shot('D2', a.spp, 0)
    only(-1, True); shot('A', a.spp)
    # position of the wall behind every pixel, sharp, without the prisoners
    m = bpy.data.materials.new('pos'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    ad = nt.nodes.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = (10, 10, 10)
    nt.links.new(g.outputs['Position'], ad.inputs[0]); nt.links.new(ad.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    crowd.hide_render = True; cam.data.dof.use_dof = False; bpy.context.view_layer.material_override = m; only(-1, False)
    shot('pos', 32, 0, False)
    # the view transform as a table: AgX of log2-spaced linear values
    n = 40; ax = 2 ** np.linspace(-13, 5, n); b, g_, r = np.meshgrid(ax, ax, ax, indexing='ij')
    im = bpy.data.images.new('lut', n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    q = np.ones((n, n * n, 4), 'f'); q[..., 0] = r.transpose(1, 0, 2).reshape(n, -1); q[..., 1] = g_.transpose(1, 0, 2).reshape(n, -1); q[..., 2] = b.transpose(1, 0, 2).reshape(n, -1)
    im.pixels.foreach_set(q.ravel()); im.update()
    img.file_format, img.color_depth = 'PNG', '16'; f = os.path.abspath(f'{a.out}/lut.png'); im.save_render(f, scene=s)
    im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'
    q = np.empty(n ** 3 * 4, 'f'); im.pixels.foreach_get(q); np.save(f'{a.out}/lut.npy', q.reshape(n, n, n, 4).transpose(1, 0, 2, 3)[..., :3])   # [b][g][r]


if a.part:
    x0, x1, y0, y1 = map(float, a.part.split(','))
    q = s.render; q.use_border = q.use_crop_to_border = True
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
if a.passes:
    passes()   # about 15 minutes at 1600 x 700 and 160 samples on 4 cores
elif a.frames:
    lo, hi, n = map(int, a.frames.split(':'))
    for i in range(lo, hi):
        pose(i / n); render(a.out % i)
else:
    pose(a.t); render(a.out)
