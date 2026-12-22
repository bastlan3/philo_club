"""Zhuangzi's butterfly: an empty mat in the late sun, a bamboo book left leaning on the headrest, and one swallowtail.

python butterfly.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n] [--part x0,x1,y0,y1] [--empty]
python butterfly.py DIR --passes [--w 1600] [--spp 96] [--poses 56] [--pspp 32]        what butterfly_post.py needs (see butterfly.job)
--t is how far the wings are closed (0 open, 1 nearly shut), not time: the loop plays the poses in its own rhythm.
The writing is the real text of Zhuangzi ch. 2, set from the installed font WenQuanYi Zen Hei (GPL with font exception).
"""
import argparse, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, distance_transform_edt, label, map_coordinates
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=.34); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--passes', action='store_true'); ap.add_argument('--poses', type=int, default=56); ap.add_argument("--pspp", type=int, default=32); ap.add_argument('--empty', action='store_true', help='without the butterfly')
ap.add_argument('--tex', default='', help='only write the textures to this folder, to look at')
a = ap.parse_args()
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=.25, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces, s.cycles.transparent_max_bounces = 6, 4, 2, 6, 12
try: s.cycles_curves.shape = 'RIBBONS'
except Exception: pass
TAU = 2 * math.pi
rng = np.random.default_rng(11)
sm = lambda x, lo=0., hi=1.: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def noise2(h, w, sy, sx, seed, octaves=4, gain=.5):
    """Smooth noise about -1..1 with features sy by sx pixels."""
    r = np.random.default_rng(seed); o = np.zeros((h, w), 'f'); k = 1
    for _ in range(octaves):
        g = r.normal(0, .55, (int(h / max(sy, 1)) + 4, int(w / max(sx, 1)) + 4)).astype('f'); H_, W_ = g.shape
        o += k * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC, box=(1, 1, 1 + min(w / max(sx, 1), W_ - 2), 1 + min(h / max(sy, 1), H_ - 2))))
        k *= gain; sy /= 2; sx /= 2
    return o


def image(name, A, data=False):
    """A numpy picture (row 0 at the top) as a Blender image."""
    h, w, c = A.shape; q = np.ones((h, w, 4), 'f'); q[..., :c] = A
    im = bpy.data.images.new(name, w, h, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color' if data else 'Linear Rec.709'
    im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(q[::-1].ravel()); im.update(); im.pack(); return im


def spline(p, n=14, closed=False):
    p = np.asarray(p, float); q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        A, b, c, d = q[i - 1:i + 3]
        for u in np.arange(n) / n: o.append(.5 * (2 * b + (c - A) * u + (2 * A - 5 * b + 4 * c - d) * u * u + (3 * b - A - 3 * c + d) * u ** 3))
    return np.array(o + ([] if closed else [p[-1]]))


# ================================================================== the swallowtail, Papilio xuthus. Millimetres: x out along the wing, y towards the head
PM = 22                                                     # texture pixels per millimetre
CREAM, BLACK, BLUE, ORANGE = np.array([.80, .69, .43]), np.array([.014, .011, .010]), np.array([.13, .27, .66]), np.array([.78, .23, .03])
FW = dict(box=(-2, 52, -10, 36),
          out=[(0, .8), (8, 7.6), (18, 15.8), (28, 23), (37, 28.6), (43, 31.4), (46.3, 31.8), (48, 29.8), (47.9, 24.5), (46.5, 18), (44.6, 11), (42.4, 4.5), (40.3, -.8), (38, -4.9), (34, -6.5), (22, -6.2), (10, -4.7), (1, -2.4)],
          margin=[(48, 30.4), (47.9, 24.5), (46.5, 18), (44.6, 11), (42.4, 4.5), (40.3, -.8), (38, -5)],
          cell=[(0, .2), (8, 5.6), (17, 11.4), (24.5, 15.6), (24.6, 12.5), (23.2, 8.6), (21.6, 5.4), (14, 2.8), (6, .6)],
          veins=[[(1, 1), (14, 11.6), (27, 21.6)], [(13, 9), (24, 18.5), (34, 26.2)], [(19, 12.6), (30, 21.4), (40, 29.6)], [(24.5, 15.6), (36, 24.6), (44.2, 31.3)], [(36, 24.6), (47.4, 31)],
                 [(24.5, 15.6), (37, 23), (48.3, 27.8)], [(24.6, 14.6), (36, 19.6), (47.6, 22.8)], [(24.3, 11.6), (35, 14.6), (46.2, 16.6)], [(23, 8.2), (34, 9.6), (44.5, 10.6)],
                 [(19, 4.4), (31, 4.6), (42.5, 4.4)], [(11.5, 2), (26, .6), (40.4, -1)], [(0, -1), (14, -3.4), (37.5, -5.6)]])
HW = dict(box=(-2, 38, -48, 6),
          out=[(0, -1), (4, .9), (12, 2.4), (21, 1.8), (28, -1.4), (31.4, -4.2), (33.8, -8), (33.9, -11.4), (34.6, -15), (33.2, -18.2), (32.6, -21.6), (30, -23.8), (28.9, -27.4), (26.4, -29.6), (25.4, -33), (25.3, -37), (26, -41), (25.2, -44.2), (23.2, -44.4), (22, -41), (22.2, -36.8),
               (21, -33.4), (18.6, -33.2), (16.4, -34.9), (13.6, -33.4), (10.8, -33.2), (8, -29.6), (5.4, -22), (3.2, -13), (1, -5)],
          margin=[(31, -3.6), (33.9, -9.5), (34, -16), (32, -22.4), (28.4, -28), (24, -32.6), (17, -34.4), (11, -33.2), (8, -30)],
          cell=[(1.5, -1.8), (9.5, -4.2), (16.4, -8.8), (17.2, -12), (15.8, -14.8), (12.6, -16.6), (7.6, -11.4), (3, -5)],
          veins=[[(2, -1), (14, .6), (24, -1), (31, -3.9)], [(10, -4.4), (22, -7.2), (34, -11.4)], [(16.4, -8.8), (24, -12.6), (33.4, -18)], [(17.2, -12), (24, -17), (30, -23.9)],
                 [(15.8, -14.8), (21, -23), (23.8, -31), (23.6, -37), (24.2, -43)], [(12.6, -16.6), (16, -25), (18.6, -33)], [(8.6, -12.6), (10.4, -23), (10.8, -33)], [(1, -3), (4, -14), (7.6, -28)]])


def wing_tex(W, hind, seed):
    """Pattern of one wing: reflected colour, transmitted colour, and (coverage, relief, vein)."""
    x0, x1, y0, y1 = W['box']; w, h = (x1 - x0) * PM, (y1 - y0) * PM; g = np.random.default_rng(seed); SS = 2
    px = lambda P: [((x - x0) * PM, (y1 - y) * PM) for x, y in np.asarray(P)]
    pxs = lambda P: [(x * SS, y * SS) for x, y in px(P)]
    def lines(L, wd, r=None):
        im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
        for c in L: d.line(px(spline(c)), fill=255, width=wd, joint='curve')
        return np.asarray(im) > 0
    im = Image.new('L', (w * SS, h * SS), 0); d = ImageDraw.Draw(im); o = spline(W['out'], closed=True); d.polygon(pxs(o), fill=255)
    for (cx, cy, r) in W.get('nicks', []): d.regular_polygon((*pxs([(cx, cy)])[0], r * PM * SS), 3, rotation=g.uniform(0, 90), fill=0)   # wear: small torn notches
    A = np.asarray(im.resize((w, h), Image.LANCZOS), 'f') / 255; ins = A > .5
    cellm = Image.new('L', (w, h), 0); ImageDraw.Draw(cellm).polygon(px(spline(W['cell'], closed=True)), fill=255); cellm = np.asarray(cellm) > 0
    cell_edge = np.vstack([W['cell'], W['cell'][:1]])
    V = lines(W['veins'] + [cell_edge], 2); dv = distance_transform_edt(~V).astype('f') / PM; dm = distance_transform_edt(~lines([W['margin']], 2)).astype('f') / PM
    de = distance_transform_edt(ins).astype('f') / PM
    jit = noise2(h, w, .35 * PM, .35 * PM, seed + 1, 3); big = noise2(h, w, 7 * PM, 7 * PM, seed + 2, 3)
    sp, n = label(~V & ins & ~cellm)                         # the spaces between veins
    X, Y = np.meshgrid(np.arange(w) / PM + x0, y1 - np.arange(h) / PM)
    def cut(mask, blur=.30, wob=.28):
        """Round the corners of a patch and let its edge follow single rows of scales."""
        return sm(gaussian_filter(mask.astype('f'), blur * PM) + wob * .5 * jit, .36, .60)
    C = np.zeros((h, w), 'f'); Bl = np.zeros_like(C); Or = np.zeros_like(C)
    mids = [np.array([X[sp == i].mean(), Y[sp == i].mean()]) if (sp == i).sum() > 1.5 * PM * PM else None for i in range(1, n + 1)]
    if not hind:
        C = cut((dm > 1.9) & (dm < 4.0) & (dv > .85), .42)                                         # moons along the margin
        C = np.maximum(C, .75 * cut((dm < .55) & (dv > 1.3), .2))                                  # pale fringe between the veins
        reach = np.interp(Y - .33 * (X - 40), [-7, -3, 1, 6, 12, 19, 25], [27, 23, 17.5, 14.5, 13, 12.2, 11.5])
        C = np.maximum(C, cut((dm > 7.6 + .10 * np.clip(Y - 14, 0, 9)) & (dm < reach + .8 * big) & (dv > .42) & ~cellm & (Y < 26.5)))   # the long patches
        top = np.interp(X, [0, 8, 17, 24.5], [.2, 5.6, 11.4, 15.6]); bot = np.interp(X, [0, 6, 14, 21.6, 24.6], [0, .6, 2.8, 5.4, 9]); c = (Y - bot) / (top - bot + 1e-3)
        r_ = np.hypot(X, Y); st = (np.abs(((c * 4.1 + .06 * np.sin(X * .8)) % 1) - .5) < .27) & (r_ > 4) & (r_ < 18.6 + 1.2 * c) & cellm & (dv > .28)
        C = np.maximum(C, cut(st, .16, .34)); C = np.maximum(C, cut((np.abs(r_ - 21.6 - 1.4 * c) < .85) & cellm & (dv > .5), .3)); C = np.maximum(C, cut((np.abs(r_ - 25.6 - 1.2 * c) < .7) & cellm & (dv > .4), .3))
        C *= 1 - .75 * sm(X, 7, 2)
    else:
        deep = 11.8 - 3.0 * sm(X, 22, 30)
        C = cut((dm > deep + .7 * big) & (dv > .36), .34); C *= 1 - .85 * sm(X + .35 * Y, .6, -2.2)         # pale ground, dark hairs along the body
        C = np.maximum(C, cut((dm > 1.5) & (dm < 4.4 - .5 * np.minimum(dv, 1.6)) & (dv > 1.0) & (X > 9) & (Y > -34.4), .42)); C = np.maximum(C, .85 * cut((de < .7) & (dv > 1.4) & (dm < 1.4), .2))
        mid = (dm + deep) / 2
        Bl = np.exp(-((dm - 8.0) / 1.75) ** 2) * sm(dv, .5, 1.5) * sm(noise2(h, w, .20 * PM, .20 * PM, seed + 7, 2) + .75 - .35 * sm(X, 24, 32), .2, .7)
        q = np.hypot((X - 9.6) / 3.3, (Y + 28.2) / 3.0); Or = cut(q < 1, .4); eye = cut(np.hypot(X - 9.4, Y + 28.9) < 1.05, .25)
        Or = np.maximum(Or, .55 * cut((dm > 5) & (dm < 6.4) & (dv > 1.1) & (X > 13), .4) * sm(X, 30, 16)); Or *= 1 - eye; C *= 1 - np.maximum(Or, eye); Bl *= 1 - np.maximum(Or, eye)
    vein = np.exp(-(dv / (.17 if hind else .16)) ** 2); C = C * (1 - .92 * vein)
    dust = sm(noise2(h, w, .16 * PM, .16 * PM, seed + 9, 1), .55, 1.0) * .5                          # stray dark scales on the pale ground, stray pale ones on the dark
    C = np.clip(C * (1 - .42 * dust * (1 + .8 * sm(big, 0, 1))) + .035 * dust, 0, 1)
    worn = sm(noise2(h, w, 3 * PM, 3 * PM, seed + 13, 4) - .9 * sm(de, 6, 0) + .2, .55, -.35) * .30                                                   # scales rubbed off near the edge
    ribs = np.sin(TAU * dm / .13 + 1.2 * noise2(h, w, 2 * PM, 2 * PM, seed + 15, 2)) * .05                         # rows of scales, only just there
    mix = lambda P, Q, k: P * (1 - k[..., None]) + Q * k[..., None]
    R = mix(np.broadcast_to(BLACK, (h, w, 3)), CREAM * (1 + .10 * big[..., None] * np.array([.4, .7, 1.4])), C); R = mix(R, BLUE, Bl * .85); R = mix(R, ORANGE, Or)
    grain = 1 + .13 * noise2(h, w, .12 * PM, .12 * PM, seed + 17, 1) + ribs
    R = R * np.clip(grain, .4, 1.6)[..., None]; R = mix(R, np.array([.10, .075, .055]), worn * (1 - C) * .6)
    T = mix(np.broadcast_to(np.array([.050, .024, .012]), (h, w, 3)), np.array([.92, .72, .33]), C); T = mix(T, np.array([.10, .10, .12]), Bl * .7); T = mix(T, np.array([.95, .26, .03]), Or); T = mix(T, np.array([.20, .11, .055]), worn * (1 - C)); T = T * (1 - .72 * vein[..., None]) * np.clip(grain, .5, 1.4)[..., None]
    relief = np.clip(dv / 2.2, 0, 1) ** .7
    return np.clip(R, 0, 1).astype('f'), np.clip(T, 0, 1).astype('f'), np.stack([A, relief, vein], -1).astype('f')


def wing_mat(R, T, M, name):
    m = Mat(name, rough=.62); uv = m.node('ShaderNodeUVMap').outputs[0]
    tx = lambda A, d=False: (lambda n: (m.link(uv, n.inputs[0]), n.outputs[0])[1])(m.node('ShaderNodeTexImage', image=image(name, A, d), extension='EXTEND', interpolation='Cubic'))
    r, t, k = tx(R), tx(T), tx(M, True); sep = m.node('ShaderNodeSeparateColor'); m.link(k, sep.inputs[0])
    m.link(r, m.p.inputs['Base Color']); m.set('Specular IOR Level', .28); m.set('Sheen Weight', .12); m.set('Sheen Roughness', .4)
    tr = m.node('ShaderNodeBsdfTranslucent'); m.link(t, tr.inputs[0])
    b = m.bump(sep.outputs[1], .35, .0003); m.link(b.outputs[0], tr.inputs['Normal'])
    mx = m.node('ShaderNodeMixShader'); mx.inputs[0].default_value = .64; m.link(m.p.outputs[0], mx.inputs[1]); m.link(tr.outputs[0], mx.inputs[2])
    tp = m.node('ShaderNodeBsdfTransparent'); my = m.node('ShaderNodeMixShader'); m.link(sep.outputs[0], my.inputs[0]); m.link(tp.outputs[0], my.inputs[1]); m.link(mx.outputs[0], my.inputs[2]); m.link(my.outputs[0], m.out.inputs[0])
    m.m['cover'] = sep.name
    return m


bug = bpy.data.objects.new('butterfly', None); s.collection.objects.link(bug); bug.scale = (.001,) * 3


class Wing:
    """One wing: a sheet cut from a fine grid, bent afresh for every pose."""
    def __init__(self, W, hind, side, seed):
        self.hind, self.side = hind, side; R, T, M = wing_tex(W, hind, seed); x0, x1, y0, y1 = W['box']; st = .7
        X, Y = np.meshgrid(np.arange(x0, x1 + .01, st), np.arange(y0, y1 + .01, st)); n, m = X.shape
        smp = lambda A: map_coordinates(A, [(y1 - Y).ravel() * PM, (X - x0).ravel() * PM], order=1, mode='nearest').reshape(n, m)
        cov, rel = smp(gaussian_filter(M[..., 0], .6 * PM)) > .004, smp(gaussian_filter(M[..., 1], .25 * PM))
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); q = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4); q = q[cov.ravel()[q].any(1)]
        use = np.unique(q); back = np.full(n * m, -1); back[use] = np.arange(len(use)); self.p = np.stack([X.ravel()[use], Y.ravel()[use]], -1); self.rel = rel.ravel()[use]
        q = back[q]; q = q if side > 0 else q[:, ::-1]
        self.ob = mesh('wing', np.zeros((len(use), 3)), q, wing_mat(R, T, M, f'wing{hind}{side}')); self.ob.parent = bug
        me = self.ob.data; ul = me.uv_layers.new(name='UVMap'); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        ul.data.foreach_set('uv', np.stack([(self.p[li, 0] - x0) / (x1 - x0), (self.p[li, 1] - y0) / (y1 - y0)], -1).astype('f').ravel())
        self.wav = .5 * np.sin(self.p @ np.array([.21, .13]) + seed) + .35 * np.sin(self.p @ np.array([-.12, .33]) + 2 * seed)

    def pose(self, c):
        """c: 0 open .. 1 nearly closed."""
        x, y = self.p.T; h, sd = self.hind, self.side
        sw = math.radians((-13 + 5 * c) if not h else (5 - 5 * c)) + math.radians(1.5) * sd        # the forewings slide back a little over the hindwings
        X, Y = x * math.cos(sw) - y * math.sin(sw), x * math.sin(sw) + y * math.cos(sw); u = np.clip(X / 46, 0, 1.1)
        z = .42 * self.rel + .5 * self.wav * u + (1.5 * np.sin(np.clip((Y + 6) / 34, 0, 1) * math.pi) * u if not h else -2.2 * u ** 2 - 1.6 * sm(-Y, 18, 46) ** 1.5 + .7 * np.sin(np.clip(-Y / 34, 0, 1) * math.pi))
        an = math.radians(8 + 58 * c + 2.5 * sd if not h else 3 + 55 * c + 2 * sd) + (-.22 + .10 * c) * u ** 2                  # the sheet gives towards the tip
        r = np.maximum(X, 0); px = X * np.cos(an) - z * np.sin(an); pz = X * np.sin(an) + z * np.cos(an)
        P = np.stack([(1.7 + px) * sd, Y + (3.2 if not h else .2), pz + (1.7 if not h else .9)], -1)
        me = self.ob.data; me.vertices.foreach_set('co', P.astype('f').ravel()); me.update()


def rings(c, r, n=12, ref=(.13, .21, .97)):
    """A tube round the curve c; r is a radius per point, or (across, up)."""
    c = np.asarray(c, float); T = unit(np.gradient(c, axis=0)); A_ = unit(np.cross(T, np.array(ref))); B = np.cross(A_, T); an = np.arange(n) * TAU / n
    r = np.asarray(r, float); r = np.stack([r, r], -1) if r.ndim == 1 else r
    V = c[:, None] + r[:, None, :1] * np.cos(an)[None, :, None] * A_[:, None] + r[:, None, 1:] * np.sin(an)[None, :, None] * B[:, None]
    i, j = np.meshgrid(np.arange(len(c) - 1), np.arange(n), indexing='ij'); k = (j + 1) % n
    return V.reshape(-1, 3), np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1).reshape(-1, 4)


def strands(P, name, mat, r0, parent):
    n, k, _ = P.shape; hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * n); hc.attributes['position'].data.foreach_set('vector', P.astype('f').ravel())
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); ra.data.foreach_set('value', np.broadcast_to(r0 * np.linspace(1, .2, k), (n, k)).astype('f').ravel())
    hc.materials.append(mat.m); ob = bpy.data.objects.new(name, hc); s.collection.objects.link(ob); ob.parent = parent; return ob


def hair_mat(name, root, tip):
    m = Mat(name); h = m.node('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'; hi = m.node('ShaderNodeHairInfo')
    m.link(m.ramp(hi.outputs['Intercept'], [(0, root), (1, tip)]), h.inputs['Color']); h.inputs['Roughness'].default_value = .4; m.link(h.outputs[0], m.out.inputs[0]); return m


class Butterfly:
    def __init__(self):
        L, R_ = dict(FW), dict(FW); L['nicks'] = [(46.6, 14.4, .9)]; hl, hr = dict(HW), dict(HW); hr['nicks'] = [(33.7, -20.2, 1.5)]
        self.wings = [Wing(R_, 0, 1, 3), Wing(L, 0, -1, 5), Wing(hr, 1, 1, 7), Wing(hl, 1, -1, 9)]
        # body: head, thorax, abdomen in one skin
        y = np.array([12.3, 12.0, 11.2, 10.2, 9.3, 8.7, 8.0, 6.8, 5.0, 3.0, 1.0, -1.0, -2.6, -3.6, -5.5, -8, -11, -14, -17, -19.5, -21, -21.6]); wd = np.array([.1, .9, 1.65, 1.95, 1.7, 1.15, 1.7, 2.6, 3.2, 3.35, 3.05, 2.4, 1.75, 1.65, 1.95, 2.25, 2.25, 2.05, 1.7, 1.2, .7, .1])
        z = np.array([-.4, -.4, -.3, -.2, -.1, 0, .2, .45, .6, .6, .5, .3, .2, .1, .0, -.2, -.6, -1.1, -1.7, -2.3, -2.7, -2.85]); q = np.linspace(0, 1, 170); u = np.linspace(0, 1, len(y))
        f = lambda v: gaussian_filter(np.interp(q, u, v), 1.6, mode='nearest'); yy, ww, zz = f(y), f(wd), f(z); ww[0] = ww[-1] = .03
        ww *= 1 + .035 * np.cos(yy * TAU / 2.15) * sm(-yy, 4, 7)                                          # rings of the abdomen
        c = np.stack([0 * yy, yy, zz], -1); V, F = rings(c, np.stack([ww, ww * 1.04], -1), 56, (0, 0, 1)); N = V - np.repeat(c, 56, 0); N = unit(N)
        body = Mat('body', rough=.6, Sheen_Weight=.3); at = body.node('ShaderNodeAttribute', attribute_name='col'); body.link(at.outputs['Color'], body.p.inputs['Base Color']); body.bump(body.noise(body.coords(), 3.2, 4), .35, .0003)
        up = N[:, 2]; side = sm(np.abs(np.abs(up - .10) - .0), .50, .16); belly = sm(up, -.42, -.75); pale = np.clip(side + belly * .8, 0, 1) * (.55 + .45 * sm(-V[:, 1], 2, 5)); pale *= 1 - .45 * sm(np.cos(V[:, 1] * TAU / 2.15), .5, 1) * sm(-V[:, 1], 4, 7)
        col = np.array([.017, .013, .011]) * (1 - pale[:, None]) + np.array([.60, .47, .22]) * pale[:, None]
        ob = mesh('body', V, F, body); ob.parent = bug; ob.data.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[col, np.ones(len(col))].astype('f').ravel())
        # hair: long and pale on the thorax, short on the abdomen
        cnt = 15000; g = np.random.default_rng(4); fc = V[F]; ar = np.linalg.norm(np.cross(fc[:, 2] - fc[:, 0], fc[:, 3] - fc[:, 1]), axis=1); yc = fc[:, :, 1].mean(1); ar = ar * np.interp(yc, [-21, -4, -2, 8, 11, 12], [.55, .6, 1.8, 2.0, 1.5, .5])
        i = g.choice(len(F), cnt, p=ar / ar.sum()); k = g.random((cnt, 2)); lerp = lambda A_: (A_[F[i, 0]] * (1 - k[:, :1]) + A_[F[i, 1]] * k[:, :1]) * (1 - k[:, 1:]) + (A_[F[i, 3]] * (1 - k[:, :1]) + A_[F[i, 2]] * k[:, :1]) * k[:, 1:]
        p, n = lerp(V), unit(lerp(N)); ln = np.interp(p[:, 1], [-21, -5, -2, 1, 6, 9, 11.5], [.65, .85, 2.1, 2.6, 2.3, 1.6, 1.0]) * g.uniform(.6, 1.25, cnt)
        fl = unit(np.array([0, -1., 0]) + g.normal(0, .30, (cnt, 3))); fl = unit(fl - (fl * n).sum(-1, keepdims=True) * n); u = np.linspace(0, 1, 5)[None, :, None]
        P = p[:, None] + ln[:, None, None] * (n[:, None] * (.75 * u - .30 * u ** 2) + fl[:, None] * (.25 * u + .60 * u ** 1.7)); pk = lerp(pale[:, None])[:, 0]; pk = (pk > g.random(cnt) * .9) | ((g.random(cnt) < .50) & (p[:, 1] > -2.5) & (np.abs(p[:, 0]) > .8))
        strands(P[pk], 'pile', hair_mat('pale', (.36, .25, .11), (.90, .75, .46)), .042, bug); strands(P[~pk], 'pile', hair_mat('dark', (.012, .009, .008), (.07, .052, .040)), .036, bug)
        eye = Mat('eye', (.018, .012, .009), .12, Coat_Weight=1); dark = Mat('chitin', (.020, .015, .012), .38, Coat_Weight=.3); ye = Mat('leg', (.17, .115, .055), .45)
        for sd in (1, -1):
            th, ph = np.meshgrid(np.linspace(.01, math.pi - .01, 24), np.arange(32) * TAU / 32, indexing='ij'); E_ = np.stack([np.sin(th) * np.cos(ph) * 1.15, np.sin(th) * np.sin(ph) * 1.45, np.cos(th) * 1.4], -1).reshape(-1, 3) + (1.35 * sd, 10.6, -.1)
            i_, j_ = np.meshgrid(np.arange(23), np.arange(32), indexing='ij'); k_ = (j_ + 1) % 32; mesh('eye', E_, np.stack([i_ * 32 + j_, (i_ + 1) * 32 + j_, (i_ + 1) * 32 + k_, i_ * 32 + k_], -1).reshape(-1, 4), eye).parent = bug
            v = np.linspace(0, 1, 70); x = 19.5 * v; out = math.radians(24 + 3 * sd)                 # antennae, clubbed and slightly bent out
            c = np.stack([sd * (.7 + x * math.sin(out) + 1.6 * v ** 3), 11.4 + x * math.cos(out) - .6 * v ** 3, .6 + x * .34 - 1.6 * v ** 2 + .15 * np.sin(v * 9 + sd)], -1)
            r = .185 - .05 * v + .29 * sm(v, .84, .955) * np.sqrt(np.clip((1.0 - v) / .035, 0.02, 1)); r *= 1 + .06 * np.cos(v * TAU * 34) * (v < .84)
            V_, F_ = rings(c, r, 10); mesh('antenna', V_, F_, dark).parent = bug
            c = np.stack([sd * (.45 + .15 * v), 11.6 + 1.7 * v, -.7 + 1.0 * v ** 1.4], -1); V_, F_ = rings(c, .42 * np.sin(np.clip(.2 + .8 * v, 0, 1) * math.pi) ** .6 + .03, 10); mesh('palp', V_, F_, body).parent = bug
            for (hx, hy), (kx, ky, kz), (fx, fy) in (((1.3, 6.4), (4.6, 10.6, .6), (3.0, 15.0)), ((1.8, 3.2), (7.4, 4.6, 1.0), (9.6, 7.0)), ((1.6, .6), (6.0, -4.6, .8), (8.2, -10.0))):   # six legs: thigh, shin, foot
                gz = -5.0; hz = -1.7; j1 = np.array([hx * sd, hy, hz]); kn = np.array([kx * sd, ky + .7 * sd, kz - 1.2]); an_ = np.array([(kx * .30 + fx * .70) * sd, ky * .30 + fy * .70 + .7 * sd, gz + .45]); ft = np.array([fx * sd * 1.08, fy + (fy - ky) * .25 + .7 * sd, gz])
                c = np.vstack([j1 + (kn - j1) * np.linspace(0, 1, 12)[:, None], kn + (an_ - kn) * np.linspace(.07, 1, 14)[:, None], an_ + (ft - an_) * np.linspace(.12, 1, 9)[:, None]]); c = np.stack([gaussian_filter(c[:, q_], .7, mode='nearest') for q_ in range(3)], -1)
                r = np.r_[np.linspace(.42, .27, 12), np.linspace(.24, .17, 14), .15 + .03 * np.cos(np.arange(9) * 2.1)]; V_, F_ = rings(c, r, 8); mesh('leg', V_, F_, ye).parent = bug

    def pose(self, c):
        for w in self.wings: w.pose(c)


# ================================================================== the bamboo book. Metres; the book's own plane: x across, y up the slips, z towards the reader
SW, SL, ST, SP = .0114, .230, .0016, .0117                   # a slip: width, length, thickness, spacing
TILT, YAW = math.radians(40), math.radians(7)
N_L, N_R = 8, 9                                             # flat slips left and right of the butterfly
CORD = (.0145, .112, .208)                                    # cords, measured from the top
TEXT = ['邪吾所待又有待而然者邪吾待蛇蚹蜩翼', '邪惡識所以然惡識所以不然', '昔者莊周夢為胡蝶栩栩然胡蝶也自喻', '適志與不知周也俄然覺則蘧蘧然周也', '不知周之夢為胡蝶與胡蝶之夢為周與', '周與胡蝶則必有分矣此之謂物化']
FIRST = 5                                                     # TEXT[2], the opening of the dream, is on the slip this many places right of the middle
ZH = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
BP = 14                                                       # texture pixels per millimetre


def glyph(ch, n, g):
    """One character as ink: the font's shape, leaned, warped and pressed unevenly as by a brush."""
    K = 4; m = n * K; f = ImageFont.truetype(ZH, int(m * .84)); im = Image.new('L', (m, m)); d = ImageDraw.Draw(im); d.text((m / 2, m / 2), ch, 255, font=f, anchor='mm'); A = np.asarray(im, 'f') / 255
    y, x = np.mgrid[0:m, 0:m].astype('f'); q = noise2(m, m, m / 2.6, m / 2.6, int(g.integers(1e6)), 2) * m * .020; r = noise2(m, m, m / 2.6, m / 2.6, int(g.integers(1e6)), 2) * m * .020; sh = g.normal(.075, .02); sc = g.uniform(.98, 1.08)
    A = map_coordinates(A, [((y - m / 2) * sc * 1.10 + sh * (x - m / 2) + m / 2 + q), ((x - m / 2) * sc + m / 2 + r)], order=1)
    A = gaussian_filter(A, (m * .010, m * .013)); press = .43 + .16 * noise2(m, m, m / 5, m / 5, int(g.integers(1e6)), 2) - .06 * (x / m - .5)
    A = sm(A, press - .17, press + .17); A = np.asarray(Image.fromarray(A.astype('f')).resize((n, n), Image.BOX))
    return gaussian_filter(A, .5) * np.clip(.93 + .10 * noise2(n, n, n / 3, n / 3, int(g.integers(1e6)), 2), 0, 1)


def book_tex():
    """Colour of every slip face, written side: honey-brown bamboo with its fibres, stains and ink. One column per slip."""
    n = N_L + N_R + 1; w, h = round(SP * 1000 * BP), round((SL * 1000 + 6) * BP); out = np.zeros((h, w * n, 3), 'f'); ink = np.zeros((h, w * n), 'f'); g = np.random.default_rng(6)
    for i in range(n):
        q = np.array([.47, .285, .128]) * g.uniform(.82, 1.14) * (1 + np.array([.0, .05, .16]) * g.normal(0, .6)); sd = 100 * i
        fib = noise2(h, w, 38 * BP, .28 * BP, sd, 3, .7) * .15 + noise2(h, w, 9 * BP, .10 * BP, sd + 1, 1) * .07; st = noise2(h, w, 26 * BP, 6 * BP, sd + 2, 4, .6)
        A = q * (1 + fib + .13 * st)[..., None]; y = np.arange(h) / BP; x = np.arange(w) / BP
        for nd in np.arange(g.uniform(20, 170), SL * 1000 + 6, g.uniform(150, 200)):                 # a joint of the cane, planed flat
            b = np.exp(-((y - nd - .25 * np.sin(x[:, None] * .6 + i).T.mean()) / .55) ** 2) + .35 * np.exp(-((y - nd - 1.6) / 1.4) ** 2); A *= (1 - .42 * b)[:, None, None]
        e = np.minimum(x, x[::-1]); A *= (1 - .38 * np.exp(-e / .55))[None, :, None]; A *= (1 - .30 * np.exp(-y / 2.2))[:, None, None]
        for c in CORD: A *= (1 - .33 * np.exp(-((y - 3 - c * 1000) / 1.7) ** 2))[:, None, None]             # polished and stained under the cords
        k = FIRST + 2 - (i - N_L)
        if 0 <= k < len(TEXT):
            z = round(9.6 * BP); Y = 3 + CORD[0] * 1000 + 3.6
            for ch in TEXT[k]:
                if abs(Y + 4.8 - 3 - CORD[1] * 1000) < 6.0: Y = 3 + CORD[1] * 1000 + 3.0                      # writing keeps clear of the cord
                X = round((SP * 500 - 4.8 + g.normal(0, .16)) * BP); r = round(Y * BP)
                if r + z < h: ink[r:r + z, i * w + X:i * w + X + z] = np.maximum(ink[r:r + z, i * w + X:i * w + X + z], glyph(ch, z, g))
                Y += 10.6 + g.normal(0, .18)
        out[:, i * w:(i + 1) * w] = A
    ink = np.clip(ink * 1.0 + .12 * gaussian_filter(ink, 3), 0, 1)[..., None]
    return np.clip(out * (1 - ink) + np.array([.007, .006, .006]) * ink, 0, 1), ink


def to_book(P):
    """Book plane to world."""
    P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]; ct, st = math.cos(TILT), math.sin(TILT)
    X, Y, Z = x, y * ct - z * st, y * st + z * ct; c, q = math.cos(YAW), math.sin(YAW)
    return np.stack([X * c - Y * q, X * q + Y * c, Z], -1) + EDGE


MATZ = .012
EDGE = np.array([0, 0, MATZ + (SL) * math.sin(TILT) + .002])               # the top end of the middle slip


def build_book():
    tex, ink = book_tex(); n = N_L + N_R + 1; g = np.random.default_rng(8)
    m = Mat('slips', rough=.5, Specular_IOR_Level=.4); t = m.node('ShaderNodeTexImage', image=image('slips', tex), interpolation='Cubic'); m.link(m.node('ShaderNodeUVMap').outputs[0], t.inputs[0]); m.link(t.outputs[0], m.p.inputs['Base Color'])
    bw = m.node('ShaderNodeRGBToBW'); m.link(t.outputs[0], bw.inputs[0]); m.bump(bw.outputs[0], .25, .0004); m.link(m.ramp(bw.outputs[0], [(.05, .64), (.4, .50)]), m.p.inputs['Roughness'])
    back = Mat('cane', (.30, .20, .085), .55); q = back.noise(back.coords(scale=(130, 130, 130)), 1.2, 4); back.link(back.ramp(q, [(.3, (.12, .070, .030)), (.7, (.25, .155, .062))]), back.p.inputs['Base Color']); back.bump(q, .2, .0004)
    hw, ht = SW / 2, ST / 2; sec = [(-hw, -ht * .4), (-hw * .985, ht * .60), (-hw * .94, ht * .92), (-hw * .5, ht * 1.0), (0, ht * 1.02), (hw * .5, ht * 1.0), (hw * .94, ht * .92), (hw * .985, ht * .60), (hw, -ht * .4), (hw * .8, -ht), (0, -ht * 1.3), (-hw * .8, -ht)]; ns = len(sec)
    vs, fs, uv, mi = [], [], [], []
    def slip(place, col, jit=1.):
        """One slip; place(across, up, out) -> book plane."""
        o = len(vs); top, bot, rt, lift, bow = g.normal(0, .0009) * jit, g.normal(0, .0009) * jit, g.normal(0, .0007) * jit, g.normal(0, .00014) * jit, g.normal(0, .0006); L = [0, .0002, .0008, .02, .05, .09, .13, .17, .21, SL - .0014, SL - .0004, SL]
        for k, l in enumerate(L):
            y = top - l * (1 + (bot - top) / SL); sh = .94 if k in (0, len(L) - 1) else .985 if k in (1, len(L) - 2) else 1; v = l / SL
            for x, z in sec: vs.append(place(x * sh * (1 + .012 * math.sin(9 * v + o)) + rt * (v - .3), y, z * sh + lift + bow * 4 * v * (1 - v) * .8)); uv.append(((col + .5 + x / SP) / n, 1 - (l * 1000 + 3) / (SL * 1000 + 6)))
        for k in range(len(L) - 1):
            for j in range(ns): fs.append((o + k * ns + j, o + (k + 1) * ns + j, o + (k + 1) * ns + (j + 1) % ns, o + k * ns + (j + 1) % ns)); mi.append(0 if j < 8 else 1)
        fs.append(tuple(o + j for j in range(ns))); mi.append(1); fs.append(tuple(o + (len(L) - 1) * ns + j for j in range(ns))[::-1]); mi.append(1)
    sag = lambda x: .0022 * math.sin(x * 31 + .8) + .0012 * math.sin(x * 74) + .0015 * sm(x, .085, .125)         # the sheet is not quite flat, and lifts at its loose end
    for i in range(n):
        x = (i - N_L) * SP; e = 1e-3; an = math.atan2(sag(x + e) - sag(x - e), 2 * e)
        slip(lambda u, y, z, x=x, an=an: (x + u * math.cos(an) - z * math.sin(an), y, sag(x) + u * math.sin(an) + z * math.cos(an)), i)
    # the rest is still rolled up, at the left
    x0 = -(N_L + .5) * SP; th, r0, turn = 0., .0245, .0046; spots = []; k = 0
    while True:
        r = r0 - turn * th / TAU
        if r < .008: break
        spots.append((th, r)); th += SP / r; k += 1
    cz, base = r0, sag(x0)
    for i, (th, r) in enumerate(spots):
        X, Z, an = x0 - r * math.sin(th) * 1.02, base + cz - r * math.cos(th), -th
        slip(lambda u, y, z, X=X, Z=Z, an=an, i=i: (X + (u * math.cos(an) - z * math.sin(an)), y + .0010 * math.sin(i * 1.7), Z + (u * math.sin(an) + z * math.cos(an))), i % 4, .8)
    ob = mesh('book', to_book(vs), fs, m); ob.data.materials.append(back.m); ob.data.polygons.foreach_set('material_index', mi); ob.data.set_sharp_from_angle(angle=math.radians(50))
    ul = ob.data.uv_layers.new(name='UVMap'); li = np.zeros(len(ob.data.loops), int); ob.data.loops.foreach_get('vertex_index', li); ul.data.foreach_set('uv', np.array(uv)[li].astype('f').ravel())
    # hemp cords: two strands that cross between the slips
    cm = Mat('cord', (.135, .070, .038), .8); wv = cm.node('ShaderNodeTexWave', bands_direction='DIAGONAL'); wv.inputs['Scale'].default_value = 480; cm.link(cm.coords(), wv.inputs[0]); cm.bump(wv.outputs[1], .5, .0004); cm.link(cm.ramp(cm.noise(cm.coords(), 260, 3), [(.3, (.085, .042, .022)), (.7, (.21, .115, .062))]), cm.p.inputs['Base Color'])
    fz = []
    for c in CORD:
        for sg in (1, -1):
            pts = []; U = np.linspace(-.5, n - .5, 10 * n + 1)
            for q in U:
                x = (q - N_L) * SP; w = math.cos(math.pi * q) * sg; w = math.copysign(abs(w) ** .45, w); pts.append((x, -c + .0008 * sg * math.sin(math.pi * q + .5) + .0006 * math.sin(q * 1.3 + c * 90), sag(x) + w * (ST / 2 + .00062)))
            if c == CORD[0] or c == CORD[1]:                                               # loose ends at the right
                e = np.array(pts[-1]); g_ = np.linspace(0, 1, 12)[1:, None]; pts += [tuple(e + np.array([.020 * u[0], -.050 * u[0] - .02 * u[0] ** 2 + .006 * sg * u[0], .003 * math.sin(3 * u[0]) - .016 * u[0] ** 2 + .001 * sg])) for u in g_]
            pts = np.array(pts); V, F = rings(to_book(pts), np.full(len(pts), .00068), 8); mesh('cord', V, F, cm); fz.append(pts)
        for sg in (1, -1):                                                                  # and round the roll
            pts = []
            for j in range(len(spots) * 6 - 5):
                q = j / 6; th = np.interp(q, np.arange(len(spots)), [p[0] for p in spots]); r = np.interp(q, np.arange(len(spots)), [p[1] for p in spots]); w = math.cos(math.pi * q) * sg; w = math.copysign(abs(w) ** .45, w); r = r - w * (ST / 2 + .00062)
                pts.append((x0 - r * math.sin(th) * 1.02, -c + .0006 * math.sin(q), base + cz - r * math.cos(th)))
            V, F = rings(to_book(pts), np.full(len(pts), .00068), 8); mesh('cord', V, F, cm)
    f = np.concatenate(fz); i = rng.choice(len(f), 900); p = f[i] + rng.normal(0, .0003, (900, 3)); d = unit(rng.normal(0, 1, (900, 3)) + (0, 0, .5)) * rng.uniform(.0008, .0028, (900, 1)); u = np.linspace(0, 1, 4)[None, :, None]
    strands(to_book(p[:, None] + d[:, None] * u + rng.normal(0, .0002, (900, 4, 3)) * u), 'fuzz', hair_mat('hemp', (.20, .12, .07), (.40, .27, .16)), .00004, None)


# ================================================================== the room: a padded reed mat with a hollow in it, a headrest, a folded robe, posts, the garden beyond
def value(m, op, x, y=None):
    n = m.node('ShaderNodeMath', operation=op)
    for q, inp in zip((x, y), n.inputs):
        if q is None: continue
        if hasattr(q, 'links'): m.link(q, inp)
        else: inp.default_value = q
    return n.outputs[0]


def dent(x, y):
    """Where someone lay: shoulder, hip, knees, along the mat (y away from us)."""
    b = lambda cx, cy, rx, ry, d, rot=0: (lambda u, v: d * np.exp(-((u / rx) ** 2 + (v / ry) ** 2) ** 1.7))((x - cx) * math.cos(rot) + (y - cy) * math.sin(rot), -(x - cx) * math.sin(rot) + (y - cy) * math.cos(rot))
    z = b(-.20, .40, .19, .12, .034) + b(-.225, .68, .150, .165, .050) + b(-.20, .54, .11, .20, .016) + b(-.13, .99, .095, .18, .030, -.4) + b(-.12, 1.24, .08, .15, .018, .3)
    r = .0024 * np.sin(17 * (x * .75 + y * .66) + 2.2 * np.sin(5 * y)); return z + r * sm(z, .004, .016) * sm(.050 - z, 0, .02)


def build_room():
    px, n = 640, 32; c = np.arange(px) / px * n; X, Y = np.meshgrid(c, c); i, j = X.astype(int), Y.astype(int); fx, fy = X - i, Y - j; g = np.random.default_rng(2)   # twill of split reeds: over two, under two
    over = ((i + j) % 4) < 2; run = np.where(over, (Y + 0) / 1, X); prof = np.where(over, np.sqrt(np.clip(1 - (2 * fx - 1) ** 2 * .96, 0, 1)), np.sqrt(np.clip(1 - (2 * fy - 1) ** 2 * .96, 0, 1)))
    ph = np.where(over, ((j + i) % 4 + fy) / 2, 1 - ((i + j) % 4 - 2 + fx) / 2); ht = prof * (.45 + .55 * np.sin(np.clip(ph, 0, 1) * math.pi) ** .5)
    tone = np.where(over, g.uniform(.72, 1.16, n)[i], g.uniform(.72, 1.16, n)[j]); st = np.where(over, noise2(px, px, 60, 2.2, 5, 2), noise2(px, px, 2.2, 60, 6, 2)); T = np.stack([ht, np.clip(.5 * tone * (1 + .16 * st), 0, 1), ht], -1).astype('f')
    m = Mat('mat', rough=.52, Specular_IOR_Level=.35, Sheen_Weight=.1); tx = m.node('ShaderNodeTexImage', image=image('reed', T, True)); m.link(m.coords('UV', (1 / .128,) * 3), tx.inputs[0]); sep = m.node('ShaderNodeSeparateColor'); m.link(tx.outputs[0], sep.inputs[0])
    big = m.noise(m.coords('UV', (5, 5, 5)), 1., 5); h = value(m, 'MULTIPLY', value(m, 'MULTIPLY', sep.outputs[1], 1.0), value(m, 'ADD', value(m, 'MULTIPLY', sep.outputs[0], .75), .32)); h = value(m, 'MULTIPLY', h, value(m, 'ADD', .55, value(m, 'MULTIPLY', big, .9)))
    m.link(m.ramp(h, [(.05, (.040, .024, .011)), (.32, (.26, .175, .080)), (.62, (.50, .37, .19))]), m.p.inputs['Base Color']); m.bump(sep.outputs[0], .55, .0012)
    # the mat over a thin quilt
    x = np.linspace(-.78, .62, 300); y = np.linspace(-.36, 1.55, 440); X, Y = np.meshgrid(x, y); e = np.minimum(np.minimum(X - x[0], x[-1] - X), np.minimum(Y - y[0], y[-1] - Y)); Z = MATZ - .016 * np.exp(-e / .012) + .058 * sm(Y, .13, .27) * sm(e, 0, .09) - dent(X, Y) * sm(Y, .1, .3) + .0012 * np.sin(X * 23 + 2 * np.sin(Y * 7)) * np.sin(Y * 11)
    ob = mesh('mat', np.stack([X, Y, Z], -1).reshape(-1, 3), (lambda i, j, k: np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], -1).reshape(-1, 4))(*np.meshgrid(np.arange(439), np.arange(299), indexing='ij'), 300), m); ul = ob.data.uv_layers.new(name='UVMap'); li = np.zeros(len(ob.data.loops), int); ob.data.loops.foreach_get('vertex_index', li); ul.data.foreach_set('uv', np.stack([X.ravel(), Y.ravel()], -1)[li].astype('f').ravel())
    ob.rotation_euler = (0, 0, math.radians(5))
    # dark binding along the long edges
    bd = Mat('binding', (.030, .034, .045), .85, Sheen_Weight=.3); bd.bump(bd.noise(bd.coords(scale=(900, 900, 900)), 1, 2), .3, .0004)
    for ex in (-.78, .62): box('binding', (.052, 1.92, .006), (ex, .595, MATZ + .0002), bd, bevel=.0028).parent = ob
    def wood(name, dark, light_, k, along):
        w = Mat(name, rough=.45, Specular_IOR_Level=.4); sc = [30, 30, 30]; sc[along] = 1.6; v = w.coords(scale=sc); v.node.inputs['Location'].default_value = (k * 3.1, k * 7.7, k); q = w.noise(v, 1.6, 7, .62, 1.2); w.link(w.ramp(q, [(.32, dark), (.70, light_)]), w.p.inputs['Base Color']); w.bump(q, .3, .0012); w.link(w.ramp(q, [(.3, .6), (.7, .36)]), w.p.inputs['Roughness']); return w
    for i in range(16): box('board', (.196, 3.6, .04), (-1.72 + i * .2 + rng.normal(0, .0006), .25, -.021 + rng.normal(0, .0008)), wood('floor', (.030, .017, .010), (.120, .066, .036), i, 1), bevel=.003)
    # the headrest the book leans on: one block, hollowed on top
    hx, hy, hz = .26, .115, float(EDGE[2] - .030 * math.sin(TILT) - .008 - MATZ); nx, ny = 60, 24; prof = []; hw = wood('headrest', (.075, .040, .024), (.230, .130, .075), 40, 0)
    q = np.linspace(0, TAU, 72, endpoint=False); se = lambda c, p: np.sign(c) * np.abs(c) ** p; V, U = [], np.linspace(-1, 1, nx)
    for u in U:
        k = (1 - abs(u) ** 26) ** .5 if abs(u) < 1 else .0; k = .93 + .07 * k; top = hz - .016 * (1 - u * u) ** 1.0
        for w in q: yy, zz = se(math.cos(w), .22) * hy / 2 * k, se(math.sin(w), .22); V.append((u * hx / 2, yy * (1 - .10 * (zz + 1) / 2), (zz + 1) / 2 * top * k + (1 - k) * hz / 2))
    F = [(i * 72 + j, i * 72 + (j + 1) % 72, (i + 1) * 72 + (j + 1) % 72, (i + 1) * 72 + j) for i in range(nx - 1) for j in range(72)] + [tuple(range(72))[::-1], tuple((nx - 1) * 72 + j for j in range(72))]
    dn = to_book((0, -.030, -ST)); ob = mesh('headrest', V, F, hw, loc=(-.065, dn[1] + hy * .45, MATZ - .001), rot=(0, 0, YAW)); ob.data.set_sharp_from_angle(angle=math.radians(50))
    # a robe folded twice and dropped at the edge of the mat
    rb = Mat('robe', (.105, .125, .155), .86, Sheen_Weight=.5); nz = rb.noise(rb.coords(scale=(500, 500, 500)), 1, 2); rb.bump(nz, .25, .0006); rb.link(rb.ramp(rb.noise(rb.coords(), 5, 5), [(.3, (.26, .27, .27)), (.7, (.42, .42, .40))]), rb.p.inputs['Base Color'])
    u, v = np.meshgrid(np.linspace(0, 1, 260), np.linspace(-1, 1, 130), indexing='ij')
    for lay_ in range(4):                                            # each layer is a loop of cloth, its fold towards us
        L = .25 - .012 * lay_; half = .0100 - .0008 * lay_; t = u * 2.12; an = np.clip((t - 1) / .12, 0, 1) * math.pi; yy = np.where(t < 1, (1 - t) * L, np.where(t > 1.12, (t - 1.12) * L, 0)) - half * np.sin(an) * 1.5 + .006 * np.sin(2.3 * v + 2 * lay_); zz = np.where(t < 1, 0, np.where(t > 1.12, 2 * half, half * (1 - np.cos(an))))
        xx = v * (.185 - .008 * lay_ + .006 * np.sin(9 * yy / L + 2 * lay_)); wr = .0022 * np.sin(5 * v + 4 * yy / L + 3 * lay_ + 1.5 * np.sin(3 * v)) + .0012 * np.sin(14 * v - 6 * yy / L + lay_); zz = zz * (1 - .35 * np.abs(v) ** 8) + .0195 * lay_ + wr * (.6 + lay_ * .3) - .012 * np.abs(v) ** 5 * lay_ * .6
        ob = mesh('robe', np.stack([xx, yy, zz + .010], -1).reshape(-1, 3), (lambda i, j, k: np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j], -1).reshape(-1, 4))(*np.meshgrid(np.arange(259), np.arange(129), indexing='ij'), 130), rb, loc=(-.47 + .006 * lay_, .62, MATZ + .05), rot=(0, 0, math.radians(-13 + 3 * lay_))); mod(ob, 'SOLIDIFY', thickness=.0022)
    # posts at the edge of the floor, a low rail, ground outside
    pw = wood('post', (.028, .013, .008), (.115, .050, .026), 60, 2)
    for x in (-.36, .47): lathe('post', [(.066, 0), (.066, 2.6)], pw, 64, (x, 1.93, 0)); lathe('plinth', [(1e-5, .05), (.090, .05), (.10, .035), (.10, 0)], Mat('stone', (.17, .16, .14), .8), 64, (x, 1.93, 0))
    box('sill', (5, .10, .055), (0, 2.05, .012), pw, bevel=.008)
    gm = Mat('garden', (0, 0, 0), 1); vv = gm.coords('Generated', (1, 1, 1)); em = gm.node('ShaderNodeEmission'); q = gm.noise(gm.coords('Object', (1, 1, 1)), 4.2, 5, .62); b2 = gm.noise(gm.coords('Object', (1, 1, 1)), 15, 3, .6)
    gm.link(gm.ramp(value(gm, 'ADD', value(gm, 'MULTIPLY', q, .62), value(gm, 'MULTIPLY', b2, .38)), [(.34, (.016, .018, .007)), (.48, (.100, .080, .025)), (.57, (.37, .25, .072)), (.66, (1.3, .90, .34))]), em.inputs[0]); em.inputs[1].default_value = GARDEN; gm.link(em.outputs[0], gm.out.inputs[0])
    o = mesh('garden', [(-7, 0, -3.2), (7, 0, -3.2), (7, 0, 2.6), (-7, 0, 2.6)], [(0, 1, 2, 3)], gm, False, loc=(0, 5.5, 0)); o.visible_shadow = False; amb.append(o)


# ================================================================== light: a low sun through a lattice on the right
GARDEN = 1.6
amb = []
SUN = unit(np.array([.74, .46, .47])); SA = unit(np.cross([0, 0, 1.], SUN)); SB = np.cross(SUN, SA)               # towards the sun; across the beam; up the beam
LAT = 1.35                                                                      # the lattice stands this far up the beam


shade = bpy.data.collections.new('shade')                                       # off camera: it blocks the sun, not the light of the sky


def lattice(home):
    """Bars in the plane across the beam, given by where their shadows fall: (across, up) in metres from the butterfly's own shadow line."""
    m = Mat('lattice', (.05, .03, .02), .7); o = home + SUN * LAT; rot = Matrix((SA, SB, SUN)).transposed().to_euler()
    def bar(x0, x1, y0, y1):
        q = box('bar', (x1 - x0, y1 - y0, .02), o + SA * (x0 + x1) / 2 + SB * (y0 + y1) / 2, m, rot, bevel=.002); q.visible_camera = q.visible_diffuse = q.visible_glossy = q.visible_transmission = False; shade.objects.link(q)
    for x0, x1, y0, y1 in SOLID: bar(x0, x1, y0, y1)
    for x in BARS_V: bar(x - .011, x + .011, -.7, .3)
    for y in BARS_H: bar(-.4, 1.5, y - .009, y + .009)


SOLID = [(-4, -.235, -3, 3), (-.235, .14, .13, 3), (.14, .36, -.15, 3), (.36, .66, -.11, 3), (.66, 4, -.015, 3), (1.5, 4, -3, 3), (-.235, 4, -3, -.70), (.60, 1.0, -3, -.285)]      # shutters and a post: everything the sun does not come through
BARS_V = [.125, .27, .415, .56, .705, .85, .995, 1.14, 1.285]
BARS_H = [-.52, -.36, -.20, .085]

build_book(); build_room()
BUG = to_book((.004, -.008, ST / 2 + .0052))                                       # the butterfly clings to the top of the slips
if not a.empty:
    fly = Butterfly()
    R = Matrix.Rotation(YAW, 4, 'Z') @ Matrix.Rotation(TILT, 4, 'X') @ Matrix.Rotation(math.radians(30), 4, 'Z') @ Matrix.Rotation(math.radians(9), 4, 'X') @ Matrix.Rotation(math.radians(-4), 4, 'Y')
    bug.matrix_world = Matrix.Translation(BUG) @ R @ Matrix.Scale(.001, 4)
lattice(BUG)
sun = light('SUN', (0, 0, 0), tuple(-SUN), 11, (1, .70, .40), angle=math.radians(.9))
sky = light('AREA', (1.6, 1.2, 1.7), (0, .4, 0), 11, (.62, .78, 1), 1.6); front = light('AREA', (-1.4, -1.6, 1.8), (0, .1, .1), 4.2, (.62, .76, 1), 2.0); amb += [sky, front]
for l in (sky, front):
    l.light_linking.blocker_collection = shade
for q in shade.collection_objects: q.light_linking.link_state = 'EXCLUDE'
world((.50, .62, .85), .06)

DIST, PITCH, LENS = 1.32, math.radians(10), 85
UPX = DIST * 36 / LENS / 1600                                                 # metres per pixel at the butterfly
CD = np.array([0, -math.cos(PITCH), math.sin(PITCH)]); AT = (1200, 310)
cam = camera(tuple(BUG + CD * DIST + np.array([-(AT[0] - 800) * UPX, 0, 0]) + np.array([0, math.sin(PITCH), math.cos(PITCH)]) * (AT[1] - 350) * UPX), (0, 0, 0), LENS)
aim(cam, Vector(cam.location) - Vector(CD)); cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.dof.aperture_blades = 9; cam.data.dof.focus_distance = DIST - .004


def passes():
    """Linear light in two parts, the sun and everything else, each denoised: base.npz without the butterfly, then p000.npz... the window round it for every pose."""
    import time; T0 = time.time(); os.makedirs(a.out, exist_ok=True); vl = s.view_layers[0]
    for n in 'SA': vl.lightgroups.add(name=n)
    sun.lightgroup = 'S'; s.world.lightgroup = 'A'
    for o in amb: o.lightgroup = 'A'
    vl.cycles.denoising_store_passes = True; v = vl.aovs.add(); v.name, v.type = 'fly', 'VALUE'
    for m in bpy.data.materials:                                                                   # how much of a pixel is butterfly
        if m.name.split('.')[0] not in FLY: continue
        q = m.node_tree.nodes.new('ShaderNodeOutputAOV'); q.aov_name = 'fly'; q.inputs['Value'].default_value = 1
        if m.get('cover'): m.node_tree.links.new(m.node_tree.nodes[m['cover']].outputs[0], q.inputs['Value'])   # the sheets are cut out by their texture
    ng = bpy.data.node_groups.new('split', 'CompositorNodeTree'); s.compositing_node_group = ng; s.render.compositor_device = 'CPU'; rl = ng.nodes.new('CompositorNodeRLayers'); fo = ng.nodes.new('CompositorNodeOutputFile'); fo.directory = os.path.abspath(a.out)
    fo.format.media_type, fo.format.file_format, fo.format.color_depth, fo.format.color_mode = 'IMAGE', 'OPEN_EXR', '32', 'RGBA'; fo.file_name = 'tmp-'
    for n in 'SA':
        d = ng.nodes.new('CompositorNodeDenoise'); ng.links.new(rl.outputs['Combined_' + n], d.inputs['Image']); ng.links.new(rl.outputs['Denoising Albedo'], d.inputs['Albedo']); ng.links.new(rl.outputs['Denoising Normal'], d.inputs['Normal']); fo.file_output_items.new('RGBA', n); ng.links.new(d.outputs[0], fo.inputs[n])
    fo.file_output_items.new('RGBA', 'fly'); ng.links.new(rl.outputs['fly'], fo.inputs['fly']); s.cycles.use_denoising = False
    q = s.render; q.image_settings.file_format = 'PNG'; tmp = lambda: sorted(f for f in os.listdir(a.out) if f.startswith('tmp-'))
    def take(f):
        im = bpy.data.images.load(os.path.abspath(f'{a.out}/{f}')); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; A = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(A); bpy.data.images.remove(im); os.remove(f'{a.out}/{f}'); return A.reshape(h, w, 4)[::-1]
    def shot(name, spp):
        s.cycles.samples = spp; q.filepath = os.path.abspath(f'{a.out}/tmp.png'); bpy.ops.render.render(write_still=False); o = {}
        for f in tmp(): o[f[4:].split('.')[0].rstrip('0123456789')] = take(f)
        np.savez(f'{a.out}/{name}', S=o['S'][..., :3].astype('f2'), A=o['A'][..., :3].astype('f2'), fly=o['fly'][..., 0].astype('f2'), box=WINDOW if q.use_border else (0, 1, 0, 1)); print('TIME', name, round(time.time() - T0, 1), flush=True)
    kids = [o for o in bug.children]; hide = lambda k: [setattr(o, 'hide_render', k) for o in kids]
    hide(True); shot('base', a.spp)
    # where each pixel is, in sharp focus, for the leaf shadows cast in the post step
    m = bpy.data.materials.new('pos'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); ad = nt.nodes.new('ShaderNodeVectorMath'); ad.inputs[1].default_value = tuple(10 - BUG)
    nt.links.new(g.outputs['Position'], ad.inputs[0]); nt.links.new(ad.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); vl.material_override = m; s.compositing_node_group = None; q.image_settings.file_format, q.image_settings.color_depth = 'OPEN_EXR', '32'; s.cycles.max_bounces = 0
    lamps = [l for l in s.objects if l.type == 'LIGHT']
    for l in lamps: l.hide_render = True
    cam.data.dof.use_dof = False; s.cycles.samples = 16; q.filepath = os.path.abspath(f'{a.out}/tmp-pos.exr'); bpy.ops.render.render(write_still=True); np.save(f'{a.out}/pos.npy', take('tmp-pos.exr')[..., :3] - 10)
    for l in lamps: l.hide_render = False
    cam.data.dof.use_dof = True; vl.material_override = None; s.compositing_node_group = ng; s.cycles.max_bounces = 6
    # the view transform as a table: AgX of log2-spaced linear values
    n = 40; ax = 2 ** np.linspace(-13, 5, n); b, g_, r = np.meshgrid(ax, ax, ax, indexing='ij'); im = bpy.data.images.new('lut', n * n, n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'
    k = np.ones((n, n * n, 4), 'f'); k[..., 0], k[..., 1], k[..., 2] = (c.transpose(1, 0, 2).reshape(n, -1) for c in (r, g_, b)); im.pixels.foreach_set(k.ravel()); im.update()
    q.image_settings.file_format, q.image_settings.color_mode, q.image_settings.color_depth = 'PNG', 'RGB', '16'; im.save_render(os.path.abspath(f'{a.out}/tmp-lut.png'), scene=s); np.save(f'{a.out}/lut.npy', take('tmp-lut.png')[::-1].reshape(n, n, n, 4).transpose(1, 0, 2, 3)[..., :3])   # [b][g][r]
    hide(False); q.use_border = q.use_crop_to_border = True; x0, x1, y0, y1 = WINDOW; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
    for i in range(a.poses): fly.pose(C0 + (C1 - C0) * i / (a.poses - 1)); shot('p%03d' % i, a.pspp)


FLY = {f'wing{h}{sd}' for h in (0, 1) for sd in (1, -1)} | {'body', 'pale', 'dark', 'eye', 'chitin', 'leg'}
WINDOW = (.604, .848, .19, .785)                                                # the part of the frame the butterfly and its shadow can reach
C0, C1 = .06, .74                                                              # from flat open to nearly closed


def main():
    import time; T0 = time.time()
    if a.part:
        x0, x1, y0, y1 = map(float, a.part.split(',')); q = s.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
    if not a.empty: fly.pose(a.t)
    if a.frames:
        lo, hi, n = map(int, a.frames.split(':'))
        for i in range(lo, hi): fly.pose(i / (n - 1)); render(a.out % i)
    else: render(a.out)
    print('TIME', round(time.time() - T0, 1), flush=True)


if a.tex:
    os.makedirs(a.tex, exist_ok=True); sv = lambda A, f: Image.fromarray((np.clip(A, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(f'{a.tex}/{f}.png')
    for W, h_, n in ((FW, 0, 'fw'), (HW, 1, 'hw')): R_, T_, M_ = wing_tex(W, h_, 3 + 4 * h_); sv(R_ * M_[..., :1] + (1 - M_[..., :1]) * .3, n); sv(T_ * M_[..., :1], n + '-t')
    sv(book_tex()[0], 'book')
elif a.passes: passes()
else: main()
