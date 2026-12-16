"""Builds the garden test scene around the existing avatar.

Run (never saves over the source file; writes film/scenes/test_garden.blend):
  /Applications/Blender.app/Contents/MacOS/Blender -b isl_avatar/avatar/avatar_v3.blend \
      --python film/blender/build_garden.py
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx  # noqa: E402
import interact  # noqa: E402
from scatter import scatter_modifier  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT_BLEND = os.path.join(ROOT, 'film', 'scenes', 'test_garden.blend')
FPS = 30
END = 1140
random.seed(11)

sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, END
sc.frame_current = 1

# ------------------------------------------------------------------ timeline (30 fps scene frames)
# Signs are the ISLRTC dictionary clips already baked on the avatar (60 fps actions, played at 0.5 scale).
# Deaf-child pacing: show the PICTURE first (a cut to the real thing), then the SIGN twice with a
# pause between (first: watch the hands; second: with the word caption).
SIGN_TIMELINE = [('sun', 300), ('sun', 410), ('leaf', 800), ('leaf', 933)]
SHOTS = {'title': (1, 150), 'look_sun': (200, 289), 'sign_sun': (290, 519), 'explain': (520, 789),
         'sign_leaf': (790, 1049), 'into_leaf': (1050, 1140)}
# the teacher points at the plant's parts (frames, then held) and looks at them
POINT_KEYS = {'leaf': (552, 600), 'stem': (614, 660), 'root': (674, 722)}
GAZE = (536, 740)
timing = json.load(open(os.path.join(ROOT, 'isl_avatar', 'player', 'clip_timing.json')))
PAD_IN, PAD_OUT = 0.35, 0.55  # seconds of the signer's own lead-in / return kept around the trimmed sign

rig = bpy.data.objects['InterpreterRig']


def sign_window(sign):
    t = timing[sign]
    a0 = max(1.0, 1 + (t['start'] - PAD_IN) * 60)
    a1 = 1 + (t['end'] + PAD_OUT) * 60
    return a0, a1


def place_strip(track, name, start, action, a0, a1, scale=0.5, blend=8):
    s = track.strips.new(name, int(start), action)
    s.action_frame_start = a0
    s.action_frame_end = min(a1, action.frame_range[1])
    s.scale = scale
    s.blend_in = blend
    s.blend_out = blend
    s.extrapolation = 'NOTHING'
    s.blend_type = 'REPLACE'
    return s


PASSIVE_LIMIT = 0.02  # m: a hand whose wrist moves less than this (std) in a clip is not signing
PASSIVE_REPORT = {}


def side_bones(side):
    return [b.name for b in rig.data.bones if b.name.startswith(f'mixamorig:{side}') and
            any(k in b.name for k in ('Shoulder', 'Arm', 'Hand'))]


def film_action(sign):
    """Copy of the sign action where a passive (non-moving) hand is left to the idle pose underneath.
    The ISLRTC motion of the signing hand(s) and face is untouched. Measured, then logged."""
    src = bpy.data.actions[sign]
    a0, a1 = sign_window(sign)
    ad = rig.animation_data
    ad.action = src
    pos = {'Left': [], 'Right': []}
    for f in range(int(a0), int(a1) + 1, 2):
        sc.frame_set(f)
        for side in pos:
            pos[side].append(rig.matrix_world @ rig.pose.bones[f'mixamorig:{side}Hand'].head)
    ad.action = None
    act = src.copy()
    act.name = 'film_' + sign
    rep = {}
    for side, pts in pos.items():
        n = len(pts)
        mean = sum(pts, Vector()) / n
        std = math.sqrt(sum((p - mean).length_squared for p in pts) / n)
        passive = std < PASSIVE_LIMIT
        rep[side] = {'wrist_std_m': round(std, 4), 'passive': passive}
        if passive:
            names = set(side_bones(side))
            for fc in list(act.fcurves):
                if any(f'"{b}"' in fc.data_path for b in names):
                    act.fcurves.remove(fc)
    PASSIVE_REPORT[sign] = rep
    print('PASSIVE', sign, rep)
    return act


def rebuild_rig_nla():
    ad = rig.animation_data
    for t in list(ad.nla_tracks):
        ad.nla_tracks.remove(t)
    ad.action = None
    acts = {sg: film_action(sg) for sg, _ in SIGN_TIMELINE}
    base = ad.nla_tracks.new()
    base.name = 'base_idle'
    idle = bpy.data.actions['idle']
    s = base.strips.new('idle', 1, idle)
    s.scale = 2.0          # slow, calm breathing between signs
    s.repeat = math.ceil(END / ((idle.frame_range[1] - idle.frame_range[0]) * 2.0)) + 1
    s.extrapolation = 'HOLD'
    for sign, start in SIGN_TIMELINE:
        tr = ad.nla_tracks.new()
        tr.name = f'sign_{sign}_{start}'
        a0, a1 = sign_window(sign)
        place_strip(tr, sign, start, acts[sign], a0, a1)


def blink_action(key, name):
    """Natural blinking (every 2.5–5 s, 5-frame close/open) and a soft resting smile."""
    act = bpy.data.actions.new(name)
    kb = key.key_blocks
    paths = [n for n in ('eyeBlinkLeft', 'eyeBlinkRight') if n in kb]
    smile = [n for n in ('mouthSmileLeft', 'mouthSmileRight') if n in kb]
    rnd = random.Random(5)
    f = 12
    while f < END:
        for n in paths:
            fc = act.fcurves.find(f'key_blocks["{n}"].value') or act.fcurves.new(f'key_blocks["{n}"].value')
            for df, val in ((0, 0.0), (2, 1.0), (3, 1.0), (6, 0.0)):
                fc.keyframe_points.insert(f + df, val)
        f += rnd.randint(75, 150)
    for n in ('eyeLookOutLeft', 'eyeLookInRight'):
        if n in kb:
            fc = act.fcurves.new(f'key_blocks["{n}"].value')
            for fr, val in ((1, 0.0), (GAZE[0], 0.0), (GAZE[0] + 10, 0.55), (GAZE[1] - 10, 0.55), (GAZE[1], 0.0)):
                fc.keyframe_points.insert(fr, val)
    for n in ('eyeLookDownLeft', 'eyeLookDownRight'):
        if n in kb:
            fc = act.fcurves.new(f'key_blocks["{n}"].value')
            for fr, val in ((1, 0.0), (POINT_KEYS['stem'][0], 0.0), (POINT_KEYS['root'][0], 0.45), (POINT_KEYS['root'][1], 0.45), (GAZE[1], 0.0)):
                fc.keyframe_points.insert(fr, val)
    for n in smile:
        fc = act.fcurves.new(f'key_blocks["{n}"].value')
        fc.keyframe_points.insert(1, 0.18)
        fc.keyframe_points.insert(END, 0.18)
    return act


def rebuild_face_nla():
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.shape_keys or not o.data.shape_keys.animation_data:
            continue
        key = o.data.shape_keys
        ad = key.animation_data
        for t in list(ad.nla_tracks):
            ad.nla_tracks.remove(t)
        ad.action = None
        base = ad.nla_tracks.new()
        base.name = 'base_face'
        act = blink_action(key, 'film_base_face__' + o.name)
        base.strips.new('base', 1, act).extrapolation = 'HOLD'
        for sign, start in SIGN_TIMELINE:
            a = bpy.data.actions.get(f'{sign}__{o.name}')
            if a is None:
                continue
            tr = ad.nla_tracks.new()
            tr.name = f'sign_{sign}_{start}'
            a0, a1 = sign_window(sign)
            place_strip(tr, sign, start, a, a0, a1)


rebuild_rig_nla()


def clear_passive_hand_from_thigh(angle_deg=7.0):
    """In the baked SUN/LEAF clips the non-dominant (left) hand rests partly inside the thigh and its
    fingers show through the trousers. Collision fix only: a small upper-arm abduction, combined on
    top during those strips. The axis is measured (the local axis that moves the hand most outward)."""
    pb = rig.pose.bones['mixamorig:LeftArm']
    hand = rig.pose.bones['mixamorig:LeftHand']
    ad = rig.animation_data
    sign, start = SIGN_TIMELINE[0]
    sc.frame_set(start + 40)
    base_q = pb.rotation_quaternion.copy() if pb.rotation_mode == 'QUATERNION' else pb.rotation_euler.to_quaternion()
    h0 = rig.matrix_world @ hand.head
    best = None
    from mathutils import Quaternion
    for axis in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        q = Quaternion(axis, math.radians(angle_deg))
        rig.animation_data.action_influence = 1.0
        for t in ad.nla_tracks:
            t.mute = True
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = base_q @ q
        bpy.context.view_layer.update()
        h1 = rig.matrix_world @ hand.head
        gain = (h1.x - h0.x) - 0.5 * abs(h1.y - h0.y)
        if best is None or gain > best[0]:
            best = (gain, axis)
        for t in ad.nla_tracks:
            t.mute = False
    pb.rotation_quaternion = base_q
    q = Quaternion(best[1], math.radians(angle_deg))
    act = bpy.data.actions.new('film_left_hand_clearance')
    for i in range(4):
        fc = act.fcurves.new('pose.bones["mixamorig:LeftArm"].rotation_quaternion', index=i, action_group='mixamorig:LeftArm')
        fc.keyframe_points.insert(1, q[i])
    tr = ad.nla_tracks.new()
    tr.name = 'film_collision_fix'
    for sign, st in SIGN_TIMELINE:
        a0, a1 = sign_window(sign)
        length = int((a1 - a0) * 0.5)
        s_ = tr.strips.new('clear_' + sign, st, act)
        s_.action_frame_start, s_.action_frame_end = 1, 2
        s_.scale = max(1.0, length / 1.0)
        s_.blend_type = 'COMBINE'
        s_.blend_in = s_.blend_out = 10
        s_.extrapolation = 'NOTHING'
    print('CLEARANCE axis', best[1], 'outward gain m', round(best[0], 4))


clear_passive_hand_from_thigh()
rebuild_face_nla()

# ------------------------------------------------------------------ avatar materials (realism pass)

def upgrade_skin():
    m = bpy.data.materials['Interpreter.body']
    nt = m.node_tree
    nb = fx.NB(nt)
    p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    fx.sock(p, 'Subsurface Weight').default_value = 1.0
    fx.sock(p, 'Subsurface Radius').default_value = (1.0, 0.36, 0.2)
    fx.sock(p, 'Subsurface Scale').default_value = 0.004
    fx.sock(p, 'Specular IOR Level').default_value = 0.5
    tc = nb.n('ShaderNodeTexCoord')
    pores = nb.n('ShaderNodeTexVoronoi', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 1400.0})
    fine = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 600.0, 'Detail': 6.0})
    h = nb.m('ADD', nb.m('MULTIPLY', nb.out(pores, 'Distance'), 0.6), nb.m('MULTIPLY', nb.out(fine, 'Fac'), 0.4))
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.12, 'Distance': 0.0004, 'Height': h})
    nrm_in = fx.sock(p, 'Normal')
    if nrm_in.is_linked:
        nb.set(fx.sock(bump, 'Normal'), nrm_in.links[0].from_socket)
    nb.set(nrm_in, nb.out(bump, 'Normal'))
    # roughness: slightly oilier T-zone look via noise variation
    rn = nb.n('ShaderNodeTexNoise', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 30.0})
    if not fx.sock(p, 'Roughness').is_linked:
        nb.set(fx.sock(p, 'Roughness'), nb.maprange(nb.out(rn, 'Fac'), 0.3, 0.7, 0.42, 0.56))


def upgrade_fabric(name, sheen=0.4, rough=0.85):
    m = bpy.data.materials.get(name)
    if not m:
        return
    nt = m.node_tree
    nb = fx.NB(nt)
    p = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    fx.sock(p, 'Sheen Weight').default_value = sheen
    if not fx.sock(p, 'Roughness').is_linked:
        fx.sock(p, 'Roughness').default_value = rough
    tc = nb.n('ShaderNodeTexCoord')
    wv = nb.n('ShaderNodeTexWave', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 900.0})
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 0.08, 'Height': nb.out(wv, 'Fac')})
    nrm_in = fx.sock(p, 'Normal')
    if nrm_in.is_linked:
        nb.set(fx.sock(bump, 'Normal'), nrm_in.links[0].from_socket)
    nb.set(nrm_in, nb.out(bump, 'Normal'))


def upgrade_eyes():
    m = bpy.data.materials.get('Interpreter.high-poly')
    if not m:
        return
    p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    fx.sock(p, 'Coat Weight').default_value = 1.0
    fx.sock(p, 'Coat Roughness').default_value = 0.02
    if not fx.sock(p, 'Roughness').is_linked:
        fx.sock(p, 'Roughness').default_value = 0.25


def upgrade_hair():
    m = bpy.data.materials.get('Interpreter.ponytail01')
    if not m:
        return
    p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    if not fx.sock(p, 'Roughness').is_linked:
        fx.sock(p, 'Roughness').default_value = 0.38
    fx.sock(p, 'Coat Weight').default_value = 0.15
    fx.sock(p, 'Coat Roughness').default_value = 0.3


def hide_skin_under_clothes():
    """Body skin covered by the T-shirt / trousers pokes through them when posed (seen on the
    thighs and shoulder). Mask it: a skin vertex is hidden if a ray along its normal hits cloth
    within 4 cm. Neck, arms and hands stay (their normal rays miss the cloth)."""
    from mathutils.bvhtree import BVHTree
    body = bpy.data.objects['Interpreter']
    trees = []
    for n in ('Interpreter.joepal_crude_t-shirt_female', 'Interpreter.toigo_wool_pants'):
        cm = bpy.data.objects[n].data
        trees.append(BVHTree.FromPolygons([v.co.copy() for v in cm.vertices], [list(p.vertices) for p in cm.polygons]))
    vg = body.vertex_groups.new(name='film_hidden_under_cloth')
    hide = []
    for v in body.data.vertices:
        if v.co.z > 1.17 and abs(v.co.x) < 0.12:
            continue  # neckline: keep skin under the collar or the shirt's inside shows
        nrm = v.normal
        for t in trees:
            hit = t.ray_cast(v.co + nrm * 0.0005, nrm, 0.04)
            if hit[0] is not None:
                hide.append(v.index)
                break
    vg.add(hide, 1.0, 'REPLACE')
    m = body.modifiers.new('FilmClothMask', 'MASK')
    m.vertex_group = vg.name
    m.invert_vertex_group = True
    m.threshold = 0.5
    print('MASKED skin vertices', len(hide), 'of', len(body.data.vertices))


hide_skin_under_clothes()
upgrade_skin()
upgrade_fabric('Interpreter.joepal_crude_t-shirt_female', sheen=0.35, rough=0.8)
upgrade_fabric('Interpreter.toigo_wool_pants', sheen=0.5, rough=0.9)
upgrade_eyes()
upgrade_hair()

# ------------------------------------------------------------------ collections
env = bpy.data.collections.new('Garden')
sc.collection.children.link(env)
lib = bpy.data.collections.new('Garden_Library')       # instance sources, hidden from render
sc.collection.children.link(lib)
lib.hide_render = True
lib.hide_viewport = True


def sub_lib(name):
    c = bpy.data.collections.new(name)
    lib.children.link(c)
    return c


# ------------------------------------------------------------------ ground
bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=70)
ground = bpy.context.active_object
ground.name = 'Ground'
for c in ground.users_collection:
    c.objects.unlink(ground)
env.objects.link(ground)
tex = bpy.data.textures.new('GroundUndulation', 'CLOUDS')
tex.noise_scale = 6.0
d = ground.modifiers.new('Undulate', 'DISPLACE')
d.texture = tex
d.strength = 0.35
d.mid_level = 0.5
d.texture_coords = 'GLOBAL'
ground.data.materials.append(fx.soil_material())
for p in ground.data.polygons:
    p.use_smooth = True


def path_dx(nb, pos):
    sep = nb.n('ShaderNodeSeparateXYZ', inputs={0: pos})
    curve = nb.m('MULTIPLY', nb.m('SINE', nb.m('MULTIPLY', nb.out(sep, 'Y'), 0.4)), 0.2)
    edge = nb.n('ShaderNodeTexNoise', inputs={'Vector': pos, 'Scale': 2.2, 'Detail': 4.0})
    dx = nb.m('ABSOLUTE', nb.m('SUBTRACT', nb.out(sep, 'X'), curve))
    return nb.m('ADD', dx, nb.m('MULTIPLY', nb.m('SUBTRACT', nb.out(edge, 'Fac'), 0.5), 0.35))


def off_path(nb, pos):
    return nb.out(nb.n('FunctionNodeCompare', data_type='FLOAT', operation='GREATER_THAN',
                       inputs={'A': path_dx(nb, pos), 'B': 0.58}))


def near_falloff(centre, radius, power=1.3):
    def f(nb, pos):
        dist = nb.out(nb.vm('DISTANCE', pos, centre), 'Value')
        lin = nb.m('SUBTRACT', 1.0, nb.m('DIVIDE', dist, radius), clamp=True)
        return nb.m('POWER', lin, power)
    return f


# grass blades library
grass_lib = sub_lib('lib_grass')
gmat = fx.grass_material()
for k in range(6):
    h = random.uniform(0.12, 0.32)
    pts = []
    bend = random.uniform(0.15, 0.45)
    for i in range(6):
        t = i / 5
        pts.append(Vector((0, bend * h * t * t, h * t)))
    import bmesh
    me = bpy.data.meshes.new(f'blade{k}')
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    left, right = [], []
    for i, p in enumerate(pts):
        w = 0.0045 * (1 - (i / 5) ** 1.6) + 0.0003
        left.append(bm.verts.new(p + Vector((-w, 0, 0))))
        right.append(bm.verts.new(p + Vector((w, 0, 0)) + Vector((0, -0.001, 0))))
    for i in range(5):
        f = bm.faces.new((left[i], right[i], right[i + 1], left[i + 1]))
        for loop, (a, b) in zip(f.loops, ((0, i), (1, i), (1, i + 1), (0, i + 1))):
            loop[uv].uv = (a, b / 5)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    fx.obj(f'GrassBlade{k}', me, grass_lib, gmat)

# a few clumps of blades as one instance = denser look at lower instance count
clump_lib = sub_lib('lib_grass_clump')
blades = list(grass_lib.objects)
for k in range(5):
    parts = []
    for i in range(random.randint(7, 12)):
        b = random.choice(blades)
        ang = random.uniform(0, 6.283)
        r = random.uniform(0, 0.035)
        from mathutils import Matrix
        mx = (Matrix.Translation((r * math.cos(ang), r * math.sin(ang), 0)) @
              Matrix.Rotation(random.uniform(0, 6.283), 4, 'Z') @
              Matrix.Rotation(random.uniform(-0.25, 0.25), 4, 'X') @
              Matrix.Scale(random.uniform(0.7, 1.25), 4))
        parts.append((b.data, mx))
    fx.obj(f'GrassClump{k}', fx.join_into(f'clump{k}', parts, gmat), clump_lib)

scatter_modifier(ground, clump_lib, density=420.0, mask=off_path, falloff=near_falloff((0, 0.5, 0), 11.0),
                 scale=(0.7, 1.35), tilt=0.18, wind=0.10, seed=1, name='GrassNear')
scatter_modifier(ground, clump_lib, density=22.0, mask=off_path, falloff=near_falloff((0, 4, 0), 34.0, 0.5),
                 scale=(1.0, 1.8), tilt=0.15, wind=0.08, seed=2, name='GrassFar')

# wildflowers
flower_lib = sub_lib('lib_flowers')
stem_mat = fx.simple_material('FlowerStem', (0.05, 0.12, 0.03), 0.5)
for k, (petal_col, n_pet, plen) in enumerate(((((0.85, 0.85, 0.82)), 14, 0.016), ((0.85, 0.62, 0.05), 5, 0.011),
                                              ((0.55, 0.35, 0.75), 6, 0.012))):
    pmat = fx.simple_material(f'Petal{k}', petal_col, 0.45, sss=0.3)
    cmat = fx.simple_material(f'FlowerCentre{k}', (0.75, 0.5, 0.03), 0.7)
    h = random.uniform(0.18, 0.3)
    stem = fx.tube_mesh(f'fstem{k}', [Vector((0, 0, 0)), Vector((0.01, 0, h * 0.5)), Vector((0.0, 0.01, h))], [0.0016, 0.0013, 0.0011], 6)
    so = fx.obj(f'Flower{k}', stem, flower_lib, stem_mat)
    parts = []
    pm = fx.leaf_mesh(f'petal{k}', L=plen, W=plen * 0.28, droop=-0.15, cup=0.2, wave=0.0, nu=6, nv=3, petiole=0.0)
    for i in range(n_pet):
        a = 2 * math.pi * i / n_pet
        parts.append((pm, Matrix.Translation((0, 0.01, h)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-0.12, 4, 'Y')))
    petals = fx.obj(f'Flower{k}_petals', fx.join_into(f'petals{k}', parts, pmat), flower_lib)
    petals.parent = so
    bpy.ops.mesh.primitive_uv_sphere_add(radius=plen * 0.3, location=(0, 0.01, h), segments=12, ring_count=8)
    ctr = bpy.context.active_object
    ctr.scale.z = 0.5
    for c in ctr.users_collection:
        c.objects.unlink(ctr)
    flower_lib.objects.link(ctr)
    ctr.data.materials.append(cmat)
    ctr.parent = so
# parent/child sets: instance only the stems (children follow through a joined copy)
flower_inst = sub_lib('lib_flowers_joined')
for k in range(3):
    st = bpy.data.objects[f'Flower{k}']
    kids = [st] + list(st.children)
    # join into one object keeping materials
    bpy.ops.object.select_all(action='DESELECT')
    copies = []
    for o in kids:
        c = o.copy()
        c.data = o.data.copy()
        flower_inst.objects.link(c)
        c.matrix_world = o.matrix_world.copy()
        copies.append(c)
    with bpy.context.temp_override(active_object=copies[0], selected_editable_objects=copies,
                                   object=copies[0]):
        bpy.ops.object.join()
scatter_modifier(ground, flower_inst, density=5.0, mask=off_path, falloff=near_falloff((0, 1, 0), 9.0, 1.0),
                 scale=(0.8, 1.2), tilt=0.12, wind=0.14, seed=4, name='Flowers')

# ------------------------------------------------------------------ hero plant (beside the path)
LEAF_MAT = fx.leaf_material('PlantLeaf')
STEM_MAT = fx.simple_material('PlantStem', (0.09, 0.14, 0.04), 0.55, sss=0.2)
PLANT_BASE = Vector((1.75, 0.55, 0.0))   # background bush (the teaching plant is the display)
plant_parts, stem_meshes = [], []
leaf_variants = [fx.leaf_mesh(f'pleaf{k}', L=random.uniform(0.095, 0.15), W=random.uniform(0.035, 0.055),
                              droop=random.uniform(0.15, 0.35), seed=k * 3.1) for k in range(6)]
main_stem = []
for s in range(9):
    ang = s * 2.4 + 0.3
    lean = Vector((math.cos(ang), math.sin(ang), 0)) * random.uniform(0.08, 0.22)
    top_h = random.uniform(0.75, 1.12) if s else 1.12
    if s == 0:
        lean = Vector((-0.06, -0.06, 0))
    pts = [PLANT_BASE + lean * (t ** 1.4) + Vector((0, 0, top_h * t)) for t in (i / 9 for i in range(10))]
    stem_meshes.append(fx.tube_mesh(f'pstem{s}', pts, [0.008 * (1 - 0.7 * i / 9) for i in range(10)], 8))
    if s == 0:
        main_stem = pts
    # leaves along the upper 70% of the stem, phyllotaxis 137.5°
    nleaf = random.randint(12, 17)
    for i in range(nleaf):
        t = 0.3 + 0.7 * i / nleaf
        k = min(int(t * 9), 8)
        p = pts[k].lerp(pts[k + 1], t * 9 - k)
        phi = math.radians(137.5) * i + s
        out = Vector((math.cos(phi), math.sin(phi), 0))
        dirv = (out + Vector((0, 0, random.uniform(0.15, 0.6)))).normalized()
        up = Vector((0, 0, 1)) + out * 0.3
        mx = fx.frame_matrix(p, dirv, up) @ Matrix.Scale(0.8 + 0.4 * t, 4)
        if s == 0 and p.z > 0.9:
            continue   # keep the camera's view of the hero leaf clear
        plant_parts.append((random.choice(leaf_variants), mx))
# hero leaf: on the main stem at ~0.98 m, pointing towards the camera side, upper surface visible
DISPLAY = interact.build_display(env, LEAF_MAT, STEM_MAT, fx.bark_material())
HERO_PIVOT = DISPLAY['pivot']
HERO_MX = fx.frame_matrix(DISPLAY['hero_base'], DISPLAY['hero_dir'], DISPLAY['hero_up']) @ Matrix.Scale(1.8, 4)   # big hero leaf, as in a teaching close-up
hero_mesh = fx.leaf_mesh('hero_leaf', L=0.14, W=0.05, droop=0.18, cup=0.5, wave=0.02, nu=28, nv=12, seed=1.7)
hero = fx.obj('HeroLeaf', hero_mesh, env, LEAF_MAT)
hero.modifiers.new('smooth', 'SUBSURF').levels = 2
hero.modifiers['smooth'].render_levels = 2
hero.matrix_world = HERO_MX
plant_leaves = fx.obj('PlantLeaves', fx.join_into('plant_leaves', plant_parts, LEAF_MAT), env)
plant_stems = fx.obj('PlantStems', fx.join_into('plant_stems', [(m, Matrix()) for m in stem_meshes], STEM_MAT), env)
# gentle sway for the plant
for o in (plant_leaves, plant_stems, hero):
    o.rotation_mode = 'XYZ'
    o.keyframe_insert('rotation_euler', frame=1)
    for i in range(3):
        fc = o.animation_data.action.fcurves.find('rotation_euler', index=i)
        mod = fc.modifiers.new('NOISE')
        mod.scale = 40.0
        mod.strength = 0.012 if i < 2 else 0.006
        mod.phase = i * 3.0
# pivot at the plant base so it sways from the ground
for o in (plant_leaves, plant_stems, hero):
    pv = HERO_PIVOT if o is hero else PLANT_BASE
    mw = o.matrix_world.copy()
    o.data.transform(Matrix.Translation(-pv) @ (mw if o is hero else Matrix()))
    o.matrix_world = Matrix.Translation(pv)
hero.animation_data.action.fcurves.find('rotation_euler', index=0).modifiers[0].strength = 0.004
hero.animation_data.action.fcurves.find('rotation_euler', index=1).modifiers[0].strength = 0.004
# dew drops on the hero leaf (computed on the leaf surface)
water = fx.simple_material('Water', (0.8, 0.9, 0.95), 0.0, transmission=1.0, ior=1.333, spec=0.6)
for (u, v, r) in ((0.42, 0.35, 0.0022), (0.55, -0.42, 0.0016), (0.66, 0.1, 0.0026), (0.3, -0.2, 0.0012),
                  (0.75, -0.25, 0.0014), (0.5, 0.62, 0.0011)):
    p_local = fx.leaf_profile(u, v, 0.14, 0.05, 0.18, 0.5, 0.0, 1.7) + Vector((0.025, 0, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=10)
    dd = bpy.context.active_object
    dd.name = 'Dew'
    for c in dd.users_collection:
        c.objects.unlink(dd)
    env.objects.link(dd)
    dd.data.materials.append(water)
    dd.scale.z = 0.55
    dd.parent = hero
    dd.matrix_parent_inverse = Matrix()
    dd.location = HERO_MX @ (p_local + Vector((0, 0, r * 0.45))) - HERO_PIVOT
    for poly in dd.data.polygons:
        poly.use_smooth = True
HERO_CENTRE = HERO_MX @ (fx.leaf_profile(0.5, 0.0, 0.14, 0.05, 0.18, 0.5, 0.0, 1.7) + Vector((0.025, 0, 0)))
HERO_NORMAL = (HERO_MX.to_3x3() @ Vector((0, 0, 1))).normalized()

# ------------------------------------------------------------------ teacher points at leaf, stem, root
ANCHORS = {'leaf': HERO_CENTRE, 'stem': DISPLAY['stem'], 'root': DISPLAY['root']}
plan = [(POINT_KEYS['leaf'][0] - 18, None)]
for part in ('leaf', 'stem', 'root'):
    a, b = POINT_KEYS[part]
    plan += [(a, ANCHORS[part]), (b, ANCHORS[part])]
plan.append((POINT_KEYS['root'][1] + 18, None))
point_act = interact.bake_point(sc, rig, plan)
ad = rig.animation_data
tr = ad.nla_tracks.new()
tr.name = 'film_point'
st = tr.strips.new('point', plan[0][0], point_act)
st.blend_type = 'REPLACE'
st.extrapolation = 'NOTHING'
st.blend_in = st.blend_out = 16
q_turn = interact.head_turn_action(sc, rig, GAZE[0], Vector((1, 0, 0)))
look = bpy.data.actions.new('film_look_at_plant')
for i in range(4):
    fc = look.fcurves.new('pose.bones["mixamorig:Head"].rotation_quaternion', index=i, action_group='mixamorig:Head')
    fc.keyframe_points.insert(1, q_turn[i])
tr2 = ad.nla_tracks.new()
tr2.name = 'film_look'
st2 = tr2.strips.new('look', GAZE[0], look)
st2.action_frame_start, st2.action_frame_end = 1, 2
st2.scale = GAZE[1] - GAZE[0]
st2.blend_type = 'COMBINE'
st2.blend_in = st2.blend_out = 14
st2.extrapolation = 'NOTHING'
print('POINT keys', len(plan), 'head turn', tuple(round(v, 3) for v in q_turn))

# low shrubs along the path edges (reuse plant leaves as instanced sprays on blobs)
spray_lib = sub_lib('lib_spray')
for k in range(4):
    parts = []
    for i in range(6):
        a = i * 1.1 + k
        mx = fx.frame_matrix(Vector((0, 0, 0)), Vector((math.cos(a), math.sin(a), 0.5)), Vector((0, 0, 1))) @ Matrix.Scale(random.uniform(0.9, 1.4), 4)
        parts.append((random.choice(leaf_variants), mx))
    fx.obj(f'Spray{k}', fx.join_into(f'spray{k}', parts, LEAF_MAT), spray_lib)

hedge_mat = fx.leaf_material('HedgeLeaf', base=(0.02, 0.06, 0.012), base2=(0.05, 0.09, 0.02), gloss=0.55, spots=False)
tree_leaf_lib = sub_lib('lib_tree_leaf')
for k in range(3):
    parts = []
    big = fx.leaf_mesh(f'tleaf{k}', L=0.085, W=0.032, droop=0.2, nu=6, nv=3, seed=k)
    for i in range(7):
        a = i * 0.9 + k
        mx = fx.frame_matrix(Vector((0, 0, 0)), Vector((math.cos(a), math.sin(a), 0.4)), Vector((0, 0, 1))) @ Matrix.Scale(random.uniform(0.9, 1.6), 4)
        parts.append((big, mx))
    fx.obj(f'TreeSpray{k}', fx.join_into(f'tspray{k}', parts, hedge_mat), tree_leaf_lib)

crown_fill = fx.simple_material('CrownFill', (0.012, 0.03, 0.008), 0.8)
bark = fx.bark_material()


def blob(name, loc, radius, density, lib_coll, seed, mat_fill=True):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=loc)
    b = bpy.context.active_object
    b.name = name
    for c in b.users_collection:
        c.objects.unlink(b)
    env.objects.link(b)
    b.scale = (random.uniform(0.9, 1.25), random.uniform(0.9, 1.25), random.uniform(0.7, 0.95))
    t = bpy.data.textures.new(name + '_n', 'CLOUDS')
    t.noise_scale = radius * 0.7
    dm = b.modifiers.new('lumpy', 'DISPLACE')
    dm.texture = t
    dm.strength = radius * 0.35
    b.data.materials.append(crown_fill)
    scatter_modifier(b, lib_coll, density=density, scale=(0.8, 1.3), align_normal=True, tilt=0.6,
                     wind=0.06, wind_speed=0.35, keep_original=mat_fill, seed=seed, name=name + '_leaves')
    return b


# trees: trunk + branches + crown blobs
tree_spots = [(-5.5, 7.5, 7.5), (4.8, 9.0, 8.5), (-9.5, 3.0, 6.5), (9.0, 4.0, 7.0), (-1.5, 14.0, 9.0),
              (7.0, 16.0, 9.5), (-12.0, 12.0, 8.0), (13.0, 11.0, 8.0), (-4.0, 22.0, 10.0), (2.5, 24.0, 9.0),
              (-11.5, -12.0, 9.0)]   # last: under the sun, frames the 'look at the sun' shot
for ti, (tx, ty, th) in enumerate(tree_spots):
    base = Vector((tx, ty, 0))
    pts = [base + Vector((0.3 * math.sin(i * 0.7 + ti), 0.2 * math.cos(i * 0.5), th * 0.62 * i / 7)) for i in range(8)]
    trunk = fx.obj(f'Trunk{ti}', fx.tube_mesh(f'trunk{ti}', pts, [0.28 - 0.025 * i for i in range(8)], 14), env, bark)
    top = pts[-1]
    for bi in range(8):
        a = bi * 0.8 + ti + random.uniform(-0.3, 0.3)
        bend = Vector((math.cos(a), math.sin(a), 0.6)).normalized()
        bpts = [top - Vector((0, 0, th * 0.15 * (1 - bi / 8))) + bend * (th * random.uniform(0.15, 0.27) * i / 4) for i in range(5)]
        fx.obj(f'Branch{ti}_{bi}', fx.tube_mesh(f'br{ti}{bi}', bpts, [0.1 - 0.02 * i for i in range(5)], 8), env, bark)
        blob(f'Crown{ti}_{bi}', bpts[-1] + Vector((0, 0, 0.3)), random.uniform(0.8, 1.3), 70.0, tree_leaf_lib, 20 + ti * 7 + bi)
    blob(f'CrownTop{ti}', top + Vector((0, 0, th * 0.25)), th * 0.2, 70.0, tree_leaf_lib, 90 + ti)

# shrubs and a hedge line behind the avatar
for i in range(16):
    x = -7 + i * 0.95 + random.uniform(-0.2, 0.2)
    y = 3.6 + random.uniform(-0.3, 0.4) + 0.2 * math.sin(i)
    blob(f'Hedge{i}', (x, y, 0.55), random.uniform(0.6, 0.85), 160.0, tree_leaf_lib, 200 + i)
for i, (x, y) in enumerate(((-1.9, 1.3), (2.2, 1.8), (-2.6, -0.8), (2.9, 0.2), (-3.5, 2.4))):
    blob(f'Shrub{i}', (x, y, 0.3), random.uniform(0.35, 0.5), 120.0, spray_lib, 300 + i)

# ------------------------------------------------------------------ light, sky, atmosphere
SKY_SUN_ROT = float(os.environ.get('SKY_SUN_ROT', '222'))
world = bpy.data.worlds.new('GardenSky')
sc.world = world
world.use_nodes = True
wnt = world.node_tree
for n in list(wnt.nodes):
    wnt.nodes.remove(n)
wb = fx.NB(wnt)
sky = wb.n('ShaderNodeTexSky', sky_type='NISHITA', sun_disc=True, sun_size=math.radians(0.8), sun_intensity=0.6, sun_elevation=math.radians(40),
           sun_rotation=math.radians(SKY_SUN_ROT), altitude=200.0, air_density=1.0, dust_density=0.6, ozone_density=1.2)
bg = wb.n('ShaderNodeBackground', inputs={'Color': wb.out(sky), 'Strength': 0.24})
vol = wb.n('ShaderNodeVolumePrincipled', inputs={'Density': 0.0025, 'Anisotropy': 0.55, 'Color': (0.92, 0.95, 1.0, 1)})
wo = wb.n('ShaderNodeOutputWorld')
wb.set(fx.sock(wo, 'Surface'), wb.out(bg))
# world volume disabled: with EEVEE ray tracing it blacked out the frame (measured mean 0.08/255)

sun_data = bpy.data.lights.new('Sun', 'SUN')
sun_data.energy = 5.0
sun_data.angle = math.radians(1.2)
sun_data.color = (1.0, 0.94, 0.86)
try:
    sun_data.use_shadow_jitter = True
except AttributeError:
    pass
sun = bpy.data.objects.new('Sun', sun_data)
env.objects.link(sun)
# light travels from front-left-above (camera side) so the face is lit 3/4
sun.rotation_euler = (math.radians(50), 0, math.radians(-48))

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new('FilmCam')
cam_data.sensor_width = 36
cam_data.dof.use_dof = True
cam = bpy.data.objects.new('FilmCam', cam_data)
env.objects.link(cam)
sc.camera = cam
target = bpy.data.objects.new('CamTarget', None)
focus = bpy.data.objects.new('CamFocus', None)
env.objects.link(target)
env.objects.link(focus)
con = cam.constraints.new('TRACK_TO')
con.target = target
con.track_axis = 'TRACK_NEGATIVE_Z'
con.up_axis = 'UP_Y'
cam_data.dof.focus_object = focus

FACE = Vector((0.0, -0.08, 1.42))
MED_TARGET = Vector((0.4, 0.0, 1.17))
leaf_cam = HERO_CENTRE + (HERO_NORMAL * 0.55 + Vector((-0.25, -0.8, 0.0))).normalized() * 0.2
SUN_DIR = (sun.rotation_euler.to_matrix() @ Vector((0, 0, 1))).normalized()
MED_A = Vector((-0.6, -2.55, 1.42))
MED_B = Vector((-0.5, -2.45, 1.41))
SKY_CAM = Vector((0.3, -1.2, 1.25))
sky_aim = Vector((SUN_DIR.x, SUN_DIR.y, 0.0)).normalized() * math.cos(math.radians(22)) + Vector((0, 0, math.sin(math.radians(22))))
EXPLAIN_T = Vector((0.3, -0.18, 1.24))
EXPLAIN_A = Vector((0.12, -2.55, 1.33))
EXPLAIN_B = Vector((0.16, -2.42, 1.32))
EXPLAIN_F = Vector((0.3, -0.12, 1.3))
# (frame, cam, target, focus, lens, fstop). Two keys on consecutive frames = a hard cut.
keys = [
    (1,   Vector((-3.4, -8.2, 2.5)), Vector((0.4, 1.5, 1.6)), FACE, 24, 5.6),
    (150, MED_A, MED_TARGET, FACE, 35, 1.8),             # f/1.8: busy hedge blurred behind the hands
    (199, MED_A + Vector((0.03, 0.03, 0)), MED_TARGET, FACE, 35, 1.8),
    (200, SKY_CAM, SKY_CAM + sky_aim * 10, SKY_CAM + sky_aim * 10, 24, 8.0),       # LOOK: the sun
    (289, SKY_CAM, SKY_CAM + (sky_aim + Vector((0, 0, 0.04))) * 10, SKY_CAM + sky_aim * 10, 26, 8.0),
    (290, MED_A, MED_TARGET, FACE, 35, 1.8),             # WATCH: SUN, twice
    (519, MED_B, MED_TARGET, FACE, 35, 1.8),
    (520, EXPLAIN_A, EXPLAIN_T, EXPLAIN_F, 50, 1.4),     # teacher + plant display; she points at the parts
    (789, EXPLAIN_B, EXPLAIN_T, EXPLAIN_F, 50, 1.4),
    (790, MED_B, MED_TARGET, FACE, 35, 1.8),             # WATCH: LEAF, twice
    (1049, MED_A, MED_TARGET, FACE, 35, 1.8),
    (1105, leaf_cam + Vector((-0.05, -0.12, 0.05)), HERO_CENTRE, HERO_CENTRE, 55, 2.8),  # into the leaf
    (END, leaf_cam, HERO_CENTRE, HERO_CENTRE, 60, 2.0),
]
for f, loc, tgt, foc, lens, fs in keys:
    cam.location = loc
    cam.keyframe_insert('location', frame=f)
    target.location = tgt
    target.keyframe_insert('location', frame=f)
    focus.location = foc
    focus.keyframe_insert('location', frame=f)
    cam_data.lens = lens
    cam_data.keyframe_insert('lens', frame=f)
    cam_data.dof.aperture_fstop = fs
    cam_data.dof.keyframe_insert('aperture_fstop', frame=f)
cut_frames = {f for (f, *_), (g, *_) in zip(keys, keys[1:]) if g == f + 1}
for idb in (cam, target, focus, cam_data):
    for fc in idb.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT' if int(kp.co.x) in cut_frames else 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
# subtle handheld drift on the camera
for i in range(3):
    fc = cam.animation_data.action.fcurves.find('location', index=i)
    m = fc.modifiers.new('NOISE')
    m.scale = 90.0
    m.strength = 0.004

# ------------------------------------------------------------------ render settings
sc.render.engine = 'BLENDER_EEVEE_NEXT'
e = sc.eevee
e.taa_render_samples = 24
e.use_raytracing = True
e.ray_tracing_method = 'SCREEN'
e.use_shadows = True
e.shadow_ray_count = 2
e.shadow_step_count = 8
e.use_volumetric_shadows = True
e.volumetric_end = 90.0
e.volumetric_tile_size = '8'
e.use_fast_gi = True
e.fast_gi_method = 'GLOBAL_ILLUMINATION'
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = 100
sc.render.use_motion_blur = False   # keep the hands sharp
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.compression = 15
sc.render.filepath = os.path.join(ROOT, 'film', 'renders', 'test', 'garden', 'f_')

from bpy_extras.object_utils import world_to_camera_view
proj = {}
for fr in range(SHOTS['explain'][0], SHOTS['explain'][1] + 1):
    sc.frame_set(fr)
    proj[fr] = {k: list(world_to_camera_view(sc, cam, v))[:2] for k, v in ANCHORS.items()}
sc.frame_set(1)
meta = {'explain_labels': proj, 'point_keys': POINT_KEYS, 'shots': SHOTS, 'passive_hands': PASSIVE_REPORT, 'hero_centre': list(HERO_CENTRE), 'hero_normal': list(HERO_NORMAL), 'fps': FPS, 'end': END,
        'signs': [{'sign': s, 'start': st, 'end': st + int((sign_window(s)[1] - sign_window(s)[0]) * 0.5)}
                  for s, st in SIGN_TIMELINE]}
json.dump(meta, open(os.path.join(ROOT, 'film', 'scenes', 'test_garden_meta.json'), 'w'), indent=1)
os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, relative_remap=True)
print('SAVED', OUT_BLEND, meta)
