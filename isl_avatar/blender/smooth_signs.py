"""Smooth the rotation keys of every baked sign in a COPY of the avatar, then clamp to the joint limits.

    blender -b avatar/avatar_v3.blend -P blender/smooth_signs.py -- [--min-cutoff 1.5] [--beta 0.5] [--signs a,b]

Zero-phase quaternion One Euro filter (pipeline/filters.py) on the arm, wrist and finger bones of each
sign's clip, at the scene frame rate (the clips are keyed every frame), then pipeline/joint_limits.py
clamp. Refuses avatar_source.blend / avatar.blend. Saves in place and records the settings on the rig.
"""
import argparse
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'pipeline'))
import filters as fl  # noqa: E402
import joint_limits as jl  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--min-cutoff', type=float, default=1.5)
ap.add_argument('--beta', type=float, default=0.5)
ap.add_argument('--signs', default='')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
if Path(bpy.data.filepath).name in ('avatar_source.blend', 'avatar.blend'):
    raise SystemExit('refusing to change the source avatar; run on a copy')

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
axes_file = arm.data.get('isl_hinge_axes')
axes = jl.load_axes(ROOT / axes_file if axes_file else jl.CONFIG)
fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
P = 'mixamorig:'
BONES = [f'{P}{s}{b}' for s in ('Left', 'Right') for b in ('Arm', 'ForeArm', 'Hand')] + \
        [f'{P}{s}Hand{f}{j}' for s in ('Left', 'Right')
         for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Pinky') for j in (1, 2, 3)]
only = set(filter(None, args.signs.split(',')))

for tr in arm.animation_data.nla_tracks:
    if not tr.strips or tr.name == 'idle' or (only and tr.name not in only):
        continue
    act = tr.strips[0].action
    worst_before = worst_after = 0.0
    for bone in BONES:
        fcs = [act.fcurves.find(f'pose.bones["{bone}"].rotation_quaternion', index=i) for i in range(4)]
        if not all(fcs) or len({len(fc.keyframe_points) for fc in fcs}) != 1:
            continue
        n = len(fcs[0].keyframe_points)
        qs = [tuple(fc.keyframe_points[k].co[1] for fc in fcs) for k in range(n)]
        out = fl.one_euro_quat(qs, fps, args.min_cutoff, args.beta)
        worst_before = max(worst_before, fl.max_step_deg(qs))
        worst_after = max(worst_after, fl.max_step_deg(out))
        for k, q in enumerate(out):
            for fc, v in zip(fcs, q):
                kp = fc.keyframe_points[k]
                d = v - kp.co[1]
                kp.co[1] = v
                kp.handle_left[1] += d
                kp.handle_right[1] += d
        for fc in fcs:
            fc.update()
    st = jl.clamp_action(act, axes)
    print(f'{tr.name:24s} largest step {worst_before:6.1f} -> {worst_after:5.1f} deg/frame; '
          f're-clamped {st["clamped"]} keys (max change {st["max_change_deg"]} deg)')
arm.data['isl_smoothing'] = f'one euro quat, min_cutoff {args.min_cutoff} Hz, beta {args.beta}, zero phase'
bpy.ops.wm.save_mainfile()
print('saved', Path(bpy.data.filepath).name)
