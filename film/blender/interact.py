"""Teaching interactions: a plant display beside the teacher (a young plant on a tree stump, soil cut
away so the roots show) and a baked pointing gesture with gaze/head turn.

Pointing at an object is a gesture (deixis), not a dictionary sign: the film labels it as pointing
and never presents it as an ISL vocabulary item. The pointing handshape comes from the project's
handshape template `isl_avatar/handshapes/point.json` (itself a draft template).
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

import fx

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'isl_avatar', 'pipeline'))
import joint_limits as jl  # noqa: E402

rnd = random.Random(21)
P = 'mixamorig:'


# ------------------------------------------------------------------ display
def moist_soil():
    m, nb = fx.new_material('DisplaySoil')
    tc = nb.n('ShaderNodeTexCoord')
    o = nb.out(tc, 'Object')
    n1 = nb.n('ShaderNodeTexNoise', inputs={'Vector': o, 'Scale': 25.0, 'Detail': 12.0, 'Roughness': 0.7})
    n2 = nb.n('ShaderNodeTexNoise', inputs={'Vector': o, 'Scale': 140.0, 'Detail': 6.0})
    vor = nb.n('ShaderNodeTexVoronoi', inputs={'Vector': o, 'Scale': 90.0})
    crumbs = nb.maprange(nb.out(vor, 'Distance'), 0.05, 0.25, 1.0, 0.0)
    col = nb.mix_rgb(nb.out(n1, 'Fac'), (0.035, 0.022, 0.014, 1), (0.10, 0.065, 0.04, 1))
    col = nb.mix_rgb(nb.maprange(nb.out(n2, 'Fac'), 0.6, 0.75, 0.0, 0.5), col, (0.16, 0.12, 0.08, 1))
    h = nb.m('ADD', nb.m('MULTIPLY', crumbs, 0.6), nb.m('MULTIPLY', nb.out(n1, 'Fac'), 0.8))
    bump = nb.n('ShaderNodeBump', inputs={'Strength': 1.0, 'Distance': 0.004, 'Height': h})
    rough = nb.maprange(nb.out(n2, 'Fac'), 0.3, 0.7, 0.7, 0.95)
    fx.finish(nb, nb.out(fx.principled(nb, Base_Color=col, Roughness=rough, Normal=nb.out(bump, 'Normal'))))
    return m


def build_display(env, leaf_mat, stem_mat, bark, soil_mat=None, base=Vector((0.6, -0.2, 0.0))):
    soil_mat = moist_soil()
    top = 0.84
    # tree stump pedestal
    stump = fx.obj('DisplayStump', fx.tube_mesh('stump', [base + Vector((0.02 * math.sin(i), 0.0, top * i / 6)) for i in range(7)],
                                                   [0.2 - 0.008 * i for i in range(7)], 20), env, bark)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.152, depth=0.02, location=base + Vector((0.05 * math.sin(6) / 2.5, 0, top)))
    cap = bpy.context.active_object
    cap.name = 'StumpTop'
    for c in cap.users_collection:
        c.objects.unlink(cap)
    env.objects.link(cap)
    wood, nb = fx.new_material('WoodRings')
    tc = nb.n('ShaderNodeTexCoord')
    wave = nb.n('ShaderNodeTexWave', wave_type='RINGS', inputs={'Vector': nb.out(tc, 'Object'), 'Scale': 6.0, 'Distortion': 3.0, 'Detail': 4.0})
    col = nb.mix_rgb(nb.out(wave, 'Fac'), (0.32, 0.22, 0.12, 1), (0.5, 0.37, 0.22, 1))
    fx.finish(nb, nb.out(fx.principled(nb, Base_Color=col, Roughness=0.8)))
    cap.data.materials.append(wood)

    # soil block, cut open at the front
    sw, sd, sh = 0.32, 0.26, 0.22
    sc_ = Vector((base.x, base.y, top + sh / 2 + 0.01))
    me = bpy.data.meshes.new('soilblock')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=10, use_grid_fill=True)
    from mathutils import noise
    for v in bm.verts:
        c = v.co.copy()
        n = noise.noise(c * 6.0)
        if c.z > 0.49:
            c.z += 0.08 * n + 0.06 * (1 - (abs(c.x) * 2) ** 2)   # mounded, lumpy top
        if c.y < -0.49:
            c.y += 0.03 * n                                   # rough cut face
        else:
            c += c.normalized() * 0.04 * n
        v.co = Vector((c.x * sw, c.y * sd, c.z * sh))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    soil = fx.obj('DisplaySoil', me, env, soil_mat)
    soil.location = sc_
    front_y = sc_.y - sd / 2 - 0.006

    # roots: branching tubes on the cut face (exposed), radiating down from the stem base
    root_mat = fx.simple_material('Root', (0.52, 0.4, 0.26), 0.65, sss=0.25)
    stem_base = Vector((sc_.x, sc_.y - 0.02, top + sh + 0.03))
    roots = []

    def grow(p, d, r, depth, length):
        pts, rads = [p.copy()], [r]
        n = 7
        for i in range(n):
            d = (d + Vector((rnd.uniform(-0.35, 0.35), 0, rnd.uniform(-0.25, 0.1)))).normalized()
            d.y = 0
            d.normalize()
            q = pts[-1] + d * (length / n)
            q.x = min(max(q.x, sc_.x - sw / 2 + 0.01), sc_.x + sw / 2 - 0.01)
            q.z = max(q.z, top + 0.02)
            q.y = front_y + rnd.uniform(-0.002, 0.003)
            pts.append(q)
            rads.append(max(r * (1 - (i + 1) / (n + 1)), 0.0007))
        roots.append((fx.tube_mesh('root', pts, rads, 7), Matrix()))
        if depth > 0:
            for k in range(rnd.randint(2, 3)):
                j = rnd.randint(2, n - 1)
                side = Vector((rnd.choice((-1, 1)), 0, -0.6)).normalized()
                grow(pts[j], side, rads[j] * 0.7, depth - 1, length * 0.55)
    tap = Vector((stem_base.x, front_y, stem_base.z - 0.03))
    roots.append((fx.tube_mesh('neck', [stem_base, Vector((stem_base.x, front_y, stem_base.z - 0.012)), tap], [0.007, 0.0065, 0.006], 8), Matrix()))
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.42
        grow(tap, Vector((math.cos(a), 0, math.sin(a))), 0.0045, 2, 0.17)
    fx.obj('DisplayRoots', fx.join_into('roots', roots, root_mat), env)
    root_anchor = Vector((stem_base.x + 0.05, front_y, top + 0.09))

    # young plant: stem + large leaves
    stem_pts = [stem_base + Vector((0.012 * math.sin(i * 0.8), -0.004 * i, 0.075 * i)) for i in range(9)]
    parts = [(fx.tube_mesh('dstem', stem_pts, [0.0075 - 0.0005 * i for i in range(9)], 10), Matrix())]
    stem_obj = fx.obj('DisplayStem', fx.join_into('dstem', parts, stem_mat), env)
    leaves = []
    for i, (k, ang, scale) in enumerate(((3, 0.4, 1.25), (4, 2.6, 1.2), (5, 4.3, 1.1), (6, 1.0, 1.0), (7, 3.4, 0.85), (8, 5.6, 0.7))):
        p = stem_pts[k]
        out = Vector((math.cos(ang), math.sin(ang), 0))
        d = (out + Vector((0, 0, 0.45))).normalized()
        m = fx.leaf_mesh(f'dleaf{i}', L=0.22 * scale, W=0.085 * scale, droop=0.25, cup=0.5, nu=20, nv=9, seed=i * 1.7)
        leaves.append((m, fx.frame_matrix(p, d, Vector((0, 0, 1)) + out * 0.2)))
    fx.obj('DisplayLeaves', fx.join_into('dleaves', leaves, leaf_mat), env)
    # the hero leaf (camera zooms into it later) grows from the stem towards the teacher / camera
    hero_base = stem_pts[5]
    hero_dir = Vector((-0.55, -0.75, 0.25)).normalized()
    hero_up = Vector((-0.1, -0.45, 1.0))
    stem_anchor = stem_pts[2]
    for o in (stem_obj,):
        pass
    return dict(hero_base=hero_base, hero_dir=hero_dir, hero_up=hero_up, stem=stem_anchor, root=root_anchor,
                pivot=stem_base)


# ------------------------------------------------------------------ pointing
def bake_point(sc, rig, plan, side='Left', reach=0.86, stop_short=0.14):
    """plan: list of (frame, world point or None). None = keep the idle arm at that key (for blend).
    Solves the arm with a temporary IK constraint towards each point (shoulder→point direction,
    `reach` of arm length), sets the pointing handshape, and returns an action with quaternion keys."""
    pa, pf, ph = (rig.pose.bones[f'{P}{side}{n}'] for n in ('Arm', 'ForeArm', 'Hand'))
    L = pa.bone.length + pf.bone.length
    tgt = bpy.data.objects.new('ik_target_tmp', None)
    sc.collection.objects.link(tgt)
    con = pf.constraints.new('IK')
    con.target = tgt
    con.chain_count = 2
    aim = ph.constraints.new('DAMPED_TRACK')      # index finger (hand +Y) aims at the object itself
    aim.target = bpy.data.objects.new('aim_target_tmp', None)
    sc.collection.objects.link(aim.target)
    aim.track_axis = 'TRACK_Y'
    act = bpy.data.actions.new(f'film_point_{side}')

    def key(pb, q, f):
        path = f'pose.bones["{pb.name}"].rotation_quaternion'
        for i in range(4):
            fc = act.fcurves.find(path, index=i) or act.fcurves.new(path, index=i, action_group=pb.name)
            fc.keyframe_points.insert(f, q[i])

    for f, point in plan:
        sc.frame_set(f)
        sh = rig.matrix_world @ pa.head
        if point is None:
            con.influence = aim.influence = 0.0
        else:
            con.influence = aim.influence = 1.0
            dvec = point - sh
            dist = min(dvec.length - stop_short, L * reach)
            tgt.location = sh + dvec.normalized() * dist
            aim.target.location = point
        bpy.context.view_layer.update()
        for pb in (pa, pf, ph):
            m = rig.convert_space(pose_bone=pb, matrix=pb.matrix, from_space='POSE', to_space='LOCAL')
            key(pb, m.to_quaternion(), f)
    pf.constraints.remove(con)
    bpy.data.objects.remove(aim.target)
    ph.constraints.remove(aim)
    bpy.data.objects.remove(tgt)
    # pointing handshape (index straight, other fingers curled, thumb across), from the template
    shape = json.load(open(os.path.join(ROOT, 'isl_avatar', 'handshapes', 'point.json')))['flex_deg']
    axes_file = rig.data.get('isl_hinge_axes')
    axes = jl.load_axes(os.path.join(ROOT, 'isl_avatar', axes_file) if axes_file else jl.CONFIG)
    frames = [f for f, p in plan if p is not None]
    for fing in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky'):
        for j in (1, 2, 3):
            b = f'{P}{side}Hand{fing}{j}'
            if b not in axes:
                continue
            h, s = jl.axes_for(axes[b])
            q = Quaternion(jl.compose(shape[fing.lower()][j - 1], 0.0, 0.0, h, s))
            for f in frames:
                key(rig.pose.bones[b], q, f)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return act


def head_turn_action(sc, rig, frame, toward, angle_deg=14.0):
    """Delta rotation for the Head bone (to COMBINE on top): the local axis that turns the face most
    towards `toward` (+x = her left). Measured, not assumed."""
    pb = rig.pose.bones[f'{P}Head']
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    mw = rig.matrix_world @ pb.matrix
    front = mw.inverted() @ (mw.translation + Vector((0, -0.12, 0.05)))     # a point in front of the face
    best = None
    base = pb.rotation_quaternion.copy()
    for axis in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        q = Quaternion(axis, math.radians(angle_deg))
        pb.rotation_quaternion = base @ q
        bpy.context.view_layer.update()
        p = rig.matrix_world @ pb.matrix @ front
        gain = (p - (mw @ front)).dot(toward) - 0.5 * abs(p.z - (mw @ front).z)
        if best is None or gain > best[0]:
            best = (gain, q)
    pb.rotation_quaternion = base
    return best[1]
