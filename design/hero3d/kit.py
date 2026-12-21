"""Shared Blender (bpy) helpers for the path-traced hero scenes. Units are metres."""
import math, os, sys
import bpy
import numpy as np


def reset(w=1600, h=700, samples=64, exposure=0.0, look=None, view='AgX'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    c = s.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 10, 5, 4, 10
    c.sample_clamp_indirect = 6
    c.caustics_reflective = False
    s.render.use_persistent_data = True
    s.view_settings.view_transform = view
    if look:
        s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.world = bpy.data.worlds.new('w')
    s.world.use_nodes = True
    return s


def world(color, strength=1.0):
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


class Mat:
    """A Principled material with terse helpers for wiring procedural nodes."""

    def __init__(self, name, color=(0.5, 0.5, 0.5), rough=0.5, **inputs):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.p = next(n for n in self.t.nodes if n.type == 'BSDF_PRINCIPLED')
        self.out = next(n for n in self.t.nodes if n.type == 'OUTPUT_MATERIAL')
        self.set('Base Color', (*color, 1))
        self.set('Roughness', rough)
        for k, v in inputs.items():
            self.set(k.replace('_', ' '), v)

    def set(self, k, v):
        self.p.inputs[k].default_value = v

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            if k.startswith('i_'):
                n.inputs[k[2:].replace('_', ' ')].default_value = v
            else:
                setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def coords(self, kind='Object', scale=(1, 1, 1), rot=(0, 0, 0)):
        tc = self.node('ShaderNodeTexCoord')
        mp = self.node('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale
        mp.inputs['Rotation'].default_value = rot
        self.link(tc.outputs[kind], mp.inputs['Vector'])
        return mp.outputs[0]

    def noise(self, vec, scale=5, detail=6, rough=0.55, distort=0.0):
        n = self.node('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = distort
        self.link(vec, n.inputs['Vector'])
        return n.outputs[0]

    def ramp(self, fac, stops):
        r = self.node('ShaderNodeValToRGB')
        el = r.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (pos, col) in zip(el, stops):
            e.position = pos
            e.color = (*col, 1) if hasattr(col, '__len__') else (col, col, col, 1)
        self.link(fac, r.inputs[0])
        return r.outputs[0]

    def bump(self, height, strength=0.2, dist=0.002, to=None):
        b = self.node('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        self.link(height, b.inputs['Height'])
        self.link(b.outputs[0], (to or self.p).inputs['Normal'])
        return b


def mesh(name, verts, faces, mat=None, smooth=True, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        me.materials.append(mat.m if isinstance(mat, Mat) else mat)
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return ob


def mod(ob, kind, **props):
    m = ob.modifiers.new(kind.lower(), kind)
    for k, v in props.items():
        setattr(m, k, v)
    return m


def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.002, seg=3):
    x, y, z = (s / 2 for s in size)
    v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, v, f, mat, smooth=bevel > 0, loc=loc, rot=rot)
    if bevel:
        mod(ob, 'BEVEL', width=bevel, segments=seg, harden_normals=True, limit_method='ANGLE')
    return ob


def lathe(name, profile, mat, n=96, loc=(0, 0, 0), rot=(0, 0, 0), warp=None):
    """Surface of revolution. warp(theta, r, z) -> (r, z) adds irregularity."""
    fine = [profile[0]]  # extra rings keep smooth normals from smearing across corners
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if len(profile) < 30:
            fine += [(r0 + (r1 - r0) * u, z0 + (z1 - z0) * u) for u in (.06, .5, .94)]
        fine.append((r1, z1))
    profile = fine
    v, f = [], []
    for r, z in profile:
        for i in range(n):
            a = 2 * math.pi * i / n
            rr, zz = warp(a, r, z) if warp else (r, z)
            v.append((rr * math.cos(a), rr * math.sin(a), zz))
    for j in range(len(profile) - 1):
        for i in range(n):
            k = (i + 1) % n
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    ob = mesh(name, v, f, mat, loc=loc, rot=rot)
    ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob


def tube(name, pts, radius, mat, res=6, radii=None, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = radius, res, 12
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
        if radii:
            sp.points[i].radius = radii[i]
    sp.order_u, sp.use_endpoint_u, sp.use_cyclic_u = 4, not cyclic, cyclic
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat.m)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def aim(ob, target):
    from mathutils import Vector
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(loc, target, lens=40, fstop=None, focus=None):
    cd = bpy.data.cameras.new('cam')
    ob = bpy.data.objects.new('cam', cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    aim(ob, target)
    cd.lens, cd.sensor_width = lens, 36
    cd.clip_start = 0.01
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 9
        from mathutils import Vector
        cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    bpy.context.scene.camera = ob
    return ob


def light(kind, loc, target, energy, color=(1, 1, 1), size=1.0, size_y=None, angle=None):
    ld = bpy.data.lights.new(kind.lower(), kind)
    ob = bpy.data.objects.new(kind.lower(), ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    aim(ob, target)
    ld.energy, ld.color = energy, color
    if kind == 'AREA':
        ld.size = size
        if size_y:
            ld.shape, ld.size_y = 'RECTANGLE', size_y
    elif kind == 'SUN':
        ld.angle = angle or 0.02
    else:
        ld.shadow_soft_size = size
    return ob


def render(path, fmt='PNG', depth='16'):
    s = bpy.context.scene
    s.render.image_settings.file_format = fmt
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.color_depth = depth
    s.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
