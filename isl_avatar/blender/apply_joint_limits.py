"""Add anatomical joint limits to the hand bones of a COPY of the avatar (never the source).

    blender -b avatar/avatar_v3.blend -P blender/apply_joint_limits.py

Run after blender/limit_signs.py (which clamps the baked keys and writes avatar_v3.blend). This script:

1. Re-rolls every finger, thumb and wrist bone so its local Z axis is its hinge (flex) axis and local X
   its side-bend axis. The rig's hinges are tilted 20-30 deg from local Z (docs/MOTION_PIPELINE_PLAN.md,
   2b), so local-space limits on the original rolls would block real curling and let wrong bending
   through. Every key in every action is converted (q' = C^-1 q C, C = the pure Y turn of the re-roll),
   so the animation looks the same; this is checked by comparing bone positions before and after.
   The axes in the new rolls are written to pipeline/config/hinge_axes_rolled.json.
2. Adds a LIMIT_ROTATION constraint (local space) to each of those bones with the ranges in
   pipeline/joint_limits.LIMITS: Z = flex (curl), X = side bend, Y = twist.
3. Adds a DIP coupling (end joint follows 0.67 x the middle joint's curl) to the four fingers, muted:
   the same rule measured no better on the visual check (retarget_config.json hands.finger_fit).
   Unmute it in Blender to try it.

Idempotent: constraints are named 'ISL ...' and replaced on every run; bones are re-rolled only once
(marked by the armature property isl_rolled). Prints how far the constraints move the clamped keys
(should be about 0: the keys are already inside the limits; the constraints are a safety net).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import joint_limits as jl  # noqa: E402

ROLLED = ROOT / 'pipeline' / 'config' / 'hinge_axes_rolled.json'
PREFIX = 'ISL '
blend = Path(bpy.data.filepath)
if blend.name in ('avatar_source.blend', 'avatar.blend'):
    raise SystemExit(f'refusing to change {blend.name}: run blender/limit_signs.py first and use its copy')

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
if not arm.data.get('isl_limits'):
    print('warning: the keys of this file were not clamped by limit_signs.py; constraints will cut more')
ad = arm.animation_data
signs = [(t.name, t.strips[0].action) for t in ad.nla_tracks if t.strips and t.name != 'idle']


def evaluate(action, frames, bones, space):
    """Pose of `bones` at `frames` with only `action` playing. space: 'world' or 'local' (after constraints)."""
    ad.use_nla, ad.action = False, action
    out = []
    for f in frames:
        bpy.context.scene.frame_set(f)
        for b in bones:
            pb = arm.pose.bones[b]
            if space == 'world':
                out.append((pb.matrix.to_translation(), pb.matrix.to_quaternion(), pb.tail.copy()))
            else:
                local = arm.convert_space(pose_bone=pb, matrix=pb.matrix, from_space='POSE', to_space='LOCAL')
                out.append((local.to_quaternion(), pb.matrix_basis.to_quaternion()))
    ad.action, ad.use_nla = None, True
    return out


def sample_frames(action, step):
    a, b = (int(x) for x in action.frame_range)
    return list(range(a, b + 1, step))


# ------------------------------------------------------------------ 1. re-roll (once)
if arm.data.get('isl_rolled'):
    axes = jl.load_axes(ROLLED)
    print('bones already re-rolled; reusing', ROLLED.name)
else:
    source = json.loads(jl.CONFIG.read_text())
    axes0 = source['bones']
    bones = list(axes0)
    check = [(n, a, sample_frames(a, 7)) for n, a in signs[:4]]
    before = [evaluate(a, fr, bones, 'world') for _, a, fr in check]

    m_old = {b: arm.data.bones[b].matrix_local.to_3x3() for b in bones}
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for b in bones:
        arm.data.edit_bones[b].align_roll(m_old[b] @ Vector(axes0[b]['flex_axis']))
    bpy.ops.object.mode_set(mode='OBJECT')
    conj = {}
    for b in bones:
        c = (m_old[b].inverted() @ arm.data.bones[b].matrix_local.to_3x3())
        if (c @ Vector((0, 1, 0)) - Vector((0, 1, 0))).length > 1e-4:
            raise SystemExit(f'{b}: re-roll moved the bone axis; aborting without saving')
        conj[b] = c.to_quaternion()

    def convert(q, c):
        return c.inverted() @ Quaternion(q) @ c

    for action in bpy.data.actions:
        for b, c in conj.items():
            fcs = [action.fcurves.find(f'pose.bones["{b}"].rotation_quaternion', index=i) for i in range(4)]
            if not all(fcs):
                continue
            for k in range(len(fcs[0].keyframe_points)):
                for attr in ('co', 'handle_left', 'handle_right'):
                    q = convert([getattr(fc.keyframe_points[k], attr)[1] for fc in fcs], c)
                    for fc, v in zip(fcs, q):
                        getattr(fc.keyframe_points[k], attr)[1] = v
            for fc in fcs:
                fc.update()
    for b, c in conj.items():
        pb = arm.pose.bones[b]
        pb.rotation_quaternion = convert(pb.rotation_quaternion, c)

    after = [evaluate(a, fr, bones, 'world') for _, a, fr in check]
    worst_mm = max((p0[2] - p1[2]).length * 1000 for b0, b1 in zip(before, after) for p0, p1 in zip(b0, b1))
    print(f're-roll check ({sum(len(x) for x in before)} bone-frames): bone tips moved at most {worst_mm:.3f} mm')
    if worst_mm > 0.5:
        raise SystemExit('re-roll changed the animation; aborting without saving')

    rolled = {'_about': 'hinge_axes.json in the bone rolls set by blender/apply_joint_limits.py (avatar_v3)',
              'rig': source['rig'], 'bones': {}}
    for b, c in conj.items():
        e = dict(axes0[b])
        r = c.to_matrix().transposed()
        for key in ('flex_axis', 'deviation_axis'):
            if key in e:
                e[key] = [round(v, 5) for v in r @ Vector(e[key])]
        rolled['bones'][b] = e
    ROLLED.write_text(json.dumps(rolled, indent=1))
    axes = rolled['bones']
    arm.data['isl_rolled'] = True
    arm.data['isl_hinge_axes'] = str(ROLLED.relative_to(ROOT))
    print('re-rolled', len(conj), 'bones; axes written to', ROLLED.name)


# ------------------------------------------------------------------ 2-3. constraints (replaced every run)
def axis_letter(v):
    """'X'/'Y'/'Z' and sign of a unit vector that should lie on one local axis."""
    i = max(range(3), key=lambda k: abs(v[k]))
    if abs(v[i]) < 0.999:
        raise SystemExit(f'axis {v} is not along a local axis; re-roll first')
    return 'XYZ'[i], 1 if v[i] > 0 else -1


n_limits = n_coupling = 0
for b, e in axes.items():
    pb = arm.pose.bones[b]
    for con in [c for c in pb.constraints if c.name.startswith(PREFIX)]:
        pb.constraints.remove(con)
    lim = jl.LIMITS[e['type']]
    h, s = jl.axes_for(e)
    ranges = {}
    for part, vec in (('flex', h), ('spread', s)):
        letter, sign = axis_letter(vec)
        lo, hi = lim[part]
        ranges[letter] = (lo, hi) if sign > 0 else (-hi, -lo)
    ranges['Y'] = lim['twist']
    if e['type'] == 'finger3':
        pip = b[:-1] + '2'
        cp = pb.constraints.new('COPY_ROTATION')
        cp.name = PREFIX + 'DIP coupling (0.67 x PIP, muted: measured no better)'
        cp.target, cp.subtarget = arm, pip
        cp.use_x, cp.use_y, cp.use_z = False, False, True
        cp.target_space = cp.owner_space = 'LOCAL'
        cp.mix_mode = 'REPLACE'
        cp.influence = 0.67
        cp.mute = True
        n_coupling += 1
    con = pb.constraints.new('LIMIT_ROTATION')
    con.name = PREFIX + 'anatomical limit'
    con.owner_space = 'LOCAL'
    con.euler_order = 'YXZ'                      # twist first, then side bend, then curl (swing-twist)
    if hasattr(con, 'use_legacy_behavior'):
        con.use_legacy_behavior = False
    for letter, (lo, hi) in ranges.items():
        k = letter.lower()
        setattr(con, f'use_limit_{k}', True)
        setattr(con, f'min_{k}', math.radians(lo))
        setattr(con, f'max_{k}', math.radians(hi))
    n_limits += 1
print(f'constraints: {n_limits} limit, {n_coupling} DIP coupling (muted)')

# How much do the constraints move the (already clamped) keys? Euler limits are close to, not equal to,
# the swing-twist clamp, so a few degrees near the edges are expected.
diffs = []
for name, action in signs:
    for q_eval, q_key in evaluate(action, sample_frames(action, 3), list(axes), 'local'):
        diffs.append(math.degrees(q_eval.rotation_difference(q_key).angle))
diffs.sort()
print(f'constraint effect on {len(diffs)} bone-frames: median {diffs[len(diffs) // 2]:.2f} deg, '
      f'p99 {diffs[int(0.99 * (len(diffs) - 1))]:.2f}, max {diffs[-1]:.2f}; '
      f'over 2 deg: {sum(d > 2 for d in diffs)}')
bpy.ops.wm.save_mainfile()
print('saved', blend.name)
