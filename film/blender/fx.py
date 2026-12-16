"""Shared helpers for the film scenes: node-building, procedural plant meshes, materials.

Pure bpy; imported by the build_*.py scripts (run inside Blender 4.5).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise


# ---------------------------------------------------------------- node helpers

def sock(node, name, out=False, nth=0):
    """First *enabled* socket called `name` (several node types reuse names per data type)."""
    socks = node.outputs if out else node.inputs
    found = [s for s in socks if s.name == name and s.enabled]
    if not found:
        raise KeyError(f"{node.bl_idname} has no enabled {'output' if out else 'input'} {name!r}: "
                       f"{[(s.name, s.enabled) for s in socks]}")
    return found[nth]


class NB:
    """Tiny node-tree builder: nb.n('ShaderNodeMath', operation='ADD', inputs={0: x, 1: 2.0})."""

    def __init__(self, tree):
        self.t = tree
        self.x = 0

    def n(self, kind, inputs=None, **props):
        node = self.t.nodes.new(kind)
        node.location = (self.x, 0)
        self.x += 40
        for k, v in props.items():
            setattr(node, k, v)
        for key, val in (inputs or {}).items():
            s = node.inputs[key] if isinstance(key, int) else sock(node, key)
            self.set(s, val)
        return node

    def set(self, s, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.t.links.new(val, s)
        elif isinstance(val, bpy.types.Node):
            self.t.links.new([o for o in val.outputs if o.enabled][0], s)
        else:
            s.default_value = val

    def out(self, node, name=None):
        if name is None:
            return [o for o in node.outputs if o.enabled][0]
        return sock(node, name, out=True)

    # shorthand math
    def m(self, op, a, b=0.0, c=None, clamp=False):
        ins = {0: a, 1: b}
        if c is not None:
            ins[2] = c
        return self.out(self.n('ShaderNodeMath', operation=op, use_clamp=clamp, inputs=ins))

    def vm(self, op, a, b=None, scale=None):
        node = self.n('ShaderNodeVectorMath', operation=op)
        self.set(node.inputs[0], a)
        if b is not None:
            self.set(node.inputs[1], b)
        if scale is not None:
            self.set(sock(node, 'Scale'), scale)
        return node

    def maprange(self, v, a, b, c, d, smooth=False):
        node = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR',
                      clamp=True)
        self.set(sock(node, 'Value'), v)
        self.set(sock(node, 'From Min'), a)
        self.set(sock(node, 'From Max'), b)
        self.set(sock(node, 'To Min'), c)
        self.set(sock(node, 'To Max'), d)
        return sock(node, 'Result', out=True)

    def mix_rgb(self, fac, a, b, blend='MIX'):
        node = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self.set(sock(node, 'Factor'), fac)
        self.set(sock(node, 'A'), a)
        self.set(sock(node, 'B'), b)
        return sock(node, 'Result', out=True)


def new_material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    return m, NB(nt)


def principled(nb, **vals):
    p = nb.n('ShaderNodeBsdfPrincipled')
    for k, v in vals.items():
        nb.set(sock(p, k.replace('_', ' ')), v)
    return p


def finish(nb, shader, displacement=None):
    o = nb.n('ShaderNodeOutputMaterial', target='ALL')
    nb.set(sock(o, 'Surface'), shader)
    if displacement is not None:
        nb.set(sock(o, 'Displacement'), displacement)
    return o


# ---------------------------------------------------------------- materials

def leaf_material(name='Leaf', base=(0.032, 0.10, 0.016), base2=(0.075, 0.15, 0.028),
                  vein=(0.11, 0.21, 0.05), gloss=0.32, spots=True):
    """Leaf with midrib, pinnate secondary veins, reticulate tertiary veins, colour variation,
    sparse blemishes, sunken-vein bump, waxy gloss and light transmission (translucency)."""
    m, nb = new_material(name)
    tc = nb.n('ShaderNodeTexCoord')
    sep = nb.n('ShaderNodeSeparateXYZ', inputs={0: nb.out(tc, 'UV')})
    u, v = nb.out(sep, 'X'), nb.out(sep, 'Y')
    dv = nb.m('ABSOLUTE', nb.m('SUBTRACT', v, 0.5))
    # midrib (wider near the base)
    rib_w = nb.m('ADD', 0.004, nb.m('MULTIPLY', nb.m('SUBTRACT', 1.0, u), 0.012))
    midrib = nb.m('SUBTRACT', 1.0, nb.m('DIVIDE', dv, rib_w), clamp=True)
    # secondary veins: chevrons pointing towards the tip
    t = nb.m('SUBTRACT', nb.m('MULTIPLY', u, 10.0), nb.m('MULTIPLY', dv, 7.0))
    pp = nb.m('PINGPONG', t, 0.5)
    sec = nb.maprange(pp, 0.0, 0.035, 1.0, 0.0, smooth=True)
    sec = nb.m('MULTIPLY', sec, nb.maprange(dv, 0.38, 0.47, 1.0, 0.0))
    # tertiary network
    vor = nb.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', inputs={'Vector': nb.out(tc, 'UV'), 'Scale': 70.0})
    ter = nb.maprange(nb.out(vor, 'Distance'), 0.0, 0.035, 0.45, 0.0)
    veins = nb.m('MAXIMUM', midrib, nb.m('MAXIMUM', nb.m('MULTIPLY', sec, 0.8), ter))
    # colour variation
    noi = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 18.0, 'Detail': 6.0})
    col = nb.mix_rgb(nb.maprange(nb.out(noi, 'Fac'), 0.35, 0.7, 0.0, 1.0), (*base, 1), (*base2, 1))
    # lighter, yellower near the edge of the blade
    col = nb.mix_rgb(nb.maprange(dv, 0.33, 0.5, 0.0, 0.35), col, (0.12, 0.17, 0.03, 1))
    col = nb.mix_rgb(nb.m('MULTIPLY', veins, 0.75), col, (*vein, 1))
    if spots:
        sp = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 55.0, 'Detail': 2.0})
        spot = nb.maprange(nb.out(sp, 'Fac'), 0.72, 0.76, 0.0, 0.8)
        col = nb.mix_rgb(spot, col, (0.16, 0.12, 0.04, 1))
    rough_n = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 40.0})
    rough = nb.maprange(nb.out(rough_n, 'Fac'), 0.3, 0.7, gloss - 0.08, gloss + 0.12)
    rough = nb.m('ADD', rough, nb.m('MULTIPLY', veins, 0.2))
    height = nb.m('SUBTRACT', 0.0, veins)
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.1, 'Distance': 0.0003, 'Height': height})
    p = principled(nb, Base_Color=col, Roughness=rough, Normal=nb.out(bump, 'Normal'))
    sock(p, 'Specular IOR Level').default_value = 0.55
    trans_col = nb.mix_rgb(0.0, col, (0.0, 0.0, 0.0, 1), blend='MIX')
    tr = nb.n('ShaderNodeBsdfTranslucent', inputs={'Color': nb.out(nb.n('ShaderNodeHueSaturation', inputs={'Color': trans_col, 'Value': 2.6, 'Hue': 0.47, 'Saturation': 1.25}), 'Color'), 'Normal': nb.out(bump, 'Normal')})
    mix = nb.n('ShaderNodeMixShader', inputs={0: 0.28, 1: nb.out(p), 2: nb.out(tr)})
    finish(nb, nb.out(mix))
    m.use_backface_culling = False
    try:
        m.thickness_mode = 'SLAB'
    except AttributeError:
        pass
    return m


def grass_material():
    m, nb = new_material('GrassBlade')
    tc = nb.n('ShaderNodeTexCoord')
    sep = nb.n('ShaderNodeSeparateXYZ', inputs={0: nb.out(tc, 'UV')})
    oi = nb.n('ShaderNodeObjectInfo')
    rnd = nb.out(oi, 'Random')
    base = nb.mix_rgb(rnd, (0.020, 0.055, 0.010, 1), (0.065, 0.11, 0.018, 1))
    tip = nb.mix_rgb(rnd, (0.12, 0.20, 0.035, 1), (0.20, 0.22, 0.07, 1))
    col = nb.mix_rgb(nb.maprange(nb.out(sep, 'Y'), 0.0, 1.0, 0.0, 1.0, smooth=True), base, tip)
    # a few dry blades
    dry = nb.maprange(rnd, 0.93, 0.95, 0.0, 1.0)
    col = nb.mix_rgb(dry, col, (0.25, 0.19, 0.08, 1))
    p = principled(nb, Base_Color=col, Roughness=0.42)
    sock(p, 'Specular IOR Level').default_value = 0.45
    tr = nb.n('ShaderNodeBsdfTranslucent', inputs={'Color': nb.out(nb.n('ShaderNodeHueSaturation', inputs={'Color': col, 'Value': 2.2}), 'Color')})
    mix = nb.n('ShaderNodeMixShader', inputs={0: 0.3, 1: nb.out(p), 2: nb.out(tr)})
    finish(nb, nb.out(mix))
    m.use_backface_culling = False
    try:
        m.thickness_mode = 'SLAB'
    except AttributeError:
        pass
    return m


def bark_material():
    m, nb = new_material('Bark')
    tc = nb.n('ShaderNodeTexCoord')
    obj = nb.out(tc, 'Object')
    stretch = nb.out(nb.vm('MULTIPLY', obj, (6.0, 6.0, 0.9)))
    vor = nb.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', inputs={'Vector': stretch, 'Scale': 3.0})
    noi = nb.n('ShaderNodeTexNoise', inputs={'Vector': obj, 'Scale': 9.0, 'Detail': 10.0, 'Roughness': 0.6})
    crack = nb.maprange(nb.out(vor, 'Distance'), 0.0, 0.08, 0.0, 1.0)
    col = nb.mix_rgb(nb.out(noi, 'Fac'), (0.06, 0.05, 0.04, 1), (0.16, 0.14, 0.11, 1))
    col = nb.mix_rgb(nb.m('SUBTRACT', 1.0, crack), col, (0.02, 0.018, 0.015, 1))
    moss = nb.maprange(nb.out(nb.n('ShaderNodeTexNoise', inputs={'Vector': obj, 'Scale': 2.5}), 'Fac'), 0.55, 0.65, 0.0, 0.6)
    col = nb.mix_rgb(moss, col, (0.05, 0.08, 0.02, 1))
    h = nb.m('ADD', nb.m('MULTIPLY', crack, 1.0), nb.m('MULTIPLY', nb.out(noi, 'Fac'), 0.4))
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.9, 'Distance': 0.02, 'Height': h})
    p = principled(nb, Base_Color=col, Roughness=0.85, Normal=nb.out(bump, 'Normal'))
    finish(nb, nb.out(p))
    return m


def soil_material(path_fn=True):
    """Ground: grass-floor (thatch + soil) away from the path, bare compacted soil + gravel on it."""
    m, nb = new_material('Ground')
    tc = nb.n('ShaderNodeTexCoord')
    obj = nb.out(tc, 'Object')
    sep = nb.n('ShaderNodeSeparateXYZ', inputs={0: obj})
    x, y = nb.out(sep, 'X'), nb.out(sep, 'Y')
    edge_n = nb.n('ShaderNodeTexNoise', inputs={'Vector': obj, 'Scale': 2.2, 'Detail': 4.0})
    curve = nb.m('MULTIPLY', nb.m('SINE', nb.m('MULTIPLY', y, 0.4)), 0.2)
    dx = nb.m('ABSOLUTE', nb.m('SUBTRACT', x, curve))
    dx = nb.m('ADD', dx, nb.m('MULTIPLY', nb.m('SUBTRACT', nb.out(edge_n, 'Fac'), 0.5), 0.35))
    path = nb.maprange(dx, 0.62, 0.42, 0.0, 1.0, smooth=True)  # 1 on the path
    n1 = nb.n('ShaderNodeTexNoise', inputs={'Vector': obj, 'Scale': 6.0, 'Detail': 12.0, 'Roughness': 0.65})
    n2 = nb.n('ShaderNodeTexNoise', inputs={'Vector': obj, 'Scale': 60.0, 'Detail': 8.0})
    peb = nb.n('ShaderNodeTexVoronoi', inputs={'Vector': obj, 'Scale': 70.0})
    pebd = nb.n('ShaderNodeTexVoronoi', feature='F1', inputs={'Vector': obj, 'Scale': 70.0})
    soil = nb.mix_rgb(nb.out(n1, 'Fac'), (0.055, 0.038, 0.025, 1), (0.16, 0.12, 0.085, 1))
    soil = nb.mix_rgb(nb.m('MULTIPLY', nb.out(n2, 'Fac'), 0.5), soil, (0.22, 0.18, 0.13, 1))
    stones = nb.maprange(nb.out(pebd, 'Distance'), 0.28, 0.18, 0.0, 1.0)
    stone_col = nb.mix_rgb(nb.out(peb, 'Distance'), (0.18, 0.16, 0.14, 1), (0.34, 0.31, 0.27, 1))
    soil = nb.mix_rgb(nb.m('MULTIPLY', stones, 0.85), soil, stone_col)
    floor = nb.mix_rgb(nb.out(n1, 'Fac'), (0.025, 0.04, 0.012, 1), (0.07, 0.075, 0.03, 1))
    floor = nb.mix_rgb(nb.maprange(nb.out(n2, 'Fac'), 0.55, 0.7, 0.0, 0.6), floor, (0.12, 0.1, 0.05, 1))
    col = nb.mix_rgb(path, floor, soil)
    rough = nb.maprange(stones, 0.0, 1.0, 0.92, 0.6)
    h = nb.m('ADD', nb.m('MULTIPLY', nb.out(n2, 'Fac'), 0.6), nb.m('MULTIPLY', stones, 0.8))
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.8, 'Distance': 0.006, 'Height': h})
    p = principled(nb, Base_Color=col, Roughness=rough, Normal=nb.out(bump, 'Normal'))
    finish(nb, nb.out(p))
    return m


def simple_material(name, color, rough=0.5, sss=0.0, emission=None, alpha=None, transmission=0.0, ior=1.45, spec=0.5):
    m, nb = new_material(name)
    p = principled(nb, Base_Color=(*color, 1), Roughness=rough)
    sock(p, 'Specular IOR Level').default_value = spec
    if sss:
        sock(p, 'Subsurface Weight').default_value = sss
        sock(p, 'Subsurface Scale').default_value = 0.02
    if transmission:
        sock(p, 'Transmission Weight').default_value = transmission
        sock(p, 'IOR').default_value = ior
        try:
            m.use_raytrace_refraction = True
        except AttributeError:
            pass
    if emission:
        sock(p, 'Emission Color').default_value = (*emission[0], 1)
        sock(p, 'Emission Strength').default_value = emission[1]
    if alpha is not None:
        sock(p, 'Alpha').default_value = alpha
        m.surface_render_method = 'BLENDED'
    finish(nb, nb.out(p))
    return m


# ---------------------------------------------------------------- meshes

def leaf_profile(u, v, L, W, droop, cup, wave, seed):
    """Point on a leaf blade. u 0..1 base->tip, v -1..1 across. Local axes: +X along, +Y across, +Z up."""
    half = W * (math.sin(math.pi * min(u, 0.999) ** 0.75) ** 0.9) * (1.0 - 0.25 * u)
    half *= 1.0 + 0.035 * math.sin(u * 37.0 + seed) + 0.02 * math.sin(u * 91.0 + seed * 2)
    x = L * u
    y = half * v
    z = -droop * L * u * u + cup * half * v * v + 0.12 * half * abs(v)
    z += wave * L * noise.noise(Vector((u * 3.0, v * 1.5, seed)))
    return Vector((x, y, z))


def leaf_mesh(name, L=0.1, W=0.035, droop=0.25, cup=0.6, wave=0.03, nu=18, nv=8, seed=0.0, petiole=0.025):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    grid = []
    for i in range(nu + 1):
        u = i / nu
        row = []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            p = leaf_profile(u, v, L, W, droop, cup, wave, seed)
            p.x += petiole
            row.append(bm.verts.new(p))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for loop, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                loop[uvl].uv = (a / nu, b / nv)
    # petiole: thin 4-sided tube
    if petiole > 0:
        r = W * 0.05
        ring0 = [bm.verts.new((0, r * math.cos(a), r * math.sin(a))) for a in (0, 1.57, 3.14, 4.71)]
        ring1 = [bm.verts.new((petiole + 0.002, r * 0.8 * math.cos(a), r * 0.8 * math.sin(a))) for a in (0, 1.57, 3.14, 4.71)]
        for k in range(4):
            f = bm.faces.new((ring0[k], ring0[(k + 1) % 4], ring1[(k + 1) % 4], ring1[k]))
            for loop in f.loops:
                loop[uvl].uv = (0.0, 0.5)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def tube_mesh(name, points, radii, sides=10):
    """Tapered tube along a polyline (stems, trunks, branches)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for k, (p, r) in enumerate(zip(points, radii)):
        d = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        rings.append([bm.verts.new(p + r * (math.cos(t) * a + math.sin(t) * b))
                      for t in (2 * math.pi * s / sides for s in range(sides))])
    for k in range(len(rings) - 1):
        for s in range(sides):
            bm.faces.new((rings[k][s], rings[k][(s + 1) % sides], rings[k + 1][(s + 1) % sides], rings[k + 1][s]))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def frame_matrix(origin, direction, up_hint):
    """Matrix whose +X = direction, +Z ~ up_hint."""
    x = direction.normalized()
    z = (up_hint - up_hint.dot(x) * x).normalized()
    y = z.cross(x)
    return Matrix((
        (x.x, y.x, z.x, origin.x),
        (x.y, y.y, z.y, origin.y),
        (x.z, y.z, z.z, origin.z),
        (0, 0, 0, 1)))


def obj(name, mesh, coll=None, mat=None):
    o = bpy.data.objects.new(name, mesh)
    (coll or bpy.context.scene.collection).objects.link(o)
    if mat is not None:
        mesh.materials.append(mat)
    return o


def join_into(target_mesh_name, parts, mat=None):
    """parts: list of (mesh, matrix). Returns a single mesh."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    for me, mx in parts:
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(mx)
        tuv = tmp.loops.layers.uv.active
        vmap = {}
        for v in tmp.verts:
            vmap[v] = bm.verts.new(v.co)
        for f in tmp.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = True
            if tuv is not None:
                for l_new, l_old in zip(nf.loops, f.loops):
                    l_new[uv].uv = l_old[tuv].uv
        tmp.free()
    out = bpy.data.meshes.new(target_mesh_name)
    bm.to_mesh(out)
    bm.free()
    if mat:
        out.materials.append(mat)
    return out
