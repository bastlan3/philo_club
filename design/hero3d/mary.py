"""Mary's room: a grey still life by a window. Only the apple ever has colour.

python mary.py OUT.png [--red 0..1] [--t 0..1] [--w 1600] [--spp 64]
--t is the position in the loop of the leaf shadows; --red is the colour of the apple.
"""
import argparse, math, random
import numpy as np
import bpy
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--red', type=float, default=0); ap.add_argument('--t', type=float, default=0)
ap.add_argument('--w', type=int, default=1600); ap.add_argument('--spp', type=int, default=64)
ap.add_argument('--frames', default='')  # "start:stop:count" renders OUT % i for a whole loop
a = ap.parse_args()

R = random.Random(4)
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0.15, look='AgX - Medium High Contrast')
T = 0.75  # table top


def grey(name, v, rough=0.5, **k):
    return Mat(name, (v, v, v), rough, **k)


# ---- room
plaster = grey('plaster', .42, .75)
c = plaster.coords()
plaster.bump(plaster.noise(c, 35, 8, .6), .12, .003)
plaster.link(plaster.ramp(plaster.noise(c, 1.6, 6, .6), [(.3, .36), (.7, .46)]), plaster.p.inputs['Base Color'])
paint = grey('paint', .30, .38)
c = paint.coords(scale=(1, 1, 6))
paint.bump(paint.noise(c, 60, 4), .06, .001)
WY = 1.75  # back wall
box('wall', (6, .1, 3), (0, WY + .05, 1.5), plaster, bevel=0)
box('left', (.1, 6, 3), (-2.4, 0, 1.5), plaster, bevel=0)
box('floor', (6, 6, .1), (0, 0, -.05), grey('floor', .12, .4), bevel=0)
box('ceil', (6, 6, .1), (0, 0, 2.95), plaster, bevel=0)
# wainscot: rail, panels with raised mouldings
box('rail', (6, .045, .05), (0, WY - .02, 1.06), paint, bevel=.012)
box('rail2', (6, .03, .018), (0, WY - .012, 1.015), paint, bevel=.006)
box('dado', (6, .02, 1.0), (0, WY - .005, .5), paint, bevel=0)
for i in range(-4, 5):
    x = i * .62 + .13
    for (sx, sz, px, pz) in [(.5, .022, x, .95), (.5, .022, x, .2), (.022, .77, x - .25, .575), (.022, .77, x + .25, .575)]:
        box('mould', (sx, .03, sz), (px, WY - .02, pz), paint, bevel=.009)
for x0, x1 in [(-1.75, -.55), (-.35, .95), (1.15, 2.4)]:  # large wall frames above the rail
    w, m = x1 - x0, (x0 + x1) / 2
    for (sx, sz, px, pz) in [(w, .026, m, 1.2), (w, .026, m, 2.5), (.026, 1.3, x0, 1.85), (.026, 1.3, x1, 1.85)]:
        box('frame', (sx, .024, sz), (px, WY - .01, pz), plaster, bevel=.008)

# ---- table: worn dark wood, grey
def wood_mat(k):
    """Oiled dark oak: broad figure, fine fibres, open pores, a few dents. k shifts the pattern per plank."""
    m = grey('wood', .1, .36, Coat_Weight=.18, Coat_Roughness=.2)
    def at(scale):
        v = m.coords(scale=scale); v.node.inputs['Location'].default_value = (k * 7.3, k * 3.1, k * 1.7); return v
    fig = m.noise(at((3, 11, 11)), 2.4, 5, .55, 1.6)
    fib = m.noise(at((26, 260, 260)), 1.0, 5, .7, .2)
    por = m.noise(at((60, 620, 620)), 1.0, 2, .5)
    def mth(op, x, y):
        n = m.node('ShaderNodeMath', operation=op)
        for q, inp in zip((x, y), n.inputs):
            if hasattr(q, 'links'): m.link(q, inp)
            else: inp.default_value = q
        return n.outputs[0]
    h = mth('ADD', mth('MULTIPLY', fig, .62), mth('MULTIPLY', fib, .38))
    tone = m.ramp(h, [(.34, .018), (.50, .062), (.66, .135)])
    pore = m.ramp(por, [(.30, .35), (.42, 1.)])
    mx = m.node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1
    m.link(tone, mx.inputs[6]); m.link(pore, mx.inputs[7]); m.link(mx.outputs[2], m.p.inputs['Base Color'])
    m.link(m.ramp(m.noise(at((3, 3, 3)), 2.2, 8, .7), [(.3, .27), (.75, .52)]), m.p.inputs['Roughness'])
    m.bump(mth('ADD', mth('MULTIPLY', pore, .7), fib), .35, .0006)
    return m
wood = wood_mat(0)
for i in range(8):
    box('plank', (2.6, .1785, .035), (.1, -.42 + i * .18, T - .0175), wood_mat(i + 1), bevel=.0014)
box('apron', (2.4, .02, .09), (.1, .93, T - .08), wood)

# ---- apple
def apple_mat():
    m = Mat('apple', rough=.32, Coat_Weight=.35, Coat_Roughness=.12, Subsurface_Weight=.06, Subsurface_Scale=.004)
    long = m.noise(m.coords(scale=(26, 26, 2.2)), 1.6, 8, .65, .4)
    blotch = m.noise(m.coords(), 24, 5)
    skin = m.ramp(long, [(.30, (.30, .012, .010)), (.52, (.46, .022, .014)), (.72, (.60, .10, .03))])
    # yellow-green blush near the stalk
    sep = m.node('ShaderNodeSeparateXYZ'); m.link(m.coords(), sep.inputs[0])
    top = m.node('ShaderNodeMath', operation='MULTIPLY_ADD'); m.link(blotch, top.inputs[0]); top.inputs[1].default_value = .018; m.link(sep.outputs[2], top.inputs[2])
    blush = m.ramp(top.outputs[0], [(.040, 0.), (.049, .85)])
    mix = m.node('ShaderNodeMix', data_type='RGBA'); m.link(blush, mix.inputs[0]); m.link(skin, mix.inputs[6]); mix.inputs[7].default_value = (.50, .36, .08, 1)
    # lenticels
    vor = m.node('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 210; m.link(m.coords(), vor.inputs['Vector'])
    dots = m.ramp(vor.outputs['Distance'], [(.10, .55), (.2, 0.)])
    mix2 = m.node('ShaderNodeMix', data_type='RGBA'); m.link(dots, mix2.inputs[0]); m.link(mix.outputs[2], mix2.inputs[6]); mix2.inputs[7].default_value = (.66, .42, .20, 1)
    # the grey apple is the same picture without its hue
    hsv = m.node('ShaderNodeRGBToBW'); m.link(mix2.outputs[2], hsv.inputs[0])
    gain = m.node('ShaderNodeMath', operation='MULTIPLY'); m.link(hsv.outputs[0], gain.inputs[0]); gain.inputs[1].default_value = 1.35
    sw = m.node('ShaderNodeMix', data_type='RGBA'); sw.inputs[0].default_value = a.red
    m.link(gain.outputs[0], sw.inputs[6]); m.link(mix2.outputs[2], sw.inputs[7]); m.link(sw.outputs[2], m.p.inputs['Base Color'])
    m.set('Subsurface Radius', (1, 1, 1))
    m.bump(m.noise(m.coords(), 90, 4), .05, .0006)
    return m


def apple(loc, r=.043, rot=(0, 0, 0)):
    prof = []
    for i in range(61):
        t = math.pi * i / 60  # 0 = bottom
        rad = r * math.sin(t) ** .92 * (1 + .10 * math.cos(math.pi - t))
        z = -r * .94 * math.cos(t)
        z += r * .34 * math.exp(-(rad / (r * .30)) ** 2) * (1 if t < 1.57 else -1.25)  # the two dimples
        prof.append((max(rad, 1e-5), z))
    def warp(th, rr, z):
        k = 1 + .028 * math.cos(5 * th + .4) * (1 - z / r) * .5 + .022 * math.cos(th + 1) + .014 * math.cos(2 * th)
        return rr * k, z + .0016 * math.sin(th * 2 + 1) * (rr / r)
    ob = lathe('apple', prof, apple_mat(), 128, loc, rot, warp)
    mod(ob, 'SUBSURF', levels=1, render_levels=2)
    st = Mat('stalk', (.045, .045, .045), .7)
    st.bump(st.noise(st.coords(), 300, 3), .3, .0005)
    t = tube('stalk', [(0, 0, r * .50), (.0008, 0, r * .8), (.003, .001, r * 1.12), (.0085, .002, r * 1.36)], .00125, st, radii=[1, .85, .9, 1.5])
    t.parent = ob
    return ob

AX, AY = .275, .02
ap_ = apple((AX, AY, T + .0385), rot=(.10, -.12, .7))
bpy.context.view_layer.update()
ap_.location.z -= min((ap_.matrix_world @ v.co).z for v in ap_.data.vertices) - T - .0002

# ---- paper: grey swatch cards fanned under the apple's light, an open notebook
def paper(v, name='paper'):
    m = grey(name, v, .72, Specular_IOR_Level=.3)
    m.bump(m.noise(m.coords(), 700, 3), .08, .0003)
    return m

for i in range(7):
    ang = math.radians(24 - i * 11)
    piv = np.array([.155, -.115])
    L = .125
    d = np.array([-math.sin(ang), math.cos(ang)])
    p = piv + d * L * .5
    z = T + .0008 + i * .0009
    box('card', (.036, L, .0007), (*p, z), paper(.62), rot=(0, 0, ang), bevel=.0002, seg=1)
    for k in range(3):  # each card carries three grey chips
        q = piv + d * (L * (.30 + .27 * k))
        box('chip', (.031, .029, .0003), (*q, z + .0006), grey('chip', .02 + .56 * ((i * 3 + k) / 20) ** 1.6, .45), rot=(0, 0, ang), bevel=0)
stud = Mat('stud', (.6, .6, .6), .25, Metallic=1)
lathe('stud', [(1e-5, .0018), (.0028, .0014), (.0036, 0)], stud, 32, (.155, -.104, T + .0075))

def page(x0, x1, y0, y1, mat, curl):
    n, v, f = 40, [], []
    for i in range(n + 1):
        u = i / n
        z = curl * (math.sin(math.pi * min(1, u * 1.15) ** .55) * .9) * (1 - .35 * u)
        for y in (y0, y1):
            v.append((x0 + (x1 - x0) * u, y, z))
    for i in range(n):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    ob = mesh('page', v, f, mat)
    mod(ob, 'SOLIDIFY', thickness=.0004)
    return ob

ink = paper(.66, 'printed')
tc = ink.coords('Object', (1, 1, 1))
sep = ink.node('ShaderNodeSeparateXYZ'); ink.link(tc, sep.inputs[0])
def mathn(op, x, y=None):
    n = ink.node('ShaderNodeMath', operation=op)
    for k, q in enumerate((x, y)):
        if q is None: continue
        if hasattr(q, 'links'): ink.link(q, n.inputs[k])
        else: n.inputs[k].default_value = q
    return n.outputs[0]
row = mathn('FRACT', mathn('MULTIPLY', sep.outputs[1], 1 / .0062))
line = mathn('MULTIPLY', mathn('GREATER_THAN', row, .42), mathn('LESS_THAN', row, .74))
word = ink.node('ShaderNodeTexNoise'); word.inputs['Scale'].default_value = 1; word.inputs['Detail'].default_value = 3
ink.link(ink.coords('Object', (620, 161.3, 1)), word.inputs['Vector'])
gate = mathn('GREATER_THAN', word.outputs[0], .455)
mixp = ink.node('ShaderNodeMix', data_type='RGBA'); ink.link(mathn('MULTIPLY', line, gate), mixp.inputs[0])
mixp.inputs[6].default_value = (.64, .64, .64, 1); mixp.inputs[7].default_value = (.07, .07, .07, 1)
ink.link(mixp.outputs[2], ink.p.inputs['Base Color'])
book = bpy.data.objects.new('book', None); s.collection.objects.link(book)
for k in range(5):
    for sx in (-1, 1):
        o = page(0, sx * (.142 - k * .0006), -.1, .1, ink if k == 4 else paper(.6), .012 + k * .0016)
        o.location.z = .004 + k * .0012; o.parent = book
o = box('cover', (.298, .208, .004), (0, 0, .002), grey('cover', .03, .6)); o.parent = book
book.location, book.rotation_euler = (.50, -.055, T), (0, 0, math.radians(-17))
pencil = grey('pencil', .06, .3, Coat_Weight=.5)
o = lathe('pencil', [(1e-5, 0), (.0007, .002), (.0036, .017), (.0036, .16), (.0001, .1601)], pencil, 6, (.43, -.135, T + .0265), (math.radians(90), 0, math.radians(62)))

# ---- stack of books behind, a glass of water
R2 = random.Random(11)
z = T
for i, (w, d, h, v) in enumerate([(.25, .18, .036, .035), (.235, .17, .024, .22), (.21, .155, .030, .06), (.19, .14, .018, .34)]):
    cloth = grey('cloth', v, .82, Sheen_Weight=.2)
    wv = cloth.node('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 900; cloth.link(cloth.coords(), wv.inputs['Vector']); cloth.bump(wv.outputs[0], .25, .0006)
    ang = math.radians(R2.uniform(-9, 9) + 6)
    cx, cy = .605 + R2.uniform(-.008, .008), .40
    box('b', (w, d, .003), (cx, cy, z + .0015), cloth, (0, 0, ang), .001)
    box('b', (w, d, .003), (cx, cy, z + h - .0015), cloth, (0, 0, ang), .001)
    pg = grey('edge', .5, .8); pg.bump(pg.noise(pg.coords(scale=(1, 1, 400)), 3, 2), .5, .001)
    box('pages', (w - .012, d - .010, h - .006), (cx, cy + .002, z + h / 2), pg, (0, 0, ang), 0)
    sp = box('spine', (w, .006, h), (cx + math.sin(ang) * d / 2, cy - math.cos(ang) * d / 2, z + h / 2), cloth, (0, 0, ang), .0028)
    box('title', (w * .34, .0065, h * .32), (cx + math.sin(ang) * d / 2, cy - math.cos(ang) * d / 2 - .0002, z + h / 2), grey('foil', .6, .35, Metallic=.8), (0, 0, ang), 0)
    z += h
glass = Mat('glass', (1, 1, 1), 0.0, Transmission_Weight=1, IOR=1.5)
gx, gy = .425, .27
lathe('tumbler', [(1e-5, 0), (.029, 0), (.031, .003), (.0345, .098), (.0335, .0988), (.0325, .098), (.0292, .012), (1e-5, .010)], glass, 96, (gx, gy, T))
water = Mat('water', (1, 1, 1), 0.0, Transmission_Weight=1, IOR=1.333)
lathe('water', [(1e-5, .0102), (.0290, .0122), (.0318, .066), (.0312, .0652), (1e-5, .065)], water, 96, (gx, gy, T))

# ---- the black-and-white television
shell = grey('shell', .055, .33, Coat_Weight=.2)
shell.bump(shell.noise(shell.coords(), 500, 2), .1, .0004)
tv = bpy.data.objects.new('tv', None); s.collection.objects.link(tv)
def on_tv(o): o.parent = tv; return o
on_tv(box('body', (.33, .25, .27), (0, .13, .148), shell, bevel=.022, seg=6))
on_tv(box('bezel', (.225, .02, .19), (-.038, .002, .155), grey('bezel', .30, .35), bevel=.016, seg=5))
n, vv, ff = 24, [], []
for j in range(n + 1):
    for i in range(n + 1):
        u, w_ = i / n * 2 - 1, j / n * 2 - 1
        x = u * math.sqrt(1 - w_ * w_ * .10) * .098; zz = w_ * math.sqrt(1 - u * u * .10) * .080
        vv.append((x, -.012 - .008 * (1 - u * u) * (1 - w_ * w_), zz))
for j in range(n):
    for i in range(n):
        k = j * (n + 1) + i; ff.append((k, k + 1, k + n + 2, k + n + 1))
scr = Mat('screen', (.01, .01, .01), .06, Coat_Weight=1, Coat_Roughness=.02)
# The picture on it: a bowl of fruit in greys, seen through scan lines.
gcoord = scr.coords('Object')
sx = scr.node('ShaderNodeSeparateXYZ'); scr.link(gcoord, sx.inputs[0])
def sm(op, x, y=0.0, z_=None):
    nn = scr.node('ShaderNodeMath', operation=op)
    for k, q in enumerate((x, y, z_)):
        if q is None: continue
        if hasattr(q, 'links'): scr.link(q, nn.inputs[k])
        else: nn.inputs[k].default_value = q
    return nn.outputs[0]
def disc(cx, cz, r, soft=.006):
    dx, dz = sm('SUBTRACT', sx.outputs[0], cx), sm('SUBTRACT', sx.outputs[2], cz)
    d = sm('SQRT', sm('ADD', sm('MULTIPLY', dx, dx), sm('MULTIPLY', dz, dz)))
    mr = scr.node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); scr.link(d, mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = r + soft, r - soft, 0, 1
    return mr.outputs[0]
bgv = sm('ADD', sm('MULTIPLY', sx.outputs[2], 1.6), .13)
val = bgv
for cx, cz, r, v in [(-.013, -.004, .030, .85), (.013, -.004, .030, .85), (0, -.016, .028, .85), (0, .031, .009, .35), (-.020, .008, .008, 1.6), (.004, .037, .0035, .05), (.007, .044, .0035, .05), (.011, .050, .0035, .05)]:
    mk = disc(cx, cz, r, .012 if v > .9 else .004)
    val = sm('ADD', sm('MULTIPLY', val, sm('SUBTRACT', 1, mk)), sm('MULTIPLY', mk, v))
scan = sm('ADD', sm('MULTIPLY', sm('SINE', sm('MULTIPLY', sx.outputs[2], 3200)), .12), .88)
em = sm('MULTIPLY', val, scan)
scr.link(em, scr.p.inputs['Emission Strength'])
scr.set('Emission Color', (1, 1, 1, 1))
o = on_tv(mesh('screen', vv, ff, scr, loc=(-.038, -.002, .155)))
for k, zz in enumerate((.205, .155)):
    on_tv(lathe('knob', [(1e-5, .016), (.012, .015), (.0145, .004), (.0145, 0)], grey('knob', .45, .3, Metallic=.7), 48, (.118, .004, zz), (math.radians(90), 0, 0)))
for k in range(6):
    on_tv(box('slot', (.045, .004, .003), (.118, .004, .115 - k * .0085), grey('slot', .004, .6), bevel=.001))
for sgn, ln in ((-1, .36), (1, .30)):
    on_tv(tube('aerial', [(0, .15, .285), (sgn * ln * .28, .15, .285 + ln * .45), (sgn * ln * .56, .15, .285 + ln * .9)], .0016, stud))
on_tv(lathe('puck', [(.022, 0), (.02, .012), (1e-5, .017)], shell, 40, (0, .15, .28)))
tv.location, tv.rotation_euler = (.055, .40, T), (0, 0, math.radians(13))

# ---- light: a low sun through a window on the right, with leaves outside
sun_dir = np.array([-.86, 1.0, -.56]); sun_dir /= np.linalg.norm(sun_dir)
sun = light('SUN', (0, 0, 0), tuple(sun_dir), 9.0, angle=math.radians(.55))
black = grey('blind', .25, .9)
WX = 1.55  # window wall
def hole_wall(y0, y1, z0, z1):
    box('w', (.12, y0 + 3, 3), (WX + .06, (y0 - 3) / 2, 1.5), plaster, bevel=0)
    box('w', (.12, 3 - y1, 3), (WX + .06, (3 + y1) / 2, 1.5), plaster, bevel=0)
    box('w', (.12, y1 - y0, z0), (WX + .06, (y0 + y1) / 2, z0 / 2), plaster, bevel=0)
    box('w', (.12, y1 - y0, 3 - z1), (WX + .06, (y0 + y1) / 2, (3 + z1) / 2), plaster, bevel=0)
y0, y1, z0, z1 = -2.1, 1.12, .92, 2.42
hole_wall(y0, y1, z0, z1)
for i in range(1, 6): box('mv', (.03, .05 if i == 3 else .026, z1 - z0), (WX + .04, y0 + (y1 - y0) * i / 6, (z0 + z1) / 2), paint)
for i in range(1, 3): box('mh', (.03, y1 - y0, .026), (WX + .04, (y0 + y1) / 2, z0 + (z1 - z0) * i / 3), paint)
light('AREA', (WX + .16, (y0 + y1) / 2, (z0 + z1) / 2), (0, .2, 1), 20, size=y1 - y0, size_y=z1 - z0)

leafm = grey('leaf', .10, .6)
lv = [(0, 0, 0), (.016, .02, .004), (.02, .045, .005), (.012, .07, .003), (0, .092, 0), (-.012, .07, .003), (-.02, .045, .005), (-.016, .02, .004)]
R3 = random.Random(5)
branches = []
for b in range(15):
    root = bpy.data.objects.new('branch', None); s.collection.objects.link(root)
    # sit on sun rays that reach the back wall and the table
    root.location = (WX + 1.0 + R3.uniform(-.2, .3), R3.uniform(-2.6, .35), R3.uniform(1.75, 3.0))
    vs, fs = [], []
    ln = R3.uniform(.55, .95)
    for i in range(26):
        u = i / 25
        base = np.array([R3.uniform(-.03, .03), (u - .5) * ln, -.22 * u * u + R3.uniform(-.02, .02)])
        ang, tilt, sc = R3.uniform(0, 6.28), R3.uniform(-.9, .9), R3.uniform(1.0, 1.7)
        k = len(vs)
        for p in lv:
            q = np.array(p) * sc
            q = np.array([q[0] * math.cos(ang) - q[1] * math.sin(ang), q[0] * math.sin(ang) + q[1] * math.cos(ang), q[2]])
            q = np.array([q[2] * math.cos(tilt) - q[0] * math.sin(tilt), q[1], q[0] * math.cos(tilt) + q[2] * math.sin(tilt)])
            vs.append(tuple(base + q))
        fs.append(tuple(range(k, k + 8)))
    o = mesh('leaves', vs, fs, leafm, smooth=False); o.parent = root
    o = tube('twig', [(0, -ln / 2, 0), (0, 0, -.055), (0, ln / 2, -.22)], .004, leafm); o.parent = root
    branches.append((root, R3.uniform(0, 6.28), R3.uniform(.05, .10), R3.choice([1, 2])))

def sway(t):
    for root, ph, amp, k in branches:
        w = 2 * math.pi * t
        root.rotation_euler = (amp * math.sin(k * w + ph), .6 * amp * math.sin(w + 2 * ph), amp * .7 * math.cos(k * w + ph))

world((.5, .5, .5), .10)
camera((-.005, -1.10, 1.10), (-.005, .30, .792), lens=40, fstop=3.2, focus=(AX, AY - .03, T + .05))

if a.frames:
    lo, hi, n = map(int, a.frames.split(':'))
    for i in range(lo, hi):
        sway(i / n); s.cycles.seed = 0; render(a.out % i)
else:
    sway(a.t); render(a.out)
