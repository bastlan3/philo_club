"""Brain in a vat: a lit jar on a lab bench, wired to a monitor showing the world it believes in.

python vat.py OUT.png BRAIN.npz [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n]
"""
import argparse, math, random, os
import numpy as np
import bpy
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('brain'); ap.add_argument('--t', type=float, default=0)
ap.add_argument('--w', type=int, default=1600); ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default='')
ap.add_argument('--part', default='', help='x0,x1,y0,y1 fractions of the frame (y from the top): render only that window')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=.35, look='AgX - Medium High Contrast')
s.cycles.transmission_bounces = 14; s.cycles.max_bounces = 16; s.cycles.transparent_max_bounces = 12
R = random.Random(3)
VX, T = .30, .90
TEAL = (.55, .93, .88)

steel = Mat('steel', (.56, .57, .58), .27, Metallic=1, Anisotropic=.6)
steel.link(steel.ramp(steel.noise(steel.coords(scale=(4, 4, 240)), 2, 4), [(.3, .2), (.7, .38)]), steel.p.inputs['Roughness'])
dark = Mat('darkmetal', (.035, .037, .04), .42, Metallic=.7)
dark.bump(dark.noise(dark.coords(), 420, 3), .12, .0004)
rubber = Mat('rubber', (.012, .012, .013), .5)
brass = Mat('brass', (.72, .50, .22), .3, Metallic=1)

# ---- bench and room
bench = Mat('bench', (.05, .052, .055), .3, Coat_Weight=.2)
c = bench.coords()
bench.link(bench.ramp(bench.noise(c, 7, 8, .7), [(.3, .22), (.75, .48)]), bench.p.inputs['Roughness'])
bench.bump(bench.noise(c, 160, 4), .05, .0005)
box('bench', (5, 1.2, .05), (0, .15, T - .025), bench, bevel=.006)
wallm = Mat('wall', (.09, .10, .10), .8)
c = wallm.coords(); wallm.bump(wallm.noise(c, 20, 6), .2, .004)
box('wall', (8, .1, 4), (0, 2.35, 1.6), wallm, bevel=0)
shelfm = Mat('shelf', (.06, .045, .035), .5)
jar_g = Mat('jar', (.9, 1, .97), .02, Transmission_Weight=1, IOR=1.45)
fluids = [Mat('fl', c, .1, Transmission_Weight=.75, IOR=1.33) for c in ((.75, .55, .22), (.45, .62, .5), (.62, .36, .2), (.7, .7, .55))]
lump = Mat('lump', (.55, .42, .32), .6)
label = Mat('label', (.62, .57, .46), .8)
for zz in (1.02, 1.40, 1.78):
    box('shelf', (4.4, .26, .025), (-.3, 2.12, zz), shelfm)
    x = -2.3
    while x < 1.8:
        r, h = R.uniform(.035, .07), R.uniform(.13, .27)
        x += r
        if R.random() < .84:
            lathe('jar', [(1e-5, 0), (r * .95, 0), (r, .01), (r, h * .84), (r * .8, h * .9), (r * .8, h)], fluids[R.randrange(4)], 32, (x, 2.1 + R.uniform(-.03, .03), zz + .0125))
            lathe('lid', [(r * .84, 0), (r * .84, .022), (1e-5, .024)], dark, 32, (x, 2.1, zz + .0125 + h))
            box('lab', (r * 1.0, .003, h * .3), (x, 2.1 - r - .012, zz + h * .42), label, bevel=0)
        x += r + R.uniform(.012, .06)

# ---- the vat
RAD, H, B = .128, .385, .055  # glass radius, height, base height
glass = Mat('glass', (.97, 1, .99), 0, Transmission_Weight=1, IOR=1.49)
W = .006
lathe('cyl', [(RAD - W, 0), (RAD, 0), (RAD, H), (RAD - W, H), (RAD - W, 0)], glass, 160, (VX, 0, T + B))
liquid = Mat('liquid', (1, 1, 1), 0, Transmission_Weight=1, IOR=1.333)
ab = liquid.node('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = (.36, .90, .84, 1); ab.inputs['Density'].default_value = 1.9
sc = liquid.node('ShaderNodeVolumeScatter'); sc.inputs['Color'].default_value = (.75, 1, .96, 1); sc.inputs['Density'].default_value = .22; sc.inputs['Anisotropy'].default_value = .3
ad = liquid.node('ShaderNodeAddShader'); liquid.link(ab.outputs[0], ad.inputs[0]); liquid.link(sc.outputs[0], ad.inputs[1]); liquid.link(ad.outputs[0], liquid.out.inputs['Volume'])
LR = RAD - W + .0008
LT = H - .030  # liquid level, above the glass foot
lathe('liquid', [(1e-5, .001), (LR, .001), (LR, LT + .002), (LR - .004, LT), (1e-5, LT)], liquid, 160, (VX, 0, T + B))
z0 = T
lathe('base', [(1e-5, 0), (.152, 0), (.156, .004), (.156, .030), (.150, .036), (.142, .038), (.142, .060), (.139, .063), (RAD + .001, .063), (RAD + .001, .054), (1e-5, .054)], steel, 160, (VX, 0, z0))
zt = T + B + H
lathe('cap', [(RAD + .0015, -.052), (.143, -.052), (.146, -.049), (.146, -.006), (.152, -.003), (.152, .014), (.148, .018), (.112, .022), (.108, .040), (.104, .044), (.052, .046), (.050, .066), (.046, .070), (1e-5, .070)], steel, 160, (VX, 0, zt))
lathe('capin', [(RAD - W - .004, -.018), (1e-5, -.018)], dark, 64, (VX, 0, zt))
for i in range(16):
    an = 2 * math.pi * (i + .3) / 16
    lathe('bolt', [(1e-5, .007), (.0052, .0066), (.0062, .0045), (.0062, 0)], steel, 6, (VX + .1465 * math.cos(an), .1465 * math.sin(an), zt - .028), (0, math.pi / 2, an))
    lathe('bolt', [(1e-5, .006), (.0052, .0055), (.006, 0)], steel, 6, (VX + .132 * math.cos(an), .132 * math.sin(an), zt + .019))
for sgn in (-1, 1):  # clamps between cap and base
    lathe('rod', [(.0042, 0), (.0042, H + .02)], steel, 24, (VX + sgn * .1475, .035, T + .035))
box('plate', (.052, .003, .017), (VX - .012, -.1555, T + .018), brass, bevel=.0008)
gm = Mat('gauge', (.8, .78, .7), .4)
lathe('gauge', [(1e-5, .016), (.019, .016), (.021, .019), (.0235, .017), (.0235, 0)], brass, 48, (VX + .062, -.128, zt - .027), (math.pi / 2, 0, .45))
lathe('gface', [(1e-5, .0168), (.0188, .0168)], gm, 48, (VX + .062, -.128, zt - .027), (math.pi / 2, 0, .45))

gp = bpy.data.objects.new('gp', None); s.collection.objects.link(gp); gp.location = (VX + .062, -.128, zt - .027); gp.rotation_euler = (math.pi / 2, 0, .45)
for i in range(13):
    an = math.radians(225 - i * 22.5); L = .0045 if i % 3 == 0 else .0025
    o = box('tick', (L, .0007 if i % 3 else .0011, .0003), ((.0165 - L / 2) * math.cos(an), (.0165 - L / 2) * math.sin(an), .0171), rubber, (0, 0, an), 0); o.parent = gp
o = box('needle', (.017, .0011, .0004), (.005 * math.cos(1.1), .005 * math.sin(1.1), .0178), wires_red := Mat('needle', (.4, .03, .02), .4), (0, 0, 1.1), 0); o.parent = gp

# ---- brain
d = np.load(a.brain)
tissue = Mat('tissue', rough=.38, Subsurface_Weight=.55, Subsurface_Scale=.006, Specular_IOR_Level=.75)
tissue.set('Subsurface Radius', (1, .42, .28))
at = tissue.node('ShaderNodeAttribute', attribute_name='fold')
base = tissue.ramp(at.outputs['Fac'], [(.0, (.17, .035, .030)), (.38, (.42, .17, .13)), (.75, (.66, .42, .34)), (1, (.74, .53, .44))])
v1 = tissue.node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v1.inputs['Scale'].default_value = 3.1
wv = tissue.node('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 4; wv.inputs['Detail'].default_value = 5
co = tissue.coords(); tissue.link(co, wv.inputs['Vector'])
mixv = tissue.node('ShaderNodeMix', data_type='VECTOR'); mixv.inputs[0].default_value = .22; tissue.link(co, mixv.inputs[4]); tissue.link(wv.outputs[1], mixv.inputs[5]); tissue.link(mixv.outputs[1], v1.inputs['Vector'])
vein = tissue.ramp(v1.outputs['Distance'], [(.004, .75), (.022, 0.)])
mx = tissue.node('ShaderNodeMix', data_type='RGBA'); tissue.link(vein, mx.inputs[0]); tissue.link(base, mx.inputs[6]); mx.inputs[7].default_value = (.27, .035, .045, 1)
tissue.link(mx.outputs[2], tissue.p.inputs['Base Color'])
tissue.bump(tissue.noise(co, 38, 4), .12, .010)
br = mesh('brain', d['v'], d['f'], tissue)
at_ = br.data.attributes.new('fold', 'FLOAT', 'POINT'); at_.data.foreach_set('value', d['h'].astype('f'))
BS = .098
br.scale = (BS * .80, BS, BS)
BZ = T + B + .207
br.rotation_euler = (math.radians(4), 0, math.radians(-78))

# electrodes: fine wires from the cap to the cortex
from mathutils import Vector
bpy.context.view_layer.update()
br.location = (VX, 0, BZ); bpy.context.view_layer.update()
pin = Mat('pin', (.8, .8, .78), .2, Metallic=1)
wires = [Mat('wire', c, .45) for c in ((.30, .03, .025), (.03, .03, .032), (.45, .42, .36))]
for i in range(9):
    an = 2 * math.pi * i / 9 + .2
    q = Vector((VX + .046 * math.cos(an) * (1 + .25 * (i % 2)), .040 * math.sin(an), BZ + .2))
    inv = br.matrix_world.inverted()
    hit, loc, nor, _ = br.ray_cast(inv @ q, (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
    if not hit: continue
    p = br.matrix_world @ loc
    n = (br.matrix_world.to_3x3() @ nor).normalized()
    top = Vector((VX + .085 * math.cos(an), .075 * math.sin(an), zt - .018))
    k = p + Vector((n.x * .010, n.y * .010, .016))
    o1 = tube('wire', [p + n * .004, k, (k * .55 + top * .45) + Vector((.010 * math.cos(an), .008 * math.sin(an), .012)), top + Vector((0, 0, -.02)), top], .00095, wires[i % 3])
    o2 = lathe('pad', [(.0045, 0), (.0045, .003), (1e-5, .0032)], pin, 16)
    o2.location = p + n * .0004; o2.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()

# lamp under the cap, in the liquid; a second faint one in the foot
def lampring(z, r, power, down=True):
    e = Mat('lamp', (0, 0, 0), .5); e.set('Emission Color', (.80, 1, .97, 1)); e.set('Emission Strength', power)
    o = lathe('lamp', [(r * .72, 0), (r, 0)] if down else [(r, 0), (r * .72, 0)], e, 64, (VX, 0, z))
    return o
lampring(T + B + LT - .006, .108, 26)
lampring(T + B + .006, .10, 5, False)

# bubbles: rise on a loop, wobbling
air = Mat('air', (1, 1, 1), 0, Transmission_Weight=1, IOR=1 / 1.333)
Rb = random.Random(8); bub = []
sv, sf = None, None
for i in range(46):
    r = Rb.choice([.0009, .0013, .0018, .0026, .0034]) * Rb.uniform(.8, 1.2)
    an, rr = Rb.uniform(0, 6.283), Rb.uniform(.082, .112)
    prof = [(max(1e-6, r * math.sin(math.pi * j / 12)), -r * math.cos(math.pi * j / 12)) for j in range(13)]
    bub.append((lathe('bubble', prof, air, 20), an, rr, Rb.random(), Rb.choice([1, 1, 2]), Rb.uniform(0, 6.283)))

# ---- cables out of the cap
for i, (dx, dy, zz, r) in enumerate([(-.36, .80, .13, .0055), (-.44, .86, .20, .004), (.36, .70, .16, .0055), (.42, .60, .10, .004), (-.06, .95, .42, .006)]):
    an = 2 * math.pi * i / 5 + .5
    p0 = np.array([VX + .034 * math.cos(an), .034 * math.sin(an), zt + .064])
    tube('cable', [p0, p0 + (0, 0, .05), p0 + (dx * .15, dy * .3, zz), p0 + (dx * .55, dy * .7, zz * .8), p0 + (dx * .9, dy, -.05), p0 + (dx, dy * 1.05, -.45)], r, rubber)
    lathe('gland', [(.0105, 0), (.0105, .012), (.0075, .02), (.0065, .03)], brass, 24, tuple(p0 - (0, 0, .004)))

# ---- the monitor: the world the brain is given
def dream(path, w=640, h=480):
    from PIL import Image
    y, x = np.mgrid[0:h, 0:w]; u, v = x / w, y / h
    hor = .56
    sky = np.stack([np.interp(v, [0, .3, hor], q) for q in ([.16, .72, 1.0], [.26, .46, .70], [.46, .42, .36])], -1)
    rs = np.random.default_rng(2)
    def fbm(sx, sy, oct=6):
        out = 0
        for o in range(oct):
            n = rs.random((int(sy * 2 ** o) + 2, int(sx * 2 ** o) + 2))
            out = out + np.array(Image.fromarray(n.astype('f')).resize((w, h), 3)) / 2 ** o
        return out / 2
    cl = np.clip((fbm(3, 9) - .52) * 4, 0, 1)[..., None] * np.clip((hor - v) / .5, 0, 1)[..., None]
    sky = sky * (1 - cl * .55) + cl * .55 * np.array([1.0, .62, .45])
    d = np.hypot((u - .62) * w / h, v - (hor - .10))
    sky += np.exp(-(d / .14) ** 1.2)[..., None] * np.array([.9, .55, .25]) + (d < .038)[..., None] * 1.0
    dep = np.clip((v - hor) / (1 - hor), 1e-3, 1)
    wave = fbm(5, 46, 3)
    sea = np.stack([np.interp(dep, [0, 1], q) for q in ([.75, .07], [.45, .13], [.33, .20])], -1) * (.6 + .8 * wave)[..., None]
    gl = np.exp(-((u - .62) / (.03 + .10 * dep)) ** 2) * np.clip((wave - .5) * 7, 0, 1.6)
    sea += gl[..., None] * np.array([1.0, .62, .32])
    im = np.where((v < hor)[..., None], sky, sea)
    ridge = hor - .045 * np.clip(np.sin(u * 5 + .6) + .4 * np.sin(u * 13), 0, 2) * np.clip((.55 - u) / .5, 0, 1)
    im = np.where(((v > ridge) & (v < hor))[..., None], np.array([.20, .13, .17]), im)
    Image.fromarray((np.clip(im, 0, 1) ** .9 * 255).astype('u1')).save(path)
tex = os.path.splitext(a.out.replace('%', '_'))[0] + '-dream.png'
dream(tex)
mon = bpy.data.objects.new('mon', None); s.collection.objects.link(mon)
case = Mat('case', (.40, .37, .31), .48); case.bump(case.noise(case.coords(), 700, 2), .12, .0004)
def m_(o): o.parent = mon; return o
SW, SH = .30, .225
for (w_, h_, x, z) in [(SW + .07, .035, 0, SH / 2 + .0165), (SW + .07, .055, 0, -SH / 2 - .0265), (.036, SH + .02, -SW / 2 - .0165, 0), (.036, SH + .02, SW / 2 + .0165, 0)]:
    m_(box('rim', (w_, .045, h_), (x, -.005, z), case, bevel=.007, seg=4))
m_(box('back', (SW + .05, .26, SH + .06), (0, .145, -.008), case, bevel=.03, seg=5))
scr = Mat('screen', (.01, .01, .01), .07, Coat_Weight=1, Coat_Roughness=.03)
im = scr.node('ShaderNodeTexImage', image=bpy.data.images.load(tex)); im.extension = 'EXTEND'
gen = scr.node('ShaderNodeUVMap'); scr.link(gen.outputs[0], im.inputs[0])
scan = scr.node('ShaderNodeTexWave', bands_direction='Z'); scan.inputs['Scale'].default_value = 110; scr.link(scr.coords(), scan.inputs['Vector'])
st = scr.ramp(scan.outputs[1], [(0, .70), (1, 1.)])
scr.link(im.outputs[0], scr.p.inputs['Emission Color'])
stg = scr.node('ShaderNodeMath', operation='MULTIPLY'); scr.link(st, stg.inputs[0]); stg.inputs[1].default_value = 1.35; scr.link(stg.outputs[0], scr.p.inputs['Emission Strength'])
n = 28; vv, ff, uv = [], [], []
for j in range(n + 1):
    for i in range(n + 1):
        u, w_ = i / n * 2 - 1, j / n * 2 - 1
        vv.append((u * SW / 2, -.004 - .014 * (1 - u * u) * (1 - w_ * w_), w_ * SH / 2)); uv.append((i / n, j / n))
for j in range(n):
    for i in range(n):
        k = j * (n + 1) + i; ff.append((k, k + 1, k + n + 2, k + n + 1))
so = m_(mesh('screen', vv, ff, scr))
ul = so.data.uv_layers.new(name='UVMap')
for lp in so.data.loops: ul.data[lp.index].uv = uv[lp.vertex_index]
for k in range(4):
    m_(lathe('knob', [(1e-5, .013), (.0075, .012), (.009, 0)], dark, 32, (.055 + k * .03, -.027, -SH / 2 - .027), (math.pi / 2, 0, 0)))
led = Mat('led', (0, 0, 0)); led.set('Emission Color', (1, .25, .08, 1)); led.set('Emission Strength', 6)
m_(lathe('led', [(1e-5, .003), (.0025, 0)], led, 16, (-.14, -.028, -SH / 2 - .027), (math.pi / 2, 0, 0)))
mon.location = (-.115, .42, T + .275); mon.rotation_euler = (math.radians(-3), 0, math.radians(-14))
box('mfoot', (.24, .2, .10), (-.10, .52, T + .05), dark, (0, 0, math.radians(-14)), .008)

# ---- instrument rack on the right
rx = .74
box('rack', (.36, .30, .40), (rx, .50, T + .20), dark, (0, 0, math.radians(16)), .008)
rk = bpy.data.objects.new('rk', None); s.collection.objects.link(rk); rk.location = (rx, .50, T + .20); rk.rotation_euler = (0, 0, math.radians(16))
def k_(o): o.parent = rk; return o
face = Mat('face', (.11, .115, .115), .5, Metallic=.4)
R4 = random.Random(6)
for row, zz in enumerate((.135, .035, -.075)):
    k_(box('panel', (.335, .008, .09), (0, -.153, zz), face, bevel=.002))
    for i in range(7):
        x = -.135 + i * .045
        if row == 1:
            k_(lathe('kn', [(1e-5, .014), (.0085, .013), (.0105, .002), (.0105, 0)], rubber, 24, (x, -.157, zz), (math.pi / 2, 0, 0)))
        else:
            e = Mat('led', (0, 0, 0)); e.set('Emission Color', (*R4.choice([(1, .55, .15), (.25, 1, .6), (1, .55, .15), (1, .2, .1)]), 1)); e.set('Emission Strength', R4.choice([0, 2, 5]))
            k_(lathe('le', [(1e-5, .003), (.003, 0)], e, 12, (x, -.158, zz + .02), (math.pi / 2, 0, 0)))
            k_(lathe('jk', [(.007, .004), (.007, 0), (.004, 0)], steel, 20, (x, -.157, zz - .015), (math.pi / 2, 0, 0)))

# ---- light: mostly the vat itself, a cool rim, a warm lamp far back
light('AREA', (VX + .95, .75, T + .95), (VX, 0, T + .3), 5.5, (.72, .86, 1), .35)
key = light('AREA', (VX - .9, -.9, T + 1.0), (VX, 0, T + .25), 3.6, (1, .86, .70), .5); key.visible_glossy = False
vat_only = bpy.data.collections.new('vat_only')   # strips that give the steel an edge, unseen by the monitor
for o in s.objects:
    if o.name.split('.')[0] in ('base', 'cap', 'bolt', 'rod', 'plate', 'gauge'): vat_only.objects.link(o)
for st in (light('AREA', (VX - .75, -.55, T + .35), (VX, 0, T + .3), 1.3, (.95, .92, .88), .14, .9),
           light('AREA', (VX + .62, -.35, T + .45), (VX, 0, T + .35), 1.0, (.75, .9, 1), .12, .8)):
    st.light_linking.receiver_collection = vat_only
gl = bpy.data.collections.new('gl'); gl.objects.link(bpy.data.objects['cyl'])
st = light('AREA', (VX - .95, -.12, T + .3), (VX, 0, T + .28), .55, (.9, .95, 1), .07, 1.6); st.light_linking.receiver_collection = gl
light('AREA', (.75, -.1, T + .75), (.72, .4, T + .2), 1.6, (1, .8, .6), .25)
light('AREA', (-.9, 1.5, 2.5), (-.7, 2.3, 1.2), 14, (1, .62, .32), .3)
light('AREA', (1.3, 1.5, 2.4), (1.1, 2.3, 1.3), 5, (.5, .85, .9), .3)
fill = light('POINT', (VX, -.30, T + .26), (VX, 0, T), .35, (.45, .95, .9), size=.12)
fill.visible_glossy = fill.visible_transmission = False
world((.35, .45, .5), .015)
CX = -.012
camera((CX, -1.62, T + .345), (CX, 0, T + .258), lens=50, fstop=2.8, focus=(VX, -.07, T + .27))


def pose(t):
    w = 2 * math.pi * t
    br.location = (VX, 0, BZ + .0016 * math.sin(w))
    br.rotation_euler[0] = math.radians(4 + .5 * math.sin(w + 1))
    for o, an, rr, ph, k, pz in bub:
        u = (ph + k * t) % 1
        o.location = (VX + rr * math.cos(an) + .0022 * math.sin(6 * w + pz), rr * math.sin(an) + .0022 * math.cos(5 * w + pz), T + B + .012 + u * (LT - .024))


if a.part:
    x0, x1, y0, y1 = map(float, a.part.split(','))
    q = s.render; q.use_border = q.use_crop_to_border = True
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
if a.frames:
    lo, hi, n = map(int, a.frames.split(':'))
    for i in range(lo, hi):
        pose(i / n); render(a.out % i)
else:
    pose(a.t); render(a.out)
