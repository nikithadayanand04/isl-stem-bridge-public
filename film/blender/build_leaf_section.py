"""Magnified 3D scientific model of a dicot leaf cross-section (test scene, shot 2).

Layers, top to bottom (textbook dicot leaf): cuticle, upper epidermis (no chloroplasts), palisade
mesophyll (columnar, many chloroplasts), spongy mesophyll (rounded cells, air spaces), vascular
bundle (xylem above / phloem below, bundle sheath), lower epidermis with a stoma (two guard cells,
which do contain chloroplasts) over a substomatal air chamber, lower cuticle.
Gas exchange: CO2 diffuses in through the open stoma; O2 and water vapour diffuse out.
Molecules use CPK colours (C dark grey, O red, H white) and are NOT to scale.

Run:  Blender -b --factory-startup --python film/blender/build_leaf_section.py
"""
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'film', 'scenes', 'test_leaf_section.blend')
FPS, END = 30, 720   # slow, one layer at a time (Deaf-child pacing); gas exchange from frame 500
rnd = random.Random(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, END
coll = sc.collection

X0, X1, Y0, Y1 = -0.8, 0.8, -0.5, 0.5
Z = dict(lcut=(0.08, 0.10), lepi=(0.10, 0.22), spongy=(0.22, 0.55), pal=(0.55, 0.88), uepi=(0.88, 1.0), ucut=(1.0, 1.03))
STOMA_X, STOMA_Y = 0.36, -0.36
VB = Vector((-0.36, 0.0, 0.47))   # vascular bundle axis (runs along y)

# ---------------------------------------------------------------- materials
def cell_wall(name, col, alpha, rough=0.35, sss=0.0):
    m = fx.simple_material(name, col, rough, sss=sss)
    p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    fx.sock(p, 'Alpha').default_value = alpha
    m.surface_render_method = 'DITHERED'
    m.use_backface_culling = False
    return m


M_CUT = cell_wall('Cuticle', (0.85, 0.78, 0.45), 0.55, 0.12)
M_EPI = cell_wall('Epidermis', (0.7, 0.8, 0.72), 0.16, 0.2)
M_PAL = cell_wall('PalisadeWall', (0.55, 0.78, 0.42), 0.30, 0.3)
M_SPO = cell_wall('SpongyWall', (0.6, 0.8, 0.5), 0.32, 0.3)
M_GUARD = cell_wall('GuardCell', (0.6, 0.82, 0.5), 0.5, 0.3)
M_SHEATH = cell_wall('BundleSheath', (0.7, 0.8, 0.55), 0.45, 0.3)
M_XYL = fx.simple_material('Xylem', (0.62, 0.45, 0.25), 0.45)
M_PHL = cell_wall('Phloem', (0.85, 0.82, 0.68), 0.7, 0.35)


def chloroplast_material():
    m, nb = fx.new_material('Chloroplast')
    tc = nb.n('ShaderNodeTexCoord')
    vor = nb.n('ShaderNodeTexVoronoi', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 260.0})
    grana = nb.maprange(nb.out(vor, 'Distance'), 0.12, 0.3, 1.0, 0.0)
    col = nb.mix_rgb(grana, (0.07, 0.32, 0.04, 1), (0.02, 0.14, 0.015, 1))
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.4, 'Height': grana})
    p = fx.principled(nb, Base_Color=col, Roughness=0.35, Normal=nb.out(bump, 'Normal'))
    fx.sock(p, 'Subsurface Weight').default_value = 0.4
    fx.sock(p, 'Subsurface Scale').default_value = 0.01
    fx.finish(nb, nb.out(p))
    return m


M_CHL = chloroplast_material()
M_C = fx.simple_material('AtomC', (0.08, 0.08, 0.09), 0.3)
M_O = fx.simple_material('AtomO', (0.75, 0.05, 0.04), 0.3)
M_H = fx.simple_material('AtomH', (0.9, 0.9, 0.9), 0.3)


def link(o):
    coll.objects.link(o)
    return o


def add_prim(op, **kw):
    getattr(bpy.ops.mesh, op)(**kw)
    o = bpy.context.active_object
    return o


def unit_sphere(seg=12, rings=8):
    me = bpy.data.meshes.new('us')
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    return me


SPH = unit_sphere()
SPH_HI = unit_sphere(24, 14)
SPH_HI.materials.append(None)
for _p in SPH_HI.polygons:
    _p.use_smooth = True


def chloro_mx(pos, tangent, normal, size=1.0):
    return fx.frame_matrix(pos, tangent, normal) @ Matrix.Diagonal((0.026 * size, 0.016 * size, 0.011 * size, 1))


chloros = []

# ---------------------------------------------------------------- cuticles
for key in ('ucut', 'lcut'):
    z0, z1 = Z[key]
    o = add_prim('primitive_cube_add', size=1, location=((X0 + X1) / 2, 0, (z0 + z1) / 2))
    o.scale = (X1 - X0, Y1 - Y0, z1 - z0)
    o.name = key
    o.data.materials.append(M_CUT)

# ---------------------------------------------------------------- epidermis layers (flat tabular cells)
def epidermis(z0, z1, skip=None):
    parts = []
    nx, ny = 11, 7
    dx, dy = (X1 - X0) / nx, (Y1 - Y0) / ny
    import bmesh
    for i in range(nx):
        for j in range(ny):
            cx, cy = X0 + dx * (i + 0.5), Y0 + dy * (j + 0.5)
            if skip and skip(cx, cy):
                continue
            jx, jy = rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01)
            me = bpy.data.meshes.new('ep')
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.12, segments=3, affect='EDGES')
            bm.to_mesh(me)
            bm.free()
            parts.append((me, Matrix.Translation((cx + jx, cy + jy, (z0 + z1) / 2)) @
                          Matrix.Diagonal((dx * 0.96, dy * 0.96, (z1 - z0) * 0.94, 1))))
    return parts


o = link(bpy.data.objects.new('UpperEpidermis', fx.join_into('uepi', epidermis(*Z['uepi']), M_EPI)))
near_stoma = lambda x, y: abs(x - STOMA_X) < 0.11 and abs(y - STOMA_Y) < 0.1
o = link(bpy.data.objects.new('LowerEpidermis', fx.join_into('lepi', epidermis(*Z['lepi'], skip=near_stoma), M_EPI)))

# ---------------------------------------------------------------- palisade mesophyll
pal_parts = []
z0, z1 = Z['pal']
nx, ny = 15, 9
dx, dy = (X1 - X0) / nx, (Y1 - Y0) / ny
for i in range(nx):
    for j in range(ny):
        cx = X0 + dx * (i + 0.5) + rnd.uniform(-0.008, 0.008)
        cy = Y0 + dy * (j + 0.5) + rnd.uniform(-0.008, 0.008)
        r = min(dx, dy) * 0.45
        h = (z1 - z0) * rnd.uniform(0.9, 0.97)
        # capsule = tube with rounded ends (built as stretched sphere-capped profile)
        prof = []
        rad = []
        for k in range(13):
            t = k / 12
            zz = z0 + 0.015 + h * t
            if t < 0.15:
                rr = r * math.sin(t / 0.15 * math.pi / 2) ** 0.5
            elif t > 0.85:
                rr = r * math.sin((1 - t) / 0.15 * math.pi / 2) ** 0.5
            else:
                rr = r
            prof.append(Vector((cx, cy, zz)))
            rad.append(max(rr, 0.002))
        pal_parts.append((fx.tube_mesh('pal', prof, rad, 12), Matrix()))
        for c in range(14):
            a = rnd.uniform(0, 2 * math.pi)
            zz = z0 + 0.04 + rnd.uniform(0, h - 0.07)
            nrm = Vector((math.cos(a), math.sin(a), 0))
            pos = Vector((cx, cy, zz)) + nrm * (r * 0.8)
            chloros.append(chloro_mx(pos, Vector((0, 0, 1)), nrm, rnd.uniform(0.85, 1.1)))
link(bpy.data.objects.new('Palisade', fx.join_into('palisade', pal_parts, M_PAL)))

# ---------------------------------------------------------------- spongy mesophyll (loose, air spaces)
spo_parts, centres = [], []
z0, z1 = Z['spongy']
tries = 0
while len(centres) < 95 and tries < 6000:
    tries += 1
    c = Vector((rnd.uniform(X0 + 0.05, X1 - 0.05), rnd.uniform(Y0 + 0.05, Y1 - 0.05), rnd.uniform(z0 + 0.06, z1 - 0.05)))
    r = rnd.uniform(0.05, 0.07)
    if (Vector((c.x, 0, c.z)) - Vector((VB.x, 0, VB.z))).length < 0.2:
        continue          # room for the vascular bundle
    if abs(c.x - STOMA_X) < 0.13 and c.y < STOMA_Y + 0.15 and c.z < 0.4:
        continue          # substomatal air chamber
    if any((c - o_).length < (r + ro) * 1.12 for o_, ro in centres):
        continue          # air spaces between cells
    centres.append((c, r))
import bmesh
for c, r in centres:
    me = bpy.data.meshes.new('spo')
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    seed = rnd.uniform(0, 100)
    from mathutils import noise
    for v in bm.verts:
        v.co *= 1.0 + 0.18 * noise.noise(v.co * 1.4 + Vector((seed, 0, 0)))
    bm.to_mesh(me)
    bm.free()
    sx, sy, sz = rnd.uniform(0.9, 1.3), rnd.uniform(0.9, 1.3), rnd.uniform(0.75, 1.0)
    spo_parts.append((me, Matrix.Translation(c) @ Matrix.Diagonal((r * sx, r * sy, r * sz, 1))))
    for k in range(6):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        chloros.append(chloro_mx(c + Vector((d.x * r * sx, d.y * r * sy, d.z * r * sz)) - d * 0.012,
                                 d.orthogonal(), d, 0.9))
link(bpy.data.objects.new('Spongy', fx.join_into('spongy', spo_parts, M_SPO)))

# ---------------------------------------------------------------- vascular bundle (vein) along y
def ring_tube(name, x, z, r, wall, mat):
    o = add_prim('primitive_cylinder_add', vertices=20, radius=r, depth=Y1 - Y0 - 0.02, end_fill_type='NOTHING',
                 location=(x, 0, z), rotation=(math.pi / 2, 0, 0))
    o.name = name
    s = o.modifiers.new('wall', 'SOLIDIFY')
    s.thickness = wall
    s.offset = -1
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


for k, (dxx, dzz, rr) in enumerate(((-0.05, 0.06, 0.03), (0.0, 0.075, 0.036), (0.05, 0.06, 0.03), (-0.03, 0.02, 0.022), (0.03, 0.02, 0.024), (0.0, 0.035, 0.018))):
    ring_tube(f'Xylem{k}', VB.x + dxx, VB.z + dzz, rr, rr * 0.28, M_XYL)
for k in range(9):
    a = math.pi * (1.1 + 0.8 * k / 8)
    ring_tube(f'Phloem{k}', VB.x + 0.06 * math.cos(a) * 1.1, VB.z - 0.02 + 0.06 * math.sin(a) * 0.8, 0.014, 0.004, M_PHL)
sheath = []
for k in range(14):
    a = 2 * math.pi * k / 14
    pos = Vector((VB.x + 0.14 * math.cos(a), 0, VB.z + 0.13 * math.sin(a)))
    L = (Y1 - Y0) * 0.96
    prof = [Vector((pos.x, -L / 2 + L * t, pos.z)) for t in (i / 12 for i in range(13))]
    rads = [0.032 * min(1.0, math.sin(math.pi * max(t, 0.02)) * 4) ** 0.5 for t in (i / 12 for i in range(13))]
    sheath.append((fx.tube_mesh('sh', prof, rads, 12), Matrix()))
    for c in range(3):
        chloros.append(chloro_mx(pos + Vector((0, rnd.uniform(-0.4, 0.4), 0)), Vector((0, 1, 0)), Vector((math.cos(a), 0, math.sin(a))), 0.8))
link(bpy.data.objects.new('BundleSheath', fx.join_into('sheath', sheath, M_SHEATH)))

# ---------------------------------------------------------------- stoma: two guard cells with chloroplasts
gz = (Z['lepi'][0] + Z['lepi'][1]) / 2
guard = []
for side in (-1, 1):
    pts = [Vector((STOMA_X + side * (0.035 + 0.022 * math.sin(math.pi * t)), STOMA_Y - 0.09 + 0.18 * t, gz)) for t in (i / 10 for i in range(11))]
    rad = [0.03 * math.sin(math.pi * min(max(t, 0.06), 0.94)) ** 0.4 for t in (i / 10 for i in range(11))]
    guard.append((fx.tube_mesh('gc', pts, rad, 14), Matrix()))
    for c in range(4):
        p = pts[2 + c * 2]
        chloros.append(chloro_mx(p + Vector((side * 0.008, 0, 0.004)), Vector((0, 1, 0)), Vector((side, 0, 0.3)), 0.6))
link(bpy.data.objects.new('GuardCells', fx.join_into('guard', guard, M_GUARD)))

link(bpy.data.objects.new('Chloroplasts', fx.join_into('chloro', [(SPH, m) for m in chloros], M_CHL)))
for p in bpy.data.objects['Chloroplasts'].data.polygons:
    p.use_smooth = True

# ---------------------------------------------------------------- molecules + gas-exchange animation
def molecule(name, atoms):
    """atoms: list of (offset, radius, material). Returns parent empty."""
    root = link(bpy.data.objects.new(name, None))
    for k, (off, r, mat) in enumerate(atoms):
        a = link(bpy.data.objects.new(f'{name}_a{k}', SPH_HI))
        a.parent = root
        a.location = off
        a.scale = (r, r, r)
        a.material_slots[0].link = 'OBJECT'
        a.material_slots[0].material = mat
    return root


S = 1.7  # molecule scale (not to scale with cells)
def co2(name):
    return molecule(name, [(Vector((0, 0, 0)), 0.014 * S, M_C), (Vector((0.026 * S, 0, 0)), 0.013 * S, M_O), (Vector((-0.026 * S, 0, 0)), 0.013 * S, M_O)])


def o2(name):
    return molecule(name, [(Vector((0.012 * S, 0, 0)), 0.013 * S, M_O), (Vector((-0.012 * S, 0, 0)), 0.013 * S, M_O)])


def h2o(name):
    ang = math.radians(104.5) / 2
    return molecule(name, [(Vector((0, 0, 0)), 0.013 * S, M_O),
                           (Vector((0.02 * math.sin(ang), 0, -0.02 * math.cos(ang))) * S, 0.008 * S, M_H),
                           (Vector((-0.02 * math.sin(ang), 0, -0.02 * math.cos(ang))) * S, 0.008 * S, M_H)])


PORE = Vector((STOMA_X, STOMA_Y, gz))
OUTSIDE = Vector((STOMA_X, STOMA_Y, -0.12))
CHAMBER = Vector((STOMA_X, STOMA_Y + 0.05, 0.32))


def path_anim(o, pts, f0, f1, spin=1.0):
    o.rotation_mode = 'XYZ'
    n = len(pts) - 1
    for k, p in enumerate(pts):
        f = f0 + (f1 - f0) * k / n
        o.location = p
        o.keyframe_insert('location', frame=int(f))
        o.rotation_euler = (spin * k * 0.9, spin * k * 0.6, spin * k * 0.4)
        o.keyframe_insert('rotation_euler', frame=int(f))
    o.hide_render = True
    o.keyframe_insert('hide_render', frame=1)
    o.hide_render = False
    o.keyframe_insert('hide_render', frame=int(f0))
    o.hide_render = True
    o.keyframe_insert('hide_render', frame=int(f1) + 1)
    for ch in o.children:
        ch.hide_render = True
        ch.keyframe_insert('hide_render', frame=1)
        ch.hide_render = False
        ch.keyframe_insert('hide_render', frame=int(f0))
        ch.hide_render = True
        ch.keyframe_insert('hide_render', frame=int(f1) + 1)


for k in range(7):     # CO2 in: outside air -> open stoma -> air chamber -> spongy air spaces
    o = co2(f'CO2_{k}')
    start = 495 + k * 18
    end_pt = Vector((STOMA_X + rnd.uniform(-0.25, 0.1), STOMA_Y + rnd.uniform(0.05, 0.3), rnd.uniform(0.36, 0.5)))
    path_anim(o, [OUTSIDE + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.05), -0.05)), OUTSIDE + Vector((0, 0, 0.1)),
                  PORE, CHAMBER, end_pt], start, start + 100)
for k in range(4):     # O2 out
    o = o2(f'O2_{k}')
    start = 520 + k * 28
    path_anim(o, [Vector((STOMA_X + rnd.uniform(-0.2, 0.15), STOMA_Y + rnd.uniform(0.1, 0.3), rnd.uniform(0.4, 0.5))), CHAMBER, PORE,
                  OUTSIDE + Vector((rnd.uniform(-0.15, 0.15), 0, -0.08))], start, start + 90)
for k in range(3):     # H2O vapour out (transpiration)
    o = h2o(f'H2O_{k}')
    start = 540 + k * 30
    path_anim(o, [Vector((STOMA_X + rnd.uniform(-0.2, 0.15), STOMA_Y + rnd.uniform(0.1, 0.3), rnd.uniform(0.35, 0.45))), CHAMBER, PORE,
                  OUTSIDE + Vector((rnd.uniform(-0.15, 0.15), 0, -0.1))], start, start + 90)

# ---------------------------------------------------------------- light, world, camera
world = bpy.data.worlds.new('Lab')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.012, 0.016, 0.022, 1)
bg.inputs['Strength'].default_value = 1.0


def area(name, loc, rot, size, power, col=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA')
    d.size = size
    d.energy = power
    d.color = col
    o = link(bpy.data.objects.new(name, d))
    o.location = loc
    o.rotation_euler = rot
    return o


area('Key', (-1.5, -2.0, 2.6), (math.radians(40), 0, math.radians(-35)), 2.5, 260, (1.0, 0.97, 0.92))
area('Fill', (2.2, -2.5, 0.6), (math.radians(80), 0, math.radians(40)), 3.0, 90, (0.85, 0.92, 1.0))
area('Rim', (0.5, 2.5, 1.8), (math.radians(-50), 0, math.radians(180)), 2.0, 200, (0.9, 1.0, 0.9))
area('TopSun', (0.2, 0.0, 2.6), (0, 0, 0), 1.6, 120, (1.0, 0.96, 0.85))   # light arriving at the upper surface

cam_d = bpy.data.cameras.new('SecCam')
cam_d.lens = 50
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 8.0
cam = link(bpy.data.objects.new('SecCam', cam_d))
sc.camera = cam
tgt = link(bpy.data.objects.new('SecTarget', None))
c_ = cam.constraints.new('TRACK_TO')
c_.target = tgt
c_.track_axis = 'TRACK_NEGATIVE_Z'
c_.up_axis = 'UP_Y'
cam_d.dof.focus_object = tgt
for f, loc, t in ((1, Vector((-1.2, -4.1, 1.75)), Vector((0.62, 0.0, 0.5))),
                  (END, Vector((-0.95, -3.7, 1.55)), Vector((0.6, -0.05, 0.48)))):
    cam.location = loc
    cam.keyframe_insert('location', frame=f)
    tgt.location = t
    tgt.keyframe_insert('location', frame=f)

e = sc.eevee
sc.render.engine = 'BLENDER_EEVEE_NEXT'
e.taa_render_samples = 48
e.use_raytracing = True
e.use_shadows = True
e.use_fast_gi = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.compression = 15
sc.render.filepath = os.path.join(ROOT, 'film', 'renders', 'test', 'section', 'f_')

# ---------------------------------------------------------------- label anchors per frame (for the overlay pass)
anchors = {
    'Cuticle (wax layer)': Vector((0.55, Y0, 1.015)),
    'Upper epidermis': Vector((0.62, Y0, 0.94)),
    'Palisade mesophyll': Vector((0.68, Y0, 0.72)),
    'Spongy mesophyll': Vector((0.7, Y0 + 0.08, 0.42)),
    'Lower epidermis': Vector((0.62, Y0, 0.16)),
    'Stoma (between two guard cells)': Vector((STOMA_X, STOMA_Y - 0.06, gz - 0.02)),
    'Vein: xylem (water) and phloem (sugars)': Vector((VB.x, Y0 + 0.02, VB.z + 0.02)),
    'Air space': CHAMBER + Vector((0.0, -0.08, 0.0)),
    'TOP': Vector((-0.2, 0.0, 1.03)),
    'BOTTOM': Vector((-0.2, Y0, 0.08)),
}
labels = {}
for f in range(1, END + 1):
    sc.frame_set(f)
    labels[f] = {k: list(world_to_camera_view(sc, cam, v))[:2] for k, v in anchors.items()}
json.dump({'fps': FPS, 'end': END, 'labels': labels}, open(os.path.join(ROOT, 'film', 'scenes', 'test_leaf_section_labels.json'), 'w'))
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED', OUT, 'chloroplasts', len(chloros), 'spongy cells', len(centres))
