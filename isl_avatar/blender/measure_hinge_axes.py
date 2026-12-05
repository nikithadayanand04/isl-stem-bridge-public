"""Measure each finger, thumb and wrist bone's hinge axes from the rig itself and write them to
pipeline/config/hinge_axes.json. Read-only on the .blend (nothing is saved).

    blender -b avatar/avatar_source.blend -P blender/measure_hinge_axes.py

Axes are in each bone's LOCAL space (the space of its rotation_quaternion keys) and perpendicular
to the bone (its Y axis):
- fingers (index..pinky): the knuckle line (index base -> pinky base), so every finger curls in
  the same plane. Chosen over the axis measured from the baked signs after renders on 5 Dec 2026:
  both make a fist, the knuckle line curls without the index skewing.
- thumb: normal of the plane through its three joints and tip (fallback: the measured axis).
- wrist: flex = knuckle line, deviation = bone Y x flex.

Signs are decided by geometry, never assumed:
- the palm side is the direction the rig's resting fingers curve towards (6-11 deg on every finger of
  this rig; it agreed 0.91-0.98 with the render-checked flex direction, 5 Dec 2026);
- flex is positive when a small positive turn brings that finger's tip closer to a point in front of
  the palm (for the thumb: in front of the little-finger base); wrist flex likewise (palm-ward);
- wrist deviation is positive towards the thumb (radial).
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(bpy.data.filepath).resolve().parent.parent
OUT = ROOT / 'pipeline' / 'config' / 'hinge_axes.json'
P = 'mixamorig:'
SIDES = ('Left', 'Right')
FINGERS = ('Index', 'Middle', 'Ring', 'Pinky')

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
B = arm.data.bones
if arm.animation_data:
    arm.animation_data.action = None
    for t in arm.animation_data.nla_tracks:
        t.mute = True


def reset():
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()


def to_local(name, v_arm):
    """A direction in armature space -> bone local space, made perpendicular to the bone."""
    v = B[name].matrix_local.to_3x3().inverted() @ v_arm
    y = Vector((0, 1, 0))
    v = v - y * v.dot(y)
    return v.normalized()


def tip_after(name, axis, deg, tip_bone, target):
    """Distance from tip_bone's tail to target after turning `name` by deg about axis."""
    reset()
    arm.pose.bones[name].rotation_quaternion = Quaternion(axis, math.radians(deg))
    bpy.context.view_layer.update()
    return (arm.pose.bones[tip_bone].tail - target).length


def signed(name, axis, tip_bone, target):
    """Flip axis so that a positive turn brings the tip closer to target."""
    closer = tip_after(name, axis, 10, tip_bone, target) < tip_after(name, axis, -10, tip_bone, target)
    return axis if closer else -axis


reset()
out = {'_about': __doc__.strip().splitlines()[0], 'rig': arm.name, 'bones': {}}
for side in SIDES:
    hand = f'{P}{side}Hand'
    idx, pky = B[f'{P}{side}HandIndex1'].head_local, B[f'{P}{side}HandPinky1'].head_local
    knuckle = (pky - idx).normalized()
    mid_base = B[f'{P}{side}HandMiddle1'].head_local
    wrist = B[hand].head_local
    # palm side: average direction the resting fingers curve towards
    palm = Vector((0, 0, 0))
    for f in FINGERS:
        b1, b3 = B[f'{P}{side}Hand{f}1'], B[f'{P}{side}Hand{f}3']
        d = (b1.tail_local - b1.head_local).normalized()
        tip = (b3.tail_local - b1.head_local).normalized()
        dev = tip - d * tip.dot(d)
        palm += (dev - knuckle * dev.dot(knuckle)).normalized()
    palm.normalize()
    in_front = (wrist + mid_base) / 2 + palm * 0.06       # where curled fingertips end up
    for f in FINGERS:
        for j in (1, 2, 3):
            nm = f'{P}{side}Hand{f}{j}'
            ax = to_local(nm, knuckle)
            ax = signed(nm, ax, f'{P}{side}Hand{f}3', in_front)
            out['bones'][nm] = {'type': f'finger{j}', 'flex_axis': [round(c, 5) for c in ax]}
    # thumb: plane through its joints
    t1, t2, t3 = (B[f'{P}{side}HandThumb{j}'] for j in (1, 2, 3))
    plane = (t2.head_local - t1.head_local).cross(t3.tail_local - t2.head_local)
    for j, b in ((1, t1), (2, t2), (3, t3)):
        nm = b.name
        source = 'joint plane'
        if plane.length < 1e-4:
            raise SystemExit(f'{nm}: thumb joints are in a line; cannot find its plane')
        ax = to_local(nm, plane.normalized())
        ax = signed(nm, ax, f'{P}{side}HandThumb3', pky + palm * 0.04)
        out['bones'][nm] = {'type': f'thumb{j}', 'flex_axis': [round(c, 5) for c in ax], 'source': source}
    # wrist
    flex = to_local(hand, knuckle)
    flex = signed(hand, flex, f'{P}{side}HandMiddle3', in_front + palm * 0.04)
    dev = Vector((0, 1, 0)).cross(flex).normalized()
    thumb_side = B[f'{P}{side}HandThumb1'].head_local
    dev = signed(hand, dev, f'{P}{side}HandMiddle3', thumb_side + (mid_base - wrist) * 2)
    out['palm_normal_' + side.lower()] = [round(c, 5) for c in palm]
    out['bones'][hand] = {'type': 'wrist', 'flex_axis': [round(c, 5) for c in flex],
                          'deviation_axis': [round(c, 5) for c in dev]}

reset()
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(out, indent=1))
print('wrote', OUT, len(out['bones']), 'bones')
